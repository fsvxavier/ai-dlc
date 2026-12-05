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
outputs: inception/units-generation/unit-of-work.md, unit-of-work-dependency.md, unit-of-work-story-map.md (relative to the intent folder); the shared inception/traceability.json is updated with the unit links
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
- `inception/traceability.json`: the shared traceability file, updated in Step 5.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=units-generation`,
   set `Active stage` to `units-generation`, and mark the stage `[-]`. Read the inputs above.
   Use the terms consistently: "Unit of Work" in the planning files; "Service" for a
   unit that is independently deployable; "Module" for a logical grouping inside a unit.
2. Write the decomposition questions to `inception/units-generation-questions.md`,
   one `## Question N` each, formatted as set out in `references/protocol/questions.md`.
   Give each question lettered options, `X) Other (please specify)` last, a
   `(Recommended)` marker on one option, and a blank `[Answer]:`. Cover these areas:
   - unit boundaries: by service, by feature, by domain or by deployment target;
   - story grouping, when `stories.md` exists: which stories cluster together, and why;
   - granularity: coarse or fine;
   - ordering: strict dependency order only, or parallel work where there is no dependency;
   - dependencies and integration points: APIs, shared data, events and shared resources between units;
   - team alignment: which team owns each unit, and the collaboration model;
   - business domain: whether unit boundaries follow bounded contexts or business capabilities;
   - technical considerations: scalability or deployment requirements that differ across units;
   - deployment model: one deploy, independent deploys or a mix;
   - code organization, greenfield with more than one unit only: the directory structure preferred.

   Ask only what the inputs leave open. When in doubt, ask: a wrong boundary costs
   more than a question. Ask in the file, not in the chat. End your turn and wait.
   When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if
   a hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/units-generation-questions.md`.
   It exits 1 while any answer is empty. Do not continue with partial answers.
   Analyse every answer for:
   - vague responses: "mix of", "somewhere between", "not sure", "depends", "maybe", "probably";
   - undefined criteria or terms, and references to concepts never defined;
   - contradictions between answers;
   - missing generation detail: answers that give no usable boundary or grouping rule;
   - answers that combine options without a decision rule.

   For each one, add a follow-up `## Question N` to the same file, for example
   "You mentioned 'mix of A and B': which criteria decide when a component goes
   with A and when with B?". End your turn and wait, and at the start of your next turn (write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` and run `human-turn --verbatim-file <intent>/last-reply.md`, as in Step 2).
   Repeat this step until no ambiguity or contradiction remains. A blanket reply
   such as "go with the recommended" answers the current questions only.
4. Plan and summary confirmation (declared `summary_confirmation: required`).
   Present the consolidated answers and the decomposition plan together, in a
   `## Question N: Unit plan decision` entry of the questions file: the unit boundary
   strategy, the unit count, the dependency shape, and the kind of each unit
   (`service`, `spec`, `ui`, `packaging` or `library`). Give the person the options
   `A) Approve plan (Recommended)`, `B) Revise plan` and `X) Other (please specify)`,
   with a blank `[Answer]:`. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it), then run
   `python3 <skill>/scripts/aidlc.py answers inception/units-generation-questions.md`
   and record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=units-generation question_kind=unit-plan decision=<approve|revise>`.
   On `approve`, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=units-generation`
   and continue. On `revise`, revise the plan, repeat this step, and do not generate.
5. Generate the three unit artifacts in `inception/units-generation/`, then update
   the shared traceability file.

   `unit-of-work.md`, with `## Units`: a table with the columns `Unit ID`
   (`UNIT-001`, `UNIT-002` and so on), `Directory` (`unit-001-<description>`, lowercase,
   with hyphens), responsibilities, deployment model (standalone, shared or
   embedded), relative complexity (S, M, L or XL) and kind. An untagged kind gets the
   full design-artifact set, so tag every unit. Then `## Implementation Notes`:
   constraints and notes per unit, the likely repositories or folders each Unit will
   change, and, for greenfield with more than one unit, the code organization chosen
   in Step 2. When the first Unit must be a walking skeleton (team practices say so),
   make it the smallest working integrated slice, and say which integration path it
   exercises end to end.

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
   that no unit builds, because Operation handles it, gets `none` in its units cell,
   with the reason. `## Cross-Cutting Concerns` lists concerns that span units.

   Validation before the traceability update: every story (or every `FR-` ID when
   there are no stories) is assigned to a unit or marked `none` with its reason;
   every component from domain design is inside a unit; no two components that
   `decisions.md` keeps separately deployable share a unit; every unit has a kind;
   the dependency graph is acyclic.

   Traceability: update the shared `inception/traceability.json`.
   - Add one `{ "id": "UNIT-00N" }` entry under `units` for each unit in `unit-of-work.md`.
   - Set each story's `units` links from the story map: the `UNIT-` IDs on that story's row.
   - When user-stories was skipped (the file has no `stories` entries), set each
     requirement's `units` links from the story map's `FR-` rows instead.
   - A story that no unit builds because Operation handles it is removed from
     `stories`, its links are removed, and its ID is removed from every requirement's
     `stories` list. Its story-map row keeps `none` with the reason. A requirement
     left with no story and no unit is not dropped silently. For each one, add a
     `## Question N: Requirement deferral` entry to `inception/units-generation-questions.md`
     with the options `A) Assign it to a unit (Recommended)`, `B) Defer it to Operation`
     and `X) Other (please specify)`, and a blank `[Answer]:`. End your turn and wait.
     When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if
     a hook already recorded it). Never record a HUMAN_TURN you did not receive. Then run
     `python3 <skill>/scripts/aidlc.py answers inception/units-generation-questions.md`
     and apply the answer:
     - `A`: the answer names the unit; add that unit to the requirement's `units`. If it
       names none, ask which unit in a follow-up `## Question N`, and wait as above.
       Record `DECISION_RECORDED stage=units-generation question_kind=requirement-deferral decision=assign id=<ID>`.
     - `B`: remove the requirement from `requirements` in the shared file, write
       `- Deferred: <ID> — handled in Operation` under `## Implementation Notes` in
       `unit-of-work.md`, and record `DECISION_RECORDED stage=units-generation question_kind=requirement-deferral decision=defer id=<ID>`.

   Then run `python3 <skill>/scripts/aidlc.py sensor traceability inception/traceability.json`
   and fix every finding until it reports none.

6. Sensors: run the sensors under `## Sensors` and fix every finding before the review.
7. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=units-generation`
   and set the stage `[R]`. Run the review as a separate pass that reads the three
   unit artifacts, the shared traceability file and `references/agents/architecture-reviewer.md`.
   Record `REVIEW_VERDICT stage=units-generation verdict=READY` or `verdict=NOT-READY`.
   The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=units-generation` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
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
- `inception/traceability.json` (shared; the unit links are added here)
- `inception/units-generation-questions.md` (questions, analysis, the plan decision, answers)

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
- `python3 <skill>/scripts/aidlc.py sensor traceability inception/traceability.json`:
  zero findings are required. Every `ORPHAN` and `GAP` must be resolved in Step 5.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 8, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Units generation is ready for review.

- Units: inception/units-generation/unit-of-work.md (<count> units, with kinds)
- Dependencies: inception/units-generation/unit-of-work-dependency.md
- Story map: inception/units-generation/unit-of-work-story-map.md
- Traceability: inception/traceability.json (sensor: <zero findings>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
