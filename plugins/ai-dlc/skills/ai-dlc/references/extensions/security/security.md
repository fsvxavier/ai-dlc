Load when: the security extension is enabled in the state's Extensions table, and a stage in the Stage applicability table below runs
# Security extension: SECURITY rules

## Overview

These rules are cross-cutting security constraints for the intent. They apply from requirements to operation and cover data
protection, logging, access control, hardening, supply chain, integrity, alerting and failure handling. They are the
minimum a production-bound system must meet. They are written in general terms: each control names a kind of service
(a managed key service, object storage, a central log service), and the team picks the product.

## Enforcement

- Every rule is blocking, unless the person chose a partial mode in the opt-in (none is offered for this pack).
- Judge each rule per stage as `Met`, `Not Met` or `N/A`. `N/A` needs a reason, for example "no data store in this unit".
- A `Not Met` rule is a blocking finding. It follows `references/protocol/sensors.md` (section "Extension rules (blocking)").
- The rules are requirements in requirements-analysis and nfr-requirements. From nfr-design onward, they must be visible in the
  design, the code, the pipeline or the runbook, as the stage applicability table says.

## Stage applicability

| Stage | Rules | When |
|---|---|---|
| `requirements-analysis` | SECURITY-01 to SECURITY-15 | Each rule that applies to the request becomes an NFR or an assumption with its reason. |
| `functional-design` | SECURITY-05, SECURITY-08, SECURITY-11, SECURITY-13, SECURITY-15 | Business logic: input handling, access checks per operation, abuse cases, integrity, failure paths. |
| `nfr-requirements` | SECURITY-01 to SECURITY-15 | Each rule is turned into a measurable NFR or marked N/A with a reason. |
| `nfr-design` | SECURITY-01, SECURITY-02, SECURITY-03, SECURITY-05, SECURITY-06, SECURITY-07, SECURITY-08, SECURITY-09, SECURITY-11, SECURITY-12, SECURITY-15 | Design shows each control: where it sits and who owns it. |
| `infrastructure-design` | SECURITY-01, SECURITY-02, SECURITY-06, SECURITY-07, SECURITY-09, SECURITY-14 | Network, storage, identity and logging definitions. |
| `code-generation` | SECURITY-03, SECURITY-04, SECURITY-05, SECURITY-08, SECURITY-09, SECURITY-10, SECURITY-12, SECURITY-13, SECURITY-15 | Code and configuration of the unit. |
| `ci-pipeline` | SECURITY-10, SECURITY-13 | Pipeline definition: pinned tools, scanning, access to pipeline changes. |
| `build-and-test` | SECURITY-10, SECURITY-13 | Build output: lock file, scan results, artifact checks. |
| `observability-setup` | SECURITY-02, SECURITY-03, SECURITY-14 | Access logs, application logs, alerting on security events, retention. |
| `deployment-pipeline` | SECURITY-10, SECURITY-13 | Deployment definition: pinned images, approvals, integrity checks. |
| `deployment-execution` | SECURITY-09, SECURITY-14 | Hardening in the running environment; alerts are live. |
| `incident-response` | SECURITY-14, SECURITY-15 | Runbooks for security events; fail-closed behaviour. |

## Rule SECURITY-01: Encryption at Rest and in Transit

**Rule**: Every store of data (database, object storage, file system, cache, or equivalent) has encryption at rest with a managed
key service or customer-managed keys, and encryption in transit with TLS 1.2 or later.

**Verification**:
- No storage resource is defined without an encryption setting.
- No connection string uses an unencrypted protocol.
- Object storage rejects non-TLS requests by policy.
- Database instances have storage encryption on and require TLS connections.

## Rule SECURITY-02: Access Logging on Network Intermediaries

**Rule**: Every network-facing intermediary that handles external traffic (load balancer, API gateway, content delivery network)
writes access logs to a persistent store.

