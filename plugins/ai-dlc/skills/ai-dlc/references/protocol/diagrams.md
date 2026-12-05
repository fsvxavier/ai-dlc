Load when: a stage asks for a diagram, a mockup, a component or flow drawing, or an artifact will carry an ASCII drawing or a Mermaid block
# Diagrams

## Which form

Use the form the stage names. The stage file is the authority:

- **ASCII** where the stage says so (for example the rough mockups in ideation). Draw it as text in the artifact, with no image files.
- **Mermaid** where the stage names it (for example the component diagram of `domain-design.md`, or the entity diagram of
  `functional-design.md`). Put it in a fenced `mermaid` block.
- **Either** where the stage says ASCII or Mermaid (for example the refined mockups). Pick one per diagram, and do not mix forms
  within one diagram.

A diagram shows only what the artifacts say. Its nodes use the names of the components, screens or Units in the artifacts.

## ASCII rules

- Use only `+`, `-`, `|`, `^`, `v`, `<`, `>`, letters, digits and spaces. Do not use box-drawing characters, and do not use tabs.
- Corners are `+`. Every line of a box has exactly the same number of characters, counting the spaces, so the corners line up
  in a monospace font.
- Arrows are `-->`, `<--`, `|` with a label line, or `v` for downward flow.

```
+----------+     +----------+
|  Input   | --> |  Check   |
+----------+     +----------+
                      |
                      | valid
                      v
                 +----------+
                 |  Store   |
                 +----------+
```

Nest a box by placing it inside the outer box's lines, with the same width rule applied to every line.

## Mermaid rules

- Start with the diagram type line that the stage names, such as `graph` or `erDiagram`.
- Node IDs use letters, digits and underscores only. Labels are in double quotes, and a quote inside a label is escaped.
- Every edge the artifacts state is drawn once, and labelled where the artifact labels it.
- Put a short text list of the same relations under the block, so the content survives a renderer that fails.

## Before you write

Run the checks in `content-validation.md`. A diagram that does not validate is fixed, or replaced by its text version with
the fallback recorded in the artifact.
