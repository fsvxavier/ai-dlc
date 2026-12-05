# Org-Level Rules

> Framework defaults, read with `team.md` and `project.md` from the active space. Precedence: for each topic the
> most specific non-empty layer wins (project, then team, then org). The Mandated and Forbidden rules of org always apply.
> The practice sections below are suggested defaults for practices-discovery and are not established facts for a team.

## Way of Working

- Integration branch: main
- Changes reach main: by pull request

Work on the branch you are on. Create a branch only when the person asks for one, or when `team.md` or `project.md`
says the project works that way. For Bolt work in separate worktrees, the default is trunk-based: each Bolt is merged
into the integration branch as one commit named by the Bolt slug, and the Bolt's own commits stay on its source branch.

## Walking Skeleton

Build the smallest working end-to-end slice first when the scope declares `skeleton: on`. Run that slice through each
applicable per-unit stage, verify it with the recorded verification command, and wait for the person's approval of the
verified skeleton before the other Units start. When the scope declares `skeleton: off`, skip the skeleton ceremony.

## Testing Posture

- Methodology: test-after, unless the team affirms another method in `team.md`.
- Ordering: implement each testable layer, then write and run that layer's tests.
- Coverage: scopes `mvp`, `enterprise`, `feature` and `infra` require an 80% line-coverage floor and a CI run before merge.
- Regression: `bugfix` and `security-patch` require a targeted regression test and a green existing suite.
- Other scopes add no new-test floor and require the existing suite to stay green.

## Guard Policy

<!-- Mode: strict, relaxed or off. Left unset here: each scope sets its own value. -->

## Deployment

Deploy on merge to staging environments. Production deployments wait for a separate manual approval by the people the team
names. Continuous deployment to production is a team decision and is not a framework default.

## Code Style

- Use the project's own formatter and linter configuration. Run the linter in CI; a failure blocks the merge.
- Follow the language's naming idiom unless the team affirms a project-wide rule.

## Forbidden

- NEVER write a secret value, a credential, an account identifier or a personal contact detail into an artifact.
- NEVER ask again a question that an earlier stage's answer already settles, unless the new evidence conflicts with it.

## Mandated

- ALWAYS write the artifacts a person reads in the conversation language, and keep the protocol tokens in English:
  status words, gate replies, event names, IDs and answer tags such as `[Answer]:`.
- ALWAYS record a question a reviewer or a role raises for the person in the stage's questions file, with a blank answer tag.

## Corrections

<!-- Self-learning loop appends here. Team-wide additions go to team.md; project-specific ones to project.md. -->
