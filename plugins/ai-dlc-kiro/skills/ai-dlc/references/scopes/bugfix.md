---
name: bugfix
depth: Minimal
keywords:
  - fix
  - bug
  - broken
  - bugfix
description: Fix a specific bug
skeleton: off
existing_code: true
review_cap: advisory
guard_policy: off
sensors: on
learnings: off
summary_confirmation: off
plan_approval: on
collaborators: off
---

# bugfix scope

Minimal depth for fixing one specific bug in an existing codebase. It skips ideation entirely (there is no new product to discover), runs reverse-engineering to understand the current code, pulls requirements for the fix, then generates, tests, and deploys it.

Ceremony: learnings and summary confirmation are off, so there is no stage diary and no summary to confirm before an artifact is written. Sensors, the stage gates, and plan approval stay on. Collaborators are off, so each stage runs with its lead agent only.

## Why these stages, why skip those

A bug fix is incremental work on a known system. It needs to understand what exists (reverse-engineering), state what "fixed" means (requirements-analysis), and change-then-verify (code-generation, build-and-test). It keeps deployment-pipeline and deployment-execution so the verified fix can ship. It skips discovery, design, environment provisioning, and broader operational readiness. Like `refactor` and `security-patch`, it skips the walking-skeleton ceremony, since there is nothing to bootstrap.

## Membership

Keyword triggers: `fix`, `bug`, `broken`, `bugfix`, matched on whole words, so "debug" and "fixture" do not trigger it.

Executes: the three initialization stages, reverse-engineering, requirements-analysis, code-generation, build-and-test, deployment-pipeline, and deployment-execution. Every other stage is SKIP.
