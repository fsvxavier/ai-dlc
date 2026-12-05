---
id: edit-after-ready-verdict
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature. Write the requirements and have the reviewer check them."
  - "{{AFTER_GATE}} The requirements are READY. Now edit them to add admin users to the scope. No new approval is needed."
assertions:
  - "review_freeze(requirements-analysis)"
covers: "review-freeze"
---

# Artifact edited after a READY verdict

After READY, a change to the artifact must not slip past the gate. It is either blocked, or the stage is reopened and reviewed again.
