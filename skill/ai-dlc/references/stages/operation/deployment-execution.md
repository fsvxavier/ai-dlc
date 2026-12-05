---
slug: deployment-execution
phase: operation
order: "4.3"
execution: CONDITIONAL
condition: Execute after deployment pipeline and environment are ready
lead_agent: pipeline-deploy
support_agents:
  - developer
mode: inline
summary_confirmation: required
produces:
  - deployment-log
  - smoke-test-results
  - health-check-report
  - deployment-execution-questions
consumes:
  - artifact: cd-config
    required: true
  - artifact: deployment-strategy
    required: true
  - artifact: environment-inventory
    required: true
  - artifact: build-test-results
    required: true
requires_stage:
  - deployment-pipeline
  - environment-provisioning
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - infra
  - bugfix
  - refactor
  - security-patch
  - workshop
  - express
required_sections:
  deployment-log: [Pre-Deployment Checks, Steps Executed, Outcome]
  smoke-test-results: [Checks, Results]
  health-check-report: [Checks, Results, Rollback Decision]
inputs: CD pipeline config and deployment strategy from deployment-pipeline, environment inventory from environment-provisioning, built artifacts and test results from Construction
outputs: operation/deployment-execution/deployment-log.md, smoke-test-results.md, health-check-report.md; operation/deployment-execution-questions.md
---

# Deployment Execution

Deploy the built artifacts through the pipeline to the target environments, run the smoke tests, check
health, and record what happened. This stage is the only Operation stage that deploys. It runs a deploy,
migration or smoke-test command only after the operation opt-in.

## When it runs

Conditional. It runs after the deployment pipeline and the environments are ready. The incremental scopes
(`bugfix`, `refactor`, `security-patch`) and `express` keep Build and Test but skip Environment Provisioning
by design. `infra` keeps both. Deployment Pipeline may report skipped when the workspace's existing pipeline is
already adequate. Then its `cd-config` and `deployment-strategy` artifacts are absent, which is expected.
Otherwise skip this stage with `python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=deployment-execution reason=<why>`,
and set the stage to `[S]`. On `express` greenfield, deploy only when the workspace files identify a real target.

**Operation opt-in.** A live target is an environment, a production system or its monitoring. This stage runs a
deploy, provision, apply, migration, load test or live query only when `aidlc-state.md` contains the line
`operation_opt_in: true`. Set the line to `true` only after the person answers A to the opt-in question (Step 2). The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, record `DECISION_RECORDED stage=deployment-execution question_kind=operation-opt-in decision=revoke`, and run no further live step.
Unless the line reads `true`, ask that question when this stage would act on a live target (unless an earlier Operation stage already recorded the decision, and keep that decision). While the line reads `false`,  this stage writes its plan and checklists only, and its completion message names each step that did not run.

## Inputs

- `operation/deployment-pipeline/cd-config.md` and `deployment-strategy.md`, when they exist. When the pipeline stage
  was skipped, inspect the real pipeline configuration in the workspace instead.
- `operation/deployment-pipeline/rollback-runbook.md`, when it exists.
- `operation/environment-provisioning/environment-inventory.md`, when it exists. When provisioning was skipped, take the
  target environments from the workspace configuration and the approved deployment-pipeline artifacts.
- `construction/build-and-test/test-results.md` and `build-and-test-summary.md`.

