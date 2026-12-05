# Verification: Traceability and Phase Checks

Verification shows that every requirement reaches a story and a unit, and that the phases agree with each other. Two
things do it: the traceability file (checked by a sensor) and the phase check (written at each phase boundary).

## Stable IDs

Every artifact cites the IDs of the artifacts it traces to. The IDs are permanent: never renumber them, never replace
them with prose.

| Prefix | Meaning | Example |
|--------|---------|---------|
| `FR-nnn` | Functional requirement | `FR-001` |
| `NFR-nnn` | Non-functional requirement | `NFR-004` |
| `US-nnn` | User story | `US-002` |
| `UC-nnn` | Use case, when the stage writes one | `UC-001` |
| `UNIT-nnn` | Unit | `UNIT-001` |

The sensor recognises exactly these prefixes and three digits. An ID in any other shape is not checked.

## The shared traceability file

The shared file is `inception/traceability.json` in the intent folder. `requirements-analysis` creates it; `user-stories`
and `units-generation` update it, and `delivery-planning` reads it. Its keys are added stage by stage: the file starts
with `requirements` alone, and `stories` and `units` appear once their stages write them (the schema is
`references/templates/traceability.schema.json`). A complete file looks like this:

```json
{
  "requirements": [{"id": "FR-001", "stories": ["US-001"], "units": []}],
  "stories": [{"id": "US-001", "units": ["UNIT-001"]}],
  "units": [{"id": "UNIT-001"}]
}
```

- Each requirement lists the stories and units that cover it.
- Each story lists the units that build it.
- Each unit carries only its id.

No top-level key other than these three is allowed, and `requirements` is the only one that must be present. The per-Unit `traceability.json` files of the construction stages
have their own layout, described in each stage file; the sensor does not read them.

Run the sensor on the shared file:

```
python3 <skill>/scripts/aidlc.py sensor traceability inception/traceability.json
```

It prints one finding per line and exits 1 when there is any:

- `GAP:<id>`: a requirement with no existing story and no existing unit, or a story with no existing unit.
- `ORPHAN:<id>`: a reference to a story or unit that the file does not define.

Fix every `GAP` and `ORPHAN` before the gate. A sensor that exits 2 is a usage error; check the path.

## Upstream coverage

The stages that consume upstream documents also run `sensor upstream-coverage`. It checks that every FR, NFR, US, UC
or UNIT ID the upstream files define is cited in the artifact. Each stage file names the upstream files it passes.

## When verification runs

| Boundary | What is checked |
|----------|-----------------|
| Ideation to Inception | Intent, scope and the intent backlog agree; every scope item has feasibility backing |
| Inception to Construction | Requirements, stories and architecture agree; every story traces to a requirement; the architecture covers every story |
| Construction to Operation | Architecture, code and tests agree; every Unit's code traces to its design; tests cover the acceptance criteria |
| On demand | The person can ask for a check at any point |
| Stage output written | The stage's own sensors, as its file lists them |

## Phase check

At each phase boundary, the conductor (or the closing stage) writes `verification/phase-check-<phase>.md` in the intent
folder. The template is `references/templates/phase-check.md`. It has two parts:

- `## Checks`: each check, yes or no, with its evidence (a path, or a quoted line). Include the coverage counts, the
  traceability sensor result, and the consistency checks between phases.
- `## Verdict`: `pass` when every check is yes, `stop` otherwise.

The check is written before the closing stage's gate. On that gate's approval, after `STAGE_COMPLETED` is recorded, the
verdict goes in the audit log:

```
python3 <skill>/scripts/aidlc.py audit PHASE_COMPLETED phase=<phase> verdict=<pass|stop>
```

A `stop` holds the next phase until the person decides what to do. Tell the person the verdict and where the check is.
The full rules are in `references/protocol/governance.md`.

## Process

1. Read the completed phase's artifacts and the shared traceability file.
2. Run the sensors listed for the phase. Note every `GAP`, `ORPHAN` and failed check.
3. Write the phase check with the findings as they stand.
4. Present the result. Fix what can be fixed in the phase. Record what cannot, with the reason, in the check.
5. Record the verdict with `PHASE_COMPLETED`, as above.
