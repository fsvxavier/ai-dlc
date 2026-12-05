Load when: a file names a phase, a stage, a Unit, a scope, a gate or a mark, or a term in this glossary is unclear or about to be used in an artifact
# Terminology

## Lifecycle

- **Phase.** One of the lifecycle groups: `initialization`, `ideation`, `inception`, `construction` and `operation`. A phase
  is a folder under the intent folder. Say "phase" only for these groups.
- **Stage.** One step of work inside a phase, with its own file under `references/stages/<phase>/`. Each stage has a slug,
  for example `requirements-analysis` or `code-generation`. Say "stage" for every step, never "phase".
- **Scope.** The set of stages an intent runs, and the ceremony around them. Chosen at intent creation, or by the person.
  The scope file is `references/scopes/<scope>.md`.
- **Ceremony keys.** The scope's settings for depth, sensors, learnings, summary confirmation, plan approval, guard policy,
  collaborators and reviews. `conductor.md` defines them.
- **Depth.** How much detail each artifact carries: Minimal, Standard or Comprehensive. See `depth-levels.md`.

## Work and records

- **Intent.** One piece of work that the lifecycle runs for. Its folder holds the artifacts, the state file and the audit log.
- **Unit.** One part of the system that is built as a whole. A Unit is listed in `unit-of-work.md` with a `UNIT-` ID, and has
  a folder under `construction/`. `main` is the Unit that stands for the whole intent when Units Generation did not run.
- **Per-unit stage.** A stage that runs once for each Unit. There are five, listed in `construction.md`.
- **Wave.** A group of Units with no dependency between them. See `wave.md`.
- **Bolt and Batch.** Delivery-planning terms. A Bolt is one pass over a piece of the work that ends in something that runs.
  A Batch is a group of Bolts. `delivery-planning.md` defines them where it first uses them.
- **State file.** `aidlc-state.md`: the scope, the marks, the Unit lines and the current stage.
- **Audit log.** `audit.md`: the append-only record of events. The only writers are `aidlc.py audit` and `aidlc.py human-turn`.
- **Memory.** `memory.md` in the intent folder: the learnings diary, when the scope keeps it.
- **Questions file.** The file that holds a stage's questions and their answers. Its clarification file holds contradictions.

## Gates and marks

- **Gate.** The approval point at the end of a stage, or of a Unit within a per-unit stage. It ends with the two replies
  `Request changes` and `Approve and continue`.
- **Mark.** The state of a stage or of a Unit's stage, written as a checkbox:
  `[ ]` pending, `[-]` in progress, `[?]` awaiting the person, `[R]` in review, `[x]` approved, `[S]` skipped.
- **Summary confirmation.** The checkpoint where the person confirms a consolidated summary of the answers before the artifacts
  are generated (`summary.md`).
- **Review.** A reviewer pass on an artifact, with the verdict `READY` or `NOT-READY` (`reviewer.md`).
- **Sensor.** A deterministic check on a Markdown artifact, run with `aidlc.py sensor` (`sensors.md`).

## Usage

- Use the person's language in the artifacts. Keep the protocol tokens in English: the status words, the gate replies, the
  event names, the IDs and `[Answer]:`.
- Name a thing the way the stage file names it. A new word in an artifact is defined in one clause where it first appears.
- Avoid names of vendor products in the artifacts unless the person's work is about that product.
