# Codex

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`) and the `AGENTS.md` block.

- `--with-hooks`: `.codex/hooks.json` records each reply (UserPromptSubmit) and reminds about state problems (Stop). Codex asks for trust of non-managed hooks through its hooks review, so accept them once.
- `--with-reviewers`: `.codex/agents/aidlc-reviewer.toml`. The file cannot make the agent read-only; the rule is an instruction only.
- No write guard: the pre-write guard is implemented for Claude Code only.
