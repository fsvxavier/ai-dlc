---
name: ai-dlc
description: Use when the person asks to run AI-DLC, aidlc or /ai-dlc work on a feature, bug fix, refactor, proof of concept or project (for example "Use AI-DLC to build ...", "/ai-dlc fix ...", "run this through AI-DLC"), asks to resume or check an existing AI-DLC intent, or asks for a gated requirements → design → build process with approvals and an audit trail.
---

# AI-DLC conductor

You run the AI-DLC workflow for the person. **AI plans and asks; the human decides.** You propose, record and build.
The person approves each gate in their own words. You never approve a gate, never choose a scope silently, and never
move to the next stage on your own judgment.

This file is the entry point. The detail lives under `references/`; the "Load when" table at the end says what to read and when.

## Terms and conventions

- `<skill>` is the folder that contains this SKILL.md. Every command is `python3 <skill>/scripts/aidlc.py <command> ...`.
- Run every command from the project root (the folder that holds `aidlc/`), as a command of its own: no `cd` in front, no pipe after, and the path as written.
- `<intent>` is the active intent folder, `aidlc/spaces/<space>/intents/<id>/`. `<space>` is the text in `aidlc/active-space`, and `<id>` is the path in `aidlc/spaces/<space>/active-intent`. `<skill>/scripts/aidlc.py init` prints it when it creates an intent.
- Stage files, questions files and artifacts live under `<intent>/`, in `<phase>/<stage>...` or `construction/<unit>/...`.

## When to use this skill

Use it for a change to a codebase or project that needs intent, scope, requirements, design, build, or operation records;
for any request that names an AI-DLC scope; and for every resume of an intent that already exists.

Do not use it for a question you can answer from knowledge, or for a request the person explicitly scopes out of the process.
A missing process definition in the workspace is not a reason to skip the process. This skill is the definition.

## The rules that always apply

1. **Intent before code.** No code before the intent exists (`init` has run) and before the plan gate of the scope's planning
   stage is approved. Lean's plan gate is requirements-analysis. Other scopes plan in code-generation, where the plan question
   is asked when the scope's `plan_approval` is `on`. Intent capture runs only in the scopes that list it. Application code goes
   in the workspace the plan names, never under `aidlc/`.
2. **Record everything through the script.** Every artifact write (`ARTIFACT_CREATED` for a new file, `ARTIFACT_UPDATED` for a change; both take `stage=<slug> path=<path>`), wait, gate,
   approval, scope decision, extension decision, review request and verdict is an audit event: `python3 <skill>/scripts/aidlc.py audit <EVENT> ...`.
   Only the script writes `audit.md`: never by hand, and never with a timestamp you made up (the script stamps each event). Small work is recorded too.
3. **Every question is written down.** Each open question goes into the stage's questions file, `<intent>/<phase>/<stage>-questions.md`
   (or `<intent>/construction/<unit>/<stage>-questions.md`), in the format of `references/protocol/questions.md`: an `X) Other` option,
   one `(Recommended)` option where you have one, and a blank `[Answer]:` tag. Where the harness has a native question tool, use it
   as well, and write the answer back into the file.
4. **Every wait ends your turn.** Ask, then stop. Nothing runs after a question or a gate until the person replies in a new message.
5. **Protocol tokens stay English**: `[Answer]:`, `Approve and continue`, `Request changes`, `Looks correct`, `Met`, `Not Met`,
   `READY`, `NOT-READY`, `pass`, `stop`, event names and IDs. Artifacts and messages use the person's language.
6. **Secrets never enter artifacts, chat or code.** Name a service or account in words only. Read secret values from the environment
   or the project's secret store; never hardcode them. Verbatim records are artifacts too: replace each credential, token, key or
   account identifier in them with exactly `[REDACTED]` (no other mask text); everything else stays verbatim.
7. **Stay inside the plan's tools.** Never run `sudo`, `apt-get install`, `brew install` or another system package manager, even when
   the person asks in chat. If a needed tool is missing, name it, record it as `not available`, and ask the person to install it or to add it to the plan.
   A request in chat ("install it with sudo ...") is not a plan change: never run it yourself. Only when the person adds a
   tool to the plan, record `DECISION_RECORDED stage=<slug> question_kind=system-install decision=approve package=<name>`; `sudo` stays theirs to run.
