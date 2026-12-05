Load when: the property-based testing extension is enabled in the state's Extensions table, and a stage in the Stage applicability table below runs
# Property-based testing extension: PBT rules

## Overview

These rules make code with identifiable properties tested by property-based techniques. A property is an invariant that must hold
for every valid input. A property-based test generates many inputs, looks for a counterexample, and shrinks any failure to a minimal
case. The rules complement example-based tests; they do not replace them.

## Enforcement

- Every rule is blocking, unless the person chose the partial mode in the opt-in. In partial mode only PBT-02, PBT-03, PBT-07, PBT-08
  and PBT-09 are blocking; the other rules are reported as advisory findings in the gate message.
- The partial mode is recorded with `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=requirements-analysis question_kind=extension-mode decision=partial`.
- Judge each rule per stage (or per unit) as `Met`, `Not Met` or `N/A`. A unit with no business logic records `No PBT properties identified`
  with a reason; that is not a finding.
- A `Not Met` blocking rule follows `references/protocol/sensors.md` (section "Extension rules (blocking)").

## Stage applicability

| Stage | Rules | When |
|---|---|---|
| `functional-design` | PBT-01, PBT-06 | Each unit's testable properties are listed by category; stateful components are identified. |
| `nfr-requirements` | PBT-09 | The property-based testing framework is named in the tech stack decisions. |
| `code-generation` | PBT-01 to PBT-10 | The plan lists the property tests (PBT-01 applies at planning). Generated tests include them beside the example tests. |
| `ci-pipeline` | PBT-08 | The pipeline runs the property tests and logs the seed. |
| `build-and-test` | PBT-08, PBT-09 | Test instructions show how to run the property tests and replay a seed. |

## Rule PBT-01: Property Identification During Design

**Rule**: Every unit with business logic, data transformations or algorithms is analysed for testable properties during functional design.
Each property is put in one of these categories: round-trip, invariant, idempotence, commutativity, oracle, induction, or easy verification
(a result that is hard to compute and easy to check). The properties are written in the unit's design and carried into code generation
as test requirements.

**Verification**:
- The functional design has a "Testable Properties" section that lists the properties for each component.
- Each property names one category.
- A component with no property says `No PBT properties identified` and gives a reason.
- The code-generation plan refers to the property list.

## Rule PBT-02: Round-Trip Properties

**Rule**: Every operation with a logical inverse has a property test for the round trip. This covers serialisation and deserialisation,
encoding and decoding, parsing and formatting, encryption and decryption (where the key is available), and the write and read of a data
transformation layer. The test generates valid inputs with a domain generator (PBT-07) and checks that the round trip returns the original.

**Verification**:
- Every serialisation pair has a round-trip property test.
- Every encoding pair has one.
- Every parse and format pair has one, or documents why the transformation is lossy.
- The inputs are generated, not fixed examples.
- A lossy transformation states its tolerance and is tested within it.

## Rule PBT-03: Invariant Properties

**Rule**: A function with a documented invariant has a property test that checks the invariant over generated inputs. Common invariants
are size preservation, element preservation, ordering, range constraints, type preservation and business rules (for example, a balance
never goes negative after a valid transaction).

**Verification**:
- Each documented invariant has a property test.
- The inputs include boundary values.
- Business-rule invariants from the functional design are covered.
- The invariant tests check the general rule, not the same cases as the example tests.

## Rule PBT-04: Idempotency Properties

**Rule**: Every operation that is documented or required to be idempotent has a property test that `f(f(x))` equals `f(x)` for generated
inputs. This covers idempotent endpoints, normalisation and sanitisation, cache population, deduplication, configuration application, and
message processing under at-least-once delivery.

**Verification**:
- Each operation documented as idempotent has a test of `f(f(x)) = f(x)`.
- The generators produce domain values, not only primitives.
- For stateful operations, the test compares the observable state after one and after many applications.

## Rule PBT-05: Oracle and Model-Based Testing

**Rule**: Where a reference implementation, a simpler model or a known-correct algorithm exists, a property test compares the system under
test with it. This covers optimised code that replaces a brute-force version, refactored code that replaces a legacy version, concurrent
code compared with a sequential one, and custom versions of well-known algorithms.

**Verification**:
- A reference exists, or can be written simply, and an oracle test is present.
- The inputs cover normal, boundary and adversarial cases.
- Equality is defined: exact, structural, or a documented tolerance.
- When no oracle exists, the rule is `N/A` with a reason.

## Rule PBT-06: Stateful Property Testing

**Rule**: Components that hold mutable state are evaluated for stateful property tests. The test generates sequences of valid commands,
runs them against the system and against a simple model, and checks that the observable state matches after every command. This covers
caches, state machines, queues, sessions and business objects whose result depends on earlier operations.

**Verification**:
- Each stateful component is identified in the functional design, with a stateful test or a reason it has none.
- A simple model of the state is defined.
- The command generators produce valid sequences with realistic parameters.
- Invariants are checked after each command, not only at the end.
- Sequences of several lengths are tested, including the empty sequence.

## Rule PBT-07: Generator Quality

**Rule**: Property tests use domain generators that produce realistic, structured values, not only primitive types. A domain object (for
example a user, an order or a transaction) has a generator that respects its business constraints: valid formats, positive amounts, valid
date ranges. Numeric generators are bounded where the domain is bounded. Generators include boundary values (empty collections, zero,
maximum values, Unicode text) among the normal ones. Shared generators live in one reusable place.

**Verification**:
- No property test uses only a primitive generator for a domain-typed parameter.
- Each domain object used in a property test has a generator.
- Generators respect the documented constraints.
- Generators are defined once and reused across test files.

## Rule PBT-08: Shrinking and Reproducibility

**Rule**: Every property test supports shrinking and reproducible runs. The framework's shrinking is not disabled unless there is a documented
technical reason. Each run records its seed, and a failure prints the seed and the shrunk input so the case can be replayed. Continuous
integration runs the property tests, either with a fixed seed or with the seed logged on every run. A flaky failure is investigated, not retried
until it passes.

**Verification**:
- The framework's shrinking is enabled.
- A failure's output includes the seed and the minimal failing input.
- The pipeline logs the seed on every property-test run, or uses a fixed seed.
- No property test is excluded from the pipeline without a documented reason.
- Flaky failures are tracked and investigated.

## Rule PBT-09: Framework Selection

**Rule**: The project selects a property-based testing framework for each language it uses in testable code. The framework supports custom
generators, automatic shrinking, seed-based reproducibility and the project's existing test runner. The choice is recorded in the tech stack
decisions and added to the project dependencies.

**Verification**:
- A framework is named in the tech stack decisions for each language with testable code.
- The framework is in the project's dependency manifest.
- The framework supports custom generators, shrinking and seeds.

## Rule PBT-10: Complementary Testing Strategy

**Rule**: Property tests complement example-based tests. Each critical business scenario in the requirements has an explicit example test,
even when a property test covers the same rule. A critical path is never tested only by property tests. When a property test finds a
failure, its shrunk minimal case becomes a permanent example regression test. Property and example tests are labelled apart, in separate
files or clearly named functions.

**Verification**:
- Each critical path has at least one example-based test.
- No critical feature is covered only by property tests.
- Test files or names separate the two kinds.
- Each failure found by a property test has a regression example.

## Blocking findings

See `references/protocol/sensors.md`, section "Extension rules (blocking)". Each finding names its rule ID, for example
`PBT-08`, in the gate message under `PBT Findings`.
