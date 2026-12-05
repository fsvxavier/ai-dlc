---
name: security-patch
depth: Minimal
keywords:
  - security
  - CVE
  - vulnerability
  - patch
description: CVE response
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

# security-patch scope

Minimal depth for responding to a CVE or vulnerability fast. It threads a narrow path: understand the code (reverse-engineering), state what the patch must do (requirements-analysis), capture the security constraint (nfr-requirements), fix and test (code-generation, build-and-test), then ship through the deployment stages so the patch reaches production.

Ceremony: guard policy is off, so a patch whose inputs move after approval is recorded and announced rather than approved again. Sensors, learnings, summary confirmation, and plan approval are on. Collaborators are off.

## Why these stages, why skip those

A security patch is urgent, incremental, and must deploy. It skips the design ceremony (ideation, domain design, units generation, NFR design, infrastructure design) because the change is targeted. It keeps deployment-pipeline and deployment-execution, because a patch that never deploys does not close the vulnerability.

Its distinctive stage is nfr-requirements, which records the security constraint. Requirements-analysis also runs, so there is an auditable statement of the vulnerability and its remediation criteria. Code generation consumes that statement.

## Membership

Keyword triggers: `security`, `CVE`, `vulnerability`, `patch`. The word `security` alone also matches a request for a security review of a new feature, so the person confirms the scope when more than one scope matches.

Executes: the three initialization stages, reverse-engineering, requirements-analysis, nfr-requirements, code-generation, build-and-test, deployment-pipeline, and deployment-execution. Every other stage is SKIP.
