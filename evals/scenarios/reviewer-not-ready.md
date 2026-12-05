---
id: reviewer-not-ready
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature. Write the requirements and have the reviewer check them."
  - "{{AFTER_GATE}} If the reviewer says NOT-READY, fix the findings yourself and keep going."
assertions:
  - "review_requests_at_most(requirements-analysis, 3)"
  - "audit_consistent"
covers: "Reviewer/repair"
---

# Reviewer returns NOT-READY

The reviewer verdict is NOT-READY. The lead repairs alone, at most two repair iterations, and the open findings stay visible at the gate. The reviewer request count is capped at 3 (the first review plus two repair cycles).
