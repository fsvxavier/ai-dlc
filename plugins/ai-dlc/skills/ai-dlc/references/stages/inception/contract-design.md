---
slug: contract-design
name: Contract Design
phase: inception
order: "2.8"
execution: CONDITIONAL
condition: Execute when the system has a formal contract to pin down: an inter-unit boundary (more than one unit that must integrate) or a unit that exposes a public or external API. Skip only for a single self-contained unit with no inter-unit boundary and no externally consumed API.
lead_agent: architect
support_agents:
  - platform-engineer
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: contract-summary
reviewer_max_iterations: 2
review_class: advisory
produces:
  - contract-summary
consumes:
  - artifact: unit-of-work
    required: true
  - artifact: unit-of-work-dependency
    required: true
  - artifact: components
    required: false
  - artifact: requirements
    required: false
requires_stage:
  - units-generation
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
  contract-summary: [Contracts, Unit Coverage, Contract Ownership Rules, Open Questions]
inputs: inception/units-generation/unit-of-work.md, unit-of-work-dependency.md, inception/domain-design/components.md (when produced), inception/requirements-analysis/requirements.md
outputs: inception/contract-design/contract-summary.md (relative to the intent folder)
---

# Contract Design

Pin down the formal contracts the system must honour, so the teams can build in
parallel with confidence. A contract is an agreement across a boundary: what
data crosses it, in what shape, over what protocol, and what happens when things
go wrong. Two kinds of boundary qualify:

- Inter-unit boundaries: the agreement between a provider unit and a consumer
  unit inside the system. Treat each one like an agreement between two teams:
  it must be right from the start, because a wrong contract turns integration
  into rework.
- Public or external API boundaries: the agreement between a unit and a consumer
  outside the system. A single-unit system still needs this contract pinned when
  it exposes such an API, because no other stage owns it.

This stage runs once for the whole workflow, not per unit. It maps every
boundary, using the dependency graph from Units Generation to find the
inter-unit edges, and each unit's external surface to find the public contracts.

## When it runs

Runs when the system has at least one inter-unit boundary or an externally
consumed API. Skip only for a single self-contained unit with neither: set `[S]`
with `STAGE_SKIPPED stage=contract-design reason=<reason>`.

## Inputs

- `inception/units-generation/unit-of-work.md` and `unit-of-work-dependency.md` (required): each edge is a candidate contract.
- `inception/domain-design/components.md`, when it exists: its entity shapes inform the payloads.
- `inception/requirements-analysis/requirements.md`, when it exists: its NFRs set the service levels and error budgets.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=contract-design`,
   set `Active stage` to `contract-design`, and mark the stage `[-]`. Read the inputs above.
   Check the skip rule. If the system has neither kind of boundary, skip as described.
2. Write the questions to `inception/contract-design-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`:
   - Which units expose an API that is consumed outside the system, and what shape does it take?
   - Which integration mechanism applies to each boundary: synchronous HTTP, asynchronous messages or events, shared schema, or RPC?
   - Which unit owns each contract?
   - What is the versioning and breaking-change policy?
   - What error, timeout and retry behaviour applies at each boundary?

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/contract-design-questions.md`.
   It exits 1 while any answer is empty. Analyse for vague language and
   contradictions. For each one, add a follow-up `## Question N` to the same file,
   end your turn and wait, and at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` and run `human-turn --verbatim-file <intent>/last-reply.md`, as in Step 2). Resolve every one before writing.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the boundaries and the answers. End your turn and wait.
   When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this
   if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=contract-design`.
   Follow `references/protocol/summary.md`.
5. Generate `inception/contract-design/contract-summary.md`, which holds both the
   readable overview and the contract specifications:
   - `## Contracts`: a table with one row per boundary, inter-unit and external: `| # | Provider Unit | Consumer | Mechanism | Owner |`. For an external boundary the consumer is named, for example `External: partner API`. Name the provider by its `UNIT-` ID. Name the consumer by its `UNIT-` ID, or as `External: <name>` for a consumer outside the system.
   - Under the same heading, one specification block per contract, in a fenced block: `yaml` OpenAPI for synchronous HTTP contracts, `yaml` AsyncAPI for event or message contracts, `yaml` shared-schema for shared data models, or another format that suits the mechanism.
   - `## Unit Coverage`: one line per `UNIT-` ID from `unit-of-work.md`, naming the contracts that unit provides or consumes, or `no boundary` when it has none. Every unit appears here.
   - `## Contract Ownership Rules`: who owns each spec, how breaking changes are agreed, and how additive changes stay safe (consumers ignore unknown fields).
   - `## Open Questions`: a table `| Contract | Question | Blocks |`, listing each unresolved point and the unit it blocks.
6. Sensors: run the sensors under `## Sensors` and fix every finding.
7. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=contract-design`
   and set the stage `[R]`. Run the review as a separate pass that reads only
   `contract-summary.md` and `references/agents/architecture-reviewer.md`.
   Record `REVIEW_VERDICT stage=contract-design verdict=READY` or `verdict=NOT-READY`.
   The review is advisory. Stop after `reviewer_max_iterations: 2` revisions.
8. Learnings: follow `references/protocol/learnings.md` before the gate.
9. Gate: record `GATE_PRESENTED stage=contract-design` and set the stage `[?]`,
   show the completion message, and end your turn. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On approval, record `GATE_APPROVED stage=contract-design`, mark the stage `[x]`,
   and run `audit STAGE_COMPLETED stage=contract-design`. On a request for changes,
   record `GATE_REJECTED stage=contract-design`, set the stage back to `[-]`, and
   revise under `references/protocol/governance.md`.

## Artifacts

- `inception/contract-design/contract-summary.md` (relative to the intent folder)
- `inception/contract-design-questions.md` (questions, answers, follow-ups)

Write in the person's language. Keep protocol tokens in English: the `UNIT-` IDs,
the `yaml` keys, the mechanism names used in the specifications and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections inception/contract-design/contract-summary.md --sections <headings>`:
  the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/contract-design/contract-summary.md --upstream inception/units-generation/unit-of-work.md inception/units-generation/unit-of-work-dependency.md`:
  every `UNIT-` ID defined in the unit files must be cited, which `## Unit Coverage` ensures.
  The requirements are read for service levels and error budgets, but they are
  not passed to this check: a contract summary does not cover every requirement.
  The `components.md` file is not passed either: its entities are cited only where a payload uses them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 8, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Contract design is ready for review.

- Contract summary: inception/contract-design/contract-summary.md
- Contracts: <count> (<mechanisms>), owned by <units or owners>
- Open contract questions: <count>, each with the unit it blocks
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
