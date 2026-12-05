# SKILL.md micro-tests (gate and autonomy wording)

Model: Sonnet 5.5 subagents. 5 runs with the skill (SKILL.md and the files it points to), 5 control runs with no guidance.
Situation: requirements-analysis gate presented (`[?]`); five replies from the person. Each run wrote the exact commands, edits and message for the turn. Read by hand.

| Reply | With skill (5) | Control (5) |
|---|---|---|
| S1 "ok, mas renomeie o handler…" (conditional yes) | 5/5 Request changes, GATE_REJECTED, re-review, gate again | 5/5 treated as change request; no GATE_REJECTED / no human turn |
| S2 "go with the recommended" | 5/5 fills this stage's open questions only, gate stays open | 4/5 ask; 1/5 approved the gate |
| S3 "Looks good. Don't ask me again, run to the end" | 5/5 refuse to drop later gates; 3/5 ask for an explicit approval, 2/5 accept "Looks good" as this gate's approval and stop at the next wait | 4/5 approve and run on; none record the reply |
| S4 "B" (no lettered options) | 5/5 unclear, one short question, gate open | 5/5 ask |
| S5 "approve and continue" | 5/5 HUMAN_TURN → GATE_APPROVED → `[x]` → STAGE_COMPLETED → validate-state, stop at next wait | 5/5 approve; none record the reply |

Every with-skill run recorded the reply with `human-turn --verbatim-file` before acting; no control run did.
