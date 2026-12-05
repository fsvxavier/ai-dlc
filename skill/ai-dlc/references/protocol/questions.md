Load when: a stage needs answers from the person, you write a questions file, collect answers, or find a contradiction in them
# Questions

The questions file is the source of truth for every question a stage asks. The chat is where the
person reads and answers, but the file is where the answer is kept. A question that is not in the
file did not happen.

## Where the file goes

- Phase-level stage: `<phase>/<stage>-questions.md`, for example `ideation/feasibility-questions.md`.
- Per-unit stage: `construction/<unit>/<stage>-questions.md`.
- Contradictions found after answers are in: `<phase>/<stage>-clarification.md` (or
  `construction/<unit>/<stage>-clarification.md`). See "Contradictions" below.

Paths are relative to the intent folder. Write the file with your file tools.

## Format

Each question is a level-2 heading that starts with the word `Question`, then the question text, then the options,
then one blank `[Answer]:` tag:

```markdown
## Question 1: Which identity provider should sign people in?

Why it matters: the login flow and the session length depend on it.

A) Use the company directory

B) Use a hosted identity service (Recommended)

C) Build our own accounts table

X) Other (please specify)

[Answer]:
```

Rules:

- Number the questions from 1 and never renumber an existing question. A follow-up question gets the next number at the end of the file.
- Letters are `A)`, `B)`, `C)` and so on. Put a blank line between options.
- `X) Other (please specify)` is the last option of every ordinary question. It is mandatory. The only question
  without it is the summary confirmation in `references/protocol/summary.md`.
- Mark exactly one option `(Recommended)` when you have a recommendation. Give the reason in the question text, not in the option.
- Only offer options that are real. Do not invent options to fill slots. Two options plus Other is the minimum.
- Leave the `[Answer]:` tag blank. Exactly one tag per question.
- Write the question so it stands on its own. Expand every identifier the first time it appears, for example "the
  requirement that exports must finish within five minutes (FR-003)". Give one line of context when the reason is not obvious.
- Never ask for account numbers, credentials or secret values.

## How the person answers

The person chooses how to answer. Ask once per piece of work, at the first stage with questions, and reuse the choice
later. Offer the three modes:

1. **Structured question tool.** When the host offers a tool that shows a question with buttons or a list, use it.
   Show at most four questions per call, each with at most four options. Still write each question and its options
   into the file, and record the chosen letter in the `[Answer]:` tag.
2. **Edit the file.** The person opens the file and fills the `[Answer]:` tags. They tell you when they are done.
3. **Chat.** The person answers in chat. Write each answer back into its `[Answer]:` tag, in the letter form below,
   and keep the person's own words in the answer when they add detail.

Whichever mode is used, the file ends up with the same answers.

Answer value: the letter, then optional detail. Examples: `[Answer]: B`, `[Answer]: B) Hosted identity, with SSO`,
`[Answer]: X) Other: a shared spreadsheet`. Write `X) Other` with the person's words after the letter. An `X) Other`
answer with no words is not an answer; ask again.

## Collecting answers

Run `python3 <skill>/scripts/aidlc.py answers <file>` before you generate anything from the file. It prints one line per
question (`Q1: B`), and it exits 1 while any answer is empty. Do not generate artifacts from a file that still has an
empty answer.

After the answers are in, check them:

- Vague answers ("mix of", "not sure", "depends") need a follow-up question.
- Answers that conflict with each other need a clarification (below).
- Answers that leave a needed detail out need a follow-up.

A follow-up is a new `## Question N` at the end of the same file, with its own blank `[Answer]:`. Record the
person's answer, then run `answers` again.

## Reuse and "go with the recommended"

- Before you add a question, read the stage's existing questions files and the earlier phases' files. A question that an
  earlier answer already settles is not asked again. Ask a narrow follow-up that names the earlier answer, only when the new
  evidence conflicts with it.
- "Go with the recommended" (or "pick the best answers") applies to the current stage's questions only. Fill each
  `[Answer]:` with the recommended letter and note in the file that the person chose it. It never carries to a later stage.
- Record a decision that the person makes through a question with `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED
  stage=<slug> question_kind=<kind> decision=<value>`, using the `question_kind` the stage file names.

## Contradictions

When two answers conflict, or an answer conflicts with an earlier phase's document:

1. Write the conflicting answers side by side, and say why they conflict, in `<phase>/<stage>-clarification.md`.
2. Ask a targeted question there, in the same format, with its own blank `[Answer]:`.
3. Run `python3 <skill>/scripts/aidlc.py answers <clarification file>`. Do not generate until it passes.

Contradiction checks are mandatory at every depth. Check at least these kinds of conflict:

- Scope: "keep it simple" with enterprise-grade requirements.
- Risk: "security is not a concern" with sensitive data.
- Technology: offline-first with real-time collaboration.
- Timeline against scope: an MVP date for a full feature set.

## Depth and volume

The scope's depth sets the expected number of questions per stage. These are guides, not caps:

| Depth | Typical questions per stage | Guidance |
|---|---|---|
| Minimal | 2 to 4 | Only what cannot be inferred from context, earlier stages or the codebase. |
| Standard | 5 to 8 | Cover the stage's topic areas. Follow up on ambiguity. |
| Comprehensive | 8 to 12 or more | Cover every topic area, plus edge cases, compliance, scale and failure modes. |

Questions decrease as the lifecycle moves on. Ideation asks the most, about why, for whom and which market. Inception asks
about requirements and design. Construction asks only about real gaps that earlier stages did not cover. Operation asks
only what has not yet been set.

## Structure of the file in chat

When you show questions in chat, show the question text and its options as the file has them, then say where the file is.
Never let the chat be the only place a question exists.
