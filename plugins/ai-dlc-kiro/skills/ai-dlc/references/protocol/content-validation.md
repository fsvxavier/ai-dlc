Load when: a file with a diagram, a Mermaid block, JSON, a table or required headings is about to be written, or a sensor reports a shape finding
# Content validation before writing

Check content before it is written to a file. A file that fails its own format is harder to use than a file that was
written once, correctly. Validate the parts that have a format; the stage's sensors check the rest after the write.

## Before the write

- **Headings.** Use the exact headings the stage's `required_sections` list. A heading with no text under it is not a section.
- **Tables.** Every row has as many cells as the header. Keep an empty cell empty, not a dash that means nothing.
- **JSON.** A file such as `traceability.json` must parse. Read it back and check the brackets, the commas and the quotes.
  Each `id` and `status` uses the values the stage file names.
- **Mermaid.** Node IDs use letters, digits and underscores only. Quote each label and escape the quote marks inside it.
  Start with a valid diagram type line. Every edge connects two nodes that exist. Match the nodes to the artifacts they name.
- **ASCII diagrams.** Follow `diagrams.md`: only `+`, `-`, `|`, `^`, `v`, `<`, `>`, letters and spaces. Every line of a box
  has the same width, so the corners line up.
- **Identifiers.** Each ID is written in the form its stage uses (`US-001.2`, `NFR-001.1`, `UNIT-001`). Check that every ID
  you cite is defined upstream.

## After the write

Run the sensors the stage names, with the exact headings it lists:

- `python3 <skill>/scripts/aidlc.py sensor required-sections <artifact> --sections <headings>`
- `python3 <skill>/scripts/aidlc.py sensor claim-sources <artifact> --sections <headings>`, for sections whose paragraphs must
  carry a `[source: ...]` or an `[assumption]` tag.

A sensor finding is fixed before the gate is shown, when the scope's `sensors` key is `on`. When it is `advisory`, the finding
goes in the gate message (`sensors.md`).

## When a format cannot be made valid

1. Fix it if you can. Do not drop the content to make the check pass.
2. If a diagram still will not validate, give a text version of the same content next to it. The text version is what the
   reader relies on, so it has the same nodes and the same relations.
3. Record the fallback in the artifact's Limitations or Deviations section.
4. Do not block the stage on a diagram alone, unless the stage's own steps require the diagram.

Never write content you have not checked against its format, and never write a file that you know will fail its sensor.
