# Test Strategy Patterns

How to build a test strategy that balances confidence, speed and maintainability.

## Pyramid
1. **Unit** (base, about 70 percent): single functions, classes or modules, in isolation. Fast, deterministic, run on every commit.
2. **Integration** (middle, about 20 percent): service and database, service and service, producer and consumer. Use real dependencies where practical: containerised databases, local emulators.
3. **End to end** (top, about 10 percent): complete workflows through the full stack. Slow and brittle, so keep them few and on the critical paths.

Anti-pattern: the inverted pyramid, mostly manual or end-to-end tests with few unit tests. It gives slow feedback and flaky pipelines.

## Test doubles

| Type | Purpose |
|------|---------|
| Mock | Verify an interaction: was this called, with these arguments? |
| Stub | Return fixed data; no interaction check |
| Fake | A working but simplified implementation, such as an in-memory store |
| Spy | Wrap the real object and record calls while it runs |

Prefer stubs to mocks, so tests are less tied to implementation. Use fakes or emulators for integration tests to gain realism. Do not mock what you do not own: wrap third-party libraries behind your own interface and mock that.

## Test data
- Build data from the project's own types, schemas or contracts, or check it against them, so a fixture never has a shape the real code does not produce. An error-path test starts from a valid value and changes only the field under test.
- Factories or builders for objects; each test sets up its own data.
- Roll back database transactions after each integration test, or truncate tables in setup.
- Keep a seed script for local development and CI.
- Mask or synthesise personal data in test environments. Never copy production data without anonymising it.

## Contract testing
- The consumer records the requests it makes and the responses it expects.
- The provider verifies those contracts in its own pipeline.
- Each side deploys on its own schedule.
- Essential in service architectures where a full integration environment is impractical.

## Property-based testing
State properties that must hold for all valid inputs, not single examples: "encoding then decoding returns the original", "sorting twice changes nothing", "the output has as many items as the input". It finds edge cases that example tests miss, such as empty strings, negative numbers and Unicode.

## Mutation testing
The tool makes small changes to the source and checks whether tests fail. A surviving change marks a gap in the assertions. Use it on critical modules only; running it across a whole codebase is expensive.

## Coverage
- Line coverage: baseline 80 percent.
- Branch coverage: more meaningful than line coverage.
- Mutation score: the strongest signal, and the most costly.
- Coverage is necessary but not sufficient. Full coverage with weak assertions catches nothing.
- Enforce a threshold in continuous integration and fail the build when coverage drops.

## Continuous integration
- Unit tests on every push; merges gated on green.
- Integration tests on each change request and nightly.
- End-to-end tests nightly or on release branches; do not block every change on them.
- Run suites in parallel to keep feedback under about ten minutes.
- Publish results as annotations on the change request.
- Track flaky tests. Quarantine or fix them within one sprint.

## Anti-patterns
- High coverage with no meaningful assertions.
- Shared fixtures that make tests order-dependent.
- Tests that depend on the clock, the network or random data without control.
- A flaky test that is ignored.
