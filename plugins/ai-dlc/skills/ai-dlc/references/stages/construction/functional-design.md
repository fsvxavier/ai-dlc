---
slug: functional-design
name: Functional Design
phase: construction
order: "3.1"
execution: CONDITIONAL
condition: New data models, complex business logic, or business rules need design for the Unit. Skip for a Unit whose change is simple logic with no new business logic.
lead_agent: architect
support_agents:
  - developer
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: functional-spec
reviewer_max_iterations: 2
for_each: unit
produces:
  - entities
  - rules
  - functional-spec
  - traceability
optional_produces:
  - frontend-components
produces_kinds:
  entities: [service, spec, library]
  rules: [service, spec, library]
  functional-spec: [service, spec, ui, library]
  traceability: [service, spec, ui, library]
  frontend-components: [ui]
consumes:
  - artifact: unit-of-work
    required: true
  - artifact: unit-of-work-story-map
    required: false
  - artifact: stories
    required: false
  - artifact: requirements
    required: true
  - artifact: components
    required: true
  - artifact: contract-summary
    required: false
requires_stage:
  - units-generation
  - contract-design
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - mvp
  - refactor
  - classic
  - workshop
required_sections:
  entities: [Entities, Relationships]
  rules: [Business Rules, Rules Summary]
  functional-spec: [Workflows, State Transitions, Entity Diagram, Rules Summary]
  frontend-components: [Component Hierarchy, Interaction Flows, Form Validation]
inputs: unit-of-work.md (this Unit's section), unit-of-work-story-map.md and stories.md (when produced), requirements.md, components.md (when produced), contract-summary.md (when produced)
outputs: construction/<unit>/functional-design/entities.md, rules.md, functional-spec.md, traceability.json and, for a ui Unit, frontend-components.md (relative to the intent folder); construction/<unit>/functional-design-questions.md
---

# Functional Design

Design the business logic of one Unit: its entities, its business rules and the
behaviour of its workflows. The design is technology-agnostic. Units are designed
one at a time, in dependency order.

## When it runs

Conditional, per Unit. It runs for a Unit whose change needs a data model, complex
business logic or business rules. Otherwise skip it for that Unit: record
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=functional-design unit=<unit> reason=<why>`
and set the Unit's mark to `[S]` on its line in `## Unit Progress`.

The Unit's kind, from `unit-of-work.md`, decides which artifacts it owes, using
`produces_kinds` in this file's frontmatter. A Unit whose kind no artifact lists
(a packaging Unit) is skipped with that reason.

If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). Later stages only update their own mark.

## Inputs

- `inception/units-generation/unit-of-work.md`: this Unit's section (its ID, directory,
  responsibilities and kind).
- `inception/units-generation/unit-of-work-story-map.md` and `inception/user-stories/stories.md`,
  when they exist: the stories assigned to this Unit and their numbered acceptance criteria.
- `inception/requirements-analysis/requirements.md`: the `FR-` and `NFR-` IDs.
- `inception/domain-design/components.md` and `decisions.md`, when they exist.
- `inception/contract-design/contract-summary.md`, when it exists: the contracts on this Unit's boundaries.
- Brownfield: the code knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`.

Incremental scopes (refactor) skip user stories and domain design by design. Then work
from the requirements and the code knowledge base, and treat the existing code structure
as the domain design. Never invent the content of a missing input.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=functional-design unit=<unit>`.
   Set `Active stage` to `functional-design`, and set `functional-design` to `[-]` on the Unit's line in `## Unit Progress`. Read the inputs above.

2. Write the design questions to `construction/<unit>/functional-design-questions.md`, one
   `## Question N` each, formatted as set out in `references/protocol/questions.md`: lettered
   options, `X) Other (please specify)` last, a `(Recommended)` marker on one option and a
   blank `[Answer]:`. Ask only what the inputs leave open. Cover the areas that apply:
   - business logic: workflows and the algorithms they need;
   - domain model: entities, their attributes and their relationships;
   - business rules: validation, authorization, constraints, calculations and policies;
   - data flow: inputs, outputs, transformations and what is persisted;
   - integration points with other Units or external systems, and the data exchanged;
   - error handling: what each step does when it fails, and what the person sees;
   - edge cases of each component: empty or maximum input, duplicates, concurrent changes,
     partial failure, retries, time zones and rules that conflict;
   - end-to-end scenarios: the happy path, the unhappy paths and the alternative flows;
   - for a ui Unit: the component hierarchy, the state each component holds, the interaction
     flows and the form validation.

   Corners the requirements already settle carry forward as rules. Only the open corners that
   need the person's judgement become questions. Ask in the file, not in the chat. End your
   turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers construction/<unit>/functional-design-questions.md`.
   It exits 1 while any answer is empty; do not continue with partial answers. Analyse every
   answer for vague responses ("depends", "maybe", "not sure", "mix of", "somewhere between"),
   contradictions between answers, undefined terms, and missing detail the artifacts need (a
   rule without its trigger, an entity without its key). For each one, append a new `## Question N` to the same file (never rewrite an earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. Repeat until nothing is ambiguous. A blanket reply such as "go with the
   recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present a summary of the
   confirmed answers, the artifacts you will write for this Unit and the rule families you
   will number. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=functional-design unit=<unit>`.
   Follow `references/protocol/summary.md`. Do not write the artifacts before this confirmation.

5. Generate the artifacts in `construction/<unit>/functional-design/`. The design is
   technology-agnostic: no code, SQL or framework names. A short pseudocode or interface sketch
   of at most 15 lines is allowed where it settles a design question.
   - `entities.md`, with `## Entities` and `## Relationships`: a fenced `yaml` block listing each
     entity with its description, its attributes (name, logical type, required or unique,
     references, allowed values, defaults, limits), its entity-level constraints and its
     relationships (cardinality and direction). A short prose summary follows the block.
   - `rules.md`, with `## Business Rules` and `## Rules Summary`: a fenced `yaml` block with one
     numbered rule per entry, `id: BR<group>.<sequence>` (for example `BR1.1`), its statement,
     its category (validation, authorization, constraint, calculation or policy), what it
     applies to, its trigger, its logic in plain IF-THEN words, its violation behaviour and its
     `source`, the `FR-` or `NFR-` ID it comes from. A summary table follows.
   - `functional-spec.md`, with `## Workflows`, `## State Transitions`, `## Entity Diagram` and
     `## Rules Summary`. It is the source of truth for workflows (numbered steps per use case)
     and for the state transitions of lifecycle entities. The entity diagram is a derived
     `mermaid` entity-relationship diagram of `entities.md`; the rules summary is derived from
     `rules.md`. When `stories.md` exists, name the stories and criteria each workflow implements.
     For a ui Unit with no entities, this file stands alone and specifies the screens and their state transitions. Its `## Entity Diagram` and `## Rules Summary` each contain the line `None — <reason>`, because the required-sections sensor needs text under every heading.
   - `frontend-components.md`, for a ui Unit, with `## Component Hierarchy`, `## Interaction Flows`
     and `## Form Validation`: the component tree, the props and state of each component, the API
     calls each component makes, and the validation rules its forms apply.

   Cite a story criterion as `US-001.2`: the story ID, a dot, then the criterion's number.
   Stories number their criteria but give them no IDs of their own. Cite `FR-` and `NFR-` IDs as written.

