# Functional Design Guide

Guidance for describing business behaviour precisely enough to build and test from.

## Layers of business logic
Split complex logic into layers that can be checked on their own:
1. **Input validation**: format, ranges, required fields.
2. **Business rules**: domain rules, constraints, calculations.
3. **State transitions**: the entity's lifecycle and the changes it allows.
4. **Side effects**: notifications, audit entries, integrations.

## Business rule record
Give each rule an ID of the form `BR<group>.<sequence>`, for example `BR1.1`, which the traceability check reads.
```
Rule ID: BR<group>.<sequence>
Name: <descriptive name>
Trigger: <when it is evaluated>
Condition: <the logical test>
Action: <what happens when the condition holds>
Exception: <what happens when it does not hold, or the input is invalid>
Priority: <order when several rules apply>
Source: <requirement ID or stakeholder>
```

When several rules apply to one operation, record the strategy for each rule group: priority order, first match wins, or all matches accumulate (only if they cannot contradict).

## Entities
Model an entity when it has a persistent identity, distinct lifecycle states, is referenced by several parts of the system, carries business rules, or takes part in relationships.

For each attribute: type, required or not, constraints, default, and notes. Relationships:
- one-to-one: embed or separate, according to how they are read together;
- one-to-many: the parent owns the collection; children refer to the parent by identifier;
- many-to-many: a junction entity with its own attributes (timestamps, status).
Always state what happens to children when the parent is removed, and the referential integrity rules.

## Calculations
For each computed value specify the formula with defined variables, precision and rounding, edge cases (zero division, overflow, missing input), and at least three worked examples with expected output.

## Validation
For each field: type, required, minimum, maximum, pattern, and any custom rule (for example, uniqueness, or not exceeding a balance).

## Authorisation
For each operation: create, read, update or delete an entity; the roles allowed; extra conditions (ownership, status, time window); the response for a denial; and whether attempts are audited.

## Workflows
For each workflow: trigger, preconditions, ordered steps with decision points, the actor for each step (user, system, external service), postconditions on success, the error path for each step, and the timeout behaviour if it stalls.

## State machines
Record each transition as: current state, event, guard condition, next state, and actions. Check it:
- every state is reachable from the start;
- every non-terminal state has at least one way out;
- terminal states have no way out;
- every change is caused by an explicit event, never implicitly;
- every guard is testable, with no subjective judgement.

## Functional design document layout
1. Overview: purpose and scope.
2. Entities: data model, attributes, relationships.
3. Business rules: the full set, with priorities.
4. Workflows: ordered processes with decision points.
5. State machines: lifecycles of stateful entities.
6. Interfaces: inputs and outputs of each operation.
7. Validation: field and cross-field rules.
8. Error catalogue: each error condition with its code and message.
9. Traceability: back to the requirements.

## Anti-patterns
- A rule with no exception path.
- A calculation with no worked example.
- A state machine with an unreachable state.
- A guard condition that needs human judgement to check.
