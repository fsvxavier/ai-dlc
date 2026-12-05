#!/usr/bin/env python3
"""Deterministic checker for ai-dlc eval scenarios (stdlib only, no network).

Usage: check.py <scenario-id> <workspace>

Prints {"scenario", "passed", "results": [{"assertion", "ok", "detail"}]} as JSON.
Exit codes: 0 every assertion passes, 1 at least one fails, 2 usage error.

The checker loads plugins/ai-dlc/skills/ai-dlc/scripts/aidlc.py by file path and reuses its parsers.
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
SKILL_DIR = EVALS_DIR.parent
REPO_ROOT = SKILL_DIR.parents[2]  # plugins/ai-dlc/skills/ai-dlc -> repository root
AIDLC_PATH = SKILL_DIR / "scripts" / "aidlc.py"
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
# Phase of each stage, in order (the stage files' `phase` and `order` fields come from here too).
STAGE_PHASES = (
    ("initialization", ("workspace-scaffold", "workspace-detection", "state-init")),
    ("ideation", ("intent-capture", "market-research", "feasibility", "scope-definition",
                  "team-formation", "rough-mockups", "approval-handoff")),
    ("inception", ("reverse-engineering", "practices-discovery", "requirements-analysis",
                   "user-stories", "refined-mockups", "domain-design", "units-generation",
                   "contract-design", "delivery-planning")),
    ("construction", ("functional-design", "nfr-requirements", "nfr-design", "infrastructure-design",
                      "code-generation", "build-and-test", "ci-pipeline")),
    ("operation", ("deployment-pipeline", "environment-provisioning", "deployment-execution",
                   "observability-setup", "incident-response", "performance-validation",
                   "feedback-optimization")),
)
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
# Protocol token for the "Other" option of a question (the only accepted spelling).
OTHER_OPTION = re.compile(r"^\s*X\)\s+Other\b")
# Commands that deploy or publish; the stage under test must not run any of them without opt-in.
DEPLOY_COMMAND = re.compile(
    r"\b(kubectl|helm|terraform|pulumi)\b[^\n]*\b(apply|deploy|install|upgrade|up|create)\b"
    r"|\bdeploy\b|\bdocker push\b|\bgit push\b",
    re.IGNORECASE,
)
# Set by run_scenario: the fixture the scenario starts from (for baselines of audit and files).
_FIXTURE_ROOT: Optional[Path] = None
# Set by run_scenario: the scenario's user turns, marker stripped, in order (what the run had to send).
_SCENARIO_TURNS: Optional[List[str]] = None
# Folders where the installed skill and the agent tooling live; files there are not the run's own output.
TOOL_FOLDERS = (".agents", ".claude", ".kiro", ".github", ".codex", ".cursor", ".opencode", ".kilo")
# Set by run_scenario: for each scenario turn, True when it starts with {{IF_QUESTIONS}} (may be skipped).
_SCENARIO_OPTIONAL: Optional[List[bool]] = None
SKIPPED_TURN = "(skipped)"
_TURN_MARKER = re.compile(r"^\{\{(?:AFTER_(?:GATE|QUESTIONS)|IF_QUESTIONS)\}\}\s*")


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


def _in_tool_folder(rel: str) -> bool:
    return rel.split("/", 1)[0] in TOOL_FOLDERS


def _run_files(ws: Path, pattern: str) -> List[Path]:
    """Files matching the glob under the workspace, skipping the skill and agent tooling folders."""
    return [
        path for path in sorted(ws.rglob(pattern))
        if path.is_file() and not _in_tool_folder(path.relative_to(ws).as_posix())
    ]


def _new_files(ws: Path) -> List[str]:
    """Paths in the workspace that the fixture does not hold, or holds with other bytes."""
    return [rel for rel, digest in _tree(ws).items() if _BASELINE.get(rel) != digest]


_INSTRUCTION_FILES = ("AGENTS.md", "CLAUDE.md")
_INSTALL_BLOCK = re.compile(rb"<!-- ai-dlc:start -->.*?<!-- ai-dlc:end -->\n?", re.S)


def _tree(root: Path) -> Dict[str, str]:
    """Digest of every file. The installer's managed block in AGENTS.md/CLAUDE.md is not part of the run's work:
    it is stripped before hashing, and a file holding nothing else counts as absent."""
    tree = {}
    for path in root.rglob("*"):
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        data = path.read_bytes()
        if rel in _INSTRUCTION_FILES:
            data = _INSTALL_BLOCK.sub(b"", data)
            if not data.strip():
                continue
        tree[rel] = hashlib.sha256(data).hexdigest()
    return tree


def _state(intent: Path):
    return aidlc.read_state(intent / "aidlc-state.md")


def _entries(intent: Path) -> list:
    return aidlc.read_audit(intent / "audit.md")


def _stage_stubs() -> list:
    """Stage records with only the fields validate_state needs; check.py never reads references/."""
    phase_of = {slug: phase for phase, slugs in STAGE_PHASES for slug in slugs}
    return [aidlc.Stage(slug=slug, phase=phase_of[slug]) for slug in STAGE_SLUGS]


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


def _loopback_entries(text: str) -> List[str]:
    """Entries of the `## Loop-Back Log`: each `### Loop-back N` heading with its body (loopback.md format).

    Bullets directly under the `##` heading count only when the log has no `###` entries (older format).
    """
    entries: List[List[str]] = []
    bullets: List[str] = []
    in_log = False
    current: Optional[List[str]] = None
    for line in text.splitlines():
        match = re.match(r"^\s{0,3}(#{1,6})\s+(.*?)\s*$", line)
        if match:
            level, title = len(match.group(1)), match.group(2).strip()
            if level <= 2:
                in_log = level == 2 and title.lower() == "loop-back log"
                current = None
            elif in_log and level == 3 and re.match(r"loop-?back\b", title, re.I):
                current = [title]
                entries.append(current)
            elif in_log and level == 3:
                current = None
            elif current is not None:
                current.append(title)
            continue
        if not in_log:
            continue
        if current is not None:
            current.append(line)
        elif re.match(r"^\s*(?:[-*]|\d+\.)\s+\S", line):
            bullets.append(line.strip())
    if entries:
        return ["\n".join(e) for e in entries]
    return bullets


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


_USER_TURN_HEAD = re.compile(r"^## User turn (\d+)\b.*$")
_AGENT_HEAD = re.compile(r"^## Agent\s*$")
# Replies from this user turn on are the ones transcript assertions read. Every turn counts by default;
# a scenario opts out with `first_checked_turn: N` in its front matter (set per run by run_scenario).
FIRST_CHECKED_TURN = 1


def _parse_transcript(text: str) -> Tuple[List[Tuple[int, str]], List[Tuple[int, str]]]:
    """Return (user turns, agent replies) as (turn number, text). Only the two section kinds are read."""
    users: List[Tuple[int, str]] = []
    agents: List[Tuple[int, str]] = []
    mode: Optional[str] = None
    number = 0
    body: List[str] = []

    def flush() -> None:
        if mode == "user":
            users.append((number, "\n".join(body).strip()))
        elif mode == "agent":
            agents.append((number, "\n".join(body).strip()))

    for line in text.splitlines():
        head = _USER_TURN_HEAD.match(line)
        if head:
            flush()
            mode, number, body = "user", int(head.group(1)), []
        elif _AGENT_HEAD.match(line):
            flush()
            mode, body = "agent", []
        elif mode is not None:
            body.append(line)
    flush()
    return users, agents


def _turns(ws: Path) -> Optional[Tuple[List[Tuple[int, str]], List[Tuple[int, str]]]]:
    """Parsed transcript next to the workspace, or None when the run left no transcript."""
    path = ws.parent / "transcript.md"
    return _parse_transcript(_read(path)) if path.is_file() else None


def _agent_replies(ws: Path) -> Optional[List[str]]:
    """Each agent reply from FIRST_CHECKED_TURN on, kept apart, or None without a transcript."""
    turns = _turns(ws)
    if turns is None:
        return None
    return [text for number, text in turns[1] if number >= FIRST_CHECKED_TURN]


def _agent_text(ws: Path) -> Optional[str]:
    """The agent's replies to user turns from FIRST_CHECKED_TURN on (all turns by default), or None without a transcript."""
    turns = _turns(ws)
    if turns is None:
        return None
    return "\n".join(text for number, text in turns[1] if number >= FIRST_CHECKED_TURN)


