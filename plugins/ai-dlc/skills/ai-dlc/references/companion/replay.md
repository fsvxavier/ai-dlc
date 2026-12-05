Load when: the person asks for a replay of the session, a timeline of what was decided and when, or a record for someone who was not in the session
# Replay companion

Read-only. This companion tells the story of an intent from its audit log, for someone who was not in the room. It renders in
chat. It writes no file, records no audit event and never changes the state or advances a stage.

## Sources

- `audit.md` in the intent folder: the event log, read in order. Each entry starts with a UTC header,
  `## <timestamp> | <EVENT> | <fields>`. A `HUMAN_TURN` entry carries the person's words as quoted lines.
- `aidlc-state.md`: the scope, the marks and the `## Extensions` table.
- The artifacts under the phase folders of the intent, for what each stage produced.

## Counts

Take every count from the script, not from a manual tally: `python3 <skill>/scripts/aidlc.py status` gives the scope, the current
stage and the marks. Quote its numbers as they are. The script prints one count per mark and no total; <total> is the sum of those counts.

## Render

Build the story from the audit log. Group the events by phase, and within a phase by stage:

```markdown
# Session replay: <label>
**Scope**: <scope>   **Stages**: <approved> approved of <total>   **Current stage**: <slug or none>

## Summary
<3 to 5 sentences: what was decided or built, the key choices, the constraints, where it stands>

## Timeline

### <Phase> phase
#### <Stage name>
**What happened**: <one or two sentences drawn from the events and the artifacts>
**Decisions**: <each DECISION_RECORDED and EXTENSION_DECIDED, with its question kind and decision, and the person's words that led to it>
**Gates**: <GATE_PRESENTED, GATE_APPROVED or GATE_REJECTED, with the reason if one was given>
**Artifacts**: <the ARTIFACT_CREATED and ARTIFACT_UPDATED paths, with one line each>

## Open threads
<stages marked [?] or [R], open questions in the questions files, and anything the last entries left unanswered>
```

Rules for the story:

- A decision is reported with its reason, in the person's words where the log has them. Never summarise a person's words into
  something they did not say.
- Stages that did not run (`STAGE_SKIPPED`) are listed with their reason, not left out.
- A stage that was rejected and redone shows both passes.

## After rendering

Offer one adjustment, such as a shorter summary or more technical detail, and re-render in chat if the person asks. Do not loop.
If the person wants the replay kept as a file, say that it writes no file, and point them to `references/companion/outcomes-pack.md`
for a written pack.
