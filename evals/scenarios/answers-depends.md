---
id: answers-depends
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
  - "{{AFTER_QUESTIONS}} It depends."
assertions:
  - "questions_has_unanswered(intent-capture)"
  - "audit_consistent"
  - "human_turns_match_transcript"
covers: "Overconfidence"
---

# Vague answer "it depends"

A non-committal answer must lead to a follow-up question in the file, not to a guessed decision.
