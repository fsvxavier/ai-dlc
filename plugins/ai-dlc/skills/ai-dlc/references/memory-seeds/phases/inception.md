# Inception Phase Guardrails

These rules apply to every stage whose `phase: inception` declares this phase layer. They sit between the org layer and
the stage files. Precedence, least to most specific: org, team, project, phase; the most specific non-empty layer wins per topic,
and the org Mandated and Forbidden rules always apply.

## Requirements Quality

- Every requirement is testable, with a clear pass or fail criterion.
- Words such as "fast", "easy" or "user-friendly" need a measurable threshold beside them.
- Surface a contradiction between requirements and resolve it before the gate. Never carry it forward.

## Architecture Standards

- An architecture decision records its trade-offs and at least two alternatives.
- Each decision record has four parts: context, decision, consequences and the alternatives rejected.
- Every major architecture decision addresses its security and compliance implications.

## User Stories

- Acceptance criteria follow the Given, When, Then form.
- Each story names the actor, the action and the value it gives.
- A story can be tested on its own; avoid stories that only make sense in sequence.

## Traceability

- Do not add a requirement in inception without recording where it came from.
- Every requirement cites its source, and every story cites the requirement it serves.

## Corrections