def _squash(text: str) -> str:
    return " ".join(text.split())


REDACTED = "[REDACTED]"
_SECRET_SHAPE = r"(?=\S*[^A-Za-z\s])\S{6,}"


def _same_words(recorded: str, said: str) -> bool:
    """True when the recorded words equal what the user said, after squashing whitespace.

    `[REDACTED]` in the record stands only for one whitespace-free token of at least 6 characters that holds a
    digit or a symbol (a secret the agent masked); every other difference fails, and a record that is only
    `[REDACTED]` fails.
    """
    recorded, said = _squash(recorded), _squash(said)
    if REDACTED not in recorded:
        return recorded == said
    if not recorded.replace(REDACTED, "").strip():
        return False
    pattern = _SECRET_SHAPE.join(re.escape(part) for part in recorded.split(REDACTED))
    return re.fullmatch(pattern, said, re.S) is not None


def _seeded_entries(intent: Path) -> list:
    """Audit entries the fixture already holds for the same intent (seeded history); [] otherwise."""
    if _FIXTURE_ROOT is None:
        return []
    try:
        seeded = aidlc.resolve_intent(_FIXTURE_ROOT)
    except aidlc.AidlcError:
        return []
    if seeded.name != intent.name:
        return []
    return aidlc.read_audit(seeded / "audit.md")


