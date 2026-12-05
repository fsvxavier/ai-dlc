Load when: a gate is rejected and the stage must be revised, or the last in-scope stage of a phase completes and the phase boundary must be checked
# Governance: revisions and phase boundaries

## Revising after a rejected gate

When the person asks for changes at a gate:

1. Record `python3 <skill>/scripts/aidlc.py audit GATE_REJECTED stage=<slug>`, adding `unit=<unit>` for a per-unit stage.
   Set the mark back to `[-]`.
2. Read the person's words. Decide with them which route to take, and ask in chat if it is not clear:
   - **Keep.** The artifact stands. Only the named part changes.
   - **Modify.** Change the artifacts in place, for the named part only.
   - **Redo.** Keep the partial artifacts and mark each one superseded, with a line at its top that names the redo. Then run the
     stage again. The questions file and its answers are kept, unless the person says to start the questions afresh.
   Record the route with `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=revision-route decision=<keep|modify|redo>`.
3. Revise. Re-run only the steps the change touches. Re-run the summary confirmation (`references/protocol/summary.md`) when a
   confirmed answer changed. Re-run the reviewer (`references/protocol/reviewer.md`) when a produced artifact changed.
4. Show the gate again. Record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=<slug>` and set the mark to `[?]`.
   A gate is always shown again after a revision. Never leave a stage parked at `[-]` after the work is done.

A change request that touches another stage's artifact goes to that stage's questions file. Do not edit the other stage's
artifact directly.

## Phase boundaries

When the last in-scope stage of a phase completes, check the phase boundary before the next phase starts. The conductor
writes the check as `verification/phase-check-<phase>.md` (see `references/conductor.md`).

Each boundary has checks. The check is a yes or no for each, with the evidence:

- **Ideation to Inception.** Intent is captured, scope is defined, feasibility is confirmed when it ran, and the initiative is approved.
- **Inception to Construction.** Every requirement is traced to a design, Units are defined, and the delivery plan is approved.
- **Construction to Operation.** Every in-scope Unit is built and tested, the CI pipeline is configured when it ran, and the
  infrastructure is designed when it ran.
- **Operation.** No stage file fixes these checks. After the feedback-optimization gate, ask the person what the phase close must
  show, in the questions file, and write the checks they name. The verdict is still `pass` or `stop`.

The file has this shape:

```markdown
## Checks

- Intent captured: yes. Evidence: ideation/intent-capture/intent-statement.md
- Requirements traced: no. Evidence: US-006 has no design reference.

## Traceability

- Sensor traceability on `inception/traceability.json`: GAP:US-006
- Upstream coverage for this phase: none, every ID is cited

## Verdict

stop
```

`## Traceability` holds the traceability sensor result on the shared `inception/traceability.json` (when that file exists)
and the upstream-coverage results for the phase, each with its findings or `none`. `## Checks` and `## Traceability` both
need text: the phase-check sensor requires them.

`## Verdict` is `pass` when every check is yes, and `stop` otherwise. The check is written before the closing stage's gate. On
that gate's approval, after `STAGE_COMPLETED` is recorded, record
`python3 <skill>/scripts/aidlc.py audit PHASE_COMPLETED phase=<phase> verdict=<pass|stop>`, as `delivery-planning.md` does for inception. A `stop` holds the next phase until the
person decides what to do. Tell the person the verdict and where the check is.
