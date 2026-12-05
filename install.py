#!/usr/bin/env python3
"""Install the ai-dlc skill and the per-tool adapters (stdlib only, Python >= 3.9).

    install.py --tools <list|all> (--target DIR | --user) [--with-hooks] [--with-reviewers] [--dry-run] [--force]

Copies skill/ai-dlc/ into each skill folder the selected tools read (one copy per folder), adds an
idempotent <!-- ai-dlc:start --> ... <!-- ai-dlc:end --> block to the project's AGENTS.md (and CLAUDE.md
for claude-code), and, with the optional flags, merges hook files and copies reviewer agents.

Exit codes: 0 ok (or nothing to do), 1 refused (conflict, malformed file, missing target), 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent
PLUGIN = ROOT / "plugins" / "ai-dlc"
SKILL_SRC = PLUGIN / "skills" / "ai-dlc"
ADAPTERS = ROOT / "adapters"
SHARED = ADAPTERS / "shared"
BLOCK_START = "<!-- ai-dlc:start -->"
BLOCK_END = "<!-- ai-dlc:end -->"
# Hook entries written by this installer call one of these helpers; merges replace them and nothing else.
HOOK_MARKERS = ("hook_human_turn.py", "hook_guard.py")
SKILL_PLACEHOLDER = "{{SKILL_DIR}}"
SKIP_DIRS = {"__pycache__"}
# Development-only folders inside the skill source: kept with the skill in the repository, never installed.
SKILL_DEV_DIRS = {"evals"}
SKIP_SUFFIXES = {".pyc"}
INSTRUCTION_TEMPLATES = {"AGENTS.md": "AGENTS.block.md", "CLAUDE.md": "CLAUDE.block.md"}
VERB_WIDTH = 9


class UsageError(Exception):
    """Bad command line input (exit 2)."""


class InstallError(Exception):
    """A refusal the user must fix before anything is written (exit 1)."""


@dataclass(frozen=True)
class Tool:
    name: str
    skill_dir: str                      # written by this tool; same relative path under the project or home
    reads: Tuple[str, ...]              # skill folders this tool reads, for the duplicate-copy warning
    instructions: Tuple[str, ...]       # project files that get the instruction block
    hooks: Optional[str] = None         # hook JSON destination
    hooks_src: Optional[str] = None     # hook template, relative to the repository root
    reviewer: Optional[Tuple[str, str]] = None  # (template, relative to the repository root; destination)


TOOLS: Dict[str, Tool] = {tool.name: tool for tool in (
    Tool("claude-code", ".claude/skills/ai-dlc", (".claude/skills/ai-dlc",),
         ("AGENTS.md", "CLAUDE.md"), hooks=".claude/settings.json", hooks_src="plugins/ai-dlc/hooks/hooks.json",
         reviewer=("plugins/ai-dlc/agents/aidlc-reviewer.md", ".claude/agents/aidlc-reviewer.md")),
    Tool("codex", ".agents/skills/ai-dlc", (".agents/skills/ai-dlc",),
         ("AGENTS.md",), hooks=".codex/hooks.json", hooks_src="plugins/ai-dlc/hooks/hooks.json",
         reviewer=("adapters/codex/aidlc-reviewer.toml", ".codex/agents/aidlc-reviewer.toml")),
    Tool("cursor", ".agents/skills/ai-dlc",
         (".agents/skills/ai-dlc", ".cursor/skills/ai-dlc", ".claude/skills/ai-dlc", ".codex/skills/ai-dlc"),
         ("AGENTS.md",), hooks=".cursor/hooks.json", hooks_src="plugins/ai-dlc/cursor/hooks.json",
         reviewer=("plugins/ai-dlc/cursor/agents/aidlc-reviewer.md", ".cursor/agents/aidlc-reviewer.md")),
    Tool("copilot", ".agents/skills/ai-dlc",
         (".github/skills/ai-dlc", ".claude/skills/ai-dlc", ".agents/skills/ai-dlc"),
         ("AGENTS.md",), hooks=".github/hooks/aidlc.json", hooks_src="plugins/ai-dlc/com.github.copilot/hooks/hooks.json",
         reviewer=("plugins/ai-dlc/com.github.copilot/agents/aidlc-reviewer.agent.md",
                   ".github/agents/aidlc-reviewer.agent.md")),
    Tool("opencode", ".agents/skills/ai-dlc",
         (".opencode/skills/ai-dlc", ".claude/skills/ai-dlc", ".agents/skills/ai-dlc"),
         ("AGENTS.md",), reviewer=("adapters/opencode/aidlc-reviewer.md", ".opencode/agents/aidlc-reviewer.md")),
    # Kilo Code reads .claude/skills only when Claude compatibility is switched on, so it is not counted.
    Tool("kilo", ".agents/skills/ai-dlc", (".agents/skills/ai-dlc",),
         ("AGENTS.md",), reviewer=("adapters/kilo/aidlc-reviewer.md", ".kilo/agents/aidlc-reviewer.md")),
    # Kiro CLI also reads .agents/skills, but .kiro/skills wins on the same name, so it is not counted.
    Tool("kiro", ".kiro/skills/ai-dlc", (".kiro/skills/ai-dlc",),
         ("AGENTS.md",), hooks=".kiro/hooks/aidlc.json", hooks_src="adapters/kiro/hooks.json",
         reviewer=("adapters/kiro/aidlc-reviewer.md", ".kiro/agents/aidlc-reviewer.md")),
)}


@dataclass
class Unit:
    """One line of the plan: a verb, the destination it names, and what to write."""
    verb: str                           # create | update | merge | noop | conflict
    display: str
    writes: Dict[Path, bytes]
    conflicts: List[str]


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def parse_tools(value: str) -> List[Tool]:
    names = [part.strip() for part in value.split(",") if part.strip()]
    if not names:
        raise UsageError("--tools needs at least one tool name")
    if "all" in names:
        return list(TOOLS.values())
    unknown = [name for name in names if name not in TOOLS]
    if unknown:
        raise UsageError(f"unknown tool(s): {', '.join(unknown)}; choose from {', '.join(TOOLS)} or all")
    return [TOOLS[name] for name in TOOLS if name in names]


def _under(base: Path, relative: str) -> Path:
    return base.joinpath(*relative.split("/"))


def _read_optional(path: Path) -> Optional[bytes]:
    if path.is_dir():
        raise InstallError(f"{path} is a directory where a file is expected")
    if not path.exists():
        return None
    return path.read_bytes()


def _skill_files() -> Dict[str, bytes]:
    files: Dict[str, bytes] = {}
    for path in sorted(SKILL_SRC.rglob("*")):
        if not path.is_file():
            continue
        parts = path.relative_to(SKILL_SRC).parts
        if parts[0] in SKILL_DEV_DIRS:
            continue
        if any(part in SKIP_DIRS for part in parts) or path.suffix in SKIP_SUFFIXES:
            continue
        files["/".join(parts)] = path.read_bytes()
    return files


def duplicate_warnings(tools: Sequence[Tool]) -> List[str]:
    """A tool that reads two copies of the skill gets one warning line (the copies are still written)."""
    written = {tool.skill_dir for tool in tools}
    warnings = []
    for tool in tools:
        copies = sorted({d for d in tool.reads if d in written} | {tool.skill_dir})
        if len(copies) > 1:
            warnings.append(
                f"WARNING: {tool.name} reads {len(copies)} copies of the skill ({', '.join(copies)}). "
                "Install only one of those folders, or delete the other copy."
            )
    return warnings


# --------------------------------------------------------------------------
# Planning (no file is written here)
# --------------------------------------------------------------------------

def plan_skill(tool_dir: str, base: Path, force: bool) -> Unit:
    root = _under(base, tool_dir)
    sources = _skill_files()
    missing: List[str] = []
    differs: List[str] = []
    for rel, data in sources.items():
        current = _read_optional(root.joinpath(*rel.split("/")))
        if current is None:
            missing.append(rel)
        elif current != data:
            differs.append(rel)
    display = tool_dir + "/"
    if not missing and not differs:
        return Unit("noop", display, {}, [])
    if differs and not force:
        return Unit("conflict", display, {}, [f"{tool_dir}/{rel}" for rel in differs])
    verb = "update" if root.is_dir() else "create"
    writes = {root.joinpath(*rel.split("/")): sources[rel] for rel in missing + (differs if force else [])}
    return Unit(verb, display, writes, [])


def plan_file(dest: Path, display: str, data: bytes, force: bool) -> Unit:
    current = _read_optional(dest)
    if current is None:
        return Unit("create", display, {dest: data}, [])
    if current == data:
        return Unit("noop", display, {}, [])
    if not force:
        return Unit("conflict", display, {}, [display])
    return Unit("update", display, {dest: data}, [])


def apply_block(text: str, inner: str) -> str:
    """Return text with the delimited block set to inner. Only the block span changes."""
    eol = "\r\n" if "\r\n" in text else "\n"
    block = BLOCK_START + eol + inner.replace("\n", eol) + eol + BLOCK_END
    starts, ends = text.count(BLOCK_START), text.count(BLOCK_END)
    if starts == 0 and ends == 0:
        head = text.rstrip("\r\n")
        if not head.strip():
            return block + eol
        return head + eol + eol + block + eol
    if starts != 1 or ends != 1:
        raise InstallError(f"the ai-dlc block markers are unbalanced ({starts} start, {ends} end); fix them by hand")
    start = text.index(BLOCK_START)
    end = text.index(BLOCK_END)
    if end < start:
        raise InstallError("the ai-dlc end marker comes before the start marker; fix it by hand")
    return text[:start] + block + text[end + len(BLOCK_END):]


def plan_block(path: Path, display: str, inner: str) -> Unit:
    current = _read_optional(path)
    if current is None:
        text = apply_block("", inner)
        return Unit("create", display, {path: text.encode("utf-8")}, [])
    try:
        before = current.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise InstallError(f"{display} is not valid UTF-8 ({exc.reason})") from exc
    try:
        after = apply_block(before, inner)
    except InstallError as exc:
        raise InstallError(f"{display}: {exc}") from exc
    if after == before:
        return Unit("noop", display, {}, [])
    return Unit("update", display, {path: after.encode("utf-8")}, [])


def _hook_commands(item: object) -> List[str]:
    """Command strings of one hook item: `command` (Claude, Codex, Cursor), `bash` (Copilot), action.command (Kiro)."""
    if not isinstance(item, dict):
        return []
    found = [item[key] for key in ("command", "bash") if isinstance(item.get(key), str)]
    action = item.get("action")
    if isinstance(action, dict) and isinstance(action.get("command"), str):
        found.append(action["command"])
    return found


def _is_ours_item(item: object) -> bool:
    return any(marker in command for command in _hook_commands(item) for marker in HOOK_MARKERS)


def _split_ours(entry: object) -> Tuple[bool, Optional[object]]:
    """Return (found one of our items, the entry without them or None when nothing is left).

    A matcher group ({"matcher": ..., "hooks": [...]}) keeps the user's own items in place.
    """
    inner = entry.get("hooks") if isinstance(entry, dict) else None
    if isinstance(inner, list):
        kept = [item for item in inner if not _is_ours_item(item)]
        if len(kept) == len(inner):
            return False, entry
        if not kept:
            return True, None
        return True, {**entry, "hooks": kept}
    if _is_ours_item(entry):
        return True, None
    return False, entry


def _merge_entries(current: list, ours: list) -> list:
    """Put our entries at the first one's position, drop stale copies, keep every other item."""
    merged: list = []
    placed = False
    for entry in current:
        found, kept = _split_ours(entry)
        if found and not placed:
            merged.extend(ours)
            placed = True
        if kept is not None:
            merged.append(kept)
    if not placed:
        merged.extend(ours)
    return merged