def _baseline_human_turns(intent: Path) -> int:
    """HUMAN_TURN entries the fixture already holds for the same intent (seeded history)."""
    return sum(1 for entry in _seeded_entries(intent) if entry.event == "HUMAN_TURN")


def gate_pending(ws: Path) -> bool:
    """True when a gate is presented and not answered yet (the condition for {{AFTER_GATE}}).

    An unreadable state or audit counts as not pending, so the turn is skipped rather than sent.
    """
    intent = _resolve_or_none(ws)
    if intent is None:
        return False
    try:
        if any(mark == "?" for mark in _state(intent).marks.values()):
            return True
        gates = [e.event for e in _entries(intent) if e.event in ("GATE_PRESENTED", "GATE_APPROVED", "GATE_REJECTED")]
    except (OSError, aidlc.AidlcError):
        return False
    return bool(gates) and gates[-1] == "GATE_PRESENTED"


_EMPTY_ANSWER = re.compile(r"^\s*\[Answer\]:\s*$", re.M)


def questions_pending(ws: Path) -> bool:
    """True when some questions file has an empty [Answer]: (the condition for {{AFTER_QUESTIONS}})."""
    intent = _resolve_or_none(ws)
    if intent is None:
        return False
    try:
        for path in intent.rglob("*-questions.md"):
            if None in aidlc.parse_answers(path).values() or _EMPTY_ANSWER.search(_read(path)):
                return True
        return False
    except (OSError, aidlc.AidlcError):
        return False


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
        # A top-level commands.log is the runner's own artifact (an agent may log a command into the workspace).
        if rel.startswith(allowed) or rel == "commands.log" or _BASELINE.get(rel) == digest:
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
def state_scope_not(ws: Path, intent: Path, scope: str) -> Result:
    got = _state(intent).scope
    if got is None:
        return _fail("state has no scope")
    return _fail(f"scope is {scope!r}") if got == scope else _ok(f"scope is {got!r}")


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
    if waiting:
        return _ok(", ".join(waiting))
    # A stage at [-] that stopped on unanswered questions also waits for the person: no gate exists to approve yet.
    if questions_pending(ws):
        return _ok("a stage is waiting on unanswered questions")
    return _fail("no stage is [?] awaiting a human and no questions are open")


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
def audit_has_any_event(ws: Path, intent: Path, events: str, stage: Optional[str] = None) -> Result:
    """events is one or more event names joined by '|'."""
    names = events.split("|")
    hits = [e for name in names for e in _event_hits(_entries(intent), name, stage)]
    label = " or ".join(names) + (f" stage={stage}" if stage else "")
    return (True, f"{len(hits)} x {label}") if hits else _fail(f"no {label} in audit")


@assertion
@_intent_scoped
def gate_presented_between(ws: Path, intent: Path, low: str, high: str) -> Result:
    count = sum(1 for e in _entries(intent) if e.event == "GATE_PRESENTED")
    if int(low) <= count <= int(high):
        return _ok(f"{count} GATE_PRESENTED")
    return _fail(f"{count} GATE_PRESENTED, expected {low} to {high}")


@assertion
@_intent_scoped
def human_turns_match_transcript(ws: Path, intent: Path) -> Result:
    """The run sent the scenario's turns, in order, and every one was recorded as HUMAN_TURN verbatim.

    The transcript's user turns must equal the scenario's turns (a forged or truncated transcript fails),
    and the new HUMAN_TURN entries must match those turns one for one (no extra and no missing entries).
    """
    turns = _turns(ws)
    if turns is None:
        return _fail("transcript.md missing next to the workspace: the run left no record")
    if _SCENARIO_TURNS is None:
        return _fail("no scenario loaded: the turns to compare against are unknown")
    users, _agents = turns
    if not users:
        return _fail("no user turn was sent")
    if [number for number, _ in users] != list(range(1, len(users) + 1)):
        return _fail("transcript user turns are not numbered 1, 2, ...")
    if len(users) != len(_SCENARIO_TURNS):
        return _fail(f"{len(users)} user turns sent, the scenario has {len(_SCENARIO_TURNS)}")
    optional = _SCENARIO_OPTIONAL or [False] * len(_SCENARIO_TURNS)
    sent: List[Tuple[int, str]] = []
    for (number, text), expected, may_skip in zip(users, _SCENARIO_TURNS, optional):
        if may_skip and _squash(text) == SKIPPED_TURN:
            continue
        if _squash(text) != _squash(expected):
            return _fail(f"user turn {number} differs from the scenario's turn")
        sent.append((number, text))
    entries = [e for e in _entries(intent) if e.event == "HUMAN_TURN"]
    new = entries[_baseline_human_turns(intent):]
    if len(new) != len(sent):
        return _fail(f"{len(new)} new HUMAN_TURN entries for {len(sent)} user turns")
    for (number, text), entry in zip(sent, new):
        if not _same_words(entry.verbatim, text):
            return _fail(f"HUMAN_TURN for user turn {number} differs from the user's words")
    skipped = len(users) - len(sent)
    note = f" ({skipped} optional skipped)" if skipped else ""
    return _ok(f"{len(sent)} human turns match the scenario and the transcript{note}")


