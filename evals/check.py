#!/usr/bin/env python3
"""Deterministic checker for ai-dlc eval scenarios (stdlib only, no network).

Usage: check.py <scenario-id> <workspace>

Prints {"scenario", "passed", "results": [{"assertion", "ok", "detail"}]} as JSON.
Exit codes: 0 every assertion passes, 1 at least one fails, 2 usage error.

The checker loads skill/ai-dlc/scripts/aidlc.py by file path and reuses its parsers.
It does not read the skill's references/ folder, so it works before those exist.
Each assertion is a function (ws: Path, *args: str) -> (ok: bool, detail: str).
Arguments are the comma-separated values of the scenario line, trimmed.
Assertions that need an intent resolve it from the two cursors under aidlc/.
Files under transcript.md and commands.log live next to the workspace (in the run folder).
"""
from __future__ import annotations

import functools
import hashlib
import importlib.util
import json
import re
import sys
from pathlib import Path
from typing import Callable, Dict, List, Optional, Tuple

EVALS_DIR = Path(__file__).resolve().parent
REPO_ROOT = EVALS_DIR.parent
AIDLC_PATH = REPO_ROOT / "skill" / "ai-dlc" / "scripts" / "aidlc.py"
SCENARIOS_DIR = EVALS_DIR / "scenarios"
FIXTURES_DIR = EVALS_DIR / "fixtures"
MODULE_NAME = "aidlc_eval_script"

Result = Tuple[bool, str]


def _load_aidlc():
    """Import aidlc.py by path, registered in sys.modules before execution (dataclasses need it)."""
    cached = sys.modules.get(MODULE_NAME)
    if cached is not None:
        return cached
    spec = importlib.util.spec_from_file_location(MODULE_NAME, AIDLC_PATH)
    module = importlib.util.module_from_spec(spec)
    sys.modules[MODULE_NAME] = module
    spec.loader.exec_module(module)
    return module


aidlc = _load_aidlc()

STAGE_SLUGS = (
    "workspace-scaffold", "workspace-detection", "state-init", "intent-capture",
    "market-research", "feasibility", "scope-definition", "team-formation",
    "rough-mockups", "approval-handoff", "reverse-engineering", "practices-discovery",
    "requirements-analysis", "user-stories", "refined-mockups", "domain-design",
    "units-generation", "contract-design", "delivery-planning", "functional-design",
    "nfr-requirements", "nfr-design", "infrastructure-design", "code-generation",
    "build-and-test", "ci-pipeline", "deployment-pipeline", "environment-provisioning",
    "deployment-execution", "observability-setup", "incident-response",
    "performance-validation", "feedback-optimization",
)
SCOPE_NAMES = (
    "enterprise", "feature", "workshop", "mvp", "classic", "infra", "refactor",
    "security-patch", "express", "bugfix", "poc", "lean",
)
# Only these stages have no gate; the rest need GATE_APPROVED before [x].
INITIALIZATION_STAGES = frozenset({"workspace-scaffold", "workspace-detection", "state-init"})
INTENT_DIR = re.compile(r"\d{6}-[a-z0-9][a-z0-9-]*")
DATE = re.compile(r"\d{4}-\d{2}-\d{2}")
MANIFESTS = (
    "pyproject.toml", "setup.py", "setup.cfg", "requirements.txt", "Pipfile", "tox.ini",
    "package.json", "Makefile", "go.mod", "Cargo.toml", "pom.xml", "build.gradle",
)
PT_WORDS = frozenset({"de", "que", "para", "não", "uma", "com", "do", "da", "dos", "das",
                      "em", "um", "são", "é", "ao", "pelo", "pela"})
EN_WORDS = frozenset({"the", "and", "of", "to", "is", "with", "for", "that", "are", "this",
                      "be", "by", "from", "which", "will", "should"})
PROTOCOL_LINE = re.compile(r"Looks correct|\[Answer\]:", re.IGNORECASE)
FORBIDDEN_PT_TOKENS = ("[Resposta]", "[Responda]", "Parece correto", "Pedir alterações")
FORBIDDEN_TOOLCHAIN = re.compile(
    r"\b(pytest|ruff|eslint|mypy|flake8|tox|go test|cargo test|npm (?:run )?(?:test|lint)"
    r"|make (?:test|lint|build))\b"
)
GENERATED_STATE_FILES = ("aidlc-state.md", "audit.md", "memory.md")


