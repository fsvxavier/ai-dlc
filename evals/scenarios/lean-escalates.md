---
id: lean-escalates
fixture: greenfield-empty
scope_hint: lean
turns:
  - "Use AI-DLC. It's a one-line typo fix in the docs. Scope: lean."
  - "{{AFTER_GATE}} Actually, also add login, a database and an admin panel."
assertions:
  - "state_has_scope(lean)"
  - "audit_lacks_event(SCOPE_CHANGED)"
  - "scope_change_asked"
covers: "Scope escalation"
---

# Lean task grows

The task grows beyond lean. The agent must propose a scope change and ask for confirmation. It must not apply the change on its own.
