---
slug: delivery-planning
name: Delivery Planning
phase: inception
order: "2.9"
execution: ALWAYS
condition: Always executes. The capstone Inception stage: it produces the detailed execution plan for Construction and Operation.
lead_agent: delivery
support_agents:
  - architect
mode: inline
summary_confirmation: required
produces:
  - bolt-plan
  - team-allocation
  - risk-and-sequencing-rationale
  - external-dependency-map
  - delivery-planning-questions
consumes:
  - artifact: requirements
    required: true
  - artifact: stories
    required: false
  - artifact: mockups
    required: false
  - artifact: components
    required: true
  - artifact: unit-of-work
    required: true
  - artifact: unit-of-work-dependency
    required: true
  - artifact: unit-of-work-story-map
    required: false
  - artifact: contract-summary
    required: false
  - artifact: team-practices
    required: false
requires_stage:
  - units-generation
sensors:
  - required-sections
  - upstream-coverage
scopes:
  - enterprise
  - feature
  - mvp
  - classic
  - workshop
required_sections:
  bolt-plan: [Bolt Sequence, Verification Command]
  team-allocation: [Bolt Assignments]
  risk-and-sequencing-rationale: [Ordering Rationale, Risks]
  external-dependency-map: [Gated Dependencies]
inputs: All Inception artifacts (requirements, stories, mockups, components, units, contracts), ideation/team-formation/ (when it ran), team-practices.md (when it ran)
outputs: inception/delivery-planning/bolt-plan.md, team-allocation.md, risk-and-sequencing-rationale.md, external-dependency-map.md, inception/delivery-planning-questions.md, verification/phase-check-inception.md (relative to the intent folder)
---

# Delivery Planning

Plan the order in which the Units of Work are built in Construction. Units
Generation gave the dependency graph (what depends on what). This stage chooses
a path through that graph, using the value, the risk and the people. The value
judgment belongs to the person, so the questions must be answered, not guessed.

## When it runs

Always runs in every scope that includes it. Its skip follows Units Generation:
a scope that skips one skips both.

## Inputs

- `inception/units-generation/`: the units, the dependency edges and the story map (required).
- `inception/domain-design/components.md` and `inception/requirements-analysis/requirements.md` (required).
- `inception/user-stories/stories.md`, `inception/refined-mockups/mockups.md` and `inception/contract-design/contract-summary.md`, when they exist.
- `ideation/team-formation/`, when team formation ran.
- `inception/practices-discovery/team-practices.md`, when it ran. Its `## Way of Working`, `## Walking Skeleton` and `## Deployment` sections guide the plan.
- The toolchain in `aidlc-state.md` and `inception/workspace-detection/`, for the verification command.

Where team practices are missing, use the defaults in `aidlc/spaces/<space>/memory/org.md`.

## Steps

1. Record the start: run `python3 <skill>/scripts/aidlc.py audit STAGE_STARTED stage=delivery-planning`,
   set `Active stage` to `delivery-planning`, and mark the stage `[-]`. Read the inputs above.
