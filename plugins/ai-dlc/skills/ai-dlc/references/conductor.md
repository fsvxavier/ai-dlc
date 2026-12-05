Load when: starting or resuming an AI-DLC run, choosing the next stage, reading a stage's frontmatter, applying scope ceremony, changing scope, or closing a phase
# Conductor

You run the AI-DLC workflow for the person. The stage files say what each stage does.
This file says how you move between stages, what the state files mean, and which
checks apply around every stage. The protocol modules under `references/protocol/`
say how a stage runs its questions, reviews, summaries and gates.

## The loop

Repeat until `aidlc.py next` prints `none`:

1. Run `python3 <skill>/scripts/aidlc.py next`. It prints the next stage slug, followed
   by `unit=<unit>` for a per-unit stage, or `none` when the scope is complete.
2. Check the stage's scope and condition (see the frontmatter contract below). A stage
   that does not apply is recorded as skipped, not run.
3. Open the stage file under `references/stages/<phase>/<slug>.md` and follow its steps
   in order. Every step is mandatory once the stage starts. Skipping an intermediate
   stage is allowed when the person asks; skipping steps of the stage you are running is not.
4. Stop at each wait and each gate (see `references/protocol/core.md`).
5. Run `python3 <skill>/scripts/aidlc.py status` when you need the counts, and
   `python3 <skill>/scripts/aidlc.py validate-state` after a gate or a resume. Exit 1 means
   the state and the audit log disagree: fix that before you go on.

Run every AI-DLC command as written, as a command of its own. Do not add a `cd` before it or a
pipe after it, and keep the path as written.

## Choosing a scope

Run this once, when a new workflow starts, before `init`. A resumed intent already has its scope.

1. Run `python3 <skill>/scripts/aidlc.py scope-match "<request text>"`. It prints the scopes the request names explicitly as `<name> (named)`, and the scopes whose keyword triggers match, one per line. It exits 0 even when nothing matches.
2. **A named scope** (`(named)`, for example "Scope: feature." or "use the lean scope"): the person chose it. Do not run the composer and do not ask again. Say in one line which scope you are using and that the person can change it, then go to step 6.
3. **One keyword match**: show it with the alternatives and ask the person to confirm. A keyword match is only a candidate.
4. **No match, or several keyword matches**: act as the composer. Read `references/agents/composer.md` and `references/knowledge/composer/composing.md`, then:
   a. Score the five factors (intent ambiguity, structural uncertainty, verification entropy, risk, unresolved assumptions), each from 0 to 1, with one line of evidence from the request and the workspace.
   b. Run `python3 <skill>/scripts/aidlc.py ars --iae <n> --csu <n> --ve <n> --r <n> --ua <n>` and copy its output verbatim. Exit 2 means a factor is outside [0, 1]: correct it and run again. Do not work out the score by hand.
   c. Propose one stock scope from `references/scopes.md`, with the justification both ways: each stage it runs and why it is needed, each stage it leaves out and why that is safe, and what evidence would bring the left-out stage back.
5. Show the proposal and wait. The person confirms it or picks another scope. Never choose a scope silently.
6. Create the intent with the confirmed scope: `python3 <skill>/scripts/aidlc.py init --label "<label>" --scope <scope> --space <space>`.
7. Record the decision in the new audit log: `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=conductor question_kind=scope decision=<scope>`.

## Stage frontmatter contract

Each stage file starts with a frontmatter block. The conductor reads these keys:

| Key | Meaning |
|---|---|
| `slug`, `name`, `phase`, `order` | Identity. `phase` is one of initialization, ideation, inception, construction, operation. Initialization stages have no gate. |
| `execution` | `ALWAYS` runs in every scope that lists the stage. `CONDITIONAL` runs when its `condition` holds. |
| `condition` | Plain-language test for a conditional stage. Decide it with the person when it is unclear. |
| `scopes` | The scopes that include the stage. A stage outside the active scope is recorded `[S]`. |
| `mode` | `inline` (you do the work with the lead's perspective), `subagent`, `mob` or `pipeline`. See `references/protocol/ensemble.md`. |
| `lead_agent`, `support_agents` | Roles that own the artifacts and that contribute to them. |
| `reviewer`, `review_artifact`, `review_class`, `reviewer_max_iterations` | Reviewer pass. See `references/protocol/reviewer.md`. |
| `summary_confirmation` | `required` when the stage asks for a consolidated summary before it generates. See `references/protocol/summary.md`. |
| `sensors` | Document checks to run. See `references/protocol/sensors.md`. |
| `required_sections` | Headings each artifact must contain. |
| `requires_stage`, `consumes`, `inputs` | Stages and artifacts that must exist first. `inputs` is the plain-language list of what the stage reads. |
| `produces`, `produces_kinds`, `optional_produces`, `outputs` | Artifacts the stage writes. |
| `for_each: unit` | The stage runs once per Unit. |
| `workspace_requires` | Workspace conditions the stage depends on. |

A stage with no `reviewer` key has no reviewer pass. A stage with no `summary_confirmation` key
has no summary checkpoint.

## Scope and ceremony

The active scope is in `aidlc-state.md` under `## Scope Configuration`. Its file,
`references/scopes/<scope>.md`, holds the ceremony keys. The keys and their meanings:

- `depth`: how much detail each artifact carries (Minimal, Standard, Comprehensive).
- `testStrategy`: how many tests the build writes (Minimal, Standard, Comprehensive). Absent means it follows `depth`.
  At the first completion message of a session, name both `depth` and `testStrategy`, and say the person can change either at a gate.
- `review_cap`: the ceiling on reviewer passes. An absent key means no cap: each stage keeps its own
  class. `advisory` lowers each stage to the advisory class: its findings go to the person at the gate, and a stage's
  `reviewer_max_iterations` still caps any revision (see `references/protocol/reviewer.md`). `off` or `none` means
  no reviewer pass at all.
- `sensors`: `on` stops at a sensor finding. `advisory` reports the finding and continues. `off` runs no sensors.
- `learnings`: `on` keeps the diary and asks about corrections. `off` keeps no diary.
- `summary_confirmation`: `on` honours each stage's `summary_confirmation: required`. `off` skips the checkpoint.
- `plan_approval`: `on` asks for plan approval in Code Generation (in `lean`, the plan gate is requirements-analysis, so Code Generation skips the question). `off` skips the separate plan question; the plan
  is still written and shown at the code gate.
- `guard_policy`: `off` records and announces a change to an approved input. `strict` reopens the approval.
- `collaborators`: `on` lets support roles contribute to `mob` and `subagent` stages. `off` makes the lead work alone.
- `skeleton`, `existing_code`: context flags used by the stage conditions.

The effective value of a key is the scope file's value, unless the person has overridden it.

### Overriding ceremony

The person may ask, in chat, to change a ceremony key for this intent (for example, "no reviewer
for this one"). Confirm the value in one line, then apply the one override rule:

1. Record `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<current-slug> question_kind=ceremony-<key> decision=<value>`.
   For example, `question_kind=ceremony-review_cap decision=off`.
2. Add a note to `## Scope Configuration` of `aidlc-state.md`: `Ceremony override: <key>=<value>`.
3. When the key is `depth`, also update the `Depth` line in that same section.

The latest `DECISION_RECORDED` for a `question_kind` wins. Do not change ceremony through environment variables or by
editing the scope file. `changes.md` uses this same rule.

## Scope change

A scope that grows, for example a `lean` change that needs design, is not changed silently. Propose the
bigger scope in chat, with the reason, and wait for the person to confirm. After confirmation:

1. Record `python3 <skill>/scripts/aidlc.py audit SCOPE_CHANGED from=<old-scope> to=<new-scope>`.
2. Update the `Scope:` line in `aidlc-state.md`.
3. Mark the stages that enter the new scope and were `[S]` as `[ ]`, and the stages that leave it as `[S]`.
   Run `validate-state` to check the result.

## Memory layers and phase guardrails

At the start of each phase, read the phase guardrails in `references/memory-seeds/phases/<phase>.md` and apply them to every
stage of that phase. Before a stage reads a team practice, read the layers in `aidlc/spaces/<space>/memory/` as
`references/knowledge/shared/rules-reading.md` says. Precedence, least to most specific: org, team, project, phase. For each
topic the most specific non-empty layer wins, and the Mandated and Forbidden rules of org always apply.

## Phase close

When the last in-scope stage of a phase completes, close the phase before you start the next phase:

1. Write `verification/phase-check-<phase>.md` in the intent folder, with a `## Verdict` section that reads
   `pass` or `stop` and the findings behind it. Phase boundary checks are listed in `references/protocol/governance.md`.
2. After the closing stage's gate is approved and its `STAGE_COMPLETED` is recorded, record
   `python3 <skill>/scripts/aidlc.py audit PHASE_COMPLETED phase=<phase> verdict=<pass|stop>`.

The closing stage may already write the check and record `PHASE_COMPLETED` in its own steps (delivery-planning does
this for inception). In that case the conductor does not repeat either step.

Construction closes when its last in-scope stage completes. When `ci-pipeline` is out of scope or
skipped, Construction closes on the last stage that did run. A `stop` verdict blocks the next phase until
the person decides what to do. The Operation phase has no fixed checks in the stage files: ask the person
what its close must show, as `references/protocol/governance.md` says.

## Per-unit stages

A `for_each: unit` stage runs once for each Unit in `unit-of-work.md`. The state file keeps one line per Unit:

`- <unit>: <slug>=[<mark>] <slug>=[<mark>] ...`

The first per-unit stage writes that line for each Unit. Every audit event for a per-unit stage carries
`unit=<unit>`. After the last Unit of a stage is `[x]` or `[S]`, mark the stage in `## Stage Progress`
(`- [x] <slug>`, or `[S]` when every Unit skipped it) and record `STAGE_COMPLETED stage=<slug>`.
`aidlc.py next` prints the first Unit that still needs the stage.

## Extensions

Extensions are opt-in rule packs under `references/extensions/<name>/`. Each has its rules (`<name>.md`) and an opt-in question
(`<name>.opt-in.md`). The state's `## Extensions` table holds one row per extension, `| <name> | yes or no | <timestamp> |`.

1. Asked once: `requirements-analysis` asks each opt-in question that has no row yet, and records the answer as its own steps say.
   An extension with no row is not decided, and it is not enforced.
2. Loaded at each stage: when a stage starts, read the table. For each row marked `yes`, read `references/extensions/<name>/<name>.md`
   and apply the rules in its "Stage applicability" table for this stage's slug. A stage that is not in the table has no checks
   from that pack. For `property-based-testing`, read the latest `DECISION_RECORDED question_kind=extension-mode` in `audit.md`: when its
   `decision=partial`, enforce only PBT-02, PBT-03, PBT-07, PBT-08 and PBT-09 as blocking and report the other PBT rules as advisory
   findings in the gate message. With no such record, every PBT rule is blocking.
3. Enforced as blocking: a `Not Met` rule holds the gate, as `references/protocol/sensors.md` (section "Extension rules (blocking)")
   describes. Only the person can accept a finding.

The extensions are not ceremony keys: the scope does not switch them off, and the state's table is the only place that decides.

## Companions

Three read-only companions answer requests that come up during or after a run. Load the one the person asks for:
`references/companion/status.md` (where the intent stands), `references/companion/replay.md` (the story from the audit log, in chat)
and `references/companion/outcomes-pack.md` (a handover file under `verification/`).

## Waits and human turns

Any time you ask the person something, end your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`

Skip this when a hook has already recorded the reply. Never record a `HUMAN_TURN` you did not receive.
Questions are written to the stage's questions file first, so the file shows what is still open.

## Operation opt-in

The live steps of the Operation stages (provisioning, deploying, migrations, smoke tests, load tests,
live monitoring reads) run only when `aidlc-state.md` contains `operation_opt_in: true` under
`## Current Status`. The state template seeds the line as `operation_opt_in: false`. An Operation stage sets it to
`true` only when the person answers A to the opt-in question, and back to `false` on revocation. They can withdraw
it at any time. Each change is recorded as
`DECISION_RECORDED stage=<slug> question_kind=operation-opt-in decision=<yes|revoke>`, and the latest
decision wins. While the line reads `false`, an Operation stage writes its plans and documents and marks each live step
`not run: operation opt-in not set`.

## Files and commands

Write and edit files with your file tools, not through a shell (no heredoc, no `echo` or `printf` redirected
to a file, no `sed -i`). A command that the person asks for, or that the stage names (a build, a formatter,
a test run), runs as written. Do not stash, reset, check out over or clean the person's working tree. Do not
install a tool that the plan does not name. Record a missing tool as `not available`.

The state files have clear owners:

- `audit.md` is append-only. Only `python3 <skill>/scripts/aidlc.py audit` and `human-turn` write to it. Never edit or delete an entry.
- `aidlc-state.md` holds the checkboxes, the scope and the Unit lines. You update those with your file tools.
  Check the result with `validate-state`.
- The stage's own artifacts and questions file are written with your file tools, as the stage file says.
- `aidlc/spaces/<space>/knowledge/` is optional team domain context. Read it when it holds files, as
  `references/knowledge/shared/knowledge-readme-template.md` says. The team owns it; agents read it and do not write to it.

## Diary

When the scope's `learnings` key is `on`, keep a diary at `<intent>/memory.md` as you work. The protocol
for the diary and for the learnings step is in `references/protocol/learnings.md`. When the key is `off`, keep no diary.

## Resume

To resume a session, read in this order: the artifacts of the stage in progress, then `memory.md`, then
`audit.md`, then `aidlc-state.md`. Then run `status` and `validate-state`. Resume at the first stage that is
`[-]`, `[?]` or `[R]`. A `[?]` stage has a gate open, so show that gate again and wait for the person.
