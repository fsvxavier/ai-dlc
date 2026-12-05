# Testing Guide

## Test pyramid
Roughly: end-to-end about 5 percent (slow, costly, high confidence); integration about 20 percent (cross-component); unit about 75 percent (fast, isolated, high volume).

### Unit tests
- One function, method or class, in isolation.
- External dependencies replaced (database, network, file system).
- Run in milliseconds, on every commit.
- Target: every public function with non-trivial logic.
- Name: `<function>_<scenario>_<expected result>`.

### Integration tests
- Two or more components together, with real dependencies where practical (a test database, a local queue).
- Run in seconds, on every change request.
- Target: API endpoints, service-to-repository interaction, message flows. Focus on the contracts between components.

### End-to-end tests
- A complete user workflow through the whole stack, on a deployed or containerised environment.
- Run in minutes, before release.
- Target: critical business workflows only (sign-in, core create-read-update-delete, payment). Keep to about 20 to 30. More than that usually means integration coverage is missing.
- A browser workflow counts as end to end only when it runs in a real browser engine. A journey run in a server-side DOM emulator is an integration test, however much of the app it assembles: it misses native browser behaviour, for example a `fetch` that fails when called without its `window` receiver.

## Other test types

Performance:
- **Load**: expected concurrent users for a sustained period; sets the baseline.
- **Stress**: raise the load until it fails; finds the breaking point.
- **Soak**: sustained load for hours; finds leaks and connection exhaustion.
- Measure p50, p95, p99 response time, throughput, error rate and resource use.

Security:
- Static analysis of source; dynamic testing of the running application (injection, cross-site scripting, authorisation bypass); dependency scanning against vulnerability databases. Run them in the pipeline as a blocking gate.

Contract:
- Consumer-driven contracts: the consumer records what it expects, and the provider verifies it independently. Each team runs them in its own pipeline. Essential for services built by several teams.

Accessibility:
- Automated checks for WCAG violations in continuous integration; manual keyboard and screen-reader walkthroughs before release.

## Test volume by strategy

| Strategy | Per component | Types | Typical total |
|----------|---------------|-------|---------------|
| Minimal | One per requirement, plus a happy-path floor | Unit | 5 to 15 |
| Standard | 5 to 8 | Unit and integration | 20 to 50 |
| Comprehensive | 10 to 15 | Unit, integration, end to end, performance, security | 50 to 100 or more |

Minimal is requirement-driven and unit-only, so the pyramid does not apply. Standard and Comprehensive are per component, and the pyramid proportions apply inside that set. These are soft guides: security-critical code may need more than its depth implies.

## Test case template

```
Test ID: TC-<NNN>
Requirement: <FR or NFR identifier>
Title: <name>
Priority: <P0, P1, P2>
Type: <unit, integration, end-to-end, performance, security>
Preconditions: <setup>
Steps:
  1. <action>
Expected result: <a verifiable outcome>
Cleanup: <teardown>
```

## Quality gates

Gate 1, before merge: unit tests pass; no new lint warnings; coverage does not fall; no high or critical security finding.

Gate 2, after merge to the main branch: integration and contract tests pass; performance has not regressed by more than 10 percent.

Gate 3, before release: end-to-end tests pass on staging; automated accessibility checks pass; no open P0 or P1 defects; stakeholder sign-off.

## Coverage-ignore pragmas

Coverage-ignore pragmas exclude code from measurement. Their syntax depends on the coverage provider, and an unrecognised pragma can leave the code in the report. Apply an exclusion only when it is justified and the project's testing requirements allow it.

1. **Test reachable behaviour; remove only proven dead code.** Defensive checks that can run need tests. Remove or restructure unreachable code only when that keeps the required behaviour, validation and error handling.
2. **Use the project's actual provider.** If an unreachable defensive branch must stay and an exclusion is allowed, find the coverage provider from the test configuration and the dependencies. Use the syntax documented for that provider and its installed version, and record why the exclusion is justified.
3. **Do not guess, and do not weaken targets.** If the provider or its syntax cannot be determined, leave the code unannotated and raise the question. Keep the coverage scope and thresholds as they are.
4. **Verify each new or changed exclusion.** Run the configured coverage command through the project's real build and test pipeline during this work, then read the freshly generated report. Confirm the exclusion removes the intended code. Matching the documented syntax does not prove the pipeline honoured it.
5. **Record evidence and gaps.** Note the provider, the command, the report location and the reason in the test results. If a pragma has no effect, check the provider configuration and build transforms, then fix the mismatch or restructure the code. If the command cannot run, record the effect as unverified. Never lower a threshold or widen an exclusion to pass a gate.

## Test data
- Factories with sensible defaults, overridden per test.
- Fixtures for static reference data loaded before the suite.
- Builders for complex scenarios.
- Synthetic data for performance tests, at realistic volume and distribution.
- Each test owns its data. No shared mutable state.
- Clean up after each test; roll back database transactions where you can.

## Defect report template

```
Defect ID: BUG-<NNN>
Severity: <Critical, High, Medium, Low>
Component: <affected component>
Summary: <one line>
Steps to reproduce:
  1. <step>
Expected: <what should happen>
Actual: <what happens>
Environment: <operating system, browser, version, configuration>
Evidence: <logs, screenshots, error text>
```
