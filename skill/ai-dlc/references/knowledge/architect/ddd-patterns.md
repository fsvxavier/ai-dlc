# Domain-Driven Design Patterns

DDD makes the code mirror how the business thinks. Use it where the domain is complex; a simple CRUD area does not need it.

## Strategic design

### Bounded contexts
A bounded context is the boundary inside which one domain model holds. The same word can mean different things in different contexts: "Customer" in sales (leads, deals), in support (tickets, service levels) and in billing (invoices, credit limit) are three models.

Rules:
- each context owns its data and logic; no database is shared between contexts;
- contexts talk through defined interfaces (APIs or events);
- each context may use its own stack and release cycle.

### Context mapping

| Pattern | Relationship | Use when |
|---------|--------------|----------|
| Shared kernel | Two teams share a small common model | Teams are closely aligned and coordinate changes |
| Customer-supplier | Upstream supplies, downstream consumes | Clear provider and consumer |
| Conformist | Downstream adopts upstream's model as is | Upstream has no reason to adapt |
| Anti-corruption layer | Downstream translates upstream's model | Integrating legacy or external systems |
| Open host service | Upstream publishes a stable protocol | Many consumers need the same capability |
| Published language | Shared interchange format with a schema | Cross-context contracts must stay stable |
| Separate ways | No integration | Integration costs more than it returns |

An anti-corruption layer keeps the domain model clean: your model talks to the layer, the layer talks to the external model. When the external system changes, only the layer changes.

## Tactical design

### Entities
Defined by identity, not attributes. Two customers with the same name are different if their IDs differ. Mutable over time.

### Value objects
Defined by attributes. Immutable: change means creating a new instance. Equality is structural. Examples: email address, money, date range, postal address. Prefer a value object to a bare primitive (an email is not just a string).

### Aggregates
A cluster treated as one unit for changes.
- One aggregate root; it is the only entity outside code may reference.
- All changes go through the root, which enforces invariants.
- A transaction does not span aggregates. Refer to other aggregates by ID.
- Keep aggregates small; large ones cause contention.

Example: an order root holding order lines (entities reachable only through the order), a shipping address and a status (value objects). Callers use `order.addItem(product, quantity)`, never change a line directly.

### Domain events
Past-tense facts: `OrderPlaced`, `PaymentReceived`. Each carries an ID, a timestamp, the aggregate ID and the payload as it was at the time. Events are the main integration mechanism between contexts. Publishers do not know their subscribers.

### Repositories
- One repository per aggregate root, not per table or entity.
- The interface lives in the domain layer; the implementation lives in infrastructure.
- Return whole aggregates. Complex queries belong in read models, not in the repository.

## Event storming
A workshop to find events, commands and aggregates.
1. Gather domain experts and developers with plenty of sticky notes.
2. Brainstorm domain events (past tense).
3. For each event, find the command that triggered it (imperative).
4. Identify the actor behind each command.
5. Group events by the aggregate they affect.
6. Draw context boundaries around related clusters.
7. Add policies: "when OrderPlaced, reserve inventory".

The output shows the core processes, the natural context boundaries, the integration points and the hot spots of contention or confusion.

## Heuristics
- Two concepts that change for different reasons belong in different contexts.
- If you need a transaction across two aggregates, reconsider the boundary.
- Start with larger aggregates and split them when contention appears.
- Use the same terms in code, documents and talk with domain experts (ubiquitous language).

## Anti-patterns
- One shared "core" model used by every context.
- Anaemic entities with all logic in services, while invariants go unchecked.
- Aggregates referencing each other by object instead of ID.
