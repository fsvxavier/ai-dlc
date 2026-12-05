# NFR Performance and Scalability Guide

This is the operations view of the performance and scalability requirements. The full NFR requirements guide is in the devsecops knowledge folder (`../devsecops/nfr-requirements-guide.md`). Use this file for infrastructure-side contributions during NFR requirements and NFR design.

## Defining a performance requirement
Each one states the metric, the target, the percentile (p50, p95 or p99), the load it must hold under, and where it is measured.

Typical targets:
- interactive page: under 2 s at p95;
- synchronous API: under 200 ms at p99, excluding network transit;
- search: under 500 ms at p95, including ranking;
- batch: a minimum records-per-minute rate, as an average;
- real-time messaging: under 100 ms end to end at p99;
- file upload: under 5 s per MB at p95, for processing after upload.

Replace vague wording with a number: "fast" becomes "under 3 seconds at p95 with 500 concurrent users".

## Capacity plan
For concurrent users, data volume, requests per second and storage growth, record the current value, the six-month and twelve-month targets, and the scaling mechanism for each.

Requirement format:
```
Current baseline: <measured capacity>
Target capacity: <required capacity, with date>
Growth model: <linear, exponential, seasonal, step>
Scaling approach: <horizontal, vertical, partitioning, caching>
Cost constraint: <maximum monthly cost at target scale>
Degradation policy: <what degrades first near the limit>
```

## Choosing the response to a signal

| Signal | Scale up | Scale out | Optimise first |
|--------|----------|-----------|----------------|
| CPU sustained above 70 percent | Single-instance workloads | Stateless services | Inefficient algorithms |
| Memory pressure | In-memory processing | Distributed cache | Leaks |
| I/O wait above 30 percent | Faster storage | Read replicas, sharding | Queries and indexes |
| Growing queue | Faster consumers | More consumers | Batch size |
| Exhausted connection pool | Larger pool | Connection multiplexing | Connection leaks |

## Scaling validation
- Scale-out triggers must fire quickly enough: under about two minutes for virtual machines, under about 30 seconds for functions.
- Scale-in must not fail requests: drain connections and shut down gracefully.
- Scaling must use the right metric. CPU alone is often not enough; add request count or queue depth.
- Cap the minimum and maximum capacity to prevent runaway cost.
- Run a scaling event during a spike test and measure the latency during scale-out.

## Anti-patterns
- Scaling a stateful component with stateless rules.
- A capacity plan with no load test at the projected peak.
- A cost estimate that is missing for the projected peak.
