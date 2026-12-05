---
slug: units-generation
name: Units Generation
phase: inception
order: "2.7"
execution: ALWAYS
condition: Always executes when in scope. Produces the dependency graph that Delivery Planning (2.9) uses to sequence the Bolts. In the scope grid, 2.7 and 2.9 travel together: both run or both skip for each scope.
lead_agent: architect
support_agents:
  - delivery
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: unit-of-work
reviewer_max_iterations: 2
review_class: advisory
produces:
  - unit-of-work
  - unit-of-work-dependency
  - unit-of-work-story-map
  - traceability
consumes:
  - artifact: components
    required: true
  - artifact: decisions
    required: false
  - artifact: requirements
    required: true
  - artifact: stories
    required: false
  - artifact: mockups
    required: false
  - artifact: interaction-spec
    required: false
requires_stage:
  - domain-design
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
  unit-of-work: [Units, Implementation Notes]
  unit-of-work-dependency: [Dependency Edges, Integration Points, Parallel Opportunities]
  unit-of-work-story-map: [Story Map, Cross-Cutting Concerns]
inputs: inception/domain-design/components.md and decisions.md, inception/requirements-analysis/requirements.md, inception/user-stories/stories.md (when produced), inception/refined-mockups/mockups.md and interaction-spec.md (when produced), team-practices.md (when produced)
outputs: inception/units-generation/unit-of-work.md, unit-of-work-dependency.md, unit-of-work-story-map.md, traceability.json (relative to the intent folder)
---

# Units Generation

Group the components into Units of Work: the pieces of the build that a team
or an agent can construct, test and deliver. This stage produces the dependency
graph (the topology): what depends on what. It does not recommend a build order
or a critical path. Delivery Planning (2.9) chooses the order and the economic
path through this graph.

## When it runs

Always runs in every scope that includes it. Its skip follows Delivery Planning:
a scope that skips one skips both.

## Inputs

- `inception/domain-design/components.md` (required) and `decisions.md`. The
  boundary and ownership decisions limit how components may be grouped: two
  components kept separately deployable must not share a Unit.
- `inception/requirements-analysis/requirements.md` (required).
- `inception/user-stories/stories.md`, when it exists. Its `US-` IDs key the story map.
- `inception/refined-mockups/mockups.md` and `interaction-spec.md`, when they exist.
  Every screen, control and command they show needs a Unit that builds it.
- `inception/practices-discovery/team-practices.md`, when it exists.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=units-generation`,
   set `Active stage` to `units-generation`, and mark the stage `[-]`. Read the inputs above.
2. Write the decomposition questions to `inception/units-generation-questions.md`,
   one `## Question N` each, formatted as set out in `references/protocol/questions.md`:
   - unit boundaries: by service, by feature, by domain or by deployment target;
   - granularity: coarse or fine;
   - ordering: strict dependency order only, or parallel work where there is no dependency;
   - integration points and contracts between units (APIs, shared data, events);
   - deployment model: one deploy, independent deploys or a mix.

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, record their words verbatim at the start of your next turn:
   `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/units-generation-questions.md`.
   It exits 1 while any answer is empty. Analyse for vague language and
   contradictions, add follow-up questions, and resolve every one before planning.
4. Plan and summary confirmation (declared `summary_confirmation: required`).
   Present the consolidated answers and the decomposition plan together: the
   unit boundary strategy, the unit count, the dependency shape, and the kind of
   each unit (`service`, `spec`, `ui`, `packaging` or `library`). Give the person
   two choices in the questions file, `A) Approve plan` and `B) Revise plan`, with
   a blank `[Answer]:`. Record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=units-generation question-kind=unit-plan`,
   then end your turn and wait. When the person replies, record their words
   verbatim at the start of your next turn (see Step 2). On `Approve plan`, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=units-generation`
   and continue. On `Revise plan`, revise the plan, repeat this step, and do not generate.
