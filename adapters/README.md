# Adapters

`install.py` copies the skill from `plugins/ai-dlc/skills/ai-dlc/` into a project (`--target DIR`) or, for the skill only, into the user's home (`--user`). Hook files and reviewer agents that the marketplace plugin also uses live only in `plugins/ai-dlc/` (`hooks/hooks.json` for Claude Code and Codex, `cursor/`, `com.github.copilot/`, `agents/`); this folder holds what only the installer needs.

- `shared/`: the instruction blocks written between `<!-- ai-dlc:start -->` and `<!-- ai-dlc:end -->` in `AGENTS.md` and `CLAUDE.md`.
- Hook files (with `--with-hooks`): `plugins/ai-dlc/hooks/hooks.json` (Claude Code, Codex), `plugins/ai-dlc/cursor/hooks.json`, `plugins/ai-dlc/com.github.copilot/hooks/hooks.json` and `adapters/kiro/hooks.json`. Each launcher looks for the helper under the plugin-root variables first, then under `{{SKILL_DIR}}`, which the installer replaces with the skill folder it writes. Hook files are merged, not replaced: other keys and other items stay (also other commands in the same matcher group); only the items whose command calls `hook_human_turn.py` or `hook_guard.py` are replaced.
- Reviewer agents (with `--with-reviewers`): `plugins/ai-dlc/agents/` (Claude Code), `plugins/ai-dlc/cursor/agents/`, `plugins/ai-dlc/com.github.copilot/agents/`, and `adapters/<tool>/aidlc-reviewer.*` for Codex, OpenCode, Kilo Code and Kiro.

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
- Hooks are best effort and optional. Each hook command is a `python3 -c` launcher that runs the helper only when the file exists and swallows every other exception. It passes on only exit code 2, which `hook_guard.py --host kiro` uses on purpose to refuse a call; a missing skill folder or a broken helper exits 0 and does not block the tool. The skill works without the hooks.
- The guards (`hook_guard.py pre-tool --host <tool>`, described in `plugins/ai-dlc/skills/ai-dlc/references/hooks.md`) run on Claude Code, Codex, Cursor, Copilot and Kiro. They read the audit log and the state file and fail open on any error. The project root is `CLAUDE_PROJECT_DIR` when set, else the hook payload's `cwd`, else its first `workspace_roots` entry.
- Stop reminders are a `systemMessage` in JSON. Claude Code shows it; the other tools' output for the Stop hook is not shown to the person and is for debugging only.
- Windows: the launchers call `python3`. Where only `py` or `python` is on the PATH, edit the hook file or install a `python3` alias; a missing `python3` makes the hook a non-blocking error on Windows, not a block.
- Hook files are written with `indent=2` and `ensure_ascii=False` when the installer merges them, so their formatting changes on the first merge. Comments are not kept.
- A write that fails part-way (for example a disk error during a multi-file install) has no rollback. Files already written stay; re-run the installer, which is idempotent for identical files.
- OpenCode: the reviewer uses the newer `permissions` list. Versions older than that schema ignore it, so the reviewer is not read-only there; check the installed version.
- Field names and event names follow the tool docs as checked on 2026-12-05. Kiro reviewer `tools` names and the `skill://` resource path are not verified against a Kiro release. Re-check them when a tool updates, and against the installed version before relying on a hook.
