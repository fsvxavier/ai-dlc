# Kiro

Installs the skill to `.kiro/skills/ai-dlc/`. Kiro CLI also reads `.agents/skills`, but `.kiro/skills` wins on the same name, so the installer does not count it as a duplicate.

- `AGENTS.md`: the instruction block (always loaded).
- `--with-hooks`: `.kiro/hooks/aidlc.json` with a Stop reminder only. Kiro's Stop output is not verified, so treat the reminder as debug-only. No prompt-submit trigger is verified for Kiro, so replies are not recorded automatically there; record them with `aidlc.py human-turn`.
- `--with-reviewers`: `.kiro/agents/aidlc-reviewer.md`. It loads the skill through a `skill://` resource and the steering files through `file://.kiro/steering/**/*.md` (custom agents need both). Tool names in its `tools` list are not verified against a Kiro release; check them before relying on the read-only rule.
