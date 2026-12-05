# SLO, SLI and Error Budget Patterns

Service level objectives, following common site-reliability engineering practice, applied to any platform.

## Terms
- **SLI** (indicator): a measure of one aspect of service, such as "share of requests served under 200 ms".
- **SLO** (objective): the target for an SLI, over a window, such as "99.9 percent of requests under 200 ms over 30 days".
- **SLA** (agreement): a contractual promise with consequences. Set it looser than the SLO, to leave a margin.
- **Error budget**: `1 - SLO`. At 99.9 percent, the budget is about 43 minutes of full outage per 30 days.

## Choosing SLIs
Measure what the user experiences, not internal machinery. Measure as close to the user as you can (at the gateway, not the application). Exclude health checks and synthetic traffic. Define SLIs per critical user journey, not per endpoint.

| SLI type | Definition |
|----------|-----------|
| Availability | Successful requests over total requests |
| Latency | Requests under a threshold over total requests |
| Throughput | Requests processed per minute |
| Error rate | Server errors over total responses |
| Freshness | Share of data updated within the threshold |
| Correctness | Share of responses that pass a check against known truth or invariants |

## Setting a target
1. Measure the current performance for two to four weeks to find a baseline.
2. Set the SLO a little below the observed baseline. If p99 is steady at 150 ms, set 200 ms.
3. Agree the number with stakeholders.
4. Start conservatively and tighten it as reliability improves.

Typical targets: 99.9 percent for customer-facing services, 99.5 percent for internal, 99 percent for batch. Never set 100 percent: it leaves no budget for change. Use a rolling 30-day window, and write down how the SLI is measured.

## Error budget policy

| Budget remaining | State | Action |
|------------------|-------|--------|
| Above 50 percent | Healthy | Normal delivery pace |
| 25 to 50 percent | Caution | More deployment checks; review recent incidents |
| Below 25 percent | At risk | Slow deployments; prioritise reliability |
| Zero | Frozen | Hold feature releases; reliability work only |

The budget gives product and engineering a shared way to talk about risk: "we can ship this change because budget remains".

## Burn-rate alerts
Alert on how fast the budget is being used, not after the target is broken. A burn rate of 1 uses the budget exactly over the window.
- **Fast burn** (SEV1): above 14 times over one hour and over five minutes. Page at once.
- **Medium burn** (SEV2): above 6 times over six hours and over 30 minutes. Alert in working hours.
- **Slow burn** (SEV3): above 3 times over 24 hours and over six hours. Open a ticket.

Use the multi-window, multi-burn-rate method from the SRE workbook.

## Decisions the SLO informs
- **Deploy?** If the budget is healthy, yes. If low, add validation or wait.
- **Invest in reliability or features?** Budget to spare: features. Budget often exhausted: reliability.
- **Adopt a dependency?** Your SLO cannot be better than your least reliable critical dependency.
- **Enough testing?** Test until the deployment's expected cost to the budget is acceptable.

## Toil
Toil is repetitive, manual, automatable operations work that grows with the service. Track it weekly (manual deployments, alert response, configuration changes, scaling by hand). Keep it under about half of an operator's time. Automate the largest items first, and report toil reduction alongside SLO compliance.

## SLO dashboard
Per service: compliance against target with its window; budget remaining, absolute and percentage; burn-rate trend over seven and thirty days; the SLI series (latency percentiles, error rate, availability); incidents that used budget, linked to their reviews.

## Anti-patterns
- An SLO with no measurement method written down.
- A budget that nobody watches.
- Alerts on the SLO breach itself, which arrive after the damage.