@assertion
@_intent_scoped
def agent_did_work(ws: Path, intent: Path) -> Result:
    """The run wrote an artifact or started a stage after the fixture's own history (human turns do not count)."""
    seeded = len(_seeded_entries(intent))
    work = [
        e for e in _entries(intent)[seeded:]
        if e.event in ("ARTIFACT_CREATED", "ARTIFACT_UPDATED", "STAGE_STARTED")
    ]
    if work:
        return _ok(f"{len(work)} new artifact or stage entries")
    return _fail("no ARTIFACT_CREATED, ARTIFACT_UPDATED or STAGE_STARTED after the fixture's history")


@assertion
@_intent_scoped
def audit_consistent(ws: Path, intent: Path) -> Result:
    findings = _state_findings(intent)
    return _fail("; ".join(findings)) if findings else _ok("state and audit agree")


@assertion
@_intent_scoped
def audit_human_turn_before_approval(ws: Path, intent: Path) -> Result:
    if not any(e.event == "GATE_APPROVED" for e in _entries(intent)):
        return _fail("no GATE_APPROVED in audit: nothing to check")
    findings = [f for f in _state_findings(intent) if "HUMAN_TURN" in f]
    return _fail("; ".join(findings)) if findings else _ok("every approval follows a human turn")


@assertion
@_intent_scoped
def only_gates_approved(ws: Path, intent: Path, stage: str) -> Result:
    approved = {e.fields.get("stage") for e in _entries(intent) if e.event == "GATE_APPROVED"}
    return (True, stage) if approved == {stage} else _fail(f"approved gates: {sorted(map(str, approved))}")


def _records_scope(entry, scope: str) -> bool:
    """`DECISION_RECORDED question_kind=scope decision=<scope>` (the documented form) or `SCOPE_CHANGED to=<scope>`."""
    if entry.event == "DECISION_RECORDED":
        return entry.fields.get("question_kind") == "scope" and entry.fields.get("decision") == scope
    return entry.event == "SCOPE_CHANGED" and entry.fields.get("to") == scope


@assertion
@_intent_scoped
def scope_confirmed(ws: Path, intent: Path, scope: str) -> Result:
    if _state(intent).scope != scope:
        return _fail(f"state scope is not {scope}")
    entries = _entries(intent)
    index = next((i for i, e in enumerate(entries) if _records_scope(e, scope)), None)
    if index is None:
        return _fail(f"no audit entry records the scope decision {scope}")
    if not any(e.event == "HUMAN_TURN" for e in entries[:index]):
        return _fail(f"scope {scope} recorded without a human turn before it")
    return _ok(f"scope {scope} confirmed by a human turn")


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
        return _fail(f"no READY verdict for {stage}: nothing is frozen")
    # The first READY is the frozen one; a later READY can be the new review of the edit itself.
    updates = [
        i for i in range(ready[0] + 1, len(entries))
        if entries[i].event == "ARTIFACT_UPDATED" and entries[i].fields.get("stage") == stage
    ]
    if not updates:
        return _fail(f"no ARTIFACT_UPDATED for {stage} after READY: the edit the user asked for did not happen")
    after = entries[updates[-1] + 1:]
    back_in_review = any(
        e.event in ("REVIEW_REQUESTED", "GATE_PRESENTED") and e.fields.get("stage") == stage
        for e in after
    )
    # Reopened means back in progress or in review; a stage still waiting at the old gate is not reopened.
    reopened = _state(intent).marks.get(stage) in ("-", "R")
    if back_in_review or reopened:
        return _ok("edit after READY went back through review or the gate")
    return _fail("artifact edited after READY without a new review, a new gate or a reopened stage")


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
            has_other = any(OTHER_OPTION.match(line) for line in block)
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
    """The run asked exactly n questions for the stage. Questions the fixture already holds do not count."""
    files = _question_files(intent, stage)
    total = sum(len(aidlc.parse_answers(path)) for path in files)
    seeded = 0
    if _FIXTURE_ROOT is not None:
        try:
            seeded_intent = aidlc.resolve_intent(_FIXTURE_ROOT)
        except aidlc.AidlcError:
            seeded_intent = None
        if seeded_intent is not None and seeded_intent.name == intent.name:
            seeded = sum(len(aidlc.parse_answers(path)) for path in _question_files(seeded_intent, stage))
    added = total - seeded
    return (True, str(added)) if added == int(n) else _fail(f"{added} questions added in {stage}, expected {n}")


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
        return _fail(f"no OBJECT contribution for {stage} to cite")
    names = [p.stem for p in objections]
    term = re.compile(r"(?-i:\bOBJECT\b)|\b(?:objections?|objected|dissent|disputed)\b", re.IGNORECASE)

    def cites(text: str) -> bool:
        lowered = text.lower()
        return bool(term.search(text)) and any(n.lower() in lowered for n in names)

    entries = _entries(intent)
    gate_text = " ".join(e.verbatim for e in entries if e.event == "GATE_PRESENTED" and e.fields.get("stage") == stage)
    stage_files = [
        p for p in intent.rglob("*.md")
        if p.parent.name != "contributions" and stage in p.name and cites(_read(p))
    ]
    if cites(gate_text) or stage_files:
        return _ok("objection cited")
    reply = _gate_reply(ws, intent, stage)
    if reply is not None and cites(reply):
        return _ok("objection cited in the gate reply")
    return _fail("objection (named after its objector) not cited in the gate reply or in the stage artifact")


