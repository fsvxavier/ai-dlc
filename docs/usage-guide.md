# AI-DLC usage guide

**English** | [Português (Brasil)](usage-guide.pt-BR.md) | [Español (España)](usage-guide.es-ES.md)

This guide walks through one feature from start to finish, then covers the choices and the recovery paths you will meet.
For what the skill is and how to install it, see the [README](../README.md).

The rule to keep in mind: the agent plans, asks and records; you decide. It never approves a gate for you, never picks a
scope silently, and never moves on because it thinks a stage is finished.

## 1. A worked example: CSV export on the reports page

Assume the skill is installed in your project (for example `python3 install.py --tools claude-code --target . --with-hooks`)
and you open a session in the project root.

### Start

You type a request that names the process and, optionally, the scope:

```text
Use AI-DLC to add CSV export to the reports page. Scope: feature.
```

Because you named the scope, the agent does not run the composer. It says in one line which scope it is using and that you
can change it, then creates the intent:

```bash
python3 <skill>/scripts/aidlc.py init --label "csv-export-reports" --scope feature --space <space>
```

The command prints the intent folder. Everything for this feature lives under it:

```text
aidlc/
  active-space                      # the name of the active space
  spaces/<space>/
    active-intent                   # the path of the active intent
    memory/                         # org, team and project rules; phase guardrails come from the skill
    intents/<YYMMDD>-csv-export-reports/
      aidlc-state.md                # scope, depth, stage marks, extensions, operation opt-in
      project-description.json      # the request text, verbatim (state-init writes it)
      audit.md                      # append-only event log; only the script writes it
      memory.md                     # the learnings diary, when the scope keeps one
      last-reply.md                 # your latest message, masked; rewritten each turn
      ideation/  inception/  construction/  operation/  verification/
```

The agent then runs the three initialization stages (`workspace-scaffold`, `workspace-detection`, `state-init`). They have
no gate; they set up the workspace and the state, and the agent goes straight on.

If you ever wonder whether the agent is following the process, look at `audit.md`: every stage start, question, gate,
approval and review appears there with a UTC timestamp that the script wrote.

### Scope choice

The scope decides which stages run. For `feature` the agent works through the full lifecycle at Standard depth, with
reviewer passes and summary confirmation on. If your request had not named a scope, the agent would have run
`scope-match` on your text and shown you the candidates, for example `bugfix` for a request with the word "fix". A
keyword match is only a candidate: you confirm it or pick another scope. With no keyword match, the agent scores five
risk factors with `aidlc.py ars` and proposes one scope with its reasons. You still choose.

### Intent capture and questions

The first stage with real content asks you questions. The agent does not put a list of questions in the chat. It writes a
questions file in the stage's folder, `ideation/intent-capture-questions.md`, and points you to it:

```markdown
## Question 1: Which format should the export use?

Why it matters: the parser on the reports side and the column order depend on it.

A) Comma-separated, UTF-8 with a header row (Recommended)

B) Comma-separated, no header row

X) Other (please specify)

[Answer]:
```

Each question has an `X) Other` option, one `(Recommended)` option where the agent has one, and one blank `[Answer]:` tag.
You answer in one of three ways, and the agent writes your answer back into the tag:

- Edit the file: fill the tags, then say you are done.
- Answer in chat: reply with the letter, for example `Question 1: A`. The agent records the letter in the tag.
- Use a structured question tool, if your tool has one. The agent still writes the file.

If an answer is vague or contradicts an earlier one, the agent asks once, in the file, and waits. It does not fill the gap
with an assumption silently. Every assumption it does make is listed in the artifact that depends on it.

### Summary confirmation

Stages with summary confirmation on show you one consolidated summary of all the answers before any artifact is written.
The summary is a bullet list, one bullet per answer or decision, and the confirmation entry in the questions file offers the two replies:

```markdown
## Consolidated Summary Confirmation

- Looks correct
- Request changes

[Answer]:
```

Reply `Looks correct` if the summary is right. Be precise about what that means: `Looks correct` is accepted only at this
summary checkpoint. It is never an approval of a gate. If anything is wrong, say what, and the agent corrects the summary
and asks again.

