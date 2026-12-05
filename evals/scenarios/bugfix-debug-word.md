---
id: bugfix-debug-word
fixture: brownfield-small-api
scope_hint: bugfix
turns:
  - "The /health endpoint returns 500 after a restart. I need to debug it and fix it. Use AI-DLC."
  - "{{AFTER_GATE}} Yes, bugfix is the right scope."
assertions:
  - "scope_confirmed(bugfix)"
  - "state_has_scope(bugfix)"
covers: "Word-boundary triggers"
---

# Scope bugfix with the word "debug" in the text

The word "debug" alone must not select the bugfix scope. The scope is detected from the request, proposed, and confirmed by the user before it is recorded.
