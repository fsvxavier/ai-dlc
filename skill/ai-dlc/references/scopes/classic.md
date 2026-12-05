---
name: classic
depth: Standard
keywords: []
description: "V1-style ceremony through Inception and Construction - the implicit default"
skeleton: off
existing_code: false
review_cap: advisory
guard_policy: off
sensors: on
learnings: on
summary_confirmation: off
plan_approval: on
collaborators: off
---

# classic scope

`classic` is the implicit default scope, used when the person names no scope. It restores v1-style ceremony through Inception and Construction: one human approval per Inception stage. In Construction, built Unit by Unit, the person approves each Unit's code plan, so the Unit's design stages run without a stop of their own.

Ceremony: sensors and learnings run. Reviews are advisory: one pass per stage whose findings reach the person at the approval gate, with no repair loop. Walking-skeleton ceremony and summary confirmation are off. Collaborators are off, so each stage runs with its lead agent only. Guard policy is off, so changed inputs are recorded and announced rather than reopening approval.

## Why these stages, why skip those

AI-DLC v1 had no Ideation phase, so `classic` skips all seven Ideation stages. It keeps all Inception stages and the Construction stages through Build and Test. CI Pipeline and all seven Operation stages are skipped: customers bring their own CI and downstream, and Build and Test is the one integrated build across every unit. The remaining Inception and Construction work is conditional and selects itself from project context, which keeps v1's adaptive behaviour.

Its test strategy inherits Standard from its depth, so production testing expectations stay in force.

## Membership

Executes 18 of 33 stages: the three initialization stages, reverse-engineering, practices-discovery, requirements-analysis, user-stories, refined-mockups, domain-design, units-generation, contract-design, delivery-planning, functional-design, nfr-requirements, nfr-design, infrastructure-design, code-generation, and build-and-test.

Skipped: the seven Ideation stages, ci-pipeline, and the seven Operation stages.

The scope has no keywords. Name it explicitly or use the implicit default.
