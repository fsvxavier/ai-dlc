---
slug: approval-handoff
name: Approval & Handoff
phase: ideation
order: "1.7"
execution: ALWAYS
condition: Always executes — compiles all Ideation artifacts into initiative brief for approval
lead_agent: delivery
support_agents:
  - product
mode: inline
summary_confirmation: required
required_sections:
  initiative-brief: [Problem Statement, Market Validation, Feasibility and Risks, Scope Boundary, Concept Visuals, Team Plan, Go/No-Go Recommendation]
  decision-log: [Decisions]
produces:
  - initiative-brief
  - decision-log
  - approval-handoff-questions
consumes:
  - artifact: intent-statement
    required: true
  - artifact: stakeholder-map
    required: true
  - artifact: scope-document
    required: true
  - artifact: intent-backlog
    required: true
  - artifact: competitive-analysis
    required: false
  - artifact: feasibility-assessment
    required: false
  - artifact: constraint-register
    required: false
  - artifact: team-assessment
    required: false
  - artifact: wireframes
    required: false
requires_stage:
  - intent-capture
  - feasibility
  - scope-definition
  - team-formation
  - rough-mockups
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
inputs: All Ideation artifacts (intent, market research, feasibility, scope, team, mockups)
outputs: ideation/approval-handoff/initiative-brief.md, decision-log.md, ideation/approval-handoff-questions.md, and verification/phase-check-ideation.md (relative to the intent folder)
---

# Initiative Approval & Handoff

Bring every Ideation artifact into one initiative brief that the person can
approve or reject, check that the phase is consistent, and record the decisions
made during Ideation. This is the last stage of Ideation and the gate to Inception.

## When it runs

Always, as the last stage of Ideation. It has no skip rule. Stages that were
skipped are shown as skipped in the brief and do not block it.

## Inputs

Read every Ideation artifact that exists:

- `ideation/intent-capture/intent-statement.md` and `stakeholder-map.md`.
- `ideation/market-research/` artifacts, when they exist.
- `ideation/feasibility/` artifacts (assessment, constraint register, RAID log), when they exist.
- `ideation/scope-definition/scope-document.md` and `intent-backlog.md`.
- `ideation/team-formation/` artifacts, when they exist.
- `ideation/rough-mockups/` artifacts, when they exist.
- `audit.md`: the `DECISION_RECORDED` and `GATE_APPROVED stage=<slug>` entries for the decision log.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=approval-handoff`,
   set `Active stage` to `approval-handoff`, and mark the stage `[-]`. Read the inputs above.
2. Write the approval questions to `ideation/approval-handoff-questions.md`, one
   `## Question <n>` each, covering:
   - Do all stakeholders agree on the intent and the scope?
   - Have all critical risks been acknowledged, with mitigations?
   - Is the budget and resource commitment in place?
   - Do the rough mockups reflect the shared vision?
   - Does the market research support the investment?
   - Are the mobs staffed and scheduled?

   Format each question as set out in `references/protocol/questions.md`.
   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/approval-handoff-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Any answer
   that says a stakeholder does not agree goes back to the stage that owns it.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=approval-handoff`.
   Follow `references/protocol/summary.md`.
5. Generate the artifacts:
   - `ideation/approval-handoff/initiative-brief.md`, a one-page brief with the sections
     `## Problem Statement`, `## Market Validation`, `## Feasibility and Risks`,
     `## Scope Boundary`, `## Concept Visuals`, `## Team Plan` and `## Go/No-Go Recommendation`.
     The recommendation states go or no-go and the reason. Mark any skipped stage as skipped.
   - `ideation/approval-handoff/decision-log.md`, `## Decisions`: one row per
     decision made in Ideation, with the stage, the decision, the source tag and the date.
6. Phase boundary check. Write `verification/phase-check-ideation.md` with these checks:
   - Intent, scope and intent backlog are consistent: every backlog item traces to the scope document, and every scope item traces to the intent statement.
   - Every in-scope item has feasibility backing, or the check names the item and says why none is needed.
   - Each check is recorded as `pass` or as a `gap` with the artifact and line that shows it.
   Stop and report any gap; do not hide it in the brief.
7. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
8. Reviewer: no reviewer is declared for this stage, so skip this step.
9. Learnings: follow `references/protocol/learnings.md` before the gate.
10. Gate: record `GATE_PRESENTED stage=approval-handoff` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    Approval moves the intent on to the next stage named in `aidlc-state.md`.
    On approval, record `GATE_APPROVED stage=approval-handoff`, mark `[x]`, and run
    `audit STAGE_COMPLETED stage=approval-handoff`. On a request for changes, record
    `GATE_REJECTED stage=approval-handoff`, set the stage back to `[-]`, and revise under
    `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/approval-handoff/initiative-brief.md`
- `ideation/approval-handoff/decision-log.md`
- `ideation/approval-handoff-questions.md`
- `verification/phase-check-ideation.md`

Write in the person's language. Keep protocol tokens in English.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream <file> ...`:
  upstream files are every Ideation artifact that exists (intent statement,
  stakeholder map, scope document, intent backlog, competitive analysis,
  feasibility assessment, constraint register, team assessment, wireframes).
  Every FR, NFR, US, UC or UNIT ID defined upstream must be cited; the check
  passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 9. Record a rule only when the person confirms it.

## Completion message

```
Ideation is ready for approval.

- Initiative brief: ideation/approval-handoff/initiative-brief.md
- Decision log: ideation/approval-handoff/decision-log.md
- Phase check: verification/phase-check-ideation.md
- Recommendation: <go or no-go, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
