---
slug: incident-response
phase: operation
order: "4.5"
execution: CONDITIONAL
condition: Execute when operational runbooks and incident response procedures are needed
lead_agent: operations
support_agents: []
mode: inline
summary_confirmation: required
produces:
  - runbooks
  - incident-plan
  - escalation-matrix
  - incident-response-questions
consumes:
  - artifact: dashboards
    required: true
  - artifact: alarms
    required: true
  - artifact: reliability-design
    required: true
  - artifact: security-design
    required: true
  - artifact: infrastructure-specification
    required: true
requires_stage:
  - observability-setup
sensors:
  - required-sections
scopes:
  - enterprise
  - feature
  - workshop
required_sections:
  runbooks: [Runbook Index, Procedures]
  incident-plan: [Severity Levels, Roles, Communication, Recovery Objectives]
  escalation-matrix: [Escalation Paths, On-Call Rotation]
inputs: dashboards and alarms from observability-setup, reliability and security design per Unit from nfr-design, infrastructure specification per Unit from infrastructure-design
outputs: operation/incident-response/runbooks.md, incident-plan.md, escalation-matrix.md; operation/incident-response-questions.md
---

# Incident Response and Runbook Generation

Write the runbooks, the incident plan and the escalation matrix that the on-call people follow when the
system fails. This stage writes documents and configuration only. It never runs a remediation, a failover
or a restore, and it never runs a command against a live system.

## When it runs

Conditional. It runs when operational runbooks and incident response procedures are needed. Otherwise skip it with
`python3 <skill>/scripts/aidlc.py audit STAGE_SKIPPED stage=incident-response reason=<why>`, and set the stage to `[S]`.

## Inputs

- `operation/observability-setup/dashboards.md` and `alarms.md`, which name the signals each runbook starts from.
- `construction/<unit>/nfr-design/reliability-design.md` and `security-design.md` for each Unit, when they exist.
- `construction/<unit>/infrastructure-design/infrastructure-specification.md` for each Unit.
- `inception/practices-discovery/team-practices.md`, when it exists, for the team's incident practices.

Where a runbook needs a backend, tool or platform the inputs do not name, ask in Step 2. Name a tool only generically.

## Steps

1. Record the start: `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=incident-response`, set `Active stage` to
   `incident-response`, and mark the stage `[-]`. Read the inputs.

2. Write the questions to `operation/incident-response-questions.md`, one `## Question N` each, formatted as set out in
   `references/protocol/questions.md`: lettered options, `X) Other (please specify)` last, a `(Recommended)` marker on one
   option and a blank `[Answer]:`. Ask about: the most likely failure modes; the escalation paths and the on-call rotation (roles
   and their order, not personal contact details); which remediation steps may be automated, and which stay manual; the
   communication procedure during an incident; the recovery time and recovery point objectives; and the backup and restore
   expectations. Ask in the file, not in the chat. End your turn and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already
   recorded it). Never record a HUMAN_TURN you did not receive.

3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers operation/incident-response-questions.md`. It exits 1 while
   any answer is empty. Flag vague answers and contradictions. For each one, append a new `## Question N` (never rewrite an
   earlier one). End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a
   HUMAN_TURN you did not receive. A blanket reply such as "go with the recommended" answers the current questions only.

4. Summary confirmation (declared `summary_confirmation: required`). Present the failure modes, the severity levels, the escalation
   paths and the recovery objectives. End your turn and wait. At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. If the person does not confirm, revise and present the summary again. On confirmation, record
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=incident-response`.

5. Write the artifacts, in `operation/incident-response/`:
   - `runbooks.md`, with `## Runbook Index` (each runbook, the alarm or signal that starts it, and its owner role) and `## Procedures`.
     Each procedure has these steps: detect (the alarm), diagnose, mitigate, verify recovery, and escalate. A remediation appears as a
     documented step that a person runs. Where the repository keeps automation as code, write the automation as configuration, and
     mark it `not run`. This stage never runs it.
   - `incident-plan.md`, with `## Severity Levels`, `## Roles`, `## Communication`, `## Recovery Objectives` (the agreed time and data
     loss targets) and `## Disaster Recovery` (the restore procedure and the backup check a person performs).
   - `escalation-matrix.md`, with `## Escalation Paths` (by severity and by time elapsed) and `## On-Call Rotation` (roles and their order).
     Record roles, never personal contact details.
   Write no secret value, no account identifier and no endpoint that carries a credential into any file.

6. Check the document sensors under `## Sensors` and fix every finding before the gate.

7. Learnings: follow `references/protocol/learnings.md` before the gate.

8. Gate: record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=incident-response` and set the stage to `[?]`, show the
   completion message, and end your turn. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a hook already recorded it). Never record a HUMAN_TURN
   you did not receive. On approval, record `GATE_APPROVED stage=incident-response`, mark the stage `[x]`, and record
   `STAGE_COMPLETED stage=incident-response`. On a request for changes, record `GATE_REJECTED stage=incident-response`, set the stage back
   to `[-]`, and revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `operation/incident-response/runbooks.md`
- `operation/incident-response/incident-plan.md`
- `operation/incident-response/escalation-matrix.md`
- `operation/incident-response-questions.md` (questions, answers, follow-ups, the summary decision)

Write in the person's language. Keep protocol tokens in English: `[Answer]:`, the severity names, the gate options and the event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections operation/incident-response/<artifact>.md --sections "<heading>" ...`
  for each of the three documents, with the headings under `required_sections` in this file's frontmatter.
- Each runbook names an alarm from `alarms.md`, and each alarm named in a runbook exists. Both are checked by hand. No sensor reads them.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 7, apply `references/protocol/learnings.md`. Record a rule only when the
person confirms it.

## Completion message

```
Incident response documents are ready for review.

- Runbooks: <count>, in operation/incident-response/runbooks.md
- Severity levels: <count>; escalation paths: <count>
- Recovery objectives: <stated, or recorded as open>
- Remediation: documented only; nothing was run

Reply with one of:
- Request changes
- Approve and continue
```
