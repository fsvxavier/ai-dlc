Load when: a stage declares `summary_confirmation: required` and the scope keeps summary confirmation on, so the person must confirm a consolidated summary before you generate artifacts
# Summary confirmation

A stage with `summary_confirmation: required` shows the person one consolidated summary of all answers,
and waits for them to confirm it, before any artifact is generated. When the scope sets
`summary_confirmation: off`, skip this whole checkpoint: generate from the answers directly, with no
confirmation entry and no receipt.

## Present the summary

1. Make sure every `[Answer]:` tag in the stage's questions file is filled. Run
   `python3 <skill>/scripts/aidlc.py answers <questions file>` first.
2. Show the summary as unordered bullets, one bullet per answer or decision, each in plain words. Never number
   the bullets. Put the bullets in the message with the question below them, so the person reads the summary
   where they answer it.
3. Add the confirmation entry to the questions file. Append a section titled `## Consolidated Summary Confirmation`
   with these two lines, without letters, and a blank tag:

   ```markdown
   ## Consolidated Summary Confirmation

   - Looks correct
   - Request changes

   [Answer]:
   ```

4. Ask the question in chat with the two options: **Looks correct** (generate the artifacts from these answers) and
   **Request changes** (revise one or more answers first). End your turn and wait (HARD STOP). At the start of your next
   turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip if a hook
   already recorded it). Never record a HUMAN_TURN you did not receive.

## Read the reply

- **Looks correct.** Write `[Answer]: Looks correct` into the confirmation tag, exactly. Then record
  `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=<slug>`, adding `unit=<unit>` for a
  per-unit stage. Generate the artifacts only after this record exists.
- **Request changes.** Write `[Answer]: Request changes` into the confirmation tag. Append a section
  `## Requested Changes Feedback` with a blank `[Answer]:`. When the person's reply already says what should change,
  write those words into the feedback tag and do not ask again. Otherwise ask "What should change?", end your turn and wait
  (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
  (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
  Do not revise anything until the person has said what to change.
- **Something else.** A question or an unrelated remark is not a confirmation. Answer it, keep the checkpoint open, end your
  turn and wait (HARD STOP). At the start of your next turn, record the reply as above.

## After a change request

1. Record each change in the answer it affects. Keep the person's words where you can. Add a new `## Question N` at the
   end of the file for a follow-up that a change creates.
2. Reset the confirmation section to a blank `[Answer]:` tag. Keep the earlier feedback sections in order; each
   round of changes adds a sibling `## Requested Changes Feedback` section.
3. Rewrite the summary bullets to cover every answer, old and new. Present it again, end your turn and wait for `Looks correct`
   (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
4. Record `SUMMARY_CONFIRMATION_RECORDED` again once the person confirms.

A change that alters confirmed content needs a new confirmation before you regenerate or re-save any artifact, and before
any review. Editing the questions file does not waive an enabled checkpoint.

## Assumption confirmation

When the stage has an `Assumption Confirmation` section, the confirmed assumptions go in that section. When a follow-up
converts an assumption into a question, replace that section's body and its answer. Do not add a second heading for it.

## What the summary is not

The summary restates answers. It does not add a new decision, a new requirement or a new assumption. If the summary
shows a gap, ask a question in the questions file first.