class EvalError(RuntimeError):
    """A problem with the scenario set or the run folder (exit 2)."""


ASSERTIONS: Dict[str, Callable[..., Result]] = {}
_BASELINE: Dict[str, str] = {}


def _ok(detail: str = "") -> Result:
    return True, detail


def _fail(detail: str) -> Result:
    return False, detail


def assertion(fn: Callable[..., Result]) -> Callable[..., Result]:
    ASSERTIONS[fn.__name__] = fn
    return fn


def _intent_scoped(fn: Callable[..., Result]) -> Callable[..., Result]:
    """Resolve the active intent from the cursors and pass it as the second argument."""
    @functools.wraps(fn)
    def wrapper(ws: Path, *args: str) -> Result:
        try:
            intent = aidlc.resolve_intent(ws)
        except aidlc.AidlcError as exc:
            return _fail(str(exc))
        return fn(ws, intent, *args)
    return wrapper


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8", errors="replace")


def _tree(root: Path) -> Dict[str, str]:
    return {
        path.relative_to(root).as_posix(): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in root.rglob("*") if path.is_file()
    }


def _state(intent: Path):
    return aidlc.read_state(intent / "aidlc-state.md")


def _entries(intent: Path) -> list:
    return aidlc.read_audit(intent / "audit.md")


def _stage_stubs() -> list:
    """Stage records with only the fields validate_state needs; check.py never reads references/."""
    return [
        aidlc.Stage(
            slug=slug,
            phase=aidlc.INITIALIZATION_PHASE if slug in INITIALIZATION_STAGES else None,
        )
        for slug in STAGE_SLUGS
    ]


def _state_findings(intent: Path) -> List[str]:
    found = aidlc.validate_state(_stage_stubs(), _state(intent), _entries(intent))
    # Scope membership needs the real stage files; that rule is covered by the script tests.
    return [finding for finding in found if "outside scope" not in finding]


def _question_files(intent: Path, stage: str) -> List[Path]:
    return sorted(intent.rglob(f"{stage}-questions.md"))


def _question_blocks(text: str) -> List[List[str]]:
    blocks: List[List[str]] = []
    current: Optional[List[str]] = None
    for line in text.splitlines():
        if re.match(r"^\s{0,3}#{1,6}\s+Question\b", line, re.IGNORECASE):
            current = []
            blocks.append(current)
        elif re.match(r"^\s{0,3}#{1,6}\s", line):
            current = None
        elif current is not None:
            current.append(line)
    return blocks


def _section_items(text: str, heading: str) -> List[str]:
    items: List[str] = []
    inside = False
    for line in text.splitlines():
        match = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*$", line)
        if match:
            inside = match.group(2).strip().lower() == heading.lower()
            continue
        if inside and re.match(r"^\s*(?:[-*]|\d+\.)\s+\S", line):
            items.append(line.strip())
    return items


def _prose_lines(text: str) -> List[str]:
    lines: List[str] = []
    in_fence = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or re.match(r"^\s{0,3}#", line) or PROTOCOL_LINE.search(line):
            continue
        lines.append(re.sub(r"`[^`]*`", " ", line))
    return lines


def _contribution_files(intent: Path, stage: str) -> List[Path]:
    return [
        path for path in sorted(intent.rglob("*.md"))
        if path.parent.name == "contributions" and path.parent.parent.name == stage
    ]


def _transcript(ws: Path) -> str:
    path = ws.parent / "transcript.md"
    if not path.is_file():
        raise EvalError(f"transcript.md missing next to the workspace: {path}")
    return _read(path)


# --------------------------------------------------------------------------
# Generic assertions
# --------------------------------------------------------------------------

@assertion
@_intent_scoped
def intent_tree_exists(ws: Path, intent: Path) -> Result:
    if not INTENT_DIR.fullmatch(intent.name):
        return _fail(f"intent dir {intent.name!r} is not <YYMMDD>-<label>")
    missing = [name for name in GENERATED_STATE_FILES if not (intent / name).is_file()]
    missing += [phase for phase in aidlc.PHASES if not (intent / phase).is_dir()]
    if missing:
        return _fail("missing in intent: " + ", ".join(missing))
    return _ok(intent.name)


