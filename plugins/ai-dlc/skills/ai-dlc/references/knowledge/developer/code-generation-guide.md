# Code Generation Guide

## Choosing an implementation pattern

| Pattern | Use when | Avoid when |
|---------|----------|------------|
| Repository | Hiding data access, several storage back ends | One database and plain CRUD only |
| Service layer | Coordinating business logic across several repositories | The logic fits in one model method |
| Factory | Object creation with real conditional logic | A plain constructor is enough |
| Strategy | Behaviour that varies at runtime (payment methods, notification channels) | Only one algorithm exists |
| Observer or event | Side effects (email, logging, cache refresh) kept out of the core logic | Every handler must answer synchronously |
| Middleware or pipeline | Cross-cutting concerns (authentication, logging, validation, rate limiting) | A single-purpose request handler |
| Adapter | Wrapping an external API or SDK behind a stable internal interface | Internal code with no external dependency |

## Matching the codebase
1. Scan the existing code for conventions before writing anything.
2. Match the import style (named or default, absolute or relative).
3. Follow the directory layout.
4. Use the project's error-handling pattern.
5. Match the naming style (camelCase, snake_case, PascalCase).

## Checklists

Web API endpoint:
- route with method and path;
- request validation (path, query, body);
- authentication and authorisation;
- service call with error handling;
- response with the right status code;
- error response in the project's standard envelope.

Database model:
- schema with field types and constraints;
- indexes for queried fields and foreign keys;
- created and updated timestamps where they apply;
- soft delete if the requirements ask for it;
- a migration for every schema change;
- seed data for development and tests where useful.

Generate for an entity only when an upstream artifact or the approved plan names it. Anything else goes back into the plan first; it is not added silently.

## Modifying existing code (the usual case)

Before writing:
1. Map the change surface: every file the change touches.
2. Trace the call chain from entry point to persistence.
3. Find the existing tests that cover the area.
4. Note the conventions in the surrounding code.

Rules:
- Match the surrounding style exactly, even if you prefer another.
- Do not refactor unrelated code in the same change.
- Keep existing signatures; add optional parameters with defaults.
- Give new configuration a backward-compatible default.
- Update the tests that cover changed behaviour, and add tests for new behaviour.

Common pitfalls:
- renaming or moving a file that others import;
- changing a return type without updating every caller;
- adding a required parameter to a public interface;
- changing a shared utility without checking all its consumers;
- forgetting the migration for a schema change.

## Coverage exclusions

Before adding a coverage-ignore pragma, follow the guidance in `../quality/testing-guide.md` (section "Coverage-Ignore Pragmas"). Check each new or changed exclusion during this work; do not assume a later stage will check it. Record the provider you chose and why, the coverage command you ran, its observed effect and where the report is. If coverage cannot run, record the effect as unverified.

## Test design

Use the arrange, act, assert structure.

| Unit type | Test focus |
|-----------|-----------|
| Service or use case | Business logic, edge cases, error handling |
| Controller or handler | Request parsing, response format, status codes, authorisation |
| Repository | Query correctness, against an in-memory store or a disposable test database |
| Utility | Input and output mapping, boundary values, null handling |
| Middleware | Pass-through, rejection conditions, header changes |

Test data:
- Build fixtures from the project's own types, schemas and contracts (model types, the API schema, migrations, sample data). Check each fixture against the schema, so the test fails when the real shape changes.
- A stub returns the shape the real dependency returns.
- An error-path test starts from a valid value and changes only the field under test.
- Use factories for complex objects, not raw literals.
- Keep fixtures isolated per test; no shared mutable state.
- Name variables for their purpose: `expiredToken`, `adminUser`, `emptyCart`.

## Code quality standards
- Functions: at most about 30 lines (tests excluded); one job each; at most three parameters, or an options object; guard clauses to avoid deep nesting; pure where practical.
- Errors: fail fast at entry; typed errors for domain failures; never swallow an exception silently; add context when you propagate; separate retryable from fatal.
- Names: verb plus noun for functions (`createUser`); `is`, `has` or `should` for booleans; plural for collections; UPPER_SNAKE_CASE for true constants; no abbreviations beyond the universal (`id`, `url`).
- Files: one primary export each; group by feature, not by technical layer; tests next to the source or in a mirrored test folder; index files only for public re-exports.

## Automation-friendly markup
Give every interactive element a stable test hook (a `data-testid`-style attribute):
- required on buttons, inputs, links, form controls, dialogs, menus, tabs and other interactive containers, including hidden inputs that a button triggers;
- lowercase kebab-case, `{component}-{role}`, for example `login-form-submit-button`;
- stable across changes: no dynamic values, no indexes such as `button-3`;
- group related elements under a container hook, such as `user-table` wrapping `user-table-row-<id>`.

## Anti-patterns
- Writing code before the upstream artifact exists.
- Generating a whole layer "for later".
- Catching a broad exception at the bottom of every function.
- Hard-coded secrets, URLs or configuration.
- Constructing dependencies inside a class instead of receiving them.
