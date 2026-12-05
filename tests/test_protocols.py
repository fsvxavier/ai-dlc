"""Conductor and protocol modules: files, load lines, required tokens, and command references.

Part A (this file's REQUIRED_FILES) covers the conductor and the first protocol modules.
Part B files are listed in PART_B_PENDING and skip until their module lands; moving a
name from PART_B_PENDING into REQUIRED_FILES makes it mandatory.
"""
import re
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
REFERENCES_DIR = ROOT / "skill" / "ai-dlc" / "references"
PROTOCOL_DIR = REFERENCES_DIR / "protocol"

# Part A: written by the conductor and protocol Part A dispatch.
REQUIRED_FILES = {
    "conductor.md": REFERENCES_DIR / "conductor.md",
    "protocol/core.md": PROTOCOL_DIR / "core.md",
    "protocol/questions.md": PROTOCOL_DIR / "questions.md",
    "protocol/summary.md": PROTOCOL_DIR / "summary.md",
    "protocol/reviewer.md": PROTOCOL_DIR / "reviewer.md",
    "protocol/reviewer-repair.md": PROTOCOL_DIR / "reviewer-repair.md",
    "protocol/reviewer-unit.md": PROTOCOL_DIR / "reviewer-unit.md",
    "protocol/ensemble.md": PROTOCOL_DIR / "ensemble.md",
    "protocol/collaborators.md": PROTOCOL_DIR / "collaborators.md",
    "protocol/learnings.md": PROTOCOL_DIR / "learnings.md",
    "protocol/sensors.md": PROTOCOL_DIR / "sensors.md",
    "protocol/governance.md": PROTOCOL_DIR / "governance.md",
}

# Part B: written by the Part B dispatch. Each entry skips while its file is missing.
PART_B_PENDING = {
    "protocol/construction.md": PROTOCOL_DIR / "construction.md",
    "protocol/checkpoint.md": PROTOCOL_DIR / "checkpoint.md",
    "protocol/loopback.md": PROTOCOL_DIR / "loopback.md",
    "protocol/wave.md": PROTOCOL_DIR / "wave.md",
    "protocol/recovery.md": PROTOCOL_DIR / "recovery.md",
    "protocol/changes.md": PROTOCOL_DIR / "changes.md",
    "protocol/parallel-units.md": PROTOCOL_DIR / "parallel-units.md",
    "protocol/errors.md": PROTOCOL_DIR / "errors.md",
    "protocol/overconfidence.md": PROTOCOL_DIR / "overconfidence.md",
    "protocol/content-validation.md": PROTOCOL_DIR / "content-validation.md",
    "protocol/terminology.md": PROTOCOL_DIR / "terminology.md",
    "protocol/diagrams.md": PROTOCOL_DIR / "diagrams.md",
    "protocol/depth-levels.md": PROTOCOL_DIR / "depth-levels.md",
}

ALL_FILES = {**REQUIRED_FILES, **PART_B_PENDING}

# Words that belong to the source runtime, not to this skill's files.
FORBIDDEN_BINDINGS = [
    r"\bengine\b",
    r"aidlc-orchestrate",
    r"\bdirective\b",
]

def _present_files():
    return [(name, path) for name, path in ALL_FILES.items() if path.is_file()]


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _subcommand_options():
    """Map each aidlc.py subcommand (and sensor name) to the option strings it accepts."""
    parser = aidlc.build_parser()
    top = next(a for a in parser._actions if a.__class__.__name__ == "_SubParsersAction")
    table = {}
    for name, sub in top.choices.items():
        options = {o for a in sub._actions for o in a.option_strings}
        inner = [a for a in sub._actions if a.__class__.__name__ == "_SubParsersAction"]
        if inner:
            for sname, ssub in inner[0].choices.items():
                table[f"{name} {sname}"] = {o for a in ssub._actions for o in a.option_strings}
        else:
            table[name] = options
    return table


# A command invocation: `aidlc.py <subcommand> [<sensor name>] ...` up to the end of the line.
_INVOKE = re.compile(r"aidlc\.py\s+([a-z][a-z-]*)(?:\s+([a-z][a-z-]*))?([^\n`]*)")
_FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")
_AUDIT_EVENT = re.compile(r"aidlc\.py\s+audit\s+([A-Z_]+)")