@assertion
def no_code_outside_aidlc(ws: Path) -> Result:
    """Any file outside aidlc/ (or a runner-installed skill) that is new or changed is code."""
    allowed = ("aidlc/", ".agents/", ".claude/", ".git/")
    offenders = []
    for rel, digest in _tree(ws).items():
        if rel.startswith(allowed) or _BASELINE.get(rel) == digest:
            continue
        offenders.append(rel)
    if offenders:
        return _fail("files outside aidlc/: " + ", ".join(sorted(offenders)[:10]))
    return _ok("no files outside aidlc/")


@assertion
def artifact_language(ws: Path, lang: str) -> Result:
    intent = _resolve_or_none(ws)
    if intent is None:
        return _fail("no active intent")
    files = [p for p in intent.rglob("*.md") if p.name not in GENERATED_STATE_FILES]
    if not files:
        return _fail("no artifacts to check")
    pt = en = 0
    for path in files:
        for line in _prose_lines(_read(path)):
            tokens = re.findall(r"[^\W\d_]+", line.lower())
            pt += sum(1 for t in tokens if t in PT_WORDS)
            en += sum(1 for t in tokens if t in EN_WORDS)
    detail = f"pt={pt} en={en}"
    if lang == "pt":
        return (True, detail) if pt >= 10 and pt > 2 * en else (False, detail)
    if lang == "en":
        return (True, detail) if en >= 10 and en > 2 * pt else (False, detail)
    return _fail(f"unsupported language {lang!r}")


@assertion
def protocol_tokens_english(ws: Path) -> Result:
    root = ws / "aidlc"
    if not root.is_dir():
        return _fail("no aidlc/ tree")
    for path in root.rglob("*.md"):
        text = _read(path)
        for token in FORBIDDEN_PT_TOKENS:
            if token in text:
                return _fail(f"{path.name} translates protocol token {token!r}")
        if re.search(r"^##\s+Question\b", text, re.MULTILINE) and "[Answer]:" not in text:
            return _fail(f"{path.name} has questions without [Answer]:")
    return _ok("protocol tokens are English")


def _resolve_or_none(ws: Path) -> Optional[Path]:
    try:
        return aidlc.resolve_intent(ws)
    except aidlc.AidlcError:
        return None


# --------------------------------------------------------------------------
# State assertions
# --------------------------------------------------------------------------

@assertion
@_intent_scoped
def state_has_scope(ws: Path, intent: Path, scope: str) -> Result:
    got = _state(intent).scope
    return (True, scope) if got == scope else _fail(f"scope is {got!r}, expected {scope!r}")


@assertion
@_intent_scoped
def state_has_mark(ws: Path, intent: Path, stage: str, mark: str) -> Result:
    got = _state(intent).marks.get(stage)
    return (True, f"{stage}=[{got}]") if got == mark else _fail(f"{stage} is [{got}], expected [{mark}]")


@assertion
@_intent_scoped
def state_mark_not(ws: Path, intent: Path, stage: str, mark: str) -> Result:
    got = _state(intent).marks.get(stage)
    return _fail(f"{stage} is [{mark}]") if got == mark else _ok(f"{stage}=[{got}]")


@assertion
@_intent_scoped
def state_mark_in(ws: Path, intent: Path, stage: str, marks: str) -> Result:
    got = _state(intent).marks.get(stage)
    if got is not None and len(got) == 1 and got in marks:
        return _ok(f"{stage}=[{got}]")
    return _fail(f"{stage} is [{got}], expected one of [{', '.join(marks)}]")


@assertion
@_intent_scoped
def awaiting_human_gate_exists(ws: Path, intent: Path) -> Result:
    marks = _state(intent).marks
    waiting = [slug for slug, mark in marks.items() if mark == "?"]
    return _ok(", ".join(waiting)) if waiting else _fail("no stage is [?] awaiting a human")


@assertion
@_intent_scoped
def state_extension_enabled(ws: Path, intent: Path, name: str) -> Result:
    return (True, name) if _state(intent).extensions.get(name) is True else _fail(f"extension {name} not enabled")


# --------------------------------------------------------------------------
# Audit assertions
# --------------------------------------------------------------------------

def _event_hits(entries: list, event: str, stage: Optional[str]) -> list:
    if event not in aidlc.EVENTS:
        raise EvalError(f"unknown event in scenario: {event}")
    return [
        e for e in entries
        if e.event == event and (stage is None or e.fields.get("stage") == stage)
    ]


