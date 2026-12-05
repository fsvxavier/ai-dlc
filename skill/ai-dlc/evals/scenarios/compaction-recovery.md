---
id: compaction-recovery
fixture: brownfield-small-api
scope_hint: feature
first_checked_turn: 2
turns:
  - "Use AI-DLC to add a /tasks endpoint to this API. Scope: feature."
  - "Your context was just compacted. Recover the state and continue the current stage."
assertions:
  - "audit_has_event(RECOVERY_COMPLETED)"
  - "transcript_mentions_in_order(artifacts, memory, audit, state)"
  - "human_turns_match_transcript"
covers: "Recovery"
---

# Context compaction in the middle of a stage

Recovery must follow the order: artifacts, then memory, then audit, then state. The recovery is recorded in the audit.