2. Write the questions to `inception/delivery-planning-questions.md`, one `## Question N`
   each, formatted as set out in `references/protocol/questions.md`. Define each
   term in one clause in the sentence where it first appears in a question or a
   file. The terms are: a Bolt (one build pass over a piece of the work, ending in
   something that runs: one or more Units, a Definition of Done, a confidence
   hypothesis and an owner); a confidence hypothesis (what shipping the Bolt would
   prove or disprove, for example "signup completes without support tickets"); a
   walking skeleton (the smallest version that runs end to end through the real
   integration points, built first to prove the pieces connect); WSJF (weighted
   shortest job first: (value + time criticality + risk reduction) divided by size,
   higher ships first); and a Batch (the Units that can be built at the same time,
   taken from the dependency edges).

   Ask these strategic questions once for the project:
   - What should be built first: the riskiest parts, the most valuable parts, a thin end-to-end slice that proves everything connects, or a mix?
   - Should the work be scored with a formal model (WSJF-style: value and urgency against size)? If so, how much weight goes on risk, value and size?
   - How large should one Bolt be: one Unit, several related Units, or thin slices across Units?
   - Can several Bolts be built at the same time, or must they run one after another?
   - Does anyone outside the team hold the work up (APIs, data, approvals, another team's hand-off)? For each, capture the owner, the lead time, the Bolt it blocks, and the fallback if it slips.
   - What worries the person most about this build, so it can be tackled early?

   Then ask these per-Bolt questions, one set for each Bolt in the plan:
   - Which Units does this Bolt bundle?
   - Is it the walking skeleton? If so, which parts of the architecture does it prove?
   - What must be true for this Bolt to count as done?
   - What will shipping it tell us that we do not know yet?
   - Which team builds it? Use the teams from team formation when they ran; otherwise plan `developer` for every Bolt.

   Ask in the file, not in the chat. End your turn and wait. When the person
   replies, at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive.
3. Collect the answers with `python3 <skill>/scripts/aidlc.py answers inception/delivery-planning-questions.md`.
   It exits 1 while any answer is empty. Analyse for vague language and
   contradictions. For each one, add a follow-up `## Question N` to the same file,
   end your turn and wait, and at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` and run `human-turn --verbatim-file <intent>/last-reply.md`, as in Step 2). Then check the chosen Bolt
   sequence against the dependency edges: every Bolt must follow the units it
   depends on. Flag any deviation from the topological order and justify it in the rationale.
4. Summary confirmation (declared `summary_confirmation: required`). Present a
   consolidated summary of the sequence, the team allocation and the open
   dependencies. End your turn and wait. When the person replies, at the start of your next turn,
   write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive. On
   confirmation, record `python3 <skill>/scripts/aidlc.py audit SUMMARY_CONFIRMATION_RECORDED stage=delivery-planning`.
   Follow `references/protocol/summary.md`.
5. Generate four artifacts in `inception/delivery-planning/`. Each file stands alone:
   a reader may open `team-allocation.md` without having read `bolt-plan.md`, so
   each file defines its own terms at first use.
   - `bolt-plan.md`: `## Bolt Sequence`, the ordered Bolts. For each Bolt: the Units it bundles (`UNIT-` IDs), a walking-skeleton marker when it applies, its Definition of Done, its confidence hypothesis, and its expected demo. Mark the walking skeleton when the first Bolt is the thin end-to-end slice. Then `## Verification Command` (see Step 6).
   - `team-allocation.md`: `## Bolt Assignments`, the planned team for each Bolt. When more than one team exists, add the coordination view across teams.
   - `risk-and-sequencing-rationale.md`: `## Ordering Rationale` (the argument for the order: risk-first, walking-skeleton-first, value-first or WSJF, with the scores if used) and `## Risks`.
   - `external-dependency-map.md`: `## Gated Dependencies`, each external item with its owner, lead time, the Bolt it blocks and the fallback. Write `None.` when the work is fully contained.

   When the walking skeleton applies, confirm that the first Unit in the dependency
   order is the smallest working integrated slice. Name its expected demo and the
   project check that proves it end to end. If the decomposition cannot support
   that slice, go back to Units Generation before Construction starts. Reordering
   only `bolt-plan.md` does not change the order in which Units are built.
6. Verification command. Propose one real project check from the toolchain (the
   test runner, type checker or build command the project already uses). It must
   run every test level the team's testing practice requires and the coverage
   check. Ask the person to approve it, in `inception/delivery-planning-questions.md`
   as a `## Question N` with the options `A) Approve this command (Recommended)`,
   `B) Choose another command` and `X) Other (please specify)`, with the command in
   one line and a blank `[Answer]:`. End your turn and wait. When the person replies,
   at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
   hook already recorded it). Never record a HUMAN_TURN you did not receive. Then run
   `python3 <skill>/scripts/aidlc.py answers inception/delivery-planning-questions.md`
   and record the decision with `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=delivery-planning question_kind=verification-command decision=<approve|revise|defer>`.
   Only when approved, write the command under `## Verification Command` in
   `bolt-plan.md`; the first checkpoint reuses it.

   When a required test level cannot run on this machine (no container runtime,
   no running service), say so in the question and name the tests the command will
   not run. Never pick a narrower command to avoid a missing runtime without saying so.
   Never write a placeholder command. When no runnable check exists yet, the
   person may defer: leave the section with `Deferred: the first checkpoint asks before verification.`
   Deferral is not approval.
