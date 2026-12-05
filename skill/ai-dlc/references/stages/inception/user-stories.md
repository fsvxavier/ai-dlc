---
slug: user-stories
name: User Stories
phase: inception
order: "2.4"
execution: CONDITIONAL
condition: Execute when user-facing features, multiple personas, complex business logic or cross-team work is involved. Skip for pure refactoring, isolated bug fixes, infrastructure-only changes or developer tooling.
lead_agent: product
support_agents:
  - design
  - developer
  - quality
mode: mob
summary_confirmation: required
reviewer: product-lead
review_artifact: stories
reviewer_max_iterations: 2
review_class: advisory
produces:
  - stories
  - personas
  - user-stories-assessment
  - traceability
consumes:
  - artifact: requirements
    required: true
  - artifact: business-overview
    required: false
    conditional_on: brownfield
  - artifact: component-inventory
    required: false
    conditional_on: brownfield
  - artifact: team-practices
    required: false
requires_stage:
  - requirements-analysis
sensors:
  - required-sections
  - upstream-coverage
  - traceability
scopes:
  - enterprise
  - feature
  - mvp
  - classic
  - workshop
required_sections:
  stories: [Stories, Dependencies and Relationships, INVEST Notes]
  personas: [Personas, Persona Priority]
  user-stories-assessment: [Decision, Rationale]
inputs: inception/requirements-analysis/requirements.md, business-overview.md and component-inventory.md from the code knowledge base (brownfield), team-practices.md when practices discovery ran
outputs: inception/user-stories/stories.md, personas.md, user-stories-assessment.md, traceability.json, contributions/<role>.md per support role (relative to the intent folder)
---

# User Stories

Turn the requirements into user stories with acceptance criteria, grouped under
personas. The lead drafts the stories. The support roles review the draft
separately: design checks the persona fidelity and the user experience,
developer checks that each story can be built and sized, and quality checks
that each acceptance criterion can be tested. The lead then integrates their
input.

## When it runs

Runs when the work involves user-facing features, several personas, complex
business logic or cross-team work. Skip for pure refactoring, isolated bug
fixes, infrastructure-only changes and developer tooling. The skip decision is
recorded in the assessment (Step 2), and the stage is then set `[S]` with
`STAGE_SKIPPED stage=user-stories`.

## Inputs

- `inception/requirements-analysis/requirements.md`: the FR and NFR IDs that every story must trace to.
- Brownfield: `business-overview.md` and `component-inventory.md` from `aidlc/spaces/<space>/codekb/<repo>/`.
- `inception/practices-discovery/team-practices.md`, when it exists.
- Guardrails from `aidlc/spaces/<space>/memory/{org,team,project}.md`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=user-stories`,
   set `Active stage` to `user-stories`, and mark the stage `[-]`. Load the
   requirements and the inputs above.
2. Assess whether stories add value. Write `inception/user-stories/user-stories-assessment.md`
   with `## Decision` (Execute or Skip) and `## Rationale`. Give the factors you
   weighed: project type, user-facing scope and complexity. If executing, name the
   areas where stories add the most value. If skipping, name the coverage that
   the requirements already give.
   - Skip: record `python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=user-stories reason=<reason>`,
     set the stage `[S]`, and stop.
3. Draft the story plan questions in `inception/user-stories-questions.md`, with
   one `## Question N` each, formatted as set out in `references/protocol/questions.md`:
   - personas: who the users are and what they need;
   - breakdown: by feature, persona, workflow, domain area or epic;
   - granularity: how fine each story should be;
   - priority: Must Have, Should Have, Could Have or Won't Have for each story (the MVP boundary is decided later, in Delivery Planning).

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, record their words verbatim at the start of your next turn:
   `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
4. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/user-stories-questions.md`.
   It exits 1 while any answer is empty. Scan the answers for vague language,
   contradictions and missing details. Add follow-up questions where needed, and
   wait for them before generating.
5. Generate the draft (round 0, the lead). Write:
   - `inception/user-stories/personas.md`: each persona with its role, goals, pain points and context; then the persona relationships and a priority ranking under `## Persona Priority`.
   - `inception/user-stories/stories.md`: a `## Stories` section with one `### US-001: <short title>` entry per story, in the form "As a [persona], I want [goal], so that [benefit]". Each story lists its numbered acceptance criteria, its MoSCoW priority, and its dependencies. `## Dependencies and Relationships` and `## INVEST Notes` follow the story list.

   Every story has an ID `US-001`, `US-002` and so on. Acceptance criteria are numbered
   within their story (`1.`, `2.`), not given their own IDs. Each story also lists
   the `FR-` and `NFR-` IDs it covers on a `Covers:` line, so the stories file cites them.
