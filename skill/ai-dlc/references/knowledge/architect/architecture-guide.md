# Architecture Guide

## Choosing an architectural style

| Style | Use when | Avoid when |
|-------|----------|------------|
| Modular monolith | One team or a few teams, shared data store, fewer than about ten bounded contexts | Modules need independent scaling or independent release cycles |
| Microservices | Several teams, independent deploy cycles, real polyglot needs, mature operations | Small team, simple domain, early-stage product |
| Event-driven | Asynchronous workflows, audit trails, temporal decoupling | Strong consistency is required everywhere |
| Serverless / functions | Sporadic or bursty traffic, event-triggered work, prototypes | Long-running work, steady high throughput, latency-critical synchronous paths |
| Layered (N-tier) | CRUD-dominant applications with a well-understood domain | Complex domain logic or high-performance paths |

Default: start with a modular monolith unless there is a proven reason not to. Record the reason when you choose anything else.

## Component boundaries

A boundary is right when:
- the component has one nameable responsibility;
- it owns its data, with no shared mutable state across boundaries;
- changes to its internals do not ripple outward;
- it can be tested alone with stubs for its dependencies;
- its public interface is the only coupling point.

Red flags:
- two components that always deploy together (they are one component);
- circular dependencies;
- a pass-through proxy with no logic of its own;
- one table written by several components.

## Pattern decisions

For each pattern, answer four questions: Does it solve a problem we have (not one we might have)? Is the indirection worth it? Can the team maintain it without the architect present? Does it make testing easier or harder?

Common uses:
- **Repository**: data access hidden behind an interface, when the persistence technology may change.
- **CQRS**: separate read and write models, only when read and write shapes diverge a lot.
- **Saga with a central coordinator**: coordinating a workflow across services, instead of a distributed transaction.
- **Strategy**: behaviour that varies by configuration or tenant.
- **Port and adapter**: always isolate third-party integrations behind a port the domain defines.

## Architecture decision records

Write an ADR before implementation for any decision that is hard to reverse, spans teams, carries significant cost, performance or security impact, was debated, or changes an earlier direction. Do not write ADRs for routine or trivially reversible choices. The template is in `adr-template.md`.

## Infrastructure alignment

Check the topology against the workload:
- stateless services scale out behind a balancer;
- stateful services need affinity, a distributed cache or dedicated instances;
- background workers are queue-driven, idempotent, with a dead-letter path;
- scheduled jobs must tolerate overlapping runs;
- edge or latency-sensitive functions have limited runtime and no persistent connections.

## Reverse-engineering synthesis

When a developer hands over a code scan of an existing system:
1. Name the dominant style, or state that there is none.
2. Map the components to bounded contexts.
3. Trace the data path from request entry to persistence.
4. Flag coupling hotspots (high fan-in or fan-out modules).
5. Find missing boundaries: large classes that do everything, shared global state.
6. Compare test coverage with architectural risk.
7. List observed patterns against intended patterns.
8. Produce a component inventory rated healthy, at risk or degraded.

## Anti-patterns

- Distributed system chosen for a team of three.
- A shared database used as the integration layer.
- Abstractions built for a reuse that has not appeared.
- Diagrams with no recorded decision behind them.
