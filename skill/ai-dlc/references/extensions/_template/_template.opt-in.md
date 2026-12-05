Load when: a stage asks the extension opt-in questions for an intent, or a new extension opt-in is written
# Extension opt-in: template

Copy the question below into the stage's questions file, as the next numbered question. Ask it once per intent. Replace `N` in its heading with the next free number in that file. Record the
answer as `## Recording the answer` in `references/extensions/_template/_template.md` says.

Replace `<name>` with the pack folder name, and `<Name>` with its title.

## Question N: Enforce the <Name> rules for this intent?

Enabling this extension makes the <Name> rules blocking for every stage they apply to. Production-bound work should enable them.
Prototypes and experiments can skip them.

A) Yes, enforce the <Name> rules as blocking (Recommended)

B) No, skip the <Name> rules for this intent

X) Other (please specify)

[Answer]:

## Recording the answer

When the answer is in, run `python3 <skill>/scripts/aidlc.py answers <questions file>` to confirm it is filled, then:

1. Record the decision. `A` is `enabled=yes`, `B` is `enabled=no`:

   ```
   python3 <skill>/scripts/aidlc.py audit EXTENSION_DECIDED extension=<name> enabled=<yes|no>
   ```

2. Add the row to the `## Extensions` table of `aidlc-state.md`, with the timestamp from `python3 <skill>/scripts/aidlc.py now`:

   `| <name> | yes or no | <timestamp> |`

   Replace the row if one already exists for `<name>`.

If the answer is `X) Other`, ask one follow-up question in the same file to settle yes or no. Do not guess.
