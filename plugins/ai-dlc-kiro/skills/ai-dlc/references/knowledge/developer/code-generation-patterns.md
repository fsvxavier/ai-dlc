# Code Generation Patterns

Standards for generated code. It should be production-worthy, not prototype quality, whatever the language.

## Clean code

Naming:
- Variables describe what they hold: `customerEmail`, not `str1` or `data`.
- Functions start with a verb and say what they do: `calculateShippingCost()`, not `process()`.
- Booleans use `is`, `has`, `can` or `should`: `isActive`, not `active` or `flag`.
- Constants: SCREAMING_SNAKE_CASE. `MAX_RETRY_COUNT`, not `num`.
- Classes are nouns: `OrderProcessor`, not `ProcessOrders` or `OrderHelper`.

Functions:
- One job. If the name needs "and", split it.
- Zero to three parameters; more means a parameter object.
- No boolean flag that switches behaviour; write two named functions instead.
- Return early on guard clauses.

Files:
- One main concept per file.
- Under about 300 lines. Longer usually means it does too much.
- Group by feature, not by type.

## SOLID, applied

- **Single responsibility**: one reason to change per module. A `UserService` that handles authentication, profile and notifications becomes three services.
- **Open/closed**: extend through an interface and composition. A new payment type is a new strategy, not an edit to the processor.
- **Liskov substitution**: a subtype must honour the base contract. If an override changes the contract, the hierarchy is wrong.
- **Interface segregation**: small interfaces. A client should not depend on methods it does not use.
- **Dependency inversion**: depend on abstractions; receive dependencies through the constructor instead of creating them inside.

## Errors

Prefer an explicit result type for expected failures, so callers must handle them:

```typescript
type Result<T, E> = { ok: true; value: T } | { ok: false; error: E };
```

When using exceptions:
1. Catch specific, recoverable errors first.
2. Let unknown errors propagate; do not catch the base error type broadly.
3. Catch at boundaries: request handlers, event consumers, command-line entry points.
4. Never leave an empty catch block.

Messages say what happened, why, and what to do next. Include identifiers and input context. Never leak internal detail to a user.

## Logging

| Level | Use |
|-------|-----|
| ERROR | Something failed and needs attention, with enough context to diagnose it |
| WARN | Something unexpected happened and was handled |
| INFO | A significant business event (order placed, payment taken), one per operation |
| DEBUG | Diagnostic detail for development. Never sensitive data, at any level |

Rules:
- Log at operation boundaries (start, success, failure), not inside loops.
- Carry a correlation ID across services.
- Never log passwords, tokens, keys, personal data or card numbers.
- Use structured (JSON) records in production, with fields such as level, message, the entity IDs, timestamp and correlation ID.

## Validation at trust boundaries

Validate wherever data enters from outside: API handlers, message consumers, file uploads, command-line parsers, results from external systems.

External input, then validate at the boundary, then convert to a domain type, then domain logic uses typed values.

Check presence, type, range, format and business rules (valid status transitions, referential integrity). After the boundary, internal code does not re-validate. Trust the boundary.

## Organisation

Group by feature:
```
/src
  /orders
    order.ts            # domain model
    order-service.ts    # business logic
    order-repository.ts # data access
    order-handler.ts    # API handler
    order.test.ts
  /customers
    ...
```

Layer folders (all models together, all services together) spread one feature across the tree. Use them only for very small projects. Feature folders keep a change in one place and show candidates for extraction later.

## Generation checklist
- Names are descriptive and consistent.
- Functions are small and single-purpose.
- Errors are explicit, or caught at boundaries.
- Input is validated at every trust boundary.
- Operations log at their boundaries.
- No hard-coded secrets, URLs or configuration.
- Dependencies are injected.
- Tests accompany the code.
- The code is organised by feature.
