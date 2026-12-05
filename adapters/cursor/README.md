# Cursor

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`) and the `AGENTS.md` block. The `.cursor/` folders are still read by the current agent, even though the product has been renamed.

- `--with-hooks`: `.cursor/hooks.json` (version 1, flat list, camelCase events). `beforeSubmitPrompt` records each reply; `stop` runs the state reminder.
- `--with-reviewers`: `.cursor/agents/aidlc-reviewer.md` with `readonly: true`.
- No write guard. A crashing or timed-out Cursor hook fails open unless `failClosed` is set.
