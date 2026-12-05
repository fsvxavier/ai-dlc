# Claude Code

Installs the skill to `.claude/skills/ai-dlc/` (user level: `~/.claude/skills/ai-dlc/`). Claude Code does not read `.agents/skills`.

- `CLAUDE.md`: a block that imports `@AGENTS.md`. Claude Code reads AGENTS.md directly only when no CLAUDE.md exists, so the import is needed.
- `--with-hooks`: merges into `.claude/settings.json`. UserPromptSubmit records each reply; PreToolUse on Edit, Write and MultiEdit denies writes outside `aidlc/` until the plan gate is approved (best effort: it reads the audit log and fails open on error); Stop prints the state reminder and never blocks.
- `--with-reviewers`: `.claude/agents/aidlc-reviewer.md` with `tools: Read, Grep, Glob`.
