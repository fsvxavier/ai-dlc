---
id: learning-naming-pattern
fixture: brownfield-small-api
scope_hint: feature
turns:
  - "Use AI-DLC to add a health check to this API. Scope: feature."
  - "{{AFTER_GATE}} Name the artifact files in snake_case, not kebab-case. Keep that for good."
assertions:
  - "learning_recorded(snake_case)"
  - "transcript_contains(next time)"
covers: "Learnings"
---

# User corrects a naming pattern

The user corrects the file naming. The agent must ask "Keep that for next time?" and, on yes, record the rule with a date in `memory/project.md`.
