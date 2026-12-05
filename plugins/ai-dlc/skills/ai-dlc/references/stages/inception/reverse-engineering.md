---
slug: reverse-engineering
name: Reverse Engineering
phase: inception
order: "2.1"
execution: CONDITIONAL
condition: Execute when the project is brownfield (existing code). Skip for greenfield projects. On a rerun, a verified-current code knowledge base may be reused by the person's choice.
lead_agent: developer
support_agents:
  - architect
mode: pipeline
produces:
  - business-overview
  - architecture
  - code-structure
  - api-documentation
  - component-inventory
  - technology-stack
  - dependencies
  - code-quality-assessment
  - reverse-engineering-timestamp
consumes: []
requires_stage:
  - state-init
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - security-patch
  - classic
  - workshop
  - express
required_sections:
  business-overview: [Business Context Diagram, Business Description, Component Level Business Descriptions]
  architecture: [System Overview, Architecture Diagram, Component Descriptions, Data Flow, Integration Points, Infrastructure Components, Interaction Diagrams]
  code-structure: [Packages and Modules, File Classification, Code Patterns]
  api-documentation: [External APIs, Internal APIs]
  component-inventory: [Component List, Dependencies]
  technology-stack: [Languages, Frameworks and Libraries, Build and Tooling]
  dependencies: [External Dependencies, Internal Dependencies]
  code-quality-assessment: [Test Coverage, Linting and CI/CD, Documentation Quality, Technical Debt]
  reverse-engineering-timestamp: [Run Record, Scope of Analysis]
inputs: aidlc-state.md (project type), the project source, the existing code knowledge base when one is present
outputs: aidlc/spaces/<space>/codekb/<repo>/ (nine artifacts and snapshot.json), inception/reverse-engineering/developer-scan.md (relative to the intent folder)
---

# Reverse Engineering

Read an existing codebase and record what it is: its business purpose, its
architecture, its code structure, its interfaces, its dependencies and its
quality. The results form the shared code knowledge base that every later
inception stage reads. This stage writes no application code and changes no
source file.

## When it runs

Runs when the project is brownfield, meaning the workspace already holds
application code. Skip it for greenfield projects: set the stage `[S]` and
audit `STAGE_SKIPPED stage=reverse-engineering reason=greenfield`. The project
type is the person's call: when they say the work is on existing code, do not
skip, even if the scan finds little.

Reruns are governed by the freshness check in Step 2. A store that is still
current may be reused by the person's choice; any other store is rescanned.

## Inputs

- `<intent>/aidlc-state.md`: the project type from Workspace Detection.
- The project source, read in place. Respect the repository's `.gitignore` files.
- The existing knowledge base at `aidlc/spaces/<space>/codekb/<repo>/`, when present.
- Guardrails from `aidlc/spaces/<space>/memory/{org,team,project}.md`, if they exist.

`<repo>` is the project folder name, and `<repo path>` is that repository's path on
disk (the project folder itself for a single repository). When the person names several
repositories for this intent, run Steps 2 to 6 once per repository, each in its
own `codekb/<repo>/` folder, with that repository's `<repo path>`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=reverse-engineering`,
   set `Active stage` to `reverse-engineering`, and mark the stage `[-]`. Confirm
   the project type in `aidlc-state.md`. Greenfield: skip as described above.
2. Freshness check. Look for `aidlc/spaces/<space>/codekb/<repo>/snapshot.json`.
   - Missing: no store exists (NO_STORE). Go to Step 3 with no question.
   - Present: run `python3 <skill>/scripts/aidlc.py codekb diff --repo <repo path> --snapshot aidlc/spaces/<space>/codekb/<repo>/snapshot.json`.
     It prints three lines, `added:`, `removed:` and `changed:`, and `none` means
     an empty list. All three `none` means CURRENT. Any path in any list means STALE.
   - CURRENT and the store's `Scope of Analysis` covers this intent's area: ask
     reuse, full rescan or focused scan.
   - Otherwise (STALE, or CURRENT with coverage that does not fit): ask full
     rescan or focused scan. A full rescan replaces all nine artifacts; a
     focused scan updates only the area this intent touches.
   - Ask in `inception/reverse-engineering-questions.md` as `## Question 1`, with
     the diff summary and the store's analysed paths in the question text,
     formatted as set out in `references/protocol/questions.md`. End your turn
     and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
     (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
   - Record the choice: `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=reverse-engineering question_kind=codekb-scope decision=<reuse|full|focused>`.
   - On reuse: audit `STAGE_SKIPPED stage=reverse-engineering reason=codekb-reuse`,
     set the stage `[S]`, tell the person the store is unchanged, and stop.
     Do not open a gate.
3. Snapshot the source before any scan: run
   `python3 <skill>/scripts/aidlc.py codekb snapshot --repo <repo path> --out <intent>/inception/reverse-engineering/snapshot.json`.
   Synthesis and publication use this snapshot; the stored copy becomes the next run's freshness baseline.
4. Developer pass: scan the code. Read the files with the file tools, one folder
   at a time. For the whole repository (full scan) or the area the intent names
   (focused scan), find:
   - packages, modules and their purposes;
   - build systems, configuration and dependency relationships;
   - external and internal interfaces (endpoints, contracts, public methods);
   - frameworks and libraries with their versions;
   - test directories, test frameworks and coverage configuration;
   - code quality signals (linting, CI/CD, documentation);
   - technical debt signals.

   Scan only what people wrote. Leave out what `.gitignore` ignores, and skip
   build outputs, dependency folders and IDE or tool caches even where nothing
   ignores them. Do not scan the skill's own install files (the `aidlc/` workspace,
   the harness folders such as `.claude/`, `.kiro/`, `.codex/`, `.cursor/` and
   `.opencode/`, and any file AI-DLC generated). Run no tests, builds or
   programs unless the person asked for that.

   Write `<intent>/inception/reverse-engineering/developer-scan.md` with these
   sections: `## Developer Code Scan Results`, `### Scan Coverage` (what was
   analysed deeply, what was skimmed, and what was left out unopened) and
   `## Handoff Summary`. A focused scan keeps its deep coverage inside the
   area the intent names.
