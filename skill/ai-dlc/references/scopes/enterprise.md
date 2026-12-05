---
name: enterprise
depth: Comprehensive
keywords: []
description: Regulated enterprise feature, full audit trail
skeleton: on
existing_code: false
review_cap: advisory
guard_policy: strict
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: on
---

# enterprise scope

Comprehensive depth for regulated work that needs the full audit trail. Every stage executes, so the artifact chain (intent through deployment and feedback) is complete and traceable.

Ceremony: guard policy is strict, so changed inputs reopen approval and no fence is lowered, because the audit trail is the point of this scope. Sensors, learnings, summary confirmation, plan approval, and collaborators are all on.

## Why every stage

Regulated work carries compliance, security-review, and sign-off obligations that the reduced scopes trade away for speed. Here the cost of an undocumented decision is higher than the cost of running the stage, so the scope keeps the whole spine: market research and team formation up front, the full design pass, and the operation stages (observability, incident response, performance validation) at the back end.

## Membership

Executes all 33 stages. There are no keyword triggers; choose the scope deliberately, not from a description.

`feature` executes the same stages. The two differ in defaults for depth (Comprehensive here, Standard there), guard policy (strict here, off there), and collaborators (on here, off there), not in which stages run. This scope is the reference grid: every other scope is a subset of it.
