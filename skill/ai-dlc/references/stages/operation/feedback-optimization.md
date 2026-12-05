---
slug: feedback-optimization
name: Feedback & Optimization
phase: operation
order: "4.7"
execution: CONDITIONAL
condition: Execute when ongoing operational monitoring and optimization are needed
lead_agent: operations
support_agents:
  - platform-engineer
mode: inline
summary_confirmation: required
produces:
  - slo-report
  - cost-analysis
  - drift-report
  - feedback-loop
  - feedback-optimization-questions
consumes:
  - artifact: dashboards
    required: true
  - artifact: alarms
    required: true
  - artifact: slo-config
    required: true
  - artifact: deployment-log
    required: true
  - artifact: load-test-results
    required: false
  - artifact: incident-plan
    required: false
requires_stage:
  - observability-setup
  - deployment-execution
  - incident-response
  - performance-validation
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - workshop
required_sections:
  slo-report: [SLO Compliance, Error Budget]
  cost-analysis: [Findings, Recommendations]
  drift-report: [Drift Findings]
  feedback-loop: [Insights, Proposals for the Next Cycle]
inputs: all Operation artifacts so far, production monitoring data the person provides or the platform exposes, the infrastructure specification per Unit for drift comparison
outputs: operation/feedback-optimization/slo-report.md, cost-analysis.md, drift-report.md, feedback-loop.md; operation/feedback-optimization-questions.md
---

# Continuous Feedback and Optimization

Measure the running system against its objectives, find cost savings, drift and operational toil, and turn
what is learned into proposals for the next Ideation cycle. This stage reads live data only after the
operation opt-in. While it reads `false`, it works from the records and the exports the person provides.

## When it runs

Conditional. It runs when ongoing operational monitoring and optimization are needed. Otherwise skip it with
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=feedback-optimization reason=<why>`, and set the stage to `[S]`.

**Operation opt-in.** A live target is an environment, a production system or its monitoring. This stage queries live
monitoring, billing or configuration data, or runs a drift check against a live environment, only when `aidlc-state.md`
contains the line `operation_opt_in: true`. Set the line to `true` only after the person answers A to the opt-in question (Step 2). The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, record `DECISION_RECORDED stage=feedback-optimization question_kind=operation-opt-in decision=revoke`, and run no further live step. Unless the line reads `true`, ask that question when this stage would act on a live target (unless an earlier Operation stage already recorded the decision, and keep that decision). While the line reads `false`, 
this stage uses only the workspace's records and the exports the person gives, and its completion message names each
check that did not run.

## Inputs

- `operation/observability-setup/dashboards.md`, `alarms.md` and `slo-config.md`.
- `operation/performance-validation/load-test-results.md`, when it exists.
- `operation/deployment-execution/deployment-log.md`.
- `operation/incident-response/incident-plan.md`, when it exists.
- `construction/<unit>/infrastructure-design/infrastructure-specification.md` for each Unit, for the drift comparison.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=feedback-optimization`, set `Active stage` to
   `feedback-optimization`, and mark the stage `[-]`. Read the inputs. Read the line `operation_opt_in` in `aidlc-state.md` and note
   whether it is `true`.

2. Write the questions to `operation/feedback-optimization-questions.md`, one `## Question N` each, formatted as set out in
   `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker on one option and
   a blank `[Answer]:`. Ask about: whether the SLOs are met and how fast the error budget burns; the cost optimisation opportunities the
   person sees; whether the configuration or the infrastructure has drifted from the specification; which user behaviour suggests a new
   feature or a new issue; and which operational toil should be automated. When the opt-in question is due, add it as
   `## Question N: Operation opt-in` with these options: `A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)`,
   `B) No, documents and configuration only (Recommended)`, and `X) Other (please specify)`. Say in the question that only A
   sets the opt-in, and that any other answer leaves the line at `false`.
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a
   HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/feedback-optimization-questions.md`. It exits 1 while any
   answer is empty. For the opt-in question, after the answer:
   on A, record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=feedback-optimization question_kind=operation-opt-in decision=yes`
   and set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`;
   on B, record the same event with `decision=no` and leave the line at `false`;
   on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question (a new `## Question N`). Record the clarified answer the same way as A or B.
   Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an earlier one). End your turn and wait.
   At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this
   if a hook already recorded it). Never record a HUMAN_TURN you did not receive. A blanket reply such as "go with the recommended" answers
   the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the objectives and their status, the cost and drift checks,
   the proposals, and which checks will read live data. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=feedback-optimization`.

5. Read the live data. Only when `operation_opt_in: true` is set: query the monitoring data the SLOs and alarms use, read the platform's
   cost report for the period, and compare the live configuration with the infrastructure specification. Use the platform's own
   recommendations and reports when the person names them. Record each source and its period. Without `operation_opt_in: true`, read
   no live data. Use the exports the person gave, and mark each check that needs live data `not run: operation opt-in not set`.

6. Write the artifacts, in `operation/feedback-optimization/`:
   - `slo-report.md`, with `## SLO Compliance` (each SLO, its target, the measured value and the verdict) and `## Error Budget` (the
     remaining budget and the burn rate).
   - `cost-analysis.md`, with `## Findings` (each cost driver and its evidence) and `## Recommendations` (each with its estimated effect and risk).
   - `drift-report.md`, with `## Drift Findings` (each difference between the specification and the live state, or `not checked`).
   - `feedback-loop.md`, with `## Insights` (what the evidence shows) and `## Proposals for the Next Cycle` (each proposal, the evidence
     behind it, and the intent context an Ideation cycle needs). The person decides whether to start that cycle.
   Write no secret value, no account identifier and no endpoint that carries a credential.

7. Phase close. This stage writes no phase check. The phase boundary for Operation belongs to the conductor, which decides after this
   gate what the phase close requires. Do not write `verification/phase-check-operation.md` here.

8. Check the document sensors under `## Sensors` and fix every finding before the gate.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=feedback-optimization` and set the stage to `[?]`, show the
    completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you
    did not receive. On approval, record `GATE_APPROVED stage=feedback-optimization`, mark the stage `[x]`, and record
    `STAGE_COMPLETED stage=feedback-optimization`. Recording the intent as complete belongs to the conductor. On a request for changes,
    record `GATE_REJECTED stage=feedback-optimization`, set the stage back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/feedback-optimization/slo-report.md`
- `operation/feedback-optimization/cost-analysis.md`
- `operation/feedback-optimization/drift-report.md`
- `operation/feedback-optimization/feedback-loop.md`
- `operation/feedback-optimization-questions.md` (questions, answers, follow-ups, the opt-in decision, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/feedback-optimization/<artifact>.md --sections "<heading>" ...`
  for each of the four documents, with the headings under `required_sections` in this file's frontmatter.
- Each SLO in the report appears in `slo-config.md`, and each drift finding names the specification section it compares. Both are
  checked by hand. No sensor reads them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply `references/protocol/learnings.md`. Record a rule only when the person
confirms it.

## Completion message

```
Feedback and optimization results are ready for review.

- SLOs: <met count> met, <missed count> missed; error budget: <remaining>
- Cost: <count> recommendations
- Drift: <count> findings, or not checked: operation opt-in not set
- Proposals for the next cycle: operation/feedback-optimization/feedback-loop.md

Reply with one of:
- Request changes
- Approve and continue (this completes the intent; the proposals can start a new Ideation cycle)
```
