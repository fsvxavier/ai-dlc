---
slug: state-init
name: State Initialization
phase: initialization
order: "0.3"
execution: ALWAYS
condition: Creates full populated state file and determines routing — auto-proceeds
lead_agent: conductor
support_agents: []
mode: inline
produces: []
consumes: []
requires_stage:
  - workspace-detection
sensors: []
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - infra
  - security-patch
  - classic
  - workshop
  - express
  - lean
inputs: workspace classification from workspace-detection, scope from the conductor, the request text
outputs: aidlc-state.md (full populated version) and project-description.json in the intent folder
---

# State Initialization

Turn the template state file into the populated state for this intent: the
request text, the project type and stack, the scope's stage list, and the
routing to the first working stage.

## When it runs

Always, after workspace-detection. It has no approval gate and no skip rule.

## Inputs

- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/aidlc-state.md` created by
  workspace-scaffold.
- The classification and stack from `aidlc-state.md` (workspace-detection).
- The scope the conductor chose, and the request text exactly as the person
  wrote it.
- The state template at `references/templates/aidlc-state.md`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=state-init`
   and set `Active stage` to `initializing state`. Stage Progress is written in
   step 3, so this stage's start is recorded in audit only.
2. Persist the request text. Write the exact text the person gave, with outer
   whitespace trimmed, as one JSON string into
   `<intent>/project-description.json`. Use JSON string escaping, never raw
   newlines or hand-built quoting. Write a single-line preview of at most 80
   characters into the `Project` line of `Project Information` in the state file.
   Do not put secrets or account identifiers in the preview.
3. Populate the state file from the template. Keep `Label` and `Created`, and
   fill in these sections:
   - `Project Information`: `Project Type` and `Project Type Source` from
     workspace-detection, the stack lines (languages, frameworks, build system,
     test infrastructure) from workspace-detection, and the start time from
     `python3 <skill>/scripts/aidlc.py now`.
   - `Scope Configuration`: `Scope` and `Depth`.
   - `Stage Progress`: one line per stage in the stage table, in order: `- [ ] <slug>` for each stage the scope lists, and `- [S] <slug>` for each stage it does not list.
     Read the scope's column in `python3 <skill>/scripts/aidlc.py table`. Mark
     `workspace-scaffold` and `workspace-detection` as `[x]`, and `state-init`
     as `[-]`; it becomes `[x]` in step 6.
   - `Runtime State`: `Active phase` and `Active stage`, the first working stage
     set in step 4.
   - `Current Status`: `initialized`.
   - `Session Resume Point`: next action.

   Total stages: count only the stages the scope executes, not the skipped ones.
   Use the scope column for the counts; do not count by hand from memory.
4. Route to the first working stage. It is the first stage, in stage order,
   that the scope executes, with reverse-engineering marked `[S]` for a
   greenfield project. When the scope executes no working stage, the first
   working stage is intent-capture. Where the scope runs Ideation, that is
   intent-capture. Otherwise it is the first stage in Inception.
   Confirm the choice with `python3 <skill>/scripts/aidlc.py next`, and write
   the result into `Active stage` and `Active phase`.
5. Decide whether to continue. When the person asked only to create the
   workspace and not to start work, set `Current Status` to `initialized`, tell
   them to start the work with a scope, and stop here. Otherwise set `Active
   phase` to the phase of the first working stage and continue.
6. Mark the stage `[x]` in `aidlc-state.md`, then run
   `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=state-init`.
7. Continue automatically to the first working stage. Do not wait for the person.

## Artifacts

- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/aidlc-state.md` (populated
  state, written by the agent; the script reads it but has no subcommand that
  writes it).
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/project-description.json` (the
  request text as one JSON string).

## Sensors

None. The state file is a structured manifest, not free-form markdown, so no
document sensor applies. Check it with
`python3 <skill>/scripts/aidlc.py validate-state` when needed.

## Learn

Initialization stages have no approval gate, so the learnings step does not
apply here.

## Completion message

No gate. If the stage continues, say that the workspace is initialized and name
the first working stage in one line. If the person asked only for the
workspace, say `Workspace initialized. Start the work with a scope to begin.`
and stop.
