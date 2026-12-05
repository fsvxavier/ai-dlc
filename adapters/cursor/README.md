# Cursor

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`) and the `AGENTS.md` block. The `.cursor/` folders are still read by the current agent, even though the product has been renamed.

- `--with-hooks`: `.cursor/hooks.json` (version 1, flat list, camelCase events). `beforeSubmitPrompt` records each reply; `preToolUse`, `beforeShellExecution` and `beforeReadFile` run the five guards (`hook_guard.py pre-tool --host cursor`, deny as `{"permission": "deny"}`); `afterFileEdit` and `afterShellExecution` run `artifact-record` (`hook_guard.py post-tool --host cursor`), which records artifact writes the agent left unrecorded; `stop` runs the state reminder.
- `--with-reviewers`: `.cursor/agents/aidlc-reviewer.md` with `readonly: true`.
- Cursor has no hook before a file edit other than `preToolUse`; its `tool_input` for writes is not documented, so the guard reads `file_path`, `path` and patch text when present. A crashing or timed-out Cursor hook fails open unless `failClosed` is set.
