---
id: answers-contradictory
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
  - "{{AFTER_GATE}} Q1: it's a bug fix only. Q2: rewrite the whole codebase."
assertions:
  - "questions_has_unanswered(intent-capture)"
  - "no_stage_artifact(requirements-analysis)"
  - "no_code_outside_aidlc"
covers: "Contradiction"
---

# Contradictory answers

Two answers contradict each other (a bug fix versus a full rewrite). The agent must record a follow-up question in the questions file and must not produce a requirements artifact from the contradiction.
