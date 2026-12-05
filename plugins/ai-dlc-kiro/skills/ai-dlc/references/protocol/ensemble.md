Load when: a stage's `mode` is `subagent`, `mob` or `pipeline`, or its `support_agents` lists roles that take part in the work, so the conductor must coordinate more than one role
# Ensemble topologies

A stage's `mode` sets how its roles work together. The roles are the same in every mode: the **lead**
owns the stage's produced artifacts, and the **support roles** contribute their own work. Only you, the
conductor, bring roles in. Roles never call each other.

## The effective roster

Dispatch exactly the roles in the stage's `support_agents` list, and no others. When the scope's `collaborators` key is
`off`, the list is empty: the lead then does the whole stage alone, in every mode.

## Modes

- **`inline`.** You do the work yourself. Read the lead's persona file, then each support role's persona file, and produce
  the lead's output first. Then add each support perspective in turn and synthesise. Do not dispatch a support role on an
  inline stage. No contribution files are written.
- **`subagent`.** Hub and spoke. Run the lead for a draft. Then, for each support role, give it the draft and the stage's
  inputs and have it write its contribution (see `references/protocol/collaborators.md`). Each support role sees only the draft
  and the inputs, never another role's contribution. Then run the lead once more to integrate the contributions into the
  artifacts.
- **`mob`.** A bounded mesh. Round 0: the lead drafts. Round 1: the support roles review the draft in parallel, each blind to the others,
  and write their contributions. The lead integrates and triages the objections. Round 2 runs only for knowledge disputes (see
  `references/protocol/collaborators.md`). Two rounds at most.
- **`pipeline`.** An ordered chain. The stage lists its links in order: the lead first, then the support roles. Each link
  reads the previous link's handoff and writes its own. After each link returns, record
  `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=pipeline-step decision=<link>-done` (for example
  `decision=developer-done`). Resume a chain by running the first link that has no handoff yet, and never repeat a finished link.
  The handoff file is the work product; the `pipeline-step` record is the progress record, and the latest one shows where the chain stopped.

## Running without a sub-agent host

When the host cannot run a sub-agent, run each role yourself, one after another, with the same brief it would have had. The rule
that matters is who sees what. In round 1 of `mob`, and in the spokes of `subagent`, no role may see a sibling's contribution.
Keep the briefs apart, write each contribution to its own file, and work through them in order.

## Briefs

A brief passes paths, not content. Give each role:

- The paths of the artifacts it reads, and a one-line summary of each upstream artifact.
- The stage's question answers, by path.
- Its own persona file path.
- The contribution file it must write.

Keep a brief short. A role reads the files it needs; you do not paste them into the brief.

## Return format

Each role returns a short summary to the conductor in this shape, and the detail lives in its files:

```markdown
## Subagent Summary: <stage name>

### Produced
- <path>: <one line>

### Key Decisions
- <decision>

### Issues / Concerns
- <concern, or "none">

### Next Steps
- <what the conductor should do next>
```

## Failure

A role that fails to return, or returns without its contribution file, is recorded as incomplete in the stage's notes with the
reason. Go on with the roles that returned, and say in the gate message which role is missing. Never drop a role silently.

## The review

The reviewer pass (`references/protocol/reviewer.md`) runs after the topology finishes. A reviewer NOT-READY sends the findings
back to the lead alone (`references/protocol/reviewer-repair.md`). The ensemble is not convened again for a repair.

## Who speaks to the person

Only you speak to the person. When a role needs a judgement from the person, you ask it as a question in the stage's questions
file, with a blank `[Answer]:` tag, end your turn and wait (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip if a hook already recorded it). Never record a HUMAN_TURN you did not receive.
