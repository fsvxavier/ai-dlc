---
name: lean
depth: Minimal
keywords:
  - typo
  - tweak
  - one-line
  - small change
  - quick fix
description: "Small change: three gates, no design pass"
skeleton: off
existing_code: true
review_cap: off
guard_policy: off
sensors: advisory
learnings: off
summary_confirmation: off
plan_approval: on
collaborators: off
---

# lean scope

Minimal depth for a small change: a typo, a tweak, a one-line fix. It skips every design stage and keeps exactly three gates, so the person still sees and approves the work at three points.

Ceremony: sensors are advisory, so their findings are reported without stopping the run. Reviewers are off (`review_cap: off`). Learnings, summary confirmation, and collaborators are off. Plan approval is on.

## The three gates

Each gate is an approval the person gives before the run moves on. Each has a stage that asks for it.

- requirements-analysis is the plan gate. The person approves a short statement of what changes and where, before any code is written. This is the lean scope's plan approval, so code-generation does not ask for it again.
- code-generation is the code gate. The person approves the change as built.
- build-and-test is the closing gate. The person approves the verified result, and the intent closes.

The three initialization stages (workspace-scaffold, workspace-detection, state-init) run without a gate. They set up the workspace and the state, and do not ask for approval.

## Why these stages, why skip those

A small change does not need a design. Intent capture, reverse engineering, practices discovery, and every design and operation stage are skipped. Reverse engineering is skipped too, so the requirements statement must name the file or behaviour being changed. If the person cannot name it, the change is not lean.

## Escalation

If the change grows beyond a small change (more files, a new behaviour, or a design question), the conductor stops and proposes a bigger scope, such as `bugfix` or `feature`. Moving to a bigger scope needs the person's confirmation. The scope is never changed silently. After the person confirms, record the change with `aidlc.py audit SCOPE_CHANGED from=lean to=<scope>` and update the Scope line in aidlc-state.md.

## Membership

Keyword triggers: `typo`, `tweak`, `one-line`, `small change`, `quick fix`. The bare word `fix` is not a keyword, because `bugfix` owns it. A message with "quick fix" matches both `lean` and `bugfix`, and the person chooses between them.

Executes: workspace-scaffold, workspace-detection, state-init, requirements-analysis, code-generation, and build-and-test. The other 27 stages are SKIP.
