---
slug: nfr-design
name: NFR Design
phase: construction
order: "3.3"
execution: CONDITIONAL
condition: NFR Requirements ran for the Unit and its non-functional patterns need design. Skip when NFR Requirements was skipped for the Unit.
lead_agent: architect
support_agents:
  - platform-engineer
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: security-design
reviewer_max_iterations: 2
for_each: unit
produces:
  - performance-design
  - security-design
  - scalability-design
  - reliability-design
  - observability-design
  - logical-components
  - traceability
produces_kinds:
  performance-design: [service, ui]
  scalability-design: [service]
  reliability-design: [service]
  observability-design: [service]
  logical-components: [service, ui, library]
consumes:
  - artifact: performance-requirements
    required: true
  - artifact: security-requirements
    required: true
  - artifact: scalability-requirements
    required: true
  - artifact: reliability-requirements
    required: true
  - artifact: observability-requirements
    required: true
  - artifact: tech-stack-decisions
    required: true
  - artifact: functional-spec
    required: true
  - artifact: contract-summary
    required: false
requires_stage:
  - units-generation
  - nfr-requirements
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - mvp
  - infra
  - classic
  - workshop
required_sections:
  performance-design: [Patterns, Budgets]
  security-design: [Authentication and Authorization, Data Protection, Input Validation, Controls]
  scalability-design: [Scaling Architecture, Partitioning, Capacity Thresholds]
  reliability-design: [Resilience Patterns, Failover, Backup]
  observability-design: [Metrics, Logging, Tracing, Alerting, SLIs and SLOs]
  logical-components: [Components, Failure Domains]
inputs: the Unit's NFR requirement artifacts, its functional design (when produced), components.md (when produced), contract-summary.md (when produced)
outputs: construction/<unit>/nfr-design/performance-design.md, security-design.md, scalability-design.md, reliability-design.md, observability-design.md, logical-components.md and traceability.json (kinds apply as set in produces_kinds); construction/<unit>/nfr-design-questions.md
---

# NFR Design

Turn the Unit's NFR requirements into design: the patterns, strategies and component
boundaries that will meet each target. This is a design stage. It describes patterns and
decisions, not implementation. Complete implementations (retry libraries, encryption
routines, middleware) belong to code generation.

## When it runs

Conditional, per Unit. It runs when the Unit's NFR requirements exist and need design
patterns. Skip it for a Unit whose NFR requirements stage was skipped:
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=nfr-design unit=<unit> reason=<why>`,
and set the Unit's mark to `[S]`. The kind of the Unit decides which design artifacts it owes,
using `produces_kinds` in this file's frontmatter.

If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). Later stages only update their own mark.

## Inputs

- `construction/<unit>/nfr-requirements/`: every NFR requirement artifact the Unit has.
- `construction/<unit>/functional-design/`, when it exists.
- `inception/contract-design/contract-summary.md`, when it exists: the integration mechanism and
  the failure behaviour at each boundary. These drive the resilience and scalability patterns.
- `inception/domain-design/components.md`, when it exists: the architectural context.
- Brownfield: the code knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`.

