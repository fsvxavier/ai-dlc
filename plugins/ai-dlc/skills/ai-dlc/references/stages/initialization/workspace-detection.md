---
slug: workspace-detection
phase: initialization
order: "0.2"
execution: ALWAYS
condition: Scans and classifies workspace — auto-proceeds (no approval gate)
lead_agent: conductor
support_agents: []
mode: inline
produces: []
consumes: []
requires_stage:
  - workspace-scaffold
sensors: []
scopes:
  - enterprise
  - feature
  - mvp
  - poc
  - bugfix
  - refactor
  - infra
  - security-patch
  - classic
  - workshop
  - express
  - lean
inputs: none (scans filesystem)
outputs: workspace classification (greenfield or brownfield) and technology stack, recorded under Project Information in aidlc-state.md
---

# Workspace Detection

Classify the workspace as greenfield (new) or brownfield (existing code), and
record the languages, frameworks, build system and test tooling in the intent
state. The rules in Step 3 decide the classification.

## When it runs

Always, after workspace-scaffold. It has no approval gate and no skip rule.

## Inputs

- The workspace root (the project folder the agent works in).
- The request text, which may name the project type (brownfield or greenfield).

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=workspace-detection`
   and set `Active stage` to `detecting workspace` in `aidlc-state.md`. Stage
   Progress does not exist yet, so the marking is recorded in audit only;
   state-init writes the stage lines.
2. Scan the workspace. Look at top-level files and the known source directories
   (`src/`, `app/`, `lib/`, `pages/`, `components/`, `tests/`). Skip these:
   - tool install directories (`.claude/`, `.kiro/`, `.codex/`, `.opencode/`, `.cursor/`) and any
     root file the AI-DLC installer copied in whole,
   - `aidlc/` (the AI-DLC record tree),
   - `node_modules/`, `.git/`, `dist/`, `build/`, `.next/`, `target/`, `vendor/`.

   Signals to look for:
   - directory structure (top-level and key subdirectories),
   - configuration files (`package.json`, `pom.xml`, `build.gradle`, `Cargo.toml`, `pyproject.toml`, etc.),
   - build system files (`Makefile`, `Dockerfile`, compose files, CI/CD configs),
   - package and dependency files (lock files, vendor directories),
   - source code directories and their languages,
   - repo metadata (`.gitmodules` submodule declarations),
   - test infrastructure (test directories, test config, coverage config),
   - documentation (README, `docs/`, `wiki/`).

   Nested projects: when no top-level signal below fires, look at container
   directories up to three levels below the root (skip hidden directories,
   symlinks, sample and documentation directories). Each container that holds
   brownfield signals counts as a nested root; record its relative path. Do not
   look deeper below a hit. When the root already has a source signal, skip
   this step.
3. Classify the project using these rules:
   - **Brownfield** if ANY of these is present: source files in a recognized
     language (including scripts such as `.sh` and `.ps1`, and infrastructure
     code such as declarative templates and infrastructure modules; a dependency lock file for infrastructure tooling does not count);
     application framework configuration (`next.config`, `vite.config`,
     `angular.json`, etc.); a package manifest with application dependencies;
     application source directories (`src/`, `app/`, `lib/`, `pages/`,
     `components/`); a `.gitmodules` file with at least one submodule path.
   - **Greenfield** only if ALL of these hold: no source files in a recognized
     language, no application framework configuration, no package manifest or a
     manifest with only scaffolding and dev tooling, and no application source
     directories.
   - These do NOT make a project brownfield: README, `.gitignore`, LICENSE,
     editor configs, empty directories, CI/CD boilerplate without application
     code, tool install directories, `aidlc/`, and installer-written root files.
4. Verify the classification with the person when the request says it. The
   person's word wins over the scan:
   - If the request names the type, use it and still fill in languages,
     frameworks and build system from the scan.
   - If the person later says in their own words that the work is on existing
     code, or is a new project (for example a scaffold they intend to treat as
     new), change the type to match their words. Set `Project Type` and
     `Project Type Source: you` in `aidlc-state.md`, and record it with
     `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED topic=project-type value=<type> source=you`.
     Never record a person's answer as a scan result.
   - If the scan called the work new and the folder later gains code, ask the
     person once whether it is brownfield or greenfield, using a questions file
     under `references/protocol/questions.md`. Record the answer as theirs.
5. Identify the technology stack from the scan and record it under
   `Project Information` in `aidlc-state.md`, as lines beside `Project Type`
   and `Project Type Source`:
   - **Existing Code**: Yes or No,
   - **Programming Languages**: primary and secondary,
   - **Frameworks**: web frameworks, libraries, UI toolkits,
   - **Build System**: build tools, task runners, package managers,
   - **Test Infrastructure**: test frameworks, coverage tools, runners,
   - **Project Structure**: Monolith, Microservices, Library or Empty,
   - **Workspace Root**: the absolute path of the workspace root,
   - **Reverse Engineering Needed**: Yes when the project is brownfield and the
     space's `codekb/<repo>/` store has no artifacts for it; otherwise No. When
     artifacts exist, the reverse-engineering stage decides whether they are stale.

   For lint, test and build, record the command you found, or `not available`
   when none is found. Do not guess a command and do not install any tool. The
   person answers the open toolchain questions in later stages.
6. If `.gitmodules` declares submodules whose folders are empty, relay this to
   the person verbatim: run `git submodule update --init --recursive` before
   reverse engineering, since that stage needs the code on disk. Do not run the
   command yourself. This is advisory and does not stop the stage.
7. Record the result: run `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=workspace-detection project_type=<type>`.
   The stack summary stays in the state file. As in step 1, this stage's
   `[x]` mark is written by state-init when it populates Stage Progress.
8. Continue automatically to state-init. Do not wait for the person.

## Artifacts

No separate document. The result lives in `aidlc-state.md`, under `Project Information`:

- `Project Type` and `Project Type Source` (`workspace scan` or `you`),
- the stack lines: existing code, languages, frameworks, build system, test
  infrastructure, project structure, workspace root, reverse-engineering need,
  and any nested roots.

Application code lives in the workspace root, never under `aidlc/`.

## Sensors

None. The result is structured state, not agent-authored markdown, so no
document sensor applies.

## Learn

Initialization stages have no approval gate, so the learnings step does not
apply here.

## Completion message

No gate. Say the classification in one line, for example
`Workspace classified as brownfield (Python, Flask, pytest).`, then continue to
state-init without waiting. If the submodule relay applies, include it verbatim
in that message.