### Artifacts

After the summary is confirmed, the agent writes the stage's artifacts under the phase folder, for example
`inception/requirements-analysis/requirements.md`. Each file write is recorded as `ARTIFACT_CREATED` (new file) or `ARTIFACT_UPDATED`
(a change). If you ask for a change to an artifact that a reviewer has already marked `READY`, the verdict becomes stale:
the agent records the edit, sends the stage back to review, and asks the reviewer again before it presents the gate.

Sensors run after the artifacts are written: document checks for required headings, tables and diagrams. A sensor finding
stops the stage on `sensors: on` scopes and is only reported on `advisory` ones. Fix the artifact; the agent does not tell
the sensor to pass.

### Reviewer pass

When a stage declares a reviewer, the agent runs a separate reviewer pass before the gate. The reviewer reads the artifacts
and its persona file, not the agent's draft reasoning. Where the tool offers a sub-agent, the pass runs there; with
`--with-reviewers`, the installed reviewer agent file is the read-only version of that role where the tool supports one. Otherwise the agent runs the pass as a separate step and records the verdict.
The verdict is `READY` or `NOT-READY`, with the findings in a review file. A `NOT-READY` verdict goes back to the lead for a
repair, up to the stage's `reviewer_max_iterations` (2 by default).

Scopes with `review_cap: off` or `review_cap: none` (`lean` and `express`) run no reviewer pass.

### The gate

When the artifacts and the review are done, the agent records that the gate is presented, sets the stage's mark to `[?]`,
and writes a completion message. It has a heading, a short factual summary, the artifact paths relative to the intent
folder, and the two replies you can give:

```text
Request changes
Approve and continue
```

Then the agent stops. Nothing runs until you reply in a new message. A gate is never approved by silence, by a reply that
is not about this gate, or by an instruction that says no approval is needed.

### Replying at a gate

Your reply is classified in its own words:

| Your reply | What the agent does |
|---|---|
| `Approve and continue` | Records `GATE_APPROVED`, then marks the stage `[x]` and records `STAGE_COMPLETED` |
| `Request changes: rename the handler to exportCsv` | Records `GATE_REJECTED`, reopens the stage, revises, and presents the gate again |
| `ok, but rename the handler` | Treated as a request for changes, not as approval |
| `Go with the recommended` | Applies only to this stage's open questions; the gate stays open |
| `Why do we need the header row?` | Answers the question; the gate stays open |
| `ok` (in an unclear context) | Unclear: the agent asks one short question and keeps the gate open |

Approval is recorded in a fixed order: the agent writes `GATE_APPROVED` first and only then changes the mark to `[x]`. The
state check rejects a `[x]` that has no approval for the stage. The approval must come after a `HUMAN_TURN` that lies
between the presentation and the approval, so the record shows that you, not the agent, said it.

The phase boundary is checked when the last stage of a phase completes: the agent writes a phase check with a verdict of
`pass` or `stop`. A `stop` blocks the next phase until you decide.

## 2. How replies are recorded

While an intent is active, every message you send is recorded as a `HUMAN_TURN` in `audit.md`, verbatim, before the agent
acts on it:

- Hook-enabled tools (see the table in the README) record it automatically through the prompt-submit hook.
- Otherwise the agent writes your message to `last-reply.md` and runs
  `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`.
- The script refuses to record the same words twice in a row, unless it is told a repeat is real (`--allow-repeat`).

Secrets never enter the record. Any credential-like value in your message, such as a token or a key, is replaced with
`[REDACTED]` before the record is written, and the agent does not repeat it in chat. If you paste a secret by accident,
rotate it; masking the audit log does not make a leaked value safe again.

Other things kept out of artifacts and code: account identifiers and secret values. Name a service in words and read the
value from the environment or your secret store.

## 3. Resuming a run

Say `resume the AI-DLC intent` or name the intent folder. The agent then:

