# Copilot

Installs the skill to `.agents/skills/ai-dlc/` (user level: `~/.agents/skills/ai-dlc/`). Copilot's cloud agent, command-line tool and editor read that folder, and also read `.claude/skills`.

- `AGENTS.md`: the instruction block (documented for the cloud agent; other surfaces were not verified).
- `--with-hooks`: `.github/hooks/aidlc.json` (version 1, `bash` entries). The cloud agent runs only `bash` entries. `userPromptSubmitted` records each reply from its `prompt` field; `preToolUse` runs the five guards (`hook_guard.py pre-tool --host copilot`, reading `toolName` and `toolArgs`, deny as `{"permissionDecision": "deny"}`); `postToolUse` runs `artifact-record` (`hook_guard.py post-tool --host copilot`), which records artifact writes the agent left unrecorded; `agentStop` runs the state reminder.
- `--with-reviewers`: `.github/agents/aidlc-reviewer.agent.md` with `tools: ["read", "search"]`.
