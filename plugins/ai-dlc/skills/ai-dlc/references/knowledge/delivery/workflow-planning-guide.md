# Delivery Planning Guide

Guidance for the delivery planning stage: how to split the work into streams or units, order them, judge the risk and say what done looks like.

## Grouping work into streams

Group by what makes the work hang together:
- **Domain area**: requirements that share entities and business rules.
- **User persona**: requirements that serve the same kind of user.
- **Dependency chain**: requirements where one enables the next.
- **Risk profile**: isolate high-risk work so it gets focused attention.
- **Delivery boundary**: work that can be delivered and tested on its own.

Size the plan to the project:
- **Simple** (one or two streams): a single feature, a bug fix, a focused refactor.
- **Standard** (two to four streams): several features with some cross-cutting concerns.
- **Complex** (four to six streams): distributed change, several integration points, significant architectural work.

## Ordering

1. **Foundation first**: shared infrastructure and services before the features that need them.
2. **High risk early**: resolve the uncertainty before building work that depends on it.
3. **Value as you go**: arrange so a partial delivery still gives a user something.
4. **Isolated testing**: each stream should be testable on its own where possible.
5. **Critical path**: find the longest dependency chain and unblock it first.

Dependency analysis gives the order mechanically: a topological sort of the unit graph. That is geometry: it shows what can follow what. Choosing which unit to build first is a judgement about value and risk. Make that judgement explicitly, and record why you deviated from the pure topological order.

## Bolts and batches

A Bolt is one pass over a piece of the work that ends in something that runs. Each Bolt has one or more units, a definition of done, a confidence hypothesis and an owner. A Batch is a group of Bolts that can be built at the same time. A Bolt is not a sprint.

Heuristics for Bolt order:
- **Walking skeleton first**: the first slice is a thin end-to-end path that proves the architecture works.
- **Cost of delay over duration**: order by (value + time criticality + risk reduction) divided by size.
- **Risk first**: build the most uncertain slices first, so decisions are made before dependent work commits.
- **Value first**: when risk is low and value delivery is the main constraint, ship in value order.

Record the chosen heuristic and any deviation in the risk and sequencing rationale.

## What the plan contains
The delivery-planning stage writes these outputs. Each one needs the content listed:
1. **Bolt plan**: the Bolt sequence with the critical path marked, what each Bolt delivers, its definition of done, its confidence hypothesis, and the verification command that proves it runs.
2. **Team allocation**: who owns each Bolt, with the review expertise each needs. Use the team-shape guidance in `team-topologies.md`.
3. **Risk and sequencing rationale**: the risk register (risk, likelihood, impact, mitigation), the heuristic used for Bolt order, and every deviation from the dependency order, with its reason.
4. **External dependency map**: what the plan relies on outside the team, and when each dependency is needed.

Include these when they apply:
- **Transformation scope** for brownfield work with significant refactoring.
- **Package change sequence** for multi-unit work with ordering constraints.
- **Multi-module coordination** for brownfield work that touches several packages.

Success criteria are measurable outcomes that show the intent is done. Write them into the bolt plan.

## Risk levels

| Level | Meaning | Examples of indicators |
|-------|---------|------------------------|
| Low | Well understood, few dependencies | Standard patterns, known technology, isolated change |
| Medium | Some unknowns, moderate dependencies | A new library, moderate cross-component impact |
| High | Significant unknowns, complex dependencies | New technology, data migration, several integration points |
| Critical | Architectural or breaking change | Fundamental pattern change, schema overhaul, API contract change |

For each risk record: the risk (what could go wrong), likelihood (low, medium, high), impact (low, medium, high, critical), and mitigation (a specific action that lowers likelihood or impact).

## Single unit or several

Use a single unit when there are fewer than five stories, they share the same components, there is no independent deploy or test boundary, or the change is a simple addition or fix.

Use several units when there are five or more stories across different domains, groups of features can be delivered and tested separately, the groups carry different risk (ship the low-risk ones first), or cross-cutting concerns such as authentication or logging must come before the features that depend on them.

## Depth calibration

- **Simple**: a single page or endpoint, no external integrations, one user role, straightforward create-read-update-delete, an internal tool or prototype.
- **Standard**: several pages or endpoints, one to three external integrations, two to four roles with different permissions, business logic beyond create-read-update-delete, moderate traffic.
- **Complex**: a distributed or multi-service system, four or more integrations or real-time flows, a complex authorisation model (role-based, attribute-based, multi-tenant), domain algorithms or state machines, high availability, data migration or regulatory obligations.

Let the depth follow the indicators. Do not inflate a simple project to look thorough.

## Anti-patterns
- A plan with no critical path or no risk register.
- Streams split by team convenience rather than by dependency.
- Success criteria that cannot be checked ("the system is robust").
- A sequence that ships the riskiest integration last.
