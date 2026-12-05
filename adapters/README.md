# Adapters

`install.py` copies the templates in these folders into a project (`--target DIR`) or, for the skill only, into the user's home (`--user`).

- `shared/`: the instruction blocks written between `<!-- ai-dlc:start -->` and `<!-- ai-dlc:end -->` in `AGENTS.md` and `CLAUDE.md`.
- `<tool>/hooks.json` (with `--with-hooks`): the hook file for that tool. `{{SKILL_DIR}}` becomes the skill folder the installer writes. Hook files are merged, not replaced: other keys and entries stay; only the entries that call `hook_human_turn.py` or `hook_guard.py` are replaced.
- `<tool>/aidlc-reviewer.*` (with `--with-reviewers`): a read-only reviewer agent in the tool's format.

| Tool | Skill folder (project) | Hooks | Reviewer |
|---|---|---|---|
| claude-code | `.claude/skills/ai-dlc/` | `.claude/settings.json` | `.claude/agents/` |
| codex | `.agents/skills/ai-dlc/` | `.codex/hooks.json` | `.codex/agents/` (TOML) |
| cursor | `.agents/skills/ai-dlc/` | `.cursor/hooks.json` | `.cursor/agents/` |
| copilot | `.agents/skills/ai-dlc/` | `.github/hooks/aidlc.json` | `.github/agents/` (`.agent.md`) |
| opencode | `.agents/skills/ai-dlc/` | none | `.opencode/agents/` |
| kilo | `.agents/skills/ai-dlc/` | none | `.kilo/agents/` |
| kiro | `.kiro/skills/ai-dlc/` | `.kiro/hooks/aidlc.json` | `.kiro/agents/` |

Caveats:
- Hooks are best effort and optional. Every hook exits 0, so a broken hook never blocks the tool, and the skill works without them.
- Only Claude Code gets the pre-write guard.
- Field names and event names follow the tool docs as checked on 2026-12-05. Re-check them when a tool updates, and against the installed version before relying on a hook.
