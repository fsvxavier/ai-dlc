---
slug: refined-mockups
name: Refined Mockups & UX Design
phase: inception
order: "2.5"
execution: CONDITIONAL
condition: Execute when user-facing UI exists. For an API with no UI, refine the interaction diagrams and the developer experience instead. Skip when the change has neither a user-facing surface nor an API.
lead_agent: design
support_agents:
  - product
mode: inline
summary_confirmation: required
reviewer: product-lead
review_artifact: mockups
reviewer_max_iterations: 2
review_class: advisory
produces:
  - mockups
  - interaction-spec
  - design-system-mapping
  - accessibility-checklist
  - refined-mockups-questions
consumes:
  - artifact: wireframes
    required: true
  - artifact: user-flow
    required: true
  - artifact: stories
    required: false
  - artifact: requirements
    required: true
  - artifact: team-practices
    required: false
requires_stage:
  - user-stories
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - classic
  - workshop
required_sections:
  mockups: [Screens, Responsive Behaviour]
  interaction-spec: [Interaction Patterns, Component States]
  design-system-mapping: [Component Mapping]
  accessibility-checklist: [Checklist]
inputs: ideation/rough-mockups/wireframes.md and user-flow.md (when they exist), inception/user-stories/stories.md (when produced), inception/requirements-analysis/requirements.md, team-practices.md (when produced)
outputs: inception/refined-mockups/mockups.md, interaction-spec.md, design-system-mapping.md, accessibility-checklist.md, inception/refined-mockups-questions.md (relative to the intent folder)
---

# Refined Mockups & UX Design

Turn the rough wireframes and the user flow into mid-to-high fidelity screens
that each user story can be reached through. Specify the interactions, the
states, the responsive behaviour and the accessibility checks that the build
must meet. This stage writes no application code.

## When it runs

Runs when the change has a user-facing UI. For an API with no UI, it refines the
interaction diagrams and writes the developer experience specification instead.
Skip when the change has neither: set `[S]` with
`STAGE_SKIPPED stage=refined-mockups reason=<reason>`.

The classic scope has no Ideation phase, so there are no rough mockups. Design
the screens directly from the user stories and requirements. Never invent the
content of a missing wireframe or user-flow artifact; record it as an open question.

## Inputs

- `ideation/rough-mockups/wireframes.md` and `user-flow.md`, when they exist.
- `inception/user-stories/stories.md`, when user stories ran.
- `inception/requirements-analysis/requirements.md`: the FR and NFR IDs.
- `inception/practices-discovery/team-practices.md`, when it exists.
- The design system and component library in the project, when one exists.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=refined-mockups`,
   set `Active stage` to `refined-mockups`, and mark the stage `[-]`. Read the
   inputs above. Check each story against the wireframes and the flow.
2. Write the questions to `inception/refined-mockups-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`:
   - How should each user story appear in the interface?
   - Which interaction patterns are needed: modals, inline edits, wizards, progressive disclosure?
   - Which states must each screen handle: loading, empty, error, success and partial?
   - Does the design follow the existing design system or component library?
   - Which accessibility level applies (for example WCAG 2.2 AA)?
   - Which responsive breakpoints are needed?
   - For an API: what should the developer experience look like?

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/refined-mockups-questions.md`.
   It exits 1 while any answer is empty. Check the design decisions against the
   user stories and the requirements for consistency. For any conflict, add a
   follow-up `## Question N` to the same file, end your turn and wait. When the
   person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive. Then
   repeat this step until no conflict remains.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the screens, the interaction decisions and the
   accessibility level chosen in Step 2. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive. On
   confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=refined-mockups`.
   Follow `references/protocol/summary.md`. Do not generate the artifacts before this confirmation.
5. Generate the artifacts in `inception/refined-mockups/`:
   - `mockups.md`: `## Screens` with one entry per screen or command, each naming the `US-` IDs it serves, and `## Responsive Behaviour`. For an API, `## Screens` lists the API surfaces and their callers instead.
   - `interaction-spec.md`: `## Interaction Patterns` and `## Component States`, written at component level, using the format of the design component specification.
   - `design-system-mapping.md`: `## Component Mapping`, each screen element mapped to an existing component or marked as new.
   - `accessibility-checklist.md`: `## Checklist`, one checkable item for each requirement of the accessibility level chosen in Step 2.

   Use ASCII or Mermaid diagrams only. Every screen, control and command must
   trace to at least one `US-` ID or `FR-` ID.
6. Sensors: run the sensors under `## Sensors` and fix every finding.
7. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=refined-mockups`
   and set the stage `[R]`. Run the review as a separate pass that reads only the
   four artifacts and `references/agents/product-lead.md`. Record
   `REVIEW_VERDICT stage=refined-mockups verdict=READY` or `verdict=NOT-READY`.
   The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=refined-mockups` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=refined-mockups`, mark the stage `[x]`,
   and run `audit STAGE_COMPLETED stage=refined-mockups`. On a request for changes,
   record `GATE_REJECTED stage=refined-mockups`, set the stage back to `[-]`, and
   revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `inception/refined-mockups/mockups.md`
- `inception/refined-mockups/interaction-spec.md`
- `inception/refined-mockups/design-system-mapping.md`
- `inception/refined-mockups/accessibility-checklist.md`
- `inception/refined-mockups-questions.md`

Write in the person's language. Keep protocol tokens in English: `US-` and `FR-`
IDs, the section names used by sensors, event names and gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each of the four artifacts, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/refined-mockups/mockups.md --upstream <upstream>`:
  `<upstream>` is `inception/user-stories/stories.md` when it exists, otherwise
  `inception/requirements-analysis/requirements.md`. Every ID it defines must be cited
  in the mockups. The check recognises FR, NFR, US, UC and UNIT IDs
  written as three digits after a hyphen, and passes trivially when the upstream files define none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 8, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Refined mockups are ready for review.

- Mockups: inception/refined-mockups/mockups.md
- Interaction spec: inception/refined-mockups/interaction-spec.md
- Design system mapping: inception/refined-mockups/design-system-mapping.md
- Accessibility checklist: inception/refined-mockups/accessibility-checklist.md
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
