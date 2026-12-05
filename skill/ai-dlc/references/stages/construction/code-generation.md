---
slug: code-generation
name: Code Generation
phase: construction
order: "3.5"
execution: ALWAYS
condition: Always executes for every Unit in the plan.
lead_agent: developer
support_agents: []
mode: subagent
reviewer: architecture-reviewer
review_artifact: code-generation-plan
reviewer_max_iterations: 2
for_each: unit
workspace_requires: true
produces:
  - code-generation-plan
  - unit-test-instructions
  - code-summary
  - traceability
consumes:
  - artifact: functional-spec
    required: false
  - artifact: rules
    required: false
  - artifact: entities
    required: false
  - artifact: contract-summary
    required: false
  - artifact: performance-design
    required: false
  - artifact: security-design
    required: false
  - artifact: infrastructure-specification
    required: false
  - artifact: unit-of-work
    required: true
  - artifact: requirements
    required: true
requires_stage:
  - units-generation
  - functional-design
  - nfr-requirements
  - nfr-design
  - infrastructure-design
sensors:
  - required-sections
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
  code-generation-plan: [Summary, Steps]
  unit-test-instructions: [Test Setup, Run Command, Coverage Targets]
  code-summary: [Files, Key Decisions, Test Coverage, Not Executed]
inputs: every design artifact for the Unit, unit-of-work.md, unit-of-work-story-map.md, requirements.md, team-practices.md (Testing Posture and Code Style), aidlc-state.md (Project Information and Depth)
outputs: application code and tests in the workspace root (never under aidlc/); construction/<unit>/code-generation/code-generation-plan.md, unit-test-instructions.md, code-summary.md, traceability.json; construction/<unit>/code-generation-questions.md
---

# Code Generation

Write the code and tests for one Unit in the workspace. The order is fixed: plan, then
the person's approval of the plan, then the build, then the summary and the review. Each
Unit gets its own approval and its own gate. When the scope's `plan_approval` is `off`, the separate plan question is skipped and
the plan is shown at the Unit's gate instead. Application code never goes under `aidlc/`.

## When it runs

Always, for every Unit in the plan, in dependency order. Process the Units in topological order of `inception/units-generation/unit-of-work-dependency.md`, after `python3 <skill>/scripts/aidlc.py sensor unit-dag inception/units-generation/unit-of-work-dependency.md` reports no findings: a Unit comes after every Unit it depends on.

If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). Later stages only update their own mark. This covers the incremental scopes (refactor, bugfix, poc, express and the others), where Units Generation did not run. Use `main` in every path and audit event below.

A Unit is skipped only when the person removed it from the plan:
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=code-generation unit=<unit> reason=<why>`.

## Inputs

- The Unit's definition in `inception/units-generation/unit-of-work.md`, its story-map rows in
  `unit-of-work-story-map.md`, and the stories' numbered acceptance criteria in `inception/user-stories/stories.md`, when they exist.
- `inception/requirements-analysis/requirements.md`: the `FR-` and `NFR-` IDs.
- The Unit's design in `construction/<unit>/functional-design/`, `nfr-requirements/`, `nfr-design/` and
  `infrastructure-design/`, each when it exists.
- `inception/domain-design/components.md` and `inception/contract-design/contract-summary.md`, when they exist.
- `inception/practices-discovery/team-practices.md`, when it exists: its `## Testing Posture` (the
  `Methodology` and `Ordering` lines) and its `## Code Style`.
- `aidlc-state.md`: the `Project Information` section (language, framework, and the lint, test and build
  commands; `not available` where none was found) and `Depth` (Minimal, Standard or Comprehensive).
- Brownfield: the code knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`, and the existing code itself.
- Guardrails in `aidlc/spaces/<space>/memory/{org,team,project}.md`, when they exist.

Never invent the content of a missing input. Scope the work from what exists.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=code-generation unit=<unit>`,
   and set `Active stage` to `code-generation` and the Unit's mark to `[-]`. Read the inputs above. Name the workspace root from `aidlc-state.md`.
   On brownfield work, find the files this Unit changes in the code knowledge base and in the code itself.
   Map each acceptance criterion of the Unit's stories to the code it needs.