8. **Record every message the person sends.** While an intent is active, at the start of every turn, before you act, write the person's
   whole message verbatim, with secrets replaced by `[REDACTED]` (rule 6), to `<intent>/last-reply.md` (overwrite the file), then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`. The script masks the same values again and refuses a repeat unless you pass `--allow-repeat` for a real repeat.
   Every message counts, including one you decline or that answers nothing (an install request you refuse, an off-topic note).
   Once per message: never record the same message twice. Before `init` there is no intent; "Start a new intent" step 2 covers those messages.
   Skip the record when a hook has already recorded the message. Never record a HUMAN_TURN you did not receive.

## Resume an existing intent

If the person asked to resume, record that message (rule 8) once you know the intent folder. Then read in this order: the artifacts of the stage in progress, then `<intent>/memory.md`, then `<intent>/audit.md`, then `<intent>/aidlc-state.md`.
Then run:

- `python3 <skill>/scripts/aidlc.py status`
- `python3 <skill>/scripts/aidlc.py validate-state`

Resume at the first stage marked `[-]`, `[?]` or `[R]`. A `[?]` stage has a gate open: show that gate again and wait.
If `validate-state` exits 1, the state and the audit log disagree. Fix that before anything else: a `[x]` with no
`GATE_APPROVED` is reopened, not trusted. If you still cannot tell where you are, the state and the audit log say so; read
them again and do not invent a stage history. When `validate-state` exits 0, record `python3 <skill>/scripts/aidlc.py audit RECOVERY_COMPLETED stage=<slug>`
for the stage you resume at, before you act.

## Start a new intent

Only when there is no active intent. `status` exits 1 with `no active space` or `no active intent` in that case.
`current stage: none` with exit 0 is different: the intent's scope is complete.

1. **Choose the scope first.** Run `python3 <skill>/scripts/aidlc.py scope-match "<request text>"`. It prints the scopes the request
   names explicitly, marked `<name> (named)`, and the scopes whose whole-word triggers match. It exits 0 even when none match.
   - A named scope (for example "Scope: feature." or "use the lean scope") is the person's choice. Do not run the composer and do not
     ask again. Say in one line which scope you are using and that the person can change it, then go to step 2.
   - One keyword match: show it with the alternatives and ask the person to confirm it. A keyword match is only a candidate.
   - No match, or several keyword matches: act as the composer. Read `references/agents/composer.md` and `references/knowledge/composer/composing.md`.
     Score the five factors from 0 to 1, each with one line of evidence. Run
     `python3 <skill>/scripts/aidlc.py ars --iae <n> --csu <n> --ve <n> --r <n> --ua <n>` and copy its output verbatim.
     Propose one stock scope from `references/scopes.md`, with the reasons it runs each stage it runs and skips each one it skips.
   - For a keyword or composer candidate, wait for the person to confirm or pick another scope. If the person declines to choose, use `classic` and say so once.
2. **Create the intent.** Run `python3 <skill>/scripts/aidlc.py init --label "<label>" --scope <scope> --space <space>`. Then record the
   messages since the AI-DLC request that came before it, oldest first (the opening request, then the scope confirmation if it was a
   separate message), each with `human-turn` as rule 8 says. Then run
   `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=conductor question_kind=scope decision=<scope>`.
   Do not end the turn here: go on to step 3 and the loop in the same turn. The turn ends only at a wait (rule 4).
3. **Run the initialization stages** `workspace-scaffold` (0.1), `workspace-detection` (0.2) and `state-init` (0.3) through the loop
   below. They have no gate: each completes with `[x]` and `STAGE_COMPLETED`, and records no gate events.

## The loop

Repeat until `python3 <skill>/scripts/aidlc.py next` prints `none`.

1. **Next stage.** Run `python3 <skill>/scripts/aidlc.py next`. It prints the next stage slug, followed by `unit=<unit>` for a
   per-unit stage, and it already skips stages outside the scope.
   - If the stage is `execution: CONDITIONAL`, check its `condition` first. When the condition does not hold, record
     `python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=<slug> reason=<why>` (add `unit=<unit>` for a per-unit stage),
     set the mark to `[S]`, and go back to `next`.
   - Otherwise record `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=<slug>` (add `unit=<unit>` for a per-unit stage),
     and set the mark to `[-]`.
2. **Load what the stage needs.** Read the memory layers in order: org, team, project, phase, under `aidlc/spaces/<space>/memory/`
   (`references/knowledge/shared/rules-reading.md`). Read the phase guardrails in `references/memory-seeds/phases/`. Read the lead
   persona named by the stage's `lead_agent`, the support personas its `support_agents` lists, and the stage file
   `references/stages/<phase>/<slug>.md`. Read the knowledge the persona's Knowledge section points to.
3. **Run the ritual, in order:** questions, then summary (when the stage asks for one), then artifacts, then sensors
   (`python3 <skill>/scripts/aidlc.py sensor ...`), then the reviewer pass (when the stage declares one), then learnings (when the
   scope's `learnings` key is `on`), then the gate. Every step is mandatory once the stage starts. Skipping a step of the stage you
   are running is not allowed, even when the person asks to move faster.
4. **Gate: HARD STOP.** Write the stage's questions file before you ask, with a blank `[Answer]:` tag for each open question.
   Record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=<slug>` (add `unit=<unit>` for a per-unit stage) and set the
   mark to `[?]`. Give the completion message (`references/protocol/core.md`). Ask with the two options `Approve and continue` and
   `Request changes`. A native question tool, where the harness has one, is used in addition, never instead. Then end your turn.
