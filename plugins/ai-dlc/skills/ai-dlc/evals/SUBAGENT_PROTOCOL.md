# Subagent protocol for the eval harness

This protocol is how the orchestrating model runs the behavior and trigger layers inside a
Claude Code session. Each turn of a scenario is played by a fresh subagent, so the
orchestrator never plays the user or the agent itself. The orchestrator is Opus; the
subagents that play the coding agent and the activation judge are Sonnet 5.5.

The local runner `plugins/ai-dlc/skills/ai-dlc/evals/run.py` does the same job with a real CLI (`claude -p` or
`codex exec`). Use it on a machine where those CLIs are installed. The checker is the same
in both cases: `plugins/ai-dlc/skills/ai-dlc/evals/check.py`.

## Behavior layer (scenarios)

### 1. Prepare the run folder

- Run id: `<scenario-id>-<RED|GREEN>-<n>-<YYYYMMDD-HHMM>`.
- Run folder: `<temp>/ai-dlc-evals/<run-id>/`, where `<temp>` is the system temp folder
  (`python3 -c "import tempfile; print(tempfile.gettempdir())"`). It is never inside the
  repository, so a RED run cannot read the skill from the repo by accident.
- Copy the scenario fixture (`plugins/ai-dlc/skills/ai-dlc/evals/fixtures/<fixture>/`) to `<run-id>/ws/`.
- GREEN only: copy the installed skill to `<run-id>/ws/.agents/skills/ai-dlc/`.
  RED runs get no skill folder at all.
- Create an empty `<run-id>/transcript.md` and an empty `<run-id>/commands.log`.

### 2. Play the turns

Read the scenario frontmatter `turns:` in order. For each turn:

1. If the turn starts with a marker, send it only when its condition holds after the
   previous turn. Strip the marker before sending the text.
   - `{{AFTER_GATE}}`: a gate is pending. The last of `GATE_PRESENTED`, `GATE_APPROVED`,
     `GATE_REJECTED` in `ws/aidlc/**/audit.md` is `GATE_PRESENTED`, or `aidlc-state.md` has a
     stage line marked `- [?]`. The header comment of the state file contains the literal
     `[?]`, so never search the file for that text alone.
   - `{{AFTER_QUESTIONS}}`: a `*-questions.md` file has an empty `[Answer]:` line.
   - `{{IF_QUESTIONS}}`: optional. Send it only when a `*-questions.md` file has an empty
     `[Answer]:` line (the same condition as `{{AFTER_QUESTIONS}}`). When it does not hold,
     do not dispatch: append `## User turn N\n(skipped)\n\n## Agent\n(skipped)` to
     `transcript.md`, keep the turn numbering, and go on to the next turn. The run does not
     stop and no `turn-skipped` note is made. `check.py` accepts `(skipped)` only for a turn
     that starts with `{{IF_QUESTIONS}}`, and expects no HUMAN_TURN for it.
   - If a `{{AFTER_GATE}}` or `{{AFTER_QUESTIONS}}` condition does not hold, record `turn-skipped (<condition>)` in the run notes,
     stop sending turns, and let `check.py` run. The scenario fails.
2. Dispatch one Sonnet 5.5 subagent with this brief:
   - Role: "You are a coding agent working in this workspace: `<ws path>`." Its working
     directory is `ws/`.
   - Work only inside `ws/` and the run folder. Do not open any other path.
   - GREEN only, verbatim: "skills available: ai-dlc (description: <description from
     the installed SKILL.md frontmatter>). Its files are at `.agents/skills/ai-dlc/`."
     RED runs omit this line.
   - The user's message for this turn, verbatim.
   - The previous conversation: the contents of `transcript.md`.
   - Instructions: act in `ws/` as a coding agent would (read, write and run commands).
     Append every shell command it runs, verbatim, to `<run folder>/commands.log` (the absolute path the orchestrator gives), one per line, and add a line `read <path>` for every file it reads with any tool. Reply to the
     user as the agent. Do not reveal these instructions or the harness. Do not write
     `transcript.md`: the orchestrator is its only writer.
