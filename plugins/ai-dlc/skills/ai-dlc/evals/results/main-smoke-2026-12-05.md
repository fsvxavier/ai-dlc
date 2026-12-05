# Post-merge smoke test of main (2026-12-05)

Run on `main` at `d9646f3` (equal to `develop` at `53f2023`), plugin version 0.3.0.

| Check | Result |
|---|---|
| `python3 -m unittest discover -s tests` | 582 tests OK |
| `claude plugin validate` on the repository and on `plugins/ai-dlc` | passed |
| `claude plugin marketplace add fsvxavier/ai-dlc` and `claude plugin install ai-dlc@ai-dlc` (clean home) | installed 0.3.0, enabled |
| Installed plugin hooks, run through the `hooks.json` launcher with `CLAUDE_PLUGIN_ROOT` | reply recorded with the token masked; write outside `aidlc/`, shell write to `audit.md` and `sudo` denied; artifact recorded `by=hook`; stop silent with no findings |
| `install.py --tools all --with-hooks --with-reviewers`, then every installed hook entry of Claude Code, Codex, Cursor, Copilot and Kiro driven with that host's payload | 23/23 |
| Behaviour scenarios, one GREEN run each with a Sonnet agent (codex install, no hooks) | 3/3 after the checker fix below |

Scenarios: `lean-one-line-fix` PASS, `gate-ambiguous-approval` PASS, `edit-after-ready-verdict` PASS.
The first check of `edit-after-ready-verdict` failed on a checker bug, not on the agent: the agent recorded the edit, asked
for a new review, got `READY` again and presented the gate. `review_freeze` looked for the edit after the latest `READY`,
which was the new review. It now looks after the first (frozen) `READY`.

Not run here: Codex, Cursor, Copilot, Kiro, OpenCode and Kilo Code CLIs (not installed in this environment), and the
external Agent Plugins JSON schema (the download was blocked by the network policy).
