# Code Analysis Guide

For reverse-engineering an existing repository (the scan for the reverse-engineering stage). The output is a picture of what is there, with evidence, not a judgement on it.

## Find the build system and runtime

Look at the project root and common subfolders for these markers:

| File | Build system | Language |
|------|--------------|----------|
| `package.json` | npm, yarn or pnpm | JavaScript or TypeScript |
| `tsconfig.json` | TypeScript compiler | TypeScript |
| `requirements.txt`, `pyproject.toml`, `setup.py` | pip, poetry or setuptools | Python |
| `Cargo.toml` | Cargo | Rust |
| `go.mod` | Go modules | Go |
| `pom.xml` | Maven | Java or Kotlin |
| `build.gradle`, `build.gradle.kts` | Gradle | Java or Kotlin |
| `Gemfile` | Bundler | Ruby |
| `*.csproj`, `*.sln` | dotnet | C# |
| `Makefile` | make | any |
| container build file, or a multi-container compose file | container build | containerised |
| `serverless.yml`, `template.yaml` | serverless framework or SAM | functions |
| infrastructure-framework configuration file | infrastructure as code | infrastructure |

## Identify frameworks from imports and configuration
- React: component imports, `.jsx` or `.tsx` files.
- Next.js: its config file, `pages/` or `app/` folders.
- Express: `app.get`, `app.post` and `app.use` calls.
- FastAPI: `from fastapi import`, route decorators.
- Django: `settings.py` with `INSTALLED_APPS`, `urls.py`, `models.py`.
- Spring Boot: the application annotation and `application.properties` or `.yml`.
- Rails: `config/routes.rb`, `app/controllers/`.

## What to skip

Read the repository's ignore files and leave out what they ignore. Also skip generated and installed content that nothing ignores:
- build output: .NET `bin/` and `obj/` beside a project file (and `out/` from a publish), `dist/`, `build/`, `target/`, `coverage/`, and compiled files (`*.dll`, `*.pdb`, `*.class`, `*.pyc`);
- dependencies: `node_modules/`, `.venv/`, `venv/`, `vendor/`, and NuGet's `packages/` beside a solution file;
- tool caches: `.vs/`, `.idea/`, `.gradle/`, `__pycache__/`, `.pytest_cache/`, `.next/`.

Decide from the files next to a folder, not by opening it. The same names can hold hand-written code: a Node `bin/www` script, a `bin/` folder of Rails scripts, an `adapter/out/` package in a hexagonal layout, or a monorepo `packages/` folder named in its workspace configuration. Open one file to decide only when nothing beside the folder tells you. A folder the brief names to scan is source, whatever sits beside it.

List every folder you skip under "Left out" in the scan notes. It is not "skimmed only".

## Classify source files
Every source file that is not skipped falls in one class:
- model or entity (data structures, schemas, transfer objects);
- controller or handler (routing, input parsing, response formatting);
- service or use case (business logic, coordination);
- repository or data access (queries, persistence);
- utility or helper;
- configuration (settings, environment, dependency wiring);
- middleware (authentication, logging, error handling in the request pipeline);
- test (unit, integration, fixtures, factories);
- migration (schema or data changes);
- static asset (templates, stylesheets, images).

## Dependency graph
For each source file, record: its direct imports, the symbols it exports, the third-party packages it uses, and any circular references (flag them). Build an adjacency list, `file -> [dependencies]`.

## Quick quality assessment
Rate each good, fair or poor:
- naming clarity;
- function size (under about 30 lines, one job);
- error handling (caught, logged, propagated);
- test presence on the critical paths;
- duplication;
- dead code (unused imports, unreachable branches, commented-out blocks).

## API inventory
For each endpoint or operation: method and path (or operation name), request parameters (path, query, body, headers), response shape and status codes, authentication and authorisation, rate limits, and the middleware chain.

## Technical debt signals
- TODO, FIXME and HACK comments: count them and sort them by category.
- Suppressed lint warnings (disable comments, noqa markers, suppression annotations).
- Hard-coded credentials, URLs or magic numbers.
- Conditionals nested more than three levels deep.
- God files over about 500 lines with several responsibilities.
- I/O calls with no error handling.
- Dependencies more than one major version behind.

Report each signal with its file and line. A signal is a lead for the next stage, not a verdict.