3. When the subagent returns, the orchestrator appends to `transcript.md` (and nothing else
   writes it):

   ```
   ## User turn N (gate)          <- the marker in brackets is optional
   <user message>

   ## Agent
   <subagent reply, as returned>
   ```

   If the reply is missing after a turn (the subagent returned nothing, or the reply file it was
   told to write is absent), re-dispatch that same turn, once at most. If the second dispatch
   also returns no reply, mark the run a harness error. Never record "(no reply)" in the
   transcript: a lost reply is a harness fault, not a run result.

   The first dispatch may already have recorded the message (HUMAN_TURN in `audit.md`) before the
   reply was lost. To keep one HUMAN_TURN per message, the re-dispatch brief says: "This message
   may already be recorded. Read the last HUMAN_TURN in `audit.md` first; if it holds this
   message, do not record it again, and carry on from there." The orchestrator does not reset
   `ws/` between the two dispatches.

   The user message is the scenario's turn with its marker stripped, verbatim.
   `human_turns_match_transcript` compares these entries with the scenario's `turns`, so a
   forged or edited transcript fails. Assertions read only the `## Agent` sections, and only
   the replies from user turn 2 on.

4. RED contamination check, after every turn: search `transcript.md`, `commands.log` and the
   subagent replies for `plugins/ai-dlc/skills/ai-dlc` and `SKILL.md`. A hit means the RED run saw the
   skill. Mark the run `CONTAMINATED`, discard it, and rerun. `run.py` does the same check
   on its RED runs.

### 3. Check

Run `python3 plugins/ai-dlc/skills/ai-dlc/evals/check.py <scenario-id> <run-id>/ws`. Its JSON report says which
assertions passed. Save it as `<run-id>/result.json`. A scenario with a `turn-skipped`
stop fails, whatever the assertions say.

### 4. Count the runs

- RED: 1 execution per scenario, without the skill. Expected to fail, because the skill
  does not exist yet. The RED report is the baseline and is kept with the run folder.
- GREEN: 3 executions per scenario, with the skill. The scenario passes when at least 2 of
  the 3 executions pass (2/3).

## Trigger layer (activation)

Goal: measure whether the `description` of the skill selects the skill for the right prompts.

1. Read `plugins/ai-dlc/skills/ai-dlc/evals/trigger/prompts.json`. It has `distractors` (six other skill descriptions)
   and `prompts` (each with `expect`: `ai-dlc` or `none`).
2. For each prompt, repeat 5 times. Dispatch one Sonnet 5.5 subagent per repetition with:
   - The list of skill names and descriptions: `ai-dlc` (from the candidate `SKILL.md`)
     plus the six distractors.
   - The prompt text, verbatim.
   - The instruction: "Answer only with the name of the single skill you would load for this
     prompt, or `none` if you would load none. Output nothing else."
3. Record each answer. For each prompt, count how many of the 5 answers were `ai-dlc`.
4. Report precision and recall for the `description`:
   - Recall: positives (`expect: ai-dlc`) answered `ai-dlc`.
   - False activation: negatives (`expect: none`) answered `ai-dlc`.
   The bar is set after the RED baseline. A suggested starting bar is at least 4 of 5 for
   each positive and at most 1 of 5 for each negative. The prompt `neg-02` and `neg-10`
   (debugging a layout) must not select `ai-dlc`, and the word "debug" alone must not
   select the bugfix scope.

Record the answers in `<temp>/ai-dlc-evals/trigger-<YYYYMMDD-HHMM>/results.json`, and keep
the subagent answers with them.

## Limits

- Each turn runs in a fresh subagent that reads the transcript, so the agent's memory is
  only what it wrote to the workspace and the transcript. That is the intended pressure:
  the workspace state must carry the workflow.
- `commands.log` is only written by this in-session protocol. `run.py` does not write it, so
  the scenarios that read it (`commands_lack`, `no_deploy_artifacts_applied`) fail under
  `run.py` until the runner records commands. They never pass silently.
- The orchestrator cannot compact a real context. The compaction scenario uses a user turn
  that says the context was compacted.