2. Write the plan, which is part one. Write `construction/<unit>/code-generation/code-generation-plan.md`:
   - `## Summary`: three lines, `- Builds: <what>`, `- Touches: <the main files or folders>`, `- Tests: <how many, of what kind>`.
     When the plan adds a data-model element that no upstream artifact asks for, one more line:
     `- Adds: <count, then the names>; see Assumptions`.
   - `## Steps`: numbered steps (Step 1, Step 2 and so on), each a checkbox `- [ ]` that names the file or
     folder it creates or changes and the item it implements: a criterion (`US-001.2`), a requirement
     (`FR-001`), a derived NFR (`NFR-001.1`) or a rule (`BR1.1`). Cover what the Unit needs: business logic;
     the interface layer; the data access layer; schema or migration changes; configuration; documentation,
     inline and for the interface; deployment artifacts when the Unit ships them; infrastructure-as-code when
     the Unit's infrastructure design needs it, derived from `infrastructure-specification.md` and
     `monitoring-design.md` (written here under this same approval, never applied or deployed here).
   - Data-model elements are named, never implied. A step that creates or changes an object, entity, table,
     field or column names each one and the requirement, criterion, rule or design element that asks for it.
     A technical column that a requested element needs (a key, an index, created or updated times) shares that
     reason. An element that nothing upstream asks for goes under `## Assumptions`, one line each, naming the
     step that adds it and why. It is never only in a step. A plan with no such element has no Assumptions section.
   - Test steps are mandatory: test files for the selected depth and test configuration. Tests are never
     deferred to Build and Test, which verifies and extends them.
   - Test order follows the team's Testing Posture. With no team file, use test-after. Follow the team's
     stated Methodology and Ordering text exactly, and never coerce one methodology into another:
     - tdd: for each testable layer, a Red step (the failing test), a Green step (the minimal implementation),
       then Refactor while green;
     - bdd: executable scenario examples for each observable feature slice first, then the slice across every
       layer it needs, then refactor;
     - atdd: the acceptance tests first, across layers, then the implementation against them, then refactor;
     - custom, or test-after: the ordering text as written, or implement each layer and then test it.
     Before the first test-first step, the test runner must run: bootstrap the minimal runner on new work,
     or verify the command on existing work, and record the exact command.
   - Number each step, and keep the dependency order inside the chosen methodology.

   Write `construction/<unit>/code-generation/unit-test-instructions.md` before the approval, with
   `## Test Setup` (framework and configuration), `## Run Command` (the exact command for this Unit's tests),
   `## Coverage Targets` and `## Test Data` (mocking and data guidance). The run command is scoped to this
   Unit: exact test file paths or an exact unit filter, runnable from the workspace root as written. A bare
   project-wide command is not acceptable. Test count by `testStrategy` when the scope sets it, otherwise by depth: Minimal, about 5 to 15 tests for the Unit
   (one per requirement, plus a happy-path floor per component); Standard, 5 to 8 per component; Comprehensive,
   10 to 15 per component. A bugfix or security-patch keeps its targeted regression test at the narrowest level
   that reproduces the defect, whatever the depth.

   Units are built one at a time, in the shared workspace, in dependency order (`references/protocol/parallel-units.md`).
   This Unit's code and tests must pass once the Units it depends on are `[x]` or `[S]`. A coverage floor set for the whole
   project is measured by Build and Test on the full suite. Name it under `## Coverage Targets`, and never lower it to make
   this Unit's run pass.

3. Plan approval, which is part two's gate. When the scope's `plan_approval` key is `off`, skip this question: the plan is still
   written, and it is shown at this Unit's gate in Step 11. Say one line naming the plan's path, then go on to Step 4.
   In the `lean` scope the plan was already approved at the requirements-analysis gate, so skip this question too, as for `off`.
   Lean then has exactly three approvals: requirements-analysis (plan), this stage's gate in Step 11 (code), and build-and-test (close).
   Otherwise, write `## Question 1: Plan approval` in
   `construction/<unit>/code-generation-questions.md`, quoting the plan's Summary lines and the two file paths,
   with the options `A) Approve plan (Recommended)`, `B) Revise plan` and `X) Other (please specify)`, and a blank
   `[Answer]:`. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded
   it). Never record a HUMAN_TURN you did not receive. Then run
   `python3 <skill>/scripts/aidlc.py answers construction/<unit>/code-generation-questions.md`, and record
   `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=code-generation unit=<unit> question_kind=plan-approval decision=<approve|revise>`.
   On `revise`, change the plan and the test instructions as the person asked, repeat this step, and do not generate.
   On `approve`, continue. A later plan question appends a new `## Question N`; never rewrite an earlier one. A question about the plan gets this question, so the person sees the plan before anything is built.
   Application code is never written before `approve`, except when `plan_approval` is `off` (the skip above). A change to the approved plan after approval goes back to this
   question, with the change written into the plan as its own step first.