When a design input is absent (a scope that skipped domain design), derive the context from the
NFR requirements and, on brownfield, the code knowledge base. Never invent the content of a missing input.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=nfr-design unit=<unit>`,
   and set `Active stage` to `nfr-design` and the Unit's mark to `[-]`. Read the inputs above.

2. Write the design questions to `construction/<unit>/nfr-design-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`: lettered options, `X) Other
   (please specify)` last, a `(Recommended)` marker on one option and a blank `[Answer]:`. Evaluate
   every category below. Skip a category only with a stated reason from the NFR artifacts.
   - resilience: circuit breakers, retries with backoff, bulkheads, fallbacks, failover;
   - scalability: horizontal or vertical scaling, data partitioning, caching tiers, queue-based decoupling;
   - performance: latency budget, connection pooling, asynchronous processing, pagination;
   - security: defence in depth, authentication flows, encryption at rest and in transit, secrets
     handling (name the secret store, never a value), audit logging;
   - observability: metrics, structured logs, tracing depth, alert thresholds and escalation,
     dashboards, correlation IDs;
   - logical components: service isolation, failure domains, blast radius, shared resources.

   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers construction/<unit>/nfr-design-questions.md`.
   It exits 1 while any answer is empty. Analyse every answer for vague responses ("mix of", "not sure",
   "depends", "standard"), contradictions between answers and missing detail the design needs. For each one, append a new `## Question N` to the same file (never rewrite an earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. Repeat until nothing is ambiguous. A blanket reply such as "go with the recommended" answers the current questions only.

4. Design the solution for each category the Unit needs. Name the concrete pattern, where it applies
   in the Unit, the NFR target it serves (`NFR-001.1`), and what it costs (latency, complexity, cost).
   Do not design a pattern that no target asks for; record it as an assumption instead, with its reason.

5. Summary confirmation (declared `summary_confirmation: required`). Present the design decisions per
   category and the components they touch. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=nfr-design unit=<unit>`.
   Follow `references/protocol/summary.md`. Do not write the artifacts before this confirmation.

6. Generate the artifacts in `construction/<unit>/nfr-design/`, each as its kind requires:
   - `performance-design.md` (`## Patterns`, `## Budgets`): caching, pooling, asynchronous work, and the
     latency and resource budgets per operation;
   - `security-design.md` (`## Authentication and Authorization`, `## Data Protection`, `## Input Validation`,
     `## Controls`): the authorization model, encryption at rest and in transit, input validation, audit
     logging and the secrets approach;
   - `scalability-design.md` (`## Scaling Architecture`, `## Partitioning`, `## Capacity Thresholds`);
   - `reliability-design.md` (`## Resilience Patterns`, `## Failover`, `## Backup`): circuit-breaker and retry
     settings, health checks, degradation behaviour and recovery objectives;
   - `observability-design.md` (`## Metrics`, `## Logging`, `## Tracing`, `## Alerting`, `## SLIs and SLOs`):
     what is measured, how logs are structured, how a request is traced end to end, and who is alerted at what threshold;
   - `logical-components.md` (`## Components`, `## Failure Domains`): the logical components of the Unit,
     their isolation, their failure domains and the shared resources. This is the component-level view that
     Infrastructure Design maps to hosting.

   Write `construction/<unit>/nfr-design/traceability.json`. `upstream_ids` lists every derived NFR ID of this
   Unit's NFR requirements (`NFR-001.1` and so on). Each row maps the ID to its design solution as `target`
   (`status` `OK`), to a reason (`N/A`), or to `GAP` until a solution exists. Close every `GAP` before the review.

   ```json
   {
     "stage": "nfr-design",
     "unit": "unit-001-ledger",
     "upstream_ids": ["NFR-001.1", "NFR-001.2"],
     "coverage": [
       { "id": "NFR-001.1", "status": "OK", "target": "read cache with a bounded connection pool" },
       { "id": "NFR-001.2", "status": "GAP" }
     ]
   }
   ```

   Check by hand that every `NFR-` ID in the design artifacts also appears in the traceability file.

7. Sensors: run the sensors under `## Sensors` and fix every finding.

8. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=nfr-design unit=<unit>` and set the Unit's mark
   to `[R]`. Run the review as a separate pass that reads the design artifacts, the NFR requirements, the
   traceability file and `references/agents/architecture-reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=nfr-design unit=<unit> verdict=READY` or
   `verdict=NOT-READY`. The review is adversarial (no `review_class` set). Stop after `reviewer_max_iterations: 2` revisions.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=nfr-design unit=<unit>` and set the
    Unit's mark to `[?]`, show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
    (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. On approval, record
    `GATE_APPROVED stage=nfr-design unit=<unit>`, set the mark to `[x]`, and record
    `STAGE_COMPLETED stage=nfr-design unit=<unit>`. On a request for changes, record
    `GATE_REJECTED stage=nfr-design unit=<unit>`, set the mark back to `[-]`, and revise under `references/protocol/governance.md`. After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] nfr-design` in `## Stage Progress` (or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage=nfr-design`.

## Artifacts

All paths are relative to the intent folder. `<unit>` is the Unit's directory name:

- `construction/<unit>/nfr-design/performance-design.md`
- `construction/<unit>/nfr-design/security-design.md`
- `construction/<unit>/nfr-design/scalability-design.md`
- `construction/<unit>/nfr-design/reliability-design.md`
- `construction/<unit>/nfr-design/observability-design.md`
- `construction/<unit>/nfr-design/logical-components.md`
- `construction/<unit>/nfr-design/traceability.json`
- `construction/<unit>/nfr-design-questions.md` (questions, answers, follow-ups, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the IDs, the coverage
statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/<unit>/nfr-design/<artifact>.md --sections <headings>`
  for each artifact the Unit owes, with the headings under `required_sections` in this file's frontmatter.
- The traceability file is checked by hand as Step 6 says: every derived NFR ID is covered or justified.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
NFR design for <unit> is ready for review.

- Design artifacts: construction/<unit>/nfr-design/
- Traceability: construction/<unit>/nfr-design/traceability.json (GAP rows: <count>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
