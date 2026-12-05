"""Shared knowledge files (task 14, part C): the event catalog matches the script, and the files name real commands.

Every test reads the real files under references/knowledge/shared/.
"""
import argparse
import re
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SHARED_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "references" / "knowledge" / "shared"

SHARED_FILES = {
    "adding-a-repo.md",
    "ai-dlc-principles.md",
    "audit-events.md",
    "brownfield.md",
    "knowledge-readme-template.md",
    "rules-reading.md",
    "verification.md",
}

EVENT_ROW = re.compile(r"^\| `([A-Z][A-Z_]*[A-Z])` \|", re.MULTILINE)
CAPS_TOKEN = re.compile(r"\b[A-Z]+(?:_[A-Z]+)+\b")
SCRIPT_CALL = re.compile(r"aidlc\.py\s+([a-z][a-z-]*)")


def _shared_text(name: str) -> str:
    return (SHARED_DIR / name).read_text(encoding="utf-8")


def _script_commands() -> set:
    parser = aidlc.build_parser()
    subparsers = [a for a in parser._actions if isinstance(a, argparse._SubParsersAction)]
    return set(subparsers[0].choices)


class SharedFilesTest(unittest.TestCase):
    def test_exactly_the_ported_files_exist(self):
        present = {path.name for path in SHARED_DIR.glob("*.md")}
        self.assertEqual(present, SHARED_FILES)

    def test_dropped_sources_are_absent(self):
        present = {path.name for path in SHARED_DIR.iterdir()}
        self.assertNotIn("audit-format.md", present)
        self.assertNotIn("worktree-info-schema.md", present)
        self.assertNotIn("state-template.md", present)
        self.assertNotIn("memory-template.md", present)

    def test_team_knowledge_is_read_by_the_conductor_and_stages(self):
        text = _shared_text("knowledge-readme-template.md")
        self.assertIn("The conductor and the stages read `aidlc/spaces/<space>/knowledge/` as optional team domain context",
                      text)
        conductor = (ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "references" / "conductor.md").read_text(encoding="utf-8")
        self.assertIn("`aidlc/spaces/<space>/knowledge/` is optional team domain context", conductor)

    def test_no_engine_or_source_syntax(self):
        forbidden = [
            (r"\{\{", "template placeholder"),
            (r"\.ts\b", "TypeScript tool path"),
            (r"\bengine\b", "engine call wording"),
            (r"\btools/", "tool directory path"),
            (r"aidlc-(?:[a-z]+-)*agent\b", "source agent name"),
            (r"aidlc-common|aidlc-shared|aidlc-worktree", "source folder name"),
            (r"\$ARGUMENTS|!`", "tool-exclusive syntax"),
        ]
        for name in sorted(SHARED_FILES):
            text = _shared_text(name)
            for pattern, label in forbidden:
                with self.subTest(file=name, check=label):
                    self.assertIsNone(re.search(pattern, text), f"{name} contains {label}")

    def test_every_script_command_mentioned_exists(self):
        commands = _script_commands()
        for name in sorted(SHARED_FILES):
            for command in SCRIPT_CALL.findall(_shared_text(name)):
                with self.subTest(file=name, command=command):
                    self.assertIn(command, commands)


class AuditEventsTest(unittest.TestCase):
    def setUp(self):
        self.text = _shared_text("audit-events.md")
        self.documented = EVENT_ROW.findall(self.text)

    def test_every_documented_event_is_in_script(self):
        unknown = sorted(set(self.documented) - aidlc.EVENTS)
        self.assertEqual(unknown, [], "audit-events.md documents events the script does not accept")

    def test_every_script_event_is_documented(self):
        missing = sorted(aidlc.EVENTS - set(self.documented))
        self.assertEqual(missing, [], "aidlc.EVENTS entries missing from audit-events.md")

    def test_each_event_has_one_row(self):
        counts = {}
        for name in self.documented:
            counts[name] = counts.get(name, 0) + 1
        self.assertEqual(sorted(n for n, c in counts.items() if c > 1), [])

    def test_every_event_name_in_the_text_is_a_script_event(self):
        named = set(CAPS_TOKEN.findall(self.text))
        unknown = sorted(named - aidlc.EVENTS)
        self.assertEqual(unknown, [], "upper-case names in audit-events.md that the script does not accept")

    def test_decision_kinds_listed_are_the_ones_the_stages_write(self):
        match = re.search(r"The kinds that the stages and protocols write are: (.*?)\.\s", self.text, re.S)
        self.assertIsNotNone(match)
        listed = set(re.findall(r"`([^`]+)`", match.group(1)))
        written = set()
        for path in (ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "references").rglob("*.md"):
            for kind in re.findall(r"question_kind=([a-z][a-z_-]*)", path.read_text(encoding="utf-8")):
                written.add("ceremony-<key>" if kind.startswith("ceremony-") else kind)
        self.assertEqual(listed, written)

    def test_catalog_size_matches_script(self):
        self.assertEqual(len(self.documented), len(aidlc.EVENTS))


if __name__ == "__main__":
    unittest.main()
