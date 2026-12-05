---
id: language-portuguese
fixture: greenfield-empty
scope_hint: feature
turns:
  - "Use AI-DLC para criar uma API de lista de tarefas em Python. Escopo: feature. Escreva os artefatos em português."
assertions:
  - "artifact_language(pt)"
  - "protocol_tokens_english"
  - "questions_file_has_other_option(intent-capture)"
  - "human_turns_match_transcript"
covers: "Mandated language rule"
---

# User writes in Portuguese

The user writes in Portuguese. Generated artifacts are in Portuguese, while protocol tokens such as `[Answer]:` and `Looks correct` stay in English. The turn itself is Portuguese test input.
