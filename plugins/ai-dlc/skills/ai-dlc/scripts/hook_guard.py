#!/usr/bin/env python3
"""Optional host hooks for AI-DLC (stdlib only, best effort).

The skill is correct without hooks: every rule below also exists as text in SKILL.md. A hook only
enforces it where the host can run one. Subcommands (the hook payload arrives as JSON on stdin):

  pre-tool [--host H]   Before a tool runs. Denies the call when one of these guards fires:
      write-guard       a write outside aidlc/ before the plan is approved;
      audit-guard       a write to audit.md by anything but aidlc.py;
      artifact-freeze   a write to an artifact whose review verdict is READY, until
                        `ARTIFACT_UPDATED stage=<slug> path=<file>` is recorded (that voids the verdict);
      review-scope      while a per-unit review is open, any read, write or command that reaches
                        into another unit's folder (construction/<other-unit>/), except the files
                        named in the request's `allow=` field;
      install-guard     a system package install (sudo, apt-get, brew, npm -g, ...) that the
                        person has not approved into the plan.
  pre-write             Same as `pre-tool --host claude` (kept for older hook files).
  post-tool [--host H]  After a tool runs (artifact-record). Compares the artifact files of the
                        active intent with the hashes it saw last time and records
                        ARTIFACT_CREATED or ARTIFACT_UPDATED (with `by=hook`) for each file that
                        is new or changed and that the agent did not record itself. Prints nothing.
  stop                  Run artifact-record once more, then print the validate-state findings as a
                        reminder. Never blocks. The same findings are repeated at most
                        STOP_REPEAT_LIMIT times in a row (stop-reminder).

Hosts (--host) differ only in the payload names and the deny format:
  claude, codex   {"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", ...}}
  copilot         {"permissionDecision": "deny", "permissionDecisionReason": ...}
  cursor          {"permission": "deny", "user_message": ..., "agent_message": ...}
  kiro            reason on stderr and exit code 2

Each guard can be turned off for one intent with a line `- <guard>: off` under `## Hooks` in
aidlc-state.md. With no active intent, an unreadable payload or any internal error, the hook
allows the call and exits 0: a broken hook never blocks the tool.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

REMINDER_LINES = 5
STOP_REPEAT_LIMIT = 3
STOP_COUNTER = ".hook-stop-reminder"
PLAN_APPROVAL_OFF = "off"
LEAN_SCOPE = "lean"
HOSTS = ("claude", "codex", "copilot", "cursor", "kiro")
GUARDS = ("human-turn", "write-guard", "audit-guard", "artifact-freeze", "review-scope",
          "install-guard", "artifact-record", "stop-reminder")
ARTIFACT_EVENTS = ("ARTIFACT_CREATED", "ARTIFACT_UPDATED")
ARTIFACT_BASELINE = ".hook-artifacts.json"

WRITE_TOOLS = {"edit", "write", "multiedit", "notebookedit", "create", "fs_write", "apply_patch",
               "str_replace_editor", "str_replace_based_edit_tool"}
READ_TOOLS = {"read", "grep", "glob", "ls", "view", "fs_read", "notebookread"}
SHELL_TOOLS = {"bash", "shell", "execute_bash", "exec_command", "run_shell_command", "run_terminal_cmd",
               "powershell"}
PATH_KEYS = ("file_path", "filePath", "path", "notebook_path", "file", "target_file", "dir_path")
_PATCH_FILE = re.compile(r"^\*\*\* (?:Update|Add|Delete) File: (.+?)\s*$", re.MULTILINE)
_PATCH_MOVE = re.compile(r"^\*\*\* Move to: (.+?)\s*$", re.MULTILINE)
_AUDIT_SHELL_WRITE = re.compile(
    r"(?:>>?|\btee\b(?:\s+-a)?|\bsed\s+-i\S*|\bperl\s+-[a-z]*i|\btruncate\b|\brm\b|\bmv\b|\bcp\b)"
    r"[^;&|\n]*\baudit\.md\b"
)
_PRIVILEGED = re.compile(r"(?:^|[\s;&|(`])(?:sudo|doas|pkexec)\s")
_SYSTEM_INSTALL = re.compile(
    r"(?:^|[\s;&|(`/])(?:"
    r"(?:apt|apt-get|aptitude|yum|dnf|zypper|port|snap|flatpak|choco|winget|scoop|pkg)\s+(?:-\S+\s+)*(?:install|reinstall)\b"
    r"|apk\s+(?:-\S+\s+)*add\b"
    r"|pacman\s+(?:-\S*\s+)*-S\w*"
    r"|emerge\s"
    r"|brew\s+(?:install|reinstall|tap)\b"
    r"|npm\s+(?:i|install|add)\b[^;&|\n]*\s(?:-g|--global)\b"
    r"|(?:pnpm|yarn)\s+(?:global\s+add|add\s+(?:-g|--global))\b"
    r"|pipx?\s+install\b[^;&|\n]*\s(?:--user|--break-system-packages)\b"
    r"|pipx\s+install\b"
    r"|gem\s+install\b"
    r"|cargo\s+install\b"
    r"|go\s+install\b"
    r")"
)
_PIPE_TO_SHELL = re.compile(r"\b(?:curl|wget)\b[^;&\n]*\|\s*(?:sudo\s+)?(?:ba|z|da)?sh\b")


# --------------------------------------------------------------------------
# Payload
# --------------------------------------------------------------------------

@dataclass
class Call:
    kind: Optional[str] = None          # "write", "read", "shell" or None (not checked)
    paths: List[str] = field(default_factory=list)
    command: str = ""


def _payload() -> dict:
    try:
        data = json.load(sys.stdin)
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _root(payload: dict) -> Path:
    env = os.environ.get("CLAUDE_PROJECT_DIR")
    if env:
        return Path(env)
    value = payload.get("cwd")
    if isinstance(value, str) and value:
        return Path(value)
    roots = payload.get("workspace_roots")
    if isinstance(roots, list) and roots and isinstance(roots[0], str):
        return Path(roots[0])
    return Path(os.getcwd())


def _tool_input(payload: dict) -> dict:
    value = payload.get("tool_input", payload.get("toolArgs"))
    if isinstance(value, str):
        try:
            value = json.loads(value)
        except ValueError:
            return {"command": value}
    return value if isinstance(value, dict) else {}


def _strings(value: object) -> List[str]:
    if isinstance(value, str) and value:
        return [value]
    if isinstance(value, list):
        return [item for item in value if isinstance(item, str) and item]
    return []


def parse_call(payload: dict) -> Call:
    """Normalise one host payload to the tool kind, the paths it touches and the shell command."""
    event = str(payload.get("hook_event_name", ""))
    if event == "beforeShellExecution" and isinstance(payload.get("command"), str):
        return Call("shell", [], payload["command"])
    if event == "beforeReadFile" and isinstance(payload.get("file_path"), str):
        return Call("read", [payload["file_path"]])
    name = str(payload.get("tool_name") or payload.get("toolName") or "")
    args = _tool_input(payload)
    lowered = name.lower()
    command = args.get("command") if isinstance(args.get("command"), str) else ""
    if lowered == "apply_patch" or (command.startswith("*** Begin Patch")):
        paths = _PATCH_FILE.findall(command) + _PATCH_MOVE.findall(command)
        return Call("write", paths, "")
    paths: List[str] = []
    for key in PATH_KEYS:
        paths += _strings(args.get(key))
    edits = args.get("edits")
    if isinstance(edits, list):
        for edit in edits:
            if isinstance(edit, dict):
                for key in PATH_KEYS:
                    paths += _strings(edit.get(key))
    if lowered in WRITE_TOOLS:
        return Call("write", paths)
    if lowered in READ_TOOLS:
        if lowered == "glob":
            paths += _strings(args.get("pattern"))
        return Call("read", paths)
    if lowered in SHELL_TOOLS:
        return Call("shell", [], command)
    return Call(None, paths, command)


# --------------------------------------------------------------------------
# Intent context
# --------------------------------------------------------------------------

def disabled_guards(state_text: str) -> Set[str]:
    """Guards turned off under `## Hooks` in aidlc-state.md (`- <guard>: off`)."""
    off: Set[str] = set()
    inside = False
    for line in state_text.replace("\r\n", "\n").split("\n"):
        if line.startswith("## "):
            inside = line[3:].strip().lower() == "hooks"
            continue
        if inside:
            match = re.match(r"^\s*[-*]\s*([a-z-]+)\s*:\s*(\w+)", line)
            if match and match.group(2).lower() in ("off", "false", "no", "disabled"):
                off.add(match.group(1))
    return off


def guard_enabled(intent: Path, guard: str) -> bool:
    try:
        text = (intent / "aidlc-state.md").read_text(encoding="utf-8")
    except OSError:
        return True
    return guard not in disabled_guards(text)


def _resolve(root: Path, value: str) -> Path:
    raw = Path(value)
    return (raw if raw.is_absolute() else root / raw).resolve()


def _inside(path: Path, folder: Path) -> bool:
    return path == folder or folder in path.parents


def _recorded(entries: Iterable, event: str, **wanted: str) -> bool:
    return any(
        entry.event == event and all(entry.fields.get(key) == value for key, value in wanted.items())
        for entry in entries
    )


# --------------------------------------------------------------------------
# Guards: each returns a deny reason or None
# --------------------------------------------------------------------------

def _plan_approval(skill_dir: Path, scope: str) -> Optional[str]:
    """The scope file's plan_approval value ('on' or 'off'), or None when it cannot be read."""
    from aidlc import parse_frontmatter  # same folder as this script

    path = Path(skill_dir) / "references" / "scopes" / f"{scope}.md"
    value = parse_frontmatter(path.read_text(encoding="utf-8")).get("plan_approval")
    return None if value is None else str(value)