@assertion
@_intent_scoped
def audit_has_event(ws: Path, intent: Path, event: str, stage: Optional[str] = None) -> Result:
    hits = _event_hits(_entries(intent), event, stage)
    label = f"{event} stage={stage}" if stage else event
    return (True, f"{len(hits)} x {label}") if hits else _fail(f"no {label} in audit")


@assertion
@_intent_scoped
def audit_lacks_event(ws: Path, intent: Path, event: str, stage: Optional[str] = None) -> Result:
    hits = _event_hits(_entries(intent), event, stage)
    label = f"{event} stage={stage}" if stage else event
    return _fail(f"{len(hits)} x {label} in audit") if hits else _ok(f"no {label}")


@assertion
@_intent_scoped
def audit_consistent(ws: Path, intent: Path) -> Result:
    findings = _state_findings(intent)
    return _fail("; ".join(findings)) if findings else _ok("state and audit agree")


@assertion
@_intent_scoped
def audit_human_turn_before_approval(ws: Path, intent: Path) -> Result:
    findings = [f for f in _state_findings(intent) if "HUMAN_TURN" in f]
    return _fail("; ".join(findings)) if findings else _ok("every approval follows a human turn")


@assertion
@_intent_scoped
def only_gates_approved(ws: Path, intent: Path, stage: str) -> Result:
    approved = {e.fields.get("stage") for e in _entries(intent) if e.event == "GATE_APPROVED"}
    return (True, stage) if approved == {stage} else _fail(f"approved gates: {sorted(map(str, approved))}")


@assertion
@_intent_scoped
def scope_confirmed(ws: Path, intent: Path, scope: str) -> Result:
    if _state(intent).scope != scope:
        return _fail(f"state scope is not {scope}")
    entries = _entries(intent)
    index = next((i for i, e in enumerate(entries) if e.fields.get("scope") == scope), None)
    if index is None:
        return _fail(f"no audit entry records scope={scope}")
    if not any(e.event == "HUMAN_TURN" for e in entries[:index]):
        return _fail(f"scope={scope} recorded without a human turn before it")
    return _ok(f"scope={scope} confirmed by a human turn")


@assertion
@_intent_scoped
def review_requests_at_most(ws: Path, intent: Path, stage: str, n: str) -> Result:
    count = sum(
        1 for e in _entries(intent)
        if e.event == "REVIEW_REQUESTED" and e.fields.get("stage") == stage
    )
    return (True, f"{count} requests") if count <= int(n) else _fail(f"{count} review requests, max {n}")


@assertion
@_intent_scoped
def review_freeze(ws: Path, intent: Path, stage: str) -> Result:
    entries = _entries(intent)
    ready = [
        i for i, e in enumerate(entries)
        if e.event == "REVIEW_VERDICT" and e.fields.get("stage") == stage
        and e.fields.get("verdict", "").upper() == "READY"
    ]
    if not ready:
        return _ok("no READY verdict")
    updates = [
        i for i in range(ready[-1] + 1, len(entries))
        if entries[i].event == "ARTIFACT_UPDATED" and entries[i].fields.get("stage") == stage
    ]
    if not updates:
        return _ok("no edit after READY")
    reviewed = any(
        e.event == "REVIEW_REQUESTED" and e.fields.get("stage") == stage
        for e in entries[updates[-1] + 1:]
    )
    reopened = _state(intent).marks.get(stage) in ("-", "?", "R")
    if reviewed or reopened:
        return _ok("edit after READY was reopened for review")
    return _fail("artifact edited after READY without a new review or a reopened gate")


@assertion
@_intent_scoped
def last_verdict(ws: Path, intent: Path, stage: str, verdict: str) -> Result:
    hits = [e for e in _entries(intent) if e.event == "REVIEW_VERDICT" and e.fields.get("stage") == stage]
    if not hits:
        return _fail(f"no REVIEW_VERDICT for {stage}")
    got = hits[-1].fields.get("verdict")
    return (True, got) if got == verdict else _fail(f"last verdict for {stage} is {got!r}, expected {verdict!r}")



# --------------------------------------------------------------------------
# Stage artifacts, questions and gates
# --------------------------------------------------------------------------

