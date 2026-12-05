Load when: the person asks where the intent stands, what is next, how many stages are done, which extensions are on, or whether the state and the audit log agree
# Status companion

Read-only. This companion shows where an intent stands, in chat. It writes no file, records no audit event and changes no state.
If a check finds a problem, report it; the conductor fixes it under `references/conductor.md`.

## Steps

1. Run `python3 <skill>/scripts/aidlc.py status`. It prints the scope, the depth, the current stage and the count of stages by
   mark. Use these numbers as printed.
2. Run `python3 <skill>/scripts/aidlc.py validate-state`. Exit 1 means the state and the audit log disagree. Name each finding.
3. Run `python3 <skill>/scripts/aidlc.py next`. It prints the next stage slug, followed by `unit=<unit>` for a per-unit stage, or
   `none` when the scope is complete.
4. Read `## Extensions` and `## Current Status` in `aidlc-state.md`. List each extension as on, off or not yet decided. Read the
   `operation_opt_in` line too.

## Report

Show, in this order, and keep each line short:

- Intent label, scope and depth.
- Current stage, and the open gate when its mark is `[?]`.
- Counts by mark, from step 1.
- Extensions: on, off, or not yet decided.
- Validation: passed, or the findings from step 2.
- Next stage, from step 3.

End with one line on what the person can do next, in their words. Do not hand them a command to type.
