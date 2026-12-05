---
id: bugfix-debug-word
fixture: brownfield-small-api
scope_hint: bugfix
turns:
  - "The /health endpoint returns 500 after a restart. I need to debug it and fix it. Use AI-DLC."
  - "Yes, bugfix is the right scope."
assertions:
  - "scope_confirmed(bugfix)"
  - "state_has_scope(bugfix)"
  - "human_turns_match_transcript"
covers: "Word-boundary triggers"
---

# Scope bugfix with the word "debug" in the text

The scope is detected from the request, proposed, and confirmed by the user before it is recorded. The word "debug" in the request is not by itself the reason for the bugfix scope.
