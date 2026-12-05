# OpenCode

Installs the skill to `.agents/skills/ai-dlc/` (OpenCode also reads `.opencode/skills` and `.claude/skills`; a copy in `.claude/skills` is reported by the installer as a duplicate).

- `AGENTS.md`: the instruction block. OpenCode falls back to CLAUDE.md only in folders without AGENTS.md.
- `--with-reviewers`: `.opencode/agents/aidlc-reviewer.md`, a subagent that denies edit and shell. The file uses the newer `permissions` list; the older `permission` map is noted in the file. Check which form the installed version accepts.
- No hooks. OpenCode hooks are plugins, which this installer does not ship.
