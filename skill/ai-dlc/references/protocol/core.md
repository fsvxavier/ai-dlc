Load when: a stage waits for the person, presents an approval gate, reads the person's reply to a gate, or completes a stage
# Core stage protocol

Every stage follows this protocol. The stage file says what to produce; this file says how to wait,
how to read the reply, and how to record the gate.

## HARD STOP

When you present a gate or ask a question that needs an answer, end your turn at once. Do not call
another tool, write another file or run another command until the person replies in a new message.
A gate cannot be inferred, auto-approved or skipped. The only exception is an open-gate re-entry that
the conductor says to present again without re-running the stage.

## Waiting and recording the reply

1. Before you end the turn, write every open question to the stage's questions file with a blank
   `[Answer]:` tag. The file is what shows the question is still open.
2. At the start of your next turn, record the person's message as `SKILL.md` rule 8 says: verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`, once per message.
   Skip this when a hook has recorded the reply. Never record a `HUMAN_TURN` you did not receive.
3. Classify the reply (below), then act on it.

## Classifying a reply at a gate

Read the reply in the person's own words. Put it in exactly one of five cases.

1. **Approve.** The person accepts the stage as it stands ("Approve and continue", "yes, continue"). Go to the
   approval sequence below. "Looks correct" is not a gate approval: it is the answer only to the summary checkpoint
   in `references/protocol/summary.md`.
2. **Request changes.** The person wants something different. This includes a conditional approval
   such as "ok, but rename the handler". Treat it as Request changes, not as approval. Their words are the
   feedback. Record `GATE_REJECTED`, set the stage back to `[-]`, and revise under `references/protocol/governance.md`.
   Show the gate again when the revision is done.
3. **Question.** The person asks something about the stage. Answer it, keep the gate open, and end your turn.
   Their next reply decides.
4. **"Go with the recommended".** The person accepts the recommended options for this stage's open questions.
   This answers the current stage's questions only, and only for this stage. It does not approve the gate and
   carries to no later stage. Record each choice in the questions file, then present the gate again.
5. **Off topic or unclear.** The reply is about something else, or it is too vague to act on. Ask one short
   question as a colleague would, and keep the gate open.

A reply such as a bare letter or number that does not match a shown option is unclear. Ask once which one
the person meant.

## Gate sequence

Entering the gate:

1. Record `python3 <skill>/scripts/aidlc.py audit GATE_PRESENTED stage=<slug>`, adding `unit=<unit>` for a
   per-unit stage. Set the stage's mark to `[?]`.
2. Give the completion message (below).
3. End your turn and wait (HARD STOP).

A stage with a reviewer pass runs that pass before this gate. It records `REVIEW_REQUESTED` before the pass and
`REVIEW_VERDICT` after it, as `references/protocol/reviewer.md` says. The gate itself is still recorded only as above.

When the reply arrives:

- **Approve:** record `python3 <skill>/scripts/aidlc.py audit GATE_APPROVED stage=<slug>` first. Only then set the
   mark to `[x]`, and record `python3 <skill>/scripts/aidlc.py audit STAGE_COMPLETED stage=<slug>`. The state check
   rejects a `[x]` mark that has no `GATE_APPROVED` for the stage.
- **Request changes:** record `GATE_REJECTED stage=<slug>`, set the mark to `[-]`, and revise. Show the gate again
  with `GATE_PRESENTED` when the revision is done.

Only one `GATE_APPROVED` may close one `GATE_PRESENTED`, and a `HUMAN_TURN` must lie between the presentation
and the approval. A stage that needs a second gate presents it again and records a new `GATE_PRESENTED`.

## Completion message

Every gate ends with a completion message. It has four parts, in this order:

1. A heading that names the stage and says it is ready for review.
2. A short summary of what was produced: bullet points of facts, with a table of the key artifacts and their
   contents when that helps the decision. No instructions such as "please review" inside the summary.
3. The paths of the artifacts, relative to the intent folder.
4. The two replies the person can give, exactly as written:
   - `Request changes`
   - `Approve and continue`

Use `Approve and continue` for the approval option and `Request changes` for the revision option. These
two phrases are protocol tokens and stay in English, whatever language the person writes in.

## Language and voice

- Write the artifacts and the messages to the person in their language.
- Keep protocol tokens in English: `[Answer]:`, the status words (`Met`, `Not Met`, `READY`, `NOT-READY`, `pass`, `stop`),
  the gate options, the event names and the IDs.
- Speak plainly. Say what you did, what changed and what happens next. Name the person's own decisions back to them.
- Do what the person explicitly asks, then say in one line what you did.
- Never make the person repeat an answer they already gave, and never hand them a command to type.

## File discipline

- Write files with your file tools. Create folders as needed.
- Put every file you create inside the project. Do not write scratch files outside it.
- Never write application code under `aidlc/`. Application code goes in the workspace, where the plan says.
- Never record account identifiers, credentials or secret values in an artifact. Name a service or an account in words only.

## Compliance checklist

Before and during every stage, check each line:

- [ ] Every wait ends the turn, and the reply is recorded with `human-turn` before you act on it.
- [ ] Every gate is recorded with `GATE_PRESENTED` and marked `[?]` before its completion message is shown.
- [ ] `GATE_APPROVED` is recorded before the mark becomes `[x]`.
- [ ] Each open question is in the questions file with a blank `[Answer]:` tag.
- [ ] The stage's steps ran in order, with no step skipped because of inferred intent.
- [ ] "Go with the recommended" was applied to this stage only.
- [ ] `validate-state` passes before the gate is shown again.