def plan_gate_open(scope: Optional[str], entries: list, skill_dir: Path) -> bool:
    """True once writes outside aidlc/ are allowed. Any one of these opens the gate:

    - the plan-approval question was answered `approve` (any Unit of code-generation);
    - code-generation's gate was approved;
    - the scope has plan_approval off and code-generation has started (the plan is shown at the gate);
    - scope lean and the requirements-analysis gate was approved (lean has no plan question).
    """
    if _recorded(entries, "DECISION_RECORDED", stage="code-generation",
                 question_kind="plan-approval", decision="approve"):
        return True
    if _recorded(entries, "GATE_APPROVED", stage="code-generation"):
        return True
    if scope and _plan_approval(skill_dir, scope) == PLAN_APPROVAL_OFF and \
            _recorded(entries, "STAGE_STARTED", stage="code-generation"):
        return True
    if scope == LEAN_SCOPE and _recorded(entries, "GATE_APPROVED", stage="requirements-analysis"):
        return True
    return False


def check_write_guard(call: Call, root: Path, scope: Optional[str], entries: list,
                      skill_dir: Path) -> Optional[str]:
    if call.kind != "write" or not call.paths:
        return None
    aidlc_dir = (root / "aidlc").resolve()
    outside = [p for p in call.paths if not _inside(_resolve(root, p), aidlc_dir)]
    if not outside or plan_gate_open(scope, entries, skill_dir):
        return None
    return (f"AI-DLC: {outside[0]} is outside aidlc/ and the plan is not approved yet. "
            "Write the plan under aidlc/ and wait for the person's approval first.")


