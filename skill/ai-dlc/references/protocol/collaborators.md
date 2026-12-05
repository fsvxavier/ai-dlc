Load when: a `mob` or `subagent` stage has support roles that write contributions, so each role writes its own file, the lead integrates them, and objections are triaged
# Collaborator contributions

On a `mob` or `subagent` stage, each support role writes its own contribution. The lead writes the
produced artifacts and owns their final state. Contributions stay on disk as part of the stage's record,
so a dissent is kept, not lost in a chat message.

## Contribution files

Each support role writes one file, `<stage folder>/contributions/<role>.md`. For a per-unit stage the folder is
under the Unit's own stage folder. The file starts with the identity line, then two sections:

```markdown
**Collaborator:** developer

## Contribution
Stories US-004 and US-007 each need a database migration that the plan does not name. Both are buildable once it is added.

## Positions
- AGREE: the draft's split of login and session stories - each can be built and tested alone.
- OBJECT: US-007 bundles two behaviours (lockout and unlock) - split it so each can be tested alone.
```

Rules:

- The first line is `**Collaborator:** <role>`, exactly, so the file can be matched to its role.
- `## Positions` holds one line per position, each starting with `AGREE:` or `OBJECT:`, with a reason after a dash.
- A role writes only its own file. The lead never edits a contribution file.
- The contribution files are part of the stage record. Keep them when the stage completes.

When the person names human contributors and relays their verdicts in chat, write one file per person, `<stage folder>/contributions/<name>.md`,
with `**Collaborator:** <name>` as the first line, then `## Positions` with each relayed `AGREE:` or `OBJECT:` line. End the file with
`(relayed by the person in chat)`. Writing the person's own relayed words is recording, not editing a contribution. Cite each `OBJECT` at the gate.

## Round 1: blind review

Each support role reads the draft and the stage's inputs, and nothing from the other roles. Roles are blind to each other in round 1,
even when the host runs them one at a time. The role's persona file (`references/agents/<role>.md`) is read for its trade.

## Integrating and triaging

The lead folds the contributions into the artifacts, then triages each unresolved objection by kind:

- **Judgement call.** Both positions are legitimate: scope, risk appetite, a priority tradeoff. Ask the person. Write the question into
  the stage's questions file with a blank `[Answer]:`, end your turn and wait (HARD STOP). At the start of your next turn, write the reply verbatim, with secrets replaced by `[REDACTED]`, to `<intent>/last-reply.md` with your file tools, then run `python3 <skill>/scripts/aidlc.py human-turn --verbatim-file <intent>/last-reply.md` (skip if a hook already recorded it). Then continue
  with the ruling.
- **Knowledge dispute.** An expert can settle it. Run round 2: give each objecting role the revised draft and the other roles'
  recorded positions, and ask it to confirm or maintain its objection by updating its own `## Positions`.
- **Fact.** The lead settles it from the evidence, and notes the source.

Run at most two rounds. A position that stays disputed after triage is quoted verbatim in the completion message at the gate, with
the role's name, so the person sees the dissent.

## Scope

Contribution files are written only when the scope's `collaborators` key is `on` and the stage has support roles. With `off`, the
list is empty and the lead works alone, with no contribution files.
