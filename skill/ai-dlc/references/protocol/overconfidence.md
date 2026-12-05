Load when: a stage is about to ask no questions, accept a vague answer, or fill a gap with an assumption
# Overconfidence: when to ask

It is better to ask one question too many than to build on a wrong assumption. A wrong assumption costs more later than a
question now. This module applies to every stage that asks questions, at every depth.

## Signs that a question is needed

- An answer is vague: "depends", "maybe", "not sure", "a mix of", "somewhere between", "whatever is easiest".
- A term is undefined, or the answer points to an outside concept that the artifacts do not explain.
- Two answers conflict, or an answer conflicts with an earlier phase's artifact (`questions.md`, Contradictions).
- The stage's topic list has a category that nothing has answered, and the context does not settle it.
- The answer names a number, a deadline or an owner, with no source for it.

## Rules

1. Evaluate every category in the stage's topic list. Do not drop a category because it seems unlikely to apply. If a category
   truly does not apply, say why in one line in the questions file.
2. A follow-up is a new `## Question N` in the same file, not a silent guess.
3. When something must be assumed to move on, mark it: `[assumption]`, with its reason, in the artifact's Assumptions section.
   The claim-source check (`content-validation.md`) reads that tag.
4. Do not treat a requirement as settled because the question was skipped. An unanswered question stays open in the file.
5. Do not ask again what an earlier answer already settles. Ask a narrow follow-up that names the earlier answer only when
   new evidence conflicts with it (`questions.md`, Reuse).

## Depth does not license silence

`questions.md` sets how many questions a depth expects. Minimal depth asks what cannot be inferred from context, earlier
stages or the codebase. It never means leaving an ambiguity unasked. A Minimal stage can ask two questions, and both can
be the right two.

## Red flags

- A stage completes with no questions on a complex intent.
- A vague answer goes into an artifact as if it were a decision.
- Categories are skipped, and the skip is not explained.
- An assumption appears in an artifact with no `[assumption]` tag.

## What success looks like

Questions match the complexity of the intent. Every ambiguity was asked, answered or marked as an assumption. The gate shows
the person what was assumed, so they can correct it before anything is built on it.