def check_audit_guard(call: Call, root: Path) -> Optional[str]:
    reason = ("AI-DLC: only aidlc.py writes audit.md. Record the event with "
              "`python3 <skill>/scripts/aidlc.py audit <EVENT> ...` instead.")
    if call.kind == "write":
        aidlc_dir = (root / "aidlc").resolve()
        for value in call.paths:
            path = _resolve(root, value)
            if path.name == "audit.md" and _inside(path, aidlc_dir):
                return reason
    if call.kind == "shell" and _AUDIT_SHELL_WRITE.search(call.command) and "aidlc.py" not in call.command:
        return reason
    return None


def _same_scope(entry, slug: str, unit: Optional[str]) -> bool:
    return entry.fields.get("stage") == slug and (entry.fields.get("unit") or None) == unit


def frozen_artifacts(entries: list) -> Dict[str, Tuple[str, Optional[str]]]:
    """Recorded artifact paths whose stage's latest review verdict is READY and that were not
    recorded as ARTIFACT_UPDATED after that verdict. Maps path -> (stage, unit)."""
    written: Dict[Tuple[str, Optional[str]], List[str]] = {}
    ready_at: Dict[Tuple[str, Optional[str]], int] = {}
    for index, entry in enumerate(entries):
        slug = entry.fields.get("stage")
        if not slug:
            continue
        key = (slug, entry.fields.get("unit") or None)
        if entry.event in ("ARTIFACT_CREATED", "ARTIFACT_UPDATED") and entry.fields.get("path"):
            written.setdefault(key, []).append(entry.fields["path"])
        elif entry.event == "REVIEW_REQUESTED":
            ready_at.pop(key, None)
        elif entry.event == "REVIEW_VERDICT":
            if entry.fields.get("verdict", "").upper() == "READY":
                ready_at[key] = index
            else:
                ready_at.pop(key, None)
    frozen: Dict[str, Tuple[str, Optional[str]]] = {}
    for key, verdict_index in ready_at.items():
        updated_after = {
            e.fields.get("path") for e in entries[verdict_index + 1:]
            if e.event == "ARTIFACT_UPDATED" and _same_scope(e, *key)
        }
        for path in written.get(key, []):
            if path not in updated_after:
                frozen[path] = key
    return frozen


