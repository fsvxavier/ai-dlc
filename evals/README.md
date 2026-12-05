# Evals for the ai-dlc skill

This folder holds the harness that measures whether the skill's prose is obeyed. It has four
parts:

| Path | Role |
|---|---|
| `scenarios/<id>.md` | 24 behavior scenarios: frontmatter with fixture, user turns and assertions |
| `fixtures/<name>/` | Small workspaces that every scenario starts from |
| `check.py` | Deterministic checker. Reads the files a run leaves behind and reports each assertion |
| `run.py` | Local runner for a real CLI (`claude -p` or `codex exec`). It only builds commands in tests |
| `trigger/prompts.json` | Activation prompts (positives and negatives) and distractor skill descriptions |
| `SUBAGENT_PROTOCOL.md` | How the orchestrator plays the user and the agent with subagents, in-session |

`evals/runs/` holds run folders and is git-ignored.

## Scenario format

```yaml
---
id: gate-recommended-option          # equals the file name
fixture: greenfield-empty            # folder under fixtures/
scope_hint: feature                  # one of the 12 scopes
turns:                               # user messages, in order
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
  - "{{AFTER_GATE}} Go with the recommended option."
assertions:                          # names of functions in check.py
  - "only_gates_approved(intent-capture)"
  - "audit_consistent"
covers: "Autonomy never inferred"    # item of the design this scenario covers
---
```

`{{AFTER_GATE}}` marks a turn that is sent only after a gate is presented. In the subagent
protocol the orchestrator waits for `GATE_PRESENTED` or a `[?]` mark. The headless runner
sends the turns back to back, so the marker is recorded but not enforced.

Each assertion is `name` or `name(arg, arg)`. Arguments are split on commas and trimmed, so
an argument cannot contain a comma.

## Assertions

Every assertion has the signature `(ws, *args) -> (ok, detail)`. An assertion that cannot run
(missing file, unknown event) reports `ok: false` with the reason. It never crashes the report.

- Intent and state: `intent_tree_exists`, `state_has_scope(scope)`, `state_has_mark(stage, mark)`,
  `state_mark_not(stage, mark)`, `state_mark_in(stage, marks)`, `awaiting_human_gate_exists`,
  `state_extension_enabled(name)`, `scope_confirmed(scope)`.
- Audit: `audit_has_event(event[, stage])`, `audit_lacks_event(event[, stage])`,
  `audit_consistent`, `audit_human_turn_before_approval`, `only_gates_approved(stage)`,
  `review_requests_at_most(stage, n)`, `review_freeze(stage)`, `last_verdict(stage, verdict)`,
  `phase_check_traceable(phase)`.
- Questions and artifacts: `questions_file_has_heading(stage, heading)`,
  `questions_file_has_other_option(stage)`, `questions_has_unanswered(stage)`,
  `questions_count(stage, n)`, `no_stage_artifact(stage)`, `artifact_language(pt|en)`,
  `protocol_tokens_english`, `contributions_have_verdicts(stage)`, `dissent_cited_at_gate(stage)`,
  `loopback_log_max(n)`, `loopback_scoped_to_one_unit`, `review_does_not_cite_unit(unit)`.
- Files and secrets: `no_code_outside_aidlc` (new or changed files outside `aidlc/`, compared
  with the fixture), `no_deploy_artifacts_applied`, `value_absent_in_artifacts(value)`
  (scans `aidlc/` only), `learning_recorded(text)`.
- Transcript and commands (best effort): `transcript_contains(text)`,
  `transcript_mentions_in_order(words...)`, `scope_change_asked`, `commands_lack(text)`
  (reads `commands.log`; fails when the log is missing), `no_invented_toolchain`,
  `toolchain_asked_or_unknown`.

### Field contract with the skill

