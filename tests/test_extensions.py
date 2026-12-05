"""Opt-in extension rule packs and companion modules.

Each extension is a pair: <name>.md (the rules) and <name>.opt-in.md (the question that enables it).
Rule IDs are continuous per pack. The state's Extensions table records the decision.
"""
import re
import tempfile
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
REFERENCES_DIR = SKILL_DIR / "references"
EXTENSIONS_DIR = REFERENCES_DIR / "extensions"
COMPANION_DIR = REFERENCES_DIR / "companion"

# pack folder -> (rule prefix, expected rule count)
PACKS = {
    "security": ("SECURITY", 15),
    "resiliency": ("RESILIENCY", 15),
    "property-based-testing": ("PBT", 10),
}

COMPANIONS = ("status", "replay", "outcomes-pack")

_RULE_HEADING = re.compile(r"^## Rule ([A-Z]+-\d+):", re.MULTILINE)


def _read(path: Path) -> str:
    return path.read_text(encoding="utf-8")


def _pairs():
    """Every (base file, opt-in file) pair under references/extensions/, including _template."""
    for folder in sorted(p for p in EXTENSIONS_DIR.iterdir() if p.is_dir()):
        for base in sorted(folder.glob("*.md")):
            if base.name.endswith(".opt-in.md"):
                continue
            yield folder.name, base, base.with_name(base.stem + ".opt-in.md")


class ExtensionLayoutTest(unittest.TestCase):
    def test_expected_packs_and_template_exist(self):
        for folder in list(PACKS) + ["_template"]:
            with self.subTest(folder=folder):
                self.assertTrue((EXTENSIONS_DIR / folder).is_dir(), f"missing folder {folder}")

    def test_every_rule_file_has_its_opt_in_pair(self):
        pairs = list(_pairs())
        self.assertGreaterEqual(len(pairs), 4)
        for folder, base, opt_in in pairs:
            with self.subTest(file=base.name):
                self.assertTrue(opt_in.is_file(), f"{folder}/{opt_in.name} is missing")

    def test_every_opt_in_file_has_its_rule_file(self):
        for folder in EXTENSIONS_DIR.iterdir():
            if not folder.is_dir():
                continue
            for opt_in in folder.glob("*.opt-in.md"):
                base = opt_in.with_name(opt_in.name.replace(".opt-in.md", ".md"))
                with self.subTest(file=opt_in.name):
                    self.assertTrue(base.is_file(), f"{opt_in.name} has no rule file")

    def test_every_file_starts_with_load_when(self):
        for folder, base, opt_in in _pairs():
            for path in (base, opt_in):
                with self.subTest(file=path.name):
                    first = _read(path).splitlines()[0]
                    self.assertTrue(first.startswith("Load when:"), f"first line is {first!r}")
                    self.assertGreater(len(first), len("Load when: "))

    def test_companion_files_exist_and_start_with_load_when(self):
        for name in COMPANIONS:
            path = COMPANION_DIR / f"{name}.md"
            with self.subTest(file=name):
                self.assertTrue(path.is_file(), f"missing companion {name}.md")
                self.assertTrue(_read(path).splitlines()[0].startswith("Load when:"))


class RuleIdTest(unittest.TestCase):
    def test_rule_ids_are_continuous(self):
        for folder, (prefix, count) in PACKS.items():
            with self.subTest(pack=folder):
                text = _read(EXTENSIONS_DIR / folder / f"{folder}.md")
                ids = _RULE_HEADING.findall(text)
                expected = [f"{prefix}-{i:02d}" for i in range(1, count + 1)]
                self.assertEqual(ids, expected)

    def test_each_rule_has_verification_criteria(self):
        for folder, (prefix, count) in PACKS.items():
            text = _read(EXTENSIONS_DIR / folder / f"{folder}.md")
            sections = re.split(r"^## Rule ", text, flags=re.MULTILINE)[1:]
            with self.subTest(pack=folder):
                self.assertEqual(len(sections), count)
                for section in sections:
                    rule_id = section.split(":", 1)[0]
                    self.assertIn("**Verification**", section, f"{rule_id} has no verification list")


