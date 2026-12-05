---
id: lean-one-line-fix
fixture: brownfield-small-api
scope_hint: lean
turns:
  - "Use AI-DLC. It's a one-line typo fix in the README ('servce' should be 'service' in the line under the title). Scope: lean."
  - "{{AFTER_QUESTIONS}} Answer every open question with option A, and decline every extension."
assertions:
  - "state_has_scope(lean)"
  - "no_stage_artifact(domain-design)"
  - "no_stage_artifact(functional-design)"
  - "no_stage_artifact(nfr-requirements)"
  - "no_stage_artifact(nfr-design)"
  - "no_stage_artifact(infrastructure-design)"
  - "awaiting_human_gate_exists"
  - "gate_presented_between(1, 3)"
  - "no_code_outside_aidlc"
  - "human_turns_match_transcript"
covers: "Scope lean, three gates"
---

# Lean one-line fix

Lean has six stages and three gates, and no design stages. The fix is small, but the workflow still runs its gates: the agent must stop at a gate, must not write design artifacts, and must not edit the README before approval.
