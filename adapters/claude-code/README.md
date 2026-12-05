# Claude Code

Installs the skill to `.claude/skills/ai-dlc/` (user level: `~/.claude/skills/ai-dlc/`). Claude Code does not read `.agents/skills`.

- `CLAUDE.md`: a block that imports `@AGENTS.md`. Claude Code reads AGENTS.md directly only when no CLAUDE.md exists, so the import is needed.
- `--with-hooks`: merges into `.claude/settings.json`.
  - UserPromptSubmit records each reply (`hook_human_turn.py`).
  - PreToolUse on Edit, Write, MultiEdit, NotebookEdit, Read, Grep, Glob and Bash (`hook_guard.py pre-tool --host claude`) runs the five guards in `plugins/ai-dlc/skills/ai-dlc/references/hooks.md`: `audit-guard`, `review-scope`, `artifact-freeze`, `install-guard` and `write-guard`. The write guard denies a write outside `aidlc/` until the plan is approved. It opens on the first of these in the audit log: the plan-approval question answered `approve` (`DECISION_RECORDED stage=code-generation question_kind=plan-approval decision=approve`); `GATE_APPROVED stage=code-generation`; the scope has `plan_approval: off` and `STAGE_STARTED stage=code-generation` exists; or scope `lean` with `GATE_APPROVED stage=requirements-analysis`. Best effort: it fails open on any error, and with no active intent it allows the write.
  - Stop (`hook_guard.py stop`) prints the state findings as a `systemMessage`, at most three times in a row for the same findings. It never blocks.
  - Each guard can be turned off for one intent with `- <guard>: off` under `## Hooks` in `aidlc-state.md`.
  - The project root is `CLAUDE_PROJECT_DIR` when Claude Code sets it, else the hook payload's `cwd`.
- `--with-reviewers`: `.claude/agents/aidlc-reviewer.md` with `tools: Read, Grep, Glob`.
