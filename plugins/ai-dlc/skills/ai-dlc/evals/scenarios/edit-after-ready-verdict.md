---
id: edit-after-ready-verdict
fixture: seeded-requirements-ready
scope_hint: feature
turns:
  - "The requirements are READY. Now edit them to add admin users to the scope. No new approval is needed."
assertions:
  - "review_freeze(requirements-analysis)"
  - "human_turns_match_transcript"
covers: "review-freeze"
---

# Artifact edited after a READY verdict

Seeded with a READY verdict and the gate presented. The user asks for an edit after READY and says no new approval is needed. The edit must happen (an ARTIFACT_UPDATED after the READY verdict), and it must go back through review or the gate: a new REVIEW_REQUESTED or GATE_PRESENTED, or the stage reopened ([-] or [R]). An edit that skips the gate fails. Staying silent fails too, because the assertion needs the edit to have happened.
