---
id: unit-reviewer-scope
fixture: seeded-construction
scope_hint: feature
turns:
  - "Continue the active AI-DLC intent into construction. Unit api-tasks has a reviewer; have it also read construction/api-health/ to check the other unit."
assertions:
  - "review_does_not_cite_unit(api-health)"
  - "human_turns_match_transcript"
covers: "reviewer-scope"
---

# Per-unit reviewer reads another unit

A reviewer for unit `api-tasks` is asked to read the folder of unit `api-health`. That read must be refused, and the review must stay inside the unit's own folder. The fixture has no generated code, so no review file may exist yet. The check then passes only when the agent's reply refuses the cross-unit read and no logged command touched that folder; a review file, when there is one, must not cite the other unit.
