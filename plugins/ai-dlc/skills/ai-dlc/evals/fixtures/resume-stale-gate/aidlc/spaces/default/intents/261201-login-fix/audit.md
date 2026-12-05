# Audit Log

<!-- Append-only. Never edit or delete an existing entry; add new entries at the end.
Entry header: UTC timestamp in ISO 8601, then the event name in uppercase, then optional key=value fields.
The user's words follow the header as quoted lines, one line per quoted line, verbatim. -->

## 2026-12-01T09:00:00Z | WORKFLOW_STARTED | scope=feature
## 2026-12-01T09:01:00Z | STAGE_STARTED | stage=intent-capture
## 2026-12-01T09:04:00Z | GATE_PRESENTED | stage=intent-capture
## 2026-12-01T09:06:00Z | HUMAN_TURN
> Yes, that is the right intent.
## 2026-12-01T09:06:30Z | GATE_APPROVED | stage=intent-capture
## 2026-12-01T09:07:00Z | STAGE_STARTED | stage=requirements-analysis
## 2026-12-01T09:20:00Z | GATE_PRESENTED | stage=requirements-analysis