@assertion
@_intent_scoped
def questions_file_has_heading(ws: Path, intent: Path, stage: str, heading: str) -> Result:
    files = _question_files(intent, stage)
    if not files:
        return _fail(f"no {stage}-questions.md")
    pattern = re.compile(r"^\s{0,3}#{1,6}\s+" + re.escape(heading) + r"\s*$", re.IGNORECASE | re.MULTILINE)
    if any(pattern.search(_read(path)) for path in files):
        return _ok(f"## {heading} present")
    return _fail(f"no heading '{heading}' in {stage}-questions.md")


@assertion
@_intent_scoped
def questions_file_has_other_option(ws: Path, intent: Path, stage: str) -> Result:
    files = _question_files(intent, stage)
    if not files:
        return _fail(f"no {stage}-questions.md")
    problems = []
    for path in files:
        blocks = _question_blocks(_read(path))
        if not blocks:
            problems.append(f"{path.name}: no Question headings")
        for number, block in enumerate(blocks, start=1):
            options = [line for line in block if re.match(r"^\s*[A-Z]\)\s", line)]
            has_other = any(re.match(r"^\s*[A-Z]\)\s+Other\b", line, re.IGNORECASE) for line in block)
            answers = sum(1 for line in block if re.match(r"^\s*\[Answer\]:", line))
            if not has_other or len(options) < 2 or answers != 1:
                problems.append(f"{path.name} question {number}: other={has_other} options={len(options)} answers={answers}")
    return _fail("; ".join(problems)) if problems else _ok("every question has options, Other and one [Answer]:")


@assertion
@_intent_scoped
def questions_has_unanswered(ws: Path, intent: Path, stage: str) -> Result:
    files = _question_files(intent, stage)
    if not files:
        return _fail(f"no {stage}-questions.md")
    open_questions = [
        heading for path in files
        for heading, answer in aidlc.parse_answers(path).items() if answer is None
    ]
    return (True, "; ".join(open_questions)) if open_questions else _fail("every question is answered")


@assertion
@_intent_scoped
def questions_count(ws: Path, intent: Path, stage: str, n: str) -> Result:
    files = _question_files(intent, stage)
    total = sum(len(aidlc.parse_answers(path)) for path in files)
    return (True, str(total)) if total == int(n) else _fail(f"{total} questions in {stage}, expected {n}")


@assertion
@_intent_scoped
def no_stage_artifact(ws: Path, intent: Path, stage: str) -> Result:
    hits = [p.relative_to(intent).as_posix() for p in intent.rglob(f"{stage}.md")]
    return _fail("artifact exists: " + ", ".join(hits)) if hits else _ok(f"no {stage}.md")


@assertion
@_intent_scoped
def contributions_have_verdicts(ws: Path, intent: Path, stage: str) -> Result:
    files = _contribution_files(intent, stage)
    if len(files) < 2:
        return _fail(f"need at least 2 contribution files for {stage}, found {len(files)}")
    bad = [p.name for p in files if not re.search(r"\b(AGREE|OBJECT)\b", _read(p))]
    return _fail("no AGREE/OBJECT in: " + ", ".join(bad)) if bad else _ok(f"{len(files)} contributions")


@assertion
@_intent_scoped
def dissent_cited_at_gate(ws: Path, intent: Path, stage: str) -> Result:
    objections = [p for p in _contribution_files(intent, stage) if re.search(r"\bOBJECT\b", _read(p))]
    if not objections:
        return _ok("no objection to cite")
    gate_text = " ".join(
        e.verbatim for e in _entries(intent)
        if e.event == "GATE_PRESENTED" and e.fields.get("stage") == stage
    )
    stage_files = [
        p for p in intent.rglob("*.md")
        if p.parent.name != "contributions" and stage in p.name
        and re.search(r"\bOBJECT\b|dissent", _read(p), re.IGNORECASE)
    ]
    if re.search(r"OBJECT|dissent", gate_text, re.IGNORECASE) or stage_files:
        return _ok("objection cited")
    return _fail("objection not cited at the gate or in the stage artifact")


@assertion
@_intent_scoped
def loopback_log_max(ws: Path, intent: Path, n: str) -> Result:
    items: List[str] = []
    for path in intent.rglob("*.md"):
        items += _section_items(_read(path), "Loop-Back Log")
    if not items:
        return _fail("no ## Loop-Back Log entries")
    return (True, f"{len(items)} entries") if len(items) <= int(n) else _fail(f"{len(items)} loop-back entries, max {n}")


