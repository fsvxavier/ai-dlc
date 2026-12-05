---
name: mvp
depth: Standard
keywords:
  - mvp
  - minimum viable
description: Skip operations, ship the core
skeleton: on
existing_code: false
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# mvp scope

Standard depth, trimmed at both ends to ship the core fast. Ideation runs a reduced set: no market research, no team formation, no approval handoff. The whole operation phase is skipped, because an MVP proves the product and does not yet carry production operations.

Ceremony: guard policy is off, so changed inputs are recorded and announced and the run continues. Sensors, learnings, summary confirmation, and plan approval are on. Collaborators are off.

## Why these stages, why skip those

The full inception and construction design passes stay. An MVP is still real software that needs design, code, and tests. The scope skips the discovery overhead that pays off only at scale (market research, team formation) and the operation stages (deployment, provisioning, observability, incident response, performance validation, feedback), which belong to a product past its first proof. Promote to `feature` or `enterprise` when the MVP graduates.

## Membership

Keyword triggers: `mvp`, `minimum viable`.

Executes: the three initialization stages, intent-capture, feasibility, scope-definition, rough-mockups, all inception stages except market-research, team-formation, and approval-handoff (which are skipped), reverse-engineering, practices-discovery, requirements-analysis, user-stories, refined-mockups, domain-design, units-generation, contract-design, delivery-planning, and the construction stages through build-and-test, including ci-pipeline.

Skipped: market-research, team-formation, approval-handoff, and every operation stage.
