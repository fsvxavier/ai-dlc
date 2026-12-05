#!/usr/bin/env python3
"""Deterministic helpers for the ai-dlc skill (stdlib only, Python >= 3.9, no network).

Exit codes: 0 ok, 1 check failed or state error, 2 usage error.
"""
from __future__ import annotations

import argparse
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
    return path.read_bytes().decode("utf-8")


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
    return parser


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except (UsageError, ValueError) as exc:
        print(f"aidlc.py: {exc}", file=sys.stderr)
        return 2
    except (AidlcError, OSError) as exc:
        print(f"aidlc.py: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