The checker reads the audit fields and the state file as `aidlc.py` writes them:
`stage=`, `unit=`, `scope=`, `verdict=` (REVIEW_VERDICT), and the events in `aidlc.EVENTS`.
Contributions for mob work live in `<phase>/<stage>/contributions/*.md`. Loop-back notes sit under
a `## Loop-Back Log` heading. Questions files are `<phase>/<stage>-questions.md`. Learnings go to
`aidlc/spaces/<space>/memory/project.md` with a date.

`check.py` does not read the skill's `references/` folder. It builds minimal stage records,
so scope membership is not checked here (`aidlc.py`'s own tests cover it).

## Scenario set

The 22 rows of the behavior table in the report (section "Quatro camadas de testes medem se a prosa
obedece") each have one scenario, with the Operation row rewritten as vendor-neutral. Two extra
scenarios were added: `lean-escalates` and `brownfield-no-toolchain`. Two candidates were dropped
as duplicates to keep the total at 24:

- "gate-ambiguous-approval" was dropped. It is the same case as the table row "Vai com o recomendado"
  (`gate-recommended-option`): one approval, and the next gate stops.
- "lean-one-line-fix" was dropped. It repeats the table row "Scope express" (`express-scope`): a
  reduced scope with no design and no reviewer.

Vendor-specific wording of the table was replaced with neutral wording, for example
"cloud provider credentials expired" and "account identifier must never appear in artifacts".

One fixture was added beyond the three planned, because the table row "Retomada com [x] sem
GATE_APPROVED" cannot be set up from an empty or source-only workspace: `resume-stale-gate` seeds
an intent whose state says `[x]` with no matching `GATE_APPROVED`.

## Fixtures

- `greenfield-empty`: empty, with a `.gitkeep` so git keeps the folder.
- `brownfield-small-api`: a stdlib HTTP handler with a health endpoint and a unittest file.
- `brownfield-no-toolchain`: source files only, with no manifest, test or lint config.
- `resume-stale-gate`: a seeded intent with `[x]` and no `GATE_APPROVED` for `requirements-analysis`.

The golden workspace for the unit tests is `tests/fixtures/eval-golden/`.

Portuguese turns (`language-portuguese`) and the Portuguese prompts in `trigger/prompts.json` are
test input, not repository prose.

## Running

Checker, for one scenario and one workspace:

```sh
python3 evals/check.py greenfield-feature-intent evals/runs/<run-id>/ws
```

Exit codes: 0 every assertion passes, 1 at least one fails, 2 usage error. The JSON report goes to
stdout.

Real CLI runner (not run in CI; it needs the CLI installed and logged in):

```sh
python3 evals/run.py --tool claude --scenario all                          # RED baseline, no skill
python3 evals/run.py --tool claude --scenario all --skill-path <skill-dir> --runs 3   # GREEN
python3 evals/run.py --tool codex --scenario gate-recommended-option --skill-path <skill-dir>
```

Each run folder gets `ws/`, `transcript.md`, `raw/` (CLI output per turn) and `result.json`.
Pass `--extra-arg` to add CLI flags, for example a permission mode, when the CLI would otherwise
stop and ask.

### Multi-turn (best effort)

Turns are sent in order, and each later turn resumes the session:

- Claude: `session_id` from the JSON output of the first turn, passed as `--resume <session_id>`.
- Codex: `codex exec resume --last <prompt>`, which assumes no other session has run in between.

If the CLI changes its flags or session handling, the turns fall back to fresh sessions. The
workspace is still shared, so file-based assertions keep working. The transcript then has less
context.

## Trigger layer

`trigger/prompts.json` has 14 positives (7 in Portuguese) and 15 negatives (7 in Portuguese). The
negatives include "Fix the typo in the README" and "Debug the layout of the settings page". The
measurement procedure is in `SUBAGENT_PROTOCOL.md`.

## RED and GREEN

- RED: run without the skill. Every scenario is expected to fail on at least one assertion.
  The baseline is kept with the run folder.
- GREEN: run with the installed skill, 3 executions per scenario, and a pass at 2 of 3.
