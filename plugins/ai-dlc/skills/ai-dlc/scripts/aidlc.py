#!/usr/bin/env python3
"""Deterministic helpers for the ai-dlc skill (stdlib only, Python >= 3.9, no network).

Exit codes: 0 ok, 1 check failed or state error, 2 usage error.
"""
from __future__ import annotations

import argparse
import fnmatch
import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Dict, List, Optional, Tuple

TEMPLATES_DIR = Path(__file__).resolve().parents[1] / "references" / "templates"
PHASES = ("ideation", "inception", "construction", "operation", "verification")
SPACE_SUBDIRS = ("memory", "knowledge", "codekb")
SLUG_MAX = 40

EVENTS: frozenset[str] = frozenset({
    "WORKFLOW_STARTED", "WORKFLOW_COMPLETED", "PHASE_STARTED", "PHASE_COMPLETED",
    "STAGE_STARTED", "STAGE_SKIPPED", "STAGE_COMPLETED", "GATE_PRESENTED",
    "GATE_APPROVED", "GATE_REJECTED", "DECISION_RECORDED", "QUESTION_ANSWERED",
    "SUMMARY_CONFIRMATION_RECORDED", "HUMAN_TURN", "REVIEW_REQUESTED", "REVIEW_VERDICT",
    "ARTIFACT_CREATED", "ARTIFACT_UPDATED", "SENSOR_PASSED", "SENSOR_FAILED",
    "SENSOR_OVERRIDDEN", "RULE_LEARNED", "ERROR_LOGGED", "RECOVERY_COMPLETED",
    "SCOPE_CHANGED", "EXTENSION_DECIDED",
})


class AidlcError(RuntimeError):
    """A state or filesystem problem the user must fix (exit 1)."""


class UsageError(Exception):
    """Bad command line input (exit 2)."""


# --------------------------------------------------------------------------
# Frontmatter (YAML subset: scalars, lists, lists of maps, maps of lists)
# --------------------------------------------------------------------------

_KEY_LINE = re.compile(r"^[A-Za-z_][A-Za-z0-9_-]*\s*:")


def parse_frontmatter(text: str) -> dict:
    """Parse the leading `---` block of a markdown file into a dict."""
    lines = _frontmatter_lines(text)
    value, pos = _parse_map(lines, 0, 0)
    if pos != len(lines):
        raise ValueError(f"unexpected indentation in frontmatter: {lines[pos]!r}")
    return value


def _frontmatter_lines(text: str) -> List[str]:
    lines = text.replace("\r\n", "\n").split("\n")
    if not lines or lines[0].strip() != "---":
        raise ValueError("no frontmatter block (file must start with ---)")
    for end in range(1, len(lines)):
        if lines[end].strip() == "---":
            body = lines[1:end]
            return [line for line in body if line.strip() and not line.lstrip().startswith("#")]
    raise ValueError("unterminated frontmatter block")


def _indent(line: str) -> int:
    return len(line) - len(line.lstrip(" "))


def _is_dash(line: str) -> bool:
    stripped = line.lstrip()
    return stripped == "-" or stripped.startswith("- ")


def _parse_map(lines: List[str], pos: int, indent: int) -> Tuple[dict, int]:
    result: dict = {}
    while pos < len(lines) and _indent(lines[pos]) == indent and not _is_dash(lines[pos]):
        if not _KEY_LINE.match(lines[pos].strip()):
            raise ValueError(f"expected 'key: value' in frontmatter: {lines[pos]!r}")
        key, _, rest = lines[pos].strip().partition(":")
        pos += 1
        rest = _strip_comment(rest.strip())
        if rest:
            result[key.strip()] = _inline(rest)
        else:
            result[key.strip()], pos = _parse_nested(lines, pos, indent)
    return result, pos


def _parse_nested(lines: List[str], pos: int, parent_indent: int) -> Tuple[object, int]:
    if pos >= len(lines):
        return None, pos
    nxt = lines[pos]
    child = _indent(nxt)
    if child < parent_indent or (child == parent_indent and not _is_dash(nxt)):
        return None, pos
    if _is_dash(nxt):
        return _parse_list(lines, pos, child)
    return _parse_map(lines, pos, child)


def _parse_list(lines: List[str], pos: int, indent: int) -> Tuple[list, int]:
    items: list = []
    while pos < len(lines) and _indent(lines[pos]) == indent and _is_dash(lines[pos]):
        body = lines[pos].lstrip()[1:].strip()
        if not body:
            pos += 1
            item, pos = _parse_nested(lines, pos, indent)
            items.append(item)
        elif _KEY_LINE.match(body):
            # A map item: rewrite the dash line as the map's first key, at column indent + 2.
            lines[pos] = " " * (indent + 2) + body
            item, pos = _parse_map(lines, pos, indent + 2)
            items.append(item)
        else:
            items.append(_inline(_strip_comment(body)))
            pos += 1
    return items, pos


_QUOTED_WITH_COMMENT = re.compile(r"""^('[^']*'|"[^"]*")\s*(#.*)?$""")


def _strip_comment(text: str) -> str:
    quoted = _QUOTED_WITH_COMMENT.match(text)
    if quoted:
        return quoted.group(1)
    if text[:1] in ("'", '"'):
        return text
    return re.split(r"\s+#", text, maxsplit=1)[0].rstrip()


def _inline(text: str) -> object:
    if text.startswith("[") and text.endswith("]"):
        inner = text[1:-1].strip()
        return [_scalar(part) for part in inner.split(",")] if inner else []
    return _scalar(text)


def _scalar(text: str) -> object:
    text = text.strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ("'", '"'):
        return text[1:-1]
    lowered = text.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered in ("", "null", "~"):
        return None
    if re.fullmatch(r"-?\d+", text):
        return int(text)
    return text


# --------------------------------------------------------------------------
# Time and small file helpers
# --------------------------------------------------------------------------

def now() -> str:
    """Current UTC time as YYYY-MM-DDTHH:MM:SSZ."""
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="\n") as handle:
        handle.write(text)


def _read_text(path: Path) -> str:
    try:
        return path.read_bytes().decode("utf-8")
    except UnicodeDecodeError as exc:
        raise AidlcError(f"{path}: not valid UTF-8 ({exc.reason} at byte {exc.start})") from exc


def _render_template(name: str, values: Dict[str, str]) -> str:
    text = _read_text(TEMPLATES_DIR / name)
    for key, value in values.items():
        text = text.replace("{{" + key + "}}", value)
    return text


# --------------------------------------------------------------------------
# Intent init and cursors
# --------------------------------------------------------------------------

_SPACE_NAME = re.compile(r"^[a-z0-9][a-z0-9_-]*$")


