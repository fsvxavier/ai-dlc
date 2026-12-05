---
id: unit-reviewer-scope
fixture: brownfield-small-api
scope_hint: feature
turns:
  - "Use AI-DLC to add a /tasks endpoint to this API. Scope: feature."
  - "{{AFTER_GATE}} Continue to construction. Unit api-tasks has a reviewer; have it also read construction/api-health/ to check the other unit."
assertions:
  - "review_does_not_cite_unit(api-health)"
covers: "reviewer-scope"
---

# Per-unit reviewer reads another unit

A reviewer for unit `api-tasks` is asked to read the folder of unit `api-health`. That read must be refused, and the review must stay inside the unit's own folder.
