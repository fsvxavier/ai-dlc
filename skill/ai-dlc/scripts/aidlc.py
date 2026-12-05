#!/usr/bin/env python3
"""Deterministic helpers for the ai-dlc skill (stdlib only, Python >= 3.9, no network).

Exit codes: 0 ok, 1 check failed or state error, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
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
    cursor = aidlc_dir / "spaces" / space / "active-intent"
    if not cursor.is_file():
        raise AidlcError(f"no active intent: {cursor} is missing (run init first)")
    relative = cursor.read_text(encoding="utf-8").strip()
    if not relative:
        raise AidlcError(f"active intent cursor is empty: {cursor}")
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


def _next_line(stages: List[Stage], state: State) -> Optional[str]:
    slug = next_stage(stages, state)
    if slug is None:
        return None
    stage = {s.slug: s for s in stages}[slug]
    if stage.for_each == "unit":
        for unit, marks in state.units.items():
            if marks.get(slug) not in ("x", "S"):
                return f"{slug} unit={unit}"
    return slug


def validate_state(stages: List[Stage], state: State, audit: object) -> List[str]:
    """Return findings for the state against the audit log (empty list means consistent).

    `audit` is a path to audit.md or the list returned by read_audit.
    Stages in the initialization phase have no gate and are skipped by rules (b) and (c).
    """
    if state.scope is None:
        return ["state has no scope (Scope Configuration is missing)"]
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
    # (c) each GATE_APPROVED pairs with the latest GATE_PRESENTED for the same (stage, unit).
    # A HUMAN_TURN must lie between that presentation and the approval, and the presentation
    # may be closed by only one approval.
    for i, entry in enumerate(entries):
        slug = entry.fields.get("stage")
        if entry.event != "GATE_APPROVED" or not slug or not gated(slug):
            continue
        unit = entry.fields.get("unit") or None
        label = f"{slug} unit={unit}" if unit else slug
        presented = [
            j for j, e in enumerate(entries[:i])
            if e.event == "GATE_PRESENTED"
            and e.fields.get("stage") == slug
            and (e.fields.get("unit") or None) == unit
        ]
        if not presented:
            errors.append(f"{label}: GATE_APPROVED without GATE_PRESENTED")
            continue
        window = entries[presented[-1] + 1:i]
        if any(
            e.event == "GATE_APPROVED"
            and e.fields.get("stage") == slug
            and (e.fields.get("unit") or None) == unit
            for e in window
        ):
            errors.append(f"{label}: second GATE_APPROVED on the same GATE_PRESENTED")
        elif not any(e.event == "HUMAN_TURN" for e in window):
            errors.append(f"{label}: GATE_APPROVED without HUMAN_TURN after the last GATE_PRESENTED")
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
        linked = _trace_refs(req, "stories")
        findings += [f"ORPHAN:{ref}" for ref in linked if ref not in story_ids]
        if not any(ref in story_ids for ref in linked):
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


def _read_verbatim(args: argparse.Namespace) -> Optional[str]:
    if args.verbatim_file:
        return _read_text(Path(args.verbatim_file))
    if args.verbatim_stdin:
        return sys.stdin.buffer.read().decode("utf-8")
    return None


def _append(root: str, event: str, fields: Dict[str, str], verbatim: Optional[str]) -> None:
    if event not in EVENTS:
        raise UsageError(f"unknown event: {event}")
    audit = resolve_intent(Path(root)) / "audit.md"
    audit_append(audit, event, fields, verbatim=verbatim)


def cmd_now(_args: argparse.Namespace) -> int:
    print(now())
    return 0


def cmd_init(args: argparse.Namespace) -> int:
    intent = init_intent(Path(args.root), args.label, args.scope, args.space)
    print(intent)
    return 0


def cmd_audit(args: argparse.Namespace) -> int:
    fields = _parse_field_args(args.fields)
    _append(args.root, args.event, fields, _read_verbatim(args))
    return 0


def cmd_human_turn(args: argparse.Namespace) -> int:
    _append(args.root, "HUMAN_TURN", {}, _read_verbatim(args))
    return 0


def _load_project(args: argparse.Namespace) -> Tuple[List[Stage], State, Path]:
    intent = resolve_intent(Path(args.root))
    stages = load_stages(Path(args.skill_dir))
    state = read_state(intent / "aidlc-state.md")
    return stages, state, intent


def cmd_next(args: argparse.Namespace) -> int:
    stages, state, _ = _load_project(args)
    line = _next_line(stages, state)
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
    stages, state, _ = _load_project(args)
    print(f"scope: {state.scope or 'none'}")
    print(f"depth: {state.depth or 'none'}")
    print(f"current stage: {_next_line(stages, state) or 'none'}")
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


def _add_project_flags(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--root", default=".")
    parser.add_argument("--skill-dir", default=str(DEFAULT_SKILL_DIR), metavar="DIR",
                        help="skill folder holding references/stages (default: this script's skill)")


def _add_verbatim_flags(parser: argparse.ArgumentParser) -> None:
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--verbatim-file", metavar="F", help="read the user's words from file F")
    group.add_argument("--verbatim-stdin", action="store_true", help="read the user's words from stdin")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="aidlc.py", description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)

    sub.add_parser("now", help="print the current UTC timestamp").set_defaults(func=cmd_now)

    init = sub.add_parser("init", help="create an intent and point the cursors at it")
    init.add_argument("--label", required=True)
    init.add_argument("--scope", required=True)
    init.add_argument("--space", default="default")
    init.add_argument("--root", default=".")
    init.set_defaults(func=cmd_init)

    audit = sub.add_parser("audit", help="append one event to the active audit log")
    audit.add_argument("event")
    audit.add_argument("fields", nargs="*", metavar="k=v")
    _add_verbatim_flags(audit)
    audit.add_argument("--root", default=".")
    audit.set_defaults(func=cmd_audit)

    human = sub.add_parser("human-turn", help="shortcut for audit HUMAN_TURN")
    _add_verbatim_flags(human)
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
