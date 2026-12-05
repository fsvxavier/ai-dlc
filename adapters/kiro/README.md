# Kiro

Installs the skill to `.kiro/skills/ai-dlc/`. Kiro CLI also reads `.agents/skills`, but `.kiro/skills` wins on the same name, so the installer does not count it as a duplicate.

- `AGENTS.md`: the instruction block (always loaded).
- `--with-hooks`: `.kiro/hooks/aidlc.json` (`version: v1`, PascalCase triggers). `UserPromptSubmit` records each reply (the prompt comes from the payload or the `USER_PROMPT` environment variable); `PreToolUse` (matcher `*`) runs the five guards with `hook_guard.py pre-tool --host kiro`, which refuses by writing the reason to stderr and exiting 2; `PostToolUse` (matcher `*`) runs `artifact-record` (`hook_guard.py post-tool --host kiro`), which records artifact writes the agent left unrecorded; `Stop` runs the reminder. Kiro's Stop output is not verified, so treat the reminder as debug-only. The exit-2 refusal follows the Kiro CLI hook documentation and was not run against an installed copy.
- `--with-reviewers`: `.kiro/agents/aidlc-reviewer.md`. It loads the skill through a `skill://` resource and the steering files through `file://.kiro/steering/**/*.md` (custom agents need both). Tool names in its `tools` list are not verified against a Kiro release; check them before relying on the read-only rule.
