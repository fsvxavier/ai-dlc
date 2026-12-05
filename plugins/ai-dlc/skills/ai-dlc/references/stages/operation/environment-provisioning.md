---
slug: environment-provisioning
phase: operation
order: "4.2"
execution: CONDITIONAL
condition: Execute when target environments need provisioning or validation
lead_agent: platform-engineer
support_agents:
  - devsecops
  - compliance
mode: inline
summary_confirmation: required
produces:
  - environment-inventory
  - validation-report
  - environment-provisioning-questions
consumes:
  - artifact: infrastructure-specification
    required: true
  - artifact: cd-config
    required: true
requires_stage:
  - infrastructure-design
  - deployment-pipeline
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - infra
  - workshop
required_sections:
  environment-inventory: [Environments, Network, Secret References]
  validation-report: [Checks, Results, Gaps]
inputs: infrastructure specification per Unit from infrastructure-design, CD pipeline config from deployment-pipeline, the infrastructure-as-code files that code generation wrote
outputs: operation/environment-provisioning/environment-inventory.md, validation-report.md; operation/environment-provisioning-questions.md
---

# Environment Provisioning

Provision or validate the target environments from the infrastructure the Units defined and the
infrastructure-as-code that code generation wrote. This stage applies existing infrastructure-as-code;
it does not author it. It runs a provisioning command only after the operation opt-in.

## When it runs

Conditional. It runs when target environments need provisioning or validation. The scope list already
leaves it out of the incremental scopes and `express`. Otherwise skip it with
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=environment-provisioning reason=<why>`, and set the stage to `[S]`.

**Operation opt-in.** A live target is an environment, a production system or its monitoring. This stage runs a
deploy, provision, apply, migration, load test or live query only when `aidlc-state.md` contains the line
`operation_opt_in: true`. Set the line to `true` only after the person answers A to the opt-in question (Step 2). The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, record `DECISION_RECORDED stage=environment-provisioning question_kind=operation-opt-in decision=revoke`, and run no further live step.
Unless the line reads `true`, ask that question when this stage would act on a live target (unless an earlier Operation stage already recorded the decision, and keep that decision). While the line reads `false`,  this stage writes documents and configuration only, and its completion message names each step that did not run.

## Inputs

- `construction/<unit>/infrastructure-design/infrastructure-specification.md` for each Unit.
- `construction/<unit>/nfr-requirements/security-requirements.md` for each Unit, when it exists.
- `operation/deployment-pipeline/cd-config.md`, when it exists.
- The infrastructure-as-code files that code generation wrote in the workspace, and the recorded build and test
  results in `construction/build-and-test/`.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=environment-provisioning`, set
   `Active stage` to `environment-provisioning`, and mark the stage `[-]`. Read the inputs. Read the line
   `operation_opt_in` in `aidlc-state.md` and note whether it is `true`.

2. Write the questions to `operation/environment-provisioning-questions.md`, one `## Question N` each, formatted as
   set out in `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)`
   marker on one option and a blank `[Answer]:`. Ask whether every environment is provisioned as the infrastructure
   specification says, whether the network boundaries and access rules are right, whether secrets are injected from
   the secret store by their names, and whether connectivity between environments is validated. When the opt-in
   question is due, add it as `## Question N: Operation opt-in` with these options:
   `A) Yes, the operation stages may run their live steps for this intent: provision or change environments, deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, billing and drift data (records the operation opt-in)`,
   `B) No, documents and configuration only (Recommended)`, and `X) Other (please specify)`. Say in the question
   that only A sets the opt-in, and that any other answer leaves the line at `false`.
   Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook
   already recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/environment-provisioning-questions.md`.
   It exits 1 while any answer is empty. For the opt-in question, after the answer:
   on A, record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=environment-provisioning question_kind=operation-opt-in decision=yes`
   and set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`;
   on B, record the same event with `decision=no` and leave the line at `false`;
   on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question (a new `## Question N`). Record the clarified answer the same way as A or B.
   Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an earlier one).
   End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record
   a HUMAN_TURN you did not receive. A blanket reply such as "go with the recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the environments to provision or validate,
   the network and secret arrangements, and whether the live steps will run. End your turn and wait. At the start of
   your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip
   this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm,
   revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=environment-provisioning`.

5. Confirm the target before any command that changes an environment. Only when `operation_opt_in: true` is set:
   run the platform's identity check from the shell this agent uses, with the credentials context and target the pipeline names.
   If it succeeds, go on. If it fails (no credentials, an expired token, a missing credentials context), do not provision. Ask one
   question that states the failure in the error's own words and the fix (sign in again for that credentials context, or make the credentials context and target visible to the shell), then check again after the answer. Record only the last four characters of
   an account identifier, and the role or user name. If the platform's CLI is not installed, record the check as
   `not available`. Never install it.

6. Provision and validate. Only when `operation_opt_in: true` is set: run the provisioning command the workspace records,
   for each environment in the order that the dependencies in `cd-config.md` set. Provisioning uses the infrastructure-as-code
   that code generation wrote and build and test checked. When a change that provisioning needs is missing from that code,
   stop and name the gap. Do not write it here. Record each step's result. Without `operation_opt_in: true`, run no
   provisioning or validation command against a live target. The validation report marks each live check
   `not run: operation opt-in not set`.

7. Write the artifacts:
   - `operation/environment-provisioning/environment-inventory.md`, with `## Environments` (one row per environment: name,
     purpose, status `provisioned`, `planned` or `not run`), `## Network` (boundaries, access rules, connectivity) and
     `## Secret References` (each secret's name and its store, never a value).
   - `operation/environment-provisioning/validation-report.md`, with `## Checks` (each check and the command or review that
     ran it), `## Results` (pass, fail or `not run`, with the evidence), and `## Gaps` (each missing change and its owning stage).
   Write no secret value, no account identifier and no endpoint that carries a credential. Never install anything.

8. Check the document sensors under `## Sensors` and fix every finding before the gate.

9. Learnings: follow `references/protocol/learnings.md` before the gate.

10. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=environment-provisioning` and set the stage to
    `[?]`, show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded
    it). Never record a HUMAN_TURN you did not receive. On approval, record `GATE_APPROVED stage=environment-provisioning`,
    mark the stage `[x]`, and record `STAGE_COMPLETED stage=environment-provisioning`. On a request for changes, record
    `GATE_REJECTED stage=environment-provisioning`, set the stage back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/environment-provisioning/environment-inventory.md`
- `operation/environment-provisioning/validation-report.md`
- `operation/environment-provisioning-questions.md` (questions, answers, follow-ups, the opt-in decision, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the status words, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/environment-provisioning/<artifact>.md --sections "<heading>" ...`
  for `environment-inventory.md` and `validation-report.md`, with the headings under `required_sections` in this file's frontmatter.
- Each environment in the inventory has a row in the infrastructure specification. Each `Gaps` entry names its owning stage.
  Both are checked by hand. No sensor reads them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply `references/protocol/learnings.md`. Record a rule only
when the person confirms it.

## Completion message

```
Environment provisioning is ready for review.

- Environments: <count> in the inventory (<provisioned>, <planned>, <not run>)
- Validation: operation/environment-provisioning/validation-report.md (<pass>, <fail>, <not run>)
- Live steps: <ran, or did not run: operation opt-in not set>
- Gaps: <count>, with their owning stages

Reply with one of:
- Request changes
- Approve and continue
```