6. Trace the Unit. Write `construction/<unit>/functional-design/traceability.json`.
   - `upstream_ids`: when both `stories.md` and the story map exist, every criterion of each story
     the map assigns to this Unit, including a shared story's criteria that another Unit delivers;
     otherwise every `FR-` ID on this Unit's rows of the story map; otherwise every `FR-` ID that
     `requirements.md` defines.
   - `coverage`: one row per upstream ID, with a `status`:
     - `OK`, with a `target` that names one or more `BR` IDs existing in `rules.md`, or, for a kind
       that writes no `rules.md`, the stage file that covers it (`functional-spec.md` or
       `frontend-components.md`, which must exist);
     - `N/A`, with the reason as its `target`;
     - `Deferred`, with the later stage that covers it as its `target`;
     - a handoff, with the other Unit's `UNIT-` ID or directory name as the only `target`; that Unit must be on
       the story's row in the story map, or it counts as uncovered;
     - `GAP`, while this design does not yet cover the ID.
   - `reverse`: optional rows explaining rules that intentionally have no upstream ID.

   ```json
   {
     "stage": "functional-design",
     "unit": "unit-001-ledger",
     "upstream_ids": ["US-001.1", "US-001.2", "US-002.1"],
     "coverage": [
       { "id": "US-001.1", "status": "OK", "target": "BR1.1" },
       { "id": "US-001.2", "status": "GAP" },
       { "id": "US-002.1", "status": "N/A", "target": "not offered in this release" }
     ],
     "reverse": [
       { "id": "BR1.3", "status": "N/A", "target": "technical validation rule" }
     ]
   }
   ```

   Before the review, close or justify every `GAP` row: either a rule covers it or the person
   decides it in a question. Check by hand that every `BR` ID cited in `functional-spec.md` and
   in the traceability file exists in `rules.md`.

7. Sensors: run the sensors under `## Sensors` and fix every finding.

8. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=functional-design unit=<unit>`
   and set the Unit's mark to `[R]`. Run the review as a separate pass that reads the design
   artifacts, the traceability file and `references/agents/architecture-reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=functional-design unit=<unit> verdict=READY`
   or `verdict=NOT-READY`. The review is adversarial (no `review_class` set). Stop
   after `reviewer_max_iterations: 2` revisions.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=functional-design unit=<unit>`
    and set the Unit's mark to `[?]`, show the completion message, and end your turn. When the
    person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
    recorded it). Never record a HUMAN_TURN you did not receive. On approval, record
    `GATE_APPROVED stage=functional-design unit=<unit>`, set the mark to `[x]`, and record
    `STAGE_COMPLETED stage=functional-design unit=<unit>`. On a request for changes, record
    `GATE_REJECTED stage=functional-design unit=<unit>`, set the mark back to `[-]`, and revise under `references/protocol/governance.md`. After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] functional-design` in `## Stage Progress` (or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage=functional-design`.

## Artifacts

All paths are relative to the intent folder. `<unit>` is the Unit's directory name from
`unit-of-work.md`, for example `unit-001-ledger`:

- `construction/<unit>/functional-design/entities.md`
- `construction/<unit>/functional-design/rules.md`
- `construction/<unit>/functional-design/functional-spec.md`
- `construction/<unit>/functional-design/frontend-components.md` (ui Units only)
- `construction/<unit>/functional-design/traceability.json`
- `construction/<unit>/functional-design-questions.md` (questions, answers, follow-ups, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the IDs
(`BR`, `US-`, `FR-`, `NFR-`, `UNIT-`), the coverage statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/<unit>/functional-design/<artifact>.md --sections <headings>`
  for each artifact the Unit owes, with the headings listed under `required_sections` in this file's frontmatter.
- The traceability file is checked by hand as Step 6 says. The shared `sensor traceability`
  reads only `inception/traceability.json`, not a Unit's coverage table.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Functional design for <unit> is ready for review.

- Entities, rules and functional spec: construction/<unit>/functional-design/
- Traceability: construction/<unit>/functional-design/traceability.json (GAP rows: <count>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
