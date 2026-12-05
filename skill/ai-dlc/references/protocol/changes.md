Load when: the person asks, in the middle of a run, to add or skip a stage, restart a stage or an earlier one, change the depth or another ceremony key, change the scope, change the Units, or pause the run
# Mid-run changes

Every change is confirmed with the person first, in one line that names the impact. A change is never made silently.
Nothing is deleted: an artifact is rewritten only when the person has confirmed the redo, and an audit entry is never edited.

## Adding a stage the scope skipped

- If the stage is outside the active scope, that is a scope change (below).
- If it is in scope and was `[S]` only because its condition did not hold, confirm the new condition with the person.
  Then set the mark to `[ ]`. The stage runs in its normal order.
- Check that its `requires_stage` stages are `[x]` or `[S]`.

## Skipping a planned stage

Name what will be missing and which later stages depend on it. After the person confirms, record
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=<slug> reason='<their words>'`, and set the mark to `[S]`. For a
per-unit stage, skip each Unit separately with `unit=<unit>`, as `construction.md` says.

## Restarting the current stage

Ask what should change, and offer keep, modify or redo as `governance.md` describes. Record the route with
`DECISION_RECORDED stage=<slug> question_kind=revision-route decision=<keep|modify|redo>`. Redo keeps the questions file and its
answers unless the person asks for a fresh start.

## Restarting an earlier stage

1. List the later stages that used the earlier stage's artifacts, and the artifacts they would have to redo.
2. After the person confirms, record `GATE_REJECTED stage=<earlier-slug> reason=restart` (its approval no longer stands; add
   `unit=<unit>` for a per-unit stage) and set its mark to `[-]`.
3. For each later stage whose mark is not `[ ]` or `[S]`, record `GATE_REJECTED stage=<later-slug> reason=restart` before the reset,
   with `unit=<unit>` for each Unit whose mark is not `[ ]` or `[S]`. Then set the stage's mark to `[ ]` and reset its marks in
   `## Unit Progress` to `[ ]`. The recorded restart stops `recovery.md` from re-approving the stage from its old approval.
   Each of them presents its gate again when it is redone.
4. Run `validate-state`, then `next`.

## Changing the depth or another ceremony key

Use the one override rule in `conductor.md`: confirm the value in one line, record
`DECISION_RECORDED stage=<current-slug> question_kind=ceremony-<key> decision=<value>`, add the `Ceremony override:` note, and for
depth also update the `Depth` line in `aidlc-state.md`. A change applies from the next stage's body. A stage already at its gate keeps its depth unless the person asks to revise it.

## Changing the scope

Propose the new scope in chat with its reason, end your turn and wait (HARD STOP) for the person's confirmation. At the start of
your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip if a hook already
recorded it). Then follow the scope change steps in
`conductor.md`: record `SCOPE_CHANGED from=<old> to=<new>`, update the `Scope:` line, set the stages that enter the scope from
`[S]` to `[ ]`, set the stages that leave it to `[S]`, and run `validate-state`.

## Adding, removing or splitting Units

- Edit `unit-of-work.md` and its dependency file through the Units Generation questions. Run `sensor unit-dag` again.
- A new Unit gets a line `- <unit>: <slug>=[ ] ...` in `## Unit Progress`, listing each per-unit stage in scope.
- A removed Unit is skipped with `STAGE_SKIPPED stage=<slug> unit=<unit> reason=<why>` at each stage it has not finished.
- A changed Unit restarts its own stages from the first one its change touches, as the restart rules above describe.

## Changing an architectural decision

Name the stages that the decision feeds, and the Units they affect. Then restart from the stage that made the decision, as
in the restart rules above. Early in the run this is cheap; late in the run, ask the person whether to modify or redo.

## Pausing

Leave the current stage at `[-]`, or at `[?]` when a gate is open. Nothing else is needed: the next session resumes from
the state file and the audit log, as `recovery.md` describes.
