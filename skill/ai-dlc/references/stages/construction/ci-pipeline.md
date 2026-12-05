---
slug: ci-pipeline
name: CI Pipeline
phase: construction
order: "3.7"
execution: CONDITIONAL
condition: Needs a CI pipeline created or significantly changed. Skip if CI already exists and runs the recorded build and test commands adequately.
lead_agent: pipeline-deploy
support_agents: []
mode: inline
summary_confirmation: required
produces:
  - ci-config
  - quality-gates
  - ci-pipeline-questions
consumes:
  - artifact: code-summary
    required: true
  - artifact: build-and-test-summary
    required: true
  - artifact: build-test-results
    required: true
requires_stage:
  - build-and-test
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - mvp
  - infra
  - workshop
required_sections:
  ci-config: [Pipeline Stages, Triggers, Artifact Storage]
  quality-gates: [Gates, Enforcement]
inputs: code-summary.md of each Unit, build-and-test artifacts (build-instructions.md, build-and-test-summary.md, test-results.md, cross-unit-traceability.md), the recorded commands, the repository's existing CI configuration, team-practices.md (Way of Working and Deployment)
outputs: construction/ci-pipeline/ci-config.md, quality-gates.md; the pipeline definition file in the workspace; construction/ci-pipeline-questions.md; verification/phase-check-construction.md (relative to the intent folder)
---

# CI Pipeline

Define the continuous integration pipeline that runs the project's recorded build and
test commands on every change, and the quality gates that block a merge. Then check that
Construction is ready to hand over to Operation.

## When it runs

Conditional. It runs when the repository has no CI pipeline, or its pipeline does not run the
recorded build and test commands. Otherwise skip it:
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=ci-pipeline reason=<why>`, and set the stage to `[S]`.
Build and Test treats the CI obligation as applicable only when this stage is not skipped.

## Inputs

- `construction/build-and-test/`: `build-instructions.md`, `build-and-test-summary.md`, `test-results.md`
  and `cross-unit-traceability.md`.
- `construction/<unit>/code-generation/code-summary.md` for each Unit.
- The commands recorded in `aidlc-state.md` and the `## Verification Command` of `inception/delivery-planning/bolt-plan.md`.
- The repository's existing CI configuration. Detect the CI tool from the repository's own files.
- `inception/practices-discovery/team-practices.md`: `## Way of Working` (the branch strategy) and `## Deployment`.
- Each Unit's `infrastructure-design/cicd-pipeline.md`, when it exists.

If an input is missing, base the pipeline on the repository's existing build and test setup, detected from the
repository itself. Never invent the content of a missing input.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=ci-pipeline`, set `Active stage` to
   `ci-pipeline`, and mark the stage `[-]`. Read the inputs above, and detect the existing CI configuration.

2. Write the questions to `construction/ci-pipeline-questions.md`, one `## Question N` each, formatted as set out in
   `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker on one
   option and a blank `[Answer]:`. Options for the CI tool are the tools the repository already uses. On a repository with no CI tool, they come from the CI tool named in `team-practices.md` (`## Deployment`), or from common CI tools named generically; one option carries `(Recommended)`, and `X) Other (please specify)` stays last. Ask
   about: the CI tool; the branch strategy; the quality gates that must pass before a merge (tests, the coverage floor, lint,
   static analysis); where built artifacts are stored; and who approves a deployment. Ask in the file, not in the chat. End
   your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a
   HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers construction/ci-pipeline-questions.md`. It exits 1
   while any answer is empty. Check the chosen tool against the repository and the team's capabilities. Flag vague answers and
   contradictions. For each one, append a new `## Question N` (never rewrite an earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. A blanket reply such as "go with the recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the CI tool, the branch strategy, the gates
   and the artifact storage. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=ci-pipeline`.
   Follow `references/protocol/summary.md`. Do not generate the configuration before this confirmation.

5. Generate the artifacts:
   - `construction/ci-pipeline/ci-config.md`, with `## Pipeline Stages` (in order: install, lint, build, unit tests,
     integration tests, static checks), `## Triggers`, `## Artifact Storage` and the runner requirements. Name the secret store
     that the pipeline reads, never a secret value.
   - `construction/ci-pipeline/quality-gates.md`, with `## Gates` (each gate, what it enforces and the recorded command that
     enforces it) and `## Enforcement` (whether a failing gate blocks the merge or only warns).
   - The pipeline definition file itself is application configuration. Write it in the workspace root, where the repository's
     CI tool expects it, never under `aidlc/`. Every command in it is one recorded in `aidlc-state.md` or in the verification command of `bolt-plan.md`.

6. Verify the Construction phase boundary. Read `construction/build-and-test/cross-unit-traceability.md`, and confirm that:
   every Unit was built and tested; no code-generation coverage table has a `GAP` row or an `OK` target that is not a file;
   the cross-unit check passed; and the quality gates enforce the recorded build and test commands. Write the verdict to
   `verification/phase-check-construction.md` with a `## Verdict` section (`pass`, or `stop`) and the findings. A missing
   traceability file or an open finding stops the transition: name the stage that owns the fix, and do not pass the check.

7. Learnings: follow `references/protocol/learnings.md` before the gate.

8. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=ci-pipeline` and set the stage to `[?]`, show the
   completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. On approval, record `GATE_APPROVED stage=ci-pipeline`, mark the stage `[x]`, and record
   `STAGE_COMPLETED stage=ci-pipeline`. On a request for changes, record `GATE_REJECTED stage=ci-pipeline`, set the stage back to
   `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder, except the pipeline definition, which is in the workspace root:

- `construction/ci-pipeline/ci-config.md`
- `construction/ci-pipeline/quality-gates.md`
- `construction/ci-pipeline-questions.md` (questions, answers, follow-ups, the summary decision)
- `verification/phase-check-construction.md` (the phase boundary verdict)
- the pipeline definition file in the workspace root

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the verdicts, the gate names and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/ci-pipeline/<artifact>.md --sections <headings>`
  for `ci-config.md` and `quality-gates.md`, with the headings under `required_sections` in this file's frontmatter.
- The phase boundary check (Step 6) is checked by hand: its verdict and findings are written, and no traceability file is missing.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 7, apply `references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
CI pipeline is ready for review.

- Pipeline: <CI tool> definition in the workspace; design in construction/ci-pipeline/
- Quality gates: construction/ci-pipeline/quality-gates.md
- Phase boundary: verification/phase-check-construction.md (verdict: <pass or stop>)

Reply with one of:
- Request changes
- Approve and continue
```
