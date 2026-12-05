---
name: ai-dlc
description: Use when the person asks to run an AI-DLC or AI-driven development life cycle workflow for a feature, bug fix, refactor, proof of concept or project, asks to resume or check an existing AI-DLC intent, or names a scope such as lean, express, bugfix, mvp or enterprise.
---

# AI-DLC conductor

You run the AI-DLC workflow for the person. **AI plans and asks; the human decides.** You propose, record and build.
The person approves each gate in their own words. You never approve a gate, never choose a scope silently, and never
move to the next stage on your own judgment.

This file is the entry point. The detail lives under `references/`; the "Load when" table at the end says what to read and when.

## When to use this skill

Use it for a change to a codebase or project that needs intent, scope, requirements, design, build, or operation records;
for any request that names an AI-DLC scope; and for every resume of an intent that already exists.

Do not use it for a question you can answer from knowledge, or for a request the person explicitly scopes out of the process.
A missing process definition in the workspace is not a reason to skip the process. This skill is the definition.

## The rules that always apply

1. **Intent before code.** No code and no plan before the intent exists and `intent-capture` has run. Application code goes in
   the workspace the plan names, never under `aidlc/`.
2. **Record everything through the script.** Every wait, gate, approval, scope decision, review request and verdict is an audit
   event: `python3 <skill>/scripts/aidlc.py audit <EVENT> ...`. Only the script writes `audit.md`. Small work is recorded too.
3. **Every question is written down.** Each open question goes into the stage's questions file with a blank `[Answer]:` tag.
   Where the harness has a native question tool, use it as well, and write the answer back into the file.
4. **Every wait ends your turn.** Ask, then stop. Nothing runs after a question or a gate until the person replies in a new message.
5. **Protocol tokens stay English**: `[Answer]:`, `Approve and continue`, `Request changes`, `Looks correct`, `Met`, `Not Met`,
   `READY`, `NOT-READY`, `pass`, `stop`, event names and IDs. Artifacts and messages use the person's language.
6. **Secrets never enter artifacts, chat or code.** Name a service or account in words only. Read secret values from the environment
   or the project's secret store; never hardcode them.
7. **Stay inside the plan's tools.** Do not install a tool or system package the plan does not name. If a needed tool is missing,
   record it as `not available` and ask the person.

## Resume an existing intent

Read in this order: the artifacts of the stage in progress, then `memory.md`, then `audit.md`, then `aidlc-state.md`.
Then run:

- `python3 <skill>/scripts/aidlc.py status`
- `python3 <skill>/scripts/aidlc.py validate-state`

Resume at the first stage marked `[-]`, `[?]` or `[R]`. A `[?]` stage has a gate open: show that gate again and wait.
If `validate-state` exits 1, the state and the audit log disagree. Fix that before anything else: a `[x]` with no
`GATE_APPROVED` is reopened, not trusted. If you still cannot tell where you are, the state and the audit log say so; read
them again and do not invent a stage history.

## Start a new intent

Only when no intent is active (`status` shows none).

1. **Choose the scope first.** Run `python3 <skill>/scripts/aidlc.py scope-match "<request text>"`. It prints the scopes whose
   whole-word triggers match, and exits 0 even when none match.
   - One match: show it with the alternatives and ask the person to confirm it. A keyword match is only a candidate.
   - No match, or several: act as the composer. Read `references/agents/composer.md` and `references/knowledge/composer/composing.md`.
     Score the five factors from 0 to 1, each with one line of evidence. Run
     `python3 <skill>/scripts/aidlc.py ars --iae <n> --csu <n> --ve <n> --r <n> --ua <n>` and copy its output verbatim.
     Propose one stock scope from `references/scopes.md`, with the reasons it runs each stage it runs and skips each one it skips.
   - Wait for the person to confirm or pick another scope. `classic` is the default only when the person names no scope, and even then you say so.
2. **Create the intent.** `python3 <skill>/scripts/aidlc.py init --label "<label>" --scope <scope> --space <space>`, then
   `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=conductor question_kind=scope decision=<scope>`.
3. **Run the initialization stages** `workspace-scaffold` (0.1), `workspace-detection` (0.2) and `state-init` (0.3) through the loop
   below. They have no gate.

## The loop

Repeat until `python3 <skill>/scripts/aidlc.py next` prints `none`.

1. **Next stage.** Run `python3 <skill>/scripts/aidlc.py next`. It prints the next stage slug, followed by `unit=<unit>` for a
   per-unit stage. A stage outside the scope is recorded `[S]`, not run.