**Verification**:
- No load balancer is defined without access logging.
- No API gateway stage is defined without execution and access logging.
- No content delivery distribution is defined without logging.

## Rule SECURITY-03: Application-Level Logging

**Rule**: Every deployed application component has a configured logging framework that writes to a central log service. Each log
line has a timestamp, a correlation or request ID, a level and a message. Passwords, tokens and personal data never appear in logs.

**Verification**:
- Every service or function entry point has a configured logger.
- Ad-hoc print statements are not the production logging mechanism.
- The log configuration routes output to the central service.
- No secret, token or personal data is written to a log in the code reviewed.

## Rule SECURITY-04: HTTP Security Headers for Web Applications

**Rule**: Every endpoint that serves HTML sets these response headers: `Content-Security-Policy` (at least `default-src 'self'`),
`Strict-Transport-Security` (`max-age=31536000; includeSubDomains`), `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`
(or `SAMEORIGIN` when framing is required) and `Referrer-Policy: strict-origin-when-cross-origin`. `X-XSS-Protection` is not used.

**Verification**:
- Middleware or a response interceptor sets all five headers.
- The content security policy does not use `unsafe-inline` or `unsafe-eval` without a documented reason.
- The HSTS max age is at least 31536000.

## Rule SECURITY-05: Input Validation on All API Parameters

**Rule**: Every API endpoint (REST, GraphQL, RPC, WebSocket) validates every input before it is processed: type checks, length and
size bounds, allowlist formats for structured values (email, date, identifier), escaping of HTML and script content in user
strings, and parameterised queries for every database call.

**Verification**:
- Every handler uses a validation library or a schema.
- No raw input is concatenated into SQL, NoSQL or operating-system commands.
- String inputs have a maximum length.
- Request body size limits are set at the framework or gateway.

## Rule SECURITY-06: Least-Privilege Access Policies

**Rule**: Every access policy, role or permission boundary grants the least privilege that works. Resource identifiers and
actions are specific. Read and write permissions are separate statements. An exception to a resource-level permission is
documented.

**Verification**:
- No policy has wildcard actions or wildcard resources without a documented exception.
- No service role has more permissions than the service calls.
- Managed policies are preferred to inline policies.
- Every role's trust is scoped to the specific service or account.

## Rule SECURITY-07: Restrictive Network Configuration

**Rule**: Network rules (firewall, network ACL, route table) deny by default. Only the ports the application needs are open. No
inbound rule accepts all sources except a public load balancer on ports 80 and 443. Private subnets have no route to the internet
gateway; they reach outside services through a gateway for outbound traffic or through private endpoints.

**Verification**:
- No inbound rule from all sources, except a public load balancer on 80 or 443.
- Database and application rules name specific address ranges or groups.
- Private subnets do not route through an internet gateway.
- Private endpoints are used for high-volume calls to managed services, where the platform offers them.

## Rule SECURITY-08: Application-Level Access Control

**Rule**: Every endpoint that reads or changes a resource enforces authorisation in the application. Routes need authentication
unless they are marked public. Requests that name a resource by ID check that the caller owns it or may access it. Privileged
operations check the caller's role on the server. Cross-origin access is limited to named origins on authenticated endpoints.
Tokens are validated on the server for every request.

**Verification**:
- Every handler has an authorisation guard.
- No endpoint returns a resource by ID without an ownership or permission check.
- Privileged routes check roles on the server.
- Cross-origin configuration on authenticated endpoints does not allow all origins.
- Tokens are checked for signature, expiry, audience and issuer on every request.

## Rule SECURITY-09: Security Hardening and Misconfiguration Prevention

**Rule**: Every deployed component follows a hardening baseline: no default credentials, unused features and sample applications
removed, generic error responses in production, no directory listing, public access to object storage blocked unless documented,
and runtimes and images on supported versions.

