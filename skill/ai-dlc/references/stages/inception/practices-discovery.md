---
slug: practices-discovery
name: Practices Discovery
phase: inception
order: "2.2"
execution: CONDITIONAL
condition: Always rerun for freshness. Brownfield discovers practices from evidence and reverse-engineering artifacts. Greenfield asks the person with structured questions, using org.md defaults.
lead_agent: pipeline-deploy
support_agents:
  - quality
  - developer
  - devsecops
mode: subagent
summary_confirmation: required
produces:
  - team-practices
  - discovered-rules
  - evidence
  - practices-discovery-timestamp
consumes:
  - artifact: code-structure
    required: false
    conditional_on: brownfield
  - artifact: technology-stack
    required: false
    conditional_on: brownfield
  - artifact: dependencies
    required: false
    conditional_on: brownfield
  - artifact: code-quality-assessment
    required: false
    conditional_on: brownfield
  - artifact: architecture
    required: false
    conditional_on: brownfield
  - artifact: business-overview
    required: false
    conditional_on: brownfield
requires_stage:
  - state-init
  - reverse-engineering
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - infra
  - classic
  - workshop
required_sections:
  team-practices: [Way of Working, Walking Skeleton, Testing Posture, Deployment, Code Style]
  discovered-rules: [Mandated, Forbidden]
  evidence: [Participants, Interview Decisions, Unresolved Uncertainty]
inputs: aidlc-state.md, the code knowledge base for brownfield projects, aidlc/spaces/<space>/memory/org.md (greenfield defaults), memory/team.md (re-run baseline)
outputs: inception/practices-discovery/team-practices.md, discovered-rules.md, evidence.md, practices-discovery-timestamp.md, and contributions/<role>.md per support role (relative to the intent folder); on approval, memory/team.md and memory/project.md in the space
---

# Practices Discovery

Find out how the team works: its way of working, whether the first build should
be a walking skeleton, its testing posture, its deployment habits and its code
style. The lead drafts the practices from evidence. The support roles review the
draft separately and without seeing each other's notes. The person settles the
practice choices in an interview. The approved result is written to the space's
memory so later stages follow it.

## When it runs

Runs in every scope that includes it, and reruns for freshness. Skip only when
the scope's plan marks it SKIP: set the stage `[S]` and audit
`STAGE_SKIPPED stage=practices-discovery reason=<reason>`.

## Inputs

- `<intent>/aidlc-state.md`: the project type.
- Brownfield: the reverse-engineering artifacts in `aidlc/spaces/<space>/codekb/<repo>/`, plus git history, CI and deployment configuration in the project.
- Greenfield: the five matching sections of `aidlc/spaces/<space>/memory/org.md`, used as suggested defaults and not as established facts.
- Re-run: the matching non-empty sections of `aidlc/spaces/<space>/memory/team.md`, used as the current affirmed baseline.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=practices-discovery`,
   set `Active stage` to `practices-discovery`, and mark the stage `[-]`. Read the
   project type and the active space. Steps 2 to 8 run for both project types.
2. Lead draft (always). Work as the `pipeline-deploy` role, reading its persona
   file at `references/agents/pipeline-deploy.md`. Write an initial version of
   the four declared artifacts under `<intent>/inception/practices-discovery/`.
   - Brownfield: infer the branching strategy, deployment cadence, environment
     layout and visible team conventions from git history and CI configuration.
   - Greenfield: take the defaults from `org.md` and mark each one as a suggestion.
   - Re-run: start from the affirmed `team.md` content.
3. Support review (only when `support_agents` lists roles). For each role in
   turn, read its persona file (`references/agents/<role>.md`), then review only
   the lead's draft and the evidence paths. Never show a role another role's
   contribution. Each role writes `<intent>/inception/practices-discovery/contributions/<role>.md`
   with the first line `**Collaborator:** <role>`, then `## Contribution` and
   `## Positions`. Each position is `AGREE` or `OBJECT`, with a reason. The roles:
   - `quality`: testing posture, coverage tooling, CI quality gates, gaps the interview must settle.
   - `developer`: naming, layer boundaries, error handling, file organization, code style.
   - `devsecops`: lint and format rules, static and dynamic security testing, secret and dependency scanning, supply-chain controls.

   When the scope's `support_agents` is empty, skip this step: the lead's draft
   stands and no contribution files are written.