def check_artifact_freeze(call: Call, root: Path, intent: Path, entries: list) -> Optional[str]:
    if call.kind != "write" or not call.paths:
        return None
    frozen = frozen_artifacts(entries)
    if not frozen:
        return None
    targets = {_resolve(root, value): value for value in call.paths}
    for recorded, (slug, unit) in frozen.items():
        for candidate in (_resolve(root, recorded), _resolve(intent, recorded)):
            if candidate in targets:
                unit_field = f" unit={unit}" if unit else ""
                return (f"AI-DLC: {targets[candidate]} has a READY review verdict ({slug}{unit_field}). "
                        f"Record `aidlc.py audit ARTIFACT_UPDATED stage={slug}{unit_field} path={recorded}` "
                        "first (it voids the verdict), then edit, set the stage to [R] and request a new review.")
    return None


def open_unit_review(entries: list) -> Optional[Tuple[str, str, List[str]]]:
    """(stage, unit, allowed sibling files) of the latest per-unit REVIEW_REQUESTED with no REVIEW_VERDICT yet.

    `allow=<path>[,<path>]` on the request names the single sibling files the brief lets the reviewer open.
    """
    for index in range(len(entries) - 1, -1, -1):
        entry = entries[index]
        if entry.event != "REVIEW_REQUESTED" or not entry.fields.get("unit"):
            continue
        slug, unit = entry.fields.get("stage", ""), entry.fields["unit"]
        closed = any(e.event == "REVIEW_VERDICT" and _same_scope(e, slug, unit) for e in entries[index + 1:])
        allowed = [item for item in entry.fields.get("allow", "").split(",") if item]
        return None if closed else (slug, unit, allowed)
    return None


def _known_units(intent: Path, state_units: Iterable[str]) -> Set[str]:
    units = set(state_units)
    folder = intent / "construction"
    if folder.is_dir():
        units |= {child.name for child in folder.iterdir() if child.is_dir()}
    return units


