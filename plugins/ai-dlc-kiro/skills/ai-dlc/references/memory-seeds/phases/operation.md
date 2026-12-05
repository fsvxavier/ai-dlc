# Operation Phase Guardrails

These rules apply to every stage whose `phase: operation` declares this phase layer. They sit between the org layer and
the stage files. Precedence, least to most specific: org, team, project, phase; the most specific non-empty layer wins per topic,
and the org Mandated and Forbidden rules always apply.

## Infrastructure Safety

- Every infrastructure change records its security implications.
- Never remove or bypass a security control without explicit approval and a written reason.
- A change to access policies, network exposure or encryption settings includes a risk assessment.

## Deployment Procedures

- Every deployment procedure includes the rollback steps that reverse each change.
- A production deployment has a defined smoke test or health check that decides whether it succeeded.
- A gradual rollout (blue-green or canary) states its traffic-shifting criteria and its abort conditions.

## Observability

- Each service level objective is quantified: a percentage over a stated window, for example 99.9 percent over 30 days.
- Alert thresholds sit below the objective's breach point, so there is time to act.
- Every new service emits at least one health metric and one error-rate metric.

## Incident Response

- Each runbook names its escalation path and the role to contact. Roles, never personal contact details.
- Every P1 or P2 incident gets a blameless review: timeline, cause, detection and prevention.

## Corrections
