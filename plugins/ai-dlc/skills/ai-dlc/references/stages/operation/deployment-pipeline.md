---
slug: deployment-pipeline
phase: operation
order: "4.1"
execution: CONDITIONAL
condition: Execute when CD pipeline needs creation or significant modification
lead_agent: pipeline-deploy
support_agents: []
mode: inline
summary_confirmation: required
produces:
  - cd-config
  - deployment-strategy
  - rollback-runbook
  - deployment-pipeline-questions
consumes:
  - artifact: ci-config
    required: true
  - artifact: quality-gates
    required: true
  - artifact: infrastructure-specification
    required: true
  - artifact: cicd-pipeline
    required: true
requires_stage:
  - ci-pipeline
  - infrastructure-design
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
  cd-config: [Pipeline Stages, Triggers, Promotion Gates]
  deployment-strategy: [Strategy, Rollout Steps, Health Gates]
  rollback-runbook: [Trigger Conditions, Rollback Steps, Verification]
inputs: CI pipeline config from ci-pipeline, infrastructure design per Unit from infrastructure-design, the repository's existing pipeline files, team-practices.md (Deployment)
outputs: operation/deployment-pipeline/cd-config.md, deployment-strategy.md, rollback-runbook.md; the pipeline definition file in the workspace root; operation/deployment-pipeline-questions.md
---

# Deployment Pipeline

Define how a change moves from the CI pipeline to the target environments: the CD pipeline, the
deployment strategy and the rollback runbook. This stage writes configuration and documents. It runs
no deploy command.

## When it runs

Conditional. It runs when the intent needs a CD pipeline created or significantly changed. Skip it when
the repository already has a pipeline that deploys to the target adequately:
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=deployment-pipeline reason=<why>`, and set the
stage to `[S]`. The incremental scopes (`bugfix`, `refactor`, `security-patch`) and `express` skip CI Pipeline
and Infrastructure Design by design. On those scopes, inspect the workspace's existing pipeline and
infrastructure files and use them. On `express` with no deployable target in the workspace, skip this
stage with that reason.

Operation opt-in does not gate this stage's writing. Running a pipeline is the work of Deployment
Execution, which asks for the opt-in.

## Inputs

- `construction/ci-pipeline/ci-config.md` and `quality-gates.md`, when they exist.
- `construction/<unit>/infrastructure-design/infrastructure-specification.md` and `cicd-pipeline.md` for each Unit.
- `construction/<unit>/nfr-design/` (the deployment-related NFR design), when it exists.
- The repository's existing pipeline and deployment files, and the code knowledge base for brownfield work.
- `inception/practices-discovery/team-practices.md`, its `## Deployment` section, when it exists.

Use only the evidence that exists. Never invent a missing CI or infrastructure artifact. Identify the
deployment platform from the repository's own files and from `## Deployment`. When the files do not show
it, ask in Step 2. Name a platform only as the person or the repository names it.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=deployment-pipeline`, set
   `Active stage` to `deployment-pipeline`, and mark the stage `[-]`. Read the inputs above.

2. Write the questions to `operation/deployment-pipeline-questions.md`, one `## Question N` each, formatted as set
   out in `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)`
   marker on one option and a blank `[Answer]:`. Ask about: the deployment strategy (rolling, blue/green or canary);
   the environment promotion gates (development, staging, production); the approvals that production needs; the
   rollback procedure; the deploy command or commands the pipeline runs; and the feature flag mechanism (a flag service the team already runs, or configuration files).
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook
   already recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/deployment-pipeline-questions.md`. It
   exits 1 while any answer is empty. Check the answers against the repository. Flag vague answers and contradictions.
   For each one, append a new `## Question N` (never rewrite an earlier one). End your turn and wait. At the start of
   your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip
   this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. A blanket reply such as "go with
   the recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the strategy, the promotion gates, the
   approvals, the rollback procedure and the pipeline's stages. End your turn and wait. At the start of your next turn,
   write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook
   already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and
   present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=deployment-pipeline`. Do not generate
   the configuration before this confirmation.

5. Generate the artifacts:
   - `operation/deployment-pipeline/cd-config.md`, with `## Pipeline Stages` (in order), `## Triggers`, and
     `## Promotion Gates` (the environment promotion matrix: each promotion, the gate that must pass and who approves it).
   - `operation/deployment-pipeline/deployment-strategy.md`, with `## Strategy`, `## Rollout Steps`, `## Health Gates`
     and `## Feature Flags`.
   - `operation/deployment-pipeline/rollback-runbook.md`, with `## Trigger Conditions`, `## Rollback Steps` and `## Verification`.
   - The pipeline definition file itself is application configuration. Write it in the workspace root, where the
     repository's CI/CD tool expects it, never under `aidlc/`. The agent does not commit, push or trigger the pipeline; Deployment Execution does that under the operation opt-in. Every command in it is one recorded in `aidlc-state.md`, one in the verification command of `inception/delivery-planning/bolt-plan.md`, or one the person gave in the answers. It reads each secret from the secret store by name. Never write
     a secret value, an account identifier or an endpoint that carries credentials into any file.

6. Check the document sensors under `## Sensors` and fix every finding before the gate.

7. Learnings: follow `references/protocol/learnings.md` before the gate.

8. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=deployment-pipeline` and set the stage to
   `[?]`, show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
   recorded it). Never record a HUMAN_TURN you did not receive. On approval, record
   `GATE_APPROVED stage=deployment-pipeline`, mark the stage `[x]`, and record `STAGE_COMPLETED stage=deployment-pipeline`.
   On a request for changes, record `GATE_REJECTED stage=deployment-pipeline`, set the stage back to `[-]`, and revise
   under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder, except the pipeline definition, which is in the workspace root:

- `operation/deployment-pipeline/cd-config.md`
- `operation/deployment-pipeline/deployment-strategy.md`
- `operation/deployment-pipeline/rollback-runbook.md`
- `operation/deployment-pipeline-questions.md` (questions, answers, follow-ups, the summary decision)
- the pipeline definition file in the workspace root

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/deployment-pipeline/<artifact>.md --sections "<heading>" ...`
  for each of the three documents, with the headings under `required_sections` in this file's frontmatter.
- The promotion matrix, the rollback steps and the pipeline's commands are checked by hand against the recorded
  commands and the answers. No sensor reads them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 7, apply `references/protocol/learnings.md`. Record a rule
only when the person confirms it.

## Completion message

```
Deployment pipeline design is ready for review.

- Pipeline: <CI/CD tool> definition in the workspace; design in operation/deployment-pipeline/
- Strategy: <strategy>; promotion gates: <count>
- Rollback: operation/deployment-pipeline/rollback-runbook.md
- Deployment: not run by this stage. Deployment Execution asks for the operation opt-in before any deploy.

Reply with one of:
- Request changes
- Approve and continue
```