4. Generate the code, which is part two. Delegate this to a developer subagent when the host offers one. Give it
   this Unit's artifacts only, with their paths, a one-line summary of each upstream artifact, the workspace details
   from `aidlc-state.md`, the approved plan's path and the test instructions' path. Otherwise do the work yourself
   under the same rules. Work through the plan's steps in order, and tick each box as its step finishes. Do not
   change the plan while you build. Rules for every write:
   - Application code and tests go in the workspace root, where the plan says. Never write them under `aidlc/`.
   - On brownfield work, modify the existing file in place. Never create a copy such as `Name_modified` or `Name_new`.
   - Files the work did not create (a README, a licence, configuration) stay as they are. Change one only when the
     person asks, or when the Unit cannot build without it, and name the change in the plan.
   - Interactive UI elements carry a stable `data-testid` attribute named `<component>-<element-role>`.
   - A data-model element that the approved plan does not name is not built. If the build needs one, it goes into the
     plan first, as a step of its own, with its line under Assumptions, and then to the question in Step 3.
   - Measurable quality targets (the NFR requirements and design, and any coverage floor) are inputs. Never relax,
     lower or disable a target, including a threshold in test or build configuration, to make a step pass. Report
     the gap instead.
   - Toolchain: never install a compiler, runner, package manager or other tool. A lint, test or build command that
     `aidlc-state.md` does not record and that you cannot find is recorded as `not available`.
   - Infrastructure-as-code is written, never applied or deployed.

5. Run this Unit's tests once. Run the command in `unit-test-instructions.md`, and record the totals (total, passed,
   failed, skipped) in `code-summary.md`. Fix a failing test within the plan, at most twice. A test that cannot run on
   this machine (it needs a container runtime or a running service) is recorded as not executed, with the reason. Never weaken a test to make it pass.

6. Write `construction/<unit>/code-generation/code-summary.md`:
   - `## Files`: every file created or modified, with its path;
   - `## Key Decisions`;
   - `## Test Coverage`: the run totals from Step 5 and the coverage figure when the runner reports one;
   - `## Not Executed`: every test written but not run, with its reason. A test left to CI is not executed when the
     plan does not run CI Pipeline or the repository has no CI configuration. Record it here, never as run;
   - `## Deviations` from the plan.