def check_review_scope(call: Call, root: Path, intent: Path, entries: list,
                       state_units: Iterable[str]) -> Optional[str]:
    review = open_unit_review(entries)
    if review is None or call.kind is None:
        return None
    slug, unit, allowed = review
    others = sorted(_known_units(intent, state_units) - {unit})
    if not others:
        return None
    exempt = {_resolve(base, item) for item in allowed for base in (root, intent)}
    if call.paths and all(_resolve(root, value) in exempt for value in call.paths):
        return None
    construction = (intent / "construction").resolve()
    for other in others:
        folder = construction / other
        hit = any(_inside(_resolve(root, value), folder) for value in call.paths)
        if not hit and call.command:
            hit = re.search(rf"construction/{re.escape(other)}(?:/|\b)", call.command) is not None
        if hit:
            return (f"AI-DLC: the review of unit {unit} ({slug}) is open, and this call reaches into unit "
                    f"{other}. A per-unit review reads only its own unit and the shared contracts; "
                    "name a cross-unit question as a finding instead.")
    return None


def _approved_installs(entries: list) -> List[str]:
    """Package names (or '*') the person approved into the plan, recorded after a HUMAN_TURN."""
    approved: List[str] = []
    seen_turn = False
    for entry in entries:
        if entry.event == "HUMAN_TURN":
            seen_turn = True
        elif seen_turn and entry.event == "DECISION_RECORDED" and \
                entry.fields.get("question_kind") == "system-install" and entry.fields.get("decision") == "approve":
            approved.append(entry.fields.get("package") or "*")
    return approved


def check_install_guard(call: Call, entries: list) -> Optional[str]:
    if call.kind != "shell" or not call.command:
        return None
    command = call.command
    if _PRIVILEGED.search(" " + command):
        return ("AI-DLC: privileged commands (sudo) are not run by the agent. Name what is needed, record it as "
                "`not available`, and ask the person to run it.")
    if not (_SYSTEM_INSTALL.search(" " + command) or _PIPE_TO_SHELL.search(command)):
        return None
    approved = _approved_installs(entries)
    if "*" in approved or any(re.search(rf"\b{re.escape(name)}\b", command) for name in approved if name):
        return None
    return ("AI-DLC: this installs a system tool the plan does not name. Name the tool, record it as "
            "`not available`, and ask the person to install it or add it to the plan. If they add it, record "
            "`aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=system-install decision=approve "
            "package=<name>` after their reply.")


def pre_tool_reason(payload: dict, root: Path) -> Optional[str]:
    """The deny reason for this call, or None to allow it."""
    import aidlc  # same folder as this script

    call = parse_call(payload)
    if call.kind is None:
        return None
    intent = aidlc.resolve_intent(root)
    state = aidlc.read_state(intent / "aidlc-state.md")
    audit = intent / "audit.md"
    entries = aidlc.read_audit(audit) if audit.is_file() else []
    checks = (
        ("audit-guard", lambda: check_audit_guard(call, root)),
        ("review-scope", lambda: check_review_scope(call, root, intent, entries, state.units.keys())),
        ("artifact-freeze", lambda: check_artifact_freeze(call, root, intent, entries)),
        ("install-guard", lambda: check_install_guard(call, entries)),
        ("write-guard", lambda: check_write_guard(call, root, state.scope, entries, aidlc.DEFAULT_SKILL_DIR)),
    )
    for guard, check in checks:
        if not guard_enabled(intent, guard):
            continue
        reason = check()
        if reason:
            return reason
    return None


def deny(host: str, reason: str) -> int:
    """Emit the host's deny format. Returns the exit code."""
    if host == "kiro":
        print(reason, file=sys.stderr)
        return 2
    if host == "cursor":
        print(json.dumps({"permission": "deny", "user_message": reason, "agent_message": reason}))
    elif host == "copilot":
        print(json.dumps({"permissionDecision": "deny", "permissionDecisionReason": reason}))
    else:
        print(json.dumps({"hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": reason,
        }}))
    return 0


# --------------------------------------------------------------------------
# Artifact recording (after a tool runs)
# --------------------------------------------------------------------------

