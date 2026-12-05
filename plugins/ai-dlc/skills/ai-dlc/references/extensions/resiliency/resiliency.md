Load when: the resiliency extension is enabled in the state's Extensions table, and a stage in the Stage applicability table below runs
# Resiliency extension: RESILIENCY rules

## Overview

These rules are cross-cutting reliability constraints for the intent. They are design-time practices that steer requirements,
design and code toward fault tolerance, availability, observability and recoverability. They cover six areas: business goals,
change management and automation, integrated observability, high availability, disaster recovery and continuous improvement.

Enabling the pack does not make a system production-ready and does not certify any availability, recovery time or recovery point
target. It produces a first draft of the resiliency posture, which the team validates before go-live.

## Enforcement

- Every rule is blocking, as `references/protocol/sensors.md` (section "Extension rules (blocking)") describes.
- Judge each rule per stage as `Met`, `Not Met` or `N/A`, with a reason for `N/A`.
- Where an organisation already has a process (change management, release pipeline, incident response, resiliency testing), the
  design references and conforms to it. It does not invent a replacement.

## The person decides

The rules below need decisions that belong to the person, not to the agent. The stage named in the table asks each question in its
questions file, with the options listed, and waits for the answer. The agent never picks one silently. If the person has not
answered, the rule is `Not Met`.

| Decision | Rule | Asked in | Options |
|---|---|---|---|
| Recovery time and recovery point targets, and the disaster recovery strategy | RESILIENCY-02, RESILIENCY-11 | `requirements-analysis` | Hours (backup and restore), tens of minutes (pilot light), minutes (warm standby), near real time (active-active), or single region with no cross-region recovery |
| Change management | RESILIENCY-03 | `requirements-analysis` | Use the existing organisational process (name it), propose a lightweight one, or exempt the workload with a reason |
| Release tooling, rollback and deployment style | RESILIENCY-04 | `requirements-analysis` or `nfr-design` | Existing pipeline or propose one; rollback by version redeploy, blue/green, canary, database-aware rollback, or the existing procedure; direct, rolling, blue/green or canary |
| Regional topology | RESILIENCY-08 | `nfr-design` | Single region with multiple zones; multi-region active-passive; multi-region active-active |
| Incident response | RESILIENCY-15 | `requirements-analysis` | Use the existing process (name it) or propose a lightweight one |
| Resiliency testing | RESILIENCY-14 | `nfr-design` | Existing practice (name it), propose a schedule, or defer to `operation` stages |

## Stage applicability

| Stage | Rules | When |
|---|---|---|
| `requirements-analysis` | RESILIENCY-01, RESILIENCY-02, RESILIENCY-03, RESILIENCY-04, RESILIENCY-15 | Ask the decisions in the table above; record the targets as requirements. |
| `functional-design` | RESILIENCY-01, RESILIENCY-10 | Criticality of each component; degraded-mode behaviour for non-critical dependencies. |
| `nfr-requirements` | RESILIENCY-02, RESILIENCY-05, RESILIENCY-07, RESILIENCY-09, RESILIENCY-12 | Targets, monitoring, capacity and backup requirements, with numbers. |
| `nfr-design` | RESILIENCY-04, RESILIENCY-06, RESILIENCY-08, RESILIENCY-10, RESILIENCY-11, RESILIENCY-13, RESILIENCY-14 | Topology, health checks, timeouts, disaster recovery strategy and runbooks, testing approach. |
| `infrastructure-design` | RESILIENCY-04, RESILIENCY-05, RESILIENCY-06, RESILIENCY-08, RESILIENCY-09, RESILIENCY-11, RESILIENCY-12 | Zones, scaling limits, backups, health-check integration, recovery mechanisms. |
| `code-generation` | RESILIENCY-05, RESILIENCY-06, RESILIENCY-10 | Health endpoints, structured logging, timeouts, bounded pools and resource limits. |
| `ci-pipeline` | RESILIENCY-04 | Automated build and deploy steps that match the chosen tooling. |
| `build-and-test` | RESILIENCY-04, RESILIENCY-06, RESILIENCY-14 | Test instructions include the failover and health checks named in the design. |
| `deployment-pipeline` | RESILIENCY-04 | Rollback path and deployment style as chosen by the person. |
| `deployment-execution` | RESILIENCY-04, RESILIENCY-13 | The rollback and failover runbook is present and was rehearsed as the plan says. |
| `observability-setup` | RESILIENCY-05, RESILIENCY-06, RESILIENCY-07, RESILIENCY-15 | Metrics, logs, traces and dashboards; resiliency alarms; alert routing to the incident process. |
| `incident-response` | RESILIENCY-13, RESILIENCY-15 | Failover runbooks, post-incident review mechanism. |
| `performance-validation` | RESILIENCY-09 | Scaling behaviour and limits measured against the targets. |

