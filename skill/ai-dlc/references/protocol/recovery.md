Load when: a session resumes, `validate-state` reports a finding, the state file and `audit.md` seem to disagree, a stage is open at `[-]`, `[?]` or `[R]` with no clear next step, or a run must be rebuilt after an interruption
# Recovery and the state cross-check

## Read order on resume

1. The artifacts of the stage in progress, and its questions file.
2. `<intent>/memory.md`, when the scope keeps the diary.
3. `<intent>/audit.md`. It is the record of what happened, so the state files are checked against it.
4. `aidlc-state.md`: the marks and the Unit lines.

Then run `python3 <skill>/scripts/aidlc.py status` and `python3 <skill>/scripts/aidlc.py validate-state`. Resume at the first
stage that is `[-]`, `[?]` or `[R]`. A `[?]` stage has a gate open, so show that gate again and wait for the person.

## Cross-check: state against audit

`validate-state` prints one finding per problem and exits 1. Read `audit.md` before you change any mark. Then act on the
case that matches:

| Mark in state | What the audit shows | Action |
|---|---|---|
| `[x]` | No `GATE_APPROVED` for the stage | Set `[?]`, present the gate again and wait. Never record an approval you did not receive. |
| `[?]` | A `GATE_PRESENTED` and no approval or rejection after it | Show the gate again and wait. Record nothing new. |
| `[?]` | No `GATE_PRESENTED` | Record `GATE_PRESENTED` for it, then show the gate. |
| `[-]` or `[ ]` | A `GATE_APPROVED` after the last `GATE_PRESENTED` | The approval happened and the mark lags. Set `[x]`, and record `STAGE_COMPLETED` when it is missing. |
| `[-]` | A `GATE_REJECTED` after the last `GATE_PRESENTED` | Revision is due. Revise as `governance.md` says, then present the gate again. |
| `[ ]` | A `STAGE_STARTED` with no completion after it | Set `[-]`. |
| `[R]` | A `REVIEW_REQUESTED` with no `REVIEW_VERDICT` after it | The review did not finish. Run the review pass again as `reviewer.md` says. |
| `[S]` | The scope includes the stage | The scope and the marks disagree. Treat it as a scope change (`changes.md`). |
| Not `[S]` | The scope excludes the stage | Set `[S]`. |

A mark that has no audit event behind it is not evidence of completion. Do not keep it because it looks right.

## Missing or unreadable artifacts

Run the stage's `sensor required-sections` checks on its artifacts. A `[x]` stage whose artifact is missing or empty is not
complete. Ask the person whether to redo it. For a redo, record `GATE_REJECTED stage=<slug>`, set the mark to `[-]`, and
record `DECISION_RECORDED stage=<slug> question_kind=revision-route decision=redo`, as `governance.md` says.

## Human turns

If the person replied and no `HUMAN_TURN` follows the last `GATE_PRESENTED` or question, check whether the reply is in this
session's conversation. If it is, record it verbatim with `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin`
before you act on it. If you cannot tell which words the person used, ask them to say it again. Do not reconstruct it.

## Corrupted state file

If `aidlc-state.md` cannot be read or is missing sections, run `python3 <skill>/scripts/aidlc.py doctor`. It names the
problem. Rebuild the marks from `audit.md`: an approval gives `[x]`, an open presentation gives `[?]`, and the Unit lines
come from `unit-of-work.md`. Then record the resume point:
`python3 <skill>/scripts/aidlc.py audit RECOVERY_COMPLETED stage=<slug>`.

## Finishing a recovery

Run `validate-state` until it exits 0, then run `next`. Never edit or delete an entry in `audit.md`. Never set `[x]` by
hand without the matching audit event. When the evidence still disagrees after these steps, ask the person (`errors.md`).
