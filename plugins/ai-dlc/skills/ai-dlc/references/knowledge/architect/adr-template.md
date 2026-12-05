# Architecture Decision Record template

## When to write one
Write an ADR before implementation when the decision is hard to reverse (data store, API contract, framework), affects several teams or components, has significant cost, performance or security impact, was debated, or reverses an earlier direction.

Do not write one for naming, formatting or other trivially reversible choices already covered by team guidelines.

## Template

```markdown
# ADR-NNN: <short descriptive title>

## Status
Proposed | Accepted | Deprecated | Superseded by ADR-NNN

## Date
YYYY-MM-DD

## Context
The forces at play: the problem, the constraints (budget, timeline, skills, compliance), the quality attributes that matter most, and the existing decisions this touches.

## Decision
One clear sentence in the active voice. "We will use a relational store for the order service."

## Consequences
- Positive: what gets easier, and which risks are reduced.
- Negative: what gets harder or costlier, new risks, what is ruled out.
- Neutral: accepted trade-offs and the follow-up decisions they create.

## Alternatives considered
For each: a description, its advantages, and the specific reason it was rejected.

## References
Design documents, benchmarks, cost estimates, discussions.
```

## Numbering and lifecycle
- Sequential numbers, zero-padded, never reused, even after deprecation. Kebab-case suffix: `ADR-001-use-relational-store-for-orders`.
- Keep an index with status and a one-line summary.
- Proposed: open for review. Accepted: record the date and the approvers. Deprecated: the thing it described is gone; keep it for history. Superseded: link both ways (the old one points to the new, the new one names the old).

## Writing guidance
- Write for a reader who joined after the decision. Explain why, not only what.
- Be honest about the downsides; a record that lists none invites distrust.
- Include numbers when you have them: benchmarks, cost, load tests.
- Keep it to one or two pages. Longer usually means the scope is too broad.
- Create it before the work, as a decision tool, not as after-the-fact documentation.

## Common mistakes
Writing it after the fact; omitting alternatives; leaving out negative consequences; recording implementation detail that does not need a decision; letting statuses go stale.
