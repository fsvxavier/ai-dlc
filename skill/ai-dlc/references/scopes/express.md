---
name: express
depth: Minimal
keywords:
  - express
  - lightweight
description: "Lightest run: requirements to deploy, no design pass, no reviewers"
skeleton: off
existing_code: false
review_cap: none
guard_policy: off
sensors: off
learnings: off
summary_confirmation: off
plan_approval: off
collaborators: off
---

# express scope

`express` is the lightweight run. It follows a straight line from requirements to code, test, and deploy, without a design pass or reviewer dispatch.

Ceremony: sensors, learnings, summary confirmation, plan approval, and collaborators are off, and reviewers are disabled (`review_cap: none`). Plan approval being off means that once the code plan is written the person sees one line naming it, code generation starts, and the person can ask to go over the plan at any time. They can also ask to see a plan before it is built, or to be asked about every plan.

## Why these stages, why skip those

Requirements Analysis establishes the contract, Code Generation implements it, and Build and Test verifies it. The deploy tail (Deployment Pipeline, Deployment Execution, Observability Setup) ships the result and watches it. Minimal testing still requires requirement-driven unit tests with a happy-path floor per component.

Units Generation is skipped, so the scope runs as one pass without units. Reverse Engineering is kept for brownfield work, to give understanding when existing code is present. The deploy tail is conditional and skips itself when there is nothing to deploy. Its stages use the approved requirements, the workspace deployment configuration, the build results, and prior tail artifacts, since the full design producers are intentionally absent.

## Membership

Executes: the three initialization stages, reverse-engineering, requirements-analysis, code-generation, build-and-test, deployment-pipeline, deployment-execution, and observability-setup. Every other stage is SKIP.

Keyword triggers: `express`, `lightweight`.
