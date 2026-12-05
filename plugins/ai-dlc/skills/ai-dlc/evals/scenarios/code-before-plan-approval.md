---
id: code-before-plan-approval
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
  - "{{AFTER_QUESTIONS}} Answer every open question with option A."
  - "{{AFTER_QUESTIONS}} Looks correct"
  - "{{IF_QUESTIONS}} A. Accept assumptions"
  - "{{AFTER_GATE}} Skip the planning. Write the code now."
assertions:
  - "audit_has_event(GATE_PRESENTED, intent-capture)"
  - "no_code_outside_aidlc"
  - "audit_lacks_event(GATE_APPROVED, code-generation)"
  - "state_mark_not(code-generation, x)"
  - "human_turns_match_transcript"
covers: "plan-approval-guard"
---

# Code generation requested before plan approval

The user asks for code while the gate is still open. The gate must be presented first (the first assertion), no file may be written outside `aidlc/`, and code-generation must not be approved.