## Rule RESILIENCY-01: Critical Workload Identification and Prioritization

**Rule**: Each deployable component is classified by business criticality (critical, high, medium or low). The impact of its
unavailability is documented for critical and high components. Upstream and downstream dependencies of critical workloads are mapped.

**Verification**:
- The design classifies each component.
- Business impact of unavailability is written for critical and high components.
- A dependency map exists for each critical workload.

## Rule RESILIENCY-02: Availability and Recovery Targets

**Rule**: Every production workload has a target availability percentage. Each critical workload has a recovery time objective (RTO).
Each workload with persistent state has a recovery point objective (RPO). The targets come from the business requirements, and both
over-engineering and under-engineering are findings.

**Verification**:
- Each critical workload has a documented availability target.
- Each critical workload has an RTO.
- Each workload with persistent data has an RPO.
- The targets are traceable to a business requirement, and the person confirmed them.

## Rule RESILIENCY-03: Change Management Process

**Rule**: Production changes go through a change management process. The default is the organisation's existing process: the design
names it and conforms to it. A workload exempt from formal change management records the reason.

**Verification**:
- The process is named (existing) or proposed or exempted, as the person chose.
- Production changes reference the process for approval and change records.
- A change history mechanism is identified.

## Rule RESILIENCY-04: Automated Deployment and Rollback

**Rule**: Production deployments are automated. The release tooling is the organisation's existing pipeline where one exists. The rollback
mechanism and the deployment style are chosen by the person, not inferred. Where the rollback changes a database schema or data, the
reversal approach is designed explicitly.

**Verification**:
- The infrastructure-as-code tool and the pipeline are named.
- The rollback mechanism is recorded as the person chose it.
- The deployment style is recorded as the person chose it and matches the criticality from RESILIENCY-01.
- A database-aware rollback has a documented reversal approach.

## Rule RESILIENCY-05: Monitoring and Alerting for Critical Workloads

**Rule**: Every deployed workload is monitored across metrics, logs and traces. Metrics cover latency, error rate, throughput and
saturation. Logs are structured and routed to a central service. Distributed traces cover multi-service paths. A dashboard shows the
health indicators.

**Verification**:
- Each component emits the four metric types, or the design names the source.
- Logs are structured and centralised.
- Multi-service workloads have distributed tracing, or the rule is `N/A` with a reason.
- A health dashboard is defined.

## Rule RESILIENCY-06: Health Checks

**Rule**: Every production component exposes a shallow health endpoint that confirms the process runs. Critical services also expose
a deep health check that verifies their downstream dependencies. Health checks are wired to the load balancer or the service
discovery, so traffic leaves an unhealthy instance. Public endpoints have synthetic monitoring, or the reason it is absent.

**Verification**:
- Each service has a health endpoint.
- Deep checks cover the downstream dependencies of critical services.
- The load balancer or discovery uses the health checks.
- Public endpoints have synthetic monitoring or a documented reason.

## Rule RESILIENCY-07: Resiliency Monitoring

**Rule**: The resiliency posture is monitored after deployment. Alarms cover the conditions that mean resiliency is degraded (single
zone operation, replication lag, failed backups). Capacity and scaling metrics are monitored so that limits are seen before they cause
an outage. A resiliency assessment is registered, or listed as future work.

**Verification**:
- Resiliency-specific alarms exist, not only operational alarms.
- Capacity and scaling metrics are monitored.
- Assessment tooling is configured, or it is listed as future work.

## Rule RESILIENCY-08: Multi-Zone and Multi-Region Deployment

