# Requirements Elicitation Techniques

Methods for finding out what stakeholders need, not just what they first say they want.

## Choosing a technique

| Technique | Best for | Effort | Fidelity |
|-----------|----------|--------|----------|
| Stakeholder interviews | Deep understanding of one person's needs | Medium | High |
| Workshops | Agreement, and resolving conflict | High | High |
| Observation | Actual versus stated workflows | Medium | Very high |
| Document analysis | Existing systems, compliance | Low | Medium |
| Prototyping | Testing assumptions, interface-heavy features | High | Very high |

## Stakeholder interviews
Preparation: learn the person's role and known pain points; prepare eight to twelve open questions; plan 45 to 60 minutes; send the agenda ahead so the person can bring examples.

Useful questions:
- "Walk me through a typical day when you do [process]. What frustrates you most?"
- "If you could change one thing about the current system, what would it be, and why?"
- "When [process] goes wrong, what happens? Who is affected?"
- "How do you measure success in [area]? Which numbers matter?"
- "Show me how you do [task] today. What workarounds have you built?"
- "Who else should I talk to?"

Pitfalls: leading questions that invite agreement; projecting your own solution onto their problem; letting the most senior voice set the answer; talking only to current users and missing those who left; jumping to a solution before the problem is understood.

## Workshops
Use them for conflicting priorities, for alignment across functions, or for discovery on a short timeline.

Format (about 75 minutes):
1. Context: problem, goals, ground rules (10 minutes).
2. Silent individual ideas on notes (10 minutes), so no one is swayed early.
3. Share and cluster into themes (15 minutes).
4. Each participant gets three votes (5 minutes).
5. Deep dive on the top items; capture acceptance criteria (30 minutes).
6. Summary of decisions and follow-ups (5 minutes).

## Observation
Watch people do real tasks in their own setting. Ask "why" when you see something unexpected: workarounds show unmet needs. Note interruptions, switching between tools, and re-keying of data. People often cannot describe a habitual workflow, so what they do and what they say will differ.

## Document analysis
Review: system documentation, support tickets and bug reports, regulatory and audit requirements, competitor documentation, current process descriptions and training material.

## Prototyping
Progress from paper sketches (concept, discard freely), to clickable wireframes (navigation and flow), to functional prototypes (complex interactions and data-dependent screens). Prototype the riskiest assumption first. If people struggle with the core idea on paper, a working prototype only wastes effort.

## Validation checklist
- Each requirement traces to at least one stakeholder need.
- Each requirement has a pass or fail test.
- No orphan requirement without a user or business reason.
- Conflicts between stakeholders are resolved and recorded.
- Non-functional requirements (performance, security, scale) are captured alongside functional ones.
