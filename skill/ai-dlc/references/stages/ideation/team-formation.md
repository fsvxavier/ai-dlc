---
slug: team-formation
phase: ideation
order: "1.5"
execution: CONDITIONAL
condition: Execute when team composition, capacity, or mob planning is relevant. Skip for solo developer or small team projects.
lead_agent: delivery
support_agents: []
mode: inline
summary_confirmation: required
required_sections:
  team-assessment: [Availability, Capacity Allocation]
  skill-matrix: [Skill Matrix, Gap Analysis, Remediation Plan]
  mob-composition: [Mob Composition, RACI Matrix, Onboarding Checklist]
produces:
  - team-assessment
  - skill-matrix
  - mob-composition
  - team-formation-questions
consumes:
  - artifact: scope-document
    required: true
  - artifact: intent-backlog
    required: true
  - artifact: feasibility-assessment
    required: false
requires_stage:
  - scope-definition
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
inputs: Scope document, intent backlog, feasibility assessment (when it ran)
outputs: ideation/team-formation/team-assessment.md, skill-matrix.md, mob-composition.md, and ideation/team-formation-questions.md (relative to the intent folder)
---

# Team Formation & Mob Planning

Work out who will do the work: who is available, which skills are missing, and
how the team or mob is composed. The output shows the gaps and the plan to close them.

## When it runs

Runs when team composition, capacity or mob planning matters. Skip it for a solo
developer or a small team: record `[S]` and audit `STAGE_SKIPPED stage=team-formation`.

## Inputs

- `ideation/scope-definition/scope-document.md` and `intent-backlog.md` (required).
- `ideation/feasibility/feasibility-assessment.md` and `constraint-register.md` (when they exist).

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=team-formation`,
   set `Active stage` to `team-formation`, and mark the stage `[-]`. Read the scope
   document, the intent backlog (for the volume of work), and the feasibility
   artifacts if they exist.
2. Write the questions to `ideation/team-formation-questions.md`, one `## Question <n>`
   each, covering:
   - Which teams and individuals are available?
   - What is the current capacity and utilization?
   - Which skills are required, and which are available?
   - Are competing initiatives drawing from the same people?
   - What team topology do we prefer?
   - Which time zones and locations do team members work in?
   - Are external partners, contractors or professional services needed?
   - Who decides for each phase?

   Format each question as set out in `references/protocol/questions.md`.
   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/team-formation-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Run gap
   analysis between the required skills and the available skills.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=team-formation`.
   Follow `references/protocol/summary.md`.
5. Generate the artifacts:
   - `ideation/team-formation/team-assessment.md`: `## Availability` and `## Capacity Allocation`, the agreed allocation per person or team.
   - `ideation/team-formation/skill-matrix.md`: `## Skill Matrix`, `## Gap Analysis` and `## Remediation Plan` (how each gap is closed: training, hiring, partner or re-scoping).
   - `ideation/team-formation/mob-composition.md`: `## Mob Composition`, `## RACI Matrix` and `## Onboarding Checklist`.

   Record a person's availability only as the person stated it. Do not estimate
   capacity you were not given.
6. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
7. Reviewer: no reviewer is declared for this stage, so skip this step.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=team-formation` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=team-formation`, mark `[x]`, and run
   `audit STAGE_COMPLETED stage=team-formation`. On a request for changes, record
   `GATE_REJECTED stage=team-formation`, set the stage back to `[-]`, and revise under
   `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/team-formation/team-assessment.md`
- `ideation/team-formation/skill-matrix.md`
- `ideation/team-formation/mob-composition.md`
- `ideation/team-formation-questions.md`

Write in the person's language. Keep protocol tokens in English. Do not record
personal contact details or compensation in any artifact.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream <file> ...`:
  upstream files are the scope document, the intent backlog and, when they exist,
  the feasibility assessment. Every FR, NFR, US, UC or UNIT ID defined upstream
  must be cited; the check passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 8. Record a rule only when the person confirms it.

## Completion message

```
Team formation is ready for review.

- Team assessment: ideation/team-formation/team-assessment.md
- Skill matrix: ideation/team-formation/skill-matrix.md
- Mob composition: ideation/team-formation/mob-composition.md

Reply with one of:
- Request changes
- Approve and continue
```
