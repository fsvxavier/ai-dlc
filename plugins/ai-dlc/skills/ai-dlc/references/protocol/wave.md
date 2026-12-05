Load when: the Units of an intent are walked in order for a per-unit stage, and the conductor must decide which Unit comes next or how Units with no dependency between them are ordered
# Waves of Units

## What a wave is

A wave is a group of Units that have no dependency on each other, because every Unit they depend on is already `[x]` or
`[S]` for the stage. The dependency artifact, `inception/units-generation/unit-of-work-dependency.md`, lists the edges and
the `## Parallel Opportunities` sets (see `units-generation.md`).

- Wave 1 holds the Units with no dependencies.
- Wave 2 holds the Units whose dependencies are all in wave 1, and so on.

Work the waves out by hand from those lists, once `sensor unit-dag` reports no finding. The script does not print waves.

## How the walk uses waves

- The walk is serial: the Units of a wave are taken one at a time (`parallel-units.md`). Each Unit has its own checkpoint
  (`checkpoint.md`). A wave is never one gate for several Units.
- Write the Unit lines of `## Unit Progress` in wave order, and inside a wave in the order of `## Parallel Opportunities`.
  `python3 <skill>/scripts/aidlc.py next` takes the Units in the order of those lines.
- A Unit in a later wave does not start while a Unit it depends on is unsettled for that stage.

## Why the order matters most for Code Generation

Code Generation writes the one shared workspace. A Unit built before a Unit it depends on has no code to call yet. The
design stages write only into their own Unit folder, so their content does not depend on the order between Units. They
follow the same wave order anyway, so the state file has one order for every per-unit stage.
