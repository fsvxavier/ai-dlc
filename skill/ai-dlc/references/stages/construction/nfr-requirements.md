---
slug: nfr-requirements
name: NFR Requirements
phase: construction
order: "3.2"
execution: CONDITIONAL
condition: Performance, security, scalability, reliability or observability requirements need setting for the Unit, or its tech stack needs choosing. Skip when the Unit has no NFR requirement and its tech stack is already fixed.
lead_agent: architect
support_agents:
  - devsecops
  - compliance
  - quality
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: security-requirements
reviewer_max_iterations: 2
for_each: unit
produces:
  - performance-requirements
  - security-requirements
  - scalability-requirements
  - reliability-requirements
  - observability-requirements
  - tech-stack-decisions
  - traceability
produces_kinds:
  performance-requirements: [service, ui]
  scalability-requirements: [service]
  reliability-requirements: [service]
  observability-requirements: [service]
consumes:
  - artifact: functional-spec
    required: true
  - artifact: rules
    required: true
  - artifact: requirements
    required: true
  - artifact: contract-summary
    required: false
  - artifact: technology-stack
    required: false
    conditional_on: brownfield
requires_stage:
  - units-generation
  - functional-design
sensors:
  - required-sections
  - claim-sources
scopes:
  - enterprise
  - feature
  - mvp
  - infra
  - security-patch
  - classic
  - workshop
required_sections:
  performance-requirements: [Targets, Constraints]
  security-requirements: [Authentication and Authorization, Data Protection, Compliance, Threats]
  scalability-requirements: [Load Projections, Scaling Triggers, Capacity]
  reliability-requirements: [Availability Targets, Fault Tolerance, Recovery]
  observability-requirements: [Monitoring, Logging, Tracing, Alerting, SLIs and SLOs]
  tech-stack-decisions: [Decisions, Rejected Alternatives]
inputs: functional design artifacts for the Unit (when produced), requirements.md, contract-summary.md (when produced), the code knowledge base for brownfield work
outputs: construction/<unit>/nfr-requirements/performance-requirements.md, security-requirements.md, scalability-requirements.md, reliability-requirements.md, observability-requirements.md, tech-stack-decisions.md and traceability.json (kinds apply as set in produces_kinds); construction/<unit>/nfr-requirements-questions.md
---

# NFR Requirements

Set the non-functional requirements of one Unit (performance, security, scalability,
reliability and observability) with measurable targets, and choose its tech stack.
Each target is a number a test or a monitor can check, or a stated constraint.

## When it runs

Conditional, per Unit. It runs when the Unit needs NFR targets or a tech-stack choice.
Otherwise skip it for that Unit: record
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=nfr-requirements unit=<unit> reason=<why>`
and set the Unit's mark to `[S]`. Security requirements and tech-stack decisions apply to
every kind of Unit. The other four artifacts follow `produces_kinds` in this file's frontmatter.

If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). Later stages only update their own mark.

## Inputs

- The Unit's functional design in `construction/<unit>/functional-design/`, when it exists.
- `inception/requirements-analysis/requirements.md`: the `NFR-` IDs of the inception stage.
- `inception/contract-design/contract-summary.md`, when it exists: SLAs, retry and timeout
  settings, and the integration mechanism at each boundary. These constrain this Unit's targets.
- Brownfield: the code knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`, including the
  technology stack the code already uses.

Incremental scopes (infra) skip functional design by design. Then derive the NFR context from
the requirements and the code knowledge base. Never invent the content of a missing input.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=nfr-requirements unit=<unit>`,
   and set `Active stage` to `nfr-requirements` and the Unit's mark to `[-]`. Read the inputs above.

2. Assess the Unit against each NFR category, and note for each whether it applies and why:
   - performance: response times, throughput, latency budget, resource use;
   - security: authentication, authorization, data protection, compliance, threats;
   - scalability: load, growth, scaling strategy;
   - reliability: availability, fault tolerance, recovery, data durability;
   - observability: monitoring, logging, tracing, alerting;
   - maintainability: code quality, documentation, testability, operability;
   - usability and accessibility, for a Unit with a user interface.

3. Write the questions to `construction/<unit>/nfr-requirements-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`: lettered options, `X) Other
   (please specify)` last, a `(Recommended)` marker on one option and a blank `[Answer]:`. Ask
   for a number, a unit and a measurement method for every target. Ask about: expected load and
   growth; response times and throughput; availability and recovery expectations; data protection,
   compliance and authentication; error handling and monitoring needs; tech-stack preferences,
   constraints and existing systems; maintainability and accessibility. Ask which hosting and
   runtime environment the Unit runs on. Never assume a cloud provider or a vendor product. When
   in doubt, ask. Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
   recorded it). Never record a HUMAN_TURN you did not receive.

4. Collect the answers with `python3 <skill>/scripts/aidlc.py answers construction/<unit>/nfr-requirements-questions.md`.
   It exits 1 while any answer is empty. Flag vague targets ("fast enough", "highly available",
   "secure", "standard", "typical", "depends"), contradictions between targets, and targets with
   no measurement. For each one, append a new `## Question N` (never rewrite an earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. Repeat until no target is vague or contradictory. A blanket reply such as "go with the recommended" answers the current questions only.

