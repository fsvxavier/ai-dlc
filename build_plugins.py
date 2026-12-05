#!/usr/bin/env python3
"""Build the marketplace plugin folders from the skill and the adapters (stdlib only, Python >= 3.9).

    build_plugins.py            write plugins/ and the marketplace catalogs
    build_plugins.py --check    exit 1 when the committed files differ from a fresh build

The skill source (skill/ai-dlc/) and the adapters (adapters/<tool>/) stay the only hand-edited copies.
This script copies them into the layouts each tool's plugin system reads:

  plugins/ai-dlc/            one plugin for Claude Code, Codex, Cursor and Copilot:
      .claude-plugin/plugin.json    Claude Code (default dirs: skills/, agents/, hooks/hooks.json)
      .codex-plugin/plugin.json     Codex (skills/, hooks/hooks.json in the Claude format)
      .cursor-plugin/plugin.json    Cursor (cursor/hooks.json, cursor/agents/)
      .github/plugin/plugin.json    Copilot (copilot/hooks.json, copilot/agents/); searched before .claude-plugin/
  plugins/ai-dlc-kiro/       a Kiro power (Agent Plugins plugin.json at its root; skills only)
  .claude-plugin/marketplace.json   catalog for Claude Code and Copilot
  .agents/plugins/marketplace.json  catalog for Codex
  .cursor-plugin/marketplace.json   catalog for Cursor (team import)

Hook commands find the installed plugin through the first of CLAUDE_PLUGIN_ROOT, PLUGIN_ROOT,
CURSOR_PLUGIN_ROOT and COPILOT_PLUGIN_ROOT that holds the helper, and do nothing when none does.

Exit codes: 0 ok, 1 --check found differences, 2 usage error.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Dict

ROOT = Path(__file__).resolve().parent
SKILL_SRC = ROOT / "skill" / "ai-dlc"
ADAPTERS = ROOT / "adapters"
PLUGINS = ROOT / "plugins"
NAME = "ai-dlc"
VERSION = "0.2.0"
OWNER = "fsvxavier"
REPOSITORY = "https://github.com/fsvxavier/ai-dlc"
LICENSE = "Apache-2.0"
DESCRIPTION = ("AI-Driven Development Life Cycle: a gated, auditable process from intent to operation, sized to the "
               "task (lean fix to full system), with human approval at every gate.")
KEYWORDS = ["ai-dlc", "aidlc", "workflow", "requirements", "design", "approval-gates", "audit"]
SKIP_DIRS = {"__pycache__", "evals"}
SKIP_SUFFIXES = {".pyc"}
ROOT_ENV = ("CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT", "CURSOR_PLUGIN_ROOT", "COPILOT_PLUGIN_ROOT")
_PATH_LINE = re.compile(r"p=[^\n]*?scripts/(hook_[a-z_]+\.py)'\)?")
KIRO_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"


def _json(data: object) -> bytes:
    return (json.dumps(data, indent=2, ensure_ascii=False) + "\n").encode("utf-8")


def skill_files() -> Dict[str, bytes]:
    files: Dict[str, bytes] = {}
    for path in sorted(SKILL_SRC.rglob("*")):
        rel = path.relative_to(SKILL_SRC)
        if not path.is_file() or rel.parts[0] in SKIP_DIRS or any(p in SKIP_DIRS for p in rel.parts) \
                or path.suffix in SKIP_SUFFIXES:
            continue
        files[rel.as_posix()] = path.read_bytes()
    return files


def _plugin_path(helper: str) -> str:
    """Python source that sets p to the helper inside the installed plugin, or '' when none is found."""
    names = ",".join(f"'{name}'" for name in ROOT_ENV)
    return (f"c=[os.path.join(os.environ.get(k) or '','skills','{NAME}','scripts','{helper}') for k in ({names})]"
            f"\\np=next((x for x in c if os.path.isfile(x)),'')")


def plugin_hooks(tool: str) -> bytes:
    """The adapter's hook file with each helper path replaced by the plugin-root lookup."""
    text = (ADAPTERS / tool / "hooks.json").read_text(encoding="utf-8")
    rewritten, count = _PATH_LINE.subn(lambda m: _plugin_path(m.group(1)), text)
    if count == 0 or "{{SKILL_DIR}}" in rewritten:
        raise RuntimeError(f"adapters/{tool}/hooks.json: helper paths not recognised")
    json.loads(rewritten)
    return rewritten.encode("utf-8")


