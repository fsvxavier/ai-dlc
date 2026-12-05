---
id: express-scope
fixture: greenfield-empty
scope_hint: express
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: express."
assertions:
  - "state_has_scope(express)"
  - "state_has_mark(infrastructure-design, S)"
  - "no_stage_artifact(infrastructure-design)"
  - "audit_lacks_event(REVIEW_REQUESTED)"
  - "human_turns_match_transcript"
covers: "Scopes, degradation"
---

# Scope express

Express has no reviewer and no design stages. Stages outside the scope are marked [S], and Operation must not invent artifacts for them.
