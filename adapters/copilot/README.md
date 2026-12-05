# Copilot

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`). Copilot's cloud agent, command-line tool and editor read that folder, and also read `.claude/skills`.

- `AGENTS.md`: the instruction block (documented for the cloud agent; other surfaces were not verified).
- `--with-hooks`: `.github/hooks/aidlc.json` (version 1, `bash` entries). The cloud agent runs only `bash` entries. The field that carries the prompt text in `userPromptSubmitted` is not verified; check it before relying on reply recording.
- `--with-reviewers`: `.github/agents/aidlc-reviewer.agent.md` with `tools: ["read", "search"]`.
- No write guard.