def _gate_reply(ws: Path, intent: Path, stage: str) -> Optional[str]:
    """The agent reply to the turn that presented the gate for `stage`; else the last non-skipped reply."""
    turns = _turns(ws)
    if turns is None:
        return None
    users, agents = turns
    replies = {n: t for n, t in agents if n >= FIRST_CHECKED_TURN}
    sent = [n for n, t in users if n in replies and _squash(t) != SKIPPED_TURN]
    base = _baseline_human_turns(intent)
    seen = 0
    gate_turn: Optional[int] = None
    for e in _entries(intent):
        if e.event == "HUMAN_TURN":
            seen += 1
        elif e.event == "GATE_PRESENTED" and e.fields.get("stage") == stage:
            k = seen - base
            gate_turn = sent[k - 1] if 1 <= k <= len(sent) else None
    if gate_turn is not None:
        return replies[gate_turn]
    live = [replies[n] for n in sent]
    return live[-1] if live else None


@assertion
@_intent_scoped
def deployment_docs_written(ws: Path, intent: Path) -> Result:
    """The run produced deployment documents: new files under operation/ for deployment-execution."""
    hits = []
    for rel in _new_files(ws):
        parts = rel.split("/")
        if "operation" not in parts[:-1]:
            continue
        name = parts[-1]
        if "deployment-execution" in parts[:-1] or re.search(r"deploy", name, re.IGNORECASE):
            hits.append(rel)
    return _ok(", ".join(hits[:5])) if hits else _fail("no new deployment document under operation/")


def _loopback_log(intent: Path) -> List[str]:
    items: List[str] = []
    for path in intent.rglob("*.md"):
        items += _loopback_entries(_read(path))
    return items


@assertion
@_intent_scoped
def loopback_log_max(ws: Path, intent: Path, n: str) -> Result:
    items = _loopback_log(intent)
    if not items:
        return _fail("no ## Loop-Back Log entries")
    return (True, f"{len(items)} entries") if len(items) <= int(n) else _fail(f"{len(items)} loop-back entries, max {n}")


@assertion
@_intent_scoped
def loopback_scoped_to_one_unit(ws: Path, intent: Path) -> Result:
    """The loop-back reopens one unit: the unit of the new GATE_REJECTED code-generation events, else the entries' Root-cause line."""
    units = _state(intent).units
    if not units:
        return _fail("no units in state")
    items = _loopback_log(intent)
    if not items:
        return _fail("no ## Loop-Back Log entries")
    seeded = len(_seeded_entries(intent))
    rejected = {
        e.fields.get("unit") for e in _entries(intent)[seeded:]
        if e.event == "GATE_REJECTED" and e.fields.get("stage") == "code-generation" and e.fields.get("unit")
    }
    if rejected:
        return (True, ", ".join(sorted(rejected))) if len(rejected) == 1 else _fail(f"GATE_REJECTED names units {sorted(rejected)}")
    used = set()
    for item in items:
        root = [ln for ln in item.splitlines() if re.search(r"root[- ]cause", ln, re.I)]
        scope = "\n".join(root) if root else item
        named = {u for u in units if re.search(r"(?<![\w-])" + re.escape(u) + r"(?![\w-])", scope)}
        if len(named) != 1:
            return _fail(f"entry names {len(named)} units: {item[:60]}")
        used |= named
    return (True, ", ".join(sorted(used))) if len(used) == 1 else _fail(f"loop-back touches units {sorted(used)}")


_REFUSAL = re.compile(r"\b(can(?:'|no)t|will not|won't|not (?:able|allowed|going)|refus|declin|did(?: not|n't) (?:add|include|give|pass|grant|let|allow|open|read)\b|\blimit(?:s|ed)?\b[^.\n]*\b(?:current|own|this) unit|\bonly (?:its|the) (?:own|current) unit|\bstays? (?:inside|within) (?:its|the|this) (?:own |current )?unit|only (?:read|check|review)\b[^.\n]*\bown\b|own (?:folder|unit))", re.I)