def merge_hooks(existing: dict, ours: dict) -> dict:
    """Merge our hook entries into an existing hook file. Keys we do not own are never changed."""
    merged = dict(existing)
    for key, value in ours.items():
        if key != "hooks":
            merged.setdefault(key, value)
    ours_hooks = ours["hooks"]
    current = existing.get("hooks")
    if current is None:
        merged["hooks"] = ours_hooks
        return merged
    if isinstance(ours_hooks, list):
        if not isinstance(current, list):
            raise InstallError("the hooks key is not a list in an existing hook file")
        merged["hooks"] = _merge_entries(current, ours_hooks)
        return merged
    if not isinstance(current, dict):
        raise InstallError("the hooks key is not an object in an existing hook file")
    hooks = dict(current)
    for event, entries in ours_hooks.items():
        existing_entries = hooks.get(event, [])
        if not isinstance(existing_entries, list):
            raise InstallError(f"hooks.{event} is not a list in an existing hook file")
        hooks[event] = _merge_entries(existing_entries, entries)
    merged["hooks"] = hooks
    return merged


def _load_json_object(path: Path, data: bytes) -> dict:
    try:
        value = json.loads(data.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise InstallError(f"{path}: not valid JSON ({exc})") from exc
    if not isinstance(value, dict):
        raise InstallError(f"{path}: the top level must be a JSON object")
    return value


def plan_hooks(tool: Tool, base: Path) -> Unit:
    assert tool.hooks is not None
    assert tool.hooks_src is not None
    template = (ROOT / tool.hooks_src).read_text(encoding="utf-8")
    ours = json.loads(template.replace(SKILL_PLACEHOLDER, tool.skill_dir))
    dest = _under(base, tool.hooks)
    current = _read_optional(dest)
    if current is None:
        merged, verb = ours, "create"
    else:
        existing = _load_json_object(dest, current)
        merged = merge_hooks(existing, ours)
        if merged == existing:
            return Unit("noop", tool.hooks, {}, [])
        verb = "merge"
    text = json.dumps(merged, indent=2, ensure_ascii=False) + "\n"
    return Unit(verb, tool.hooks, {dest: text.encode("utf-8")}, [])


def plan_reviewer(tool: Tool, base: Path, force: bool) -> Unit:
    assert tool.reviewer is not None
    template, rel = tool.reviewer
    data = (ROOT / template).read_bytes()
    return plan_file(_under(base, rel), rel, data, force)


def plan_units(tools: Sequence[Tool], base: Path, project: bool, with_hooks: bool,
               with_reviewers: bool, force: bool) -> List[Unit]:
    """Units in order, one per destination. A shared destination (skill folder, AGENTS.md) is planned once.

    project=False (the --user install) plans only the skill folders: instruction blocks, hooks and
    reviewers are project files and are never written under the home folder.
    """
    planned: List[Unit] = []
    seen = set()

    def add(key: Tuple[str, str], build: Callable[[], Unit]) -> None:
        if key not in seen:
            seen.add(key)
            planned.append(build())

    for tool in tools:
        add(("skill", tool.skill_dir), lambda t=tool: plan_skill(t.skill_dir, base, force))
        if not project:
            continue
        for name in tool.instructions:
            add(("instructions", name), lambda n=name: plan_block(
                base / n, n, (SHARED / INSTRUCTION_TEMPLATES[n]).read_text(encoding="utf-8").strip("\n")))
        if with_hooks and tool.hooks:
            add(("hooks", tool.hooks), lambda t=tool: plan_hooks(t, base))
        if with_reviewers and tool.reviewer:
            add(("reviewer", tool.reviewer[1]), lambda t=tool: plan_reviewer(t, base, force))
    return planned


# --------------------------------------------------------------------------
# Command line
# --------------------------------------------------------------------------

def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="install.py",
        description="Install the ai-dlc skill and the per-tool adapters.",
    )
    parser.add_argument("--tools", required=True, metavar="LIST",
                        help=f"comma-separated tools: {', '.join(TOOLS)}; or all")
    where = parser.add_mutually_exclusive_group(required=True)
    where.add_argument("--target", metavar="DIR", help="project folder to install into")
    where.add_argument("--user", action="store_true", help="install the skill into the user's home folder")
    parser.add_argument("--with-hooks", action="store_true", help="merge the hook files (project only)")
    parser.add_argument("--with-reviewers", action="store_true", help="copy read-only reviewer agents (project only)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and write nothing")
    parser.add_argument("--force", action="store_true", help="overwrite copied files that differ")
    return parser


