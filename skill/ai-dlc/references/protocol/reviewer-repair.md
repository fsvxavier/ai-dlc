Load when: a review with a revision cap returns NOT-READY and the lead must repair the artifacts, or a reviewed artifact changed after its review under the strict guard policy
# Reviewer repair loop

The repair loop applies to a review with a revision cap: an `adversarial` review, or an `advisory` review whose stage sets
`reviewer_max_iterations` (see `references/protocol/reviewer.md`). The lead repairs the artifact alone; the
ensemble is not convened again. Reviewer findings are defects in the artifact, and the lead owns the artifact.

## The loop

1. The reviewer returns NOT-READY with its open findings (see `references/protocol/reviewer.md`).
2. If the number of revisions so far is below `reviewer_max_iterations` (2 when the key is absent), go on. Otherwise go to step 6.
3. Tell the person once, in one line, what you are fixing: "Fair points came back, let me tighten the retry rules and re-check."
   Say it once per round, not once per finding.
4. Repair the artifact. Address each open finding by its ID. Where a finding is wrong, record the reason in the review file's
   `## Dispositions` section instead of silently ignoring it. Do not edit the review file's findings or verdict.
5. Re-run the reviewer, as a fresh pass, at the next iteration number. Its new review file replaces the stale verdict for
   this round, and the audit log keeps both `REVIEW_VERDICT` records. Return to step 1.
6. When the rounds are used up, present the gate with the unresolved findings table. Say in one line that the concerns are
   still open, and that they are listed for the person to judge.

## Re-check after a change

Under the `strict` guard policy, a change to a reviewed artifact after its READY verdict voids that verdict.

- Run one recovery review at the next iteration, before the gate, even when the adversarial rounds were not used.
- Under `off`, the change is noted in the gate message with one line, and the earlier verdict stands.

The reviewer does not re-check an artifact it has not been asked to check. Never edit the reviewed artifact after the verdict
without either a re-check (strict) or a note (off).

## Boundaries

- The lead works alone on repair. Do not dispatch the support roles again, and do not hold a new round of the ensemble.
- A finding that needs a decision from the person goes to the questions file, not into a repair. Ask it, end your turn and wait
  (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
  (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
- A repair that changes the plan of Code Generation goes back through the plan question first.
- The iteration budget is per stage attempt. A rejected gate starts a new attempt, and the budget starts again.
