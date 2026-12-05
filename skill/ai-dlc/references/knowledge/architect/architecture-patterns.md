# Architecture Patterns

No style is best everywhere. Each one trades complexity, scalability, team autonomy and operating cost. Pick by the requirements, then record the trade-off.

| Pattern | Best for | Team size | Complexity |
|---------|----------|-----------|------------|
| Modular monolith | Most new products, small to medium teams | 1 to 4 teams | Low to medium |
| Microservices | Large organisations, independent deployment | 5 or more teams | High |
| Serverless | Event-driven work, variable traffic | Any | Medium |
| Event-driven | Asynchronous flows, loose coupling, audit trails | 2 or more teams | Medium to high |
| CQRS | Read-heavy with complex queries, separate scaling | 2 or more teams | High |
| Hexagonal (ports and adapters) | Testability, swappable infrastructure, long-lived systems | Any | Medium |

## Modular monolith
- One deployable unit; modules talk through explicit interfaces, never through each other's tables.
- Each module owns its data (its own schema or table prefix). Module dependencies are acyclic and declared.
- Extract a module into a service only after its boundary has proven itself.
- Trade-off: simple to deploy, debug and test; scaling is all-or-nothing; one technology stack.

## Microservices
- Each service owns its data store. Services talk through APIs or events, never by reading another's database.
- Every remote call can fail: design timeouts, retries and fallbacks. Change APIs backward-compatibly.
- Trade-off: independent deploy, scale and technology; costs distributed failure modes, consistency work, per-service pipelines and hard integration tests.

## Serverless
- Keep functions stateless; keep state in external stores.
- Assume events can arrive more than once: make handlers idempotent.
- Watch cold-start latency on synchronous paths, and set concurrency limits to protect downstream systems.
- Trade-off: no server management and pay-per-use; cold starts, runtime and time limits, lock-in to one provider's runtime, and hard-to-follow call chains.

## Event-driven
- Patterns: event notification (signal only; consumer fetches details), event-carried state transfer (event holds the data the consumer needs), event sourcing (the event log is the source of truth).
- Trade-off: loose coupling and a natural audit trail; eventual consistency, ordering and deduplication work, and harder debugging (needs distributed tracing).

## CQRS
- Commands validate business rules and write the write model. Events update read models.
- Read models are disposable and can be rebuilt from the event stream.
- Use only when the read and write shapes genuinely diverge. It is overkill for simple CRUD.

## Hexagonal (ports and adapters)
- The domain sits at the centre and depends on nothing external. The domain defines ports (interfaces); adapters implement them and translate formats.
- Tests run against in-memory adapters: no database or network needed.
- Use it inside the domain layer whatever the outer style.

## Migration paths
- Monolith to modular monolith: find module boundaries, enforce interface contracts, separate the data.
- Modular monolith to microservices: extract one module at a time (strangler fig), starting with the least coupled.
- Monolith to event-driven pieces: move background jobs and file processing out first.
- Microservices back to a modular monolith: valid when services are too small or the operating cost exceeds the benefit.

## Decision order
1. Start with a modular monolith unless there is proof otherwise.
2. Extract services only for team autonomy or independent scaling.
3. Use functions for event-driven work and glue, not for core request-response APIs.
4. Add CQRS only where read and write models really diverge.
5. Use hexagonal structure in the domain layer regardless.