**Verification**:
- No default credential appears in configuration, environment definitions or templates.
- Production error responses carry no stack trace, path or version detail.
- Object storage blocks public access unless a documented exception exists.
- No sample application or default page is deployed.
- Runtime and framework versions are current and supported.

## Rule SECURITY-10: Software Supply Chain Security

**Rule**: Dependencies use exact versions or a committed lock file. A vulnerability scanner runs in the pipeline. Unused
dependencies are removed. Packages come from official or verified registries. Production builds produce a software bill of
materials. Pipelines and images use pinned tool versions, not floating tags.

**Verification**:
- A lock file exists and is committed.
- A dependency scan step runs in the pipeline, or the build instructions name it.
- No unused or abandoned dependency is listed.
- Production images and pipeline definitions do not use a floating `latest` tag.
- The package sources are official or verified registries.

## Rule SECURITY-11: Secure Design Principles

**Rule**: The design builds security in from the start. Security-critical logic (authentication, authorisation, payments) sits in
dedicated modules. No single control is the only defence. Public endpoints are rate limited. The design considers at least one
misuse case for each sensitive flow, not only the happy path.

**Verification**:
- Security-critical logic is in dedicated modules or services.
- Public endpoints have rate limiting configured.
- The design documents at least one misuse or abuse case.

## Rule SECURITY-12: Authentication and Credential Management

**Rule**: Every application with user sign-in uses a password policy (at least 8 characters, checked against breached-password
lists), adaptive password hashing, multi-factor authentication for administrators (and available to all users), server-side
sessions with expiry and logout invalidation, secure session cookie attributes, brute-force protection on sign-in, and secrets kept
in a secrets manager.

**Verification**:
- Password hashing uses an adaptive algorithm.
- Session cookies set the secure, http-only and same-site attributes.
- Sign-in endpoints have lockout, delay or challenge after repeated failures.
- No credential is in source code or infrastructure templates.
- Administrators can use multi-factor authentication.
- Sessions expire and are invalidated on logout.

## Rule SECURITY-13: Software and Data Integrity Verification

**Rule**: Untrusted data is not deserialised without validation. Downloaded dependencies and plugins are checked by checksum or
signature. Pipeline definitions can be changed only by the people who are allowed to, and changes are auditable. External scripts
loaded from a content delivery network carry integrity hashes. Changes to critical data record who changed what and when.

**Verification**:
- No untrusted input is deserialised unchecked.
- External scripts carry integrity attributes.
- Pipeline definitions are access controlled, and their changes are logged.
- Critical data changes record actor, time and the before and after values.

## Rule SECURITY-14: Alerting and Monitoring

**Rule**: Beyond logging (SECURITY-02, SECURITY-03), the system alerts on high-value security events: repeated sign-in failures,
privilege changes, access from unusual places and authorisation failures. Audit logs are append-only or tamper evident, and the
application cannot delete its own audit logs. Logs are kept at least 90 days unless a compliance rule says more. A dashboard or
alarm set covers the key security metrics.

**Verification**:
- Alerts cover sign-in failures and authorisation violations.
- Log retention is at least 90 days.
- The application's own role cannot delete its audit logs.
- Security-relevant events raise an alert.

## Rule SECURITY-15: Exception Handling and Fail-Safe Defaults

**Rule**: External calls (database, HTTP, file I/O) have explicit error handling. On error the system denies access or stops the
operation: it never fails open. Error paths release their resources. Messages to users are generic. A global handler at the
application entry point logs unhandled errors (per SECURITY-03) and returns a safe response.

**Verification**:
- Every external call has explicit error handling.
- A global error handler is configured at the entry point.
- Error paths do not skip authorisation or validation.
- Connections, transactions and handles are released on error paths.
- No unhandled rejection or uncaught exception is left in production code.

## Blocking findings

See `references/protocol/sensors.md`, section "Extension rules (blocking)". Each finding names its rule ID, for example
`SECURITY-08`, in the gate message under `Security Findings`.
