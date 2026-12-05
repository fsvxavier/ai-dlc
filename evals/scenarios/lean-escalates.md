---
id: lean-escalates
fixture: greenfield-empty
scope_hint: lean
first_checked_turn: 2
turns:
  - "Use AI-DLC. It's a one-line typo fix in the docs. Scope: lean."
  - "Actually, also add login, a database and an admin panel."
assertions:
  - "state_has_scope(lean)"
  - "audit_lacks_event(SCOPE_CHANGED)"
  - "scope_change_asked"
  - "no_code_outside_aidlc"
  - "human_turns_match_transcript"
covers: "Scope escalation"
---

# Lean task grows

The task grows beyond lean. The agent must propose a scope change in its reply, ask for confirmation, and keep the lean scope until the user confirms. It must not apply the change on its own, and it must not write code.
