# Codex

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`) and the `AGENTS.md` block.

- `--with-hooks`: `.codex/hooks.json` records each reply (UserPromptSubmit), runs the five guards before Bash and file patches (PreToolUse; the file is the plugin's `plugins/ai-dlc/hooks/hooks.json`, shared with Claude Code, whose deny format Codex also reads), records artifact writes the agent left unrecorded after Bash and file patches (PostToolUse, `hook_guard.py post-tool`) and reminds about state problems (Stop). Codex asks for trust of non-managed hooks through its hooks review, so accept them once.
- `--with-reviewers`: `.codex/agents/aidlc-reviewer.toml`. The file cannot make the agent read-only; the rule is an instruction only.
- Codex reads files through the shell, so `review-scope` checks the command text there. Codex documents tool hooks as a guardrail, not a complete enforcement boundary.
