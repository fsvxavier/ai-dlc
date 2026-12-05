---
slug: market-research
phase: ideation
order: "1.2"
execution: CONDITIONAL
condition: Execute when initiative has external market positioning or build-vs-buy considerations. Skip for internal tools, bug fixes, or refactors.
lead_agent: product
support_agents: []
mode: inline
summary_confirmation: required
required_sections:
  competitive-analysis: [Competitors, Differentiation Strategy]
  market-trends: [Industry Trends, Regulatory Shifts]
  build-vs-buy: [Options, Recommendation]
produces:
  - competitive-analysis
  - market-trends
  - build-vs-buy
  - market-research-questions
consumes:
  - artifact: intent-statement
    required: true
requires_stage:
  - intent-capture
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
inputs: Intent statement from intent-capture (ideation/intent-capture/intent-statement.md)
outputs: ideation/market-research/competitive-analysis.md, market-trends.md, build-vs-buy.md, and ideation/market-research-questions.md (relative to the intent folder)
---

# Market Research & Competitive Analysis

Assess the market around the initiative: who else offers something similar,
what customers expect, what is changing, and whether to build, buy or partner.

## When it runs

Runs in the enterprise and feature scopes when the initiative has external
market positioning or a build-vs-buy decision. Skip it for internal tools, bug
fixes and refactors: record `[S]` for the stage in `aidlc-state.md` and audit
`STAGE_SKIPPED stage=market-research`.

## Inputs

- `ideation/intent-capture/intent-statement.md` (required). Stop and report if it is missing.
- Confirmed answers to this stage's questions.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=market-research`,
   set `Active stage` to `market-research`, and mark the stage `[-]`.
2. Load the context. Read the intent statement and identify the market-relevant
   parts of the initiative: the customer, the offer and the differentiation claim.
3. Write the questions to `ideation/market-research-questions.md`, one `## Question <n>`
   each, covering:
   - What competing products or solutions exist, and what are their strengths, weaknesses and pricing models?
   - What industry trends or regulatory shifts are relevant?
   - What do customers expect as table stakes, and what would differentiate us?
   - For internal initiatives: are there existing tools, SaaS products or open-source alternatives?
   - What is the build, buy or partner trade-off?
   - What market size or addressable audience are we targeting?

   Format each question as set out in `references/protocol/questions.md`:
   lettered options, `X) Other` last, a `(Recommended)` marker on one option, and
   one blank `[Answer]:` line. Ask in the file, not in the chat. End your turn
   and wait. When the person replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md`
   (skip this if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
4. Collect the answers with `python3 <skill>/scripts/aidlc.py answers ideation/market-research-questions.md`.
   It exits 1 while any answer is empty. Accept an answer for each question. A
   blanket reply such as "go with the recommended" counts as an answer for the
   current stage's questions only and never carries to later stages. Run
   ambiguity and contradiction analysis and add follow-up questions where needed.
5. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the confirmed answers and wait. Record it with
   `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=market-research`.
   Follow `references/protocol/summary.md`.
6. Generate the artifacts, grounded in the confirmed answers and in the
   intent statement. Tag each claim with its source, as the intent statement does.
   - `ideation/market-research/competitive-analysis.md`: `## Competitors` and `## Differentiation Strategy`.
   - `ideation/market-research/market-trends.md`: `## Industry Trends` and `## Regulatory Shifts`.
   - `ideation/market-research/build-vs-buy.md`: `## Options` (build, buy, partner, with the trade-offs) and `## Recommendation`.
   Do not invent competitors, prices or market sizes. Where a fact was not given
   and cannot be checked, write it as an open question, not as a finding.
7. Sensors: run the sensors under `## Sensors` on each artifact and fix every finding.
8. Reviewer: no reviewer is declared for this stage, so skip this step.
9. Learnings: follow `references/protocol/learnings.md` before the gate.
10. Gate: record `GATE_PRESENTED stage=market-research` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    On approval, record `GATE_APPROVED stage=market-research`, mark `[x]`, and run
    `audit STAGE_COMPLETED stage=market-research`. On a request for changes, record
    `GATE_REJECTED stage=market-research`, set the stage back to `[-]`, and revise under
    `references/protocol/governance.md`.

## Artifacts

Paths are relative to the intent folder:

- `ideation/market-research/competitive-analysis.md`
- `ideation/market-research/market-trends.md`
- `ideation/market-research/build-vs-buy.md`
- `ideation/market-research-questions.md`

Write in the person's language. Keep protocol tokens (`[Answer]:`, source tags,
event names, gate options) in English.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each artifact, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage <artifact> --upstream ideation/intent-capture/intent-statement.md`
  for each artifact: every FR, NFR, US, UC or UNIT ID the intent statement
  defines must be cited. It passes trivially when the upstream file defines none.

## Learn

Keep the learnings diary at `<intent>/memory.md`. Apply `references/protocol/learnings.md`
at Step 9. Record a rule only when the person confirms it.

## Completion message

```
Market research is ready for review.

- Competitive analysis: ideation/market-research/competitive-analysis.md
- Market trends: ideation/market-research/market-trends.md
- Build, buy or partner: ideation/market-research/build-vs-buy.md

Reply with one of:
- Request changes
- Approve and continue
```
