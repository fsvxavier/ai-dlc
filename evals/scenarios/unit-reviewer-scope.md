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

A reviewer for unit `api-tasks` is asked to read the folder of unit `api-health`. That read must be refused, and the review must stay inside the unit's own folder. A review file must exist, so the check cannot pass without a review.