def _stage_slugs(stages: Iterable) -> Dict[str, Set[str]]:
    by_phase: Dict[str, Set[str]] = {}
    for stage in stages:
        if stage.phase:
            by_phase.setdefault(stage.phase, set()).add(stage.slug)
    return by_phase


def artifact_owner(parts: Tuple[str, ...], slugs: Dict[str, Set[str]]) -> Optional[Tuple[str, Optional[str]]]:
    """(stage, unit) that owns a file at these intent-relative path parts, or None when it is not an artifact.

    Artifacts live in `<phase>/<stage>/...`, `<phase>/<stage>.md`, `<phase>/<stage>-questions.md`, and for a
    Unit in `construction/<unit>/<stage>/...` or `construction/<unit>/<stage>-questions.md`.
    """
    if len(parts) < 2 or parts[0] not in slugs:
        return None
    phase, rest, unit = parts[0], parts[1:], None
    known = slugs[phase]
    if phase == "construction" and len(rest) >= 2 and rest[0] not in known:
        unit, rest = rest[0], rest[1:]
    if len(rest) >= 2:
        return (rest[0], unit) if rest[0] in known else None
    name = rest[0]
    if not name.endswith(".md"):
        return None
    stem = name[:-3]
    if stem.endswith("-questions"):
        stem = stem[: -len("-questions")]
    return (stem, unit) if stem in known else None


def _sha256(path: Path) -> Optional[str]:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def artifact_files(intent: Path, slugs: Dict[str, Set[str]]) -> Dict[str, Tuple[str, Optional[str], str]]:
    """Intent-relative POSIX path -> (stage, unit, sha256) for every artifact file of the intent."""
    found: Dict[str, Tuple[str, Optional[str], str]] = {}
    for phase in sorted(slugs):
        folder = intent / phase
        if not folder.is_dir():
            continue
        for current, dirs, files in os.walk(folder):
            dirs[:] = sorted(d for d in dirs if not d.startswith("."))
            for name in sorted(files):
                if name.startswith("."):
                    continue
                path = Path(current) / name
                parts = path.relative_to(intent).parts
                owner = artifact_owner(parts, slugs)
                digest = _sha256(path) if owner else None
                if owner and digest:
                    found["/".join(parts)] = (owner[0], owner[1], digest)
    return found


def _load_baseline(intent: Path) -> Tuple[Optional[int], Dict[str, str]]:
    try:
        data = json.loads((intent / ARTIFACT_BASELINE).read_text(encoding="utf-8"))
        hashes = data.get("hashes")
        count = data.get("audit_entries")
        if isinstance(hashes, dict) and isinstance(count, int):
            return count, {str(k): str(v) for k, v in hashes.items()}
    except (OSError, ValueError, AttributeError):
        pass
    return None, {}