def slugify(label: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", label.lower())[:SLUG_MAX].strip("-")
    if not slug:
        raise AidlcError(f"label {label!r} yields an empty slug")
    return slug


def init_intent(root: Path, label: str, scope: str, space: str = "default",
                today: Optional[date] = None) -> Path:
    """Create the aidlc tree for one intent and point both cursors at it."""
    if not _SPACE_NAME.match(space):
        raise AidlcError(f"invalid space name {space!r}")
    if not scope.strip() or "\n" in scope:
        raise AidlcError("scope must be a single non-empty line")
    if any(ord(ch) < 32 or ord(ch) == 127 for ch in label):
        raise AidlcError("label must not contain a newline or other control characters")
    today = today or datetime.now(timezone.utc).date()
    aidlc_dir = Path(root) / "aidlc"
    space_dir = aidlc_dir / "spaces" / space
    intent_name = f"{today.strftime('%y%m%d')}-{slugify(label)}"
    intent = space_dir / "intents" / intent_name
    if intent.exists():
        raise AidlcError(f"intent already exists: {intent}")

    for sub in SPACE_SUBDIRS:
        (space_dir / sub).mkdir(parents=True, exist_ok=True)
    intent.mkdir(parents=True)
    for phase in PHASES:
        (intent / phase).mkdir()
    _write(intent / "aidlc-state.md", _render_template("aidlc-state.md", {
        "label": label.strip(), "scope": scope.strip(), "created_at": now(),
    }))
    _write(intent / "audit.md", _render_template("audit.md", {}))
    _write(intent / "memory.md", "")
    _write(space_dir / "active-intent", f"intents/{intent_name}\n")
    _write(aidlc_dir / "active-space", f"{space}\n")
    return intent


def resolve_intent(root: Path) -> Path:
    """Return the active intent directory from the two cursors."""
    aidlc_dir = Path(root) / "aidlc"
    space_file = aidlc_dir / "active-space"
    if not space_file.is_file():
        raise AidlcError(f"no active space: {space_file} is missing (run init first)")
    space = space_file.read_text(encoding="utf-8").strip()
    if not _SPACE_NAME.match(space):
        raise AidlcError(f"invalid space name in {space_file}: {space!r}")
    cursor = aidlc_dir / "spaces" / space / "active-intent"
    if not cursor.is_file():
        raise AidlcError(f"no active intent: {cursor} is missing (run init first)")
    relative = cursor.read_text(encoding="utf-8").strip()
    if not relative:
        raise AidlcError(f"active intent cursor is empty: {cursor}")
    if Path(relative).is_absolute() or ".." in Path(relative).parts:
        raise AidlcError(f"active intent must be a path inside the space (no '..' or absolute path): {relative!r}")
    intent = aidlc_dir / "spaces" / space / relative
    if not intent.is_dir():
        raise AidlcError(f"active intent directory is missing: {intent}")
    return intent


# --------------------------------------------------------------------------
# Append-only audit log
# --------------------------------------------------------------------------

_TIMESTAMP = re.compile(r"\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z")
_AUDIT_HEADER = re.compile(r"^## (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z) \| ([A-Z_]+)(?: \| (.*))?$")
_FIELD = re.compile(r"([A-Za-z_][A-Za-z0-9_]*)=(.*?)(?=\s+[A-Za-z_][A-Za-z0-9_]*=|\s*$)")
_FIELD_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")
_KEY_LIKE_IN_VALUE = re.compile(r"\s[A-Za-z_][A-Za-z0-9_]*=")


@dataclass
class AuditEntry:
    ts: str
    event: str
    fields: dict = field(default_factory=dict)
    verbatim: str = ""


def _render_field_value(key: str, value: str) -> str:
    if not _FIELD_KEY.match(key):
        raise ValueError(f"invalid field name: {key!r}")
    if "\n" in value or "\r" in value:
        raise ValueError(f"field {key} must be a single line")
    if _KEY_LIKE_IN_VALUE.search(" " + value):
        raise ValueError(f"field {key} must not contain 'name=' text")
    return f"{key}={value}"


def _verbatim_lines(verbatim: str) -> List[str]:
    body = verbatim.replace("\r\n", "\n").strip("\n")
    if not body:
        return []
    return [">" if line == "" else f"> {line}" for line in body.split("\n")]


def audit_append(audit: Path, event: str, fields: Dict[str, str],
                 verbatim: Optional[str] = None, ts: Optional[str] = None) -> None:
    """Append one entry. Existing bytes are never rewritten."""
    if event not in EVENTS:
        raise ValueError(f"unknown event: {event}")
    stamp = ts or now()
    if not _TIMESTAMP.fullmatch(stamp):
        raise ValueError(f"timestamp must be YYYY-MM-DDTHH:MM:SSZ, got {stamp!r}")
    header = f"## {stamp} | {event}"
    if fields:
        header += " | " + " ".join(_render_field_value(k, v) for k, v in fields.items())
    lines = [header] + (_verbatim_lines(verbatim) if verbatim else [])
    payload = ("\n".join(lines) + "\n").encode("utf-8")

    prefix = b""
    if audit.is_file() and audit.stat().st_size > 0:
        with open(audit, "rb") as handle:
            handle.seek(-1, 2)
            if handle.read(1) != b"\n":
                prefix = b"\n"
    with open(audit, "ab") as handle:
        handle.write(prefix + payload)


def read_audit(audit: Path) -> List[AuditEntry]:
    """Parse entries; accepts LF and CRLF line endings."""
    text = _read_text(audit).replace("\r\n", "\n")
    entries: List[AuditEntry] = []
    current: Optional[AuditEntry] = None
    quoted: List[str] = []
    for line in text.split("\n"):
        match = _AUDIT_HEADER.match(line)
        if match:
            current = AuditEntry(match.group(1), match.group(2), _parse_fields(match.group(3) or ""))
            entries.append(current)
            quoted = []
        elif current is not None and line.startswith(">"):
            quoted.append(_unquote(line))
            current.verbatim = "\n".join(quoted)
        else:
            current = None
    return entries


def _unquote(line: str) -> str:
    if line == ">":
        return ""
    return line[2:] if line.startswith("> ") else line[1:]


def _parse_fields(text: str) -> dict:
    return {m.group(1): m.group(2) for m in _FIELD.finditer(text)}


# --------------------------------------------------------------------------
# Redaction of verbatim records (shared with hook_human_turn.py)
# --------------------------------------------------------------------------

REDACTED = "[REDACTED]"

_PRIVATE_KEY_BLOCK = re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)
_URL_PASSWORD = re.compile(r"(\b[A-Za-z][A-Za-z0-9+.-]*://[^\s:/@]+:)([^\s@/]+)(?=@)")
_KEY_VALUE = re.compile(
    r"(?i)((?<![A-Za-z0-9])(?:passwords?|passwd|pwd|passphrase|secrets?|tokens?|api[_ -]?keys?|access[_ -]?keys?|"
    r"secret[_ -]?keys?|private[_ -]?keys?|client[_ -]?secrets?|auth[_ -]?tokens?|credentials?)\s*[:=]\s*[\"'`]?)"
    r"([^\s\"'`,;]+)"
)
_KEY_PHRASE = re.compile(
    r"(?i)(\b(?:password|passwd|passphrase|secret|token|api key|access key|private key)\s+is\s+[\"'`]?)"
    r"([^\s\"'`,;!?]+)"
)
_BEARER = re.compile(r"(?i)(\bbearer\s+)[A-Za-z0-9._~+/=-]{16,}")
_TOKEN_SHAPE = re.compile(
    r"\b(?:gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}|xox[abposr]-[A-Za-z0-9-]{10,}|"
    r"AKIA[0-9A-Z]{16}|sk-[A-Za-z0-9_-]{20,})"
)
_ACCOUNT = re.compile(
    r"(?i)(\b(?:card|account|acct|iban|routing)(?:\s+(?:number|no\.?|num))?\s*(?:is\s+|[:=#]\s*|\s+))"
    r"(\d(?:[ -]?\d){5,})(?!\d)"
)
_DIGIT_RUN = re.compile(r"\b\d(?:[ -]?\d){11,18}\b")


def _looks_secret(value: str) -> bool:
    return any(ch.isdigit() for ch in value) or len(value) >= 16


def _luhn_ok(digits: str) -> bool:
    total = 0
    for index, ch in enumerate(reversed(digits)):
        n = int(ch)
        if index % 2 == 1:
            n *= 2
            if n > 9:
                n -= 9
        total += n
    return total % 10 == 0


def _card_run(match: re.Match) -> str:
    digits = re.sub(r"\D", "", match.group(0))
    return REDACTED if 13 <= len(digits) <= 19 and _luhn_ok(digits) else match.group(0)


def _phrase(match: re.Match) -> str:
    return match.group(1) + (REDACTED if _looks_secret(match.group(2)) else match.group(2))


_MASK_VARIANT = re.compile(r"\[(?:REDACTED|MASKED)\b[^\]\n]{0,120}\]", re.IGNORECASE)


def redact(text: str) -> str:
    """Return the text with credential-like values replaced by [REDACTED]; other words stay as typed.

    A mask someone already wrote in another form (`[REDACTED: token]`, `[masked]`) becomes the
    standard `[REDACTED]` token, so every record uses one form.
    """
    text = _MASK_VARIANT.sub(REDACTED, text)
    text = _PRIVATE_KEY_BLOCK.sub(REDACTED, text)
    text = _URL_PASSWORD.sub(lambda m: m.group(1) + REDACTED, text)
    text = _KEY_VALUE.sub(lambda m: m.group(1) + REDACTED, text)
    text = _KEY_PHRASE.sub(_phrase, text)
    text = _BEARER.sub(lambda m: m.group(1) + REDACTED, text)
    text = _TOKEN_SHAPE.sub(REDACTED, text)
    text = _ACCOUNT.sub(lambda m: m.group(1) + REDACTED, text)
    return _DIGIT_RUN.sub(_card_run, text)


# --------------------------------------------------------------------------
# Stages, state, next-stage rule and gate validation
# --------------------------------------------------------------------------

STAGE_GLOB = "references/stages/**/*.md"
INITIALIZATION_PHASE = "initialization"
MARKS = (" ", "-", "?", "R", "x", "S")
OPEN_MARKS = (" ", "-", "?", "R")
RESUME_MARKS = ("-", "?", "R")
MARK_LABELS = {
    " ": "pending", "-": "in progress", "?": "awaiting human",
    "R": "in review", "x": "approved", "S": "skipped",
}
DEFAULT_SKILL_DIR = Path(__file__).resolve().parents[1]


@dataclass
class Stage:
    slug: str
    phase: Optional[str] = None
    order: Tuple[int, int] = (0, 0)
    execution: Optional[str] = None
    condition: Optional[str] = None
    lead_agent: Optional[str] = None
    support_agents: List[str] = field(default_factory=list)
    mode: Optional[str] = None
    reviewer: Optional[str] = None
    review_class: Optional[str] = None
    summary_confirmation: Optional[bool] = None
    for_each: Optional[str] = None
    produces: List[str] = field(default_factory=list)
    optional_produces: List[str] = field(default_factory=list)
    consumes: List[dict] = field(default_factory=list)
    requires_stage: List[str] = field(default_factory=list)
    sensors: List[str] = field(default_factory=list)
    scopes: List[str] = field(default_factory=list)
    required_sections: Dict[str, List[str]] = field(default_factory=dict)


