# NFR Validation Methods

How to check performance, scalability and reliability requirements with evidence.

## Load-testing tools
Pick a tool the team can maintain. Script-based tools suit API testing; programmable tools suit complex user behaviour; declarative tools suit quick setups; a cloud-hosted load generator suits load from outside your network. Whatever the tool, write the scenario as code and keep it in the repository.

## Method
1. Identify the critical user journeys and their expected traffic.
2. Write realistic scripts: think times, varied data, varied payloads.
3. Establish a baseline on the current production or staging system.
4. Run against an environment that matches production in size, data volume and topology.
5. Compare the results with the NFR targets and find the bottleneck.

## Test patterns
- **Ramp-up**: raise the virtual users from zero to target over five to fifteen minutes. Finds the breaking point.
- **Steady state**: hold the expected peak for 30 to 60 minutes. Finds leaks and pool exhaustion.
- **Spike**: three to five times normal load for two to five minutes. Tests scaling triggers, queue handling, breakers and degradation.
- **Soak**: 60 to 80 percent of peak for four to 24 hours. Finds slow leaks, file-handle exhaustion and log-rotation faults.

## Percentiles and throughput
- p50 is the typical experience. p95 is the usual SLO metric. p99 shows inconsistency (pauses, cold starts, noisy neighbours). p99.9 matters for high-volume services.
- Always report percentiles, never only averages. An average of 50 ms can hide a p99 of five seconds.
- Measure throughput with latency: requests per second for APIs, messages per second for queues, transactions per second for databases, records per second and total duration for batches.
- Find the throughput ceiling: the rate at which latency starts to break the threshold.

## Capacity planning
1. Take current peak traffic from production metrics.
2. Apply a growth multiplier, typically two to three times for a twelve-month horizon.
3. Load-test at the projected peak.
4. Find the scaling limit: database connections, function concurrency, network egress.
5. Record the cost at projected peak for budget approval.

## Auto-scaling validation
- Scale-out fires fast enough: under about two minutes for virtual machines, under about 30 seconds for functions.
- Scale-in does not drop requests: connections drain and shutdown is graceful.
- The policy uses the right metric: request count or queue depth, not only CPU.
- Minimum and maximum limits hold, so cost cannot run away.
- Run a scaling event inside a spike test and measure the latency during scale-out.

## NFR target-versus-actual matrix

| NFR | Target | Actual | Status | Test date | Notes |
|-----|--------|--------|--------|-----------|-------|
| API latency p95 | under 200 ms | 145 ms | PASS | 2024-01-15 | at 500 requests per second |
| API latency p99 | under 500 ms | 620 ms | FAIL | 2024-01-15 | database pool saturated |
| Throughput | above 1000 requests per second | 1250 | PASS | 2024-01-15 | |
| Availability | 99.95 percent | none | PENDING | none | needs 30 days of measurement |

Review the matrix at every milestone. A failing NFR is a risk to clear before release.

## Failure testing
- Simulate a zone failure, a dependency timeout and a database failover. Measure the recovery time.
- Check that the SLA holds in degraded mode.
- Test breakers, retries and fallbacks under dependency failure.
- Document the gap between internal objectives (tighter) and external commitments (looser).
