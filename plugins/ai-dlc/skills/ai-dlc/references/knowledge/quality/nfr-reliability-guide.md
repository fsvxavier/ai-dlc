# NFR Reliability and Observability Guide (Quality View)

This is the quality-side view of the reliability and observability requirements. The full guide is in the devsecops knowledge folder (`../devsecops/nfr-requirements-guide.md`). Use this file when you check, during the NFR and build-and-test stages, that the stated targets can be measured and tested.

## What to check
- Every reliability target has an SLI with a measurement method, and a window.
- SLOs are stricter than any external SLA they support.
- Recovery objectives (RTO and RPO) are stated, and there is a test that exercises them.
- Each log level, metric and trace requirement is produced by the code under test. Add a test for at least one emitted signal per critical path.
- Alerts have a runbook and an owner, and fire on symptoms.
- No personal data, credentials or tokens appear in logs. Test this with the same fixtures used for the functional tests.

## Test-side obligations
- Trace context passes across each service boundary: test it with a request that crosses two boundaries.
- Sampling behaves as stated (all errors kept, normal traffic sampled).
- Log retention and level policies match the requirement: check the configuration in code, not only in documentation.

## Anti-patterns
- A reliability target with no test that could fail.
- An alert that no test has ever triggered.
- Observability asserted in documentation but not in the code under test.
