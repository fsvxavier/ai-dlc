---
slug: performance-validation
phase: operation
order: "4.6"
execution: CONDITIONAL
condition: Execute when NFR performance targets need validation under load
lead_agent: quality
support_agents: []
mode: inline
summary_confirmation: required
produces:
  - load-test-plan
  - load-test-results
  - nfr-validation-matrix
  - performance-validation-questions
consumes:
  - artifact: performance-requirements
    required: true
  - artifact: scalability-requirements
    required: true
  - artifact: performance-design
    required: true
  - artifact: scalability-design
    required: true
  - artifact: dashboards
    required: true
requires_stage:
  - nfr-requirements
  - nfr-design
  - observability-setup
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - workshop
required_sections:
  load-test-plan: [Scenarios, Targets, Environment]
  load-test-results: [Results, Bottlenecks, Capacity]
  nfr-validation-matrix: [NFR Validation]
inputs: performance and scalability requirements and design per Unit, the observability configuration, the deployed application and its environment from environment-provisioning or deployment-execution
outputs: operation/performance-validation/load-test-plan.md, load-test-results.md, nfr-validation-matrix.md; operation/performance-validation-questions.md
---

# Performance Validation and Load Testing

Check the performance and scalability targets under load: plan the load tests from the NFR targets, run
them against a production-like environment, and record each target's verdict. Load tests run against a live
target, so they run only after the operation opt-in.

## When it runs

Conditional. It runs when NFR performance targets need validation under load. Otherwise skip it with
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=performance-validation reason=<why>`, and set the stage to `[S]`.
If no deployed target exists, this stage reports skipped with that reason.

**Operation opt-in.** A live target is an environment, a production system or its monitoring. This stage runs a load
test, or queries live monitoring during one, only when `aidlc-state.md` contains the line `operation_opt_in: true`.
Set the line to `true` only after the person answers A to the opt-in question (Step 2). The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, record `DECISION_RECORDED stage=performance-validation question_kind=operation-opt-in decision=revoke`, and run no further live step. Unless the line reads `true`, ask that question when this stage would act on a live target (unless an earlier Operation stage already recorded the decision, and keep that decision). While the line reads `false`,  this stage writes the plan and the
matrix only, and its completion message names each step that did not run.

## Inputs

- `construction/<unit>/nfr-requirements/performance-requirements.md` and `scalability-requirements.md` for each Unit.
- `construction/<unit>/nfr-design/performance-design.md` and `scalability-design.md` for each Unit.
- `operation/observability-setup/dashboards.md` and `slo-config.md`.
- `operation/environment-provisioning/environment-inventory.md` or `operation/deployment-execution/deployment-log.md`, for the
  environment that the test may use.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=performance-validation`, set `Active stage` to
   `performance-validation`, and mark the stage `[-]`. Read the inputs. Read the line `operation_opt_in` in `aidlc-state.md` and
   note whether it is `true`. List every NFR ID in the performance and scalability requirements. Each one needs a row in the matrix.

2. Write the questions to `operation/performance-validation-questions.md`, one `## Question N` each, formatted as set out in
   `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker on one option
   and a blank `[Answer]:`. Ask about: the traffic patterns (steady state, peak, burst); the latency targets at the percentiles the
   requirements name; the throughput the system must sustain; the likely bottlenecks; and which environment the tests may use. When
   the opt-in question is due, add it as `## Question N: Operation opt-in` with these options:
   `A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)`,
   `B) No, documents and configuration only (Recommended)`, and `X) Other (please specify)`. Say in the question that only A sets the opt-in,
   and that any other answer leaves the line at `false`.
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never
   record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/performance-validation-questions.md`. It exits 1 while
   any answer is empty. For the opt-in question, after the answer:
   on A, record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=performance-validation question_kind=operation-opt-in decision=yes`
   and set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`;
   on B, record the same event with `decision=no` and leave the line at `false`;
   on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question (a new `## Question N`). Record the clarified answer the same way as A or B.
   Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an earlier one). End your turn and
   wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. A blanket reply such as "go with the
   recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the scenarios, the targets, the environment and whether the
   load tests will run. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you
   did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=performance-validation`.

5. Write `operation/performance-validation/load-test-plan.md`, with `## Scenarios` (one per traffic pattern: steady, peak and burst,
   with the ramp, the duration and the stop conditions), `## Targets` (each NFR ID with its latency percentile, throughput or
   scalability target) and `## Environment` (the environment, its data and what must not be touched). Use a load generator the team
   already uses, or one the person names. Never install one.

6. Run the load tests. Only when `operation_opt_in: true` is set: run each scenario in the plan against the environment named in
   `## Environment`, watch the dashboards, and stop a scenario at its stop condition. Record each run's start, end, outcome and
   the evidence it produced. Without `operation_opt_in: true`, run no load test and send no load to any target. Each scenario in
   the results reads `not run: operation opt-in not set`.

7. Write `operation/performance-validation/load-test-results.md`, with `## Results` (latency at each percentile, throughput, error
   rate, per scenario), `## Bottlenecks` (each one with the evidence and the likely cause) and `## Capacity` (the observed headroom and the
   recommendations for scaling). Use the dashboard evidence where the run produced it.

8. Write `operation/performance-validation/nfr-validation-matrix.md`, with `## NFR Validation`: a table with the columns `NFR ID`,
   `Target`, `Expected`, `Actual`, `Evidence` and `Verdict`. Every NFR ID from Step 1 has one row. Each row's verdict is `Met`,
   `Not Met` or `Unverified`. A target that was not measured is `Unverified`, never `Met`.

9. Check the document sensors under `## Sensors` and fix every finding before the gate.

10. Learnings: follow `references/protocol/learnings.md` before the gate.

11. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=performance-validation` and set the stage to `[?]`, show the
    completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
    you did not receive. On approval, record `GATE_APPROVED stage=performance-validation`, mark the stage `[x]`, and record
    `STAGE_COMPLETED stage=performance-validation`. On a request for changes, record `GATE_REJECTED stage=performance-validation`, set the
    stage back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/performance-validation/load-test-plan.md`
- `operation/performance-validation/load-test-results.md`
- `operation/performance-validation/nfr-validation-matrix.md`
- `operation/performance-validation-questions.md` (questions, answers, follow-ups, the opt-in decision, the summary decision)

Write no secret value, no account identifier and no endpoint that carries a credential into any file.

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the verdicts (`Met`, `Not Met`, `Unverified`), the NFR IDs,
the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/performance-validation/<artifact>.md --sections "<heading>" ...`
  for each of the three documents, with the headings under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage operation/performance-validation/nfr-validation-matrix.md --upstream construction/<unit>/nfr-requirements/performance-requirements.md construction/<unit>/nfr-requirements/scalability-requirements.md`
  with both files of each Unit that has them listed after a single `--upstream` (the flag keeps only its last occurrence). Every NFR ID they define must be cited in the matrix.
- No row has a `Pending` verdict. This is checked by hand.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 10, apply `references/protocol/learnings.md`. Record a rule only when the person
confirms it.

## Completion message

```
Performance validation is ready for review.

- Load tests: <run, or not run: operation opt-in not set>; scenarios: <count>
- Verdicts: <Met count> met, <Not Met count> not met, <Unverified count> unverified
- Bottlenecks: <count>, in operation/performance-validation/load-test-results.md
- Reports: operation/performance-validation/

Reply with one of:
- Request changes
- Approve and continue
```
