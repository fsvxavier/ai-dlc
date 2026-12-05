---
name: workshop
depth: Standard
testStrategy: Minimal
keywords:
  - workshop
  - lab
  - training
description: Facilitated group session with mandatory gates
skeleton: on
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# workshop scope

Standard depth for a facilitated group session with mandatory gates. The test floor is Minimal, so tests are demonstrated rather than held to the production floor. It runs the inception, construction, and operation arc end to end, so participants see the whole lifecycle. It skips the ideation discovery stages that a facilitator scopes up front.

Ceremony: guard policy is off, so inputs that move are reported once and the run continues. Sensors, learnings, summary confirmation, and plan approval are on. Reviews are advisory. Collaborators are off. A facilitator who wants approvals reopened and every fence up can use `strict` guard policy instead.

## Why these stages, why skip those

A workshop walks a group through the method, so it keeps the substantive build and operate stages visible: reverse-engineering, practices discovery, the full inception design pass, construction, and the operation phase. It skips the early ideation ceremony (intent capture, market research, feasibility, scope definition, team formation, rough mockups, approval handoff). The facilitator scopes the exercise before the session, rather than running those stages live.

## Membership

Keyword triggers: `workshop`, `lab`, `training`.

Executes: the three initialization stages, the inception stages from reverse-engineering through delivery-planning, all construction stages, and all operation stages. The seven ideation discovery stages are SKIP.
