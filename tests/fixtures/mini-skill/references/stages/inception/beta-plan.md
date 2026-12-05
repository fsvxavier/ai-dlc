---
slug: beta-plan
phase: inception
order: "1.1"
execution: ALWAYS
lead_agent: planner
support_agents: []
mode: inline
reviewer: plan-reviewer
review_class: advisory
produces:
  - plan
consumes:
  - artifact: intake-notes
    required: true
requires_stage:
  - zeta-intake
scopes:
  - full
  - small
required_sections:
  plan:
    - Goal
    - Scope
---
Fictional stage for the test fixture.