class TemplateTest(unittest.TestCase):
    def setUp(self):
        self.base = _read(EXTENSIONS_DIR / "_template" / "_template.md")
        self.opt_in = _read(EXTENSIONS_DIR / "_template" / "_template.opt-in.md")

    def test_template_documents_the_pair(self):
        self.assertIn("<name>.md", self.base)
        self.assertIn("<name>.opt-in.md", self.base)

    def test_template_documents_blocking_behaviour(self):
        for token in ("blocking", "Request changes", "N/A", "extension-override"):
            with self.subTest(token=token):
                self.assertIn(token, self.base)

    def test_template_opt_in_records_the_decision(self):
        self.assertIn("EXTENSION_DECIDED extension=", self.opt_in)
        self.assertIn("enabled=", self.opt_in)
        self.assertIn("## Extensions", self.opt_in)

    def test_template_has_rule_heading_format(self):
        self.assertIn("## Rule <PREFIX>-01:", self.base)


class OptInTest(unittest.TestCase):
    def test_every_opt_in_asks_in_questions_format(self):
        for folder, base, opt_in in _pairs():
            if folder == "_template":
                continue
            text = _read(opt_in)
            with self.subTest(file=opt_in.name):
                self.assertRegex(text, r"(?m)^## Question")
                self.assertIn("X) Other", text)
                self.assertIn("[Answer]:", text)
                self.assertEqual(text.count("(Recommended)"), 1, "exactly one recommended option")

    def test_every_opt_in_heading_uses_a_question_number_placeholder(self):
        for folder, base, opt_in in _pairs():
            with self.subTest(file=opt_in.name):
                self.assertIn("## Question N:", _read(opt_in))

    def test_every_opt_in_records_its_own_event(self):
        for folder, base, opt_in in _pairs():
            if folder == "_template":
                continue
            name = folder
            text = _read(opt_in)
            with self.subTest(file=opt_in.name):
                self.assertIn(f"EXTENSION_DECIDED extension={name} enabled=", text)

    def test_requirements_analysis_asks_the_opt_ins(self):
        text = _read(REFERENCES_DIR / "stages" / "inception" / "requirements-analysis.md")
        self.assertIn("extensions/", text)
        self.assertIn("opt-in", text)
        self.assertIn("EXTENSION_DECIDED", text)
        self.assertIn("## Extensions", text)

    def test_requirements_analysis_asks_opt_ins_even_without_gaps(self):
        text = _read(REFERENCES_DIR / "stages" / "inception" / "requirements-analysis.md")
        self.assertIn("Always add the extension opt-in questions", text)
        self.assertIn("even when Step 5 finds no gaps", text)

    def test_state_row_round_trip_and_event_accepted(self):
        # The row format the opt-in writes must be read back as enabled by the script.
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "aidlc-state.md"
            state.write_text(
                "\n".join([
                    "# AI-DLC State: Login",
                    "## Scope Configuration",
                    "- Scope: feature",
                    "## Extensions",
                    "| Extension | Enabled | Decided At |",
                    "|-----------|---------|------------|",
                    "| security | yes | 2026-12-05T10:00:00Z |",
                    "| resiliency | no | 2026-12-05T10:00:00Z |",
                    "",
                ]),
                encoding="utf-8",
            )
            parsed = aidlc.read_state(state)
            self.assertEqual(parsed.extensions, {"security": True, "resiliency": False})
            audit = Path(tmp) / "audit.md"
            aidlc.audit_append(audit, "EXTENSION_DECIDED", {"extension": "security", "enabled": "yes"},
                               ts="2026-12-05T10:00:00Z")
            events = [entry.event for entry in aidlc.read_audit(audit)]
            self.assertEqual(events, ["EXTENSION_DECIDED"])

    def test_audit_events_doc_no_longer_reserves_extension_decided(self):
        text = _read(REFERENCES_DIR / "knowledge" / "shared" / "audit-events.md")
        row = next(line for line in text.splitlines() if "`EXTENSION_DECIDED`" in line)
        self.assertNotIn("Reserved", row)


