Load when: a stage asks the extension opt-in questions for an intent, or the person asks to turn the resiliency rules on or off
# Resiliency extension: opt-in

Copy the question below into the requirements-analysis questions file, as the next numbered question, once per intent. Replace `N` in its heading with the next free number in that file. Record the
answer as `## Recording the answer` in `references/extensions/_template/_template.opt-in.md` says, with `extension=resiliency`.

## Question N: Apply the resiliency rules to this intent?

Enabling this extension applies the RESILIENCY rules (RESILIENCY-01 to RESILIENCY-15) as design-time practices. They cover business
goals, change management, observability, high availability, disaster recovery and continuous improvement. The rules are a starting
point and do not make the system production-ready or certify any recovery target. A formal resiliency review of the built system is
still needed. Business-critical workloads should enable them. Proofs of concept, where speed matters more than reliability, can skip them.

A) Yes, apply the resiliency rules as blocking design-time practices (Recommended)

B) No, skip the resiliency rules for this intent

X) Other (please specify)

[Answer]:

## Recording the answer

`python3 <skill>/scripts/aidlc.py audit EXTENSION_DECIDED extension=resiliency enabled=<yes|no>`, then the `## Extensions` row:
`| resiliency | yes or no | <timestamp> |`. Follow `references/extensions/_template/_template.opt-in.md` for the details.
