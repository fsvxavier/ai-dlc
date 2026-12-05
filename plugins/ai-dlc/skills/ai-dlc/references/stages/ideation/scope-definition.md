---
slug: scope-definition
phase: ideation
order: "1.4"
execution: ALWAYS
condition: Always executes — defines the scope boundary and prioritized backlog
lead_agent: product
support_agents:
  - delivery
mode: inline
summary_confirmation: required
required_sections:
  scope-document: [In Scope, Out of Scope]
  intent-backlog: [Prioritized Backlog, Value Stream Map]
produces:
  - scope-document
  - intent-backlog
  - scope-definition-questions
consumes:
  - artifact: intent-statement
    required: true
  - artifact: feasibility-assessment
    required: false
  - artifact: constraint-register
    required: false
requires_stage:
  - intent-capture
  - feasibility
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
inputs: Intent statement, feasibility assessment and constraint register (when feasibility ran)
outputs: ideation/scope-definition/scope-document.md, intent-backlog.md, and ideation/scope-definition-questions.md (relative to the intent folder)
---

# Scope Definition & Prioritization

Draw the boundary of what this initiative delivers and order the work. The
output is an in-scope and out-of-scope statement and a prioritized backlog of
proposed units of work.

## When it runs

Always, after intent-capture (and feasibility, when it ran). It has no skip rule.

## Inputs

- `ideation/intent-capture/intent-statement.md` (required).
- `ideation/feasibility/feasibility-assessment.md`, `constraint-register.md` and `raid-log.md` (when they exist).

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=scope-definition`,
   set `Active stage` to `scope-definition`, and mark the stage `[-]`. Read the
   intent statement, then the feasibility artifacts and the constraint register
   if they exist.
2. Write the questions to `ideation/scope-definition-questions.md`, one `## Question <n>`
   each, covering:
   - What is the minimum scope that delivers value?
   - Which capabilities are must-have, and which are nice-to-have?
   - What depends on what?
   - What sequencing do we prefer: risk first, value first or dependency first?
   - Are there hard deadlines tied to specific capabilities?

   Format each question as set out in `references/protocol/questions.md`.
   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/scope-definition-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Run
   ambiguity and contradiction analysis, and check the scope against the
   timeline and the constraints.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=scope-definition`.
   Follow `references/protocol/summary.md`.
5. Generate the artifacts:
   - `ideation/scope-definition/scope-document.md`: `## In Scope` and `## Out of Scope`, the boundary of this initiative with each item tagged to its source.
   - `ideation/scope-definition/intent-backlog.md`: `## Prioritized Backlog`, with each item as a proposed unit of work ranked by MoSCoW, WSJF or RICE (name the method used), and `## Value Stream Map`.

   Each in-scope item must trace to the intent statement and, where it
   carries a risk, to the RAID log or constraint register.
6. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
7. Reviewer: no reviewer is declared for this stage, so skip this step.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=scope-definition` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=scope-definition`, mark `[x]`, and run
   `audit STAGE_COMPLETED stage=scope-definition`. On a request for changes, record
   `GATE_REJECTED stage=scope-definition`, set the stage back to `[-]`, and revise under
   `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/scope-definition/scope-document.md`
- `ideation/scope-definition/intent-backlog.md`
- `ideation/scope-definition-questions.md`

Write in the person's language. Keep protocol tokens in English.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream <file> ...`:
  upstream files are the intent statement and, when they exist, the feasibility
  assessment and constraint register. Every FR, NFR, US, UC or UNIT ID defined
  upstream must be cited; the check passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 8. Record a rule only when the person confirms it.

## Completion message

```
Scope definition is ready for review.

- Scope document: ideation/scope-definition/scope-document.md
- Intent backlog: ideation/scope-definition/intent-backlog.md

Reply with one of:
- Request changes
- Approve and continue
```