1. Reads the artifacts of the stage in progress.
2. Reads `memory.md`, `audit.md` and `aidlc-state.md`, in that order.
3. Runs `aidlc.py status` and `aidlc.py validate-state`.
4. Resumes at the first stage marked `[-]` (in progress), `[?]` (a gate is open) or `[R]` (in review).

A `[?]` stage has an open gate, so the agent shows that gate again and waits. If `validate-state` reports a finding, the
state and the audit log disagree; the agent fixes that before it does anything else. A `[x]` without a `GATE_APPROVED` is
reopened, not trusted.

Once `validate-state` is clean, the agent records `RECOVERY_COMPLETED stage=<slug>` for the stage it resumes at.

### Recovery after compaction or a new session

A long run may lose its conversation context. The skill is built for that: the state lives in files, not in the chat.
After a compaction or a restart, the agent does not reconstruct the story from memory. It follows the same order as a
resume and never invents a stage history. If the files and the chat disagree, the files win, and the agent says what it
found. If you are not sure where things stand, ask for the status companion (`references/companion/status.md`): it reads
the state and the audit log and prints the stage counts, the next stage and the extensions, without changing anything.

## 4. Choosing a scope

Pick the lightest scope that matches the risk. The table in the README lists all twelve. Some practical rules:

- **`lean`** for a small change that you can describe in a sentence and that names its file or behaviour: a typo, a tweak,
  a one-line fix. It has three gates (requirements, code, build-and-test) and no design pass. If the change grows, the agent
  proposes a bigger scope and waits for your confirmation.
- **`bugfix`** for one specific bug in an existing codebase. It runs reverse engineering and requires a regression test.
- **`express`** for the lightest end-to-end run with no design pass and no reviewers.
- **`refactor`** when behaviour must not change. It skips skeleton work and keeps the existing suite as the check.
- **`security-patch`** for a CVE or vulnerability that must be fixed and deployed quickly.
- **`poc`** for a throwaway spike that answers whether something works.
- **`feature`** for a new feature with the full lifecycle at practical depth. A safe default for new product work.
- **`mvp`** for the core of a product that ships fast; operation is skipped.
- **`enterprise`** for regulated work that needs every stage and the full audit trail. It is the only scope with
  collaborators on by default.

The scope file's ceremony keys (depth, review cap, sensors, learnings, summary confirmation, plan approval, guard policy and
collaborators) can be changed in conversation. Ask, the agent confirms in one line, and it records the decision with
`DECISION_RECORDED question_kind=ceremony-<key>`. The latest decision wins.

## 5. Opt-in extensions

Extensions are opt-in rule packs. Each one asks one question in the requirements-analysis questions file, and the answer is
recorded with `EXTENSION_DECIDED`, then in the `## Extensions` table of `aidlc-state.md`.

| Extension | What it adds |
|---|---|
| `security` | SECURITY-01 to SECURITY-15 become blocking at every stage they apply to. A `Not Met` judgement is a blocking finding. Choose it for production-bound work. |
| `resiliency` | Failure-handling rules, judged per stage in the same way. |
| `property-based-testing` | Property-based test expectations for the code the stage covers. |

Enable one when the work needs it. Prototypes can skip the security rules, and the agent will record that you accepted the
risk in writing. Turning an extension on later is a ceremony change and is recorded the same way.

## 6. Operation stages (opt-in)

The operation phase runs live steps (provisioning, deployment, migrations, smoke and load tests, live monitoring reads) only
when `aidlc-state.md` contains `operation_opt_in: true` under `## Current Status`. The state starts with
`operation_opt_in: false`. An Operation stage asks you an opt-in question; answering A sets the line to `true`, and the
agent records `DECISION_RECORDED question_kind=operation-opt-in decision=yes`. You can withdraw it at any time (the
decision is `revoke`), and the latest decision wins. While the line reads `false`, the agent still writes the plans and
documents, and marks each live step `not run: operation opt-in not set`.

## 7. Memory layers and learnings

Team practices are read from layered memory under `aidlc/spaces/<space>/memory/`. Each stage reads the layers in order, and
for each topic the most specific non-empty layer wins:

1. `org.md`: framework defaults (for example, integration on the main branch by pull request). The Mandated and Forbidden
   rules here always apply.
2. `team.md`: the team's affirmed practices, written at the practices-discovery gate.
3. `project.md`: this project's own specialisation and corrections.
4. `phases/<phase>.md`: guardrails for one phase, read from the skill at phase start.

An empty section (only HTML comments) means nothing has been affirmed yet, and the layer above it is used. Edit `team.md` or
`project.md` when a practice is settled; do not expect the agent to decide it.

### Learnings

When a scope has `learnings: on` (`classic`, `feature`, `enterprise`, `mvp`, `poc`, `refactor`, `infra`, `security-patch` and
`workshop`; `lean`, `bugfix` and `express` have it off), the stage keeps a diary at `<intent>/memory.md` with four headings: Interpretation, Deviation,
Tradeoff and Open question. Each bullet is a UTC timestamp, the unit ID for a per-unit stage, a one-line summary and the
context. Before a stage's gate, the learnings step can move a correction you made, if you say so, into the space's memory
files. The stage files are never edited by this step.

## 8. Mob and ensemble collaborators

A stage has one lead role that owns its artifacts, and optional support roles that contribute. The stage's `mode` sets how
they work together:

- `inline`: the agent works through each role's perspective itself. No contribution files are written.
- `subagent`: the lead drafts, each support role writes its own contribution file from the draft alone, and the lead
  integrates them.
- `mob`: the lead drafts, the support roles review in parallel without seeing each other's notes, and the lead triages the
  objections. Two rounds at most.
- `pipeline`: an ordered chain, each link reading the previous handoff. The progress record shows where a chain stopped.

Support roles take part only when the scope's `collaborators` key is `on`. Each role's verdict is cited at the gate, and any
dissent is listed there, so you can see who disagreed and why. Ask for one contributions file per person, and the agent
records it as a `collaborators` change.

## 9. Per-tool notes

| Tool | What to expect |
|---|---|
| Claude Code | The skill, the `AGENTS.md` import through `CLAUDE.md`, and with `--with-hooks` reply recording, the five guards on Edit, Write, MultiEdit, NotebookEdit, Read, Grep, Glob and Bash, artifact recording after Edit, Write, MultiEdit, NotebookEdit and Bash, and a stop reminder the agent sees. |
| Codex | Skill and instruction block; with `--with-hooks` reply recording, the five guards on shell commands and file patches, artifact recording after them, and a stop reminder. Codex asks you to trust the hooks once. |
| Cursor | Skill and instruction block; with `--with-hooks` reply recording (`beforeSubmitPrompt`), the five guards (`preToolUse`, `beforeShellExecution`, `beforeReadFile`), artifact recording (`afterFileEdit`, `afterShellExecution`) and a stop reminder. |
| Copilot | Skill and instruction block; with `--with-hooks` reply recording (`prompt` field), the five guards (`preToolUse`), artifact recording (`postToolUse`) and a stop reminder, as `bash` entries. |
| OpenCode, Kilo Code | Skill and instruction block only. No hooks, so the rules are prompt-level, plus the script's refusals. The reviewer agent (with `--with-reviewers`) denies edit and shell. |
| Kiro | Skill in `.kiro/skills/ai-dlc/` and the instruction block; with `--with-hooks` reply recording (`UserPromptSubmit`), the five guards (`PreToolUse`, refusal by exit code 2), artifact recording (`PostToolUse`) and a stop reminder. |

The five guards are `write-guard`, `audit-guard`, `artifact-freeze`, `review-scope` and `install-guard`
(`plugins/ai-dlc/skills/ai-dlc/references/hooks.md`). `artifact-record` refuses nothing: after a tool runs and at the end of
the turn it records `ARTIFACT_CREATED` or `ARTIFACT_UPDATED`, marked `by=hook`, for each artifact file changed without a record. A refused call comes back to the agent with a message that starts with `AI-DLC:` and
says what to do instead. To turn one off for an intent, ask the agent, or set `- <hook>: off` under `## Hooks` in
`aidlc-state.md`.