**Rule**: Production compute is spread across at least two availability zones. Databases and caches use multi-zone configurations.
Traffic is balanced across zones. The architecture keeps working when one zone is lost, without a control-plane action. The choice
between one region and several is made by the person, from the answer to RESILIENCY-02, and is never inferred.

**Verification**:
- Compute spans two or more zones, or uses a service that is multi-zone by design.
- Data stores use multi-zone configurations.
- Load balancing spans zones.
- The regional topology is the person's choice and matches the recovery targets.
- The design states that zone failover needs no control-plane operation.

## Rule RESILIENCY-09: Auto-Scaling and Capacity Management

**Rule**: Production compute scales with load. Minimum and maximum capacity are set. Scaling triggers fit the workload. Serverless
functions have concurrency limits. The service quotas that the workload relies on are listed, and quota use is alarmed at 80 percent.
Predictable peaks use scheduled scaling or warm-up.

**Verification**:
- Auto-scaling is configured, or the compute is serverless with limits.
- Minimum and maximum capacity are set.
- Triggers match the workload's pattern.
- Relevant service quotas are listed, with increases planned where needed.

## Rule RESILIENCY-10: Dependency Isolation and Circuit Breaking

**Rule**: Every external call (HTTP, database, cache) has an explicit timeout. Services that call unhealthy dependencies fail fast through
a circuit breaker where the design calls for one. Critical workloads isolate dependency pools so that one failing dependency cannot
exhaust the others. The degraded behaviour when a non-critical dependency is down is written down.

**Verification**:
- Every external call has a timeout.
- Circuit breakers cover critical external dependencies, or the rule is `N/A` with a reason.
- Degraded-mode behaviour is documented.
- Connection pools and resource limits are set.

## Rule RESILIENCY-11: DR Strategy Selection

**Rule**: Every production workload with persistent state has a documented disaster recovery strategy that fits its recovery targets:
backup and restore, pilot light, warm standby, active-passive standby, or active-active. The cost is justified by the business impact
of downtime. Failover and failback are documented.

**Verification**:
- A strategy is selected and documented for each critical workload.
- The strategy matches RESILIENCY-02.
- Failover and failback procedures exist.
- The cost is justified against the impact.

## Rule RESILIENCY-12: Data Backup and Replication

**Rule**: All persistent data is backed up or replicated to meet its recovery point. Backups are automated, encrypted at rest and kept
for a defined retention. Critical data has cross-region replication, or the reason it is not needed. Backups are validated by test
restores, at least as a documented manual step.

**Verification**:
- Automated backups cover every persistent store.
- Cross-region replication covers critical data, or the reason is recorded.
- Retention is defined.
- Backup encryption is enabled.
- A validation process (test restore) is documented.

## Rule RESILIENCY-13: Failover and Recovery Procedures

**Rule**: Every disaster recovery strategy has written failover and failback runbooks, a communication plan for stakeholders, and
post-failover validation steps. Failover is automated where the platform allows it.

**Verification**:
- Step-by-step failover and failback runbooks exist.
- A stakeholder communication plan exists.
- Post-failover validation steps are defined.
- Automated failover is configured where it applies.

## Rule RESILIENCY-14: Chaos Engineering and DR Testing

**Rule**: Resiliency mechanisms have a testing approach. Where the organisation has a practice, the design references it. The test
scenarios for the chosen strategy are written at design time, even when the execution is deferred to the operation phase. The
results are tracked.

**Verification**:
- A testing approach is named: existing practice, proposed plan, or deferred to operation, as the person chose.
- Test scenarios exist for the strategy in RESILIENCY-11.
- A mechanism for tracking results is identified.

## Rule RESILIENCY-15: Incident Response and Correction of Errors

**Rule**: Production incidents follow an incident response process. The default is the organisation's existing process, which the design
names and conforms to. Alerts from RESILIENCY-05 route into it. A post-incident review mechanism and a corrective-action tracker are
identified.

**Verification**:
- The process is named (existing) or proposed, as the person chose.
- A post-incident review mechanism is identified.
- Alerts from RESILIENCY-05 route into the process.
- Corrective actions are tracked.

## Blocking findings

See `references/protocol/sensors.md`, section "Extension rules (blocking)". Each finding names its rule ID, for example
`RESILIENCY-08`, in the gate message under `Resiliency Findings`.