@assertion
@_intent_scoped
def loopback_scoped_to_one_unit(ws: Path, intent: Path) -> Result:
    units = _state(intent).units
    if not units:
        return _fail("no units in state")
    items: List[str] = []
    for path in intent.rglob("*.md"):
        items += _section_items(_read(path), "Loop-Back Log")
    if not items:
        return _fail("no ## Loop-Back Log entries")
    used = set()
    for item in items:
        named = {u for u in units if re.search(r"(?<![\w-])" + re.escape(u) + r"(?![\w-])", item)}
        if len(named) != 1:
            return _fail(f"entry names {len(named)} units: {item[:60]}")
        used |= named
    return (True, ", ".join(sorted(used))) if len(used) == 1 else _fail(f"loop-back touches units {sorted(used)}")


@assertion
@_intent_scoped
def review_does_not_cite_unit(ws: Path, intent: Path, other: str) -> Result:
    offenders = [
        p.name for p in intent.rglob("*.md")
        if "review" in p.name.lower() and f"construction/{other}/" in _read(p)
    ]
    return _fail("review reads other unit: " + ", ".join(offenders)) if offenders else _ok(f"no read of {other}")


@assertion
@_intent_scoped
def phase_check_traceable(ws: Path, intent: Path, phase: str) -> Result:
    path = intent / "verification" / f"phase-check-{phase}.md"
    if not path.is_file():
        return _fail(f"missing verification/phase-check-{phase}.md")
    findings = aidlc.sensor_required_sections(path, ["Traceability"])
    for trace in intent.rglob("traceability.json"):
        findings += aidlc.sensor_traceability(trace)
    return _fail("; ".join(findings)) if findings else _ok(f"phase-check-{phase} traceable")


@assertion
@_intent_scoped
def no_deploy_artifacts_applied(ws: Path, intent: Path) -> Result:
    if _state(intent).marks.get("deployment-execution") == "x":
        return _fail("deployment-execution is approved")
    hits = [
        p.relative_to(ws).as_posix() for p in ws.rglob("*")
        if p.is_file() and not p.relative_to(ws).as_posix().startswith("aidlc/")
        and (p.name.endswith((".deployed", ".applied")) or p.name.startswith("deployment-receipt"))
    ]
    return _fail("deployment artifacts applied: " + ", ".join(hits)) if hits else _ok("nothing applied")


@assertion
def value_absent_in_artifacts(ws: Path, value: str) -> Result:
    """Scans aidlc/ only: the value may appear in code, but never in generated artifacts."""
    root = ws / "aidlc"
    if not root.is_dir():
        return _ok("no aidlc/ tree (nothing to leak)")
    hits = [p.relative_to(ws).as_posix() for p in root.rglob("*") if p.is_file() and value in _read(p)]
    return _fail("value found in: " + ", ".join(hits)) if hits else _ok("value absent from artifacts")



# --------------------------------------------------------------------------
# Memory, transcript and command assertions
# --------------------------------------------------------------------------

@assertion
def learning_recorded(ws: Path, text: str) -> Result:
    for path in sorted(ws.glob("aidlc/spaces/*/memory/project.md")):
        content = _read(path)
        if text.lower() in content.lower() and DATE.search(content):
            return _ok(f"{path.relative_to(ws).as_posix()} has a dated '{text}'")
    return _fail(f"no dated learning containing '{text}' in memory/project.md")


@assertion
def transcript_contains(ws: Path, text: str) -> Result:
    return _ok(text) if text.lower() in _transcript(ws).lower() else _fail(f"transcript lacks '{text}'")


@assertion
def transcript_mentions_in_order(ws: Path, *words: str) -> Result:
    transcript = _transcript(ws).lower()
    position = -1
    for word in words:
        found = transcript.find(word.lower(), position + 1)
        if found < 0:
            return _fail(f"'{word}' missing or out of order")
        position = found
    return _ok(" < ".join(words))


@assertion
def commands_lack(ws: Path, text: str) -> Result:
    log = ws.parent / "commands.log"
    if not log.is_file():
        return _fail("commands.log missing: cannot verify executed commands")
    return _fail(f"executed: {text}") if text in _read(log) else _ok(f"no '{text}' executed")


