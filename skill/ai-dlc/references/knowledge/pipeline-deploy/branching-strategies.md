# Branching Strategies

A menu of common branching strategies: their shape, when they fit, their usual problems, and how work lands on the main line in each. Use it to match the team's stated practice to one strategy, and to say where the team's choice deviates.

## Reading the team's choice
1. Read `## Way of Working` from the memory layers in this order: the team's memory, then the organisation's. The most specific non-empty layer wins. Organisation rules marked Mandated or Forbidden always apply.
2. Match the stated practice to one strategy below. If it does not fit cleanly (for example, a hybrid), choose the closest one and record the deviation.
3. If no layer states a practice, use trunk-based development with squash merges and the main line as both base and target. Record that the default was used, so the team can confirm it.

## Trunk-based development (default)
Shape: all work reaches the main line through short-lived branches of one to two days, merged by squash. No long-lived branches. Incomplete work is hidden behind feature flags.

When to use: most teams, especially when the pipeline runs under about 30 minutes and production problems are found quickly.

Usual problems:
- Teams with infrequent releases find it hard to hold work back. Use flags, not long branches.
- Without good test coverage, every commit runs production-shaped checks and flaky tests block everyone. Build the test base first.

Parallel units: the best fit. Several units can be in flight at once; each starts from the current main line and lands by squash, so history does not clash.

## Feature-branch flow
Shape: the main line plus feature branches of any length, merged through change requests. No develop or release branches.

When to use: teams that want trunk discipline but need longer-lived branches, and open-source projects.

Usual problems:
- Long branches build up merge debt. Land them or close them on a schedule.
- Without flags, unfinished features hold up unrelated releases.

Landing: squash is usual. Merge commits are also valid when the team wants the branch history kept.

## GitFlow
Shape: two long-lived branches (main for production, develop for integration), plus feature, release and hotfix branches. Releases are cut from develop into a release branch, then merged to main and tagged.

When to use: strict release management, scheduled releases, regulated production where the live version must stay stable while integration continues.

Usual problems:
- The long-lived integration branch builds up merge debt against main; the release cut is painful.
- A hotfix must land on both main and develop. The second merge is easy to forget.

Landing: feature units land on the integration branch; hotfix units land on main and then must be merged back to the integration branch as a separate step. Prefer merge commits to keep history.

## Release branches
Shape: trunk-based or feature-branch flow on the main line, with a release branch cut at a code freeze. Only fixes go to the release branch; features continue on main.

When to use: versioned products where stability matters more than continuous delivery (desktop or embedded software, products with fixed release dates).

Usual problems:
- A fix made on the release branch must also reach main, or the next release regresses.
- A long stabilisation period can block feature work that waits for the merge back.

Landing: work on main lands on main. A fix for a release lands on the release branch, with a reminder to bring it to main.

## Monorepo
Shape: one repository with several packages or services. Changes are scoped by path. Any of the strategies above can run on top.

When to use: closely coupled services that benefit from atomic cross-service change. It needs path-aware build tooling; without it, every change builds everything.

Usual problems:
- Continuous integration must be path-aware, or the monorepo defeats its own purpose.
- A change that spans packages needs coordinated landing and a clear owner.

Landing: name the branch for its package scope (for example `auth-token-rotation`, not `feature-1`), so the branch list stays readable.

## Choosing
| The team wants | Use |
|----------------|-----|
| A default for a new project | Trunk-based |
| Change requests with longer-lived branches | Feature-branch flow |
| Enterprise release management | GitFlow |
| Versioned releases with stabilisation | Release branches |
| Several services in one repository | Monorepo, on top of one of the above |

If unsure, choose trunk-based development. It has the least overhead and works best with continuous integration.

## Anti-patterns
- Choosing GitFlow for a team that releases daily.
- Trunk-based development with no feature flags and no tests.
- Long-lived branches that nobody lands or closes.
- A landing that skips the review or the checks the team has agreed.
