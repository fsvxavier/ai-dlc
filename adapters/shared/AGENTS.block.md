## AI-DLC

This project uses the `ai-dlc` skill. The installer placed it in the skill folder for your tool.

- For any AI-DLC or `aidlc` request, load the skill and follow its conductor instructions.
- While an AI-DLC intent is active, record each message the person sends with `aidlc.py human-turn`: verbatim, with secrets replaced by `[REDACTED]` (the skill's hooks do this where the tool supports them).
- Never approve a gate on the person's behalf. Present the gate and wait for their words.