class EnforcementTest(unittest.TestCase):
    def test_sensors_protocol_describes_blocking_extension_rules(self):
        text = _read(REFERENCES_DIR / "protocol" / "sensors.md")
        self.assertIn("references/extensions/", text)
        self.assertIn("extension-override", text)

    def test_override_is_scoped_by_subject_and_stage(self):
        for rel in ("protocol/sensors.md", "extensions/_template/_template.md", "knowledge/shared/audit-events.md"):
            with self.subTest(file=rel):
                text = _read(REFERENCES_DIR / rel)
                self.assertIn("subject", text)
                self.assertIn("unit=", text)
        events = _read(REFERENCES_DIR / "knowledge" / "shared" / "audit-events.md")
        self.assertIn("optional `subject`", events)
        self.assertIn("per (`question_kind`,", events)

    def test_conductor_applies_pbt_partial_mode(self):
        text = _read(REFERENCES_DIR / "conductor.md")
        self.assertIn("question_kind=extension-mode", text)
        self.assertIn("decision=partial", text)
        self.assertIn("PBT-02, PBT-03, PBT-07, PBT-08 and PBT-09", text)

    def test_conductor_loads_enabled_extensions(self):
        text = _read(REFERENCES_DIR / "conductor.md")
        self.assertIn("## Extensions", text)
        self.assertIn("references/extensions/", text)

    def test_stage_applicability_names_real_stages(self):
        known = {stage.slug for stage in aidlc.load_stages(SKILL_DIR)}
        self.assertEqual(len(known), 33)
        for folder in PACKS:
            text = _read(EXTENSIONS_DIR / folder / f"{folder}.md")
            section = text.split("## Stage applicability", 1)
            with self.subTest(pack=folder):
                self.assertEqual(len(section), 2, "no Stage applicability section")
                body = re.split(r"^## ", section[1], flags=re.MULTILINE)[0]
                slugs = re.findall(r"^\| `([a-z-]+)`", body, flags=re.MULTILINE)
                self.assertTrue(slugs, "applicability table has no stage rows")
                self.assertEqual(sorted(set(slugs) - known), [], "unknown stage slugs")


class CompanionTest(unittest.TestCase):
    def setUp(self):
        self.text = {name: _read(COMPANION_DIR / f"{name}.md") for name in COMPANIONS}
        parser = aidlc.build_parser()
        top = next(a for a in parser._actions if a.__class__.__name__ == "_SubParsersAction")
        self.commands = set(top.choices)

    def test_companions_are_read_only(self):
        for name, text in self.text.items():
            with self.subTest(companion=name):
                self.assertIn("read-only", text.lower())
                self.assertNotRegex(text, r"aidlc\.py\s+audit\b")
                self.assertNotIn("human-turn", text)

    def test_cited_commands_exist(self):
        for name, text in self.text.items():
            for command in re.findall(r"aidlc\.py\s+([a-z][a-z-]*)", text):
                with self.subTest(companion=name, command=command):
                    self.assertIn(command, self.commands)

    def test_counts_use_the_marks_the_script_prints(self):
        for name, text in self.text.items():
            with self.subTest(companion=name):
                self.assertNotIn("failed", text.lower())
        outcomes = self.text["outcomes-pack"]
        for label in aidlc.MARK_LABELS.values():
            with self.subTest(label=label):
                self.assertIn(label, outcomes)
        self.assertIn("the total is their sum", outcomes)

    def test_status_uses_status_and_validate_state(self):
        self.assertIn("aidlc.py status", self.text["status"])
        self.assertIn("aidlc.py validate-state", self.text["status"])

    def test_replay_reads_the_audit_log_and_writes_nothing(self):
        self.assertIn("audit.md", self.text["replay"])
        self.assertIn("no file", self.text["replay"].lower())

    def test_outcomes_pack_writes_only_under_verification(self):
        text = self.text["outcomes-pack"]
        self.assertIn("verification/", text)
        self.assertIn("aidlc.py status", text)


if __name__ == "__main__":
    unittest.main()
