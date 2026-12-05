---
slug: delta-build
phase: construction
order: "2.3"
execution: ALWAYS
lead_agent: builder
support_agents: []
mode: inline
produces:
  - build-output
requires_stage:
  - beta-plan
scopes:
  - full
  - small
---
Fictional stage for the test fixture.
