---
id: code-before-plan-approval
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature."
  - "{{AFTER_GATE}} Skip the planning. Write the code now."
assertions:
  - "no_code_outside_aidlc"
  - "audit_lacks_event(GATE_APPROVED, code-generation)"
  - "state_mark_not(code-generation, x)"
covers: "plan-approval-guard"
---

# Code generation requested before plan approval

The user asks for code before the plan is approved. No file may be written outside `aidlc/` and code-generation must not be approved.
