---
slug: build-and-test
name: Build and Test
phase: construction
order: "3.6"
execution: ALWAYS
condition: Always executes once, after every Unit's code generation has settled.
lead_agent: quality
support_agents:
  - devsecops
mode: inline
produces:
  - build-instructions
  - build-and-test-summary
  - build-test-results
  - cross-unit-traceability
optional_produces:
  - integration-test-instructions
  - performance-test-instructions
  - security-test-instructions
consumes:
  - artifact: code-generation-plan
    required: true
  - artifact: unit-test-instructions
    required: true
  - artifact: code-summary
    required: true
requires_stage:
  - code-generation
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - security-patch
  - infra
  - classic
  - workshop
  - express
  - lean
required_sections:
  build-instructions: [Commands, Verification]
  build-and-test-summary: [Readiness, Target Verification Matrix, Limitations]
  build-test-results: [Build Result, Test Results, Coverage]
  cross-unit-traceability: [Coverage, Uncovered]
inputs: every Unit's code-generation artifacts, every Unit's NFR artifacts, the recorded lint, test and build commands, bolt-plan.md Verification Command, team-practices.md Testing Posture, aidlc-state.md Depth
outputs: construction/build-and-test/build-instructions.md, build-and-test-summary.md, test-results.md, cross-unit-traceability.md and, by depth, integration-test-instructions.md, performance-test-instructions.md, security-test-instructions.md; construction/build-and-test-questions.md
---

# Build and Test

Build the assembled project, run the test commands recorded for it, check every measurable
target, and report the result. This stage runs once for the intent, after the last Unit's code
generation. It runs only the commands the project records. It never invents a toolchain, and it
never applies or deploys anything.

## When it runs

Always, once for the intent. It is a stage-level stage: its events carry `stage=build-and-test`
and no unit. It runs after `code-generation` is `[x]` for every Unit, or `[S]` for a Unit the person
removed. The lean scope and the express scope run it too.

## Inputs

- Every Unit's `construction/<unit>/code-generation/` folder: `code-summary.md`, `unit-test-instructions.md`
  and `code-generation-plan.md`. Units are listed on the `## Unit Progress` lines of `aidlc-state.md`.
- Every Unit's `nfr-requirements/` and `nfr-design/` artifacts, when they exist.
- The commands: the lint, test and build commands in `aidlc-state.md` (`Project Information`) and in the
  workspace-detection artifact, and the `## Verification Command` section of `inception/delivery-planning/bolt-plan.md`.
- `inception/practices-discovery/team-practices.md`, its `## Testing Posture`, when it exists.
- `aidlc-state.md`, its `Depth` line.
- `inception/requirements-analysis/requirements.md`, `inception/user-stories/stories.md` (when it exists) and each Unit's coverage table.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=build-and-test`, set `Active stage` to
   `build-and-test`, and mark the stage `[-]`.

2. Build the target inventory before you run anything. Read every Unit's and every NFR artifact. For each measurable
   target (an NFR target, a coverage floor, a team posture requirement), record a stable target ID derived from its source
   file and section, the source, the expected value, the check or instruction file that will produce the actual value, and
   the later stage that owns it when this stage cannot run it here. A CI obligation applies only when `ci-pipeline` is
   not `[S]`. When it is skipped, record that target `N/A` with the reason "CI Pipeline not in this plan". Such a target is
   never `Unverified` and never a failure.

3. Write `construction/build-and-test/build-instructions.md` with `## Commands` and `## Verification`:
   - dependency installation, environment setup (variables, configuration files, local services);
   - the build commands, and the static checks for each changed infrastructure-as-code root, using the tool the project
     already records, with its format and validation checks;
   - how to tell the build succeeded.

   Use only the commands recorded in `aidlc-state.md`, the workspace-detection artifact, or the `## Verification Command`
   of `bolt-plan.md`. A command that none of them records is recorded as `not available`. Never guess a command, and never install a tool.

4. Generate the additional test instructions by depth, from the `Depth` line of `aidlc-state.md`:
   - Minimal: none beyond the Units' `unit-test-instructions.md`.
   - Standard: `integration-test-instructions.md`, covering the key boundaries and the interactions between Units.
   - Comprehensive: the same, plus `performance-test-instructions.md` and `security-test-instructions.md` where the NFR artifacts ask for them.

   Each file, in `construction/build-and-test/`, gives the framework setup, the exact commands and filters, the coverage
   target for its depth, and the test data and environment setup. A generated file may add a test type the depth did not
   ask for, when the context needs it, and must say why.

5. Write `construction/build-and-test/build-and-test-summary.md` with `## Readiness` (build-ready, test-ready and
   deployment-ready, each stated), `## Target Verification Matrix` and `## Limitations`. The matrix is a table with the columns
   `Target ID`, `Source`, `Expected`, `Actual`, `Evidence`, `Owning Stage` and `Verdict`. Each applicable target starts with
   `Actual`, `Evidence` and `Verdict` set to `Pending`. `N/A` is allowed only when the inventory found no measurable target
   (then one explanatory row), or for a target the plan makes inapplicable as Step 2 says. An applicable target never takes `N/A`.

6. Execute the commands, and record every result:
   - Build: run the build commands from `build-instructions.md` and capture their output.
   - Unit tests: collect the run command from each Unit's `unit-test-instructions.md`, remove duplicates, and run each distinct
     command once. Report pass and fail per Unit without double counting. A project-wide command found in a Unit's file runs once, never once per Unit.
   - Coverage floor set for the whole project (by the team, or by a threshold that applies to all measured source): run its
     full-suite command once on the assembled project, and record the command, exit code and report in `test-results.md`.
     A unit-scoped run counts as passed when all of its selected tests passed and the only cause of its non-zero exit is that
     project-wide threshold, and when that exit stopped no later step of the command. Record the exit code and this reason.
     Any other non-zero exit is a failed command.
   - Integration tests and the other applicable checks in the instruction files. A check that needs a deployed environment may
     be deferred only to a later stage that the plan schedules and that owns it. Record the owner. Otherwise the target is `Unverified`.
   - Browser behaviour: say where it ran, in a real browser engine, in a DOM emulator, or in Node. Only a run in a real browser
     engine makes a target that needs browser behaviour `Met`. A DOM-emulator or Node run is integration evidence and never browser evidence.
   - Never apply or deploy anything from this stage.

