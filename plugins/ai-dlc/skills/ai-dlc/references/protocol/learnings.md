Load when: the scope's `learnings` key is `on`, so the stage keeps its diary and runs the learnings step before its approval gate
# Learnings: diary and the learnings step

Learnings let a correction the person made in a stage carry forward, when they want it to. The stage files are
never edited by this step. The only places a learning goes are the memory files of the space.

When the scope's `learnings` key is `off`, keep no diary and skip the step. Where a stage file says "keep the
learnings diary", the scope decides whether to do it.

## The diary

Keep the diary at `<intent>/memory.md`. The file has four headings, in this order: `## Interpretation`, `## Deviation`, `## Tradeoff` and `## Open question`.
When you create the file, write those four headings. Append a bullet under the matching heading as an observation arises:

- **Interpretation.** A choice you made where the stage's prose was ambiguous.
- **Deviation.** A place you departed from the stage's prose, and why.
- **Tradeoff.** An alternative you considered, and why you chose what you did.
- **Open question.** Something to confirm before the next run.

Every bullet has the same field order: a UTC timestamp from `python3 <skill>/scripts/aidlc.py now`, then the Unit's ID for a
per-unit stage, then the summary, then the context:

`- 2026-12-05T10:14:32Z - <one-line summary>; <two or three sentences of context>`

For a per-unit stage: `- 2026-12-05T10:14:32Z - unit-001-ledger: <one-line summary>; <context>`.

Never delete or rewrite a diary entry. On approval, the diary stays in place as the stage's record. Never overwrite an existing diary.

The diary is yours to keep. The person does not read it unless they ask.

## The learnings step

The step runs after the reviewer pass (when the stage has one) and before the gate step, and only when you have something to ask.
Ask only in two cases:

1. **A correction.** The person corrected you in this stage, and the correction is a way of working that would hold next time: a
   convention, a rule for the project or the team. A one-off fix (a typo, one wrong value in one file) is not a learning.
2. **A request to keep something.** The person said "next time, use ..." or "from now on, ...". Ask about it the same way as case 1,
   quoting their words. Record a rule only when the person confirms it. The default level is the project unless they named the team.

Otherwise the step asks nothing. Go straight to the gate step.

When there is a correction to ask about, add it to the stage's questions file as a new question, with the wording
"You asked me to <their change>. Keep that for next time?" and these options:

- A) Yes, for this project
- B) Yes, for the team
- C) No
- X) Other (please specify)

Ask it before the gate, end your turn and wait (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive.

## Conflict check

Before a learning is kept, compare it with the space's organisation rules in `aidlc/spaces/<space>/memory/org.md`. A narrower rule that
contradicts broader policy is not kept. Tell the person which rule it conflicts with, and keep it out.

A new learning may also contradict an earlier one: a diary entry, or a line already in the project or team memory. Reconcile the two
before the gate step, not after it. Ask the person which one holds, as a question in the stage's questions file, and keep only the rule
they confirm. Do not record both as kept, and do not say you did not reconcile them.

## Where it goes

- Project: `aidlc/spaces/<space>/memory/project.md`.
- Team: `aidlc/spaces/<space>/memory/team.md`.

Add the learning as a practice line under the fitting heading (for example `## Corrections` or `## Forbidden`). Then record
`python3 <skill>/scripts/aidlc.py audit RULE_LEARNED stage=<slug> level=<project|team>`.

A learning that is not kept is not written anywhere else. It stays in the diary, which is the stage's own record.