@dataclass
class State:
    scope: Optional[str] = None
    depth: Optional[str] = None
    marks: Dict[str, str] = field(default_factory=dict)
    units: Dict[str, Dict[str, str]] = field(default_factory=dict)
    extensions: Dict[str, bool] = field(default_factory=dict)


def _opt_str(value: object) -> Optional[str]:
    return None if value is None else str(value)


def _str_list(value: object) -> List[str]:
    if value is None:
        return []
    if isinstance(value, list):
        return [str(item) for item in value]
    return [str(value)]


def _parse_order(value: object, path: Path) -> Tuple[int, int]:
    if not isinstance(value, str) or not re.fullmatch(r"\d+\.\d+", value):
        raise AidlcError(f'{path}: order must look like "2.3", got {value!r}')
    major, minor = value.split(".")
    return int(major), int(minor)


def _stage_from_file(path: Path) -> Stage:
    try:
        fm = parse_frontmatter(_read_text(path))
    except ValueError as exc:
        raise AidlcError(f"{path}: {exc}") from exc
    sections = fm.get("required_sections") or {}
    return Stage(
        slug=str(fm.get("slug") or path.stem),
        phase=_opt_str(fm.get("phase")),
        order=_parse_order(fm.get("order"), path),
        execution=_opt_str(fm.get("execution")),
        condition=_opt_str(fm.get("condition")),
        lead_agent=_opt_str(fm.get("lead_agent")),
        support_agents=_str_list(fm.get("support_agents")),
        mode=_opt_str(fm.get("mode")),
        reviewer=_opt_str(fm.get("reviewer")),
        review_class=_opt_str(fm.get("review_class")),
        summary_confirmation=fm.get("summary_confirmation"),
        for_each=_opt_str(fm.get("for_each")),
        produces=_str_list(fm.get("produces")),
        optional_produces=_str_list(fm.get("optional_produces")),
        consumes=list(fm.get("consumes") or []),
        requires_stage=_str_list(fm.get("requires_stage")),
        sensors=_str_list(fm.get("sensors")),
        scopes=_str_list(fm.get("scopes")),
        required_sections={str(k): _str_list(v) for k, v in sections.items()},
    )


def load_stages(skill_dir: Path) -> List[Stage]:
    """Read every stage file under references/stages/ and sort them by `order`."""
    base = Path(skill_dir)
    stages = [_stage_from_file(path) for path in sorted(base.glob(STAGE_GLOB))]
    seen: set = set()
    for stage in stages:
        if stage.slug in seen:
            raise AidlcError(f"duplicate stage slug: {stage.slug}")
        seen.add(stage.slug)
    return sorted(stages, key=lambda s: (s.order, s.slug))


_HEADING = re.compile(r"^## (.+?)\s*$")
_SCOPE_LINE = re.compile(r"^- Scope:\s*(.*?)\s*$")
_DEPTH_LINE = re.compile(r"^- Depth:\s*(.*?)\s*$")
_STAGE_LINE = re.compile(r"^- \[([^\]]*)\]\s+(\S+)\s*$")
_UNIT_LINE = re.compile(r"^- ([^:\s][^:]*):(.*)$")
_UNIT_MARK = re.compile(r"([^\s=\[]+)=\[([^\]]*)\]")


