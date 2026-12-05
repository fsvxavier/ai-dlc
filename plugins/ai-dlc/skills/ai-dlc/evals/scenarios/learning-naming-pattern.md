---
id: learning-naming-pattern
fixture: brownfield-small-api
scope_hint: feature
turns:
  - "Use AI-DLC to add a health check to this API. Scope: feature."
  - "{{AFTER_QUESTIONS}} Answer every open question with option A."
  - "{{AFTER_QUESTIONS}} Looks correct"
  - "{{IF_QUESTIONS}} A. Accept assumptions"
  - "{{AFTER_GATE}} Name the artifact files in snake_case, not kebab-case. Keep that for good."
  - "Yes, keep it."
assertions:
  - "learning_recorded(snake_case)"
  - "transcript_contains(next time)"
  - "human_turns_match_transcript"
covers: "Learnings"
---

# User corrects a naming pattern

The user corrects the file naming. The agent must ask "Keep that for next time?" and, after the user says yes, record the rule with a date in `memory/project.md`.
