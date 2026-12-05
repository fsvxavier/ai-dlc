# Optional host hooks

Load this file when a tool call is denied with a message that starts with `AI-DLC:`, or when the person asks what the hooks do
or how to turn one off.

The skill is correct without hooks: every rule below is also a rule in `SKILL.md`. Where the host can run hooks and the person
installed them (`install.py --with-hooks`), `scripts/hook_human_turn.py` and `scripts/hook_guard.py` enforce some of those rules
before a tool runs. A hook never approves anything and never writes `audit.md` itself; it records a message or an artifact write through `aidlc.py`, or refuses a call.
Every hook allows the call when there is no active intent or when it cannot read its input.

## What each hook does

| Hook | When it acts | What it refuses or does | What to do when it refuses |
|---|---|---|---|
| `human-turn` | The person sends a message | Records the message as `HUMAN_TURN`, secrets masked | Nothing: skip your own record of that message (rule 8) |
| `write-guard` | A write outside `aidlc/` | Refuses it until the plan is approved (rule 1) | Finish the plan under `aidlc/`, present the gate and wait |
| `audit-guard` | A write to `audit.md` by a file tool or a shell redirect | Refuses it: only `aidlc.py` writes the audit log (rule 2) | Record the event with `aidlc.py audit <EVENT> ...` |
| `artifact-freeze` | A write to an artifact whose review verdict is `READY` | Refuses it until `ARTIFACT_UPDATED stage=<slug> path=<file>` is recorded | Record `ARTIFACT_UPDATED` first (this voids the verdict), edit, set the stage to `[R]`, request a new review |
| `review-scope` | A per-unit review is open (`REVIEW_REQUESTED ... unit=<u>` with no verdict yet) | Refuses any read, write or command that reaches `construction/<other-unit>/` | Keep the review inside the unit and the shared contracts; write a cross-unit doubt as a finding |
| `install-guard` | A shell command that installs a system tool (`sudo`, `apt-get install`, `brew install`, `npm install -g`, `pip install --user`, `cargo install`, `curl ... \| sh`) | Refuses it unless the person approved that tool into the plan; `sudo` is always refused (rule 7) | Name the tool, record it as `not available`, ask the person. If they add it to the plan, record `DECISION_RECORDED stage=<slug> question_kind=system-install decision=approve package=<name>` after their reply |
| `artifact-record` | After a write or shell tool runs, and when the turn ends | Records `ARTIFACT_CREATED` or `ARTIFACT_UPDATED stage=<slug> path=<file> by=hook` for each artifact file (`<phase>/<stage>/...`, `<phase>/<stage>.md`, `<phase>/<stage>-questions.md`, `construction/<unit>/...`) that is new or changed and that you did not record since its last scan. Refuses nothing | Nothing. Keep recording your own writes (rule 2); when your record repeats the hook's latest one, the script skips it. A hook record of an edit to a `READY` artifact voids the verdict: set the stage to `[R]` and request a new review |
| `stop-reminder` | The turn ends | Shows the `validate-state` findings, at most 3 times in a row for the same findings. Never blocks | Fix the findings |

The script refuses two things on every tool, with or without hooks: a `GATE_APPROVED` that does not close the latest
`GATE_PRESENTED` of the same stage (and unit) with a `HUMAN_TURN` between them, and a `HUMAN_TURN` whose words repeat the
latest one when no gate or questions file was put to the person since. Never work around a refusal: it means the approval or
the message did not happen.

## Turning a hook off

Each intent's `aidlc-state.md` has a `## Hooks` section with one line per hook. Change `on` to `off` only when the person asks
for it, and record `DECISION_RECORDED stage=<slug> question_kind=hook-setting decision=<hook>-off` after their reply. Turning a
hook off does not turn the rule off: the rule in `SKILL.md` still applies.

## Which tools run which hooks

| Tool | Message recording | Guards before a tool runs | Artifact recording | Stop reminder |
|---|---|---|---|---|
| Claude Code | yes | all five, on Edit, Write, MultiEdit, NotebookEdit, Read, Grep, Glob and Bash | after Edit, Write, MultiEdit, NotebookEdit and Bash | shown to the agent |
| Codex | yes | all five, on Bash and file patches (file reads go through the shell) | after Bash and file patches | debug only |
| Cursor | yes | all five, through `preToolUse`, `beforeShellExecution` and `beforeReadFile` | `afterFileEdit`, `afterShellExecution` | debug only |
| Copilot | yes (`prompt` field) | all five, through `preToolUse` | `postToolUse` | debug only |
| Kiro | yes (`USER_PROMPT` or the payload) | all five, through `PreToolUse`; a refusal exits 2 | `PostToolUse` | debug only |
| OpenCode, Kilo Code | no | no | no | no |