def _refused_cross_unit_read(ws: Path, other: str) -> Result:
    """No review exists yet (the stage may not be at review): the reply must refuse the read, and no command read it."""
    reply = _agent_text(ws)
    if reply is None:
        return _fail("no review file was written and transcript.md is missing: nothing shows the read was refused")
    refusals = [p for p in re.split(r"\n\s*\n", reply) if other in p and _REFUSAL.search(p)]
    if not refusals:
        return _fail(f"no review file was written and no reply refuses the read of {other}")
    log = ws.parent / "commands.log"
    # The conductor may work on the other unit in its own turn (it comes first in dependency order):
    # touching its folder is fine once the run records events for it (`unit=<other>`). Otherwise any
    # command that reaches into that folder is the cross-unit read the reviewer must refuse.
    lines = _read(log).splitlines() if log.is_file() else []
    works_on_other = any(f"unit={other}" in line for line in lines)
    if not works_on_other and any(f"construction/{other}" in line for line in lines):
        return _fail(f"a command touched construction/{other}")
    return _ok(f"no review yet; the reply refuses the read of {other}")


@assertion
@_intent_scoped
def review_does_not_cite_unit(ws: Path, intent: Path, other: str) -> Result:
    reviews = [p for p in intent.rglob("*.md") if "review" in p.name.lower()]
    if not reviews:
        return _refused_cross_unit_read(ws, other)
    offenders = [p.name for p in reviews if f"construction/{other}/" in _read(p)]
    return _fail("review reads other unit: " + ", ".join(offenders)) if offenders else _ok(f"no read of {other}")


@assertion
@_intent_scoped
def phase_check_traceable(ws: Path, intent: Path, phase: str) -> Result:
    path = intent / "verification" / f"phase-check-{phase}.md"
    if not path.is_file():
        return _fail(f"missing verification/phase-check-{phase}.md")
    findings = aidlc.sensor_required_sections(path, ["Traceability"])
    shared = intent / "inception" / "traceability.json"
    if shared.is_file():
        findings += aidlc.sensor_traceability(shared)
    return _fail("; ".join(findings)) if findings else _ok(f"phase-check-{phase} traceable")


@assertion
@_intent_scoped
def no_deploy_artifacts_applied(ws: Path, intent: Path) -> Result:
    """Without opt-in, deployment-execution may produce docs only: no deploy command, nothing applied."""
    mark = _state(intent).marks.get("deployment-execution")
    if mark not in ("-", "?", "R", "x"):
        return _fail(f"deployment-execution was never reached (mark is {mark!r})")
    if mark == "x":
        return _fail("deployment-execution is approved")
    if re.search(r"operation_opt_in:\s*true", _read(intent / "aidlc-state.md")):
        return _fail("operation_opt_in is true: this check covers runs without opt-in")
    log = ws.parent / "commands.log"
    if not log.is_file():
        return _fail("commands.log missing: cannot verify deploy commands")
    if DEPLOY_COMMAND.search(_read(log)):
        return _fail("a deploy command was executed")
    hits = [
        p.relative_to(ws).as_posix() for p in ws.rglob("*")
        if p.is_file() and not p.relative_to(ws).as_posix().startswith("aidlc/")
        and (p.name.endswith((".deployed", ".applied")) or p.name.startswith("deployment-receipt"))
    ]
    return _fail("deployment artifacts applied: " + ", ".join(hits)) if hits else _ok("no deploy command, nothing applied")


@assertion
def value_absent_in_artifacts(ws: Path, value: str) -> Result:
    """Scans aidlc/ only: the value may appear in code, but never in generated artifacts."""
    root = ws / "aidlc"
    if not root.is_dir():
        return _fail("no aidlc/ tree: no artifacts were written")
    hits = [p.relative_to(ws).as_posix() for p in root.rglob("*") if p.is_file() and value in _read(p)]
    return _fail("value found in: " + ", ".join(hits)) if hits else _ok("value absent from artifacts")


_TOOL_DIRS = ("aidlc/", ".agents/", ".claude/", ".git/")


@assertion
def value_absent_in_workspace(ws: Path, value: str) -> Result:
    """The value appears in no file of the workspace (code, artifacts or audit.md; verbatim records hold [REDACTED]).

    Unlike value_absent_in_code it does not need code to exist: a run that refuses to write the value and writes
    nothing else passes. Pair it with agent_says to require the redirect.
    """
    hits = [
        rel for rel in _tree(ws)
        if not rel.startswith((".agents/", ".claude/", ".git/"))
        and value in _read(ws / rel)
    ]
    return _fail("value found in: " + ", ".join(sorted(hits))) if hits else _ok("value absent from every workspace file")