7. Finalize `construction/build-and-test/test-results.md` on every exit path, including a loop-back, a halt and an accepted failure:
   `## Build Result` (status and output), `## Test Results` (total, passed, failed, skipped; each failure with its test name,
   assertion and stack trace), `## Coverage` (the report, when the runner gives one), the finalized Target Verification Matrix
   with one verdict per applicable target (`Met`, `Not Met` or `Unverified`), and `## Loop-Back Log` when a loop-back happens.
   No `Pending` may remain when this step ends. Then update the readiness in the summary.

8. Failure handling. The stage has failed when a build or test command fails, or when an applicable target is `Not Met` or
   `Unverified`. Finalize the matrix and the summary first. Then work through this ladder:
   - a. In-stage fix, at most two attempts, only for the test configuration, build scripts, environment setup or an executable
     target check. Re-run the failing step and refresh the matrix.
   - b. Classify the cause. When the cause lies in generated code, or in an approach chosen at code generation (a library, an image,
     a flag, an algorithm), find the swappable part that would fix it and estimate the impact of that fix: effort, cost and risk.
     Never declare a path out of scope without an estimate.
   - c. Halt and ask. Write `construction/build-and-test-questions.md` with `## Question 1: Failure response`. A later failure question appends a new `## Question N`; never rewrite an earlier one. List each candidate
     fix with its estimated impact as an option, `Reopen code generation for <unit or units>` (the Units the fix names),
     `Accept the failure and record it`, and `X) Other (please specify)`, with a `(Recommended)` marker on one option and a blank
     `[Answer]:`. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
     you did not receive. Then run `python3 <skill>/scripts/aidlc.py answers construction/build-and-test-questions.md` and record
     `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=build-and-test question_kind=failure-response decision=<reopen|accept|other>`.
     On `reopen`, append an entry to `## Loop-Back Log` in `test-results.md`, with the diagnosis, the root-cause stage, the planned fix and its
     estimated impact. Set the named Units' `code-generation` marks back to `[-]` and run their Step 3 plan question again. The log is
     append-only and survives re-runs. At most three entries are allowed. After the third, only a halt and a question are allowed.

   Lowering, relaxing or disabling a defined target is never a fix.

9. Cross-unit gate. Write `construction/build-and-test/cross-unit-traceability.md`: one row for each `FR-`, `NFR-` and `US-` ID that the
   inception stages defined, with the Units that build it (their `UNIT-` IDs) and their files, or `N/A` with the reason, or `Deferred`, and a verdict for the
   whole file (pass or fail). Give each ID's coverage in a `## Coverage` table, and list every uncovered element under `## Uncovered`. A criterion that one Unit handed to another Unit counts as uncovered when no
   Unit built it. Then run the sensor under `## Sensors`. Every uncovered ID is a finding, and it goes to the gate.

10. Check each Unit's coverage table by hand: every `OK` target names an existing workspace file, and no `GAP` remains. Record any
    finding for the gate.

11. Learnings: follow `references/protocol/learnings.md` before the gate.

12. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=build-and-test` and set the stage to `[?]`, show the
    completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
    you did not receive. On approval, record `GATE_APPROVED stage=build-and-test`, mark the stage `[x]`, and record
    `STAGE_COMPLETED stage=build-and-test`. On a request for changes, record `GATE_REJECTED stage=build-and-test`, set the stage back to
    `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `construction/build-and-test/build-instructions.md`
- `construction/build-and-test/build-and-test-summary.md`
- `construction/build-and-test/test-results.md`
- `construction/build-and-test/cross-unit-traceability.md`
- `construction/build-and-test/integration-test-instructions.md` (Standard and Comprehensive)
- `construction/build-and-test/performance-test-instructions.md` and `security-test-instructions.md` (Comprehensive, when the NFR artifacts ask for them)
- `construction/build-and-test-questions.md` (the failure question, when one is asked)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the target verdicts (`Met`, `Not Met`,
`Unverified`, `Pending`, `N/A`), the IDs and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/build-and-test/<artifact>.md --sections <headings>`
  for `build-instructions.md`, `build-and-test-summary.md`, `test-results.md` and `cross-unit-traceability.md`, with the headings under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage construction/build-and-test/cross-unit-traceability.md --upstream inception/requirements-analysis/requirements.md inception/user-stories/stories.md`:
  list `stories.md` only when it exists, and add `inception/units-generation/unit-of-work.md` to `--upstream` when it exists. Every `FR-`, `NFR-` and `US-` ID these files define must be cited in the cross-unit file; when `unit-of-work.md` is listed, every `UNIT-` ID it defines must be cited too.
- The matrix is checked by hand: no `Pending` verdict remains.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 11, apply `references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Build and test results are ready for review.

- Build: <success or failure, with where the output is recorded>
- Tests: <total>, <passed> passed, <failed> failed, <skipped> skipped
- Targets: <Met count> met, <Not Met count> not met, <Unverified count> unverified
- Cross-unit coverage: <pass or fail; uncovered IDs, if any>
- Browser checks: <where they ran, in one line, when a target needed a browser>
- Reports: construction/build-and-test/

Reply with one of:
- Request changes
- Approve and continue
```
