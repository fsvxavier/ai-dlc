# Kilo Code

Installs the skill to `.agents/skills/ai-dlc/`, which Kilo Code loads by default. `.claude/skills` is read only when Claude compatibility is on, so the installer does not count it as a duplicate.

- `AGENTS.md`: the instruction block (Kilo Code reads AGENTS.md at the root).
- `--with-reviewers`: `.kilo/agents/aidlc-reviewer.md`, a subagent with `permission: {edit: deny, bash: deny}`. Global agents live in `~/.config/kilo/agents`, which `--user` does not write.
- No hooks.
