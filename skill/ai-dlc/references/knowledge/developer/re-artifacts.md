# Reverse-Engineering Artifact Templates

The reverse-engineering stage writes the code knowledge base for one repository. The stage file (`references/stages/inception/reverse-engineering.md`) defines where the files go, the snapshot and the publish step. This file defines what each file contains.

## Required artifacts

Nine files, under the repository's knowledge folder:
1. `business-overview.md`: the business domain, the purpose and the key functions.
2. `architecture.md`: the architecture, patterns, component relationships, with diagrams.
3. `code-structure.md`: package and module layout, file classes, code patterns.
4. `api-documentation.md`: external and internal interfaces, endpoints and contracts.
5. `component-inventory.md`: every component, with its responsibilities and dependencies. Headings name the components exactly, so later stages can match them.
6. `technology-stack.md`: languages, frameworks and libraries, with versions.
7. `dependencies.md`: external dependencies and cross-package dependencies.
8. `code-quality-assessment.md`: test coverage, linting, pipelines, documentation quality, technical debt.
9. `reverse-engineering-timestamp.md`: when the scan ran and against which commit, plus the scope of analysis.

## Developer scan (per run)

```markdown
## Developer Code Scan Results

### Scan coverage
- **Analysed deeply**: repository paths actually read, one per line.
- **Skimmed only**: areas noted at folder level.
- **Left out**: folders skipped under the code analysis guide (build output and similar), one per line.

### Packages found
- <package> — <type> — <language> — <purpose>

### Build system
- **Type**: <build system>
- **Configuration files**: <list>
- **Build dependencies**: <package -> package>

### APIs discovered
- <API type> — <location> — <number of endpoints or methods>

### Frameworks and libraries
- <name> — <version> — <purpose>

### Test coverage
- **Test folders**: <list>
- **Test frameworks**: <list>
- **Coverage configuration**: present or absent

### Code quality indicators
- **Linting**: <tool and configuration location>
- **Pipeline files**: <list>
- **Documentation**: <readme presence, quality of documentation comments>

### Technical debt signals
- <signal, with location>

## Handoff summary
- **Finding most relevant to the active intent**: <with file and line evidence>
- **Risks and follow-up**: <facts the architect or next stage must keep; "None" if absent>
```

## Architecture synthesis

```markdown
## Architecture analysis

### System overview
<what the system is>

### Architectural style
<monolith, services, functions or hybrid, with evidence>

### Component relationships
<a diagram of component interactions>

### Data flow
<how data moves through the system>

### Key design decisions
<notable choices and what they imply>

### Improvement opportunities
<where the architecture could be strengthened>

## Interaction diagrams
<sequence or flow diagrams of the key business transactions across components>
```

Diagrams use simple flowchart or sequence syntax, and each one is followed by a short text description. No diagram tool is available to check the syntax, so read each diagram back before you publish it.

## Run record and scope

Begin `reverse-engineering-timestamp.md` with:

```markdown
# Reverse Engineering Timestamp

## Run Record
- Date: <ISO-8601 date of this run>
- Commit: <the commit the snapshot was taken from, or "unknown">
```

End it with a scope block, filled from what the scan actually covered, not what it intended to cover:

```yaml
kind: partial            # full only when the scan read the whole repository deeply
intent: <active intent slug>
analysed:
  paths:                 # repository-relative; folders end with /; the root "./" only for a full scan
    - <path>
  components:            # names exactly as in component-inventory.md
    - <component>
shallow:
  paths:                 # areas only skimmed; a list with nothing in it is written paths: []
    - <path>
```

Rules:
- `kind: full` only when the whole repository was read deeply; then `analysed.paths` includes `./`. Otherwise `kind: partial`, and `./` does not appear.
- Folders the scan left out do not go in `shallow.paths`.
- A full rescan replaces all nine files. A focused rescan updates the prose for the area it covered and keeps the rest.
- Record what this run analysed. Do not claim earlier coverage the run did not repeat.
- Paths in the block should fall inside the snapshot taken before the scan. If the scan reads a path outside it, take a new snapshot and rerun the scan over the wider set.
