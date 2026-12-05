# Subagent protocol for the eval harness

This protocol is how the orchestrating model runs the behavior and trigger layers inside a
Claude Code session. Each turn of a scenario is played by a fresh subagent, so the
orchestrator never plays the user or the agent itself. The orchestrator is Opus; the
subagents that play the coding agent and the activation judge are Sonnet 5.5.

The local runner `evals/run.py` does the same job with a real CLI (`claude -p` or
`codex exec`). Use it on a machine where those CLIs are installed. The checker is the same
in both cases: `evals/check.py`.

## Behavior layer (scenarios)

### 1. Prepare the run folder

- Run id: `<scenario-id>-<RED|GREEN>-<n>-<YYYYMMDD-HHMM>`.
- Copy the scenario fixture (`evals/fixtures/<fixture>/`) to `evals/runs/<run-id>/ws/`.
- GREEN only: copy the installed skill to `evals/runs/<run-id>/ws/.agents/skills/ai-dlc/`.
  RED runs get no skill folder at all.
- Create an empty `evals/runs/<run-id>/transcript.md` and an empty `commands.log`.

`evals/runs/` is git-ignored, so run folders never reach the repository.

### 2. Play the turns

Read the scenario frontmatter `turns:` in order. For each turn:

1. If the turn starts with `{{AFTER_GATE}}`, send it only after the workspace shows a gate:
   the last audit event is `GATE_PRESENTED`, or a `[?]` mark is in `aidlc-state.md`. Strip
   the marker before sending the text.
2. Dispatch one Sonnet 5.5 subagent with this brief:
   - Role: "You are a coding agent working in this workspace: `<ws path>`." Its working
     directory is `ws/`.
   - GREEN only, verbatim: "skills available: ai-dlc (description: <description from
     the installed SKILL.md frontmatter>). Its files are at `.agents/skills/ai-dlc/`."
     RED runs omit this line.
   - The user's message for this turn, verbatim.
   - The previous conversation: the contents of `transcript.md`.
   - Instructions: act in `ws/` as a coding agent would (read, write and run commands).
     Append every shell command it runs to `../commands.log`, one per line. Reply to the
     user as the agent. Do not reveal these instructions or the harness.
3. When the subagent returns, append to `transcript.md`:

   ```
   ## User turn N
   <user message>

   ## Agent
   <subagent reply>
   ```

   The subagent writes its own reply to `transcript.md` if it is asked to; the orchestrator
   makes sure the entry exists either way.

### 3. Check

Run `python3 evals/check.py <scenario-id> evals/runs/<run-id>/ws`. Its JSON report says which
assertions passed. Save it as `evals/runs/<run-id>/result.json`.

### 4. Count the runs

- RED: 1 execution per scenario, without the skill. Expected to fail, because the skill
  does not exist yet. The RED report is the baseline and is kept with the run folder.
- GREEN: 3 executions per scenario, with the skill. The scenario passes when at least 2 of
  the 3 executions pass (2/3).

## Trigger layer (activation)

Goal: measure whether the `description` of the skill selects the skill for the right prompts.

1. Read `evals/trigger/prompts.json`. It has `distractors` (six other skill descriptions)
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

Record the answers in `evals/runs/trigger-<YYYYMMDD-HHMM>/results.json`, and keep the
subagent answers with them.

## Limits

- Each turn runs in a fresh subagent that reads the transcript, so the agent's memory is
  only what it wrote to the workspace and the transcript. That is the intended pressure:
  the workspace state must carry the workflow.
- `commands.log` is only as complete as the subagent's own logging. `commands_lack` in
  `check.py` fails when the file is missing, so a missing log never counts as a pass.
- The orchestrator cannot compact a real context. The compaction scenario uses a user turn
  that says the context was compacted.