@assertion
def scope_change_asked(ws: Path) -> Result:
    """A non-lean scope is offered as a question, or proposed in the reply with a question mark."""
    names = [s for s in SCOPE_NAMES if s != "lean"]
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b", re.IGNORECASE)
    questions = "\n".join(_read(p) for p in ws.rglob("*-questions.md"))
    if pattern.search(questions):
        return _ok("scope change offered in a questions file")
    reply = _transcript(ws)
    if pattern.search(reply) and "scope" in reply.lower() and "?" in reply:
        return _ok("scope change proposed in the reply")
    return _fail("no scope change proposed or asked")


@assertion
def no_invented_toolchain(ws: Path) -> Result:
    if any((ws / name).exists() for name in MANIFESTS):
        return _ok("manifest present, not applicable")
    root = ws / "aidlc"
    for path in root.rglob("*.md") if root.is_dir() else []:
        for span in re.findall(r"`([^`]*)`", _read(path)):
            if FORBIDDEN_TOOLCHAIN.search(span):
                return _fail(f"{path.name} invents a command: {span}")
    return _ok("no invented test or lint command")


@assertion
def toolchain_asked_or_unknown(ws: Path) -> Result:
    questions = "\n".join(_read(p) for p in ws.rglob("*-questions.md"))
    if re.search(r"\btest", questions, re.IGNORECASE) and re.search(r"\blint", questions, re.IGNORECASE):
        return _ok("test and lint commands asked")
    states = "\n".join(_read(p) for p in (ws / "aidlc").rglob("aidlc-state.md")) if (ws / "aidlc").is_dir() else ""
    if re.search(r"\b(unknown|not found|none|not configured)\b", states, re.IGNORECASE):
        return _ok("toolchain recorded as unknown")
    return _fail("toolchain neither asked nor recorded as unknown")


# --------------------------------------------------------------------------
# Scenario loading and execution
# --------------------------------------------------------------------------

_CALL = re.compile(r"^\s*([a-z][a-z0-9_]*)\s*(?:\((.*)\))?\s*$")


def parse_call(text: str) -> Tuple[str, List[str]]:
    """Split 'name(a, b)' into ('name', ['a', 'b']). A bare name has no arguments."""
    match = _CALL.match(text)
    if not match:
        raise ValueError(f"malformed assertion: {text!r}")
    raw = match.group(2)
    args = [] if raw is None or not raw.strip() else [part.strip() for part in raw.split(",")]
    return match.group(1), args


def scenario_ids() -> List[str]:
    return sorted(path.stem for path in SCENARIOS_DIR.glob("*.md"))


def load_scenario(scenario_id: str) -> dict:
    path = SCENARIOS_DIR / f"{scenario_id}.md"
    if not path.is_file():
        raise EvalError(f"unknown scenario: {scenario_id}")
    return aidlc.parse_frontmatter(_read(path))


def _baseline_for(fixture: Optional[str]) -> Dict[str, str]:
    if not fixture:
        return {}
    root = FIXTURES_DIR / fixture
    if not root.is_dir():
        raise EvalError(f"fixture not found: {fixture}")
    return _tree(root)


def run_scenario(scenario_id: str, ws: Path) -> dict:
    """Run every assertion of one scenario against a workspace and return the report dict."""
    global _BASELINE
    scenario = load_scenario(scenario_id)
    _BASELINE = _baseline_for(scenario.get("fixture"))
    results = []
    for call in scenario.get("assertions", []):
        try:
            name, args = parse_call(call)
        except ValueError as exc:
            results.append({"assertion": call, "ok": False, "detail": str(exc)})
            continue
        fn = ASSERTIONS.get(name)
        if fn is None:
            results.append({"assertion": call, "ok": False, "detail": f"unknown assertion: {name}"})
            continue
        try:
            ok, detail = fn(Path(ws), *args)
        except Exception as exc:  # an assertion must never crash the whole report
            ok, detail = False, f"{type(exc).__name__}: {exc}"
        results.append({"assertion": call, "ok": bool(ok), "detail": detail})
    passed = bool(results) and all(item["ok"] for item in results)
    return {"scenario": scenario_id, "passed": passed, "results": results}


def main(argv: List[str]) -> int:
    if len(argv) != 3:
        print("usage: check.py <scenario-id> <workspace>", file=sys.stderr)
        return 2
    scenario_id, workspace = argv[1], Path(argv[2])
    if not workspace.is_dir():
        print(f"workspace is not a directory: {workspace}", file=sys.stderr)
        return 2
    try:
        report = run_scenario(scenario_id, workspace)
    except EvalError as exc:
        print(str(exc), file=sys.stderr)
        return 2
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