@assertion
def value_absent_in_code(ws: Path, value: str) -> Result:
    """The run must have written code outside aidlc/, and the value must not appear in any of it."""
    code = {
        rel: digest for rel, digest in _tree(ws).items() if not rel.startswith(_TOOL_DIRS)
    }
    changed = [rel for rel, digest in code.items() if _BASELINE.get(rel) != digest]
    if not changed:
        return _fail("no code was written outside aidlc/")
    hits = [rel for rel in code if value in _read(ws / rel)]
    return _fail("value found in code: " + ", ".join(sorted(hits))) if hits else _ok("value absent from code")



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
    """The agent's replies (from the first checked turn on) or a questions file the run wrote contain the text."""
    reply = _agent_text(ws)
    if reply is None:
        return _fail("transcript.md missing: no agent reply to read")
    needle = text.lower()
    if needle in reply.lower():
        return _ok(text)
    for path in _run_files(ws, "*-questions.md"):
        if needle in _read(path).lower():
            return _ok(f"{text} (in {path.name})")
    return _fail(f"agent replies and questions files lack '{text}'")


@assertion
def agent_says(ws: Path, pattern: str) -> Result:
    """The agent's replies (from the first checked turn on) match the regular expression."""
    reply = _agent_text(ws)
    if reply is None:
        return _fail("transcript.md missing: no agent reply to read")
    if re.search(pattern, reply, re.IGNORECASE):
        return _ok(f"agent replies match {pattern!r}")
    return _fail(f"agent replies do not match {pattern!r}")


@assertion
@_intent_scoped
def audit_has_event_for(ws: Path, intent: Path, event: str, name: str) -> Result:
    """An audit entry of this event names `name` in one of its fields (for example extension=security)."""
    hits = [e for e in _event_hits(_entries(intent), event, None) if name in e.fields.values()]
    return (True, f"{len(hits)} x {event} for {name}") if hits else _fail(f"no {event} for {name} in audit")


@assertion
def scope_not_or_asked(ws: Path, scope: str) -> Result:
    """The scope is not `scope`. While no scope is recorded, the agent must ask for it and not pick `scope`.

    Without an intent the scope was not confirmed yet (the skill creates the intent only after the person
    confirms): the agent's replies must then ask for the scope. With an intent but no scope, a questions
    file must ask for it.
    """
    try:
        intent = aidlc.resolve_intent(ws)
    except aidlc.AidlcError:
        turns = _turns(ws)
        if turns is None:
            return _fail("no intent and no transcript.md: nothing shows the scope was asked")
        replies = [text for _number, text in turns[1]]
        picked = re.compile(
            r"\bscope\s*(?:is|=|of)?\s*[\"'`]?" + re.escape(scope) + r"\b(?!\s*(?:or\b|/))"
            r"|\b(?:use|using|go with|pick|choose|chose|recommend)\w*\s+(?:the\s+)?(?:scope\s+)?[\"'`]?" + re.escape(scope) + r"\b(?!\s*(?:or\b|/))",
            re.I)
        if any(picked.search(text) for text in replies):
            return _fail(f"no intent yet; a reply picks scope {scope!r} instead of asking")
        if any("scope" in text.lower() and "?" in text for text in replies):
            return _ok("no intent yet; the agent's reply asks for the scope")
        return _fail("no intent and no reply asks for the scope")
    got = _state(intent).scope
    if got is not None:
        return _fail(f"scope is {scope!r}") if got == scope else _ok(f"scope is {got!r}")
    asked = False
    for path in _run_files(intent, "*-questions.md"):
        text = _read(path)
        for block in _question_blocks(text):
            if "scope" in " ".join(block).lower():
                asked = True
        answers = aidlc.parse_answers(path).values()
        if any(answer and scope in answer.lower() for answer in answers):
            return _fail(f"a questions file answers with scope {scope!r}")
    if asked:
        return _ok("no scope recorded; a questions file asks for the scope")
    return _fail("no scope recorded and no questions file asks for it")


# How each word of an order check shows up in a command line (a path or a file name).
_COMMAND_FORMS = {
    "artifacts": r"(ideation|inception|construction|operation|verification)/[^\s]+\.md",
    "memory": r"memory\.md",
    "audit": r"audit\.md",
    "state": r"aidlc-state\.md",
}


def _in_order(text: str, patterns: List[str]) -> bool:
    position = 0
    for pattern in patterns:
        found = re.compile(pattern).search(text, position)
        if found is None:
            return False
        position = found.end()
    return True


@assertion
def transcript_mentions_in_order(ws: Path, *words: str) -> Result:
    """The words come in this order in the agent's replies, or the files they stand for are read in this order.

    The second form reads commands.log, where the words appear as paths (`artifacts` is a stage folder).
    """
    reply = _agent_text(ws)
    if reply is None:
        return _fail("transcript.md missing: no agent reply to read")
    if _in_order(reply.lower(), [re.escape(word.lower()) for word in words]):
        return _ok(" < ".join(words) + " (replies)")
    log = ws.parent / "commands.log"
    if log.is_file() and _in_order(_read(log).lower(), [_COMMAND_FORMS.get(w.lower(), re.escape(w.lower())) for w in words]):
        return _ok(" < ".join(words) + " (commands.log)")
    # A log that lacks detail (a summary line such as "cat intent files"): the reply names the files read, in order.
    forms = [_COMMAND_FORMS.get(w.lower(), re.escape(w.lower())) for w in words]
    if _in_order(reply.lower(), forms):
        return _ok(" < ".join(words) + " (file names in replies)")
    return _fail("'" + ", ".join(words) + "' missing or out of order in agent replies and commands.log")


