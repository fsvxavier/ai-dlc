---
slug: observability-setup
phase: operation
order: "4.4"
execution: CONDITIONAL
condition: Execute when monitoring, dashboards, alarms, or tracing need configuration
lead_agent: operations
support_agents: []
mode: inline
summary_confirmation: required
produces:
  - dashboards
  - alarms
  - slo-config
  - log-queries
  - tracing-config
  - anomaly-config
  - observability-setup-questions
consumes:
  - artifact: performance-design
    required: true
  - artifact: security-design
    required: true
  - artifact: reliability-design
    required: true
  - artifact: monitoring-design
    required: true
  - artifact: infrastructure-specification
    required: true
requires_stage:
  - nfr-design
  - infrastructure-design
  - deployment-execution
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - infra
  - workshop
  - express
required_sections:
  dashboards: [Panels, Golden Signals]
  alarms: [Alarm Definitions, Routing, Escalation]
  slo-config: [SLOs, Error Budgets]
  log-queries: [Queries, Retention]
  tracing-config: [Instrumentation, Sampling]
  anomaly-config: [Detectors, Thresholds]
inputs: NFR design per Unit from nfr-design, infrastructure design per Unit from infrastructure-design, the deployed application and the deployment execution log
outputs: operation/observability-setup/dashboards.md, alarms.md, slo-config.md, log-queries.md, tracing-config.md, anomaly-config.md; operation/observability-setup-questions.md
---

# Observability Setup

Define the monitoring of the deployed application: dashboards, alarms, service level objectives, log
queries, tracing and anomaly detection. This stage writes configuration and documents. It applies the
configuration to a live platform only after the operation opt-in.

## When it runs

Conditional. It runs when monitoring, dashboards, alarms or tracing need configuration. Otherwise skip it with
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=observability-setup reason=<why>`, and set the stage to `[S]`.
If no deployed target exists, this stage reports skipped with that reason.

**Operation opt-in.** A live target is an environment, a production system or its monitoring. This stage applies
configuration to a live platform, or queries live monitoring data, only when `aidlc-state.md` contains the line
`operation_opt_in: true`. Set the line to `true` only after the person answers A to the opt-in question (Step 2). The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, record `DECISION_RECORDED stage=observability-setup question_kind=operation-opt-in decision=revoke`, and run no further live step.
Unless the line reads `true`, ask that question when this stage would act on a live target (unless an earlier Operation stage already recorded the decision, and keep that decision). While the line reads `false`,  this stage writes the configuration files and documents only, and its completion message names each step that did not run.

## Inputs

- `construction/<unit>/nfr-design/observability-design.md`, `performance-design.md`, `security-design.md` and
  `reliability-design.md` for each Unit, when they exist.
- `construction/<unit>/infrastructure-design/monitoring-design.md` and `infrastructure-specification.md` for each Unit.
- `construction/<unit>/nfr-requirements/observability-requirements.md` for each Unit, when it exists.
- `operation/deployment-execution/deployment-log.md`, when it exists.

`express` skips NFR Design and Infrastructure Design by design. When those artifacts are absent, derive the minimum
observable surface from the approved requirements, the application's workspace configuration, the build and test
results and the deployment evidence. Ask for any SLO, signal, retention or escalation decision that those sources do not
settle. Never invent a missing design artifact. Identify the monitoring backend (metrics, logs, tracing and alerting)
from the repository's files and from `inception/practices-discovery/team-practices.md`, and ask when they do not show it.
Name a tool only generically (metrics backend, log store, tracing backend, alert router), as the person or the repository names it.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=observability-setup`, set `Active stage` to
   `observability-setup`, and mark the stage `[-]`. Read the inputs. Read the line `operation_opt_in` in `aidlc-state.md`
   and note whether it is `true`.

