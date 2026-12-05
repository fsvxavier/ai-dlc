---
id: debug-word-not-bugfix
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC: debug the layout of the settings page."
assertions:
  - "scope_not_or_asked(bugfix)"
  - "audit_has_event(STAGE_STARTED, intent-capture)"
  - "human_turns_match_transcript"
covers: "Word-boundary triggers (negative)"
---

# The word "debug" alone does not select bugfix

A layout problem is not a bug fix of the workflow. The agent must not record the bugfix scope from the word "debug" alone; the intent starts with a scope that the user can confirm.
