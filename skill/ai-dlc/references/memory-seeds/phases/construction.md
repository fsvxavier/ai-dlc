# Construction Phase Guardrails

These rules apply to every stage whose `phase: construction` declares this phase layer. They sit between the org layer and
the stage files. Precedence, least to most specific: org, team, project, phase; the most specific non-empty layer wins per topic,
and the org Mandated and Forbidden rules always apply.

## Code Completeness

- Generate complete, runnable files. No partial implementations and no placeholder stubs, unless a stub is marked TODO with a reason.
- Every generated module runs on its own, or documents what it depends on.
- Leave no unresolved import, missing type definition or broken reference.

## Error Handling

- Handle errors at every integration boundary: API calls, database operations, file input and output, external services.
- Surface each error to the caller or record it in a log. A silent failure is a defect.
- Separate recoverable errors (retry or fall back) from fatal ones (fail fast).

## Testing Standards

- Test files cover the happy path and at least two error or edge cases.
- Tests run without manual setup beyond the documented prerequisites.
- A test that passes whatever the code does is a defect. Remove it or make it check something.

## Security

- Never hardcode a credential, an API key or a secret. Read it from an environment variable or the secret store.
- Validate and sanitise every input at a system boundary.
- Flag any code that bypasses an authentication or authorisation check.

## Corrections
