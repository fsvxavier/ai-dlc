Load when: a stage asks the extension opt-in questions for an intent, or the person asks to turn the security rules on or off
# Security extension: opt-in

Copy the question below into the requirements-analysis questions file, as the next numbered question, once per intent. Replace `N` in its heading with the next free number in that file. Record the
answer as `## Recording the answer` in `references/extensions/_template/_template.opt-in.md` says, with `extension=security`.

## Question N: Enforce the security rules for this intent?

Enabling this extension makes the SECURITY rules (SECURITY-01 to SECURITY-15) blocking at every stage they apply to. The rules cover
encryption, logging, access control, hardening, supply chain, integrity, alerting and failure handling. Production-bound work
should enable them. Prototypes and experiments can skip them and accept the risk in writing.

A) Yes, enforce all SECURITY rules as blocking (Recommended)

B) No, skip the SECURITY rules for this intent

X) Other (please specify)

[Answer]:

## Recording the answer

`python3 <skill>/scripts/aidlc.py audit EXTENSION_DECIDED extension=security enabled=<yes|no>`, then the `## Extensions` row:
`| security | yes or no | <timestamp> |`. Follow `references/extensions/_template/_template.opt-in.md` for the details.