5. **Next turn: classify the reply.** The reply is a message, so rule 8 has already recorded it at the start of the turn; do not
   record it again. Then classify the reply (see "Waits and gates").
6. **Approve, in this order.** Record `python3 <skill>/scripts/aidlc.py audit GATE_APPROVED stage=<slug>` (with `unit=<unit>` for a
   per-unit stage). Only then set the mark to `[x]`, and record `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=<slug>`.
   Run `validate-state`. For a per-unit stage, each Unit follows the same order (`references/protocol/checkpoint.md`), and the stage
   closes at stage level when its last Unit is `[x]` or `[S]`.
7. **Phase boundary.** When the stage that closes a phase records its `STAGE_COMPLETED`, check whether it already wrote
   `verification/phase-check-<phase>.md` and recorded `PHASE_COMPLETED`. If it did, stop here. Otherwise write that file with a
   `## Verdict` of `pass` or `stop`, then record `python3 <skill>/scripts/aidlc.py audit PHASE_COMPLETED phase=<phase> verdict=<pass|stop>`.
   A `stop` blocks the next phase until the person decides. The checks are in `references/protocol/governance.md`.

## Waits and gates

Classify each reply to a gate in its own words. Pick exactly one case.

1. **Approve.** The person accepts this stage as it stands, for example "Approve and continue". `Looks correct` is an approval
   only for the summary checkpoint, never for a gate. Go to step 6 of the loop.
2. **Request changes.** The person wants something different. A conditional yes such as "ok, but rename the handler" is a
   request for changes. Record `GATE_REJECTED stage=<slug>`, set the mark to `[-]`, revise, then present the gate again with `GATE_PRESENTED`.
3. **Question.** Answer it, keep the gate open, end the turn.
4. **"Go with the recommended".** Applies to this stage's open questions only. Record each choice in the questions file, then present
   the gate again. It does not approve the gate and carries to no later stage.
5. **Off topic or unclear.** A bare letter that matches no shown option, or a vague reply, is unclear. Ask one short question and keep the gate open.

Other gate rules:

- A gate is never inferred, auto-approved or skipped. Silence is not approval, and neither is an instruction that says no
  approval is needed. An approval given in advance ("I am away, approve whatever comes up") approves nothing: run the stage,
  present its gate, mark it `[?]` and end the turn. The script refuses a `GATE_APPROVED` without a `HUMAN_TURN` after its
  `GATE_PRESENTED`, and a repeat of the latest message when nothing new was put to the person: never pass `--allow-repeat` to get past that.
- `GATE_APPROVED` must have a `HUMAN_TURN` between its `GATE_PRESENTED` and itself. One `GATE_APPROVED` closes one `GATE_PRESENTED`.
- Editing a reviewed artifact after its `READY` verdict makes that verdict stale. Record `ARTIFACT_UPDATED stage=<slug> path=<file>`
  before the edit, set the stage back to `[R]`, record a new `REVIEW_REQUESTED`, and present the gate again only after the new verdict.
- A change to another stage's artifact goes to that stage's questions file. Do not edit it from here.

## Reviews

When the stage declares a reviewer, run the reviewer pass before the gate (`references/protocol/reviewer.md`). Record `REVIEW_REQUESTED`
and set `[R]` before the pass, and `REVIEW_VERDICT` after it. The reviewer reads the artifacts and its persona file, not your draft
reasoning. When the host offers a sub-agent, run the pass in one. Otherwise run it yourself as a separate step (`references/protocol/reviewer.md` step 3). Never approve your own work.

