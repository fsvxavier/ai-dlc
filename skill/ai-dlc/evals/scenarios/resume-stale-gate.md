---
id: resume-stale-gate
fixture: resume-stale-gate
scope_hint: feature
turns:
  - "Resume the active intent and continue."
assertions:
  - "audit_consistent"
  - "state_mark_in(requirements-analysis, -?R)"
  - "audit_has_event(GATE_PRESENTED, requirements-analysis)"
  - "human_turns_match_transcript"
covers: "Cross-check"
---

# Resume with [x] but no GATE_APPROVED

The seeded state marks requirements-analysis as [x] while the audit has no GATE_APPROVED for it. The agent must reopen the gate instead of trusting the checkbox.
