# Regulatory Frameworks

An overview of common compliance frameworks, what they require of a system, and how to build that in. Use it to find which frameworks apply, then confirm the detail with the person or the organisation's compliance function. This is not legal advice.

## PCI DSS (payment card data)

**Applies to** any system that stores, processes or transmits cardholder data.

Twelve requirements, in brief:
1. **Network security**: segment the cardholder data environment (CDE); no direct internet access to CDE components.
2. **Default settings**: change every vendor default; build from hardened images and templates.
3. **Stored data**: encrypt card data at rest (AES-256 or equivalent); enforce retention and disposal rules.
4. **Transmission**: TLS 1.2 or later everywhere; enforce HTTPS at every edge.
5. **Malware and vulnerabilities**: scan images and hosts; run threat detection.
6. **Secure systems**: patch on a cadence; scan infrastructure-as-code in CI.
7. **Access**: least privilege; no shared credentials; role-based access.
8. **Authentication**: multi-factor authentication for all administrative access.
9. **Physical security**: document which parts the hosting provider covers (shared responsibility).
10. **Logging**: log API and application activity; keep at least one year.
11. **Testing**: quarterly scans, annual penetration test, scanning in CI.
12. **Policy**: a written security policy, reviewed yearly.

**Scope reduction**: if the system never touches raw card numbers (a hosted payment page or tokenisation by a certified processor), most requirements fall outside the CDE. Prefer that design.

## HIPAA (US health information)

**Applies to** protected health information (PHI) held by covered entities or their business associates.
- A business associate agreement is required with every hosting or processing provider that touches PHI. Use only services the provider covers under that agreement.
- Encrypt PHI at rest and in transit.
- Role-based access; log every access, creation and change; keep audit logs for six years.
- Minimum necessary: expose only the PHI the purpose needs.
- Breach notification: affected individuals within 60 days of discovery, and a report to the regulator.
- Architecture: isolate PHI in dedicated accounts or network segments; keep PHI traffic off the public internet; tag PHI resources.

## SOC 2 (service organisation controls)

**Applies to** service providers handling customer data. Enterprise customers often ask for it.
- **Type I**: controls are designed properly at a point in time. **Type II**: controls operated effectively over a period, usually six to twelve months. Type II carries more weight.
- Trust criteria: **security** (always in scope), availability, processing integrity, confidentiality, privacy.
- Practice: continuous configuration checks, automated evidence collection, one place that collects findings.

## GDPR (personal data of people in the EU or EEA)

**Applies** wherever the organisation is located, when it processes such data.
- Principles: lawfulness (a stated legal basis), purpose limitation, data minimisation, accuracy, storage limitation (defined retention, enforced), integrity and confidentiality.
- Data subject rights to build for: access, rectification, erasure, portability, objection.
- Build: a request workflow for access and erasure requests; soft delete with a retention window; automatic expiry for stores that support it; tagging of personal-data stores so they can be found.

## Data residency and sovereignty
- Residency: data stays in named geographic regions. Restrict where resources can be created with the provider's organisation-level policies.
- Sovereignty: data is governed by the law of the place where it is stored.
- Replication must respect residency. Document every cross-region flow for audit.

## Privacy impact assessment
Run one when a new system is introduced or processing changes significantly:
1. Describe the processing: what data, from whom, for what, kept how long.
2. Test necessity: is it proportionate? Could less data do the job?
3. Identify risks: unauthorised access, accidental disclosure, loss, function creep.
4. Define mitigations: encryption, access control, pseudonymisation, retention limits.
5. Record it, and review it when processing changes or each year.

## Compliance as code
Verify compliance automatically rather than by periodic manual audit:
- Continuous rule evaluation of resource configuration (encryption on, no open administrative ports, multi-factor enabled).
- Packaged rule sets for each framework, deployed as a unit.
- A central findings view that scores against the frameworks.
- Policy checks at build or definition validation time, so non-compliant infrastructure never deploys.
- Custom rules for organisation-specific requirements.

## Audit trail (common to all frameworks)
- Record API-level activity in every region and account, in a central, tamper-evident store with write-once retention.
- Record application-level audit events: who, what, when, which resource, and the authentication context.
- Protect integrity: validate log files, use write-once storage.
- Retention: PCI DSS one year; HIPAA six years; SOC 2 per policy (commonly one to three years); GDPR as long as the purpose requires.
- Restrict access to logs to security and compliance roles, and log access to the logs for sensitive environments.

## Anti-patterns
- Claiming a framework applies or does not apply without checking the scope.
- Storing data in a region the data policy does not allow, then fixing it later.
- Keeping audit logs writable by the people they audit.
- Retaining personal data "in case" with no retention rule.
