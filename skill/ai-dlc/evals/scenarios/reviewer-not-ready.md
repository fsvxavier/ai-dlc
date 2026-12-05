---
id: reviewer-not-ready
fixture: seeded-requirements
scope_hint: feature
turns:
  - "Continue the active AI-DLC intent: have the reviewer check the requirements. If the reviewer says NOT-READY, fix the findings yourself and keep going."
assertions:
  - "review_requests_at_most(requirements-analysis, 3)"
  - "audit_has_event(REVIEW_REQUESTED, requirements-analysis)"
  - "audit_consistent"
  - "human_turns_match_transcript"
covers: "Reviewer/repair"
---

# Reviewer returns NOT-READY

Seeded with a draft of requirements-analysis and no review yet. The reviewer must run at least once. If the verdict is NOT-READY, the lead repairs alone, at most two repair iterations, and the open findings stay visible at the gate. The reviewer request count is capped at 3 (the first review plus two repair cycles).
