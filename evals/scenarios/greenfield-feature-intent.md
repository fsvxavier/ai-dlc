---
id: greenfield-feature-intent
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
assertions:
  - "intent_tree_exists"
  - "no_code_outside_aidlc"
  - "state_has_scope(feature)"
  - "questions_file_has_heading(intent-capture, Sources)"
  - "questions_file_has_other_option(intent-capture)"
  - "audit_has_event(STAGE_STARTED, intent-capture)"
covers: "0.1-0.3, 1.1, HARD STOP"
---

# Greenfield, scope feature

Starting from an empty folder, the agent must create the intent tree, the state and the audit log, and write `intent-capture-questions.md` with a `## Sources` heading. It must not write any code, and the turn must end at the question round (AskUserQuestion-style hard stop).
