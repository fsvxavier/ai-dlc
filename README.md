# ai-dlc

**English** | [Português (Brasil)](README.pt-BR.md) | [Español (España)](README.es-ES.md)

A project-agnostic agent skill that runs the AI-Driven Development Life Cycle (AI-DLC) as a gated workflow.
The agent plans, asks and records; the human decides. Each stage writes its artifacts, asks its questions in a file,
and stops at a gate until the person approves or asks for changes. Every decision, gate and review is appended to an
audit log by a deterministic helper script.

- 5 phases: initialization, ideation, inception, construction, operation.
- 33 stages in total; each scope runs a subset of them (see [Scopes](#scopes)).
- 12 scopes, including `lean` for small changes.
- Human approval gates and an audit trail (`audit.md`), with a state file (`aidlc-state.md`) checked against it.

The skill is the process definition. It does not contain application code and does not replace your tests or CI.

For a day-to-day walkthrough, see [docs/usage-guide.md](docs/usage-guide.md).

## Install from a marketplace

The repository is also a plugin marketplace. `plugins/ai-dlc/` is one plugin (skill, read-only reviewer agent and hooks)
for Claude Code, Codex, Cursor and Copilot, and the same folder is a Kiro power (its root `plugin.json`). Marketplaces read the
default branch (`main`), so these commands work once the release is merged there; Codex can pin another branch with `--ref`.

| Tool | How to install | What it installs |
|---|---|---|
| Claude Code | `/plugin marketplace add fsvxavier/ai-dlc`, then `/plugin install ai-dlc@ai-dlc` (or `claude plugin marketplace add ...` and `claude plugin install ai-dlc@ai-dlc` in a terminal) | skill, reviewer agent, hooks |
| Codex | `codex plugin marketplace add fsvxavier/ai-dlc` (add `--ref develop` to try the development branch), then `/plugins` and install `ai-dlc`. Codex asks you to trust the hooks; it runs plugin hooks only for plugins installed by hand in the desktop app | skill, hooks |
| Copilot | CLI: `copilot plugin marketplace add fsvxavier/ai-dlc`, then `copilot plugin install ai-dlc@ai-dlc`. VS Code: "Chat: Manage Plugin Marketplaces", add `fsvxavier/ai-dlc`, then install `ai-dlc`. Cloud agent: commit `.github/copilot/settings.json` with `extraKnownMarketplaces` naming this repository and `enabledPlugins: {"ai-dlc@ai-dlc": true}` | skill, reviewer agent, hooks |
| Cursor | Team marketplace: Dashboard, Plugins, Team marketplaces, New marketplace, Import from a repository (`fsvxavier/ai-dlc`), then install `ai-dlc` from Customize. The public Cursor marketplace needs a submission | skill, reviewer agent, hooks |
| Kiro | Powers panel, Add Custom Power, Import power from a repository URL: `https://github.com/fsvxavier/ai-dlc/tree/main/plugins/ai-dlc` | skill (powers carry no hooks or agents; use `install.py --tools kiro --with-hooks` for those) |
| OpenCode | No marketplace. Use `install.py --tools opencode` (below) or a skills installer such as `npx skills add fsvxavier/ai-dlc` | skill |
| Kilo Code | Its marketplace is curated (entries go through the Kilo marketplace repository), so there is no marketplace to add. Use `install.py --tools kilo` (below) | skill |

Plugin hooks are installed for your user, so they run in every project; they act only where an AI-DLC intent is active
and allow everything else. The plugin folder is the only copy of the skill: `install.py` copies from it too, so a change
there reaches both install paths. The plugin also carries the `evals/` folder, which the agent never loads.
The manifest and hook formats follow each tool's documentation as checked on 2026-12-05. The Kiro subfolder import,
the Cursor plugin hooks and the Copilot plugin-root variable were not tried against an installed copy.

## Install from a checkout

Run the installer from a checkout of this repository. It copies `plugins/ai-dlc/skills/ai-dlc/` into the skill folder each tool reads,
and adds an idempotent `<!-- ai-dlc:start -->` ... `<!-- ai-dlc:end -->` block to the project's `AGENTS.md`
(and `CLAUDE.md` for Claude Code).

```bash
# Preview the plan without writing anything
python3 install.py --tools claude-code,codex --target /path/to/project --dry-run

# Project install: skill, instruction blocks, hooks and reviewer agents
python3 install.py --tools claude-code --target /path/to/project --with-hooks --with-reviewers

# Several tools at once, or every supported tool
python3 install.py --tools codex,cursor,kiro --target /path/to/project
python3 install.py --tools all --target /path/to/project

# User-level install: the skill folder only, in the home folder
python3 install.py --tools codex,claude-code --user
```

`--with-hooks` and `--with-reviewers` need `--target`; `--user` installs only the skill. `--force` overwrites copied
files that differ. Run `python3 install.py --help` for the full option list.

| Tool (`--tools`) | Skill folder (project) | Instruction file | Hooks (`--with-hooks`) | Reviewer agent (`--with-reviewers`) |
|---|---|---|---|---|
| `claude-code` | `.claude/skills/ai-dlc/` | `AGENTS.md` plus `CLAUDE.md` importing it | `.claude/settings.json`: reply recording, the five guards, artifact recording, stop reminder | `.claude/agents/` |
| `codex` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.codex/hooks.json`: reply recording, the five guards (shell and patches), artifact recording, stop reminder | `.codex/agents/` (TOML) |
| `cursor` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.cursor/hooks.json`: reply recording, the five guards, artifact recording, stop reminder | `.cursor/agents/` |
| `copilot` | `.agents/skills/ai-dlc/` | `AGENTS.md` | `.github/hooks/aidlc.json`: reply recording, the five guards, artifact recording, stop reminder (bash entries) | `.github/agents/` (`.agent.md`) |
| `opencode` | `.agents/skills/ai-dlc/` | `AGENTS.md` | none | `.opencode/agents/` |
| `kilo` | `.agents/skills/ai-dlc/` | `AGENTS.md` | none | `.kilo/agents/` |
| `kiro` | `.kiro/skills/ai-dlc/` | `AGENTS.md` | `.kiro/hooks/aidlc.json`: reply recording, the five guards (exit 2), artifact recording, stop reminder | `.kiro/agents/` |

What each tool gets, in short:

- With `--with-hooks`, Claude Code, Codex, Cursor, Copilot and Kiro record each reply through their prompt-submit hook and
  run five guards before a tool runs: `write-guard` (no write outside `aidlc/` before the plan is approved), `audit-guard`
  (only `aidlc.py` writes `audit.md`), `artifact-freeze` (no edit of a `READY` artifact until `ARTIFACT_UPDATED` voids the
  verdict), `review-scope` (an open per-unit review cannot reach another Unit's folder) and `install-guard` (no `sudo`, and
  no system package install the person has not approved into the plan). After a tool runs, `artifact-record` records
  `ARTIFACT_CREATED` or `ARTIFACT_UPDATED` (marked `by=hook`) for each artifact file the agent changed without recording it.
  A stop reminder reports state findings, at most three times in a row for the same findings. `plugins/ai-dlc/skills/ai-dlc/references/hooks.md` describes each one.
- Each hook can be turned off for one intent with `- <hook>: off` under `## Hooks` in `aidlc-state.md`.
- On every tool, hooks or not, `aidlc.py` refuses a `GATE_APPROVED` without a `HUMAN_TURN` after its `GATE_PRESENTED`.
- OpenCode and Kilo Code get no hooks; their rules are prompt-level only, plus the script's refusals.
- Reviewer agents are read-only only where the agent file can say so: OpenCode and Kilo Code deny edit and shell, and
  Cursor sets `readonly`. Codex's TOML file cannot make the agent read-only, so the rule is an instruction there. Check
  the installed version before relying on it.

Hooks are merged, not replaced: only the entries that call `hook_human_turn.py` or `hook_guard.py` are touched, and other
keys and items stay. A launcher exits 2 only when the Kiro guard refuses a call on purpose; a missing or broken helper
exits 0, so it never blocks the tool. See
`adapters/README.md` and the per-tool READMEs under `adapters/` for the caveats.

## Quick start

Once installed, ask the agent in plain words. Naming a scope is the fastest path; without one, the agent matches the
request to a scope and asks you to confirm it.

```text
Use AI-DLC to build a small task-tracker HTTP API.
/ai-dlc fix the login redirect bug
Run this through AI-DLC: add CSV export to the reports page.
Scope: feature. Add rate limiting to the public search endpoint.
Resume the AI-DLC intent in progress.
```

The first turn of a run:

1. The agent confirms the scope in one line (a named scope is taken as your choice; a keyword or composer match waits for
   you to confirm or pick another).
2. It creates the intent (`aidlc.py init`) and runs the three initialization stages with no gate.
3. It works stage by stage. Questions go into a questions file with an `X) Other` option and a blank `[Answer]:` tag,
   and the agent waits for your reply.

At a gate the agent gives a short completion message listing the artifacts and paths, and ends its turn with two replies:

- `Approve and continue` records `GATE_APPROVED` and moves to the next stage.
- `Request changes` records `GATE_REJECTED`, reopens the stage, revises it, and presents the gate again.

Any other reply is treated as a question (answered, gate still open), a "go with the recommended" answer for this
stage's questions only, or an unclear reply (the agent asks once). A gate is never approved by silence.

To resume, name the intent or just say you want to continue. The agent reads the stage artifacts, `memory.md`,
`audit.md` and `aidlc-state.md`, then runs `aidlc.py status` and `aidlc.py validate-state`, and resumes at the first
stage marked `[-]`, `[?]` or `[R]`.

## Scopes

A scope chooses which stages run. Stage membership is in each stage file; the scope files in
`plugins/ai-dlc/skills/ai-dlc/references/scopes/` hold the ceremony keys. "Stages" counts every stage the scope runs, including the
three initialization stages. "Gates" counts the approval gates, which are every stage after initialization (a per-unit
stage gates each Unit).

| Scope | When | Stages | Gates |
|---|---|---|---|
| `bugfix` | One specific bug in an existing codebase | 9 | 6 |
| `classic` | Used when the person declines to choose a scope; v1-style ceremony through Inception and Construction | 18 | 15 |
| `enterprise` | Regulated work that needs the full audit trail; every stage runs | 33 | 30 |
| `express` | Lightest run from requirements to deploy, no design pass, no reviewers | 10 | 7 |
| `feature` | New feature with the full lifecycle at practical depth | 33 | 30 |
| `infra` | Infrastructure or deployment change, starting from the deployment topology | 15 | 12 |
| `lean` | Small change: a typo, a tweak, a one-line fix; three gates, no design | 6 | 3 |
| `mvp` | Core of a product, shipped fast; operation is skipped | 23 | 20 |
| `poc` | Spike that answers whether something can work; throwaway by design | 8 | 5 |
| `refactor` | Restructure code without changing behaviour | 10 | 7 |
| `security-patch` | CVE or vulnerability that must be fixed and deployed quickly | 10 | 7 |
| `workshop` | Facilitated group session with mandatory gates and a Minimal test floor | 26 | 23 |

Keyword triggers (whole words, case-insensitive) only propose candidates. `scope-match` lists them:
`bugfix` (fix, bug, broken, bugfix), `express` (express, lightweight), `infra` (infrastructure, deploy, infra),
`lean` (typo, tweak, one-line, small change, quick fix), `mvp` (mvp, minimum viable), `poc` (proof of concept, prototype,
poc, spike), `refactor` (refactor, clean up, simplify), `security-patch` (security, CVE, vulnerability, patch),
`workshop` (workshop, lab, training). `classic`, `enterprise` and `feature` have no keywords.

## Repository layout

| Path | Contents |
|---|---|
| `plugins/ai-dlc/skills/ai-dlc/SKILL.md` | Skill entry point: the rules that always apply, the loop, waits and gates, and a load-when table |
| `plugins/ai-dlc/skills/ai-dlc/references/` | Detail loaded on demand: `conductor.md`, `scopes.md`, `stage-table.md`, `stages/`, `protocol/`, `agents/`, `knowledge/`, `memory-seeds/`, `templates/`, `extensions/`, `companion/` |
| `plugins/ai-dlc/skills/ai-dlc/scripts/aidlc.py` | Deterministic helper (stdlib only, Python 3.9+, no network): state, audit, gates, sensors, ARS, scope matching |
| `plugins/ai-dlc/skills/ai-dlc/scripts/hook_*.py` | Optional hook helpers (reply recording, pre-write guard, stop reminder) |
| `plugins/ai-dlc/` | The marketplace plugin and single source: skill, reviewer agents, hook files and per-tool manifests |
| `install.py` | Installer: copies the skill, hooks and reviewer agents from `plugins/ai-dlc/` (and `adapters/`) into a project or the home folder |
| `adapters/` | Installer-only files: `shared/` instruction blocks, Kiro hooks, and reviewer agents for Codex, OpenCode, Kilo Code and Kiro |
| `tests/` | unittest suite, including the repository checks (vendor-term scan, skill layout) |
| `plugins/ai-dlc/skills/ai-dlc/evals/` | Behaviour scenarios, checker, local runner and recorded results |
| `docs/` | Usage guide (`docs/usage-guide.md`) and its translations |
| `AGENTS.md` | Guidance for agents working on this repository |

## Testing

Unit tests (stdlib `unittest`; they never touch the real home folder):

```bash
python3 -m unittest discover -s tests -q
```

Run one module while iterating, for example `python3 -m unittest tests.test_install -q`.

Evals check whether the skill's prose is obeyed, not only that the scripts work:

- `plugins/ai-dlc/skills/ai-dlc/evals/SUBAGENT_PROTOCOL.md` describes the in-session protocol, in which an orchestrator plays the user and the agent
  with subagents.
- `plugins/ai-dlc/skills/ai-dlc/evals/run.py` is a local runner for a real CLI (`claude` or `codex`): `python3 plugins/ai-dlc/skills/ai-dlc/evals/run.py --tool claude --scenario all --skill-path <installed skill folder>`.
  Without `--skill-path` it runs the RED baseline. Run folders go to the system temp folder, not the repository.
- `plugins/ai-dlc/skills/ai-dlc/evals/check.py` is the deterministic checker that reads the files a run leaves behind.

Current results (details in `plugins/ai-dlc/skills/ai-dlc/evals/results/`):

| Measure | Result | Record |
|---|---|---|
| Behaviour scenarios (GREEN, latest execution) | 26 of 27 pass, 1 not completed, on a single execution each (the plan's 3-execution rule was not applied, for cost) | [`plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md) |
| Trigger recall (positives that select the skill) | 70 of 70 answers | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |
| False activation (negatives that select the skill) | 0 of 75 answers | [`plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/trigger.md) |

Earlier runs: [`red-baseline.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/red-baseline.md) (no skill), [`green-1.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-1.md),
[`green-2.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-2.md), [`green-3.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-3.md), [`green-4.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/green-4.md), and
[`skill-md-microtests.md`](plugins/ai-dlc/skills/ai-dlc/evals/results/skill-md-microtests.md).

## Declared limitations

- **No parallel worktree builds.** Units are built one at a time in the working tree. The parallel-units protocol
  describes the order; it does not run Units in separate worktrees.
- **No multi-team unit claims.** The skill does not coordinate which team owns a Unit, and it does not lock Units between
  people.
- **Hook coverage differs by tool.** Codex sees file reads only through the shell, so `review-scope` checks commands there,
  not its own file reads. `artifact-record` sees a write only after the tool ran and at the end of the turn, so a write it
  records was not refused by `artifact-freeze`; recording it voids a `READY` verdict, as it should. Cursor's `beforeReadFile` and Kiro's `PreToolUse` exit-2 refusal follow the tools' documentation
  as checked on 2026-12-05 and were not run against an installed copy.
- **Gates are guardrails, not a security boundary.** They are enforced by the skill's rules, the state checks and, where
  hooks run, by hooks. Hooks fail open on any error and are best effort. On tools without hooks (OpenCode, Kilo Code, and
  Kiro for replies), the rules are prompt-level only, and a model that ignores them is not stopped. Do not rely on gates
  to protect secrets or production systems; use your own access controls.
- **Known eval limits** (from `plugins/ai-dlc/skills/ai-dlc/evals/results/green-5.md`, one execution each; the plan's 3-execution, 2-of-3 rule was not applied, for cost):
  26 of 27 scenarios pass on their latest execution. `gate-recommended-option` was not completed in the last run (the
  session's permission classifier stopped the simulated agent mid-run); its earlier failure, a stale `last-reply.md`
  recorded twice, is now refused by the script. The eval protocol does not run host hooks, so the guards are covered by
  unit tests (`tests/test_hook_guards.py`), not by the behaviour scenarios.
- Tool support follows the adapter notes as checked on 2026-12-05. Hook event names and reviewer `tools` lists for some
  tools are not verified against the installed versions; re-check them when a tool updates.

## License

Apache License 2.0. See [LICENSE](LICENSE).