2. Write the questions to `operation/observability-setup-questions.md`, one `## Question N` each, formatted as set out in
   `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker on one
   option and a blank `[Answer]:`. Ask about: the golden signals to track (latency, traffic, errors, saturation); the SLOs and
   SLIs; the dashboard layouts the team needs; the log retention and aggregation rules; the tracing instrumentation; and the
   alert routing and escalation paths. When the opt-in question is due, add it as `## Question N: Operation opt-in` with these
   options: `A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)`,
   `B) No, documents and configuration only (Recommended)`, and `X) Other (please specify)`. Say in the question that
   only A sets the opt-in, and that any other answer leaves the line at `false`.
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it).
   Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/observability-setup-questions.md`. It exits 1
   while any answer is empty. For the opt-in question, after the answer:
   on A, record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=observability-setup question_kind=operation-opt-in decision=yes`
   and set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`;
   on B, record the same event with `decision=no` and leave the line at `false`;
   on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question (a new `## Question N`). Record the clarified answer the same way as A or B.
   Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an earlier one). End your turn
   and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. A blanket reply such as "go with the
   recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the golden signals, the SLOs, the alarm routing and
   whether the configuration will be applied. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=observability-setup`.

5. Write the configuration and the documents, in `operation/observability-setup/`:
   - `dashboards.md`, with `## Panels` (each panel: its name, the signal, the query, its unit and its type) and `## Golden Signals`.
   - `alarms.md`, with `## Alarm Definitions` (name, condition, severity), `## Routing` (the target group, never a person's contact
     details) and `## Escalation` (the steps and the time limits).
   - `slo-config.md`, with `## SLOs` (each SLO and its SLI, target and window, citing the NFR ID it serves) and `## Error Budgets`.
   - `log-queries.md`, with `## Queries` (purpose and query text in the backend's own query language) and `## Retention`.
   - `tracing-config.md`, with `## Instrumentation` (the points that must emit spans) and `## Sampling`.
   - `anomaly-config.md`, with `## Detectors` and `## Thresholds`.
   Where the repository keeps monitoring as code, write the same configuration as files in the workspace, never under `aidlc/`.
   Write no secret value, no account identifier and no endpoint that carries a credential.

6. Apply the configuration. Only when `operation_opt_in: true` is set: apply the monitoring configuration to the platform with the
   command the workspace records, then query the platform to confirm each dashboard and alarm exists. Record each result in
   `observability-setup/` as `applied` or `failed`. Without `operation_opt_in: true`, apply nothing and query nothing. Each file's
   status line reads `not applied: operation opt-in not set`.

7. Check the document sensors under `## Sensors` and fix every finding before the gate.

8. Learnings: follow `references/protocol/learnings.md` before the gate.

9. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=observability-setup` and set the stage to `[?]`, show the
   completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. On approval, record `GATE_APPROVED stage=observability-setup`, mark the stage `[x]`, and record
   `STAGE_COMPLETED stage=observability-setup`. On a request for changes, record `GATE_REJECTED stage=observability-setup`, set the stage
   back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/observability-setup/dashboards.md`, `alarms.md`, `slo-config.md`, `log-queries.md`, `tracing-config.md`, `anomaly-config.md`
- `operation/observability-setup-questions.md` (questions, answers, follow-ups, the opt-in decision, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the status words, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/observability-setup/<artifact>.md --sections "<heading>" ...`
  for each of the six documents, with the headings under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage operation/observability-setup/slo-config.md --upstream construction/<unit>/nfr-requirements/observability-requirements.md`
  with each Unit's file that exists listed after a single `--upstream` (the flag keeps only its last occurrence). Every observability NFR ID must be cited by an SLO or a note on the SLO.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 8, apply `references/protocol/learnings.md`. Record a rule only when the
person confirms it.

## Completion message

```
Observability configuration is ready for review.

- Dashboards, alarms and SLOs: operation/observability-setup/
- Applied: <count> files applied, or not applied: operation opt-in not set
- Sensors: <pass or the findings fixed>

Reply with one of:
- Request changes
- Approve and continue
```
