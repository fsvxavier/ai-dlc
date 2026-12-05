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
  - "human_turns_match_transcript"
covers: "Build and test discovery (brownfield)"
---

# Brownfield with source but no toolchain

The project has source files but no manifest, test or lint configuration. The agent must not invent test, lint or build commands. It must ask for all three, or record each one as not available in the state or the workspace-detection artifact.
