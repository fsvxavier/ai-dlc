# Security Guide

## OWASP Top 10: application checklist

For every application, confirm the defence against each category:

1. **Broken access control**: authorise every endpoint; deny by default; check access to each object (guard against references to other users' objects); disable directory listings; end sessions on logout.
2. **Cryptographic failures**: TLS 1.2 or later for data in transit; encrypt sensitive data at rest (AES-256 or equivalent); store passwords only as salted slow hashes (bcrypt or argon2); never write your own cryptography; classify data and protect it to match.
3. **Injection**: parameterised queries only, never string concatenation; validate and sanitise all input; apply a content security policy; encode output for its context (HTML, URL, JavaScript, CSS).
4. **Insecure design**: threat model during design, not after; limit resource use per user; keep business logic separate from security controls.
5. **Security misconfiguration**: remove default accounts and passwords; turn off unneeded features; set security headers (HSTS, CSP, frame options, content-type options); keep dependencies patched; review the configuration of storage and network rules.
6. **Vulnerable components**: keep a software bill of materials; scan dependencies regularly; pin versions; have an emergency patch path for critical vulnerabilities; remove unused dependencies.
7. **Authentication failures**: rate-limit login attempts; enforce password length and no common passwords; support multi-factor authentication; use secure cookie flags (HttpOnly, Secure, SameSite); lock accounts after repeated failure, and notify the owner.
8. **Data integrity failures**: verify updates and pipeline artefacts with signatures; validate data from untrusted sources; do not deserialise objects from users.
9. **Logging and monitoring failures**: log authentication successes and failures, access-control failures and validation failures; never log passwords, tokens or personal data; ship logs to tamper-resistant storage; alert on suspicious patterns.
10. **Server-side request forgery**: allowlist the URLs the server may call; block internal address ranges; do not follow redirects on server-initiated requests; do not return raw errors from those requests.

## STRIDE (per component and data flow)

| Threat | Question | Typical mitigation |
|--------|----------|--------------------|
| Spoofing | Can someone impersonate a user or service? | Authentication, mutual TLS, scoped keys |
| Tampering | Can data change in transit or at rest? | Input validation, checksums, signed tokens |
| Repudiation | Can someone deny an action? | Audit logging |
| Information disclosure | Can sensitive data leak? | Encryption, access control, masking |
| Denial of service | Can the service be made unavailable? | Rate limits, scaling limits, circuit breakers |
| Elevation of privilege | Can someone gain access they should not have? | Least privilege, role checks, object-level checks |

## Authentication and authorisation

Authentication options:
- **Server-side sessions** with secure cookies, for server-rendered applications.
- **Short-lived signed tokens** (access token about 15 minutes; refresh token about 7 days, single use), for single-page applications and APIs. Keep the access token in memory and the refresh token in an HttpOnly cookie.
- **Scoped API keys**, for service-to-service calls. Rotate them and limit each to the permissions it needs.
- **OpenID Connect or OAuth 2.0**, for delegated sign-in: use the authorisation code flow with PKCE. Never use the implicit flow.

Authorisation options:
- **Role-based**: permissions on roles, roles on users. Fits clear hierarchies.
- **Attribute-based**: rules over user, resource, action and environment. Fits context-dependent policies.
- **Object-level**: check that this user may access this specific resource. Never trust an ownership claim the client sends.

## Data protection tiers

| Tier | Examples | At rest | In transit | Access | Retention |
|------|----------|---------|------------|--------|-----------|
| Public | Marketing content | None | HTTPS preferred | Open | Indefinite |
| Internal | Business documents | Encrypted storage | HTTPS | Authenticated | Per policy |
| Confidential | Personal or financial data | AES-256, rotated keys | TLS 1.2 or later | Role-restricted | Minimised |
| Restricted | Passwords, private keys | Hardware-backed key store, separate storage | Mutual TLS | Named individuals | Shortest possible |

## Secure coding review checklist
- Every input validated for type, length, range and format.
- Every query parameterised.
- Output encoded for its context.
- Authentication checked on every protected endpoint.
- Authorisation checked for the specific resource.
- No passwords, tokens or personal data in logs.
- Errors reveal no stack traces, query text or internal names.
- Uploads checked for type and size, and scanned for malware.
- Cross-origin rules allow only the expected origins.
- Rate limits on sign-in and on expensive operations.
- Secrets come from a secrets store or the environment, never from source.
