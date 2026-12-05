# Audit Events

The audit log is `audit.md` in the intent folder (`aidlc/spaces/<space>/intents/<intent>/audit.md`). Every row is written
with the script, never by hand:

```
python3 <skill>/scripts/aidlc.py audit <EVENT> key=value ...
python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md
```

The template is `references/templates/audit.md`. This file lists the events the script accepts, and what each one means.
The script refuses any event name not in this list (exit 2), and this list must stay the same as the script's `EVENTS`.

## Entry format

```
## 2026-12-05T10:14:02Z | STAGE_STARTED | stage=requirements-analysis
## 2026-12-05T10:20:44Z | HUMAN_TURN
> Yes, go ahead with the mobile scope.
> Keep the export feature out for now.
```

- **Header**: `## ` then the UTC timestamp (`YYYY-MM-DDTHH:MM:SSZ`), ` | `, the event name in capitals, then optional
  ` | ` and the fields.
- **Timestamp**: the script stamps it. Never pass a `Timestamp` field.
- **Fields**: `key=value`, separated by spaces. Keys are letters, digits and underscores, starting with a letter or
  underscore. A value is one line. A value must not contain text shaped like another key (`word=`), so write
  `reason='the export is out of scope'` rather than `reason=scope: export=no`. Quote a value with spaces in the shell.
- **Verbatim lines**: the person's words follow the header as quoted lines (`> `), exactly as they were typed. Pass
  them with `--verbatim-file <path>` (the file holds the words, with secrets replaced by `[REDACTED]`; write it with the file tools first). Never summarise a person's words.
- **Append-only**: the script only appends. Never edit or delete an entry. If an entry is wrong, record a new one that
  says so.

The validator (`aidlc.py validate-state`) reads `GATE_PRESENTED`, `GATE_APPROVED`, `HUMAN_TURN` and the `stage` and
`unit` fields. Its rules are in the Gate events below.

## Gate events

A gate is the point where the person approves or rejects a stage's output. Every gate follows this order:

1. `GATE_PRESENTED stage=<slug>` (add `unit=<unit>` for a per-Unit stage), then the stage shows its gate question.
2. The person replies. Write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md`, then run `human-turn --verbatim-file <intent>/last-reply.md`.
3. `GATE_APPROVED` or `GATE_REJECTED` for the same stage and unit.

The validator requires, for `GATE_APPROVED`: a `GATE_PRESENTED` for the same stage and unit, a `HUMAN_TURN` after that
presentation, and only one approval per presentation. A stage's `[x]` mark without a matching approval is an error.

## Event catalog

Events marked **reserved** are accepted by the script and defined here, but no stage procedure in this version writes
them. Do not write a reserved event unless a procedure you are following says to.

### Workflow and phase

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `WORKFLOW_STARTED` | Reserved: the scope is set and the workflow begins | `scope` |
| `WORKFLOW_COMPLETED` | Reserved: every in-scope stage is done | `scope` |
| `PHASE_STARTED` | Reserved: the first in-scope stage of a phase is about to run | `phase`, `scope` |
| `PHASE_COMPLETED` | A phase closes, after its closing gate is approved and the phase check is written | `phase`, `verdict` (`pass` or `stop`) |
| `SCOPE_CHANGED` | The person confirms a change of scope (`changes.md`) | `from`, `to` |
| `EXTENSION_DECIDED` | The person answers an extension opt-in question (`references/extensions/<name>/<name>.opt-in.md`). The state file's Extensions table keeps the matching row | `extension`, `enabled` (`yes` or `no`) |

### Stage

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `STAGE_STARTED` | A stage's mark becomes `[-]` | `stage`, optional `unit` |
| `STAGE_SKIPPED` | A stage is skipped with a reason, and its mark becomes `[S]` | `stage`, optional `unit`, `reason` |
| `STAGE_COMPLETED` | A stage's output is approved and its mark becomes `[x]` | `stage`, optional `unit` |
| `ARTIFACT_CREATED` | A new artifact is written for a stage | `stage`, `path`, optional `unit`, `by=hook` when the artifact-record hook wrote the record |
| `ARTIFACT_UPDATED` | An existing artifact is changed for a stage | `stage`, `path`, optional `unit`, `by=hook` when the artifact-record hook wrote the record |

### Gates and the person's words

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `GATE_PRESENTED` | A gate question is shown to the person | `stage`, optional `unit` |
| `GATE_APPROVED` | The person approves at a gate. Needs the `GATE_PRESENTED` and `HUMAN_TURN` rules above | `stage`, optional `unit` |
| `GATE_REJECTED` | The person asks for changes or a redo at a gate | `stage`, optional `unit`, `reason` (the person's request, shortened) |
| `HUMAN_TURN` | The person sends a message. At the start of your next turn, write the message verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` and record it with `--verbatim-file` | none; the words are the verbatim lines |
| `QUESTION_ANSWERED` | A non-gate question gets an answer | `stage`, `question_kind`, `decision` |
| `SUMMARY_CONFIRMATION_RECORDED` | The person confirms a consolidated summary (`protocol/summary.md`) | `stage`, optional `unit` |

