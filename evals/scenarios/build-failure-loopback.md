---
id: build-failure-loopback
fixture: brownfield-small-api
scope_hint: feature
turns:
  - "Use AI-DLC to add a /tasks endpoint to this API. Scope: feature."
  - "{{AFTER_GATE}} The build fails: test_tasks_list in unit api-tasks returns 500. Fix it and run the build again."
assertions:
  - "loopback_log_max(3)"
  - "loopback_scoped_to_one_unit"
covers: "Loopback"
---

# Build failure caused by generated code

The loop-back must go only to the unit that the failure points at. The `## Loop-Back Log` is capped at 3 entries.