6. Support review (round 1). Only when `support_agents` lists roles. For each
   role in turn, read its persona file (`references/agents/<role>.md`), then read
   only the draft, the answers file and `requirements.md`. Never show a role another
   role's contribution. Each role writes `inception/user-stories/contributions/<role>.md`
   with the first line `**Collaborator:** <role>`, then `## Contribution` and
   `## Positions`, each position `AGREE` or `OBJECT` with a reason:
   - `design`: persona fidelity, user experience and flow.
   - `developer`: whether each story can be built, and its size.
   - `quality`: whether each acceptance criterion can be tested.

   When the support list is empty, the lead works alone: the draft stands, and
   no contribution files are written.
7. Integrate and triage. Fold the contributions into `personas.md` and
   `stories.md`. An objection that needs a judgement call goes to the person as
   a new question in `inception/user-stories-questions.md`, with a blank `[Answer]:`;
   wait for it. An objection that depends on a fact is settled by the lead. A
   position that stays disputed is quoted verbatim in the completion message.
8. Write `inception/user-stories/traceability.json`. It lists every FR and NFR
   ID from `requirements.md` in `upstream_ids`, each with one row in `coverage`:
   `OK` with `target` naming one or more existing `US-` IDs; `Deferred` with
   `target` naming the downstream stage that will cover it; `N/A` with a
   justification in `target`; or `GAP` where no story covers it yet.

   ```json
   {
     "stage": "user-stories",
     "upstream_ids": ["FR-001", "FR-002", "NFR-001"],
     "coverage": [
       { "id": "FR-001", "status": "OK", "target": "US-001, US-002" },
       { "id": "NFR-001", "status": "Deferred", "target": "nfr-requirements" },
       { "id": "FR-002", "status": "GAP" }
     ]
   }
   ```

   A `GAP` row must be fixed by writing a story, or changed to `Deferred` or `N/A`
   with a reason, before the gate. List each `Deferred` and `N/A` ID under
   `## Dependencies and Relationships` in `stories.md` with its reason, so the
   file cites it.
9. The stage is complete only when the stories are generated. Planning answers
   are not a completion point. Sensors: run the sensors under `## Sensors` and fix every finding.
10. Reviewer: follow `references/protocol/reviewer.md`. Record
    `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=user-stories`
    and set the stage `[R]`. Run the review as a separate pass that reads only
    `stories.md`, `personas.md`, `requirements.md` and `references/agents/product-lead.md`.
    Record `REVIEW_VERDICT stage=user-stories verdict=READY` or `verdict=NOT-READY`.
    The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
11. Learnings: follow `references/protocol/learnings.md` before the gate.
12. Gate: record `GATE_PRESENTED stage=user-stories` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    record their words verbatim at the start of your next turn:
    `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    On approval, record `GATE_APPROVED stage=user-stories`, mark the stage `[x]`,
    and run `audit STAGE_COMPLETED stage=user-stories`. On a request for changes,
    record `GATE_REJECTED stage=user-stories`, set the stage back to `[-]`, and
    revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `inception/user-stories/stories.md`
- `inception/user-stories/personas.md`
- `inception/user-stories/user-stories-assessment.md`
- `inception/user-stories/traceability.json`
- `inception/user-stories/contributions/<role>.md` (one per support role that ran)
- `inception/user-stories-questions.md` (plan questions, answers, follow-ups)

Write in the person's language. Keep protocol tokens in English: `US-` IDs,
`FR-` and `NFR-` IDs, the coverage statuses, `AGREE`, `OBJECT`, and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each document, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/user-stories/stories.md --upstream inception/requirements-analysis/requirements.md`:
  every FR and NFR ID defined in the requirements must be cited in `stories.md`.
  Each story cites the IDs it covers on its `Covers:` line, and each Deferred or
  N/A ID is listed under `## Dependencies and Relationships` with its reason. The
  check recognises IDs written as three digits after a hyphen.
- Traceability: check `traceability.json` by hand. Every ID in `upstream_ids` has
  exactly one row in `coverage`; no row is `GAP`; every `OK` target names an
  existing `US-` ID in `stories.md`. (`aidlc.py sensor traceability` reads a
  different file shape and is not used for this file.)

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 11, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
User stories are ready for review.

- Stories: inception/user-stories/stories.md
- Personas: inception/user-stories/personas.md
- Traceability: inception/user-stories/traceability.json
- Reviewer verdict: <READY or NOT-READY, with the reason>
- Positions still disputed: <none, or each one quoted>

Reply with one of:
- Request changes
- Approve and continue
```