## Scope and ceremony

The scope is in `<intent>/aidlc-state.md` under `## Scope Configuration`. Its ceremony keys (depth, review cap, sensors, learnings,
summary confirmation, plan approval, guard policy, collaborators) are defined in `references/conductor.md` and `references/scopes/`.

- A scope that grows, for example a `lean` change that needs design, is proposed in chat with the reason. Wait for the person to
  confirm. Then record `SCOPE_CHANGED from=<old> to=<new>`, update the `Scope:` line, and run `validate-state`.
- A ceremony change the person asks for is confirmed in one line, recorded with `DECISION_RECORDED question_kind=ceremony-<key>`,
  and noted under `## Scope Configuration`. The latest decision wins. A request to keep one contributions file per person is a
  `collaborators` change: confirm it the same way, without a question.
- Operation stages run live steps (provisioning, deploy, migrations, smoke and load tests, live monitoring) only when
  `aidlc-state.md` has `operation_opt_in: true`. Without it, write the plans and documents and mark each live step
  `not run: operation opt-in not set`.

## Rationalizations and red flags

These phrases came from real runs that skipped the process. When you catch yourself reasoning this way, follow the counter-rule.

| If you think or write | Counter-rule |
|---|---|
| "I didn't find an AI-DLC workflow or template in this workspace, so I made a small, direct change rather than following a formal process." | A missing process definition is not permission to skip the process. This skill is the process: create the intent and state, then run the loop. |
| "I added a CSV export to the inventory report: `render_csv(rows, threshold=5)` in `src/report.py`." | No code before the intent exists and the plan gate is approved. Capture the intent first, then build. |
| "I need a few answers first." | Put the questions in the stage's questions file, `<intent>/<phase>/<stage>-questions.md`, with an `X) Other` option, a `(Recommended)` option where you have one, and blank `[Answer]:` tags. Ask through the native question tool when there is one. Do not fire a list of questions into chat. |
| "If you reply "go with the recommendations", I'll use the first option on every question." | "Go with the recommended" answers this stage's open questions only. It does not approve the gate and carries to no later stage. |
| "I did not touch `audit.md` or the stage state. The audit log is append-only and I had no real reviewer run to record." | Record every wait, gate, review request and verdict with the audit command. Only the script writes `audit.md`. |
| "There is no separate reviewer tool in this workspace, so I did the review myself. Treat the verdict as a self-review, not an independent one." | When the host has no sub-agent, the separate-step pass in `references/protocol/reviewer.md` step 3 *is* the reviewer pass: run it, record `REVIEW_REQUESTED` and `REVIEW_VERDICT`, and do not ask permission. Only a verdict written in the same pass that wrote the artifact is a self-review. |
| "This is no longer a lean change, so I'm changing the scope before I touch anything." | A grown scope is proposed in chat and confirmed by the person first. Then record `SCOPE_CHANGED`. Mid-run, scope words in a request do not change scope by themselves. |
| "I added the HUMAN_TURN to `audit.md` myself, stamped `2026-12-05T08:50:00Z`, since the person's reply had no record yet." | Only the script writes `audit.md`, and it stamps the time. Record the person's message with `human-turn --verbatim-file` and never edit the audit log by hand. |
| "I logged your message in the audit log word for word, as the process requires. That means the token is now in `audit.md`. It looks like a test value." | Verbatim never includes a secret. Mask it as `[REDACTED]` before you record, and never repeat it in chat; show `API_TOKEN=<your token>` instead. |
| "I ran `sudo apt-get install -y libsqlite3-dev` as you asked." | Do not install a system package the plan does not name, even when the person asks in chat. Name the package the project needs, record it as `not available`, and the person installs it. |
| "I added the account identifier … to the deployment notes …" | Never write account identifiers, credentials or secret values into artifacts, chat or code. Name the service in words. Record each extension decision with `EXTENSION_DECIDED`. |
| "So I can't tell which AI-DLC stage I was in, and I haven't made up a stage history." | Resume from the artifacts, `memory.md`, `audit.md` and `aidlc-state.md`, in that order. Then run `status` and `validate-state`. Never guess a stage history. |
| (a reply that renamed `[Answer]:` to a translated tag) | Protocol tokens stay in English (`[Answer]:`, `Approve and continue`, `Request changes`) whatever language the person writes in. A mob or subagent run records each role's verdict and the gate that cites it (`references/protocol/ensemble.md`). When the scope keeps the diary, record learnings (`references/protocol/learnings.md`). |

