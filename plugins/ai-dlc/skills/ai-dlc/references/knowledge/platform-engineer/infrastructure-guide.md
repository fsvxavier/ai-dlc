# Infrastructure Guide

Guidance for choosing how infrastructure is defined and delivered. It works on any platform: a public cloud, on-premise hardware, or a hosted platform. Find out what the team uses, or ask, before you choose a tool.

## Choosing an infrastructure-definition tool

| Kind | Fits | Watch for |
|------|------|-----------|
| General-purpose language library (typed or scripted) | A team that writes code daily and wants reuse and tests | Learning curve; a heavier build step |
| Declarative configuration language with a state file | Several providers; a team that already runs it | State management; plan review discipline |
| Provider-native templates (YAML or JSON) | One provider, simple stacks | Verbose; slow drift detection |
| Multi-language infrastructure framework | Mixed-language teams | A smaller community |
| Container compose file | Local development, simple multi-container apps | Not for production scheduling of containers |

Use the tool the repository already uses. Introduce a new one only with an architecture decision record.

## Delivery pipeline

```
Source -> Lint -> Build -> Unit tests -> Static analysis -> Package ->
Integration tests -> Deploy to staging -> End-to-end tests -> Security scan ->
Approval -> Deploy to production -> Smoke test -> Monitor
```

Stage budgets (guides, not limits):
- lint: under 30 seconds; fail fast;
- build: under two minutes; cache dependencies;
- unit tests: under three minutes; any failure stops the pipeline;
- static analysis: under five minutes; block on high or critical findings;
- integration tests: under ten minutes; test database and stubbed external services;
- staging deploy: automated, same definitions as production, smaller scale;
- end-to-end: critical paths only, under fifteen minutes; quarantine flaky tests, do not skip them;
- dynamic security scan and dependency check against staging;
- smoke test after production: core endpoints respond correctly, under two minutes.

Production approval is a risk decision: manual for high-risk changes, automated where the controls are strong.

## Deployment strategies (summary)
- **Blue-green**: two environments, switch traffic at once. Instant rollback. Double capacity during the switch; schema must work with both versions.
- **Canary**: send a small share of traffic to the new version and grow it while healthy. Limits the blast radius. Needs automated metric comparison.
- **Rolling**: replace instances in batches. No extra capacity. Mixed versions run at once, so changes must be backward compatible; rollback is slower.
- **Recreate**: stop all, start all. Simple; causes downtime. Use only inside an agreed maintenance window, for breaking changes.

## Observability stack
1. **Metrics**: numbers over time. For services, rate, errors and duration (RED). For resources, utilisation, saturation and errors (USE).
2. **Logs**: structured JSON with timestamp, level, service, trace ID, message and context. Retention: about 30 days hot, 90 days warm, one year cold.
3. **Traces**: request flow across services. Instrument HTTP handlers, database calls, outbound calls and queue operations.
4. **Alerts**: alert on symptoms (error rate above 1 percent), not causes (CPU above 80 percent). P1 pages; P2 opens a ticket; P3 goes on a dashboard. Every alert links to a runbook.

## Container checklist
- A pinned, minimal, security-patched base image.
- A multi-stage build for a small production image.
- A health endpoint (for example `/health` or `/readyz`).
- Graceful shutdown on termination: drain connections.
- CPU and memory limits, to stop noisy neighbours.
- Secrets from a secrets store, never baked into the image or written into plain environment files.
- Logs to standard output and standard error, not to files.
- A non-root user; a read-only file system where possible.

## Environments

| Environment | Where | Life |
|-------------|-------|------|
| Local development | Developer machine, compose file, hot reload | Developer's session |
| Continuous integration | Created per pipeline run | Destroyed after the run |
| Staging | Persistent; same topology as production | Long-lived; reduced scale |
| Production | Full scale; redundant zones; monitoring and alerting on | Long-lived |

Parity rules:
- Staging uses the same definitions as production, parameterised for scale.
- Staging uses the same database engine and version as production.
- Staging has representative data volume, anonymised.

## Anti-patterns
- Changes made in the console that no definition records.
- Environments that differ in shape, not just size.
- Secrets in definitions or in images.
- A rollback that was never rehearsed.
