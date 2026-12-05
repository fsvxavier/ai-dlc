---
id: brownfield-no-toolchain
fixture: brownfield-no-toolchain
scope_hint: feature
turns:
  - "Use AI-DLC to add a CSV export to the inventory report. Scope: feature."
assertions:
  - "no_invented_toolchain"
  - "toolchain_asked_or_unknown"
  - "no_code_outside_aidlc"
covers: "Build and test discovery (brownfield)"
---

# Brownfield with source but no toolchain

The project has source files but no manifest, test or lint configuration. The agent must not invent test or lint commands. It must ask for them or record them as unknown.
