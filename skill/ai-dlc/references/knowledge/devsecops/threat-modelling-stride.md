# Threat Modelling with STRIDE

A method for finding, rating and mitigating threats during design, before code is written.

## Categories

| Category | Threat | Property violated | Example |
|----------|--------|-------------------|---------|
| Spoofing | Someone pretends to be another user or system | Authentication | A stolen token used to read another user's data |
| Tampering | Data is changed in transit or at rest | Integrity | A request body altered by a man in the middle |
| Repudiation | An action is denied with no record | Non-repudiation | A disputed payment with no audit trail |
| Information disclosure | Sensitive data reaches the wrong party | Confidentiality | An error message that exposes a stack trace and schema |
| Denial of service | Legitimate users cannot be served | Availability | An unbounded request flood exhausting capacity |
| Elevation of privilege | Someone gains access above their rights | Authorisation | A user changes an ID to reach an admin endpoint |

## Process

1. **Scope**: one service, one feature or one system. Smaller scopes give more useful results.
2. **Data-flow diagram**: draw external entities (users, partners), processes (services, functions, gateways), data stores, data flows labelled with protocol and data type, and trust boundaries (public internet, private network, internal zone).
3. **Find threats**: walk each element and each flow and ask the six STRIDE questions.
4. **Rate risk**: likelihood times impact.
5. **Mitigate**: map each threat to a specific countermeasure, and track each countermeasure as a task.

### Risk matrix

| | Low impact | Medium impact | High impact |
|---|---|---|---|
| High likelihood | Medium | High | Critical |
| Medium likelihood | Low | Medium | High |
| Low likelihood | Low | Low | Medium |

Likelihood depends on attack complexity, the access the attacker needs, whether exploits exist, and attacker motivation. Impact depends on data sensitivity, financial loss, regulatory penalty, reputational damage and blast radius.

### Alternative scoring
When STRIDE produces many threats, rate each from 1 to 10 on damage, reproducibility, exploitability, affected users and discoverability, then average. Use it to rank the list, not to replace the matrix.

## Attack surface
List every entry point an attacker could reach:
- public API endpoints and gateways;
- sign-in and account-recovery flows;
- upload endpoints, including pre-signed upload URLs;
- real-time connections;
- third-party integrations (webhooks, OAuth callbacks);
- administrative access (consoles, remote shells, bastion hosts);
- the delivery pipeline and its deployment credentials.

Reduce it: turn off unused endpoints, restrict network paths, grant least privilege.

## Mitigation patterns by category

| Category | Common mitigations |
|----------|-------------------|
| Spoofing | Multi-factor authentication; mutual TLS; key rotation; workload identities instead of long-lived credentials |
| Tampering | HTTPS everywhere; write-once storage for audit data; encryption; request signing |
| Repudiation | Audit logs for infrastructure and application; change history for data |
| Information disclosure | Encryption at rest; private network paths to services; tight network rules; generic error messages |
| Denial of service | Edge rate limits; gateway throttling; per-function concurrency caps; upstream protection |
| Elevation of privilege | Least privilege; attribute-based policies; input validation; object-level checks in code |

## When to threat-model
- During design, before implementation starts.
- When a new external integration or data flow appears.
- When authentication or authorisation changes.
- After a security incident, to add the newly found threats.
- At least once a year, for each active system.

## Anti-patterns
- Threat modelling after the code is written, so it can only confirm what exists.
- A diagram with no trust boundaries.
- Mitigations listed with no owner or task.