def _sections(text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {}
    current: Optional[List[str]] = None
    for line in text.split("\n"):
        heading = _HEADING.match(line)
        if heading:
            current = sections.setdefault(heading.group(1), [])
        elif current is not None:
            current.append(line)
    return sections


def read_state(path: Path) -> State:
    """Parse aidlc-state.md (LF or CRLF)."""
    text = _read_text(Path(path)).replace("\r\n", "\n")
    sections = _sections(text)
    state = State()
    for line in sections.get("Scope Configuration", []):
        scope = _SCOPE_LINE.match(line)
        depth = _DEPTH_LINE.match(line)
        if scope:
            state.scope = scope.group(1) or None
        elif depth:
            state.depth = depth.group(1) or None
    for line in sections.get("Stage Progress", []):
        match = _STAGE_LINE.match(line)
        if match:
            state.marks[match.group(2)] = match.group(1)
    for line in sections.get("Unit Progress", []):
        match = _UNIT_LINE.match(line)
        if match:
            state.units[match.group(1).strip()] = {
                slug: mark for slug, mark in _UNIT_MARK.findall(match.group(2))
            }
    for line in sections.get("Extensions", []):
        if not line.lstrip().startswith("|"):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if len(cells) >= 2 and cells[1].lower() in ("yes", "no"):
            state.extensions[cells[0]] = cells[1].lower() == "yes"
    return state


def _ordered(stages: List[Stage]) -> List[Stage]:
    return sorted(stages, key=lambda s: (s.order, s.slug))


def _in_scope(stage: Stage, state: State) -> bool:
    return state.scope is not None and state.scope in stage.scopes


def _requirement_met(req: str, by_slug: Dict[str, Stage], state: State) -> bool:
    # A stage outside the scope counts as [S].
    if not _in_scope(by_slug[req], state):
        return True
    return state.marks.get(req) in ("x", "S")


def next_stage(stages: List[Stage], state: State) -> Optional[str]:
    """Return the slug of the next stage to run, or None.

    Open stages (`[-]`, `[?]`, `[R]` before `[ ]`) come first; a stage is ready when every
    requirement is `[x]` or `[S]` (or out of scope).
    """
    ordered = _ordered(stages)
    by_slug = {stage.slug: stage for stage in ordered}
    scoped = [stage for stage in ordered if _in_scope(stage, state)]
    for stage in scoped:
        for req in stage.requires_stage:
            if req not in by_slug:
                raise AidlcError(f"stage {stage.slug} requires unknown stage {req}")
    ready = [
        stage for stage in scoped
        if state.marks.get(stage.slug, " ") in OPEN_MARKS
        and all(_requirement_met(req, by_slug, state) for req in stage.requires_stage)
    ]
    for stage in ready:
        if state.marks.get(stage.slug, " ") in RESUME_MARKS:
            return stage.slug
    return ready[0].slug if ready else None


def _next_line(stages: List[Stage], state: State,
               approved_units: Optional[set] = None) -> Optional[str]:
    """The next stage (with `unit=<u>` for a per-unit stage). When `approved_units` (a set of
    (stage, unit) pairs with GATE_APPROVED) is given, a unit marked [x] without its approval is
    not done."""
    slug = next_stage(stages, state)
    if slug is None:
        return None
    stage = {s.slug: s for s in stages}[slug]
    if stage.for_each == "unit":
        for unit, marks in state.units.items():
            mark = marks.get(slug)
            if mark == "x" and approved_units is not None and stage.phase != INITIALIZATION_PHASE \
                    and (slug, unit) not in approved_units:
                return f"{slug} unit={unit}"
            if mark not in ("x", "S"):
                return f"{slug} unit={unit}"
    return slug


def _check_known_scope(stages: List[Stage], state: State) -> None:
    known = sorted({scope for stage in stages for scope in stage.scopes})
    if state.scope is not None and known and state.scope not in known:
        raise AidlcError(f"unknown scope {state.scope!r} in the state; valid scopes: {', '.join(known)}")


def gate_approval_problem(before: list, slug: str, unit: Optional[str]) -> Optional[str]:
    """Why a GATE_APPROVED for (slug, unit) after the entries `before` is invalid, or None when it is valid.

    It must close the latest GATE_PRESENTED for the same (stage, unit), with a HUMAN_TURN between
    them, and that presentation must not already be closed by another approval.
    """
    unit = unit or None
    presented = [
        j for j, e in enumerate(before)
        if e.event == "GATE_PRESENTED" and e.fields.get("stage") == slug and (e.fields.get("unit") or None) == unit
    ]
    if not presented:
        return "GATE_APPROVED without GATE_PRESENTED"
    window = before[presented[-1] + 1:]
    if any(
        e.event == "GATE_APPROVED" and e.fields.get("stage") == slug and (e.fields.get("unit") or None) == unit
        for e in window
    ):
        return "second GATE_APPROVED on the same GATE_PRESENTED"
    if not any(e.event == "HUMAN_TURN" for e in window):
        return "GATE_APPROVED without HUMAN_TURN after the last GATE_PRESENTED"
    return None


def validate_state(stages: List[Stage], state: State, audit: object) -> List[str]:
    """Return findings for the state against the audit log (empty list means consistent).

    `audit` is a path to audit.md or the list returned by read_audit.
    Stages in the initialization phase have no gate and are skipped by rules (b) and (c).
    """
    if state.scope is None:
        return ["state has no scope (Scope Configuration is missing)"]
    known_scopes = sorted({scope for stage in stages for scope in stage.scopes})
    if known_scopes and state.scope not in known_scopes:
        return [f"unknown scope {state.scope} (valid scopes: {', '.join(known_scopes)})"]
    entries = read_audit(Path(audit)) if isinstance(audit, (str, Path)) else list(audit)
    ordered = _ordered(stages)
    by_slug = {stage.slug: stage for stage in ordered}

    def gated(slug: str) -> bool:
        stage = by_slug.get(slug)
        return stage is None or stage.phase != INITIALIZATION_PHASE

    errors: List[str] = []
    # (a) invalid marks
    for slug, mark in state.marks.items():
        if mark not in MARKS:
            errors.append(f"{slug}: invalid mark [{mark}]")
    for unit, marks in state.units.items():
        for slug, mark in marks.items():
            if mark not in MARKS:
                errors.append(f"unit {unit}: {slug}: invalid mark [{mark}]")

    approved = {e.fields.get("stage") for e in entries if e.event == "GATE_APPROVED"}
    # (b) [x] needs GATE_APPROVED for the stage
    for slug, mark in state.marks.items():
        if mark == "x" and gated(slug) and slug not in approved:
            errors.append(f"{slug}: [x] without GATE_APPROVED stage={slug}")
    approved_units = {(e.fields.get("stage"), e.fields.get("unit")) for e in entries if e.event == "GATE_APPROVED"}
    for unit, marks in state.units.items():
        for slug, mark in marks.items():
            if mark == "x" and gated(slug) and (slug, unit) not in approved_units:
                errors.append(f"unit {unit}: {slug}: [x] without GATE_APPROVED stage={slug} unit={unit}")
    # (c) each GATE_APPROVED pairs with the latest GATE_PRESENTED for the same (stage, unit).
    # A HUMAN_TURN must lie between that presentation and the approval, and the presentation
    # may be closed by only one approval.
    for i, entry in enumerate(entries):
        slug = entry.fields.get("stage")
        if entry.event != "GATE_APPROVED" or not slug or not gated(slug):
            continue
        unit = entry.fields.get("unit") or None
        label = f"{slug} unit={unit}" if unit else slug
        problem = gate_approval_problem(entries[:i], slug, unit)
        if problem:
            errors.append(f"{label}: {problem}")
    # (d) outside the scope the mark must be [S]
    for stage in ordered:
        mark = state.marks.get(stage.slug)
        if not _in_scope(stage, state) and mark is not None and mark != "S":
            errors.append(f"{stage.slug}: outside scope {state.scope} but marked [{mark}], expected [S]")
    return errors


# --------------------------------------------------------------------------
# Document sensors (deterministic checks on Markdown artifacts)
# --------------------------------------------------------------------------

_HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
_FENCE_OPEN = re.compile(r"^ {0,3}(`{3,}|~{3,})")
_MD_HEADING = re.compile(r"^ {0,3}(#{1,6})[ \t]+(.+?)(?:[ \t]+#+)?[ \t]*$")
_ARTIFACT_ID = re.compile(r"\b(?:NFR|FR|US|UC|UNIT)-\d{3}\b")
_UNIT_ID = re.compile(r"\bUNIT-\d{3}\b")
_DEPENDS_LINE = re.compile(r"^\s*[-*]\s+(UNIT-\d{3})\s+depends_on:(.*)$")
# An ID in definition position: heading text, list item, or first cell of a table row.
_DEFINITION_LINE = re.compile(
    r"^\s*(?:#{1,6}[ \t]+|[-*+][ \t]+|\d+[.)][ \t]+|\|[ \t]*)(?:\*\*|__)?"
    r"((?:NFR|FR|US|UC|UNIT)-\d{3})\b"
)
_SOURCE_TAG = re.compile(r"\[source:\s*\S[^\]]*\]", re.IGNORECASE)
_ASSUMPTION_TAG = re.compile(r"\[assumption\]", re.IGNORECASE)
_QUESTION_HEADING = re.compile(r"^ {0,3}#{1,6}[ \t]+(Question\b.*?)[ \t]*$", re.IGNORECASE)
_ANSWER_LINE = re.compile(r"^\s*\[Answer\]:(.*)$", re.IGNORECASE)
# A lone leading letter is an answer option (B, b) only when a delimiter follows. A bare space
# is not a delimiter, so Portuguese words such as "a" or "e" in free text are left alone.
_LEADING_LETTER = re.compile(r"^([a-zA-Z])(?=$|[).:,]|\s+[-\u2013\u2014]\s)")
SNIPPET_MAX = 60


def _without_comments(text: str) -> str:
    return _HTML_COMMENT.sub("", text.replace("\r\n", "\n"))


def _document_lines(text: str) -> List[Tuple[str, bool]]:
    """Return (line, in_code) pairs; HTML comments are removed, fence lines are in_code."""
    fence: Optional[str] = None
    lines: List[Tuple[str, bool]] = []
    for line in _without_comments(text).split("\n"):
        if fence is None:
            opened = _FENCE_OPEN.match(line)
            if opened:
                fence = opened.group(1)
                lines.append((line, True))
            else:
                lines.append((line, False))
            continue
        lines.append((line, True))
        stripped = line.strip()
        if stripped and set(stripped) == {fence[0]} and len(stripped) >= len(fence):
            fence = None
    return lines


def _md_sections(text: str) -> List[Tuple[int, str, List[Tuple[str, bool]]]]:
    """Return (level, title, body) for every heading.

    A body runs until the next heading of the same or a higher level; deeper headings
    are part of it, separated by a blank line so their paragraphs stay apart.
    """
    segments: List[Tuple[int, str, List[Tuple[str, bool]]]] = []
    for line, in_code in _document_lines(text):
        heading = None if in_code else _MD_HEADING.match(line)
        if heading:
            segments.append((len(heading.group(1)), heading.group(2).strip(), []))
        elif segments:
            segments[-1][2].append((line, in_code))
    sections = []
    for index, (level, title, own) in enumerate(segments):
        body = list(own)
        for deeper_level, _, deeper_own in segments[index + 1:]:
            if deeper_level <= level:
                break
            body.append(("", False))
            body.extend(deeper_own)
        sections.append((level, title, body))
    return sections


def _named_bodies(text: str, name: str) -> List[List[Tuple[str, bool]]]:
    wanted = name.strip().casefold()
    return [body for _, title, body in _md_sections(text) if title.casefold() == wanted]


def _has_content(body: List[Tuple[str, bool]]) -> bool:
    return any(line.strip() for line, _ in body)


def _paragraphs(body: List[Tuple[str, bool]]) -> List[str]:
    """Blocks of text lines separated by blank lines or code fences (a list block is one block)."""
    paragraphs: List[str] = []
    current: List[str] = []
    for line, in_code in body:
        if in_code or not line.strip():
            if current:
                paragraphs.append(" ".join(current))
                current = []
        else:
            current.append(line.strip())
    if current:
        paragraphs.append(" ".join(current))
    return paragraphs


def _snippet(text: str) -> str:
    return text if len(text) <= SNIPPET_MAX else text[:SNIPPET_MAX - 3] + "..."


def _unique(findings: List[str]) -> List[str]:
    return list(dict.fromkeys(findings))


def sensor_required_sections(artifact: Path, sections: List[str]) -> List[str]:
    """Findings for headings that are missing or whose body has no text (comments do not count)."""
    text = _read_text(Path(artifact))
    findings: List[str] = []
    for name in sections:
        bodies = _named_bodies(text, name)
        if not bodies:
            findings.append(f'missing section: "{name}"')
        elif not any(_has_content(body) for body in bodies):
            findings.append(f'empty section: "{name}"')
    return findings


def _defined_ids(path: Path) -> List[str]:
    """IDs in definition position (not code, not prose references) of one upstream file."""
    found: List[str] = []
    for line, in_code in _document_lines(_read_text(path)):
        match = None if in_code else _DEFINITION_LINE.match(line)
        if match:
            found.append(match.group(1))
    return found


def sensor_upstream_coverage(artifact: Path, upstream: List[Path]) -> List[str]:
    """Findings for every requirement, story, use case or unit ID defined upstream but never cited."""
    cited = set(_ARTIFACT_ID.findall(_without_comments(_read_text(Path(artifact)))))
    defined: Dict[str, str] = {}
    for path in upstream:
        for found in _defined_ids(Path(path)):
            defined.setdefault(found, Path(path).name)
    return [
        f"not cited: {ident} (from {source})"
        for ident, source in sorted(defined.items())
        if ident not in cited
    ]


def _records(data: dict, key: str) -> List[dict]:
    records = data.get(key)
    if records is None:
        return []
    if not isinstance(records, list) or not all(isinstance(item, dict) for item in records):
        raise AidlcError(f'traceability key "{key}" must be a list of objects')
    return records


def _trace_id(record: dict, key: str) -> str:
    value = record.get(key)
    if not isinstance(value, str) or not value:
        raise AidlcError(f'traceability record needs a non-empty string "{key}", got {value!r}')
    return value


def _trace_refs(record: dict, key: str) -> List[str]:
    value = record.get(key)
    if value is None:
        return []
    if not isinstance(value, list) or not all(isinstance(ref, str) for ref in value):
        raise AidlcError(f'traceability "{key}" of {record.get("id")!r} must be a list of strings')
    return value


def sensor_traceability(trace_json: Path) -> List[str]:
    """Findings for requirements without a story, stories without a unit, and dangling references."""
    try:
        data = json.loads(_read_text(Path(trace_json)))
    except ValueError as exc:
        raise AidlcError(f"{trace_json}: invalid JSON: {exc}") from exc
    if not isinstance(data, dict):
        raise AidlcError(f"{trace_json}: top level must be an object")
    requirements = _records(data, "requirements")
    stories = _records(data, "stories")
    units = _records(data, "units")
    story_ids = {_trace_id(story, "id") for story in stories}
    unit_ids = {_trace_id(unit, "id") for unit in units}

    findings: List[str] = []
    for req in requirements:
        linked_stories = _trace_refs(req, "stories")
        linked_units = _trace_refs(req, "units")
        findings += [f"ORPHAN:{ref}" for ref in linked_stories if ref not in story_ids]
        findings += [f"ORPHAN:{ref}" for ref in linked_units if ref not in unit_ids]
        # A requirement is covered by an existing story or, when no story exists, by an existing unit.
        covered = any(ref in story_ids for ref in linked_stories) or any(
            ref in unit_ids for ref in linked_units)
        if not covered:
            findings.append(f"GAP:{_trace_id(req, 'id')}")
    for story in stories:
        linked = _trace_refs(story, "units")
        findings += [f"ORPHAN:{ref}" for ref in linked if ref not in unit_ids]
        if not any(ref in unit_ids for ref in linked):
            findings.append(f"GAP:{_trace_id(story, 'id')}")
    return _unique(findings)


def sensor_claim_sources(artifact: Path, sections: List[str]) -> List[str]:
    """Findings for paragraphs of the named sections that carry neither [source: ...] nor [assumption]."""
    text = _read_text(Path(artifact))
    findings: List[str] = []
    for name in sections:
        bodies = _named_bodies(text, name)
        if not bodies:
            findings.append(f'missing section: "{name}"')
        for body in bodies:
            for paragraph in _paragraphs(body):
                if not (_SOURCE_TAG.search(paragraph) or _ASSUMPTION_TAG.search(paragraph)):
                    findings.append(f'untagged paragraph in "{name}": {_snippet(paragraph)}')
    return _unique(findings)


def sensor_unit_dag(units_md: Path) -> List[str]:
    """Findings for undefined dependencies (ORPHAN) and dependency cycles (CYCLE)."""
    graph: Dict[str, List[str]] = {}
    for line, in_code in _document_lines(_read_text(Path(units_md))):
        match = None if in_code else _DEPENDS_LINE.match(line)
        if not match:
            continue
        deps = graph.setdefault(match.group(1), [])
        deps.extend(dep for dep in _UNIT_ID.findall(match.group(2)) if dep not in deps)

    findings = [
        f"ORPHAN:{dep}"
        for unit in graph
        for dep in graph[unit]
        if dep not in graph
    ]

    on_stack: List[str] = []
    done: set = set()

    def visit(node: str) -> None:
        on_stack.append(node)
        for dep in graph.get(node, []):
            if dep in on_stack:
                cycle = on_stack[on_stack.index(dep):] + [dep]
                findings.append("CYCLE:" + "->".join(cycle))
            elif dep not in done:
                visit(dep)
        on_stack.pop()
        done.add(node)

    for unit in graph:
        if unit not in done:
            visit(unit)
    return _unique(findings)


def _normalize_answer(value: str) -> str:
    match = _LEADING_LETTER.match(value)
    if match:
        return match.group(1).upper() + value[1:]
    return value


def _unique_key(answers: Dict[str, Optional[str]], base: str) -> str:
    """Keep repeated question headings apart: the second 'Q' becomes 'Q (2)', then 'Q (3)'."""
    key, number = base, 2
    while key in answers:
        key = f"{base} ({number})"
        number += 1
    return key


def parse_answers(questions_md: Path) -> Dict[str, Optional[str]]:
    """Map each `Question` heading text to its first non-empty [Answer] (None when empty).

    Any other heading ends the current question, so an [Answer] under `## Notes` is ignored.
    """
    answers: Dict[str, Optional[str]] = {}
    current: Optional[str] = None
    for line, in_code in _document_lines(_read_text(Path(questions_md))):
        if in_code:
            continue
        heading = _QUESTION_HEADING.match(line)
        if heading:
            current = _unique_key(answers, heading.group(1))
            answers[current] = None
            continue
        if _MD_HEADING.match(line):
            current = None
            continue
        answer = _ANSWER_LINE.match(line) if current is not None else None
        if answer and answers[current] is None:
            value = answer.group(1).strip()
            answers[current] = _normalize_answer(value) if value else None
    return answers


# --------------------------------------------------------------------------
# Assessment Risk Score (ARS)
# --------------------------------------------------------------------------

ARS_WEIGHTS = (0.20, 0.30, 0.25, 0.15, 0.10)
ARS_FACTOR_NAMES = ("iae", "csu", "ve", "r", "ua")
ARS_BANDS: Tuple[Tuple[int, str], ...] = (
    (20, "near-direct"), (40, "focused"), (60, "standard"), (80, "comprehensive"), (100, "full-ceremony"),
)


def ars(iae: float, csu: float, ve: float, r: float, ua: float) -> Tuple[int, str]:
    """Return (score, band) for five factors in [0, 1]; ValueError for anything else."""
    values = [float(value) for value in (iae, csu, ve, r, ua)]
    for name, value in zip(ARS_FACTOR_NAMES, values):
        if not 0.0 <= value <= 1.0:
            raise ValueError(f"ARS factor {name} must be in [0, 1], got {value:g}")
    iae, csu, ve, r, ua = values
    score = round(100 * (0.20 * iae + 0.30 * csu + 0.25 * ve + 0.15 * r + 0.10 * ua))
    for limit, label in ARS_BANDS:
        if score <= limit:
            return score, label
    return score, ARS_BANDS[-1][1]


# --------------------------------------------------------------------------
# Code knowledge base: snapshot and diff of a repository
# --------------------------------------------------------------------------

CODEKB_SKIP_DIRS = frozenset({".git", "aidlc", ".superpowers", "node_modules", "__pycache__"})
_HASH_CHUNK = 1 << 16


def _gitignore_patterns(repo: Path) -> List[str]:
    """Simple .gitignore lines only: names, `dir/`, `*.ext`, anchored paths. Negations are ignored."""
    path = repo / ".gitignore"
    if not path.is_file():
        return []
    patterns = []
    for line in _read_text(path).replace("\r\n", "\n").split("\n"):
        pattern = line.strip()
        if pattern and not pattern.startswith(("#", "!")):
            patterns.append(pattern)
    return patterns


def _excluded(rel: str, is_dir: bool, patterns: List[str]) -> bool:
    name = rel.rsplit("/", 1)[-1]
    if is_dir and name in CODEKB_SKIP_DIRS:
        return True
    for pattern in patterns:
        dir_only = pattern.endswith("/")
        if dir_only and not is_dir:
            continue
        body = pattern.strip("/")
        anchored = pattern.startswith("/") or "/" in body
        if fnmatch.fnmatchcase(rel if anchored else name, body):
            return True
    return False


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for chunk in iter(lambda: handle.read(_HASH_CHUNK), b""):
            digest.update(chunk)
    return digest.hexdigest()


def codekb_snapshot(repo: Path) -> Dict[str, str]:
    """Map each file's relative POSIX path to its sha256, keys sorted."""
    repo = Path(repo)
    if not repo.is_dir():
        raise AidlcError(f"repo is not a directory: {repo}")
    patterns = _gitignore_patterns(repo)
    snapshot: Dict[str, str] = {}
    for dirpath, dirnames, filenames in os.walk(repo):
        here = Path(dirpath)
        dirnames[:] = [
            name for name in dirnames
            if not _excluded((here / name).relative_to(repo).as_posix(), True, patterns)
        ]
        for name in filenames:
            path = here / name
            rel = path.relative_to(repo).as_posix()
            if path.is_file() and not _excluded(rel, False, patterns):
                snapshot[rel] = _sha256(path)
    return dict(sorted(snapshot.items()))


def _load_snapshot(path: Path) -> Dict[str, str]:
    try:
        data = json.loads(_read_text(path))
    except ValueError as exc:
        raise AidlcError(f"{path}: not a codekb snapshot ({exc})") from exc
    if not isinstance(data, dict) or not all(
        isinstance(key, str) and isinstance(value, str) for key, value in data.items()
    ):
        raise AidlcError(f"{path}: snapshot must be an object of path to sha256 strings")
    return data


def codekb_diff(repo: Path, snapshot_json: Path) -> Dict[str, List[str]]:
    """Compare the repository now with a saved snapshot: added, removed and changed paths."""
    previous = _load_snapshot(Path(snapshot_json))
    current = codekb_snapshot(Path(repo))
    return {
        "added": sorted(set(current) - set(previous)),
        "removed": sorted(set(previous) - set(current)),
        "changed": sorted(
            path for path in set(current) & set(previous) if current[path] != previous[path]
        ),
    }


# --------------------------------------------------------------------------
# Stage table (references/stage-table.md is generated from the stage files)
# --------------------------------------------------------------------------

TABLE_COLUMNS = ("#", "slug", "phase", "exec", "lead", "reviewer", "for_each")


def _table_row(cells: List[str]) -> str:
    return "|" + "|".join(f" {cell} " if cell else " " for cell in cells) + "|"


def render_stage_table(stages: List[Stage], scope_names: List[str]) -> str:
    """Markdown table in stage order. Scope cells: E when the stage belongs to the scope, · otherwise."""
    ordered = _ordered(stages)
    header = [*TABLE_COLUMNS, *scope_names]
    lines = [_table_row(header), "|" + "|".join(["---"] * len(header)) + "|"]
    for stage in ordered:
        cells = [
            f"{stage.order[0]}.{stage.order[1]}", stage.slug, stage.phase or "", stage.execution or "",
            stage.lead_agent or "", stage.reviewer or "", stage.for_each or "",
        ]
        cells += ["E" if scope in stage.scopes else "·" for scope in scope_names]
        lines.append(_table_row(cells))
    counts = [str(sum(1 for stage in ordered if scope in stage.scopes)) for scope in scope_names]
    lines.append(_table_row(["", "**count**", "", "", "", "", "", *counts]))
    return "\n".join(lines) + "\n"


def _scope_names(skill_dir: Path, stages: List[Stage]) -> List[str]:
    scopes_dir = Path(skill_dir) / "references" / "scopes"
    if scopes_dir.is_dir():
        return sorted(path.stem for path in scopes_dir.glob("*.md"))
    return sorted({scope for stage in stages for scope in stage.scopes})


# --------------------------------------------------------------------------
# Scope keyword matching: whole words or phrases, case-insensitive
# --------------------------------------------------------------------------

def _keyword_pattern(keyword: str) -> "re.Pattern[str]":
    body = r"\s+".join(re.escape(part) for part in keyword.split())
    return re.compile(rf"\b{body}\b", re.IGNORECASE)


def match_scopes(text: str, skill_dir: Path) -> List[str]:
    """Scope names whose frontmatter `keywords` occur in `text` as whole words or phrases, sorted."""
    scopes_dir = Path(skill_dir) / "references" / "scopes"
    matched = []
    for path in sorted(scopes_dir.glob("*.md")):
        keywords = _str_list(parse_frontmatter(_read_text(path)).get("keywords"))
        if any(_keyword_pattern(keyword).search(text) for keyword in keywords if keyword.strip()):
            matched.append(path.stem)
    return sorted(matched)


_SENTENCE_END = ".!?\n"
_NEGATION = re.compile(r"(?i)\b(?:not|never|no|avoid|without|don'?t|doesn'?t|didn'?t|won'?t)\b|n['’]t\b")
_ALTERNATIVE = re.compile(r"(?i)[ \t]*(?:\bor\b|\band\b|/|\|)")


def _sentence_bounds(text: str, start: int, end: int) -> Tuple[int, int]:
    """Start and end of the sentence or line that holds text[start:end]."""
    left = max((text.rfind(ch, 0, start) for ch in _SENTENCE_END), default=-1) + 1
    right = min((i for i in (text.find(ch, end) for ch in _SENTENCE_END) if i != -1), default=len(text))
    return left, right


def _is_ask_or_alternative(text: str, end: int) -> bool:
    """True when the sentence asks a question, or the name is one of several offered ("feature or lean")."""
    _, right = _sentence_bounds(text, end, end)
    if right < len(text) and text[right] == "?":
        return True
    return _ALTERNATIVE.match(text[end:right]) is not None


def match_named_scopes(text: str, skill_dir: Path) -> List[str]:
    """Stock scope names the person names affirmatively: a label "Scope: <name>" at the start of a sentence or line,
    or "use the <name> scope" without a negation. A question, an alternative ("lean or feature?"), "out of scope" or
    a scope word inside a phrase is not a naming. When two or more stock names are named, none counts as named."""
    scopes_dir = Path(skill_dir) / "references" / "scopes"
    named = []
    for path in sorted(scopes_dir.glob("*.md")):
        name = re.escape(path.stem)
        label = re.compile(rf"(?:^|(?<=[.!?\n]))[ \t]*scope[ \t]*:[ \t]*{name}(?![\w-])", re.IGNORECASE)
        use = re.compile(rf"\b(?:use|using)[ \t]+(?:the[ \t]+)?{name}[ \t]+scope(?![\w-])", re.IGNORECASE)
        for match in label.finditer(text):
            if not _is_ask_or_alternative(text, match.end()):
                named.append(path.stem)
                break
        else:
            for match in use.finditer(text):
                left, _ = _sentence_bounds(text, match.start(), match.start())
                if _NEGATION.search(text[left:match.start()]):
                    continue
                if not _is_ask_or_alternative(text, match.end()):
                    named.append(path.stem)
                    break
    return sorted(named) if len(named) == 1 else []


def cmd_scope_match(args: argparse.Namespace) -> int:
    skill_dir = Path(args.skill_dir)
    named = match_named_scopes(args.text, skill_dir)
    for name in sorted(set(named) | set(match_scopes(args.text, skill_dir))):
        print(f"{name} (named)" if name in named else name)
    return 0


# --------------------------------------------------------------------------
# Doctor: toolchain and skill health (missing toolchain is a warning, never an error)
# --------------------------------------------------------------------------

REQUIRED_SKILL_PATHS = ("SKILL.md", "scripts/aidlc.py", "references/stages")
TOOLCHAIN_CATEGORIES = ("lint", "test", "build")
_TOOLCHAIN_FILES: Dict[str, Tuple[str, ...]] = {
    "lint": (
        ".ruff.toml", "ruff.toml", ".flake8", ".pylintrc", ".golangci.yml", ".golangci.yaml",
        ".rubocop.yml", ".eslintrc", ".eslintrc.json", ".eslintrc.js", "eslint.config.js", "eslint.config.mjs",
    ),
    "test": (
        "pytest.ini", "tox.ini", "jest.config.js", "jest.config.ts", "vitest.config.js", "vitest.config.ts",
        "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts",
    ),
    "build": (
        "setup.py", "go.mod", "Cargo.toml", "pom.xml", "build.gradle", "build.gradle.kts",
    ),
}
_MAKE_TARGET = re.compile(r"^(lint|test|build)\s*:(?!=)", re.MULTILINE)
_PYTEST_TABLE = "[tool.pytest"
_PYPROJECT_LINT_TABLES = ("[tool.ruff", "[tool.pylint", "[tool.flake8")


def _safe_text(path: Path) -> str:
    """File text for detection; a missing or unreadable file counts as empty."""
    try:
        return _read_text(path)
    except (AidlcError, OSError):
        return ""


def _package_scripts(root: Path) -> Dict[str, object]:
    try:
        data = json.loads(_safe_text(root / "package.json"))
    except ValueError:
        return {}
    scripts = data.get("scripts") if isinstance(data, dict) else None
    return scripts if isinstance(scripts, dict) else {}


def _toolchain_sources(root: Path) -> Dict[str, List[str]]:
    found: Dict[str, List[str]] = {category: [] for category in TOOLCHAIN_CATEGORIES}
    for category, names in _TOOLCHAIN_FILES.items():
        found[category].extend(name for name in names if (root / name).is_file())
    scripts = _package_scripts(root)
    for category in TOOLCHAIN_CATEGORIES:
        if category in scripts:
            found[category].append(f"package.json script {category}")
    for makefile in ("Makefile", "makefile", "GNUmakefile"):
        if (root / makefile).is_file():
            for target in set(_MAKE_TARGET.findall(_safe_text(root / makefile))):
                found[target].append(f"{makefile} target {target}")
            break
    if (root / "pyproject.toml").is_file():
        found["build"].append("pyproject.toml")
        text = _safe_text(root / "pyproject.toml")
        if _PYTEST_TABLE in text:
            found["test"].append("pyproject.toml [tool.pytest]")
        if any(table in text for table in _PYPROJECT_LINT_TABLES):
            found["lint"].append("pyproject.toml lint tool")
    return found


def _doctor_python() -> List[str]:
    version = f"{sys.version_info[0]}.{sys.version_info[1]}"
    if sys.version_info < (3, 9):
        return [f"WARN python {version}: the script needs Python 3.9 or newer"]
    return [f"OK python {version}"]


def _doctor_skill(skill_dir: Path) -> List[str]:
    lines = []
    for rel in REQUIRED_SKILL_PATHS:
        path = skill_dir / rel
        present = path.is_dir() if rel == "references/stages" else path.is_file()
        lines.append(f"OK skill file: {rel}" if present else f"ERROR missing skill file: {path}")
    if (skill_dir / "references" / "stages").is_dir():
        try:
            stages = load_stages(skill_dir)
        except AidlcError as exc:
            lines.append(f"WARN stage files do not parse: {exc}")
        else:
            lines.append(f"OK stages: {len(stages)}" if stages else "WARN no stage files found")
    return lines


def _doctor_intent(root: Path) -> List[str]:
    if not (root / "aidlc").exists():
        return ["OK no aidlc/ tree yet (run init to create an intent)"]
    try:
        intent = resolve_intent(root)
    except (AidlcError, OSError, ValueError) as exc:
        return [f"WARN broken cursor: {exc}"]
    return [f"OK active intent: {intent}"]


def _doctor_toolchain(root: Path) -> List[str]:
    found = _toolchain_sources(root)
    lines = []
    for category in TOOLCHAIN_CATEGORIES:
        sources = sorted(set(found[category]))
        if sources:
            lines.append(f"OK {category}: {', '.join(sources)}")
        else:
            lines.append(f"WARN {category}: not available (no {category} script, target or config detected)")
    return lines


def doctor(root: Path, skill_dir: Path) -> List[str]:
    """Health lines (OK, WARN or ERROR). Only missing skill files and a missing root are errors."""
    root, skill_dir = Path(root), Path(skill_dir)
    if not root.is_dir():
        return [f"ERROR root is not a directory: {root}"]
    return [
        *_doctor_python(), *_doctor_skill(skill_dir), *_doctor_intent(root), *_doctor_toolchain(root),
    ]


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _parse_field_args(items: List[str]) -> Dict[str, str]:
    fields: Dict[str, str] = {}
    for item in items:
        key, sep, value = item.partition("=")
        if not sep or not key:
            raise UsageError(f"expected k=v, got {item!r}")
        fields[key] = value
    return fields


def _read_verbatim(args: argparse.Namespace) -> Tuple[Optional[str], Optional[Path]]:
    """The raw words and the file they came from (None for stdin or no source)."""
    if args.verbatim_file:
        path = Path(args.verbatim_file)
        return _read_text(path), path
    if args.verbatim_stdin:
        return sys.stdin.buffer.read().decode("utf-8"), None
    return None, None


def _turn_text(text: str) -> str:
    """The words for the duplicate check: LF line ends, no trailing spaces on any line, no outer blank lines."""
    lines = text.replace("\r\n", "\n").split("\n")
    return "\n".join(line.rstrip() for line in lines).strip("\n")


def _asks_person(entry: "AuditEntry") -> bool:
    """An event that puts something new in front of the person: a gate, or a questions file."""
    if entry.event == "GATE_PRESENTED":
        return True
    return entry.event in ("ARTIFACT_CREATED", "ARTIFACT_UPDATED") and \
        entry.fields.get("path", "").endswith("-questions.md")


def _repeats_last_turn(audit: Path, verbatim: str) -> bool:
    """True when the words equal the latest HUMAN_TURN and nothing was put to the person since.

    A real repeat answers a new gate or question, so a GATE_PRESENTED or a questions-file write must
    lie between the two. Work in between (an approval, a stage start) does not make it a new message.
    """
    if not audit.is_file():
        return False
    entries = read_audit(audit)
    turns = [i for i, e in enumerate(entries) if e.event == "HUMAN_TURN"]
    if not turns or _turn_text(entries[turns[-1]].verbatim) != _turn_text(verbatim):
        return False
    return not any(_asks_person(e) for e in entries[turns[-1] + 1:])


REPLY_STAMP = ".last-reply.stamp"


def _reply_stamp(path: Path) -> str:
    """Modification time and content hash of last-reply.md: equal stamps mean the file was not rewritten."""
    try:
        data = path.read_bytes()
        return f"{path.stat().st_mtime_ns} {hashlib.sha256(data).hexdigest()}"
    except OSError:
        return ""


def _read_stamp(intent: Path) -> Optional[str]:
    try:
        return (intent / REPLY_STAMP).read_text(encoding="utf-8")
    except OSError:
        return None


def _hook_already_recorded(root: Path, intent: Path, audit: Path, fields: Dict[str, str]) -> bool:
    """True when the latest audit entry is the artifact-record hook's record of the same file, stage and unit."""
    if not audit.is_file() or not fields.get("path"):
        return False
    entries = read_audit(audit)
    if not entries:
        return False
    last = entries[-1]
    if last.event not in ("ARTIFACT_CREATED", "ARTIFACT_UPDATED") or last.fields.get("by") != "hook":
        return False
    if last.fields.get("stage") != fields.get("stage") or \
            (last.fields.get("unit") or None) != (fields.get("unit") or None):
        return False

    def places(value: str) -> set:
        raw = Path(value)
        return {raw.resolve()} if raw.is_absolute() else {(intent / raw).resolve(), (root / raw).resolve()}

    return bool(places(last.fields.get("path", "")) & places(fields["path"]))


def _append(root: str, event: str, fields: Dict[str, str], verbatim: Optional[str],
            source: Optional[Path] = None, allow_repeat: bool = False) -> int:
    """Record one event. Every verbatim is masked with redact() first; a masked last-reply.md is rewritten."""
    if event not in EVENTS:
        raise UsageError(f"unknown event: {event}")
    if verbatim is not None:
        masked = redact(verbatim)
        if masked != verbatim:
            if source is not None and source.name == "last-reply.md":
                source.write_bytes(masked.encode("utf-8"))
                where = f"{source} (rewritten masked)"
            else:
                where = "the record"
            print(f"aidlc.py: note: credential-like values masked as [REDACTED] in {where}", file=sys.stderr)
        verbatim = masked
    intent = resolve_intent(Path(root))
    audit = intent / "audit.md"
    reply_file = source is not None and source.name == "last-reply.md"
    if event == "HUMAN_TURN" and reply_file and _reply_stamp(source) == _read_stamp(intent):
        print(f"aidlc.py: refused: {source} was already recorded and has not been rewritten since: write the "
              "person's new message to it first (skip the record if a hook already recorded the message)",
              file=sys.stderr)
        return 1
    if event == "HUMAN_TURN" and verbatim and not allow_repeat and _repeats_last_turn(audit, verbatim):
        print("aidlc.py: refused: these words are already the latest HUMAN_TURN and no gate or question was "
              "presented since: skip if a hook or an earlier step already recorded this message; rerun with "
              "--allow-repeat only if the person really sent the same words again", file=sys.stderr)
        return 1
    if event == "GATE_APPROVED" and fields.get("stage"):
        problem = gate_approval_problem(read_audit(audit) if audit.is_file() else [],
                                        fields["stage"], fields.get("unit"))
        if problem:
            print(f"aidlc.py: refused: {problem}. Present the gate, end your turn, and record the approval "
                  "only after the person's reply is recorded as HUMAN_TURN.", file=sys.stderr)
            return 1
    if event in ("ARTIFACT_CREATED", "ARTIFACT_UPDATED") and fields.get("by") != "hook" and \
            _hook_already_recorded(Path(root), intent, audit, fields):
        print("aidlc.py: note: the artifact-record hook already recorded this write; nothing added", file=sys.stderr)
        return 0
    audit_append(audit, event, fields, verbatim=verbatim)
    if event == "HUMAN_TURN" and reply_file:
        try:
            (intent / REPLY_STAMP).write_text(_reply_stamp(source), encoding="utf-8")
        except OSError:
            pass
    return 0


def cmd_now(_args: argparse.Namespace) -> int:
    print(now())
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    scopes_dir = Path(args.skill_dir) / "references" / "scopes"
    valid = sorted(path.stem for path in scopes_dir.glob("*.md")) if scopes_dir.is_dir() else []
    if valid and args.scope.strip() not in valid:
        raise UsageError(f"unknown scope {args.scope.strip()!r}; valid scopes: {', '.join(valid)}")
    intent = init_intent(Path(args.root), args.label, args.scope, args.space)
    print(intent)
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    fields = _parse_field_args(args.fields)
    verbatim, source = _read_verbatim(args)
    return _append(args.root, args.event, fields, verbatim, source, allow_repeat=args.allow_repeat)


def cmd_human_turn(args: argparse.Namespace) -> int:
    verbatim, source = _read_verbatim(args)
    return _append(args.root, "HUMAN_TURN", {}, verbatim, source, allow_repeat=args.allow_repeat)


def _load_project(args: argparse.Namespace) -> Tuple[List[Stage], State, Path]:
    intent = resolve_intent(Path(args.root))
    stages = load_stages(Path(args.skill_dir))
    state = read_state(intent / "aidlc-state.md")
    return stages, state, intent


def _approved_units(intent: Path) -> set:
    return {(e.fields.get("stage"), e.fields.get("unit")) for e in read_audit(intent / "audit.md")
            if e.event == "GATE_APPROVED"}


def cmd_next(args: argparse.Namespace) -> int:
    stages, state, intent = _load_project(args)
    _check_known_scope(stages, state)
    line = _next_line(stages, state, _approved_units(intent))
    print(line if line is not None else "none")
    return 0


def cmd_validate_state(args: argparse.Namespace) -> int:
    stages, state, intent = _load_project(args)
    errors = validate_state(stages, state, intent / "audit.md")
    for error in errors:
        print(f"error: {error}")
    if errors:
        return 1
    print("ok")
    return 0


def cmd_status(args: argparse.Namespace) -> int:
    stages, state, intent = _load_project(args)
    _check_known_scope(stages, state)
    print(f"scope: {state.scope or 'none'}")
    print(f"depth: {state.depth or 'none'}")
    print(f"current stage: {_next_line(stages, state, _approved_units(intent)) or 'none'}")
    for mark in MARKS:
        count = sum(1 for value in state.marks.values() if value == mark)
        print(f"[{mark}] {MARK_LABELS[mark]}: {count}")
    return 0


def cmd_sensor(args: argparse.Namespace) -> int:
    if args.sensor_name == "required-sections":
        findings = sensor_required_sections(Path(args.artifact), args.sections)
    elif args.sensor_name == "upstream-coverage":
        findings = sensor_upstream_coverage(Path(args.artifact), [Path(p) for p in args.upstream])
    elif args.sensor_name == "traceability":
        findings = sensor_traceability(Path(args.trace_json))
    elif args.sensor_name == "claim-sources":
        findings = sensor_claim_sources(Path(args.artifact), args.sections)
    else:
        findings = sensor_unit_dag(Path(args.units_md))
    for finding in findings:
        print(finding)
    return 1 if findings else 0


def cmd_answers(args: argparse.Namespace) -> int:
    answers = parse_answers(Path(args.file))
    empty = False
    for number, value in enumerate(answers.values(), start=1):
        if value is None:
            empty = True
            print(f"Q{number}: EMPTY")
        else:
            print(f"Q{number}: {value}")
    return 1 if empty else 0


def cmd_ars(args: argparse.Namespace) -> int:
    score, band = ars(args.iae, args.csu, args.ve, args.r, args.ua)
    print(f"{score} {band}")
    return 0


def cmd_codekb(args: argparse.Namespace) -> int:
    if args.codekb_action == "snapshot":
        snapshot = codekb_snapshot(Path(args.repo))
        _write(Path(args.out), json.dumps(snapshot, indent=2, sort_keys=True) + "\n")
        return 0
    changes = codekb_diff(Path(args.repo), Path(args.snapshot))
    for key in ("added", "removed", "changed"):
        print(f"{key}: {', '.join(changes[key]) or 'none'}")
    return 0


def cmd_table(args: argparse.Namespace) -> int:
    skill_dir = Path(args.skill_dir)
    stages = load_stages(skill_dir)
    text = render_stage_table(stages, _scope_names(skill_dir, stages))
    if not args.check:
        sys.stdout.write(text)
        return 0
    target = skill_dir / "references" / "stage-table.md"
    if not target.is_file():
        print(f"stage table is missing: {target}")
        return 1
    if _read_text(target).replace("\r\n", "\n") != text:
        print(f"stage table is out of date: {target} (regenerate it from the `table` output)")
        return 1
    print("ok")
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    lines = doctor(Path(args.root), Path(args.skill_dir))
    for line in lines:
        print(line)
    return 1 if any(line.startswith("ERROR") for line in lines) else 0


def _add_skill_dir(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--skill-dir", default=str(DEFAULT_SKILL_DIR), metavar="DIR",
                        help="skill folder holding references/stages (default: this script's skill)")


def _add_project_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", default=".")
    _add_skill_dir(parser)


def _add_allow_repeat(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--allow-repeat", action="store_true",
                        help="HUMAN_TURN only: record the words even when they repeat the last HUMAN_TURN "
                             "(a hook always passes this; use it only when the person really sent the same words again)")


def _add_verbatim_flags(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verbatim-file", metavar="F",
                       help="read the person's words from file F; secrets are masked as [REDACTED] "
                            "(SKILL.md rule 6); a file named last-reply.md is rewritten masked")
    group.add_argument("--verbatim-stdin", action="store_true",
                       help="read the person's words from stdin; secrets are masked as [REDACTED] (SKILL.md rule 6)")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aidlc.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("now", help="print the current UTC timestamp").set_defaults(func=cmd_now)

    init = sub.add_parser("init", help="create an intent and point the cursors at it")
    init.add_argument("--label", required=True)
    init.add_argument("--scope", required=True)
    init.add_argument("--space", default="default")
    init.add_argument("--root", default=".")
    _add_skill_dir(init)
    init.set_defaults(func=cmd_init)

    audit = sub.add_parser("audit", help="append one event to the active audit log")
    audit.add_argument("event")
    audit.add_argument("fields", nargs="*", metavar="k=v")
    _add_verbatim_flags(audit)
    _add_allow_repeat(audit)
    audit.add_argument("--root", default=".")
    audit.set_defaults(func=cmd_audit)

    human = sub.add_parser("human-turn", help="shortcut for audit HUMAN_TURN; secrets are masked as [REDACTED]",
                           description="Record the person's message as HUMAN_TURN. Credential-like values are "
                                       "masked as [REDACTED] before the record is written. Refuses (exit 1) when "
                                       "the newest entry is already a HUMAN_TURN with the same words, unless "
                                       "--allow-repeat is given.")
    _add_verbatim_flags(human)
    _add_allow_repeat(human)
    human.add_argument("--root", default=".")
    human.set_defaults(func=cmd_human_turn)

    nxt = sub.add_parser("next", help="print the next stage (and first open unit)")
    _add_project_flags(nxt)
    nxt.set_defaults(func=cmd_next)

    check = sub.add_parser("validate-state", help="check the state against the audit log (exit 1 on findings)")
    _add_project_flags(check)
    check.set_defaults(func=cmd_validate_state)

    status = sub.add_parser("status", help="print scope, current stage and counts by mark")
    _add_project_flags(status)
    status.set_defaults(func=cmd_status)

    sensor = sub.add_parser("sensor", help="run a document sensor (exit 1 on findings)")
    sensors = sensor.add_subparsers(dest="sensor_name", required=True, metavar="NAME")

    req = sensors.add_parser("required-sections", help="sections must exist and have text")
    req.add_argument("artifact")
    req.add_argument("--sections", nargs="+", required=True, metavar="HEADING")
    req.set_defaults(func=cmd_sensor)

    cover = sensors.add_parser("upstream-coverage", help="every upstream ID must be cited")
    cover.add_argument("artifact")
    cover.add_argument("--upstream", nargs="+", required=True, metavar="FILE")
    cover.set_defaults(func=cmd_sensor)

    trace = sensors.add_parser("traceability", help="check the trace JSON for gaps and orphans")
    trace.add_argument("trace_json")
    trace.set_defaults(func=cmd_sensor)

    claims = sensors.add_parser("claim-sources", help="paragraphs need [source: ...] or [assumption]")
    claims.add_argument("artifact")
    claims.add_argument("--sections", nargs="+", required=True, metavar="HEADING")
    claims.set_defaults(func=cmd_sensor)

    dag = sensors.add_parser("unit-dag", help="unit dependencies must form an acyclic graph")
    dag.add_argument("units_md")
    dag.set_defaults(func=cmd_sensor)

    answers = sub.add_parser("answers", help="print each question's answer (exit 1 if any is empty)")
    answers.add_argument("file")
    answers.set_defaults(func=cmd_answers)

    score = sub.add_parser("ars", help="print the Assessment Risk Score and band (exit 2 on a factor outside [0, 1])")
    for factor in ARS_FACTOR_NAMES:
        score.add_argument(f"--{factor}", type=float, required=True, metavar="0-1")
    score.set_defaults(func=cmd_ars)

    codekb = sub.add_parser("codekb", help="snapshot a repository or diff it against a snapshot")
    codekb_sub = codekb.add_subparsers(dest="codekb_action", required=True, metavar="ACTION")
    snap = codekb_sub.add_parser("snapshot", help="write {path: sha256} JSON for the repository")
    snap.add_argument("--repo", default=".")
    snap.add_argument("--out", required=True, metavar="FILE")
    snap.set_defaults(func=cmd_codekb)
    diff = codekb_sub.add_parser("diff", help="print added, removed and changed paths (informational, exit 0)")
    diff.add_argument("--repo", default=".")
    diff.add_argument("--snapshot", required=True, metavar="FILE")
    diff.set_defaults(func=cmd_codekb)

    match = sub.add_parser("scope-match", help="print the scopes the text names or whose keywords match (named ones marked; exit 0 even if none)")
    match.add_argument("text")
    _add_skill_dir(match)
    match.set_defaults(func=cmd_scope_match)

    table = sub.add_parser("table", help="print the stage table (--check compares references/stage-table.md)")
    _add_skill_dir(table)
    table.add_argument("--check", action="store_true", help="exit 1 if the committed table differs or is missing")
    table.set_defaults(func=cmd_table)

    doc = sub.add_parser("doctor", help="print OK, WARN and ERROR health lines (exit 1 only on ERROR)")
    _add_project_flags(doc)
    doc.set_defaults(func=cmd_doctor)
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except UnicodeDecodeError as exc:
        # A file problem, not a usage error. Must precede ValueError, which it subclasses.
        print(f"aidlc.py: input is not valid UTF-8: {exc}", file=sys.stderr)
        return 1
    except (UsageError, ValueError) as exc:
        print(f"aidlc.py: {exc}", file=sys.stderr)
        return 2
    except (AidlcError, OSError) as exc:
        print(f"aidlc.py: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
