---
slug: rough-mockups
phase: ideation
order: "1.6"
execution: CONDITIONAL
condition: Execute when user-facing UI is part of the initiative; for API/backend, produce system interaction diagrams. Skip for non-UI, API-only, or infrastructure-only initiatives.
lead_agent: design
support_agents:
  - product
mode: inline
summary_confirmation: required
reviewer: product-lead
review_artifact: wireframes
reviewer_max_iterations: 2
review_class: advisory
required_sections:
  wireframes: [Screens, Accessibility Notes]
  user-flow: [Core User Flow, Information Architecture]
produces:
  - wireframes
  - user-flow
  - rough-mockups-questions
consumes:
  - artifact: intent-statement
    required: true
  - artifact: scope-document
    required: true
  - artifact: intent-backlog
    required: true
requires_stage:
  - scope-definition
  - team-formation
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
inputs: Intent statement, scope document, intent backlog
outputs: ideation/rough-mockups/wireframes.md, user-flow.md, and ideation/rough-mockups-questions.md (relative to the intent folder)
---

# Rough Mockups & Concept Visualization

Show the initiative as something a person can look at: the screens and the main
user flow for a UI, or the system context and interaction flows for a backend.
These are rough sketches for agreement, not designs.

## When it runs

Runs when the initiative includes a user-facing UI. For an API, backend or
infrastructure-only initiative, produce the system interaction sketches instead.
Skip it for initiatives with no interaction to show: record `[S]` and audit
`STAGE_SKIPPED stage=rough-mockups`. When team-formation was skipped, it does not block this stage.

## Inputs

- `ideation/intent-capture/intent-statement.md` (required).
- `ideation/scope-definition/scope-document.md` and `intent-backlog.md` (required).
- `ideation/team-formation/` artifacts, when they exist.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=rough-mockups`,
   set `Active stage` to `rough-mockups`, and mark the stage `[-]`. Read the
   intent statement and the scope artifacts.
2. Write the questions to `ideation/rough-mockups-questions.md`, one `## Question <n>`
   each, covering:
   - What are the primary entry points and key screens or views?
   - What is the core user flow (the happy path)?
   - What does the information hierarchy look like?
   - Are there brand guidelines, design systems or UI patterns to follow?
   - Which devices and form factors must be supported?
   - Which accessibility requirements apply (WCAG level, screen reader support, keyboard-only use)?
   - For a non-UI initiative: what are the key system interactions and data flows?

   Format each question as set out in `references/protocol/questions.md`.
   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/rough-mockups-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Run
   contradiction analysis between the UX expectations and the scope constraints.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=rough-mockups`.
   Follow `references/protocol/summary.md`.
5. Generate the artifacts. Draw diagrams as ASCII (see `references/protocol/diagrams.md`); do not use image files.
   - For a UI initiative, `ideation/rough-mockups/wireframes.md` has `## Screens`:
     low-fidelity wireframes as ASCII art or structured descriptions, one per
     screen, and `## Accessibility Notes`: one line per screen giving its heading
     level (h1 to h3), its primary landmark regions (header, main, nav, footer),
     and its keyboard entry point.
   - For a non-UI initiative, `wireframes.md` has `## Screens` holding the
     system context diagram and the key interaction flows, and
     `## Accessibility Notes` stating `Not applicable: no user interface.`
   - `ideation/rough-mockups/user-flow.md`: `## Core User Flow` (the happy path diagram) and `## Information Architecture` (the outline of sections and their relationships). For a non-UI initiative, name the data flows here.

   Every screen or flow traces to a feature or unit in the intent backlog.
6. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
7. Reviewer. The stage declares `reviewer: product-lead` for `wireframes`, so follow
   `references/protocol/reviewer.md`. Record `REVIEW_REQUESTED stage=rough-mockups`
   and set the stage `[R]`, then record `REVIEW_VERDICT stage=rough-mockups verdict=READY`
   or `verdict=NOT-READY`. The review is independent: do not review your own
   artifacts. The review class is advisory, so show a NOT-READY verdict at the
   gate. Stop after `reviewer_max_iterations: 2`.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=rough-mockups` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=rough-mockups`, mark `[x]`, and run
   `audit STAGE_COMPLETED stage=rough-mockups`. On a request for changes, record
   `GATE_REJECTED stage=rough-mockups`, set the stage back to `[-]`, and revise under
   `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/rough-mockups/wireframes.md`
- `ideation/rough-mockups/user-flow.md`
- `ideation/rough-mockups-questions.md`

Write in the person's language. Keep protocol tokens in English.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream <file> ...`:
  upstream files are the intent statement, the scope document and the intent backlog.
  Every FR, NFR, US, UC or UNIT ID defined upstream must be cited; the check
  passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 8. Record a rule only when the person confirms it.

## Completion message

```
Rough mockups are ready for review.

- Wireframes: ideation/rough-mockups/wireframes.md
- User flow: ideation/rough-mockups/user-flow.md
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
