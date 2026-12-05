---
slug: workspace-scaffold
phase: initialization
order: "0.1"
execution: ALWAYS
condition: Ensure-exists the per-intent record and in-scope phase dirs, idempotent (creates on demand, skips existing)
lead_agent: conductor
support_agents: []
mode: inline
produces: []
consumes: []
requires_stage: []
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
inputs: none (first stage after session start)
outputs: the per-intent record tree (one dir per in-scope phase + verification dir) and the space-level knowledge/ and codekb/ dirs
---

# Workspace Scaffold

Ensure the intent record and the directories the scope needs exist. Creates
missing directories and skips existing ones, so running it twice is harmless.
Produces no document.

## When it runs

Always, as the first stage of every scope, before any other stage. It has no
approval gate and no skip rule.

## Inputs

- The label and scope chosen for this intent (from the conductor).
- The active space name (default `default`).

## Steps

1. Create the intent record if it does not exist yet:
   `python3 <skill>/scripts/aidlc.py init --label "<label>" --scope <scope> --space <space>`.
   It prints the intent folder `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/`
   and points the active-space and active-intent cursors at it. If the intent
   already exists, use that folder and do not create a second one.
2. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=workspace-scaffold`
   and set the stage to `[-]` in progress in `aidlc-state.md` (Stage Progress).
3. Ensure the space-level directories exist (created on demand, never seeded
   with README files):
   - `aidlc/spaces/<space>/codekb/`, the shared store that brownfield
     reverse engineering fills later. Repository folders inside it appear only
     when that stage writes to them.
   - `aidlc/spaces/<space>/knowledge/`, free-form team domain knowledge. Create
     it empty; the team adds files over time.
4. Ensure the phase directories inside the intent folder exist, one per phase
   the scope runs: `initialization/`, and each of `ideation/`, `inception/`,
   `construction/`, `operation/` that holds at least one stage the scope
   executes. Always create `verification/`. A phase the scope excludes gets no
   directory. Do not create per-stage folders here; a stage creates its own
   folder when it first writes an artifact.
5. Confirm in one plain line that the workspace is ready and name the intent
   folder the person's work will live in. Do not print the directory tree.
6. Mark the stage `[x]` in `aidlc-state.md` and record the end:
   `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=workspace-scaffold`.
7. Continue automatically to workspace-detection. Do not wait for the person.

## Artifacts

None. The stage writes directories and the state line only. The intent folder
layout is:

- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/aidlc-state.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/audit.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/memory.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/<phase>/` (in-scope phases)

Application code never goes under `aidlc/`.

## Sensors

None. The stage produces no agent-authored markdown, so no document sensor
applies. Check the layout with `python3 <skill>/scripts/aidlc.py status` if
needed.

## Learn

Initialization stages have no approval gate, so the learnings step does not
apply here. Do not write to `memory.md` in this stage.

## Completion message

No gate. Say the workspace is ready, then continue to workspace-detection
without waiting.
