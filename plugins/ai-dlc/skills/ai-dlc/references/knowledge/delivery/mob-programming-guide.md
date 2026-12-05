# Mob Programming Guide

Practical guidance for mob (ensemble) programming, where the whole team works on one thing at one time. Use it when the plan or the person proposes a mob, or when a practice choice is needed for a stage.

## What it is
The whole team works on the same task, at the same time, in the same place (physical or remote), on one shared piece of work. It extends pair programming to a whole team. Its value is shared understanding and review that happens while the code is written.

## Roles
- **Driver**: the person at the keyboard. Types what the navigators direct. Does not make design decisions alone. Asks for clarification when the direction is unclear.
- **Navigators**: everyone else. They think, discuss, direct and spot problems. One primary navigator speaks at a time, so the driver is not overloaded. Different navigators bring different views: design, edge cases, testing.
- **Facilitator** (optional, advised for new mobs): keeps to time, runs the rotation, draws quiet members in and manages dominant voices. Drop the role once the team is comfortable.

## Rotation
- Rotate the driver every 10 to 15 minutes, using a timer.
- Everyone takes a turn at the keyboard. No opting out.
- Hand over at the rotation point, not at a convenient stopping point. Handing over mid-thought builds shared understanding.

## Remote tooling
- Screen sharing with remote control, or a shared editing session.
- A small script or command-line helper to automate the handover through version control: a work-in-progress branch for handover, and a squashed commit when the session ends.
- A timer tool, or a plain kitchen timer.
- A persistent call with good audio. Audio matters more than video.
- A shared document for the parking lot, decisions and actions.

## Mob, pair or solo?

| Situation | Practice |
|-----------|----------|
| Onboarding a new member | Mob: fastest knowledge transfer |
| Complex design decision | Mob: several views needed |
| Unfamiliar technology or domain | Mob: learn together |
| Well-understood, repetitive work | Solo: mobbing adds overhead |
| Deep research or investigation | Solo or pair: a mob is too noisy |
| Review backlog growing | Mob: review happens live |
| Knowledge held by one team | Mob: breaks the silo |
| Urgent bug | Pair or mob: several minds diagnose faster |

Mob when uncertainty is high, knowledge needs to spread, or quality matters more than raw throughput.

## Running a session
Start: agree the goal ("by the end we have X"), set the rotation timer, agree ground rules (respect the driver, one navigator speaks at a time, a break every 60 to 90 minutes), and load the context (tickets, design notes, code).

During: if the mob stalls, take five minutes of silent individual reading and then regroup. Park side topics on a visible list. Take a break when energy drops; a tired mob writes worse code than one person. Celebrate small wins.

End: commit and push the work with a clean commit, spend five minutes on what was done and what is left, and note the follow-ups from the parking lot.

## Effects on knowledge and review
- Knowledge spreads to the whole team as decisions happen.
- New members become productive faster, because they absorb code, conventions and domain together.
- The bus factor drops to nearly zero.
- Review happens during development, so separate asynchronous review is less needed.

## Retrospective on the practice
After one or two weeks, review the practice itself:
- What works: knowledge spread, fewer defects, faster onboarding?
- What frustrates: rotation too fast or slow, dominant voices, fatigue?
- What to try next: a different rotation length, mobbing only on complex work, including stakeholders?

Adjustments: lengthen the rotation when handovers disrupt; shorten it when the driver disengages; split the day between mob and solo work when energy runs low. A useful rule for mobs: an idea that goes from someone's head into the code passes through someone else's hands first.

## Anti-patterns
- Mobbing everything, including work where it adds only overhead.
- Letting one person drive all session long.
- Skipping the closing review, so the session leaves no record of its decisions.
