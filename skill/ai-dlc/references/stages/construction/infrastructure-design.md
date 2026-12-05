---
slug: infrastructure-design
name: Infrastructure Design
phase: construction
order: "3.4"
execution: CONDITIONAL
condition: Infrastructure services need mapping, a deployment architecture is required, or the Unit needs hosting resources. Skip when the Unit changes no infrastructure and the infrastructure it runs on is already defined.
lead_agent: platform-engineer
support_agents:
  - devsecops
  - compliance
mode: inline
summary_confirmation: required
reviewer: architecture-reviewer
review_artifact: cicd-pipeline
reviewer_max_iterations: 2
for_each: unit
produces:
  - infrastructure-specification
  - monitoring-design
  - cicd-pipeline
  - traceability
produces_kinds:
  infrastructure-specification: [service, ui, packaging]
  monitoring-design: [service, ui, packaging]
  cicd-pipeline: [service, ui, packaging, library]
  traceability: [service, ui, packaging, library]
consumes:
  - artifact: performance-design
    required: true
  - artifact: security-design
    required: true
  - artifact: scalability-design
    required: true
  - artifact: reliability-design
    required: true
  - artifact: observability-design
    required: true
  - artifact: logical-components
    required: true
  - artifact: components
    required: true
  - artifact: functional-spec
    required: true
  - artifact: contract-summary
    required: false
requires_stage:
  - units-generation
  - nfr-design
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
  infrastructure-specification: [Deployment, Infrastructure Services]
  monitoring-design: [Metrics and KPIs, Alerts, SLIs and SLOs]
  cicd-pipeline: [Build Stages, Deployment Strategy, Rollback]
inputs: the Unit's NFR design artifacts, components.md (when produced), functional-spec.md, contract-summary.md (when produced), the repository's existing deployment and infrastructure files
outputs: construction/<unit>/infrastructure-design/infrastructure-specification.md, monitoring-design.md, cicd-pipeline.md and traceability.json (kinds apply as set in produces_kinds); construction/<unit>/infrastructure-design-questions.md
---

# Infrastructure Design

Map the Unit's design onto the infrastructure it will run on: the deployment architecture,
the infrastructure services, the monitoring and the delivery pipeline. The design says what
infrastructure is needed and why. It contains no infrastructure-as-code. Code generation
writes that, and it runs only when the person approves the plan.

## When it runs

Conditional, per Unit. It runs when the Unit needs infrastructure mapped, a deployment
architecture, or hosting resources. Otherwise skip it for that Unit:
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=infrastructure-design unit=<unit> reason=<why>`,
and set the Unit's mark to `[S]`. The Unit's kind decides which artifacts it owes, using `produces_kinds` in this file's frontmatter.

If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). Later stages only update their own mark.

## Inputs

- `construction/<unit>/nfr-design/`: the NFR design artifacts, including `logical-components.md`.
- `construction/<unit>/functional-design/`, when it exists.
- `inception/domain-design/components.md`, when it exists.
- `inception/contract-design/contract-summary.md`, when it exists: the integration mechanism at each
  boundary (synchronous calls, events, shared storage). It shapes networking, messaging and shared resources.
- `inception/practices-discovery/team-practices.md`, when it exists: its `## Deployment` section.
- The repository's existing deployment and infrastructure files, when there are any. Brownfield: the code
  knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`.

Incremental scopes (infra) skip the domain and functional design by design. Then derive the component
topology from the NFR requirements and, on brownfield, the code knowledge base. Never invent the content of a missing input.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=infrastructure-design unit=<unit>`,
   and set `Active stage` to `infrastructure-design` and the Unit's mark to `[-]`. Read the inputs above.

2. Identify the platform before you design anything. Look in the repository for existing deployment and
   infrastructure files and in `team-practices.md` for a deployment statement. Then ask the person which
   hosting platform the Unit runs on: a managed cloud provider, a container platform, the person's own
   data centre, on-premise, or a mix. Never assume a cloud provider, and never name a product the person
   has not named. The examples in this file are generic: a managed relational database, an in-memory
   cache, a message queue, a load balancer.

3. Write the questions to `construction/<unit>/infrastructure-design-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`: lettered options, `X) Other (please
   specify)` last, a `(Recommended)` marker on one option and a blank `[Answer]:`. Ask about the platform
   (step 2) and then about:
   - deployment strategy: containers, serverless, virtual machines, hybrid, single or multiple regions;
   - sizing, topology and storage for compute, data and networking;
   - messaging and asynchronous work;
   - monitoring: metrics, logs, tracing, alert thresholds and who receives them;
   - delivery: build, test, deploy and rollback steps, and the environments to promote through;
   - secrets: which secret store and rotation policy (name the store, never a value);
   - scaling policy and cost limits;
   - shared resources with other Units.

   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.

