Load when: a stage cannot finish as planned because of a missing input, contradictory answers, a command that fails or is not available, a sensor finding that cannot be fixed, or an artifact that cannot be written
# Errors and how to handle them

## The steps

1. Say what went wrong, in plain words.
2. Assess the impact: does it block the stage, or can the stage go on with a marked workaround?
3. Tell the person, and offer the options.
4. Record it: `python3 <skill>/scripts/aidlc.py audit ERROR_LOGGED stage=<slug> what='<short description>'`, with `unit=<unit>` for a per-unit stage.
5. Write the consequence into the stage's artifact, in its Limitations or Deviations section.

## Severity

- **Critical: the run cannot continue.** Examples: a required input from an earlier stage is missing, or the state cannot be read.
  Stop, end the turn, and ask. Do not start the stage's steps on guesses. Use `recovery.md` for the state.
- **High: the stage cannot complete as planned.** Examples: an answer is missing, two answers contradict each other, or a
  required sensor finding is open. Write a follow-up question into the questions file, or a clarification file for a
  contradiction (`questions.md`). Do not generate from an unanswered question.
- **Medium: the stage can go on with a workaround.** Examples: an optional artifact is missing, or a tool is not
  available. Go on, mark the workaround in the artifact, and say so at the gate.
- **Low: a minor issue.** Examples: an optional fact is missing, or a format is inconsistent. Note it in the artifact and go on.

## Commands and tools

- A command the stage names, or the person asked for, runs as written. When it fails, record the output in the artifact,
  fix what the stage allows (its own in-stage ladder, such as `build-and-test.md` step 8a), and report what is left.
- A tool or command that the project does not record is `not available`. Never install a tool that the plan does not name.
- A usage error from `aidlc.py` (exit 2) means the command was written wrong. Fix the command. Do not replace the script's
  work by editing the state files by hand.
- A check that exits 1 is a finding, not an error in the tool. Read the finding and act on it (`sensors.md`).

## Answers and files

- `python3 <skill>/scripts/aidlc.py answers <file>` exits 1 while an answer is empty. Ask again for the empty answers, and do not generate.
- A file that cannot be written is reported at once. Say which file, and why. Do not write it somewhere else silently.
- A file that cannot be read is treated as missing. Do not guess its content.

## Repeated errors and fresh starts

- A repeated error in the same step gets one more attempt. After that, ask the person.
- Consider a fresh start only when several stages have errors, the state is badly damaged, the requirements have changed
  a lot, or the artifacts disagree across phases. Propose it in chat with its impact. A redo or a restart is a change
  (`changes.md`) and needs the person's confirmation. Never delete the work to start over.

## Never

- Never fill an error with an invented value. Mark the gap, name it, and ask.
- Never skip an error silently, and never record it as a success.
- Never edit an entry in `audit.md`.
