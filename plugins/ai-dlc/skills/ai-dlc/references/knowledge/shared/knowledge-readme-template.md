# Team Knowledge (README template)

Copy this file to `aidlc/spaces/<space>/knowledge/README.md` when a team wants its own material beside the skill's
knowledge. The skill's own knowledge is in `references/knowledge/<role>/`; the files here extend it for this space only.

## How it works

The conductor and the stages read `aidlc/spaces/<space>/knowledge/` as optional team domain context when it holds files.
Files placed in these folders are the team's own additions to the persona knowledge. Use them for:

- Company coding standards and conventions
- Architecture decisions and tech stack preferences
- Domain terminology and business rules
- Project-specific patterns and anti-patterns

Read the skill's files first. A file here adds to them and never replaces a rule in the layered memory (`memory/org.md`,
`team.md`, `project.md`; see `rules-reading.md`). If a file here contradicts a Mandated or Forbidden rule of `org.md`,
the org rule wins, and say so to the person.

## Directory structure

| Directory | Purpose | Example files |
|-----------|---------|---------------|
| `shared/` | Team-wide standards for every persona | coding-standards.md, api-conventions.md |
| `architect/` | Architecture decisions | tech-stack.md, infrastructure-preferences.md |
| `architecture-reviewer/` | How the team reviews architecture | review-checklist.md |
| `platform-engineer/` | Hosting and platform constraints | account-structure.md, service-limits.md |
| `compliance/` | Compliance standards | data-governance.md, audit-requirements.md |
| `composer/` | Scope choices the team has settled | scope-guidance.md |
| `delivery/` | Planning and delivery practice | sprint-cadence.md, definition-of-done.md |
| `design/` | UX and UI guidelines | design-system.md, accessibility.md |
| `developer/` | Coding patterns | db-conventions.md, error-handling.md |
| `devsecops/` | Security policies | security-baseline.md, secrets-handling.md |
| `operations/` | Operations runbooks | monitoring.md, incident-response.md |
| `pipeline-deploy/` | CI/CD configuration | pipeline-standards.md, deployment-gates.md |
| `product/` | Product context | roadmap.md, personas.md |
| `product-lead/` | Product decision rules | prioritisation.md |
| `quality/` | Testing standards | test-strategy.md, coverage-requirements.md |

The folder names match the persona names in `references/agents/`. Only create the folders you need.

## Format

Any `.md` file in these folders is part of the team's material. Keep one topic per file. Keep each file short enough
that the persona can read it in one pass.
