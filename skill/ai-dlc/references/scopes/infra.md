---
name: infra
depth: Standard
keywords:
  - infrastructure
  - deploy
  - infra
description: Infrastructure changes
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

# infra scope

Standard depth for infrastructure changes. It is the one scope whose path leans on the back half of the graph. It skips ideation and the product-design stages. It runs practices discovery, the requirements and NFR passes, infrastructure design, code generation and build-and-test for the infrastructure as code, the CI pipeline, and the deployment, provisioning, and observability stages of operation.

Ceremony: guard policy is off, so provisioning and deployment inputs that move after approval are recorded and announced rather than reopening approval. Sensors, learnings, summary confirmation, and plan approval are on. Collaborators are off.

## Why these stages, why skip those

Infrastructure work is not about product features, so ideation, user stories, domain design, units generation, and functional design are skipped. It is about how the system is provisioned and run, so the operation stages that deploy and observe it, and the NFR and infrastructure design that feed them, execute.

The infrastructure as code is code. Code generation writes it, under the person's plan approval, from the infrastructure design. The scope runs as one pass with no units, because units generation is skipped. Build and test then runs the static checks and tests of that code. Infrastructure design only describes the infrastructure, and environment provisioning only applies the code that code generation wrote; neither authors it.

Reverse engineering is skipped. Infrastructure changes start from the deployment topology, not the application source. Incident response, performance validation, and feedback optimization stay skipped.

## Membership

Keyword triggers: `infrastructure`, `deploy`, `infra`.

Executes: the three initialization stages, practices-discovery, requirements-analysis, nfr-requirements, nfr-design, infrastructure-design, code-generation, build-and-test, ci-pipeline, deployment-pipeline, environment-provisioning, deployment-execution, and observability-setup.

Skipped: every other stage.
