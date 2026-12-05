# Requirements Guide

## Requirement types

### Functional requirements (FR)
What the system must do. Write: "The system shall [verb] [object] [condition]."
- user-facing behaviour: inputs, outputs, interactions;
- business rules: calculations, validations, state transitions;
- data: entities, relationships, lifecycle;
- integrations: external systems, interfaces, data feeds.

### Non-functional requirements (NFR)
How the system must perform. Every one must be measurable.
- **Performance**: response time under a number of milliseconds for a percentage of requests, under a stated concurrency.
- **Availability**: a percentage over a rolling 30-day window.
- **Scalability**: a stated range of concurrent users with resources scaling in proportion.
- **Security**: authentication method, authorisation model, encryption at rest and in transit.
- **Usability**: accessibility level, maximum steps to complete the core workflow.
- **Maintainability**: a coverage target, a deployment frequency.

### Constraints
Non-negotiable limits from outside: a mandated technology, a regulatory regime, budget or time limits, compatibility with existing systems.

### Assumptions
Conditions believed true but not yet validated. Record each one explicitly, name an owner who will validate it, and track its status: unvalidated, confirmed or invalidated.

## Elicitation, in order of preference
1. **Document analysis**: existing documents, readme files, wikis, interface specifications, database schemas.
2. **Structured questions**: targeted questions from the completeness checklist below.
3. **Scenario walkthrough**: follow the key user journeys step by step.
4. **Constraint identification**: ask "what must not happen?" and "what are the limits?"
5. **Edge-case probing**: for each requirement, ask "what happens when [unusual condition]?" At standard and comprehensive depth, sweep each component with the corner checklist (`corner-checklist.md`).

## Acceptance criteria
Use Given, When, Then:
```
Given [precondition or initial state]
When [action or trigger]
Then [expected outcome]
And [further outcomes, if any]
```
Each requirement needs at least one happy-path scenario, at least one error or edge-case scenario, and boundary values for every numeric constraint.

## Completeness checklist
Confirm coverage of:
- authentication and authorisation;
- input validation and sanitisation;
- error handling and user-facing messages;
- persistence and retrieval (create, read, update, delete for each entity);
- search and filtering;
- pagination for lists;
- audit logging for sensitive operations;
- notifications and alerts;
- data export and import;
- concurrent access and conflict resolution;
- session management and timeouts;
- offline or degraded behaviour, where it applies;
- localisation, where it applies;
- accessibility;
- data retention and deletion.

## Traceability matrix
One row per requirement, with its priority, status, and the design, unit and test that cover it:

| Req ID | Description | Priority | Status | Design ref | Unit ref | Test ref |
|--------|-------------|----------|--------|------------|----------|----------|
| FR1 | <summary> | Must | Approved | <design element> | <unit> | <test case> |

Every cell is filled. An empty cell marks a gap: no design yet (design ref), no unit assigned (unit ref), or no test planned (test ref).
