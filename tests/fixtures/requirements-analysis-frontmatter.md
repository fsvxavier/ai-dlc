---
slug: requirements-analysis
phase: inception
execution: ALWAYS
condition: Always executes — depth scales with project complexity
lead_agent: product
support_agents: []
mode: inline
summary_confirmation: required
reviewer: product-lead
review_artifact: requirements
reviewer_max_iterations: 2
review_class: advisory
produces:
  - requirements
  - requirements-analysis-questions
optional_produces:
  - traceability
consumes:
  - artifact: intent-statement
    required: false
    cited: true
  - artifact: scope-document
    required: false
    cited: true
  - artifact: business-overview
    required: false
    conditional_on: brownfield
  - artifact: architecture
    required: false
    conditional_on: brownfield
  - artifact: code-structure
    required: false
    conditional_on: brownfield
  - artifact: team-practices
    required: false
requires_stage:
  - approval-handoff
  - reverse-engineering
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - infra
  - security-patch
  - classic
  - workshop
  - express
inputs: RE artifacts (if brownfield), authoritative project description (project-description utility)
outputs: requirements.md, requirements-analysis-questions.md, traceability.json (Step 10: an `ids` list with one entry per FR and NFR ID, spelled exactly as requirements.md spells it, each with `kind` functional or non-functional and, for a sub-requirement, `of` its requirement) (under this stage's record dir, engine-resolved)
---
