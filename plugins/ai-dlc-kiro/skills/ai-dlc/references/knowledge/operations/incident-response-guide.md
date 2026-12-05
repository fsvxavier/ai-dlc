# Incident Response Guide

Structured handling of production incidents: detect, respond, recover, learn.

## Severity levels

| Level | Name | Criteria | Response time | Examples |
|-------|------|----------|---------------|---------|
| SEV1 | Critical | Full outage, or data loss affecting all users | Under 15 minutes | Production down, data breach, payment failure |
| SEV2 | Major | Significant degradation for many users, no workaround | Under 30 minutes | Partial outage, error rate above 10 percent, a core feature broken |
| SEV3 | Minor | Limited impact, a workaround exists | Under 2 hours | A non-critical feature broken, intermittent errors |
| SEV4 | Low | Cosmetic, no user impact | Next business day | UI glitch, minor configuration drift |

## Escalation

| Severity | First responder | At 30 minutes | At 1 hour |
|----------|-----------------|---------------|-----------|
| SEV1 | On-call engineer | Engineering manager and incident commander | Senior engineering leader and stakeholder communication |
| SEV2 | On-call engineer | Team lead | Engineering manager |
| SEV3 | On-call engineer | Team lead if unresolved after four hours | None |
| SEV4 | Any team member | None | None |

## On-call
- Rotate weekly. Train at least two people at any time.
- The secondary takes over if the primary does not respond within ten minutes.
- A handover covers open alerts, ongoing issues, recent deployments and known risks.
- Compensate on-call work fairly (time off in lieu, a stipend, or both).
- No one is on call more than one week in four. If the team is too small for that, fix the staffing.

## Incident commander
For SEV1 and SEV2, name an incident commander who:
- coordinates the response and does not debug;
- sends status updates at a fixed interval (every 15 to 30 minutes);
- assigns workstreams: investigation, mitigation, communication, documentation;
- decides on escalation, rollback and the declaration of resolution;
- keeps the timeline of actions and decisions in the incident channel.

The commander is the person who coordinates best under pressure, not necessarily the most senior engineer.

## Communication
Internal:
- one dedicated incident channel, named with the date and a short description;
- structured updates: status (investigating, identified, mitigating, resolved), impact (who is affected), next step, and when the next update comes;
- side discussion moves to threads.

External:
- SEV1: a status-page update within 20 minutes, and customer communication within an hour.
- SEV2: a status-page update within an hour if customers can see the problem.
- Keep pre-approved templates for common cases.
- Do not speculate about the cause externally until it is confirmed.

## Post-incident review (blameless)
Hold it within 48 hours of resolution for SEV1 and SEV2. Sections:
1. Timeline from detection to resolution.
2. Impact: users, duration, financial or data impact.
3. Root cause.
4. Contributing factors: process, tooling or knowledge gaps.
5. What went well.
6. What to improve in detection, response or communication.
7. Action items that are specific, owned and time-boxed.

Blameless means: focus on systems and process; people chose the best option they had with the information they had; ask "what" and "how", not "who"; the goal is a system where the same failure cannot recur.

## Runbooks and automation
Write a versioned runbook for each common operational task: restarting a service, scaling out, failing over a database, clearing a queue backlog, rotating credentials. Link each automated runbook from the alert that triggers it.

Automated remediation patterns:
- an alert triggers a function that restarts an unhealthy instance;
- scaling reacts to queue depth or error rate, not only CPU;
- a rule detects a known error pattern and starts a multi-step workflow.
- Always cap automated remediation (for example, at most three restarts in ten minutes) so a bad fix cannot loop.

## Recovery objectives by tier

| Tier | RTO | RPO | Strategy |
|------|-----|-----|----------|
| Critical (payments, authentication) | Under 5 minutes | Zero data loss | Redundant zones, synchronous replication |
| High (order processing) | Under 30 minutes | Under 5 minutes | Redundant zones, automatic failover, point-in-time recovery |
| Standard (reporting) | Under 4 hours | Under 1 hour | Regular backups, automated restore |
| Low (internal tools) | Under 24 hours | Under 24 hours | Daily backups, manual restore |

Test these targets every quarter with failure drills and recovery drills.

## Anti-patterns
- A runbook nobody has run.
- An alert with no runbook.
- Blame in the review, which teaches people to hide problems.
- A remediation with no cap, which can make the outage worse.
