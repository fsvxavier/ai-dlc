Load when: Build and Test finds a failure whose cause lies in generated code or in a code-generation approach, the person must choose a response, or reopened Units must be carried back through code generation
# Build and Test loop-back

Step 8 of `build-and-test.md` decides when a failure goes back to Code Generation. This module says how that happens:
the record, the reopening, the plan approval again, and the limits.

## When it applies

Only after the in-stage fix attempts (step 8a, at most two) have failed, and the cause classified in step 8b lies in
generated code or in an approach chosen at Code Generation (a library, an image, a flag, an algorithm). A cause in the test
configuration, the build scripts or the environment is fixed inside the stage and is not a loop-back.

## The question

Step 8c writes `construction/build-and-test-questions.md` with `## Question N: Failure response`. Each candidate fix
is an option with its estimated impact, followed by `Accept the failure and record it` and `X) Other (please specify)`.
The reply is recorded and read as `questions.md` says. Then record
`python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=build-and-test question_kind=failure-response decision=<reopen|accept|other>`.

## The counter

The Loop-Back Log in `construction/build-and-test/test-results.md` is the counter. Each reopening appends
`### Loop-back N — <timestamp>`, with Diagnosis, Root-cause stage, Planned fix and Estimated impact. N is one more than the
number of such headings already in the log. Get the timestamp with `python3 <skill>/scripts/aidlc.py now`. The log is
append-only and holds at most three entries. Only entries written by this procedure count.

## Reopening the Units

For each Unit the chosen fix names, in this order:

1. Append the log entry (above) first.
2. Record `python3 <skill>/scripts/aidlc.py audit GATE_REJECTED stage=code-generation unit=<unit>`. The approval of that Unit
   no longer stands.
3. Set that Unit's `code-generation` mark on its `## Unit Progress` line to `[-]`.
4. Set `- [-] code-generation` in `## Stage Progress`. The stage was `[x]`, and `aidlc.py next` would otherwise skip the
   reopened Units. `build-and-test` stays `[-]`.
5. Run `python3 <skill>/scripts/aidlc.py next`. It prints `code-generation unit=<unit>` for the first reopened Unit still open, since `build-and-test` now waits on it. Then run
   `python3 <skill>/scripts/aidlc.py validate-state` and fix any finding before you go on.

Other Units keep their finished work, plan approvals and gates. Only a cause that spans every Unit reopens all of them, and
the question then names all of them. The stages before Code Generation keep their artifacts.

## The plan is approved again

The reopened Unit runs its Step 3 plan question again: a new `## Question N` in
`construction/<unit>/code-generation-questions.md`, quoting the repaired plan. The earlier approval does not carry over, and
nothing is built until the person approves the repaired plan. In a scope whose `plan_approval` is `off`, the question is
skipped, and the repaired plan is shown at the Unit's gate, as `code-generation.md` says.

## Running again

When every reopened Unit is `[x]` again, `next` returns `build-and-test`. The stage runs again from its first step:
record `STAGE_STARTED stage=build-and-test`, keep the Loop-Back Log, and finalize `test-results.md` again.

## Limits

- After the third entry, do not reopen again. Finalize the matrix and the log, then halt and ask the person. Offer the
  accept and the other options only.
- A target is never lowered to make a failing check pass. A lowered target is not a fix.
- An accepted failure keeps its `Not Met` or `Unverified` verdict in the matrix. The completion message names it.

## Resuming after an interruption

The reopening is complete only when each Unit the latest log entry names has a `GATE_REJECTED stage=code-generation unit=<unit>`
after that entry. If the session ended part way, find the named Units without that event and run steps 2 to 5 for them only.
Do not write a second log entry, and do not diagnose the failure again.