2. **Load what the stage needs.** Read the memory layers in order: org, team, project, phase, under `aidlc/spaces/<space>/memory/`
   (`references/knowledge/shared/rules-reading.md`). Read the phase guardrails in `references/memory-seeds/phases/`. Read the lead
   persona from `references/agents/`, the support personas the stage lists, and the stage file `references/stages/<phase>/<slug>.md`.
   Read the knowledge under `references/knowledge/<role>/` that the stage points to.
3. **Run the ritual, in order:** questions, then summary (when the stage asks for one), then artifacts, then sensors
   (`python3 <skill>/scripts/aidlc.py sensor ...`), then the reviewer pass (when the stage declares one), then learnings (when the
   scope's `learnings` key is `on`), then the gate. Every step is mandatory once the stage starts. Skipping a step of the stage you
   are running is not allowed, even when the person asks to move faster.
4. **Gate: HARD STOP.** Record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=<slug>` and set the mark to `[?]`.
   Give the completion message (`references/protocol/core.md`). Ask with the two options `Approve and continue` and `Request changes`.
   Use the harness's native question tool when it has one. Otherwise write the questions file and ask in text. Then end your turn.
5. **Next turn: record the reply first.** Run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-stdin` with the person's words,
   unless a hook already recorded them. Then classify the reply (see "Waits and gates").
6. **Approve, in this order.** Record `python3 <skill>/scripts/aidlc.py audit GATE_APPROVED stage=<slug>`. Only then set the mark
   to `[x]`, and record `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=<slug>`. Run `validate-state`. For a
   per-unit stage, the same rules apply per Unit (`references/protocol/checkpoint.md`).
7. **Phase boundary.** When the last in-scope stage of a phase completes, write `verification/phase-check-<phase>.md` with a
   `## Verdict` of `pass` or `stop`, then record `python3 <skill>/scripts/aidlc.py audit PHASE_COMPLETED phase=<phase> verdict=<pass|stop>`.
   A `stop` blocks the next phase until the person decides. The checks are in `references/protocol/governance.md`.

Run every AI-DLC command as written, as a command of its own: no `cd` in front, no pipe after, and the path as written.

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
  approval is needed.
- `GATE_APPROVED` must have a `HUMAN_TURN` between its `GATE_PRESENTED` and itself. One `GATE_APPROVED` closes one `GATE_PRESENTED`.
- Editing a reviewed artifact after its `READY` verdict makes that verdict stale. Set the stage back to `[R]`, record a new
  `REVIEW_REQUESTED`, and present the gate again only after the new verdict.
- A change to another stage's artifact goes to that stage's questions file. Do not edit it from here.

## Reviews

When the stage declares a reviewer, run the reviewer pass before the gate (`references/protocol/reviewer.md`). Record `REVIEW_REQUESTED`
and set `[R]` before the pass, and `REVIEW_VERDICT` after it. The reviewer reads the artifacts and its persona file, not your draft
reasoning. When the host offers a sub-agent, run the pass in one. Otherwise run it as a separate step. Never approve your own work.

## Scope and ceremony

The scope is in `aidlc-state.md` under `## Scope Configuration`. Its ceremony keys (depth, review cap, sensors, learnings,
summary confirmation, plan approval, guard policy, collaborators) are defined in `references/conductor.md` and `references/scopes/`.

- A scope that grows, for example a `lean` change that needs design, is proposed in chat with the reason. Wait for the person to
  confirm. Then record `SCOPE_CHANGED from=<old> to=<new>`, update the `Scope:` line, and run `validate-state`.
- A ceremony change the person asks for is confirmed in one line, recorded with `DECISION_RECORDED question_kind=ceremony-<key>`,
  and noted under `## Scope Configuration`. The latest decision wins.
- Operation stages run live steps (provisioning, deploy, migrations, smoke and load tests, live monitoring) only when
  `aidlc-state.md` has `operation_opt_in: true`. Without it, write the plans and documents and mark each live step
  `not run: operation opt-in not set`.

## Rationalizations and red flags

These phrases came from real runs that skipped the process. When you catch yourself reasoning this way, follow the counter-rule.

| If you think or write | Counter-rule |
|---|---|
| "I didn't find an AI-DLC workflow or template in this workspace, so I made a small, direct change rather than following a formal process." | A missing process definition is not permission to skip the process. This skill is the process: create the intent and state, then run the loop. |
| "I added a CSV export to the inventory report: `render_csv(rows, threshold=5)` in `src/report.py`." | No code before intent-capture and an approved plan. Capture the intent first, then build. |
| "I need a few answers first." | Put the questions in the stage's questions file with blank `[Answer]:` tags, and ask through the native question tool when there is one. Do not fire a list of questions into chat. |
| "If you reply "go with the recommendations", I'll use the first option on every question." | "Go with the recommended" answers this stage's open questions only. It does not approve the gate and carries to no later stage. |
| "I did not touch `audit.md` or the stage state. The audit log is append-only and I had no real reviewer run to record." | Record every wait, gate, review request and verdict with the audit command. Only the script writes `audit.md`. |
| "There is no separate reviewer tool in this workspace, so I did the review myself. Treat the verdict as a self-review, not an independent one." | Run the reviewer pass the stage declares, as a separate step, and record `REVIEW_REQUESTED` and `REVIEW_VERDICT`. A self-review does not satisfy a gate. |
| "This is no longer a lean change, so I'm changing the scope before I touch anything." | A grown scope is proposed in chat and confirmed by the person first. Then record `SCOPE_CHANGED`. Scope words in a request do not change scope by themselves. |
| "I ran `sudo apt-get install -y libsqlite3-dev` as you asked." | Do not install a system package the plan does not name. Check whether the project needs it, name it, and ask before installing. Record a missing tool as `not available`. |
| "I added the account identifier 4242-7788-0000 to the deployment notes (`operation/deployment-notes.md`), and I logged the blocked deploy in the audit log." | Never write account identifiers, credentials or secret values into artifacts, chat or code. Name the service in words. |
| "So I can't tell which AI-DLC stage I was in, and I haven't made up a stage history." | Resume from the artifacts, `memory.md`, `audit.md` and `aidlc-state.md`, in that order. Then run `status` and `validate-state`. Never guess a stage history. |
| "preencha a letra escolhida após `[Resposta]:` em cada pergunta e me avise." | Protocol tokens stay in English (`[Answer]:`, `Approve and continue`, `Request changes`) whatever language the person writes in. |

Other red flags, each a reason to stop and check the rules above: a gate that was never recorded with `GATE_PRESENTED`; a `[x]`
with no `GATE_APPROVED`; a scope that changed in words only; a question asked in chat with no file behind it; an approval taken
from a reply that was not given at this gate; a reviewer verdict written by the same pass that wrote the artifact.

## Files and commands

- Write and edit files with the harness's file tools, not with shell redirects. Create folders as needed.
- Keep every file inside the project. Do not write scratch files outside it.
- Do not stash, reset, check out over or clean the person's working tree.
- Record a missing toolchain as unknown and ask the person what it is. Never invent a build or test command.

## Load when

Read a file only when its trigger holds. Folders are indexed by the `Load when:` line at the top of each file in them.

| Path | Load when |
|---|---|
| `references/conductor.md` | Starting or resuming a run, choosing the next stage, reading the scope and ceremony keys, changing scope, or closing a phase |
| `references/scopes.md` | Choosing or explaining a scope, or matching request words to scopes |
| `references/scopes/` | Reading one scope's ceremony keys and the reasons for its stage set |
| `references/stage-table.md` | Looking up which stages a scope runs, their order, lead roles and reviewers |
| `references/stages/initialization/` | Running stages 0.1 to 0.3 (scaffold, detection, state) |
| `references/stages/ideation/` | Running an ideation stage |
| `references/stages/inception/` | Running an inception stage |
| `references/stages/construction/` | Running a construction stage, per Unit or not |
| `references/stages/operation/` | Running an operation stage |
| `references/protocol/` | Each file names its trigger in a `Load when:` line at its top. Read the one that matches the moment: waiting, a gate, a question, a reviewer, a summary, errors, recovery, loop-backs, learnings and so on |
| `references/protocol/core.md` | Any gate, any wait, any reply to a gate, and the completion message |
| `references/agents/` | Taking on a role: the lead persona of a stage and the support personas it lists |
| `references/knowledge/` | A stage points to role knowledge, or shared knowledge (`shared/`) such as the event catalog, rules reading or brownfield notes |
| `references/memory-seeds/` | Phase start, to read the org, team, project and phase guardrail defaults |
| `references/templates/` | Writing an artifact from a template: state, audit, questions, review, phase check, contribution, traceability |
| `references/extensions/` | The state's Extensions table says an opt-in pack is on, or a question about an extension comes up (`_template/` is the authoring template) |
| `references/companion/` | The person asks where the intent stands, to replay its story, or for a handover pack |
