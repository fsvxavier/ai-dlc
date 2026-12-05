---
slug: domain-design
name: Domain Design
phase: inception
order: "2.6"
execution: CONDITIONAL
condition: Execute when new components or logical building blocks are needed. Skip when the change only modifies existing components.
lead_agent: architect
support_agents:
  - platform-engineer
  - design
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: components
reviewer_max_iterations: 2
review_class: advisory
produces:
  - components
  - decisions
  - traceability
consumes:
  - artifact: requirements
    required: true
  - artifact: stories
    required: false
  - artifact: architecture
    required: false
    conditional_on: brownfield
  - artifact: component-inventory
    required: false
    conditional_on: brownfield
  - artifact: team-practices
    required: false
requires_stage:
  - requirements-analysis
  - refined-mockups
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
  components: [Component Catalogue, Component Diagram, Component Summary, Entity Ownership, External Dependencies, Rationale]
  decisions: [Architecture Decisions]
inputs: inception/requirements-analysis/requirements.md, inception/user-stories/stories.md (when produced), architecture.md and component-inventory.md from the code knowledge base (brownfield), team-practices.md (when produced)
outputs: inception/domain-design/components.md, decisions.md, traceability.json (relative to the intent folder)
---

# Domain Design

Identify the logical building blocks of the system: the components that code
will be written for. A component is a bounded piece of software with its own
business logic, entities and lifecycle. It is code you write, not infrastructure
you deploy. Databases, caches, queues and third-party services are dependencies
of components, never components themselves.

This stage does not decide the deployment topology (monolith, services, serverless
and so on). Units Generation decides that. It also does not choose the technology
stack or the non-functional patterns; those belong to the later design stages.

## When it runs

Runs when new components or logical building blocks are needed. Skip when the
change only modifies existing components: set `[S]` with
`STAGE_SKIPPED stage=domain-design reason=<reason>`.

## Inputs

- `inception/requirements-analysis/requirements.md` (required).
- `inception/user-stories/stories.md`, when user stories ran. Its `US-` IDs are the trace keys.
- Brownfield: `architecture.md` and `component-inventory.md` from `aidlc/spaces/<space>/codekb/<repo>/`.
- `inception/practices-discovery/team-practices.md`, when it exists.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=domain-design`,
   set `Active stage` to `domain-design`, and mark the stage `[-]`. Read the inputs above.
2. Write the design questions to `inception/domain-design-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`:
   - Component boundaries: what is a distinct building block, and why?
   - Entity ownership: which component owns each entity? Every entity has exactly one owner.
   - Responsibilities: what business logic does each component own?
   - Interactions: which component calls which, and in what style (synchronous, asynchronous or event)?
   - Brownfield: how do the new components integrate with the existing ones?
   - User interface structure, when the feature has a user-facing surface.

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, record their words verbatim at the start of your next turn:
   `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/domain-design-questions.md`.
   It exits 1 while any answer is empty. Analyse every answer for vague language
   and contradictions, and add follow-up questions for each one. Resolve them all before generating.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the boundaries and the ownership, then wait. Record it
   with `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=domain-design`.
   Follow `references/protocol/summary.md`. Do not generate artifacts before this confirmation.
5. Generate `inception/domain-design/components.md`, which carries both the
   machine-readable catalogue and the readable view:
   - `## Component Catalogue`: a fenced `yaml` block listing every component with `name` (PascalCase, unique), `summary`, `responsibilities`, `depends_on` (each with `component`, `interaction` and `style`), `dependents`, `external_dependencies` (each with `name`, `kind` and `purpose`), and `entities` (each with `name`, `identifier`, `attributes` and, where a reference exists, `references`).
   - `## Component Diagram`: a Mermaid graph, one node per component and one labelled edge per `depends_on`.
   - `## Component Summary`: a table of component, purpose, depends on, dependents and entities owned.
   - `## Entity Ownership`: a table of entity, owning component, identifier, attributes and references. Give ownership and shape only; data types and validation belong to Functional Design.
   - `## External Dependencies`: a table of component, dependency, kind and purpose.
   - `## Rationale`: a table explaining why each component is its own building block (its lifecycle, concern, data ownership or rate of change). Each row also cites the `US-` or `FR-` IDs the component realises, so the file cites every upstream ID it covers.

   Well-formedness: component names are unique; every component named anywhere is
   declared; no component depends on itself; `depends_on` and `dependents` are
   symmetric; every entity has exactly one owner and an identifier; every
   `references` target is declared under its owner; the graph has no cycle (name
   any deliberate cycle in the Rationale). Databases, caches, queues and
   third-party services are external dependencies, never components.

   When more than one decomposition is viable, set out each option with its
   pros, cons and reversibility, recommend one, and let the person choose at the
   gate. Record the chosen decomposition and the rejected alternatives in `## Rationale`.
