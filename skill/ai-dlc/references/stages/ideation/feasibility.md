---
slug: feasibility
name: Feasibility & Constraints
phase: ideation
order: "1.3"
execution: CONDITIONAL
condition: Execute when there are integration constraints, regulatory requirements, or significant technical uncertainty. Skip for trivial changes with no technical risk.
lead_agent: architect
support_agents:
  - platform-engineer
  - compliance
mode: inline
summary_confirmation: required
required_sections:
  feasibility-assessment: [Technical Viability, Risk Analysis]
  constraint-register: [Technical Constraints, Organizational Constraints, Regulatory Constraints]
  raid-log: [Risks, Assumptions, Issues, Dependencies]
produces:
  - feasibility-assessment
  - constraint-register
  - raid-log
  - feasibility-questions
consumes:
  - artifact: intent-statement
    required: true
  - artifact: competitive-analysis
    required: false
  - artifact: market-trends
    required: false
  - artifact: build-vs-buy
    required: false
requires_stage:
  - intent-capture
  - market-research
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
inputs: Intent statement from intent-capture, market research from market-research (if it ran)
outputs: ideation/feasibility/feasibility-assessment.md, constraint-register.md, raid-log.md, and ideation/feasibility-questions.md (relative to the intent folder)
---

# Feasibility & Constraint Analysis

Decide whether the initiative can be built and run given its integrations,
regulation, skills, budget and timeline. Record what constrains it and what could
go wrong.

## When it runs

Runs when there are integration constraints, regulatory requirements or
significant technical uncertainty. Skip it for trivial changes with no technical
risk: record `[S]` and audit `STAGE_SKIPPED stage=feasibility`.

## Inputs

- `ideation/intent-capture/intent-statement.md` (required).
- `ideation/market-research/` artifacts, when market research ran.
- Guardrails from `aidlc/spaces/<space>/memory/{org,team,project}.md`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=feasibility`,
   set `Active stage` to `feasibility`, and mark the stage `[-]`. Read the intent
   statement and, if present, the market research artifacts. Load the guardrails.
2. Write the questions to `ideation/feasibility-questions.md`, one `## Question <n>`
   each, covering:
   - Which existing systems must this integrate with?
   - Which regulatory or compliance requirements apply (for example payment card, health, SOC 2 or data residency rules)?
   - What is the team's current stack and skill profile?
   - What are the budget and timeline constraints?
   - Are there organizational blockers (change freeze, competing priorities)?
   - Which cloud platforms and services are in use? Ask for names and roles only. Never ask for, or record, account identifiers.

   Format each question as set out in `references/protocol/questions.md`.
   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/feasibility-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Run
   ambiguity and contradiction analysis.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=feasibility`.
   Follow `references/protocol/summary.md`.
5. Generate the artifacts:
   - `ideation/feasibility/feasibility-assessment.md`: `## Technical Viability` and `## Risk Analysis`.
   - `ideation/feasibility/constraint-register.md`: `## Technical Constraints`, `## Organizational Constraints` and `## Regulatory Constraints`.
   - `ideation/feasibility/raid-log.md`: `## Risks`, `## Assumptions`, `## Issues` and `## Dependencies`.

   Consult the two support roles for their part: `platform-engineer`
   (`references/agents/platform-engineer.md`) for the platform landscape, and
   `compliance` (`references/agents/compliance.md`) for the regulatory scan. Fold
   their findings into the constraint register and the RAID log, then synthesize
   the result yourself. Do not record account identifiers, credentials or secret
   values in any artifact. Name a service or account in words only.
6. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
7. Reviewer: no reviewer is declared for this stage, so skip this step.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=feasibility` and set the stage `[?]`, show
   the completion message, and end your turn. When the person replies, at the start of your next turn,
   write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=feasibility`, mark `[x]`, and run
   `audit STAGE_COMPLETED stage=feasibility`. On a request for changes, record
   `GATE_REJECTED stage=feasibility`, set the stage back to `[-]`, and revise under
   `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/feasibility/feasibility-assessment.md`
- `ideation/feasibility/constraint-register.md`
- `ideation/feasibility/raid-log.md`
- `ideation/feasibility-questions.md`

Write in the person's language. Keep protocol tokens in English.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream <file> ...`:
  upstream files are `ideation/intent-capture/intent-statement.md` plus, when
  market research ran, `competitive-analysis.md`, `market-trends.md` and
  `build-vs-buy.md` from `ideation/market-research/`. Pass only files that
  exist. Every FR, NFR, US, UC or UNIT ID defined upstream must be cited; the
  check passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 8. Record a rule only when the person confirms it.

## Completion message

```
Feasibility is ready for review.

- Feasibility assessment: ideation/feasibility/feasibility-assessment.md
- Constraint register: ideation/feasibility/constraint-register.md
- RAID log: ideation/feasibility/raid-log.md

Reply with one of:
- Request changes
- Approve and continue
```
