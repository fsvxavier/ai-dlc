Load when: a new extension rule pack is written, or a stage with an enabled extension must check that pack's rules
# Extension rule pack: template

An extension is an opt-in set of rules. It is a pair of files in its own folder under `references/extensions/<name>/`:

- `<name>.md`: the rules. This file. The stages read it when the extension is enabled.
- `<name>.opt-in.md`: the question that enables the extension. A stage copies it into its questions file once per intent.

The pair is the whole contract. Nothing else turns an extension on: not an environment variable, not a scope key, not an
edit of this file.

## Structure of `<name>.md`

Use these sections, in this order:

1. `Load when:` as the first line.
2. `## Overview`: what the rules protect and for whom, in three or four sentences.
3. `## Enforcement`: that every rule is blocking unless the person has chosen a partial mode in the opt-in, and how a rule is
   judged `Met`, `Not Met` or `N/A`.
4. `## Stage applicability`: a table with one row per stage slug that checks rules, with the rule IDs for that stage:

   | Stage | Rules | When |
   |---|---|---|
   | `nfr-design` | <PREFIX>-01, <PREFIX>-02 | design artifacts must show each rule |

   Use only the stage slugs of `references/stage-table.md`. A stage with no row has no checks from this pack.
5. One heading per rule, with the ID in sequence from 01 and no gaps: `## Rule <PREFIX>-01: <Title>`. Each rule has:
   - `**Rule**:` the requirement, stated in plain words and in the skill's vendor-neutral terms.
   - `**Verification**:` a bullet list of checks. Each check is something a reader can see in an artifact or in code.
6. `## Blocking findings`: a short pointer to `references/protocol/sensors.md` (section "Extension rules (blocking)").

Name the ID prefix once and use it everywhere. Do not name vendors or products in a rule; describe the control in general
terms (a managed key service, object storage, a central log service).

## Structure of `<name>.opt-in.md`

1. `Load when:` as the first line.
2. A short paragraph on what enabling the extension means.
3. One question in the questions-file format of `references/protocol/questions.md`: `## Question N: <title>` (N is replaced by the next free number in the stage's questions file), the question text,
   lettered options, one option marked `(Recommended)`, `X) Other (please specify)` last, and a blank `[Answer]:` tag.
4. `## Recording the answer`: the record the stage writes once the answer is in:

   ```
   python3 <skill>/scripts/aidlc.py audit EXTENSION_DECIDED extension=<name> enabled=<yes|no>
   ```

   and the row for `## Extensions` in `aidlc-state.md`: `| <name> | yes or no | <timestamp from python3 <skill>/scripts/aidlc.py now> |`.
   A row for the extension that already exists is replaced, never duplicated. The question is not asked again once a row exists.

## Blocking behaviour

Every rule in an enabled pack is blocking by default. For each stage the pack applies to:

- Check the stage's artifacts against the rules for that stage. A rule that does not apply is `N/A`, with its reason written in
  the gate message. `N/A` is not a finding.
- Each rule that is `Not Met` is a finding. List every finding in the gate message under a section named `<Name> Findings`,
  with the rule ID and a one-line description.
- While a finding is open, the gate does not pass on the person's request. Fix the artifact, check the rule again, and show the
  gate again.
- Only the person can accept a finding. Ask once, in the stage's questions file. If they accept it, record
  `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=extension-override decision=accept subject=<RULE-ID>`.
  Add `unit=<unit>` for a per-unit stage. An override applies only to the stage (and unit) where it was recorded. The latest
  record per `question_kind` and `subject` stands.
  Never accept a finding on your own, and never record an override the person did not give.
- The scope's `sensors` key does not switch an extension off. Only the opt-in does.
- The gate's two replies keep their meaning. `Approve and continue` is not taken while a finding is open. The person answers
  `Request changes` to have the finding fixed, or records an override for it as above.

## Checklist for a new pack

- [ ] Both files exist, and the opt-in file is the same name with `.opt-in` before the extension.
- [ ] The first line of each file is `Load when:`.
- [ ] Rule IDs run from 01 with no gaps, and each rule has a `**Verification**` list.
- [ ] The stage applicability table names only real stage slugs.
- [ ] The opt-in asks one question with exactly one `(Recommended)` option, and records `EXTENSION_DECIDED`.
- [ ] No vendor or product names appear in the rules.
