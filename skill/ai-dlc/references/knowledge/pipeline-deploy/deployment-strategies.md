# Deployment Strategies

Ways to release software with little risk to users and a fast route back.

## Blue-green
Two identical environments: blue is live, green is new. Deploy to green, check it, then switch traffic at the balancer or DNS. Keep blue running as the immediate rollback.
- Advantages: instant rollback; full validation before the switch.
- Drawbacks: double capacity during the window; the database schema must work with both versions.

## Canary
Send a small share of traffic (one to five percent) to the new version. Watch error rate, latency and business measures. Increase the share while healthy; roll back on a breach.
- Advantages: limits the blast radius; real traffic finds problems that tests miss.
- Drawbacks: needs strong monitoring; stateful services need care.
- Most platforms offer staged traffic shifting with automatic rollback on alarms. Use it when available.

## Rolling
Replace instances in batches. Keep enough healthy instances to serve traffic during the replacement. Repeat until all run the new version.
- Advantages: no extra capacity; gradual.
- Drawbacks: mixed versions during the rollout, so the change must be backward compatible; rollback means redeploying the old version.

## A/B testing
Route user segments to different versions on purpose, to compare outcomes. This is an experiment, not a safety mechanism. Keep it separate from canary releases, and use a proper statistical comparison to decide.

## Feature flags
Ship code with features behind flags, and switch them without redeploying.
- Use flags for unfinished work merged to the main branch.
- Categorise them: release flags (temporary), operations flags (kill switches), experiment flags (tests).
- Remove a flag once its rollout is complete; stale flags become debt.
- Never store secrets in flags.

## Rollback
Automatic: alarms on error rate, tail latency and server errors trigger a rollback during the deployment. Configure the rollback criteria before the release, not during it.

Manual: keep the previous artefact tagged and deployable. Write the rollback as a runbook: the steps, their order, and who approves. Rehearse it. A rollback that has never been run is a hope, not a plan.

## Schema changes: expand and contract
The hardest part of a zero-downtime release is the database.
1. **Expand**: add new columns, tables or indexes; do not remove or rename old ones. Deploy code that writes to both shapes.
2. **Migrate**: backfill the new shape from the old.
3. **Contract**: once every running version uses the new shape, remove the old one in a later release.

Never combine a destructive schema change (dropping or renaming a column) with the application change that needs it.

## Zero-downtime checklist
- Health checks configured with sensible thresholds.
- Connection draining enabled, with a deregistration delay of 30 to 120 seconds.
- The application shuts down gracefully: finishes in-flight requests and closes its connections.
- Schema changes are backward compatible.
- Rollback is tested and written down.
- Monitoring and alarms are live before the deployment starts.
- Smoke tests pass in staging.

## Windows and freezes
- Set standard deployment windows, when the team can watch the release (for example, Tuesday to Thursday, mid-morning to mid-afternoon, local time).
- Freeze deployments during high-traffic events and compliance periods.
- Emergency fixes may cross a freeze, but need the incident commander's approval and a review afterwards.
- Enforce windows in the pipeline: refuse deployments outside them unless an explicit override is set.

## Anti-patterns
- A rollback plan no one has rehearsed.
- Canary traffic with no metric that would stop it.
- A release that changes schema and code in one step.
- Flags that are never removed.
