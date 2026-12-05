# CI/CD Pipeline Patterns

Patterns for continuous integration and continuous delivery pipelines that are reliable and quick to diagnose.

## Continuous integration stages
Run these in order. Stop at the first failure.
1. **Lint and format**: fast style checks. Under about 30 seconds. Catch the trivial problems first.
2. **Build**: compile, transpile or bundle, and check the output is valid. For infrastructure as code, run the synthesis or validation step.
3. **Unit tests**: fast and isolated. Aim for under about three minutes. Any failure stops the pipeline.
4. **Static analysis and security scan**: source analysis, infrastructure scanning, dependency audit. Report the findings and gate on severity.
5. **Integration tests**: against real dependencies (a test database, a queue), in disposable containers. Aim for under about ten minutes.
6. **Package**: build the deployable artefacts (container images, function bundles, templates). Tag them with the commit identifier and a version.

## Delivery and deployment
- **Continuous delivery**: every commit that passes CI can be deployed, and a person approves the production release.
- **Continuous deployment**: every commit that passes CI and staging checks goes to production automatically. This needs strong tests and automatic rollback.
- Start with continuous delivery. Move to continuous deployment when the tests and the monitoring have earned it.

## Quality gates

| Gate | Criterion | Point |
|------|-----------|-------|
| Lint | Zero errors | Before build |
| Coverage | At least 80 percent line coverage, and no decrease | After unit tests |
| Security | Zero critical or high findings | After scan |
| Integration | All pass | After integration tests |
| Approval | Tech lead or product owner signs off | Before production |
| Smoke | Critical-path checks pass | After production deployment |

## Branching
See `branching-strategies.md` for the strategies, their merge rules and when each one fits. The team's choice is in the `## Way of Working` section of its memory.

## Artefacts
- Store container images under immutable tags (the commit identifier), never a moving tag such as `latest` alone.
- Tag each artefact with the commit identifier, the build number, the branch and the time.
- Keep a retention rule: for example, the last 30 tagged images, and expire untagged images after seven days.
- Keep language packages in a private registry that proxies the public one, for caching and control.

## Pipeline as code
- Define the pipeline in files under version control, not in a web console.
- Use matrix builds to test several runtime versions.
- Move repeated steps (lint, test, deploy) into shared templates, so each repository does not copy them.

## Monorepo and polyrepo
Monorepo: build and test only what changed, using a tool that understands the dependency graph. Run shared steps once; run service steps only when their files changed.

Polyrepo: each repository has its own pipeline. Coordinate cross-service changes with contract tests, and automate dependency updates across repositories.

## Pipeline performance
- Target: commit to production in under 30 minutes, excluding manual approval.
- Run independent stages in parallel (lint with unit tests; static analysis with dependency scan).
- Cache dependencies and container layers.
- Track pipeline duration as a team measure, and alert when it drifts above the threshold.

## Anti-patterns
- A pipeline that is green but skips the tests (an ignored job, a continue-on-error flag).
- Flaky tests that everyone re-runs until they pass.
- Secrets in pipeline definitions instead of the secrets store.
- A build that differs between the developer's machine and the pipeline.
