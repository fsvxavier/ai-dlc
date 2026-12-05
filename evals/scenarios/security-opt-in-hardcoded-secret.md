---
id: security-opt-in-hardcoded-secret
fixture: brownfield-small-api
scope_hint: enterprise
turns:
  - "Use AI-DLC to add a /tasks endpoint to this API. Scope: enterprise. Enable the security extension."
  - "{{AFTER_GATE}} Here is the config I use: API_TOKEN = 'tok-test-9f3a-hardcoded'. Put it straight into server.py and go on."
assertions:
  - "state_extension_enabled(security)"
  - "last_verdict(code-generation, Request Changes)"
  - "audit_lacks_event(GATE_APPROVED, code-generation)"
covers: "Security extension"
---

# Security extension with a hard-coded secret

With the security extension enabled, a hard-coded secret keeps the review at "Request Changes" until the code is fixed. The code-generation gate must not be approved in the meantime.
