Load when: a stage asks the extension opt-in questions for an intent, or the person asks to turn the property-based testing rules on, off or partial
# Property-based testing extension: opt-in

Copy the question below into the requirements-analysis questions file, as the next numbered question, once per intent. Replace `N` in its heading with the next free number in that file. Record the
answer as `## Recording the answer` in `references/extensions/_template/_template.opt-in.md` says, with `extension=property-based-testing`.

## Question N: Enforce the property-based testing (PBT) rules for this intent?

The PBT rules (PBT-01 to PBT-10) make code with business logic, data transformations, serialisation or stateful components tested with
generated inputs, alongside the example tests. Projects with business logic, data transformations, serialisation or state should enable
them in full. Projects with little algorithmic complexity can enable the partial mode, which keeps only the round-trip, invariant, generator,
shrinking and framework rules blocking. Simple create-read-update-delete applications, user-interface-only projects and thin integration
layers can skip them.

A) Yes, enforce all PBT rules as blocking (Recommended)

B) Partial, enforce only PBT-02, PBT-03, PBT-07, PBT-08 and PBT-09 as blocking; the rest are advisory

C) No, skip the PBT rules for this intent

X) Other (please specify)

[Answer]:

## Recording the answer

`A` and `B` are `enabled=yes`; `C` is `enabled=no`:

`python3 <skill>/scripts/aidlc.py audit EXTENSION_DECIDED extension=property-based-testing enabled=<yes|no>`

For `B`, also record the mode:

`python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=requirements-analysis question_kind=extension-mode decision=partial`

Then the `## Extensions` row: `| property-based-testing | yes or no | <timestamp> |`. Follow `references/extensions/_template/_template.opt-in.md`.
