# Reading the Layered Rules

Any agent that needs a team practice (branching, testing, deployment, code style) reads it from the layered memory of
the active space: `aidlc/spaces/<space>/memory/`. This file says how to read those layers safely.

The layers, least to most specific:

1. `org.md`: framework defaults, written in team voice. It is the floor.
2. `team.md`: the team's affirmed practices, written at the practices-discovery gate.
3. `project.md`: this project's own specialisation and corrections.
4. `phases/<phase>.md`: guardrails for one phase. The conductor reads the file that matches the phase at phase start,
   from `references/memory-seeds/phases/<phase>.md` in the skill. It is not copied into the space.

The seeds are in `references/memory-seeds/`. `org.md`, `team.md` and `project.md` are copied into the space's `memory/`
folder at workspace scaffold, and the stages read those working copies. Stage rules are reserved; there is no stage layer.

**Precedence:** least to most specific, the order is org, team, project, phase. For each topic, the most specific
non-empty layer wins. The Mandated and Forbidden rules of `org.md` always apply, whatever a narrower layer says.

---

## 1. Empty-section detection

A section is **empty** when every non-blank line in its body begins with `<!--`. The seeds carry HTML-comment
placeholders that show an example of an affirmed practice. Until the team affirms a practice, the section is empty.

Empty:

```
## Way of Working

<!-- Affirmed during practices-discovery, for example: We use short-lived feature branches that live 3-5 days at most. -->
```

Populated:

```
## Way of Working

We squash-merge to `main`. Trunk-based; feature branches resolve in 1-2 days.
```

The first body line being `<!--` means empty. Do not read the example text as a practice.

---

## 2. Matching by topic

Headings can drift between files. Match by **topic**, not by exact heading text.

| Topic | Exact heading | Fallback: any `## ` heading containing |
|-------|---------------|----------------------------------------|
| Way of working | `## Way of Working` | `branch`, `merge` or `way` |
| Walking skeleton | `## Walking Skeleton` | `skeleton` |
| Testing | `## Testing Posture` | `test` |
| Deployment | `## Deployment` | `deploy` or `release` |
| Code style | `## Code Style` | `style` or `format` |
| Forbidden / Mandated | `## Forbidden` / `## Mandated` | (exact only) |

Match case-insensitively. When several headings match by fallback, use the first in the file.

For Construction's testing topic, read the explicit `Methodology` and `Ordering` statements separately from notes about
coverage or tooling. A narrower note that says nothing about cadence does not cancel a broader methodology. A narrower
methodology that contradicts a broader one is a conflict; see section 4.

---

## 3. Fallback chain

To get one operative practice for a decision, read the layers from most specific to least and use the first non-empty
section that does not conflict:

1. `phases/<phase>.md`, when it has a section for the topic
2. `project.md`
3. `team.md`
4. `org.md`

`org.md` ships with suggested defaults, so the chain normally ends there. If the section is empty even in `org.md`, do
not invent a practice. Ask the person, as a question with `[Answer]:` options, or write the assumption down and mark it
`[assumption]` in the artifact.

The fallback does not erase broader rules. Every applicable layer still applies, and a narrower layer only overrides
the topic it actually sets.

---

## 4. Conflicts

- **Narrower contradicts Mandated or Forbidden in `org.md`:** the org rule wins. Tell the person which rule it conflicts
  with, and do not follow the narrower one.
- **Narrower contradicts a broader non-mandated section:** the narrower layer wins for that topic.
- **Two narrower sections contradict each other** (for example `team.md` and `project.md` set different branch
  strategies): stop and ask the person which one stands. Do not guess.

---

## 5. Read protocol

```
def read_practice(topic):
  for layer in [phase.md, project.md, team.md, org.md]:  # phase.md from the skill; the others under aidlc/spaces/<space>/memory/
    section = match_section(layer, topic)              # section 2
    if section and not is_empty(section):              # section 1
      return section
  return ask_the_person(topic)                         # section 3, never a silent default
```

Read the layers at stage entry, before the stage's first question. Agents that shape a command or a question use the
same chain, so the person sees one consistent answer.

## 6. Example

A stage needs the way of working. The three layers read:

1. `project.md` `## Way of Working`: empty.
2. `team.md` `## Way of Working`: "We use GitFlow with `develop` as the integration branch."
3. `org.md` `## Way of Working`: "Integration branch: main".

The team layer wins, so the stage plans around `develop`. The Mandated and Forbidden rules of `org.md` still apply to
anything the team layer does not cover.