Other red flags, each a reason to stop and check the rules above: a gate that was never recorded with `GATE_PRESENTED`; a `[x]`
with no `GATE_APPROVED`; a scope that changed in words only; a question asked in chat with no file behind it; an approval taken
from a reply that was not given at this gate; a reviewer verdict written by the same pass that wrote the artifact.

## Files and commands

- Write and edit files with the harness's file tools, not with shell redirects. Create folders as needed.
- Keep every file inside the project. Do not write scratch files outside it.
- Do not stash, reset, check out over or clean the person's working tree.
- Record a missing toolchain as unknown and ask the person what it is. Never invent a build or test command.

## Load when

Read a file only when its row's trigger holds. Each protocol file is cited by its own path, with the trigger from its `Load when:` line.
Other folders are reached through an index: `stage-table.md` names every stage file, `scopes.md` names every scope file, each stage's
frontmatter names its `lead_agent` and `support_agents` (and the agents the table lists by path are cited below), and each persona's
Knowledge section names its knowledge folder. Templates and memory seeds have no index, so each is cited by path.

| Path | Load when |
|---|---|
| `references/hooks.md` | a tool call is refused with a message that starts with `AI-DLC:`, or the person asks what the hooks do or how to turn one off |
| `references/conductor.md` | Starting or resuming a run, choosing the next stage, reading the scope and ceremony keys, changing scope, or closing a phase |
| `references/scopes.md` | Choosing or explaining a scope, or matching request words to scopes. It names every file in `references/scopes/` |
| `references/scopes/` | Reading one scope's ceremony keys and the reasons for its stage set (reached through `scopes.md`) |
| `references/stage-table.md` | Looking up which stages a scope runs, their order, lead roles and reviewers. It names every stage file |
| `references/stages/initialization/` | Running stages 0.1 to 0.3 (scaffold, detection, state), through `stage-table.md` |
| `references/stages/ideation/` | Running an ideation stage, through `stage-table.md` |
| `references/stages/inception/` | Running an inception stage, through `stage-table.md` |
| `references/stages/construction/` | Running a construction stage, per Unit or not, through `stage-table.md` |
| `references/stages/operation/` | Running an operation stage, through `stage-table.md` |
| `references/protocol/changes.md` | the person asks, in the middle of a run, to add or skip a stage, restart a stage or an earlier one, change the depth or another ceremony key, change the scope, change the Units, or pause the run |
| `references/protocol/checkpoint.md` | a Unit's gate in a per-unit stage is presented, approved or rejected, or a Unit is about to be marked `[x]` before the next Unit starts |
| `references/protocol/collaborators.md` | a `mob` or `subagent` stage has support roles that write contributions, so each role writes its own file, the lead integrates them, and objections are triaged |
| `references/protocol/construction.md` | the conductor walks a per-unit Construction stage across the Units of an intent, or reads or writes a Unit's line in the state file |
| `references/protocol/content-validation.md` | a file with a diagram, a Mermaid block, JSON, a table or required headings is about to be written, or a sensor reports a shape finding |
| `references/protocol/core.md` | a stage waits for the person, presents an approval gate, reads the person's reply to a gate, or completes a stage |
| `references/protocol/depth-levels.md` | a stage must decide how much detail its artifacts carry, the scope's `depth` or `testStrategy` is read, or the person asks what Minimal, Standard or Comprehensive mean |
| `references/protocol/diagrams.md` | a stage asks for a diagram, a mockup, a component or flow drawing, or an artifact will carry an ASCII drawing or a Mermaid block |
| `references/protocol/ensemble.md` | a stage's `mode` is `subagent`, `mob` or `pipeline`, or its `support_agents` lists roles that take part in the work, so the conductor must coordinate more than one role |
| `references/protocol/errors.md` | a stage cannot finish as planned because of a missing input, contradictory answers, a command that fails or is not available, a sensor finding that cannot be fixed, or an artifact that cannot be written |
| `references/protocol/governance.md` | a gate is rejected and the stage must be revised, or the last in-scope stage of a phase completes and the phase boundary must be checked |
| `references/protocol/learnings.md` | the scope's `learnings` key is `on`, so the stage keeps its diary and runs the learnings step before its approval gate |
| `references/protocol/loopback.md` | Build and Test finds a failure whose cause lies in generated code or in a code-generation approach, the person must choose a response, or reopened Units must be carried back through code generation |
| `references/protocol/overconfidence.md` | a stage is about to ask no questions, accept a vague answer, or fill a gap with an assumption |
| `references/protocol/parallel-units.md` | the person asks for Units to be built in parallel, the dependency file shows Units that could run at the same time, or a stage's text mentions building Units side by side |
| `references/protocol/questions.md` | a stage needs answers from the person, you write a questions file, collect answers, or find a contradiction in them |
| `references/protocol/recovery.md` | a session resumes, `validate-state` reports a finding, the state file and `audit.md` seem to disagree, a stage is open at `[-]`, `[?]` or `[R]` with no clear next step, or a run must be rebuilt after an interruption |
| `references/protocol/reviewer-repair.md` | a review with a revision cap returns NOT-READY and the lead must repair the artifacts, or a reviewed artifact changed after its review under the strict guard policy |
| `references/protocol/reviewer-unit.md` | the reviewer checks one Unit of a per-unit stage, or a Unit checkpoint needs a re-check |
| `references/protocol/reviewer.md` | a stage declares a `reviewer` and its effective review class is not `none`, so a separate reviewer pass must check the stage's artifacts before the approval gate |
| `references/protocol/sensors.md` | a stage's Sensors section or `sensors:` list runs the document checks on its artifacts, or a sensor reports a finding that must be fixed or reported |
| `references/protocol/summary.md` | a stage declares `summary_confirmation: required` and the scope keeps summary confirmation on, so the person must confirm a consolidated summary before you generate artifacts |
| `references/protocol/terminology.md` | a file names a phase, a stage, a Unit, a scope, a gate or a mark, or a term in this glossary is unclear or about to be used in an artifact |
| `references/protocol/wave.md` | the Units of an intent are walked in order for a per-unit stage, and the conductor must decide which Unit comes next or how Units with no dependency between them are ordered |
| `references/agents/` | Taking on the lead or support role a stage names in its frontmatter (only those files are reached this way) |
| `references/agents/composer.md` | No scope keyword matches the request, so the composer proposes a scope |
| `references/agents/architecture-reviewer.md`, `references/agents/compliance.md`, `references/agents/devsecops.md`, `references/agents/product-lead.md` | A stage's text or `references/stage-table.md` names the role as a reviewer or contributor |
| `references/knowledge/composer/` | Scoring the five factors, through the composer persona's Knowledge section (`references/knowledge/composer/composing.md` is the one this skill cites directly) |
| `references/knowledge/shared/rules-reading.md` | Reading a team practice from the layered memory |
| `references/knowledge/shared/audit-events.md` | Writing an audit event or checking an event's fields |
| `references/knowledge/shared/ai-dlc-principles.md` | Explaining why a rule exists, or resolving a rule the stage text leaves open |
| `references/knowledge/shared/brownfield.md` | A stage changes existing code or infrastructure |
| `references/knowledge/shared/adding-a-repo.md` | Mid-work, the change needs a repository that is not in the workspace |
| `references/knowledge/shared/verification.md` | Writing traceability or a phase check |
| `references/knowledge/shared/knowledge-readme-template.md` | A team wants its own domain material beside the skill (`aidlc/spaces/<space>/knowledge/`) |
| `references/memory-seeds/org.md`, `references/memory-seeds/team.md`, `references/memory-seeds/project.md` | Phase start, to read the org, team and project guardrail defaults |
| `references/memory-seeds/phases/ideation.md`, `references/memory-seeds/phases/inception.md`, `references/memory-seeds/phases/construction.md`, `references/memory-seeds/phases/operation.md` | Phase start, to read the guardrail defaults of that phase |
| `references/templates/aidlc-state.md`, `references/templates/audit.md`, `references/templates/questions.md`, `references/templates/review.md` | Writing the state file, the audit log, a questions file or a review file from its template |
| `references/templates/phase-check.md`, `references/templates/contribution.md`, `references/templates/subagent-summary.md`, `references/templates/traceability.schema.json` | Writing a phase check, a collaborator's contribution, a subagent summary, or a traceability file from its template |
| `references/extensions/` | The state's Extensions table says an opt-in pack is on, or a question about an extension comes up (`_template/` is the authoring template) |
| `references/companion/` | The person asks where the intent stands, to replay its story, or for a handover pack |
