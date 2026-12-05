Load when: a Unit's gate in a per-unit stage is presented, approved or rejected, or a Unit is about to be marked `[x]` before the next Unit starts
# Unit checkpoints

A Unit checkpoint is the gate of one Unit in one per-unit stage. It follows `core.md`, with `unit=<unit>` on every event.
One reply answers one Unit's gate. At most one Unit gate is open at a time: the next Unit's body does not start until the
reply to the open gate is recorded.

## Sequence for one Unit

1. The stage body is written for this Unit. Its sensors (`sensors.md`) run as the scope says.
2. The reviewer pass for this Unit runs when the stage has one (`reviewer-unit.md`).
3. The learnings step runs when the scope keeps the diary (`learnings.md`).
4. Record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=<slug> unit=<unit>`, set this Unit's mark to `[?]`,
   show the completion message and end the turn.
5. On the reply, record the message as `SKILL.md` rule 8 says: verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` once (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive. Then classify it as `core.md` says.
6. On approval, record `GATE_APPROVED stage=<slug> unit=<unit>` before the mark becomes `[x]`. Then record
   `STAGE_COMPLETED stage=<slug> unit=<unit>`.
7. On a request for changes, record `GATE_REJECTED stage=<slug> unit=<unit>`, set the mark to `[-]`, revise as
   `governance.md` says, and present the gate again with `GATE_PRESENTED`.

When the last Unit is `[x]` or `[S]`, the stage is closed at stage level: `[x]` in `## Stage Progress` and
`STAGE_COMPLETED stage=<slug>`. The stage-level approval is the last Unit's `GATE_APPROVED`.

## Checking a Unit mark by hand

`validate-state` accepts a stage mark `[x]` when some `GATE_APPROVED` names the stage, whichever Unit it names. It cannot
catch a Unit that is `[x]` without its own approval. Before you set a Unit to `[x]`, read `audit.md` and confirm a
`GATE_APPROVED stage=<slug> unit=<unit>` that comes after the last `GATE_PRESENTED stage=<slug> unit=<unit>`.

## Guard policy at a checkpoint

When an input that a Unit already approved changes later, the scope's `guard_policy` decides what follows:

- `off`: the approval stands. Record `python3 <skill>/scripts/aidlc.py audit ARTIFACT_UPDATED stage=<slug> unit=<unit>` and
  name the change in one line in the Unit's completion message.
- `strict`: the approval reopens. Record `GATE_REJECTED stage=<slug> unit=<unit>`, set the mark to `[-]`, revise, give the
  changed artifacts one fresh reviewer pass, and present the gate again.

A change the person asks for at a Unit's checkpoint is a change request. It goes through `governance.md`, and a change to
another Unit's artifact goes to that Unit's questions file, as `changes.md` describes.
