Load when: the person asks for an outcomes pack, a handover document, or a written record to pass on once the workflow has closed
# Outcomes pack companion

Read-only with respect to the workflow state. This companion writes one file, `verification/outcomes-pack.md` in the intent folder,
and nothing else. It never changes `aidlc-state.md`, never records an audit event and never advances a stage.

The pack lets a team own, operate and extend the delivered system without re-running the workflow.

## Counts

Take every count from `python3 <skill>/scripts/aidlc.py status`: one line per mark (pending, in progress, awaiting human, in review,
approved, skipped). Use the counts as printed; the total is their sum. Do not count
artifacts by hand when the script already reports the figure.

## Sources

- The artifacts under the phase folders of the intent: requirements, design decisions, non-functional requirements, infrastructure
  and the per-unit outputs.
- `audit.md`, for the decisions (`DECISION_RECORDED`, `EXTENSION_DECIDED`) and their dates.
- The delivered code in the workspace. Read its layout; do not copy files into the pack.
- `verification/phase-check-<phase>.md` for each closed phase, for the verdicts.

## Write `verification/outcomes-pack.md`

Use these sections, in this order. Write them in the person's language, with protocol words in English.

1. **What was built**: the project name and description, the scope, the units delivered and what each contains, the key
   architectural decisions with their reasons, and the tech stack with its version pins.
2. **Repository structure**: an annotated tree of the delivered code and what lives where.
3. **Setup guide**: prerequisites, local development steps, the environment variables needed, and how to run the tests.
4. **Build and deploy**: the build steps, the full test run, and the infrastructure deployment with its commands, taken from the
   build-and-test and deployment artifacts.
5. **Architecture decisions**: each significant decision, the alternatives considered, and the constraints that shaped it.
6. **What to commit**: a table of the artifacts to keep in the repository, with the action and the destination.
7. **Workflow footprint**: the stage counts from `status`, the decisions recorded, and the extensions that were on.
8. **Known limitations and next steps**: scope items deferred, open questions from the audit log, and the technical debt the
   artifacts name.

If a source for a section is missing, write the section with `Not available: <what is missing>` rather than leaving it out.

## After writing

Tell the person the path of the file and which sections, if any, are marked not available. Offer one round of changes to a
section, and do not loop on it.
