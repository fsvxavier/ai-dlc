# Audit Log

<!-- Append-only. Never edit or delete an existing entry; add new entries at the end.
Entry header: UTC timestamp in ISO 8601, then the event name in uppercase, then optional key=value fields.
The user's words follow the header as quoted lines, one line per quoted line, verbatim. -->

## 2026-12-05T10:00:00Z | WORKFLOW_STARTED | scope=feature
## 2026-12-05T10:01:00Z | STAGE_STARTED | stage=intent-capture
## 2026-12-05T10:03:00Z | GATE_PRESENTED | stage=intent-capture
## 2026-12-05T10:05:00Z | HUMAN_TURN
> Ship a small task-tracker API in Python. Use the in-memory option.
## 2026-12-05T10:05:30Z | GATE_APPROVED | stage=intent-capture
## 2026-12-05T10:06:00Z | STAGE_STARTED | stage=requirements-analysis
## 2026-12-05T10:20:00Z | GATE_PRESENTED | stage=requirements-analysis
