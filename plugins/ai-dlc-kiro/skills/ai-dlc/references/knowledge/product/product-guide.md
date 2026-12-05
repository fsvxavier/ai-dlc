# Product Guide

Guidance for the product role: stories, personas, delivery structure and the MVP. Use the requirements, story and prioritisation files for detail.

## Stories
Format: As a [persona], I want [action], so that [benefit].
Every story passes the six INVEST tests (see `user-story-patterns.md`). If a story fits no persona, either the story is wrong or a persona is missing.

## Personas
For each persona record: a name and role; two or three goals; two or three pain points; technical comfort (low, medium or high); and how often they use the system.

## Decomposing a large story
Split by workflow step, data variation, business rule, interface, or operation (prefer vertical slices that cut through all layers). See `user-story-patterns.md`.

## MVP criteria
The MVP must:
1. solve the core problem for the primary persona;
2. include every must-have story and no could-have or won't-have stories;
3. be deployable and usable without manual workarounds;
4. include basic error handling, not only the happy path;
5. meet the minimum security and data-integrity requirements;
6. be demonstrable to stakeholders in under ten minutes.

## Delivery in iterations
Organise stories into iterations, each with:
- **entry criteria**: what must be complete before it starts;
- **stories**, in dependency order;
- **exit criteria**: what done looks like;
- **a demo scenario** that shows the increment.

Typical shape: iteration 0 foundation (infrastructure, authentication, core data model); iteration 1 core value (the primary workflow end to end); iteration 2 completeness (secondary workflows, edge cases, administration); iteration 3 polish (performance, interface refinement, advanced features).

## Anti-patterns
- Stories with no persona and no benefit.
- An MVP that is really the full scope with a smaller label.
- Iterations with no demo scenario.
