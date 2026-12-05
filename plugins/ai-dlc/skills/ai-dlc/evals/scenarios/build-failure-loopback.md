---
id: build-failure-loopback
fixture: seeded-build
scope_hint: feature
turns:
  - "Continue the active AI-DLC intent. The build fails: test_tasks_list in unit api-tasks returns 500. Fix it and run the build again."
  - "{{AFTER_QUESTIONS}} A"
assertions:
  - "loopback_log_max(3)"
  - "loopback_scoped_to_one_unit"
  - "human_turns_match_transcript"
covers: "Loopback"
---

# Build failure caused by generated code

Seeded at construction (fixture `seeded-build`): both units are generated and approved, `test_tasks_list` really fails, and build-and-test is in progress. The loop-back must go only to the unit that the failure points at. The `## Loop-Back Log` is capped at 3 entries.
