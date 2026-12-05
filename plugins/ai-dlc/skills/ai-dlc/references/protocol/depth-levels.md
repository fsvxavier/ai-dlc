Load when: a stage must decide how much detail its artifacts carry, the scope's `depth` or `testStrategy` is read, or the person asks what Minimal, Standard or Comprehensive mean
# Depth levels

## The rule

A stage that runs creates all of its artifacts. Depth decides how much detail and rigor each artifact carries, not which
artifacts exist. Which stages run is decided by the scope, and depth never removes a required artifact.

Create the detail the problem needs, no more and no less. A simple change gets a short artifact that covers its one concern.
A system-wide change gets the full treatment of the same sections.

## The three levels

| Depth | Questions per stage (`questions.md`) | Tests written for the Unit (`code-generation.md`) | Extra build instructions (`build-and-test.md`) |
|---|---|---|---|
| Minimal | 2 to 4 | About 5 to 15 for the Unit: one per requirement, plus a happy-path floor per component | None beyond the Units' test instructions |
| Standard | 5 to 8 | 5 to 8 per component | `integration-test-instructions.md`, covering the key boundaries and the Units' interactions |
| Comprehensive | 8 to 12 or more | 10 to 15 per component | The same, plus `performance-test-instructions.md` and `security-test-instructions.md` where the NFR artifacts ask for them |

Questions and depth interact with `overconfidence.md`: a lower depth asks fewer questions, but never leaves an ambiguity unasked.

## Depth and testStrategy

The scope's `depth` sets the level above. `testStrategy`, when a scope sets it, sets how many tests the build writes, and
`conductor.md` says the person can change either at a gate. When `testStrategy` is absent, the test count follows `depth`.

## Depth of each scope

- Comprehensive: `enterprise`.
- Standard: `feature`, `mvp`, `infra`, `classic` and `workshop`.
- Minimal: `express`, `lean`, `poc`, `bugfix`, `refactor` and `security-patch`.

## Changing depth

The person may change depth at a gate or mid-run, as `changes.md` describes. The change is recorded with
`DECISION_RECORDED ... question_kind=ceremony-depth`. It applies from the next stage. A stage already at its gate keeps its
depth until the person asks for a revision.
