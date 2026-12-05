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
inputs: inception/requirements-analysis/requirements.md, inception/traceability.json (created by requirements-analysis), business-overview.md and component-inventory.md from the code knowledge base (brownfield), team-practices.md when practices discovery ran
outputs: inception/user-stories/stories.md, personas.md, user-stories-assessment.md, contributions/<role>.md per support role (relative to the intent folder); the shared inception/traceability.json is updated with the story links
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
`STAGE_SKIPPED stage=user-stories reason=<reason>`.

## Inputs

- `inception/requirements-analysis/requirements.md`: the FR and NFR IDs that every story must trace to.
- `inception/traceability.json`: the shared traceability file. Its `requirements` entries are the IDs to link.
- Brownfield: `business-overview.md` and `component-inventory.md` from `aidlc/spaces/<space>/codekb/<repo>/`.
- `inception/practices-discovery/team-practices.md`, when it exists.
- Guardrails from `aidlc/spaces/<space>/memory/{org,team,project}.md`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=user-stories`,
   set `Active stage` to `user-stories`, and mark the stage `[-]`. Load the
   requirements and the inputs above.
2. Assess whether stories add value. Write `inception/user-stories/user-stories-assessment.md`
   with `## Decision` (Execute or Skip) and `## Rationale`. Weigh the project type,
   the user-facing scope and complexity, and the stakeholders involved. Execute when
   any of these apply: new user-facing functionality, changed user workflows, several
   personas, customer-facing APIs, complex business rules, cross-team work, or a
   medium-priority factor (scope across several components, unclear requirements,
   significant risk, user acceptance testing, several valid implementation approaches).
   Skip for pure refactoring with no user impact, isolated well-defined bug fixes,
   infrastructure-only changes, developer tooling and documentation-only changes.
   When in doubt, execute and ask. If executing, name the areas where stories add
   the most value, and the value they add (clarity, test criteria, shared
   understanding). If skipping, name the coverage that the requirements already give.
   - Skip: record `python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=user-stories reason=<reason>`,
     set the stage `[S]`, and stop.
3. Draft the story plan questions in `inception/user-stories-questions.md`, with
   one `## Question N` each, formatted as set out in `references/protocol/questions.md`.
   Give each lettered options, `X) Other (please specify)` last, a `(Recommended)`
   marker on one option, and a blank `[Answer]:`. Cover these areas:
   - personas: who the users are, their roles, goals and motivations;
   - breakdown: by user journey (stories follow workflows), by feature, by persona, by business domain, or as epics with sub-stories; allow a hybrid with a decision rule;
   - granularity: how fine each story should be;
   - story format: the "As a ..., I want ..., so that ..." form and the documentation standard;
   - acceptance criteria: how much detail, the format, and the testing approach;
   - user journeys: the workflows, interaction patterns and error paths the stories must cover;
   - business context: goals, success measures and stakeholders;
   - technical constraints: integration points and system boundaries that shape the stories;
   - priority: Must Have, Should Have, Could Have or Won't Have for each story (the MVP boundary is decided later, in Delivery Planning).

   Ask in the file, not in the chat. Ask only what the requirements leave open; when
   in doubt, ask. End your turn and wait. When the person replies, at the start of your next turn,
   write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
4. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/user-stories-questions.md`.
   It exits 1 while any answer is empty. Analyse every answer for:
   - vague responses: "mix of", "somewhere between", "not sure", "depends", "maybe", "probably";
   - undefined terms, and references to concepts never defined;
   - contradictions between answers;
   - missing details that a story needs to be written;
   - answers that combine options without a decision rule;
   - assumptions the answer states without support.

   For each one, add a follow-up `## Question N` to the same file, for example
   "You mentioned 'mix of A and B': which criteria decide when a story is A and when
   it is B?". End your turn and wait. When the person replies, record their words
   at the start of your next turn (write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` and run `human-turn --verbatim-file <intent>/last-reply.md`, as in Step 3).
   Repeat this step until no ambiguity or contradiction remains. A blanket reply
   such as "go with the recommended" answers the current questions only.
5. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the confirmed answers: the personas, the breakdown
   approach, the granularity, the priority scheme and any decision the answers
   settled. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not
   receive. On confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=user-stories`.
   Follow `references/protocol/summary.md`. Do not generate the stories before this confirmation.
6. Generate the draft (round 0, the lead). Write:
   - `inception/user-stories/personas.md`: each persona with its role, goals, pain points and context; then the persona relationships and a priority ranking under `## Persona Priority`. Map each persona to the stories it appears in.
   - `inception/user-stories/stories.md`: a `## Stories` section with one `### US-001: <short title>` entry per story, in the form "As a [persona], I want [goal], so that [benefit]". Each story lists its numbered acceptance criteria, its MoSCoW priority, its dependencies and a `Covers:` line naming the `FR-` and `NFR-` IDs it serves. `## Dependencies and Relationships` and `## INVEST Notes` follow the story list.

   Every story has an ID `US-001`, `US-002` and so on. Acceptance criteria are numbered
   within their story (`1.`, `2.`), not given their own IDs.

   Check each story against these criteria before the review:
   - Independent, Negotiable, Valuable, Estimable, Small and Testable (INVEST); record any gap in `## INVEST Notes`.
   - It has a persona, and its goal is a user outcome, not a task such as "create the table".
   - Every acceptance criterion can be tested; rewrite any that cannot.
   - It names no implementation detail, sprint, timeline or technology choice.
7. Support review (round 1). Only when `support_agents` lists roles. For each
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
8. Integrate and triage. Fold the contributions into `personas.md` and
   `stories.md`. An objection that needs a judgement call goes to the person as
   a new question in `inception/user-stories-questions.md`, with a blank `[Answer]:`.
   End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
   An objection that depends on a fact is settled by the lead. A
   position that stays disputed is quoted verbatim in the completion message.
9. Traceability. Update the shared `inception/traceability.json`:
   - Add one `{ "id": "US-001", "units": [] }` entry under `stories` for each story in `stories.md`.
   - Set each requirement's `stories` links from the `Covers:` lines: a requirement lists every story that covers it.
   - A requirement that is Deferred or N/A is removed from `requirements` and listed in
     `## Dependencies and Relationships` in `stories.md` as `- Deferred: NFR-001 — <reason>`
     or `- N/A: FR-002 — <reason>`. Deferred and N/A IDs are not written in the list
     as definitions, so the label comes first.
   - A requirement left without a story is a gap. Fix it by writing a story, or by
     deferring it as above, before the gate.

   Then run the traceability sensor in `## Sensors` and fix every `ORPHAN` finding.
10. The stage is complete only when the stories are generated. Planning answers
    and the summary confirmation are not a completion point. Sensors: run the
    sensors under `## Sensors` and fix every finding that this stage owns.
11. Reviewer: follow `references/protocol/reviewer.md`. Record
    `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=user-stories`
    and set the stage `[R]`. Run the review as a separate pass that reads only
    `stories.md`, `personas.md`, `requirements.md` and `references/agents/product-lead.md`.
    Record `REVIEW_VERDICT stage=user-stories verdict=READY` or `verdict=NOT-READY`.
    The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
12. Learnings: follow `references/protocol/learnings.md` before the gate.
13. Gate: record `GATE_PRESENTED stage=user-stories` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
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
- `inception/traceability.json` (shared; the story links are added here)
- `inception/user-stories/contributions/<role>.md` (one per support role that ran)
- `inception/user-stories-questions.md` (plan questions, answers, follow-ups)

Write in the person's language. Keep protocol tokens in English: `US-` IDs,
`FR-` and `NFR-` IDs, the labels `Deferred` and `N/A`, `AGREE`, `OBJECT`, and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each document, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/user-stories/stories.md --upstream inception/requirements-analysis/requirements.md`:
  every FR and NFR ID defined in the requirements must be cited in `stories.md`.
  Each story cites the IDs it covers on its `Covers:` line, and each Deferred or
  N/A ID is listed under `## Dependencies and Relationships` with its reason. The
  check recognises IDs written as three digits after a hyphen.
- `python3 <skill>/scripts/aidlc.py sensor traceability inception/traceability.json`,
  read at this stage: every `ORPHAN` finding must be fixed. `GAP:US-` findings for
  stories without a unit are expected until units-generation; say so in the
  completion message. Any `GAP:FR-` or `GAP:NFR-` finding must be fixed as in Step 9.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 12, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
User stories are ready for review.

- Stories: inception/user-stories/stories.md
- Personas: inception/user-stories/personas.md
- Traceability: inception/traceability.json (sensor: <findings, or none>; GAP:US- expected until units-generation)
- Reviewer verdict: <READY or NOT-READY, with the reason>
- Positions still disputed: <none, or each one quoted>

Reply with one of:
- Request changes
- Approve and continue
```