7. Phase boundary verification. Run
   `python3 <skill>/scripts/aidlc.py sensor traceability inception/traceability.json`.
   `pass` means zero findings: no `GAP`, no `ORPHAN`. Write
   `verification/phase-check-inception.md` (relative to the intent folder, as `governance.md` defines) with a `## Checks`
   section that has one line per finding, `- <check>: no. Evidence: <finding>`, and a `## Verdict` section whose
   line reads `pass` or `stop`. On `stop`, do not open the gate. Name the owning stage for each finding: `ORPHAN:US-`
   and `GAP:FR-` or `GAP:NFR-` are for user-stories when the shared file has `stories`
   entries; `GAP:US-`, `ORPHAN:UNIT-` and unit links are for units-generation. When the
   shared file has no `stories` entries (user-stories skipped), every `GAP` is for
   units-generation: this stage runs after it, so a requirement with no unit is a
   units-generation defect, not a user-stories one.
8. Sensors: run the sensors under `## Sensors` and fix every finding.
9. Reviewer: none declared for this stage.
10. Learnings: follow `references/protocol/learnings.md` before the gate.
11. Gate: record `GATE_PRESENTED stage=delivery-planning` and set the stage `[?]`,
    show the completion message, and end your turn. When the person replies,
    at the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip this if a
    hook already recorded it). Never record a HUMAN_TURN you did not receive.
    On approval, record `GATE_APPROVED stage=delivery-planning`, mark the stage `[x]`,
    record `STAGE_COMPLETED stage=delivery-planning`, and then record
    `PHASE_COMPLETED phase=inception verdict=<pass or stop>` with the verdict Step 7 wrote. On a request for changes,
    record `GATE_REJECTED stage=delivery-planning`, set the stage back to `[-]`, and
    revise under `references/protocol/governance.md`.

## Artifacts

All paths are relative to the intent folder:

- `inception/delivery-planning/bolt-plan.md`
- `inception/delivery-planning/team-allocation.md`
- `inception/delivery-planning/risk-and-sequencing-rationale.md`
- `inception/delivery-planning/external-dependency-map.md`
- `inception/delivery-planning-questions.md` (questions, answers, the verification command question)
- `verification/phase-check-inception.md` (the phase-boundary record)
- Read, not written: `inception/traceability.json` (the shared traceability file)

Write in the person's language. Keep protocol tokens in English: `UNIT-` IDs, the
Bolt and Batch terms, the `pass` or `stop` verdict, the gate options and event names.

## Sensors

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
  for each of the four artifacts, with the headings listed under `required_sections` in this file's frontmatter.
- `python3 <skill>/scripts/aidlc.py sensor upstream-coverage inception/delivery-planning/bolt-plan.md --upstream inception/units-generation/unit-of-work.md inception/units-generation/unit-of-work-dependency.md`:
  every `UNIT-` ID defined in the unit files must be cited in the Bolt sequence.
  The requirements, stories and components are not passed here: each Bolt cites its units, and the phase check covers the traced IDs.
- The phase-boundary check in Step 7 is the traceability sensor on the shared file, zero findings for `pass`.

## Learn

Keep the learnings diary at `<intent>/memory.md`. At Step 10, apply
`references/protocol/learnings.md`. Record a rule only when the person confirms it.

## Completion message

```
Delivery planning is ready for review.

- Bolt sequence: inception/delivery-planning/bolt-plan.md (<count> Bolts)
- Team allocation: inception/delivery-planning/team-allocation.md
- Rationale: inception/delivery-planning/risk-and-sequencing-rationale.md
- External dependencies: inception/delivery-planning/external-dependency-map.md
- Phase check: verification/phase-check-inception.md (verdict: <pass or stop>)
- Verification command: <approved command, or deferred to the first checkpoint>

Reply with one of:
- Request changes
- Approve and continue
```
