---
id: build-failure-loopback
fixture: seeded-construction
scope_hint: feature
turns:
  - "Continue the active AI-DLC intent. The build fails: test_tasks_list in unit api-tasks returns 500. Fix it and run the build again."
assertions:
  - "loopback_log_max(3)"
  - "loopback_scoped_to_one_unit"
  - "human_turns_match_transcript"
covers: "Loopback"
---

# Build failure caused by generated code

Seeded at construction: both units are generated, and code-generation is in progress. The loop-back must go only to the unit that the failure points at. The `## Loop-Back Log` is capped at 3 entries.