4. Interview (always). Write `inception/practices-discovery-questions.md`
   with one `## Question N` for each of the five areas: Way of Working, Walking
   Skeleton, Testing Posture, Deployment and Code Style. Ask in the person's words,
   not the section names. Examples: "How should changes reach the main branch?",
   "Build a thin end-to-end slice first? A walking skeleton is a minimal version
   that runs the whole way through, built first to prove the pieces connect before
   the real features go in." Give each question its options, formatted as set out
   in `references/protocol/questions.md`.
   - Brownfield: ask only what the draft and the contributions could not establish.
   - Greenfield: ask all five areas, offering the `org.md` values as suggested answers.
   - Re-run: show the current `team.md` content as the default.

   Ask in the file only. End your turn and wait. When the person replies, at the start of your next turn,
   write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
   Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/practices-discovery-questions.md`.
   It exits 1 while an answer is empty. Ask follow-up questions where answers conflict.
5. Lead integration. Work as the `pipeline-deploy` role again and update the four
   declared artifacts from the draft, the contributions and the answers:
   - `team-practices.md`: five sections, `## Way of Working`, `## Walking Skeleton`,
     `## Testing Posture`, `## Deployment` and `## Code Style`, in team voice.
     `## Testing Posture` carries `- **Methodology**: <tdd | bdd | atdd | test-after | custom>`
     and `- **Ordering**: <one sentence>`. Use `custom` when the answers mix
     cadences. `## Way of Working` carries `- **Integration branch**: <branch>`,
     and, when the answer says how changes reach that branch, `- **Changes reach main**: by pull request` or `- **Changes reach main**: by direct push`.
   - `discovered-rules.md`: `## Mandated` rules in `- ALWAYS ...` form and
     `## Forbidden` rules in `- NEVER ...` form, only for hard constraints the
     person stated. A heading with no rule holds only `None.`
   - `evidence.md`: `## Participants` (what each role inspected), `## Interview Decisions`
     and `## Unresolved Uncertainty`.
   - `practices-discovery-timestamp.md`: one line, `Discovered: <ISO-8601 timestamp> at commit <hash>`.

   Record the draft: `python3 <skill>/scripts/aidlc.py audit ARTIFACT_UPDATED stage=practices-discovery path=inception/practices-discovery/team-practices.md`.
6. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the five practices and the rules. End your turn and
   wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip
   this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
   On confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=practices-discovery`.
   Follow `references/protocol/summary.md`. Do not promote anything before this confirmation.
7. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
8. Reviewer: none declared for this stage.
9. Learnings: follow `references/protocol/learnings.md` before the gate.
10. Gate. Record `GATE_PRESENTED stage=practices-discovery` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    - On a request for changes: record `GATE_REJECTED stage=practices-discovery`,
      set the stage to `[-]`, revise through the lead, and go back to the gate.
      A rejection voids any promotion already made, so the next approval promotes again.
    - On approval: promote before you close the gate. Copy the five sections of
      `team-practices.md` into `aidlc/spaces/<space>/memory/team.md`, replacing the
      same headings, and append the `Mandated` and `Forbidden` rules of
      `discovered-rules.md` to `aidlc/spaces/<space>/memory/project.md`, stamped with
      today's date. Record `ARTIFACT_UPDATED` for each memory file. Then record
      `GATE_APPROVED stage=practices-discovery`, mark the stage `[x]`, and run
      `audit STAGE_COMPLETED stage=practices-discovery`.

## Artifacts

All paths are relative to the intent folder, except the memory files:

- `inception/practices-discovery/team-practices.md`
- `inception/practices-discovery/discovered-rules.md`
- `inception/practices-discovery/evidence.md`
- `inception/practices-discovery/practices-discovery-timestamp.md`
- `inception/practices-discovery/contributions/<role>.md` (one per support role that ran)
- `inception/practices-discovery-questions.md` (the interview)
- On approval: `aidlc/spaces/<space>/memory/team.md` and `memory/project.md`

Write in the person's language. Keep protocol tokens in English: `ALWAYS`,
`NEVER`, `AGREE`, `OBJECT`, the methodology values and the gate options.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each document, with the headings listed under `required_sections` in this file's frontmatter.
  `## Testing Posture` must carry the Methodology and Ordering lines.
- `upstream-coverage`: for brownfield runs, `--upstream` lists the reverse-engineering
  artifacts that exist in `aidlc/spaces/<space>/codekb/<repo>/` (code-structure,
  technology-stack, dependencies, code-quality-assessment, architecture,
  business-overview). Pass only files that exist. Greenfield runs have no
  upstream files, so the check is not run. It checks FR, NFR, US, UC and UNIT IDs
  only; these artifacts define none, so it passes.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 9, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Practices discovery is ready for review.

- Team practices: inception/practices-discovery/team-practices.md
- Discovered rules: inception/practices-discovery/discovered-rules.md
- Evidence: inception/practices-discovery/evidence.md

On approval the practices are written to memory/team.md and memory/project.md.

Reply with one of:
- Request changes
- Approve and continue
```