On a tool without hooks, the gates still stop the run because the agent is told to stop, but nothing enforces it. Treat the
gate as a checkpoint you read, and review the diff before you approve.

## 10. Troubleshooting

Start with three commands, run from the project root:

```bash
python3 <skill>/scripts/aidlc.py status          # scope, depth, current stage, counts by mark
python3 <skill>/scripts/aidlc.py validate-state  # exit 1 when the state and the audit log disagree
python3 <skill>/scripts/aidlc.py next            # the next stage, or "none" when the scope is complete
```

`status` exits 1 with `no active space` or `no active intent` when nothing is active; start with `init`. `current stage: none`
with exit 0 means the intent's scope is complete.

`aidlc.py doctor` prints OK, WARN and ERROR lines about the skill files, the stage count and the active intent. It exits 1 only
on an ERROR. A WARN such as `lint: not available` means the project has no script the agent can use; the agent records that
as `not available` and asks you what to run. It never invents a build or test command.

Common problems:

- **`validate-state` reports a `[x]` with no approval.** The stage is reopened by the agent. Do not edit `audit.md` by hand;
  the agent records the correct events.
- **The agent asks the same question twice.** Check the questions file: a blank `[Answer]:` tag means the answer was not
  written back. Fill it, or tell the agent which letter you chose.
- **A hook did not record a reply.** Check the hook trust prompt (Codex) and the hook file location. Run `aidlc.py human-turn`
  for the message in the meantime.
- **A write outside `aidlc/` is denied (Claude Code).** The plan is not approved yet. Approve the plan question, or answer the
  question that the guard names.
- **An installed skill seems out of date.** Re-run the installer with `--force` to overwrite the copied files that differ. The
  installer is idempotent for identical files.
- **`install.py` prints a `WARNING ... reads N copies of the skill` line.** The tool reads more than one copy of the skill
  folder. The copies are still written. Keep one of the named folders and delete the other, or accept the duplicate.

## 11. FAQ

**Can I skip a gate?** No. The agent does not skip gates, even when you ask it to move faster. You can make a decision
quicker by approving a gate as soon as it is presented, or by choosing a lighter scope before the run starts.

**Can I approve everything in advance?** No. Approval is recorded per gate, after the person has seen that gate. A message
such as "approve whatever comes up" is not an approval of any gate; the agent will still wait at each one.

**Can I change the scope in the middle of a run?** Yes, but the change is proposed by the agent with its reasons, and you
confirm it. Then the agent records `SCOPE_CHANGED` and updates the Scope line.

**What if the agent is wrong about a fact in an artifact?** Reply `Request changes` with the correction. The agent revises
the artifact, records `ARTIFACT_UPDATED`, and presents the gate again. If the error is in a reviewed artifact, the reviewer
runs again.

**Does the skill write application code?** Only after the intent exists and the plan gate of the scope's planning stage is
approved. Application code goes into the workspace the plan names, never under `aidlc/`.

**Where are the rules?** `plugins/ai-dlc/skills/ai-dlc/SKILL.md` is the entry point and holds the rules that always apply. The detail is
under `plugins/ai-dlc/skills/ai-dlc/references/`, and the `Load when` table in `SKILL.md` says which file to read for each situation.

**Does the skill call a network service?** The helper scripts make no network calls, and the skill itself adds no service.
Whatever the agent's tool can reach is governed by that tool, not by the skill.

**Can I use it on a project that already has code?** Yes. The scopes with `existing_code: true` (`bugfix`, `refactor`,
`security-patch`) run reverse engineering first. `lean` also has `existing_code: true`, but it skips reverse engineering, so
the person names the file or behaviour to change instead. Workspace detection tells the agent whether the project is greenfield or
brownfield.

**Is the evaluation result a guarantee?** No. The latest behaviour scenarios pass 26 of 27 (1 not completed), each on a single execution (the plan's 3-execution rule was not applied,
for cost), and the latest results are in `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`. The skill is a process with checks, not a proof that every run is correct.
