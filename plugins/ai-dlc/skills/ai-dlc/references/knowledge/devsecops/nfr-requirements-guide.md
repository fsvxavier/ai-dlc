# NFR Requirements Guide

Non-functional requirements must be measurable. Each one states what is measured, the target, the percentile, the load it must hold under, and how it is measured.

## Performance requirements

Every performance requirement specifies:
- **Metric**: response time, throughput, resource use;
- **Target**: the number;
- **Percentile**: p50, p95 or p99;
- **Load condition**: the concurrency or traffic it must hold under;
- **Measurement**: where and how it is captured.

Typical starting points (adjust to the product):
- interactive web page: first meaningful render under 2 s at p95;
- synchronous API: response under 200 ms at p99, excluding network transit;
- search: results under 500 ms at p95, including ranking;
- batch: a minimum records-per-minute rate, as an average;
- real-time messaging: end-to-end under 100 ms at p99;
- file upload: processing under 5 s per MB at p95.

Anti-requirements, which must be replaced:
- "The system should be fast" (not measurable).
- "All pages load instantly" (no target, no percentile).
- "Handle unlimited users" (no capacity boundary).
A good replacement: "The dashboard loads in under 3 seconds at p95 with 500 concurrent users."

## Scalability

Record a capacity plan: current figures and targets at six and twelve months for concurrent users, data volume, requests per second and storage growth, with the scaling mechanism for each.

Scaling requirement format:
```
Current baseline: <measured capacity>
Target capacity: <required capacity, with date>
Growth model: <linear, exponential, seasonal, step>
Scaling approach: <horizontal, vertical, partitioning, caching>
Cost constraint: <maximum monthly cost at target scale>
Degradation policy: <what degrades first near the limit>
```

Choose the response from the signal:
- sustained high CPU: scale out stateless services; first check for inefficient code;
- memory pressure: a distributed cache, or fix a leak;
- high I/O wait: faster storage, read replicas or sharding; first tune queries and indexes;
- growing queue: more consumers; then tune batch size;
- exhausted connection pool: a larger pool or multiplexing; first find the leak.

## Reliability targets

| Term | Meaning | Example | Set by |
|------|---------|---------|--------|
| SLI | The measured indicator | Successful requests over total requests | Engineering |
| SLO | Internal target for the indicator | 99.95 percent success over 30 days | Engineering and product |
| SLA | External commitment | 99.9 percent with penalties | Business and legal |

The SLO must be stricter than the SLA, to leave an internal buffer.

| Availability | Downtime per year | Downtime per month | Needs |
|--------------|-------------------|--------------------|-------|
| 99 percent | about 3.65 days | about 7.3 hours | Basic monitoring, manual recovery |
| 99.9 percent | about 8.8 hours | about 44 minutes | Automatic restart, health checks, alerts |
| 99.95 percent | about 4.4 hours | about 22 minutes | Redundant zones, automatic failover |
| 99.99 percent | about 53 minutes | about 4.4 minutes | Multi-region active-active, zero-downtime releases |
| 99.999 percent | about 5.3 minutes | about 26 seconds | Full automation and extensive redundancy |

Recovery objectives:
- **RTO** (recovery time objective): the longest acceptable restoration time, set from the business cost of an hour down.
- **RPO** (recovery point objective): the most data that may be lost, set from the cost of recreating it.
- **MTTR** (mean time to recovery): measured in operation; target under the RTO.
- **MTBF** (mean time between failures): measured in operation; it guides where reliability work pays off.

## Observability

Metrics: for each component, business metrics (conversions, revenue, active users), application metrics (request rate, error rate, latency), and infrastructure metrics (saturation, utilisation, errors). Keep fine-grained data for days, coarser data for months and a year.

Logs:
| Level | Use | Retention |
|-------|-----|-----------|
| ERROR | Unrecoverable failure needing attention | 90 days |
| WARN | Recoverable problem, degraded behaviour | 30 days |
| INFO | Significant business events and state changes | 30 days |
| DEBUG | Diagnostic detail | 7 days |

Tracing: distributed traces across every service boundary, with a standard trace-context header. Sample all errors and about 10 percent of normal traffic, adjusted for volume. Keep full traces about seven days and trace metadata about thirty.

Alert template:
```
Alert: <name>
Indicator: <the SLI it protects>
Threshold: <for example, error rate above 1 percent for 5 minutes>
Severity: <page, ticket (next business day) or log>
Runbook: <link>
Notify: <who, and by which channel>
Automatic response: <if any>
```

Observability anti-patterns: alerting on causes instead of symptoms; no correlation ID across services; personal data or credentials in logs; noisy alerts that nobody tunes; dashboards with no owner.

## Security requirements

Each security requirement names its object and its measure. Templates:

Authentication: method, token lifetimes, multi-factor rule (none, optional, required for administrators, required for all), session limits and timeouts, password policy.

Authorisation: model (role-based, attribute-based, access lists), roles and their boundaries, granularity (organisation, team, user, resource), delegation rules, which decisions are logged.

Data protection: classification, encryption at rest (algorithm, key management, rotation), encryption in transit (protocol version, certificates), personal-data handling (masking, pseudonymisation, retention), residency and cross-border transfer rules, backup encryption and restore testing.

Compliance: framework, scope, required controls, audit frequency, evidence to keep.

Security anti-requirements, which must be replaced:
- "The system should be secure" (not measurable).
- "No vulnerabilities" (impossible; define the acceptable risk).
- "Military-grade encryption" (undefined; name the algorithm and key length).
A good replacement: "Every API endpoint requires a signed token. Access tokens expire after 15 minutes; refresh tokens after 7 days and are single use."