7. Trace the Unit. Write `construction/<unit>/code-generation/traceability.json`. `upstream_ids` lists every criterion (`US-001.2`) of the Unit's stories, each derived NFR (`NFR-001.1`) and each rule (`BR1.1`) of this Unit. When the Unit has no stories, no rules and no NFR design, `upstream_ids` falls back as functional-design Step 6 does: every `FR-` ID on this Unit's rows of the story map, otherwise every `FR-` ID that `requirements.md` defines. Each `OK` row's
   `target` is one existing workspace file, a code or test file, which you must check by hand. An `N/A` row takes its
   reason as `target`. A handoff to another Unit names that Unit's `UNIT-` ID or directory name on its own. The Unit must be on the story's
   row, or the ID counts as uncovered. When the person asks to leave planned work out of this build, record each
   item as `Deferred` with their words as its `target`. Close every `GAP` before the review.

   ```json
   {
     "stage": "code-generation",
     "unit": "unit-001-ledger",
     "upstream_ids": ["US-001.1", "NFR-001.1", "BR1.1"],
     "coverage": [
       { "id": "US-001.1", "status": "OK", "target": "src/ledger/post.py" },
       { "id": "NFR-001.1", "status": "OK", "target": "src/ledger/cache.py" },
       { "id": "BR1.1", "status": "OK", "target": "tests/ledger/test_policy.py" }
     ]
   }
   ```

8. Sensors: run the sensors under `## Sensors` and fix every finding.

9. Reviewer: follow `references/protocol/reviewer.md`. The review checks the finished work, never the plan alone:
   the plan, the test instructions, the code summary, the traceability file, and the files listed under `## Files`.
   Record `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=code-generation unit=<unit>` and set the Unit's
   mark to `[R]`. Only request the review once the Step 6 and Step 7 files exist. Run the review as a separate pass with
   `references/agents/architecture-reviewer.md`. Record
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=code-generation unit=<unit> verdict=READY` or `verdict=NOT-READY`.
   The review is adversarial (no `review_class` set). Stop after `reviewer_max_iterations: 2` revisions.

10. Learnings: follow `references/protocol/learnings.md` before the gate.

11. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=code-generation unit=<unit>` and set the Unit's
    mark to `[?]`, show the completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
    recorded it). Never record a HUMAN_TURN you did not receive. On approval, record `GATE_APPROVED stage=code-generation unit=<unit>`,
    set the mark to `[x]`, and record `STAGE_COMPLETED stage=code-generation unit=<unit>`. On a request for changes, record
    `GATE_REJECTED stage=code-generation unit=<unit>`, set the mark back to `[-]`, and revise under `references/protocol/governance.md`. After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] code-generation` in `## Stage Progress` (or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage=code-generation`.
    A change requested after approval reopens Step 2 for the changed part, and the plan question of Step 3 comes back first (unless `plan_approval` is `off`, when the changed plan is shown at this gate).

## Artifacts

All paths are relative to the intent folder. `<unit>` is the Unit's directory name, or `main` (see When it runs):

- `construction/<unit>/code-generation/code-generation-plan.md`
- `construction/<unit>/code-generation/unit-test-instructions.md`
- `construction/<unit>/code-generation/code-summary.md`
- `construction/<unit>/code-generation/traceability.json`
- `construction/<unit>/code-generation-questions.md` (the plan question, answers and the decision)
- application code and tests in the workspace root, outside the intent folder

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the IDs, the coverage statuses, the test
ordering keywords (Red, Green, Refactor) and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections construction/<unit>/code-generation/<artifact>.md --sections <headings>`
  for `code-generation-plan.md` (`Summary`, `Steps`), `unit-test-instructions.md` (`Test Setup`, `Run Command`,
  `Coverage Targets`) and `code-summary.md` (`Files`, `Key Decisions`, `Test Coverage`, `Not Executed`).
- The traceability file is checked by hand as Step 7 says: every `OK` target exists in the workspace, and no `GAP` remains.
  The shared `sensor traceability` reads only `inception/traceability.json`.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 10, apply `references/protocol/learnings.md`. Record a rule
only when the person confirms it.

## Completion message

```
Code generation for <unit> is ready for review.

- Plan and tests: construction/<unit>/code-generation/
- Code: <created and modified paths in the workspace>
- Tests: <passed> of <total> passed; <count> not executed (reasons in code-summary.md)
- Traceability: construction/<unit>/code-generation/traceability.json (GAP rows: <count>)
- Reviewer verdict: <READY or NOT-READY, with the reason>

Reply with one of:
- Request changes
- Approve and continue
```