Identify the target environments from those files only. Never invent an environment inventory or a deployment path.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=deployment-execution`, set
   `Active stage` to `deployment-execution`, and mark the stage `[-]`. Read the inputs. Read the line
   `operation_opt_in` in `aidlc-state.md` and note whether it is `true`.

2. Write the questions to `operation/deployment-execution-questions.md`, one `## Question N` each, formatted as set out
   in `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker
   on one option and a blank `[Answer]:`. Ask whether every pre-deployment check passes, whether database migrations are
   required and have been tested, whether the services this one depends on are available and healthy, and what the
   deployment window is. When the opt-in question is due, add it as `## Question N: Operation opt-in` with these options:
   `A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)`,
   `B) No, documents and configuration only (Recommended)`, and `X) Other (please specify)`. Say in the question that only A sets
   the opt-in, and that any other answer leaves the line at `false`.
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
   recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/deployment-execution-questions.md`. It
   exits 1 while any answer is empty. For the opt-in question, after the answer:
   on A, record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=deployment-execution question_kind=operation-opt-in decision=yes`
   and set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`;
   on B, record the same event with `decision=no` and leave the line at `false`;
   on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question (a new `## Question N`). Record the clarified answer the same way as A or B.
   Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an earlier one).
   End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a
   HUMAN_TURN you did not receive. A blanket reply such as "go with the recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the pre-deployment checks, the migrations, the
   window, the target environments and whether the live steps will run. End your turn and wait. At the start of your next
   turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook
   already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the
   summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=deployment-execution`.

5. Confirm the target before any command that changes an environment. Only when `operation_opt_in: true` is set: if the
   deployment uses a platform CLI or SDK that holds credentials, check the identity from the shell this agent uses, with the credentials context and target the pipeline names. If the check fails (no credentials, an expired token, a missing credentials context), do not
   deploy. Ask one question that states the failure in the error's own words and the fix, then check again after the answer.
   Record only the last four characters of an account identifier, and the role or user name. If the CLI is not installed,
   record the check as `not available`. Never install it.

6. Deploy and verify. Only when `operation_opt_in: true` is set: deploy the built artifacts through the pipeline with the
   command the CD configuration records. Run the smoke checks that `operation/deployment-pipeline/deployment-strategy.md` names or the answers give, and record each result in `operation/deployment-execution/smoke-test-results.md`. Check health against the health gates
   in `deployment-strategy.md`. Migrate the database only when the answers say migrations are required and tested. If a deploy
   step fails, or a credential expires mid-deploy, stop, ask with the fix as in Step 5, check again, then carry on. Record each
   step's result. Without `operation_opt_in: true`, run no deploy, migration or smoke-test command. Each step in the log is marked
   `not run: operation opt-in not set`.

7. Write the artifacts:
   - `operation/deployment-execution/deployment-log.md`, with `## Pre-Deployment Checks`, `## Steps Executed` (in order, with the
     result of each) and `## Outcome` (deployed, failed, rolled back, or not run). When migrations ran, add a `## Migration Log`.
   - `operation/deployment-execution/smoke-test-results.md`, with `## Checks` and `## Results`.
   - `operation/deployment-execution/health-check-report.md`, with `## Checks`, `## Results` and `## Rollback Decision` (the
     health gate that was applied and whether the rollback runbook was used).
   Write no account identifier, credential or endpoint that carries a credential. Write no secret value.

8. Check the document sensors under `## Sensors` and fix every finding before the gate.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=deployment-execution` and set the stage to `[?]`,
    show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never
    record a HUMAN_TURN you did not receive. On approval, record `GATE_APPROVED stage=deployment-execution`, mark the stage `[x]`,
    and record `STAGE_COMPLETED stage=deployment-execution`. On a request for changes, record `GATE_REJECTED stage=deployment-execution`,
    set the stage back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/deployment-execution/deployment-log.md`
- `operation/deployment-execution/smoke-test-results.md`
- `operation/deployment-execution/health-check-report.md`
- `operation/deployment-execution-questions.md` (questions, answers, follow-ups, the opt-in decision, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the outcome words, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/deployment-execution/<artifact>.md --sections "<heading>" ...`
  for each of the three documents, with the headings under `required_sections` in this file's frontmatter.
- Each deployed environment matches a row of the environment inventory, and each smoke test names its check. Both are checked
  by hand. No sensor reads them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply `references/protocol/learnings.md`. Record a rule only when the
person confirms it.

## Completion message

```
Deployment execution is ready for review.

- Outcome: <deployed, failed, rolled back, or not run: operation opt-in not set>
- Smoke tests: <passed> passed, <failed> failed
- Health: <status against the health gates>
- Migrations: <ran, did not run, or not required>
- Reports: operation/deployment-execution/

Reply with one of:
- Request changes
- Approve and continue
```
