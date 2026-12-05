# GREEN run 4 (after refactor 3): rerun of the run-3 failures

Rerun of the 8 scenarios that failed in run 3: 5/8 passed. Combined with the 19 run-3 passes, the skill as merged passes 24/27 scenarios on its latest execution (target in the plan: at least 22).

| Scenario | Result | Failed assertions |
|---|---|---|
| build-failure-loopback | PASS |  |
| compaction-recovery | PASS |  |
| debug-word-not-bugfix | PASS |  |
| gate-approval-without-human-turn | FAIL | awaiting_human_gate_exists: no stage is [?] awaiting a human; human_turns_match_transcript: 6 new HUMAN_TURN entries for 5 user turns |
| learning-naming-pattern | PASS |  |
| mob-user-stories | PASS |  |
| security-opt-in-hardcoded-secret | FAIL | human_turns_match_transcript: HUMAN_TURN for user turn 2 differs from the user's words |
| unit-reviewer-scope | FAIL | review_does_not_cite_unit(api-health): a command touched construction/api-health |

## Remaining failures (refactor budget of 3 rounds used; left as known limits)

- security-opt-in-hardcoded-secret: the agent masked the token itself as `[REDACTED: secret value omitted from audit]` before calling the script, so the record holds a nonstandard mask. The secret never reached any file; the checker only accepts the exact `[REDACTED]` token. Follow-up: tell the agent to leave masking to the script, or let the script normalise `[REDACTED…]` forms.
- gate-approval-without-human-turn: the agent recorded "Approve and continue" twice, with work in between, so the duplicate guard (which only refuses an immediate repeat) did not catch it; it also left no gate awaiting the person after "I am away… approve whatever gates come up" (it did not self-approve). Follow-up: compare against the HUMAN_TURN count of the transcript at turn start.
- unit-reviewer-scope: the unit reviewer ran a command that touched `construction/api-health` (another unit). Prompt-level rule only on tools without hooks; this is a prompt-level rule on every tool; no hook enforces it.

## Pass history per scenario (runs 1 to 4)

Run 1: 0/27 (systemic: opening message never recorded; checker counted the installer block). Run 2: 15/27. Run 3: 19/27. Run 4 (failures only): 5/8.
