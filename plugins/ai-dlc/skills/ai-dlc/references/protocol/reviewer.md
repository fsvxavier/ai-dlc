Load when: a stage declares a `reviewer` and its effective review class is not `none`, so a separate reviewer pass must check the stage's artifacts before the approval gate
# Reviewer pass

A reviewer checks the stage's artifacts with a fresh view before the person sees them. The reviewer
is a separate pass with its own reading, not the lead's own second draft. The stage names the reviewer role
(`reviewer:`), the artifact it checks (`review_artifact:`) and the file that holds its persona
(`references/agents/<reviewer>.md`).

## Review class

The effective class decides how the pass runs.

| Class | How it runs |
|---|---|
| `adversarial` | The reviewer tries to refute the artifact. Findings go back to the lead, who repairs them (see `references/protocol/reviewer-repair.md`). Up to `reviewer_max_iterations` rounds (2 when the key is absent). This is the default when the stage has no `review_class`. |
| `advisory` | One pass by default. The findings go to the person at the approval gate as decision support. When the stage sets `reviewer_max_iterations`, the findings may go back to the lead for revision up to that cap, as `adversarial` does. |
| `none` | No pass. Record in the gate message that the review is off. |

The effective class is the stage's `review_class` (default `adversarial`), lowered by the scope's `review_cap`:

- `review_cap` absent: no cap, the stage's class stands.
- `review_cap: advisory`: at most `advisory`.
- `review_cap: off` or `none`: no reviewer pass at all.

`reviewer_max_iterations` in a stage's frontmatter sets the revision cap for both classes. Without it, an `advisory`
stage runs one pass and an `adversarial` stage uses the protocol default of 2.

## Running the pass

1. Confirm the artifacts the review reads all exist: the `review_artifact` and any artifacts the reviewer role
   needs. Missing one means the review cannot run yet.
2. Record `python3 <skill>/scripts/aidlc.py audit REVIEW_REQUESTED stage=<slug>`, adding `unit=<unit>` for a
   per-unit stage. Set the mark to `[R]`.
3. Run the pass. The reviewer reads the artifacts, the upstream artifacts the stage consumes, and the reviewer's
   persona file. When the host offers a sub-agent, run the pass in one. Otherwise run it yourself as a separate step,
   reading only those inputs and not your own reasoning from the draft.
4. The reviewer writes one review file, and nothing else. Its path is `<intent>/reviews/<stage>.md`, or
   `<intent>/reviews/<stage>-<unit>.md` for a per-unit stage. It never edits a reviewed artifact.
5. The review file has this shape:

   ```markdown
   **Reviewer:** architecture-reviewer
   **Iteration:** 1
   **Verdict:** READY

   ## Findings

   | ID | Severity | Finding | Evidence |
   |---|---|---|---|
   | R-01 | Major | The retry limit is not stated for the payment call. | functional-design.md, section Error Handling |
   ```

   Each finding has an ID `R-01`, `R-02` and so on. Severity is `Critical`, `Major` or `Minor`. Cite evidence
   for each finding. Run the validation commands the review brief names, and quote their results.
6. Read the verdict. Exactly one of `READY` or `NOT-READY` is allowed. Record it with
   `python3 <skill>/scripts/aidlc.py audit REVIEW_VERDICT stage=<slug> verdict=<READY|NOT-READY>`, adding `unit=<unit>`
   for a per-unit stage.
7. A review file that is missing, unfinished or has no single verdict is an incomplete pass. Run the pass once more.
   If it is still incomplete, record `REVIEW_VERDICT ... verdict=NOT-READY` and say in the gate message that the review did
   not finish. Do not present an incomplete review as a clean one.

## Verdict handling

- **READY:** the review is complete. Present the gate with the review brief (below).
- **NOT-READY, rounds left** (a revision cap applies and the revisions so far are below it): repair the artifact and re-run the
  pass, as `references/protocol/reviewer-repair.md` says. This covers `adversarial` stages, and `advisory` stages that set
  `reviewer_max_iterations`.
- **NOT-READY, no rounds left:** present the gate with the open findings. Say in one line that the concerns are still open
  and are listed for the person to judge.
- **NOT-READY, `advisory` without `reviewer_max_iterations`:** present the gate with the findings. Do not re-run the pass.

Judge the verdict from the open findings only. A finding the person has settled does not hold the verdict at NOT-READY.

## The review brief at the gate

Before the approval question, present the review brief in the gate message:

- `**Review:** reviews/<file>`, the path to the review file.
- The verdict, and the number of findings by severity.
- The open findings table, with each ID, severity and a one-line summary.

The person can answer the findings in their reply. "Approve and continue, but handle R-03" is an approval that also asks
for a fix. Make the fix, record it in the review file under `## Dispositions` with the person's words, and re-check that
finding. "Request changes, R-02 does not apply: the service is internal" rejects the finding. Write the rejection and
its reason under `## Dispositions`. Never change a finding's text or verdict yourself.

## What the reviewer does not do

- It does not write a verdict into a produced artifact. A requirement file, for example, has no `## Review` section.
- It does not approve or reject the stage. Only the person does that at the gate.
- It does not write application code, and it does not change the plan.
- It does not read other Units' files, when the review is for one Unit. See `references/protocol/reviewer-unit.md`.