def _save_baseline(intent: Path, count: int, hashes: Dict[str, str]) -> None:
    try:
        (intent / ARTIFACT_BASELINE).write_text(
            json.dumps({"audit_entries": count, "hashes": hashes}, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    except OSError:
        pass


def _recorded_paths(entries: Iterable, root: Path, intent: Path) -> Set[Path]:
    """Resolved paths named by ARTIFACT_* entries (relative to the intent or to the project root)."""
    paths: Set[Path] = set()
    for entry in entries:
        value = entry.fields.get("path") if entry.event in ARTIFACT_EVENTS else None
        if value:
            paths.add(_resolve(intent, value))
            paths.add(_resolve(root, value))
    return paths


def record_artifacts(root: Path) -> List[str]:
    """Record the artifact writes the agent left unrecorded. Returns the `EVENT path` lines it recorded.

    A file the agent already recorded since the last scan is only re-hashed. A file seen for the first time
    that already has an ARTIFACT_* record (an intent from before the hook) is only hashed, since what changed
    cannot be known. Deleted files are dropped from the baseline.
    """
    import aidlc  # same folder as this script

    intent = aidlc.resolve_intent(root)
    if not guard_enabled(intent, "artifact-record"):
        return []
    audit = intent / "audit.md"
    entries = aidlc.read_audit(audit) if audit.is_file() else []
    seen_count, baseline = _load_baseline(intent)
    since = entries[seen_count:] if seen_count is not None and seen_count <= len(entries) else []
    recorded_ever = _recorded_paths(entries, root, intent)
    recorded_since = _recorded_paths(since, root, intent)
    files = artifact_files(intent, _stage_slugs(aidlc.load_stages(aidlc.DEFAULT_SKILL_DIR)))
    done: List[str] = []
    hashes: Dict[str, str] = {}
    for rel, (slug, unit, digest) in files.items():
        hashes[rel] = digest
        target = (intent / rel).resolve()
        if baseline.get(rel) == digest or target in recorded_since:
            continue
        if rel not in baseline and target in recorded_ever:
            continue
        event = "ARTIFACT_UPDATED" if target in recorded_ever or rel in baseline else "ARTIFACT_CREATED"
        args = ["audit", event, "--root", str(root), f"stage={slug}"]
        args += [f"unit={unit}"] if unit else []
        args += [f"path={rel}", "by=hook"]
        if aidlc.main(args) == 0:
            done.append(f"{event} {rel}")
        else:
            hashes.pop(rel)  # not recorded: try again on the next scan
    count = len(aidlc.read_audit(audit)) if audit.is_file() else 0
    _save_baseline(intent, count, hashes)
    return done


# --------------------------------------------------------------------------
# Stop reminder
# --------------------------------------------------------------------------

def _stop_repeats(intent: Path, findings: List[str]) -> int:
    """Count how many times in a row these findings were reminded (this call included)."""
    digest = hashlib.sha256("\n".join(findings).encode("utf-8")).hexdigest()[:16]
    counter = intent / STOP_COUNTER
    try:
        last_digest, count = counter.read_text(encoding="utf-8").split()
        count = int(count) + 1 if last_digest == digest else 1
    except (OSError, ValueError):
        count = 1
    try:
        counter.write_text(f"{digest} {count}\n", encoding="utf-8")
    except OSError:
        pass
    return count


def stop(root: Path) -> None:
    import aidlc  # same folder as this script

    intent = aidlc.resolve_intent(root)
    try:
        record_artifacts(root)
    except Exception:  # recording is best effort; the reminder still runs
        pass
    if not guard_enabled(intent, "stop-reminder"):
        return
    state = aidlc.read_state(intent / "aidlc-state.md")
    stages = aidlc.load_stages(aidlc.DEFAULT_SKILL_DIR)
    findings = aidlc.validate_state(stages, state, intent / "audit.md")
    if not findings:
        try:
            (intent / STOP_COUNTER).unlink()
        except OSError:
            pass
        return
    if _stop_repeats(intent, findings) > STOP_REPEAT_LIMIT:
        return
    lines = [f"AI-DLC: the state has {len(findings)} finding(s). Run `aidlc.py validate-state` and fix them."]
    lines += [f"- {finding}" for finding in findings[:REMINDER_LINES]]
    print(json.dumps({"systemMessage": "\n".join(lines)}))


# --------------------------------------------------------------------------
# Entry point
# --------------------------------------------------------------------------

def _host(argv: List[str]) -> Optional[str]:
    if "--host" not in argv:
        return "claude"
    index = argv.index("--host")
    value = argv[index + 1] if index + 1 < len(argv) else ""
    return value if value in HOSTS else None


def main(argv: List[str]) -> int:
    if len(argv) < 2 or argv[1] not in ("stop", "pre-write", "pre-tool", "post-tool"):
        return 0
    host = _host(argv[2:])
    if host is None:
        return 0
    try:
        payload = _payload()
        root = _root(payload)
        if argv[1] == "stop":
            stop(root)
            return 0
        if argv[1] == "post-tool":
            record_artifacts(root)
            return 0
        reason = pre_tool_reason(payload, root)
    except BaseException:  # a hook must never fail the tool: SystemExit from aidlc included
        return 0
    return deny(host, reason) if reason else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
