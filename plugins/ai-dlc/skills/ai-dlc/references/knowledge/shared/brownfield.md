# Brownfield Safeguards

For any stage that changes existing code or infrastructure, these safeguards apply. A project is brownfield when
`aidlc-state.md` says so (Workspace Detection decides it).

## Safeguard matrix

| Safeguard | What it does | When it applies |
|-----------|--------------|-----------------|
| **Blast radius analysis** | Finds the affected files and components and their downstream dependents | Before `code-generation`, for each Unit |
| **Test baseline** | Runs the existing tests before any change, to record where things stand | Before `code-generation` |
| **Test validation** | Runs the existing tests after the change, to confirm nothing broke | `build-and-test`, after the last Unit |
| **Impact analysis** | Documents affected APIs, components and dependencies | `reverse-engineering`, and again at `code-generation` |
| **Rollback plan** | Documents how to undo the change | Before `deployment-execution` |

## Blast radius analysis

Before you change existing code:

1. List every file the Unit will change.
2. For each file, find its consumers (imports, callers), its test files and its configuration references.
3. Classify the impact: **low** (isolated change), **medium** (affects two or three dependents), **high** (cross-cutting).
4. Show the impact summary to the person before you change anything. A high impact is a gate question, not a note.

Use the code knowledge base at `aidlc/spaces/<space>/codekb/<repo>/` first, then confirm in the code itself. The knowledge
base can be out of date.

## Test baseline protocol

1. Run the full test suite before any code change.
2. Record: total tests, passing, failing, skipped, and coverage if the project measures it.
3. After the change, run the full suite again.
4. Compare the two runs. A new failure is a regression the change introduced.
5. Fix every regression before the Unit's gate. Do not move on with a known regression, and do not edit a test to make it pass
   unless the test itself is wrong, and say so in the stage artifact when you do.

Record the baseline in the stage's artifact. The Unit's `unit-test-instructions.md` names the test command.