6. Write `inception/domain-design/decisions.md` with `## Architecture Decisions`:
   one `### ADR-001: <title>` entry for each significant design choice (a
   decomposition, an ownership call, an interaction style or a deliberate cycle).
   Each entry has these four parts: Context, Decision, Consequences (positive and
   negative), and Alternatives Rejected. If the decomposition was obvious, one ADR
   says so explicitly.
7. Write `inception/domain-design/traceability.json`. Its `upstream_ids` are the
   `US-` IDs of `stories.md` when it exists, otherwise the `FR-` IDs of
   `requirements.md`. Each ID gets one row in `coverage`: `OK` with `target` naming the
   component that realises it, `GAP` when no component does, `Deferred` with the
   downstream stage in `target`, or `N/A` with a justification.

   ```json
   {
     "stage": "domain-design",
     "upstream_ids": ["US-001", "US-002"],
     "coverage": [
       { "id": "US-001", "status": "OK", "target": "AuthComponent" },
       { "id": "US-002", "status": "GAP" }
     ]
   }
   ```

   Target names are component names only; method- and API-level targets are pinned later.
8. Sensors: run the sensors under `## Sensors` and fix every finding.
9. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=domain-design`
   and set the stage `[R]`. The review is a separate pass that reads only
   `components.md`, `decisions.md` and `references/agents/architecture-reviewer.md`.
   Record `REVIEW_VERDICT stage=domain-design verdict=READY` or `verdict=NOT-READY`.
   The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
10. Learnings: follow `references/protocol/learnings.md` before the gate.
11. Gate: record `GATE_PRESENTED stage=domain-design` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    record their words verbatim at the start of your next turn:
    `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    On approval, record `GATE_APPROVED stage=domain-design`, mark the stage `[x]`,
    and run `audit STAGE_COMPLETED stage=domain-design`. On a request for changes,
    record `GATE_REJECTED stage=domain-design`, set the stage back to `[-]`, and
    revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `inception/domain-design/components.md`
- `inception/domain-design/decisions.md`
- `inception/domain-design/traceability.json`
- `inception/domain-design-questions.md` (questions, answers, follow-ups)

Write in the person's language. Keep protocol tokens in English: component names
in the catalogue, `ADR-` numbers, the `yaml` keys, the coverage statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for `components.md` and `decisions.md`, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/domain-design/components.md --upstream <upstream>`:
  `<upstream>` is `inception/user-stories/stories.md` when it exists, otherwise
  `inception/requirements-analysis/requirements.md`. Every ID it defines must be cited
  in the components file. The check recognises IDs written as three digits after a
  hyphen and passes trivially when none are defined.
- Traceability: check `traceability.json` by hand. Every upstream ID has exactly
  one row; no row is `GAP`; every `OK` target names a component declared in `components.md`.
- Catalogue: the well-formedness rules above, checked by reading the `yaml` block.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 10, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Domain design is ready for review.

- Components: inception/domain-design/components.md (<count> components)
- Decisions: inception/domain-design/decisions.md
- Traceability: inception/domain-design/traceability.json
- Key boundary decisions: <one line each>
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