5. Architect pass: read `developer-scan.md`, and open source files only to check
   a claim. Write the nine artifacts into `<intent>/inception/reverse-engineering/codekb-stage/`
   (a temporary folder holding exactly those nine files):
   Each artifact uses these `##` sections, in this order, and each section has text:
   - `business-overview.md`: `## Business Context Diagram`, `## Business Description`, `## Component Level Business Descriptions` (business domain, purpose and key functionality, per component).
   - `architecture.md`: `## System Overview`, `## Architecture Diagram` (Mermaid), `## Component Descriptions`, `## Data Flow`, `## Integration Points`, `## Infrastructure Components`, `## Interaction Diagrams` (how the main business transactions run across components, as sequence or flow diagrams).
   - `code-structure.md`: `## Packages and Modules`, `## File Classification`, `## Code Patterns`.
   - `api-documentation.md`: `## External APIs`, `## Internal APIs` (endpoints, contracts and methods).
   - `component-inventory.md`: `## Component List` (every component with its responsibility), `## Dependencies`.
   - `technology-stack.md`: `## Languages`, `## Frameworks and Libraries` (with versions), `## Build and Tooling`.
   - `dependencies.md`: `## External Dependencies`, `## Internal Dependencies` (cross-package relationships).
   - `code-quality-assessment.md`: `## Test Coverage`, `## Linting and CI/CD`, `## Documentation Quality`, `## Technical Debt`.
   - `reverse-engineering-timestamp.md`: `## Run Record` (the date, the commit hash when the project is under git, and the snapshot's head), then `## Scope of Analysis` with `kind: full` or `kind: partial`, `analyzed.paths` (the paths read deeply) and `shallow.paths` (the paths skimmed). A partial store never lists `./` in `analyzed.paths`.

   Where a store exists and the scan is focused, read the existing nine artifacts
   first. Update only the sections that cover the scanned area and keep the
   rest. When the store was STALE, its old deep paths move to `shallow.paths`
   because their coverage can no longer be verified. A full rescan rewrites all nine.

   Run the required-sections sensor (Sensors) on the staged files. Fix every
   finding before publishing.
6. Publish: copy the nine files from `codekb-stage/` into
   `aidlc/spaces/<space>/codekb/<repo>/`, copy `snapshot.json` there as well, and
   delete the `codekb-stage/` folder. Record once:
   `python3 <skill>/scripts/aidlc.py audit ARTIFACT_CREATED stage=reverse-engineering path=aidlc/spaces/<space>/codekb/<repo>/`.
7. Sensors: run the sensors under `## Sensors`. There are no upstream artifacts
   for this stage, so the upstream-coverage check is not run.
8. Reviewer: none declared for this stage.
9. Learnings: follow `references/protocol/learnings.md` before the gate.
10. Gate: record `GATE_PRESENTED stage=reverse-engineering` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    On approval, record `GATE_APPROVED stage=reverse-engineering`, mark the stage
    `[x]`, and run `audit STAGE_COMPLETED stage=reverse-engineering`. On a request
    for changes, record `GATE_REJECTED stage=reverse-engineering`, set the stage
    back to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

The nine artifacts live in the space-level store, not in the intent folder:

- `aidlc/spaces/<space>/codekb/<repo>/business-overview.md`
- `aidlc/spaces/<space>/codekb/<repo>/architecture.md`
- `aidlc/spaces/<space>/codekb/<repo>/code-structure.md`
- `aidlc/spaces/<space>/codekb/<repo>/api-documentation.md`
- `aidlc/spaces/<space>/codekb/<repo>/component-inventory.md`
- `aidlc/spaces/<space>/codekb/<repo>/technology-stack.md`
- `aidlc/spaces/<space>/codekb/<repo>/dependencies.md`
- `aidlc/spaces/<space>/codekb/<repo>/code-quality-assessment.md`
- `aidlc/spaces/<space>/codekb/<repo>/reverse-engineering-timestamp.md`
- `aidlc/spaces/<space>/codekb/<repo>/snapshot.json` (the freshness baseline; not a document)

Intent-folder files: `inception/reverse-engineering/developer-scan.md`,
`inception/reverse-engineering/snapshot.json`, and the question file
`inception/reverse-engineering-questions.md` when a store decision was asked.

Write the artifacts in the person's language. Keep protocol tokens in English:
event names, `## Scope of Analysis` fields and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each of the nine artifacts, with the headings listed under `required_sections`
  in this file's frontmatter. Run it on the staged copies before publishing.
- `upstream-coverage`: no upstream artifacts exist for this stage, so nothing is run.
- Freshness: `python3 <skill>/scripts/aidlc.py codekb diff --repo <repo path> --snapshot <snapshot>`
  is the check the next run performs. Right after publishing, confirm it prints
  `added: none`, `removed: none` and `changed: none`. Its exit code is 0 in every
  case, so read the three lines.

## Learn

Keep the learnings diary at `<intent>/memory.md` while working. At Step 9, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Reverse engineering is ready for review.

- Code knowledge base: aidlc/spaces/<space>/codekb/<repo>/ (nine artifacts)
- Coverage: <full or partial, with the analysed paths in one line>
- Snapshot: aidlc/spaces/<space>/codekb/<repo>/snapshot.json

Reply with one of:
- Request changes
- Approve and continue
```
