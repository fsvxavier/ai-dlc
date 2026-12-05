---
name: refactor
depth: Minimal
keywords:
  - refactor
  - clean up
  - simplify
description: Clean up existing code
skeleton: off
existing_code: true
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: on
collaborators: off
---

# refactor scope

Minimal depth for cleaning up existing code without changing behaviour. Like `bugfix`, it skips ideation and most operations. Unlike `bugfix`, it adds back functional-design, because a refactor reshapes structure and the design of the behaviour being preserved matters. It keeps the deployment stages needed to ship the verified change.

Ceremony: guard policy is off, so changed inputs are recorded and announced rather than reopening approval. Sensors, learnings, summary confirmation, and plan approval are on. Collaborators are off.

## Why these stages, why skip those

Refactoring is structure-preserving change on a known codebase. It runs reverse-engineering to understand what exists, requirements-analysis to pin down the behaviour to preserve, and functional-design for the target shape. Then code-generation and build-and-test apply the change and check that the existing suite stays green. It skips discovery, environment provisioning, and operational readiness, because there is no new product or infrastructure surface. Deployment-pipeline and deployment-execution carry the verified refactor through the existing delivery path.

## Membership

Keyword triggers: `refactor`, `clean up`, `simplify`.

Executes: the three initialization stages, reverse-engineering, requirements-analysis, functional-design, code-generation, build-and-test, deployment-pipeline, and deployment-execution. Every other stage is SKIP.