5. Generate the four artifacts in `inception/units-generation/`.

   `unit-of-work.md`, with `## Units`: a table with the columns `Unit ID`
   (`UNIT-001`, `UNIT-002` and so on), `Directory` (`unit-001-<description>`, lowercase,
   with hyphens), responsibilities, deployment model (standalone, shared or
   embedded), relative complexity (S, M, L or XL) and kind. An untagged kind gets the
   full design-artifact set, so tag every unit. Then `## Implementation Notes`:
   constraints and notes per unit, and the likely repositories or folders each
   Unit will change. When the first Unit must be a walking skeleton (team
   practices say so), make it the smallest working integrated slice, and say
   which integration path it exercises end to end.

   `unit-of-work-dependency.md`, with `## Dependency Edges`. Write one bullet per
   unit, outside any code fence, so the check can read it:

   ```
   - UNIT-001 depends_on: none
   - UNIT-002 depends_on: UNIT-001
   ```

   A unit depends on every unit whose code or tests it needs to build or pass.
   Units with no edge between them may be built at the same time, each in its own
   copy of the project. The graph must be acyclic. Then `## Integration Points`
   (APIs, shared data, events) and `## Parallel Opportunities` (sets of units with
   no dependency between them). This file describes topology only; it names no build order.

   `unit-of-work-story-map.md`, with `## Story Map`: one row per `US-` ID when
   `stories.md` exists (otherwise one row per `FR-` ID), in the form
   `| US-001 | UNIT-001 | unit-001-ledger |`. Separate several units with `;`. A row
   names a unit only when that unit implements part of the item. When mockups exist,
   every screen, control and command must be built by a unit whose responsibilities
   say so. A story that only library, spec or packaging units serve also needs a
   `Reached through` answer: `existing: <where>` when the product already has the
   place, or `interface` when the caller is a developer or another system. A story
   that no unit builds, because Operation handles it, gets `none` in its units cell.
   `## Cross-Cutting Concerns` lists concerns that span units.

   `traceability.json`: every `US-` ID (or `FR-` ID when there are no stories) in
   `upstream_ids`, each with one row. `OK` with `target` naming one `UNIT-` ID that
   also appears on that ID's row in the story map; `Deferred` with the place it is
   handled in `target` (for a story handled in Operation); `N/A` with a
   justification; or `GAP`.

   ```json
   {
     "stage": "units-generation",
     "upstream_ids": ["US-001", "US-002"],
     "coverage": [
       { "id": "US-001", "status": "OK", "target": "UNIT-001" },
       { "id": "US-002", "status": "GAP" }
     ]
   }
   ```

6. Sensors: run the sensors under `## Sensors` and fix every finding before the review.
7. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=units-generation`
   and set the stage `[R]`. Run the review as a separate pass that reads the three
   unit artifacts, the traceability file and `references/agents/architecture-reviewer.md`.
   Record `REVIEW_VERDICT stage=units-generation verdict=READY` or `verdict=NOT-READY`.
   The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=units-generation` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   record their words verbatim at the start of your next turn:
   `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=units-generation`, mark the stage `[x]`,
   and run `audit STAGE_COMPLETED stage=units-generation`. On a request for changes,
   record `GATE_REJECTED stage=units-generation`, set the stage back to `[-]`, and
   revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `inception/units-generation/unit-of-work.md`
- `inception/units-generation/unit-of-work-dependency.md`
- `inception/units-generation/unit-of-work-story-map.md`
- `inception/units-generation/traceability.json`
- `inception/units-generation-questions.md` (questions, plan decision, answers)

Write in the person's language. Keep protocol tokens in English: `UNIT-` IDs,
`depends_on`, the kinds, the coverage statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each of the three unit artifacts, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor unit-dag inception/units-generation/unit-of-work-dependency.md`:
  every dependency must name a declared unit, and the graph must have no cycle.
  The sensor does not check that each unit has a `depends_on` line: check that by hand.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/units-generation/unit-of-work-story-map.md --upstream <upstream>`:
  when `stories.md` exists, `<upstream>` is that file, and every `US-` ID it defines
  must be cited in the story map. When it does not, `<upstream>` is `requirements.md`
  and the map must cite every `FR-` ID.
- Traceability: check `traceability.json` by hand. Every upstream ID has exactly one
  row; no row is `GAP`; every `OK` target is a `UNIT-` ID that appears on that
  ID's row in the story map.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 8, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Units generation is ready for review.

- Units: inception/units-generation/unit-of-work.md (<count> units, with kinds)
- Dependencies: inception/units-generation/unit-of-work-dependency.md
- Story map: inception/units-generation/unit-of-work-story-map.md
- Traceability: inception/units-generation/traceability.json
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
