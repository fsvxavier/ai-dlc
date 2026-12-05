# AI-DLC State: {{label}}

<!-- Checkbox states: [ ] pending, [-] in progress, [?] awaiting human, [R] in review, [x] approved, [S] skipped. Written by aidlc.py and the ai-dlc skill. -->

## Project Information
<!-- Workspace Detection fills: project type (greenfield or brownfield), stack, build and test commands. -->
- Label: {{label}}
- Created: {{created_at}}

## Scope Configuration
- Scope: {{scope}}
- Depth: pending

## Runtime State
- Active phase: none
- Active stage: none

## Extensions
| Extension | Enabled | Decided At |
|-----------|---------|------------|

## Phase Progress
<!-- Filled by the workflow as phases start and finish. -->

## Stage Progress
<!-- Empty on init. state-init writes one line per stage in the stage table: `- [ ] <slug>` in scope, `- [S] <slug>` out of scope. -->

## Unit Progress
<!--
Filled when construction starts: one line per unit, listing each for_each stage as `<slug>=[<mark>]`.
Format: - <unit>: <slug>=[<mark>] <slug>=[<mark>] ...
Example: - unit-a: functional-design=[x] nfr-requirements=[-]
-->

## Current Status
- Status: initialized
- operation_opt_in: false

## Hooks
<!-- Optional host hooks (references/hooks.md). They only act where hooks are installed. Set a line to off to turn that hook off for this intent. -->
- human-turn: on
- write-guard: on
- audit-guard: on
- artifact-freeze: on
- review-scope: on
- install-guard: on
- artifact-record: on
- stop-reminder: on

## Session Resume Point
<!-- Resume from the artifacts, then memory.md, then audit.md, then this file. -->
- Next action: none yet
