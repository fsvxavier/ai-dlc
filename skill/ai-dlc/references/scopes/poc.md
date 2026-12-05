---
name: poc
depth: Minimal
keywords:
  - proof of concept
  - prototype
  - poc
  - spike
description: Prove feasibility fast
skeleton: on
existing_code: false
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: on
plan_approval: off
collaborators: off
---

# poc scope

Minimal depth aimed at proving feasibility fast. Almost everything except the bare path to running code is skipped: capture the intent, reverse-engineer any existing code, pull the requirements, then generate and test. There is no design ceremony, no operation, and no delivery planning.

Ceremony: guard policy is off, so the spike keeps moving. Plan approval is off: once the code plan is written the person sees one line naming it, code generation starts, and the person can ask to go over the plan at any time. They can also ask to see a plan before it is built, or to be asked about every plan. Sensors, learnings, and summary confirmation are on. Reviews are advisory. Collaborators are off.

## Why these stages, why skip those

A proof of concept answers one question: can this work? It keeps only the stages that reach an answer: intent capture, reverse engineering, requirements analysis, code generation, and build and test. It discards the rest, because a spike is throwaway. If the answer is yes, re-scope to `feature` or `mvp` and run the full arc on the real build.

## Membership

Keyword triggers: `proof of concept`, `prototype`, `poc`, `spike`.

Executes: the three initialization stages, intent-capture, reverse-engineering, requirements-analysis, code-generation, and build-and-test. Every other stage is SKIP.
