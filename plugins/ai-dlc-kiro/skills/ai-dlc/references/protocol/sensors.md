Load when: a stage's Sensors section or `sensors:` list runs the document checks on its artifacts, or a sensor reports a finding that must be fixed or reported
# Sensors: document checks

Sensors are deterministic checks on the Markdown artifacts. The script runs them, and each one prints a finding per
line. Run them with `python3 <skill>/scripts/aidlc.py sensor <name> ...`. Exit 0 means no finding, exit 1 means at least one
finding, and exit 2 means a usage error.

## The commands

- `sensor required-sections <artifact> --sections <heading> ...`: each heading must exist and have text under it.
- `sensor upstream-coverage <artifact> --upstream <file> ...`: every FR, NFR, US, UC or UNIT ID that the upstream files define
  must be cited in the artifact. The check passes trivially when the upstream files define no IDs. Pass `--upstream` with every
  file after it, and only files that exist.
- `sensor traceability <trace.json>`: checks a trace file for gaps and orphans. The shared inception check reads
  `inception/traceability.json` only. A Unit's `traceability.json` is checked by hand, as the Unit's stage file says.
- `sensor claim-sources <artifact> --sections <heading> ...`: each paragraph in those sections needs a `[source: ...]` tag or an
  `[assumption]` tag.
- `sensor unit-dag <units.md>`: the dependencies between Units must form an acyclic graph.

Each stage file lists the sensors it runs and the headings to pass. Use exactly those headings.

## How the scope applies them

The scope's `sensors` key sets the mode:

- `on`: blocking. Fix every finding and run the sensor again. Do not present the gate while a finding remains.
- `advisory`: report. Print the findings in the gate message, and go on to the gate.
- `off`: no sensor runs. Say so in the gate message as "sensors off by scope".

## Overriding a blocking sensor

A blocking sensor can be overridden only by the person. When they ask to accept a finding, ask once, in the questions file, what they
want: fix it, or accept it as it stands. Record their choice with
`python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=sensor-override decision=<accept|fix>`.
Never override a sensor on your own.

## Extension rules (blocking)

An enabled extension (a `yes` row in the state's `## Extensions` table) adds rule checks to the stages in its "Stage applicability"
table. See `references/extensions/<name>/<name>.md`. These checks are blocking, whatever the scope's `sensors` key says:

- Judge each rule against the stage's artifacts as `Met`, `Not Met` or `N/A`. `N/A` is written with its reason in the gate message.
- List each `Not Met` rule in the gate message under `<Name> Findings` (for example `Security Findings`), with its rule ID and a
  one-line description.
- The gate does not pass while a finding is open. When the person asks to approve, fix the artifact, check the rule again and show
  the gate again.
- Only the person can accept a finding. Ask once, in the questions file. If they accept it, record
  `python3 <skill>/scripts/aidlc.py audit DECISION_RECORDED stage=<slug> question_kind=extension-override decision=accept subject=<RULE-ID>`.
  Add `unit=<unit>` for a per-unit stage. The latest record per `question_kind` and `subject` stands, and an override applies only to
  the stage (and unit) where it was recorded.
  Never accept a finding on your own.

## Quality targets

A sensor checks the shape of a document. It does not decide whether a number is right. A coverage floor, a latency target or a test
result is checked against its source, as the stage says, and never by weakening the threshold to pass.