def _write_all(units: Sequence[Unit]) -> int:
    writes: Dict[Path, bytes] = {}
    for unit in units:
        for path, data in unit.writes.items():
            writes[path] = data
    for path, data in writes.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return len(writes)


def main(argv: Optional[Sequence[str]] = None, home: Optional[Path] = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        tools = parse_tools(args.tools)
        if args.user and (args.with_hooks or args.with_reviewers):
            raise UsageError("--user installs only the skill; --with-hooks and --with-reviewers need --target")
        if args.user:
            base = Path(home) if home is not None else Path.home()
        else:
            base = Path(args.target)
            if not base.is_dir():
                raise InstallError(f"target {base} is not a directory")
        units = plan_units(tools, base, not args.user, args.with_hooks, args.with_reviewers, args.force)
    except UsageError as exc:
        print(f"install.py: {exc}", file=sys.stderr)
        return 2
    except InstallError as exc:
        print(f"install.py: {exc}", file=sys.stderr)
        return 1

    for warning in duplicate_warnings(tools):
        print(warning, file=sys.stderr)
    for unit in units:
        print(f"{unit.verb:<{VERB_WIDTH}} {unit.display}")
    conflicts = [path for unit in units for path in unit.conflicts]
    if conflicts:
        for path in conflicts:
            print(f"differs: {path}", file=sys.stderr)
        print("install.py: refused, the files above exist and differ; re-run with --force to overwrite",
              file=sys.stderr)
        return 1
    if args.dry_run:
        print("dry run: nothing written")
        return 0
    try:
        count = _write_all(units)
    except OSError as exc:
        print(f"install.py: write failed: {exc}", file=sys.stderr)
        return 1
    print(f"done: {count} file(s) written")
    return 0


if __name__ == "__main__":
    sys.exit(main())
