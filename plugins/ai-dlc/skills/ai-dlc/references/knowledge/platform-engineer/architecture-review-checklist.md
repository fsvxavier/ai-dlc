# Architecture Review Checklist

A structured way to review an architecture against six areas: reliability, security, performance, cost, operability and
sustainability (as efficiency). Use it in architecture reviews, before a production launch, and periodically for live
systems. It works on any platform.

## The six areas

| Area | Focus | Key measure |
|------|-------|-------------|
| Reliability | Recover from failure and meet demand | Availability |
| Security | Protect data, systems and assets | Number of open findings |
| Performance | Use resources well | Latency percentiles |
| Cost | Avoid waste | Cost per transaction or per user |
| Operability | Run and observe the system well | Mean time to recovery |
| Sustainability as efficiency | Reduce environmental impact by using fewer resources | Resources per unit of work |

## Reliability
Questions: how are quotas and limits managed; how does the system adapt to demand; how are failures prevented by design; how is reliability tested?
Practices: at least two independent failure zones for every critical component; automatic scale-out and scale-in with sensible cooldowns; bulkheads, circuit breakers and timeouts on every remote call; automated backups with tested restores and stated recovery objectives; failure injection (instance loss, zone loss, added latency).
Anti-patterns: single-zone production; no health checks on balancer targets; backups never restored; hard dependencies with no fallback.

## Security
Questions: how are identities and permissions managed; how are security events detected and investigated; how are the network, compute and data protected?
Practices: short-lived roles and tokens, never long-lived keys; multi-factor sign-in; least privilege. Audit logging, threat detection and configuration checks turned on. Encryption at rest and in transit (TLS 1.2 or later). Private subnets for databases and compute; access rules as firewalls; private network paths to managed services. Containment playbooks prepared before an incident.
Anti-patterns: wildcard permissions; secrets in code or environment files; public storage or rules open to the whole internet; unencrypted databases or queues.

## Performance
Questions: is the architecture the best fit; are compute, storage and database choices matched to the workload; is performance monitored?
Practices: right-size from measurement, not guesswork; cache static content at the edge and application data close to the service; match the database to the access pattern (relational for joins, key-value for lookups, search index for full text); move slow work off the request path; load-test at two to three times expected peak.
Anti-patterns: a relational database for simple key lookups; instances at five percent utilisation; synchronous work nobody waits for; no baseline to detect degradation.

## Cost
Questions: how is spend understood and governed; how is demand managed; how is the cost of a new service judged before adoption?
Practices: cost reporting, budgets and allocation tags; monthly rightsizing; the right pricing model for each workload; storage lifecycle rules; removal of waste. See `cost-optimization-patterns.md`.
Anti-patterns: no tags; development environments running around the clock; on-demand prices for steady load; unused addresses, idle balancers and orphaned snapshots.

## Operability
Questions: how are priorities set; how is the system's state visible; how are defects reduced and fixed quickly; how do operations evolve?
Practices: all infrastructure defined as code under version control; structured logs, distributed traces and custom metrics; runbooks for common tasks and incidents; automated deployment with tests, canaries and automatic rollback; failure drills that simulate outages.
Anti-patterns: manual changes in the console; logging only errors; no runbooks; deploying on a Friday afternoon without monitoring.

## Sustainability as efficiency
Questions: which regions reduce carbon impact; how is the resource footprint kept small?
Practices: energy-efficient processor architectures (better performance per unit of energy); scale to demand and schedule non-production shutdowns; shared managed services that spread capacity across customers; delete data that is not needed, use the right storage tier, compress.

## Review process
1. Set the scope: one application or service.
2. Walk through each area's questions with the team.
3. Record high-risk issues and improvements.
4. Rank the fixes by risk and effort.
5. Give each action an owner and a date.
6. Review again after the fixes to confirm they are closed.

Hold a review before any production launch (required), each quarter for critical systems, after a significant architecture change, and when performance or cost problems appear.
