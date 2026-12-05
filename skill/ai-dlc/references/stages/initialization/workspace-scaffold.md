---
slug: workspace-scaffold
phase: initialization
order: "0.1"
execution: ALWAYS
condition: Creates the intent record through init and checks the phase folders; an existing intent is reused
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
outputs: the per-intent record (aidlc-state.md, audit.md, memory.md and the ideation, inception, construction, operation and verification folders) and the space-level memory, knowledge and codekb folders
---

# Workspace Scaffold

Create the intent record through `init` and confirm the folders it makes. An
existing intent is reused. Produces no document.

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
   and points the active-space and active-intent cursors at it. If `init`
   reports that the intent already exists, use that folder and do not try to
   create a second one.
2. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=workspace-scaffold`.
   Stage Progress does not exist yet, so the marking is recorded in audit only;
   state-init writes the stage lines.
3. Verify the space-level directories that `init` created:
   - `aidlc/spaces/<space>/codekb/`, the shared store that brownfield reverse
     engineering fills later. Repository folders inside it appear only when
     that stage writes to them.
   - `aidlc/spaces/<space>/knowledge/`, free-form team domain knowledge. It
     stays empty until the team adds files.
   - `aidlc/spaces/<space>/memory/`, the guardrail folder (`org.md`, `team.md`,
     `project.md`). Seed it in step 4 below.
   Never seed these folders with README files.
4. Seed the memory layers. Copy each file only when its target is absent, and never
   overwrite an existing file: a team's affirmed practices live there.
   - Copy `references/memory-seeds/org.md`, `team.md` and `project.md` into
     `aidlc/spaces/<space>/memory/`.
   - Copy `references/memory-seeds/project.md` into the intent's `memory.md` when
     that file is absent. `init` creates `memory.md` empty, so this copy applies
     only when the file is missing.
   The phase seeds in `references/memory-seeds/phases/` are not copied. The conductor
   reads the matching one from the skill at each phase start.
5. Verify the intent layout that `init` created. It creates `ideation/`,
   `inception/`, `construction/`, `operation/` and `verification/` under the
   intent folder, plus `aidlc-state.md`, `audit.md` and `memory.md`. `init`
   does not create `initialization/`: initialization stages write no artifacts
   folder. Phase folders the scope excludes stay empty; do not delete them. Do
   not create per-stage folders here; a stage creates its own folder when it
   first writes an artifact.
6. Confirm in one plain line that the workspace is ready and name the intent
   folder the person's work will live in. Do not print the directory tree.
7. Record the end: `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=workspace-scaffold`.
   As in step 2, this is recorded in audit only; state-init marks the stage
   `[x]` when it writes Stage Progress.
8. Continue automatically to workspace-detection. Do not wait for the person.

## Artifacts

None. The stage creates the intent folder through `init` and records its
progress in the audit log. The intent folder layout is:

- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/aidlc-state.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/audit.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/memory.md`
- `aidlc/spaces/<space>/intents/<YYMMDD>-<label>/ideation/`, `inception/`,
  `construction/`, `operation/` and `verification/` (folders)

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