5. Summary confirmation (declared `summary_confirmation: required`). Present the confirmed targets
   and the tech stack you will record. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=nfr-requirements unit=<unit>`.
   Follow `references/protocol/summary.md`. Do not write the artifacts before this confirmation.

6. Generate the artifacts in `construction/<unit>/nfr-requirements/`, each applicable one as its
   kind requires:
   - `performance-requirements.md` (`## Targets`, `## Constraints`): response time, throughput,
     latency budget and resource limits;
   - `security-requirements.md` (`## Authentication and Authorization`, `## Data Protection`,
     `## Compliance`, `## Threats`);
   - `scalability-requirements.md` (`## Load Projections`, `## Scaling Triggers`, `## Capacity`);
   - `reliability-requirements.md` (`## Availability Targets`, `## Fault Tolerance`, `## Recovery`);
   - `observability-requirements.md` (`## Monitoring`, `## Logging`, `## Tracing`, `## Alerting`,
     `## SLIs and SLOs`);
   - `tech-stack-decisions.md` (`## Decisions`, `## Rejected Alternatives`): each choice of language,
     framework, data store, runtime and tooling, with its rationale. Choose from the stack the
     workspace already uses (brownfield: from the code), then from the person's answers.

   Every target paragraph carries exactly one source tag: `[source: <where the number came from>]`
   or `[assumption]`. No other tag is accepted. Every detailed requirement takes a derived ID:
   the inception `NFR-` ID it comes from, a dot and a sub-number, for example `NFR-001.1` and
   `NFR-001.2`. Carry the derived ID on every requirement row. If a tool the stack needs is not
   on the machine, record `not available`; never install anything.

7. Trace the Unit. Write `construction/<unit>/nfr-requirements/traceability.json`: `upstream_ids`
   lists every inception `NFR-` ID that `requirements.md` defines and that applies to this Unit (or,
   when user stories did not run, the NFR IDs on this Unit's story-map rows), each with a `GAP` row
   until covered. Target the derived IDs. An NFR that does not apply to this Unit is `N/A`, with the
   reason as its `target`. Close every `GAP` before the review.

   ```json
   {
     "stage": "nfr-requirements",
     "unit": "unit-001-ledger",
     "upstream_ids": ["NFR-001", "NFR-004"],
     "coverage": [
       { "id": "NFR-001", "status": "OK", "target": "NFR-001.1, NFR-001.2" },
       { "id": "NFR-004", "status": "N/A", "target": "no persistent data in this Unit" }
     ]
   }
   ```

8. Sensors: run the sensors under `## Sensors` and fix every finding.

9. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=nfr-requirements unit=<unit>` and set
   the Unit's mark to `[R]`. Run the review as a separate pass that reads the NFR artifacts, the
   traceability file and `references/agents/architecture-reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=nfr-requirements unit=<unit> verdict=READY`
   or `verdict=NOT-READY`. The review is adversarial (no `review_class` set). Stop after `reviewer_max_iterations: 2` revisions.

10. Learnings: follow `references/protocol/learnings.md` before the gate.

11. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=nfr-requirements unit=<unit>`
    and set the Unit's mark to `[?]`, show the completion message, and end your turn. When the person
    replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded
    it). Never record a HUMAN_TURN you did not receive. On approval, record
    `GATE_APPROVED stage=nfr-requirements unit=<unit>`, set the mark to `[x]`, and record
    `STAGE_COMPLETED stage=nfr-requirements unit=<unit>`. On a request for changes, record
    `GATE_REJECTED stage=nfr-requirements unit=<unit>`, set the mark back to `[-]`, and revise under `references/protocol/governance.md`. After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] nfr-requirements` in `## Stage Progress` (or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage=nfr-requirements`.

## Artifacts

All paths are relative to the intent folder. `<unit>` is the Unit's directory name:

- `construction/<unit>/nfr-requirements/performance-requirements.md`
- `construction/<unit>/nfr-requirements/security-requirements.md`
- `construction/<unit>/nfr-requirements/scalability-requirements.md`
- `construction/<unit>/nfr-requirements/reliability-requirements.md`
- `construction/<unit>/nfr-requirements/observability-requirements.md`
- `construction/<unit>/nfr-requirements/tech-stack-decisions.md`
- `construction/<unit>/nfr-requirements/traceability.json`
- `construction/<unit>/nfr-requirements-questions.md` (questions, answers, follow-ups, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the source tags,
the IDs, the coverage statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/<unit>/nfr-requirements/<artifact>.md --sections <headings>`
  for each artifact the Unit owes, with the headings under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor claim-sources construction/<unit>/nfr-requirements/performance-requirements.md --sections Targets`,
  and the same for `reliability-requirements.md` with `Availability Targets` and for
  `observability-requirements.md` with `SLIs and SLOs`: every paragraph of those sections carries a
  `[source: ...]` or `[assumption]` tag.
- The traceability file is checked by hand as Step 7 says.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 10, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
NFR requirements for <unit> are ready for review.

- Targets and constraints: construction/<unit>/nfr-requirements/
- Tech stack: construction/<unit>/nfr-requirements/tech-stack-decisions.md
- Traceability: construction/<unit>/nfr-requirements/traceability.json (GAP rows: <count>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
