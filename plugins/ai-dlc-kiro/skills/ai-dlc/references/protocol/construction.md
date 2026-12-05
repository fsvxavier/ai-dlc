Load when: the conductor walks a per-unit Construction stage across the Units of an intent, or reads or writes a Unit's line in the state file
# Construction: per-unit stages

Five stages run once for each Unit: `functional-design`, `nfr-requirements`, `nfr-design`, `infrastructure-design` and
`code-generation` (their frontmatter has `for_each: unit`). Every other stage runs once for the intent. This module says
how the Units are tracked and walked. The gate of each Unit is in `checkpoint.md`, the order of Units is in `wave.md`,
and the loop back from Build and Test is in `loopback.md`.

## Which Units

- The Units are the `UNIT-` entries of `inception/units-generation/unit-of-work.md`. A Unit's files live in
  `construction/<unit>/`, where `<unit>` is the Unit's directory name.
- When Units Generation did not run (the incremental scopes such as `refactor`, `bugfix`, `poc` and `express`), there is one
  Unit named `main`. Use `main` in every path, state line and audit event.
- Before the first per-unit stage, run `python3 <skill>/scripts/aidlc.py sensor unit-dag inception/units-generation/unit-of-work-dependency.md`.
  A finding (an undefined dependency or a cycle) stops the walk. Fix the Units first, as `changes.md` describes.

## The state lines

- `## Unit Progress` in `aidlc-state.md` has one line per Unit, `- <unit>: <slug>=[<mark>] <slug>=[<mark>] ...`, listing every
  per-unit stage in the scope with its own mark.
- The first per-unit stage that runs writes these lines. Later stages change only their own mark on each line.
- Write the Unit lines in dependency order. `aidlc.py next` takes the first Unit in the file that is not `[x]` or `[S]`, so
  the file order is the walk order.
- `## Stage Progress` takes the roll-up: `- [x] <slug>` once the last Unit is `[x]` or `[S]`, or `[S]` when every Unit
  skipped the stage. Record `STAGE_COMPLETED stage=<slug>` at the same time.

## Walk order

`python3 <skill>/scripts/aidlc.py next` prints `<slug> unit=<unit>` for a per-unit stage. A stage is ready only when every
stage it requires is `[x]` or `[S]` at stage level. So the walk runs stage by stage: every Unit finishes
`functional-design` before any Unit starts `nfr-requirements`, and so on. Inside one stage the Units go in the order of
the Unit lines.

## Files of one Unit

- Artifacts: `construction/<unit>/<slug>/`, for example `construction/<unit>/code-generation/code-generation-plan.md`.
- Questions: `construction/<unit>/<slug>-questions.md`. Clarifications: `construction/<unit>/<slug>-clarification.md`.
- Review: `<intent>/reviews/<stage>-<unit>.md`, as `reviewer-unit.md` describes.
- Every audit event of a per-unit stage carries `unit=<unit>`.

## Skipping

- A Unit skips a stage only when the stage's own condition says so, or when the person removed the Unit from the plan.
  Record `python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=<slug> unit=<unit> reason=<why>` and set that Unit's
  mark to `[S]`.
- A skip for one Unit never covers the other Units.

## Reading other Units

A Unit's stage reads that Unit's own folder and the shared inception contracts named in the stage file. It does not
browse sibling Unit folders. The reviewer's read scope is in `reviewer-unit.md`.

## What the state check covers

`python3 <skill>/scripts/aidlc.py validate-state` checks the stage-level marks and the pairing of each approval with its
presentation, per Unit. It does not compare a Unit's mark with that Unit's approval. `checkpoint.md` says how to check
that by hand before a Unit is marked `[x]`.

## Scope keys

`plan_approval` (Code Generation only), `guard_policy`, `review_cap` and `sensors` apply to each Unit in the same way.
`conductor.md` defines the values.
