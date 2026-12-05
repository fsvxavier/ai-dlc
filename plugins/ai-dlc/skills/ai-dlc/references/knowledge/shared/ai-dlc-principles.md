# AI-DLC Principles

Every persona and every stage works under these principles. Stage files give the steps; this file gives the reasons.

## Design principle: small mob, broad agents

AI-DLC works like a small cross-functional group moving together. The skill has 14 personas (`references/agents/`), each
broad enough to take part in several stages and phases, as a real architect or developer would in a mob session. A
persona carries its context from one stage to the next, which removes handoffs.

## Core principles

1. **The person decides, the AI executes.** Every material decision goes through a gate where the person reviews,
   revises, or overrides it.
2. **Adaptive depth.** Simple work skips heavyweight stages. Complex work gets full coverage. The scope sets which
   stages run and how deep they go (`references/scopes.md`).
3. **Traceable artifacts.** Every stage writes versioned markdown into the intent folder,
   `aidlc/spaces/<space>/intents/<intent>/<phase>/`, which makes a complete decision record.
4. **Multi-role expertise.** Each stage is guided by the persona it names, and the persona's knowledge files under
   `references/knowledge/<role>/` add checklists and patterns.
5. **No emergent behaviour.** Agents follow the prescribed protocols. Approval menus, completion messages and state
   transitions are standard.
6. **Questions before assumptions.** An incomplete answer leads to a poor design. Ask, or mark the assumption as one.
7. **Contradiction detection.** Cross-check answers for scope mismatches, risk mismatches and technology conflicts.

## Five-phase structure

| Phase | Purpose | Key outcome |
|-------|---------|-------------|
| **Initialization** | Bootstrap: state file, folder scaffold, workspace scan, scope choice | Configured workspace ready for the workflow |
| **Ideation** | Validate the initiative: intent, market, feasibility, scope, team | Approved initiative brief |
| **Inception** | Elaborate: requirements, stories, design, architecture, units, delivery plan | Detailed execution plan |
| **Construction** | Build: functional design, NFRs, infrastructure, code, tests, CI | Working, tested code for each unit |
| **Operation** | Deploy and operate: pipelines, environments, observability, incidents, feedback | Production system with monitoring |

The stage list per phase is in `references/stage-table.md`. Each stage file declares its `phase:` in its frontmatter.

## Where things live

- Intent state (scope, current stage, marks): `aidlc-state.md` in the intent folder. The template is
  `references/templates/aidlc-state.md`.
- Audit log: `audit.md` in the intent folder. Event names and the entry format are in `audit-events.md` (this folder)
  and `references/templates/audit.md`.
- Layered rules (org, team, project, phase): `aidlc/spaces/<space>/memory/`. The seeds are in
  `references/memory-seeds/`; reading order is in `rules-reading.md` (this folder).
- Code knowledge base for brownfield work: `aidlc/spaces/<space>/codekb/<repo>/`.

## Self-learning guardrails

When a person corrects agent behaviour, the correction becomes a guardrail so the same mistake does not repeat. A
guardrail is either organisation-wide or specific to this project or team. The learning loop is in
`references/protocol/learnings.md`; a kept learning is recorded with `RULE_LEARNED`.
