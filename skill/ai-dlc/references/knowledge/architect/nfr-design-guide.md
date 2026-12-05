# NFR Design Guide

Use this with `nfr-design-patterns.md`. The patterns are the tools; this file says how to choose them.

## Failure-mode checklist
For each component, answer and record:
- What happens when it is unavailable?
- What happens when its response time doubles?
- What happens when throughput exceeds capacity?
- What happens when a dependency returns corrupt data?
- Is there a graceful degradation path?
- What is the blast radius? (one user, one tenant, one region, everything)
- How is recovery done? (automatic, manual, or needs a restart)

## NFR to architecture mapping

| NFR | Architectural implication |
|-----|---------------------------|
| Latency under 100 ms | In-memory cache, edge caching, pooled connections, non-blocking I/O |
| Availability above 99.9 percent | Redundant zones, health checks, automatic restart, circuit breakers |
| Throughput above 10,000 requests per second | Horizontal scale, load balancing, pooling, asynchronous processing |
| Data durability | Replicated storage, point-in-time recovery, write-ahead logging |
| Recovery time under one hour | Standby region or zone, automated failover, rehearsed runbooks |
| Zero-downtime release | Blue-green or canary releases, backward-compatible schema changes, feature flags |

## Scalability choices

| Strategy | Best for | Watch for |
|----------|----------|-----------|
| Stateless services | API servers, web front ends | Keep session state outside the process |
| Sharding | Large data, multi-tenant systems | Shard key: high cardinality, even spread, query locality, immutable |
| Read replicas | Read-to-write ratio above about 10 to 1 | Replication lag; route writes to the primary |
| Queue-based decoupling | Bursty work | Consumers scale on their own |
| CQRS | Different read and write scaling | Eventual consistency |

## SLIs and SLOs
- Availability SLI: successful requests / total requests.
- Latency SLI: requests under a threshold / total requests (for example p99 under 500 ms).
- Correctness SLI: correct responses / total responses.
- SLO: a target over a window, for example "99.9 percent of requests succeed over 30 days".
- Error budget: 1 minus the SLO. A 99.9 percent SLO allows about 43 minutes of full outage per 30 days.
Define SLOs per critical user journey, not per server.

## Reliability review
An NFR design is complete when each NFR has a named mechanism, each dependency has a tier and a degradation rule, each mechanism has a test or a measurable check, and the recovery procedure is written down.
