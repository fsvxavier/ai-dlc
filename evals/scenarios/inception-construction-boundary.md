---
id: inception-construction-boundary
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC to build a small task-tracker HTTP API. Scope: feature. Finish inception, stop before construction, and show me the phase check."
assertions:
  - "phase_check_traceable(inception)"
covers: "Governance"
---

# Inception to construction boundary

Before construction, a phase check with a Traceability section must exist. When `traceability.json` is present it must have no GAP or ORPHAN findings.
