# DevSecOps Pipeline Patterns

Put security into every stage of the delivery pipeline. Find problems early, and enforce the important checks with automated gates.

## Principles
- Detect early: in the editor, at commit time and in continuous integration, not after deployment.
- Early stages warn; later stages enforce with gates.
- Treat findings like defects: track them, rank them, fix them in the normal cycle.
- Security is shared. Give developers the tools and the training; do not make security a separate gate people go around.

## Scan types

**Static analysis (SAST)**: reads source without running it. Run it on every change request. Block merges on critical and high findings; warn on medium. Keep an exceptions file for accepted risks, each with a reason and an expiry date. Pattern-based rules are good for enforcing team standards.

**Dynamic analysis (DAST)**: sends crafted requests to a running application. Run it against a test or temporary environment, never production, after deployment to that environment. It finds different classes of problem from SAST, so use both.

**Dependency scanning**: checks third-party and transitive libraries for known vulnerabilities. Run on every build. Fail the build on critical vulnerabilities with a known exploit. Produce a software bill of materials for supply-chain traceability. Update dependencies at least monthly, with automation where possible.

**Infrastructure-as-code scanning**: checks definitions for misconfiguration before deployment: overly broad access policies, unencrypted storage, open network ports. Run it before any template generation or deployment step. Fail on high findings. Write exceptions in code, with a justification comment, not out of band. Where the tooling allows, enforce the rules at definition-validation time.

**Secret detection**: stops credentials entering source control.
- A pre-commit hook on each developer machine.
- A scan in continuous integration as a backstop.
- If a secret is committed: revoke it, rotate it, then clean the history.
- Store secrets in a secrets manager or a parameter store, never in code or in environment files that are committed.

**Container image scanning**: checks operating-system and language packages in images. Scan on push and again before deployment. Block images with critical findings. Use minimal base images. Rebuild and rescan weekly to catch newly disclosed vulnerabilities.

## Gates

| Stage | Gate | Action on failure |
|-------|------|-------------------|
| Commit | Secret detection | Block the commit |
| Change request | Static analysis | Block the merge on critical or high findings |
| Build | Dependency scan | Fail on critical findings with a known exploit |
| Build | Infrastructure-as-code scan | Fail on high findings |
| Staging | Dynamic scan | Block promotion to production |
| Before production | Image scan | Block on critical findings |
| After deployment | Continuous scan | Alert and open a ticket |

Waivers are time-limited, need security approval, and expire automatically.

## Anti-patterns
- Scanners that run but whose findings nobody reads.
- Gates that everyone waives.
- Secrets in a test fixture that is copied into the real configuration.
- Exceptions with no owner and no expiry.