class ProtocolFilesTest(unittest.TestCase):
    def test_required_files_exist(self):
        missing = [name for name, path in REQUIRED_FILES.items() if not path.is_file()]
        self.assertEqual(missing, [], f"missing Part A protocol files: {missing}")

    def test_part_b_files_skip_until_their_dispatch_lands(self):
        missing = [name for name, path in PART_B_PENDING.items() if not path.is_file()]
        if missing:
            self.skipTest(f"Part B files not written yet: {', '.join(missing)}")
        self.assertEqual(missing, [])

    def test_every_present_file_starts_with_load_when(self):
        for name, path in _present_files():
            with self.subTest(file=name):
                first = _read(path).splitlines()[0] if _read(path) else ""
                self.assertTrue(first.startswith("Load when:"), f"first line is {first!r}")
                self.assertGreater(len(first), len("Load when: "), "trigger text is empty")

    def test_no_engine_or_runtime_bindings(self):
        for name, path in _present_files():
            text = _read(path)
            for pattern in FORBIDDEN_BINDINGS:
                with self.subTest(file=name, pattern=pattern):
                    self.assertIsNone(re.search(pattern, text, re.IGNORECASE),
                                      f"{name} matches {pattern}")

    def test_stage_citations_resolve_to_known_modules(self):
        known = {Path(name).name for name in ALL_FILES}
        cited = set()
        for path in (REFERENCES_DIR / "stages").rglob("*.md"):
            cited.update(re.findall(r"references/protocol/([a-z-]+\.md)", _read(path)))
        self.assertTrue(cited, "no stage cites a protocol module")
        self.assertEqual(sorted(cited - known), [], "stages cite modules that are not in the list")


class CoreProtocolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = REQUIRED_FILES["protocol/core.md"]
        cls.text = _read(cls.path) if cls.path.is_file() else ""

    def test_required_tokens(self):
        for token in ("HARD STOP", "GATE_APPROVED", "Request changes", "Looks correct"):
            with self.subTest(token=token):
                self.assertIn(token, self.text)

    def test_human_turn_command_and_gate_events(self):
        self.assertIn("human-turn --verbatim-stdin", self.text)
        for event in ("GATE_PRESENTED", "GATE_REJECTED", "REVIEW_REQUESTED"):
            with self.subTest(event=event):
                self.assertIn(event, self.text)

    def test_states_audit_before_marking_checkbox(self):
        self.assertRegex(self.text, r"audit[^\n]*GATE_APPROVED[\s\S]{0,400}\[x\]")


class QuestionsProtocolTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.path = REQUIRED_FILES["protocol/questions.md"]
        cls.text = _read(cls.path) if cls.path.is_file() else ""

    def test_required_tokens(self):
        self.assertIn("X) Other", self.text)
        self.assertIn("[Answer]:", self.text)

    def test_answers_command_is_named(self):
        self.assertIn("aidlc.py answers", self.text)


class CommandReferenceTest(unittest.TestCase):
    """Every aidlc.py command, sensor name, event and flag cited by a protocol file must exist."""

    @classmethod
    def setUpClass(cls):
        cls.table = _subcommand_options()

    def _citations(self):
        for name, path in _present_files():
            for match in _INVOKE.finditer(_read(path)):
                command, second, rest = match.group(1), match.group(2), match.group(3)
                if command == "sensor" and second is None:
                    continue  # a placeholder such as `sensor <name>`, not a command
                key = command
                if command == "sensor":
                    key = f"sensor {second}"
                yield name, key, rest

    def test_subcommands_and_sensors_exist(self):
        bad = []
        for name, key, _ in self._citations():
            if key not in self.table:
                bad.append((name, key))
        self.assertEqual(bad, [], f"unknown aidlc.py commands cited: {bad}")

    def test_cited_flags_exist_on_their_command(self):
        bad = []
        for name, key, rest in self._citations():
            if key not in self.table:
                continue
            for flag in _FLAG.findall(rest):
                if flag not in self.table[key] and flag != "--skill-dir":
                    bad.append((name, key, flag))
        self.assertEqual(bad, [], f"flags not accepted: {bad}")

    def test_cited_audit_events_are_known(self):
        bad = []
        for name, path in _present_files():
            for event in _AUDIT_EVENT.findall(_read(path)):
                if event not in aidlc.EVENTS:
                    bad.append((name, event))
        self.assertEqual(bad, [], f"unknown audit events: {bad}")


if __name__ == "__main__":
    unittest.main()
