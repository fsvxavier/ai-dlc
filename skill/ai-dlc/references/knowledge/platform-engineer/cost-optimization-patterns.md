# Cost Optimisation Patterns

Practical ways to reduce infrastructure cost without losing reliability or performance. Cost work is continuous: review it every month.

## Compute: right-sizing
1. Turn on the provider's sizing recommendations, where it offers them.
2. Review them after about two weeks of data.
3. Find over-provisioned instances (average CPU below about 20 percent, memory below about 30 percent).
4. Resize in non-production first, then production inside a maintenance window.

Findings to expect: most teams over-provision by 30 to 50 percent at first deployment. Newer, energy-efficient processor architectures often give a better price per unit of work than older ones; test before switching. Burstable capacity suits variable load.

Actions:
- review utilisation monthly;
- alarm on sustained low utilisation (under about 10 percent CPU for seven days);
- stop non-production instances outside working hours and start them again in the morning.

## Pricing models

| Model | Commitment | Use for | Watch for |
|-------|------------|---------|-----------|
| On-demand | None | Unpredictable work, new applications, spikes | Highest unit price |
| Committed-spend discount | One or three years, a fixed spend or a fixed instance family | Steady baseline load | Locked in; less flexible if the workload moves |
| Interruptible capacity (spot or preemptible) | None; can be reclaimed with short notice | Batch jobs, CI workers, stateless workers behind a scaler | Never for databases or single instances |

Discounts differ by provider and by term. Read the provider's price list before you commit. Commit to the baseline; keep on-demand for peaks. Spread interruptible capacity across several types and zones.

## Storage: lifecycle rules
Move data down the tiers as it cools:
- active: standard storage;
- after about 30 days without access: a lower-cost tier for unpredictable access;
- after about 90 days, known rare access: an infrequent-access tier;
- after about 180 days: archive with fast retrieval;
- after about a year: deep archive, with hours of retrieval time.

Rules:
- study the access pattern before you write the rules;
- remove incomplete uploads after seven days;
- compress before upload;
- keep logs only for their compliance retention period, then delete them.

## Databases
Choose provisioned capacity with automatic scaling for steady production tables; on-demand capacity for new, development or spiky tables. Reserve capacity for the predictable base load. Use expiry to delete old items automatically. Spread keys so that traffic does not concentrate on a few of them: uneven key distribution wastes provisioned capacity on the busy partitions while the rest sit idle.

## Functions
- Cost depends on the memory allocated, the run time and the number of invocations. More memory also brings more CPU, so a larger size can finish sooner and cost less overall. Measure several sizes.
- Use a newer processor architecture where it runs your code: lower cost, often better performance.
- Set a realistic timeout. A function that runs for three seconds does not need fifteen minutes.
- Batch queue messages per invocation.
- Avoid always-warm capacity unless the latency target requires it.
- Filter events at the source so functions run only for relevant events; cache results that are read often.

## Tagging
Every resource carries at least: project, environment (dev, staging or production), team, cost centre, and service. Enforce it at the organisation level, so resources without the tags cannot be created. Activate the tags in the provider's billing reports, or they do not appear in cost reports.

## Cost reviews
Monthly, look at:
1. cost by service: the top five drivers;
2. cost by team tag;
3. the daily trend, for sudden spikes;
4. cost by usage type: data transfer, requests, storage.

Set budget alerts at 50, 80 and 100 percent of the expected spend, with a separate budget for each environment. Turn on anomaly detection for unexpected increases.

Monthly checklist:
- [ ] rightsizing recommendations reviewed;
- [ ] idle resources found and removed (unused public addresses, unattached disks, idle balancers, old snapshots);
- [ ] commitment coverage and utilisation reviewed;
- [ ] storage distribution across tiers reviewed;
- [ ] data-transfer costs reviewed, especially cross-region and outbound;
- [ ] non-production schedules confirmed;
- [ ] function memory settings checked against measured results.

## Anti-patterns
- Paying on-demand prices for a known, steady baseline.
- Non-production environments running around the clock.
- Resources with no owner tag, so nobody is accountable for their cost.
- Expensive always-warm capacity bought to hide a slow start.
