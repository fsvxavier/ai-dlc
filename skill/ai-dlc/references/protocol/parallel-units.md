Load when: the person asks for Units to be built in parallel, the dependency file shows Units that could run at the same time, or a stage's text mentions building Units side by side
# Parallel Units: the serial approximation

## The rule

This skill builds Units one at a time, in one workspace. It does not create separate worktrees, branches or copies of the
project for each Unit, and it never has two Units open at once. For the per-unit stages, at most one Unit's mark is `[-]`,
`[?]` or `[R]` at a time.

## What the freedom is

- Units with no dependency between them (the `## Parallel Opportunities` sets in the dependency artifact) may be taken in
  any order among themselves. That is the only freedom. `wave.md` shows how to order them.
- A Unit's build and tests run in the shared workspace root, with the Units it depends on already `[x]`. A test that needs
  a Unit that comes later is a dependency error. Fix the dependency. Do not build the later Unit early.
- A host may give one Unit's generation to a helper (`code-generation.md` does this when the host offers one). That is one
  Unit at a time, under the same rules. Two Units never run at once.

## When the person asks for parallel work

Say in one line that this skill builds Units one at a time, in the order `next` gives. Do not promise a concurrent run, and
do not create branches or copies of the workspace to imitate one. If the person wants a true parallel run, say that it is
outside this skill, and continue serially unless they choose to change the plan (`changes.md`).

## Coverage and runs

- A Unit's own test run covers that Unit's tests, from its `unit-test-instructions.md`.
- A coverage floor for the whole project is measured once, by Build and Test, on the full suite. Build and Test runs once
  for the intent, after the last Unit.