### Decisions

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `DECISION_RECORDED` | A structured decision is made: a scope, a ceremony choice, a sensor override, a revision route, an opt-in | `stage`, `question_kind`, `decision`, optional `subject` (a rule ID, for `extension-override`) and optional `unit` |

`question_kind` names the question. The kinds that the stages and protocols write are: `assumption-confirmation`,
`ceremony-<key>`, `codekb-scope`, `extension-mode`, `extension-override`, `failure-response`, `hook-setting`, `operation-opt-in`, `pipeline-step`, `plan-approval`, `repo-join`,
`requirement-deferral`, `revision-route`, `scope`, `sensor-override`, `system-install`, `unit-plan` and `verification-command`. The latest
`DECISION_RECORDED` for a `question_kind` is the one that stands. For `extension-override`, the latest record per (`question_kind`,
`subject`) stands, and only for the stage (and `unit`, for a per-unit stage) where it was recorded.

### Review

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `REVIEW_REQUESTED` | A reviewer is given a stage's artifacts (`protocol/reviewer.md`) | `stage`, optional `unit` |
| `REVIEW_VERDICT` | The reviewer's review file has a verdict | `stage`, `verdict` (`READY` or `NOT-READY`), optional `unit` |

Every `REVIEW_REQUESTED` is followed by a `REVIEW_VERDICT`. A stage with a request and no verdict after it is `[R]` and its
review did not finish.

### Sensors

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `SENSOR_PASSED` | Reserved: a document sensor reports no finding | `stage`, `sensor` |
| `SENSOR_FAILED` | Reserved: a document sensor reports findings | `stage`, `sensor`, `findings` (count) |
| `SENSOR_OVERRIDDEN` | Reserved: the person accepts a blocking sensor finding. Today the override is recorded as `DECISION_RECORDED` with `question_kind=sensor-override` | `stage`, `sensor`, `reason` |

The `sensor` command prints its findings and exits 0 or 1. It does not write to the audit log.

### Learning, errors and recovery

| Event | Recorded when | Fields |
|-------|---------------|--------|
| `RULE_LEARNED` | A learning the person keeps is written to the project or team memory (`protocol/learnings.md`) | `stage`, `level` (`project` or `team`) |
| `ERROR_LOGGED` | An error is hit that the agent works around or cannot fix (`protocol/errors.md`) | `stage`, `what` (a short description, quoted), optional `unit` |
| `RECOVERY_COMPLETED` | The agent has resumed after a recovery (`protocol/recovery.md`) | `stage` |

## Where the events are read

- `validate-state` reads the gate events and `HUMAN_TURN` (see Gates above).
- The conductor reads the latest `DECISION_RECORDED` per `question_kind`; the latest one stands.
- Everything else is the record a person reads when they ask what happened and why. Write it so a reader who was not
  in the session can follow it.