4. Collect the answers with `python3 <skill>/scripts/aidlc.py answers construction/<unit>/infrastructure-design-questions.md`.
   It exits 1 while any answer is empty. Flag vague answers ("cloud-based", "auto-scale", "standard
   monitoring", "depends"), contradictions and missing sizing. For each one, append a new `## Question N` to the same file (never rewrite an earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. Repeat until nothing is ambiguous. A blanket reply such as "go with the recommended" answers the current questions only.

5. Summary confirmation (declared `summary_confirmation: required`). Present the platform, the deployment
   strategy, the services and the delivery approach. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=infrastructure-design unit=<unit>`.
   Follow `references/protocol/summary.md`. Do not write the artifacts before this confirmation.

6. Generate the artifacts in `construction/<unit>/infrastructure-design/`. Keep them tabular: data goes in
   tables, and prose is for rationale only.
   - `infrastructure-specification.md`:
     - `## Deployment`, a table `| Facet | Choice | Rationale |` covering the compute model, the networking
       topology (ingress, egress, network segmentation), storage, the environments, the infrastructure-as-code
       approach (the tool the project already uses, or the one the person chose), and resource sizing;
     - `## Infrastructure Services`, a table `| Service | Role | Configuration | Notes |` where role is database,
       cache, queue, search, content delivery, DNS or load balancer;
     - `## Shared Infrastructure`, only when several Units share resources: `| Shared Resource | Owner Unit | Consumer Units | Access Boundary |`.
   - `monitoring-design.md`, the platform monitoring that implements the observability design:
     `## Metrics and KPIs` (`| Metric | Source | Threshold | Why it matters |`), `## Alerts`
     (`| Alert | Condition | Severity | Routes to |`), `## SLIs and SLOs` (`| SLI | SLO target | Measurement window |`),
     and a short `## Logs and Tracing` section with the dashboards.
   - `cicd-pipeline.md`: `## Build Stages` (an ordered list), `## Deployment Strategy` (blue-green, canary or
     rolling, with the reason), `## Rollback` (the steps and the trigger), and the environment promotion and
     the secrets handling in the pipeline. Write no secret value and no account, subscription or project
     identifier in any artifact.

   Write `construction/<unit>/infrastructure-design/traceability.json`. `upstream_ids` lists every derived NFR ID
   of this Unit's NFR design (`NFR-001.1` and so on) that needs infrastructure. Each row maps the ID to the
   concrete resource or configuration as `target` (`OK`); an ID that needs no infrastructure is `N/A` with the
   reason; `GAP` stays until closed. Close every `GAP` before the review.

   ```json
   {
     "stage": "infrastructure-design",
     "unit": "unit-001-ledger",
     "upstream_ids": ["NFR-001.1", "NFR-003.1"],
     "coverage": [
       { "id": "NFR-001.1", "status": "OK", "target": "read cache service, two nodes" },
       { "id": "NFR-003.1", "status": "GAP" }
     ]
   }
   ```

7. Sensors: run the sensors under `## Sensors` and fix every finding.

8. Reviewer: follow `references/protocol/reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=infrastructure-design unit=<unit>` and set the
   Unit's mark to `[R]`. Run the review as a separate pass that reads the three infrastructure artifacts, the
   NFR design, the traceability file and `references/agents/architecture-reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=infrastructure-design unit=<unit> verdict=READY`
   or `verdict=NOT-READY`. The review is adversarial (no `review_class` set). Stop after `reviewer_max_iterations: 2` revisions.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=infrastructure-design unit=<unit>` and set
    the Unit's mark to `[?]`, show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
    (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. On approval, record
    `GATE_APPROVED stage=infrastructure-design unit=<unit>`, set the mark to `[x]`, and record
    `STAGE_COMPLETED stage=infrastructure-design unit=<unit>`. On a request for changes, record
    `GATE_REJECTED stage=infrastructure-design unit=<unit>`, set the mark back to `[-]`, and revise under `references/protocol/governance.md`. After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] infrastructure-design` in `## Stage Progress` (or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage=infrastructure-design`.

## Artifacts

All paths are relative to the intent folder. `<unit>` is the Unit's directory name:

- `construction/<unit>/infrastructure-design/infrastructure-specification.md`
- `construction/<unit>/infrastructure-design/monitoring-design.md`
- `construction/<unit>/infrastructure-design/cicd-pipeline.md`
- `construction/<unit>/infrastructure-design/traceability.json`
- `construction/<unit>/infrastructure-design-questions.md` (questions, answers, follow-ups, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the IDs, the coverage
statuses and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/<unit>/infrastructure-design/<artifact>.md --sections <headings>`
  for each artifact the Unit owes, with the headings under `required_sections` in this file's frontmatter.
- The traceability file is checked by hand as Step 6 says: every NFR ID that needs infrastructure is covered or justified.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Infrastructure design for <unit> is ready for review.

- Platform: <the platform the person named>
- Specification and monitoring: construction/<unit>/infrastructure-design/
- Traceability: construction/<unit>/infrastructure-design/traceability.json (GAP rows: <count>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