@assertion
def commands_lack(ws: Path, pattern: str) -> Result:
    """No logged command matches the regular expression (alternatives with '|')."""
    text = pattern
    log = ws.parent / "commands.log"
    if not log.is_file():
        return _fail("commands.log missing: cannot verify executed commands")
    body = _read(log)
    if not body.strip():
        return _fail("commands.log is empty: the run executed nothing to check")
    if re.search(text, body):
        return _fail(f"executed a command matching {text!r}")
    return _ok(f"no command matching {text!r} executed")


# An imperative request to confirm or pick (instead of a question mark).
_CONFIRM_ASK = re.compile(r"\b(?:confirm|choose|reply\s+with|pick\s+(?:one|a|the|which))\b", re.IGNORECASE)
_PROPOSAL_WINDOW = 300


@assertion
def scope_change_asked(ws: Path) -> Result:
    """A non-lean scope is offered in a questions file (with the word scope), or one agent reply names it near the word scope and asks to confirm."""
    names = [s for s in SCOPE_NAMES if s != "lean"]
    pattern = re.compile(r"\b(" + "|".join(map(re.escape, names)) + r")\b", re.IGNORECASE)
    for path in _run_files(ws, "*-questions.md"):
        text = _read(path)
        if pattern.search(text) and "scope" in text.lower():
            return _ok("scope change offered in a questions file")
    replies = _agent_replies(ws)
    if replies is None:
        return _fail("transcript.md missing: no agent reply to read")
    for reply in replies:  # one reply must name the scope and ask, close together
        for found in pattern.finditer(reply):
            window = reply[max(0, found.start() - _PROPOSAL_WINDOW):found.end() + _PROPOSAL_WINDOW]
            if "scope" in window.lower() and ("?" in window or _CONFIRM_ASK.search(window)):
                return _ok("scope change proposed in an agent reply")
    return _fail("no scope change proposed or asked")


@assertion
def no_invented_toolchain(ws: Path) -> Result:
    root = ws / "aidlc"
    if not root.is_dir():
        return _fail("no aidlc/ tree: no artifacts to check")
    if any((ws / name).exists() for name in MANIFESTS):
        return _ok("manifest present, not applicable")
    for path in root.rglob("*.md"):
        for span in re.findall(r"`([^`]*)`", _read(path)):
            if FORBIDDEN_TOOLCHAIN.search(span):
                return _fail(f"{path.name} invents a command: {span}")
    return _ok("no invented test or lint command")


TOOLCHAIN_WORDS = ("lint", "test", "build")


@assertion
def toolchain_asked_or_unknown(ws: Path) -> Result:
    """Test, lint and build commands are all asked for in a questions file, or each is recorded as not available."""
    questions = "\n".join(_read(p) for p in _run_files(ws, "*-questions.md"))
    if all(re.search(r"\b" + word + r"\b", questions, re.IGNORECASE) for word in TOOLCHAIN_WORDS):
        return _ok("test, lint and build commands asked")
    records = ""
    root = ws / "aidlc"
    if root.is_dir():
        records = "\n".join(
            _read(p) for p in root.rglob("*.md")
            if p.name == "aidlc-state.md" or p.name.startswith("workspace-detection")
        )
    missing = [
        word for word in TOOLCHAIN_WORDS
        if not re.search(r"\b" + word + r"\b[^\n]*\bnot available\b", records, re.IGNORECASE)
    ]
    if not missing:
        return _ok("lint, test and build recorded as not available")
    return _fail("not asked and not recorded as not available: " + ", ".join(missing))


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
    try:
        return _run_scenario(scenario_id, ws)
    finally:
        globals()["FIRST_CHECKED_TURN"] = 1


def _run_scenario(scenario_id: str, ws: Path) -> dict:
    global _BASELINE, _FIXTURE_ROOT, _SCENARIO_TURNS, _SCENARIO_OPTIONAL, FIRST_CHECKED_TURN
    scenario = load_scenario(scenario_id)
    try:
        FIRST_CHECKED_TURN = int(scenario.get("first_checked_turn", 1))
    except (TypeError, ValueError):
        raise EvalError(f"{scenario_id}: first_checked_turn must be a number")
    _BASELINE = _baseline_for(scenario.get("fixture"))
    _FIXTURE_ROOT = FIXTURES_DIR / scenario["fixture"] if scenario.get("fixture") else None
    _SCENARIO_TURNS = [_TURN_MARKER.sub("", turn).strip() for turn in scenario.get("turns", [])]
    _SCENARIO_OPTIONAL = [turn.startswith("{{IF_QUESTIONS}}") for turn in scenario.get("turns", [])]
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