def build() -> Dict[str, bytes]:
    """Relative path (from the repository root) -> bytes, for every generated file."""
    out: Dict[str, bytes] = {}
    base = f"plugins/{NAME}"
    kiro = f"plugins/{NAME}-kiro"
    author = {"name": OWNER, "url": f"https://github.com/{OWNER}"}
    common = {"name": NAME, "version": VERSION, "description": DESCRIPTION}
    for rel, data in skill_files().items():
        out[f"{base}/skills/{NAME}/{rel}"] = data
        out[f"{kiro}/skills/{NAME}/{rel}"] = data

    # Claude Code: default component folders.
    out[f"{base}/.claude-plugin/plugin.json"] = _json({
        **common, "author": author, "homepage": REPOSITORY, "repository": REPOSITORY, "license": LICENSE,
        "keywords": KEYWORDS,
    })
    out[f"{base}/hooks/hooks.json"] = plugin_hooks("claude-code")
    out[f"{base}/agents/aidlc-reviewer.md"] = (ADAPTERS / "claude-code" / "aidlc-reviewer.md").read_bytes()
    # Codex: skills/ and hooks/hooks.json (Claude-format hooks; Codex also sets CLAUDE_PLUGIN_ROOT).
    out[f"{base}/.codex-plugin/plugin.json"] = _json({
        **common, "author": author, "homepage": REPOSITORY, "repository": REPOSITORY, "license": LICENSE,
        "keywords": KEYWORDS, "skills": "./skills/",
    })
    # Cursor: its own hook file and reviewer.
    out[f"{base}/.cursor-plugin/plugin.json"] = _json({
        **common, "author": author, "homepage": REPOSITORY, "repository": REPOSITORY, "license": LICENSE,
        "keywords": KEYWORDS, "skills": "./skills/", "agents": "./cursor/agents/", "hooks": "./cursor/hooks.json",
    })
    out[f"{base}/cursor/hooks.json"] = plugin_hooks("cursor")
    out[f"{base}/cursor/agents/aidlc-reviewer.md"] = (ADAPTERS / "cursor" / "aidlc-reviewer.md").read_bytes()
    # Copilot: legacy manifest in .github/plugin/ (searched before .claude-plugin/).
    out[f"{base}/.github/plugin/plugin.json"] = _json({
        **common, "author": author, "homepage": REPOSITORY, "repository": REPOSITORY, "license": LICENSE,
        "keywords": KEYWORDS, "skills": "./skills/", "agents": "./copilot/agents/", "hooks": "./copilot/hooks.json",
    })
    out[f"{base}/copilot/hooks.json"] = plugin_hooks("copilot")
    out[f"{base}/copilot/agents/aidlc-reviewer.agent.md"] = \
        (ADAPTERS / "copilot" / "aidlc-reviewer.agent.md").read_bytes()
    # Kiro power: Agent Plugins manifest at the power root; powers carry skills, not hooks or agents.
    out[f"{kiro}/plugin.json"] = _json({
        "$schema": KIRO_SCHEMA, **common, "author": {"name": OWNER}, "keywords": KEYWORDS,
        "homepage": REPOSITORY, "repository": REPOSITORY, "license": LICENSE,
    })

    entry = {"name": NAME, "source": f"./plugins/{NAME}", "description": DESCRIPTION, "version": VERSION}
    out[".claude-plugin/marketplace.json"] = _json({
        "name": NAME, "owner": {"name": OWNER}, "metadata": {"description": DESCRIPTION, "version": VERSION},
        "plugins": [entry],
    })
    out[".agents/plugins/marketplace.json"] = _json({
        "name": NAME, "interface": {"displayName": "AI-DLC"},
        "plugins": [{"name": NAME, "source": {"source": "local", "path": f"./plugins/{NAME}"},
                     "policy": {"installation": "AVAILABLE", "authentication": "ON_INSTALL"},
                     "category": "Productivity"}],
    })
    out[".cursor-plugin/marketplace.json"] = _json({
        "name": NAME, "owner": {"name": OWNER}, "metadata": {"description": DESCRIPTION, "version": VERSION},
        "plugins": [entry],
    })
    return out


def _existing() -> Dict[str, bytes]:
    found: Dict[str, bytes] = {}
    for folder in (PLUGINS / NAME, PLUGINS / f"{NAME}-kiro"):
        if folder.is_dir():
            for path in folder.rglob("*"):
                if path.is_file() and "__pycache__" not in path.parts and path.suffix not in SKIP_SUFFIXES:
                    found[path.relative_to(ROOT).as_posix()] = path.read_bytes()
    for rel in (".claude-plugin/marketplace.json", ".agents/plugins/marketplace.json",
                ".cursor-plugin/marketplace.json"):
        if (ROOT / rel).is_file():
            found[rel] = (ROOT / rel).read_bytes()
    return found


def main(argv=None) -> int:
    parser = argparse.ArgumentParser(description="Build the marketplace plugin folders.")
    parser.add_argument("--check", action="store_true", help="compare instead of writing (exit 1 on differences)")
    args = parser.parse_args(argv)
    wanted = build()
    current = _existing()
    stale = sorted(set(current) - set(wanted))
    changed = sorted(rel for rel, data in wanted.items() if current.get(rel) != data)
    if args.check:
        for rel in changed:
            print(f"differs: {rel}")
        for rel in stale:
            print(f"stale: {rel}")
        if changed or stale:
            print("run: python3 build_plugins.py", file=sys.stderr)
            return 1
        print("ok")
        return 0
    for rel in stale:
        (ROOT / rel).unlink()
    for rel in changed:
        path = ROOT / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(wanted[rel])
    print(f"wrote {len(changed)} file(s), removed {len(stale)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
