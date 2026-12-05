"""Document sensors and questions-file answers of aidlc.py."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from tests._load import SCRIPT_PATH, load_aidlc

aidlc = load_aidlc()
FIXTURES = Path(__file__).resolve().parent / "fixtures" / "sensors"
COMPLETE = FIXTURES / "artifact-complete.md"
GAPS = FIXTURES / "artifact-gaps.md"
UPSTREAM = FIXTURES / "upstream.md"


class TempRootMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def write(self, name: str, text: str) -> Path:
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            capture_output=True,
            encoding="utf-8",
            cwd=self.root,
        )


class TestRequiredSections(TempRootMixin, unittest.TestCase):
    def test_required_sections_pass_when_present(self):
        findings = aidlc.sensor_required_sections(COMPLETE, ["Goals", "Scope", "Risks"])
        self.assertEqual(findings, [])

    def test_required_sections_comment_only_is_empty(self):
        findings = aidlc.sensor_required_sections(GAPS, ["Goals", "Scope", "Risks", "Compliance"])
        self.assertEqual(findings, ['empty section: "Risks"', 'missing section: "Compliance"'])

    def test_required_sections_match_case_insensitively(self):
        self.assertEqual(aidlc.sensor_required_sections(COMPLETE, ["goals"]), [])

    def test_required_sections_ignore_headings_inside_code_fences(self):
        findings = aidlc.sensor_required_sections(COMPLETE, ["Fenced heading"])
        self.assertEqual(findings, ['missing section: "Fenced heading"'])

    def test_headings_up_to_level_six_are_sections(self):
        path = self.write("deep.md", "# Doc\n\n##### Deep\n\nText here.\n\n###### Deeper\n\nMore text.\n")
        self.assertEqual(aidlc.sensor_required_sections(path, ["Deep", "Deeper"]), [])
        # "Deeper" is nested under "Deep", so its paragraph belongs to the Deep body too.
        self.assertEqual(aidlc.sensor_claim_sources(path, ["Deep"]), [
            'untagged paragraph in "Deep": Text here.',
            'untagged paragraph in "Deep": More text.',
        ])

    def test_non_utf8_artifact_exits_1_via_cli(self):
        path = self.root / "latin1.md"
        path.write_bytes("## Goals\n\nSoluções rápidas.\n".encode("latin-1"))
        result = self.run_cli("sensor", "required-sections", str(path), "--sections", "Goals")
        self.assertEqual(result.returncode, 1)
        self.assertIn("latin1.md", result.stderr)

    def test_required_section_with_only_subsections_is_not_empty(self):
        path = self.write("nested.md", "# Doc\n\n## Outer\n\n### Inner\n\nText here.\n")
        self.assertEqual(aidlc.sensor_required_sections(path, ["Outer"]), [])


class TestUpstreamCoverage(TempRootMixin, unittest.TestCase):
    def test_upstream_coverage_passes_when_every_id_is_cited(self):
        self.assertEqual(aidlc.sensor_upstream_coverage(COMPLETE, [UPSTREAM]), [])

    def test_upstream_coverage_ignores_mere_references(self):
        # Only definition positions (heading text, list item, table first cell) define an ID.
        upstream = self.write("upstream-refs.md", (
            "# Upstream\n\n"
            "## FR-001 Users sign in.\n\n"
            "The reset flow is covered by FR-009, which lives elsewhere.\n\n"
            "| ID | Text |\n| --- | --- |\n| NFR-001 | Fast sign-in. |\n\n"
            "- **US-001** As a user I sign in.\n"
            "- mentions UC-007 only in passing\n"
        ))
        artifact = self.write("artifact.md", "## Goals\n\nNothing cited here.\n")
        findings = aidlc.sensor_upstream_coverage(artifact, [upstream])
        self.assertEqual(findings, [
            "not cited: FR-001 (from upstream-refs.md)",
            "not cited: NFR-001 (from upstream-refs.md)",
            "not cited: US-001 (from upstream-refs.md)",
        ])

    def test_upstream_coverage_missing_id(self):
        # GAPS cites FR-001 only; its comment mentions FR-002 and US-001, which must not count.
        findings = aidlc.sensor_upstream_coverage(GAPS, [UPSTREAM])
        self.assertEqual(findings, [
            "not cited: FR-002 (from upstream.md)",
            "not cited: NFR-001 (from upstream.md)",
            "not cited: US-001 (from upstream.md)",
        ])


class TestTraceability(TempRootMixin, unittest.TestCase):
    def test_traceability_passes_on_complete_chain(self):
        self.assertEqual(aidlc.sensor_traceability(FIXTURES / "trace-ok.json"), [])

    def test_traceability_reports_gap_and_orphan(self):
        findings = aidlc.sensor_traceability(FIXTURES / "trace-gap-orphan.json")
        self.assertEqual(sorted(findings), [
            "GAP:FR-002", "GAP:US-002", "ORPHAN:UNIT-009", "ORPHAN:US-404",
        ])

    def test_traceability_requirement_linked_directly_to_unit_passes(self):
        # Units generation after a skipped user-stories stage: no stories, requirement -> unit.
        path = self.write("trace.json", json.dumps({
            "requirements": [{"id": "FR-001", "stories": [], "units": ["UNIT-001"]}],
            "units": [{"id": "UNIT-001"}],
        }))
        self.assertEqual(aidlc.sensor_traceability(path), [])

    def test_traceability_dangling_requirement_unit_ref_is_orphan(self):
        path = self.write("trace.json", json.dumps({
            "requirements": [{"id": "FR-001", "stories": [], "units": ["UNIT-404"]}],
            "units": [{"id": "UNIT-001"}],
        }))
        self.assertEqual(sorted(aidlc.sensor_traceability(path)), [
            "GAP:FR-001", "ORPHAN:UNIT-404",
        ])

    def test_traceability_dangling_unit_ref_is_orphan_even_when_a_story_covers(self):
        path = self.write("trace.json", json.dumps({
            "requirements": [{"id": "FR-001", "stories": ["US-001"], "units": ["UNIT-404"]}],
            "stories": [{"id": "US-001", "units": ["UNIT-001"]}],
            "units": [{"id": "UNIT-001"}],
        }))
        self.assertEqual(aidlc.sensor_traceability(path), ["ORPHAN:UNIT-404"])

    def test_traceability_rejects_invalid_json(self):
        path = self.write("trace.json", "{not json")
        with self.assertRaises(aidlc.AidlcError):
            aidlc.sensor_traceability(path)

    def test_traceability_rejects_malformed_shapes(self):
        cases = {
            "string where list expected": '{"requirements": [{"id": "FR-001", "stories": "US-001"}]}',
            "number where list expected": '{"stories": [{"id": "US-001", "units": 3}]}',
            "unhashable id": '{"requirements": [{"id": ["FR-001"], "stories": []}]}',
            "unhashable reference": '{"stories": [{"id": "US-001", "units": [["UNIT-001"]]}]}',
            "missing id": '{"units": [{"name": "UNIT-001"}]}',
        }
        for label, text in cases.items():
            with self.subTest(label):
                path = self.write("bad-trace.json", text)
                with self.assertRaises(aidlc.AidlcError):
                    aidlc.sensor_traceability(path)

    def test_traceability_rejects_malformed_shapes_via_cli(self):
        path = self.write("bad-trace.json", '{"requirements": [{"id": ["FR-001"]}]}')
        result = self.run_cli("sensor", "traceability", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertIn("traceability", result.stderr)


class TestClaimSources(TempRootMixin, unittest.TestCase):
    def test_claim_sources_passes_with_tags_and_skips_code_and_comments(self):
        findings = aidlc.sensor_claim_sources(COMPLETE, ["Goals", "Scope", "Risks"])
        self.assertEqual(findings, [])

    def test_claim_sources_flags_untagged_paragraph(self):
        findings = aidlc.sensor_claim_sources(GAPS, ["Goals", "Scope", "Risks"])
        self.assertEqual(findings, [
            'untagged paragraph in "Goals": Password reset by email is planned for later.',
        ])

    def test_claim_sources_treats_list_block_as_one_paragraph(self):
        path = self.write("list.md", "## Scope\n\n- first point\n- second point [assumption]\n")
        self.assertEqual(aidlc.sensor_claim_sources(path, ["Scope"]), [])

    def test_claim_sources_reports_missing_section(self):
        findings = aidlc.sensor_claim_sources(COMPLETE, ["Compliance"])
        self.assertEqual(findings, ['missing section: "Compliance"'])


class TestUnitDag(TempRootMixin, unittest.TestCase):
    def test_unit_dag_passes_on_acyclic_units(self):
        self.assertEqual(aidlc.sensor_unit_dag(FIXTURES / "units-ok.md"), [])

    def test_unit_dag_cycle(self):
        findings = aidlc.sensor_unit_dag(FIXTURES / "units-cycle.md")
        self.assertEqual(findings, ["CYCLE:UNIT-001->UNIT-003->UNIT-002->UNIT-001"])

    def test_unit_dag_self_dependency_is_a_cycle(self):
        path = self.write("units.md", "- UNIT-001 depends_on: UNIT-001\n")
        self.assertEqual(aidlc.sensor_unit_dag(path), ["CYCLE:UNIT-001->UNIT-001"])

    def test_unit_dag_reports_undefined_dependency(self):
        path = self.write("units.md", "- UNIT-001 depends_on: UNIT-009\n")
        self.assertEqual(aidlc.sensor_unit_dag(path), ["ORPHAN:UNIT-009"])


class TestParseAnswers(TempRootMixin, unittest.TestCase):
    def test_parse_answers_variants(self):
        answers = aidlc.parse_answers(FIXTURES / "questions.md")
        self.assertEqual(answers, {
            "Question 1: Escopo do login": "B - porque o mobile entra depois",
            "Question 2: Recuperação de senha": "X) SMS",
            "Question 3: Sessões": None,
            "Question 4: Auditoria": "sim, com retenção de cinco anos",
            "Question 5: Idioma": "B",
        })

    def test_parse_answers_duplicate_headings_kept(self):
        path = self.write("dup.md", (
            "## Question 1: Nome\n[Answer]: A\n\n"
            "## Question 1: Nome\n[Answer]:\n"
        ))
        self.assertEqual(aidlc.parse_answers(path), {
            "Question 1: Nome": "A",
            "Question 1: Nome (2)": None,
        })
        result = self.run_cli("answers", str(path))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.splitlines(), ["Q1: A", "Q2: EMPTY"])

    def test_parse_answers_non_question_heading_ends_block(self):
        path = self.write("notes.md", (
            "## Question 1: Escopo\n"
            "## Notes\n"
            "[Answer]: b\n"
        ))
        self.assertEqual(aidlc.parse_answers(path), {"Question 1: Escopo": None})

    def test_parse_answers_recognises_any_heading_level(self):
        path = self.write("levels.md", "# Question 1: Topo\n[Answer]: a\n\n###### Question 2: Fundo\n[Answer]: b\n")
        self.assertEqual(aidlc.parse_answers(path), {
            "Question 1: Topo": "A",
            "Question 2: Fundo": "B",
        })

    def test_parse_answers_uppercases_letter_before_comma(self):
        path = self.write("comma.md", "## Question 1: Idioma\n[Answer]: b, porque agora\n")
        self.assertEqual(aidlc.parse_answers(path), {"Question 1: Idioma": "B, porque agora"})

    def test_parse_answers_leaves_lowercase_words_alone(self):
        path = self.write("q.md", "## Question 1: Nome\n[Answer]: a valid name\n")
        self.assertEqual(aidlc.parse_answers(path), {"Question 1: Nome": "a valid name"})

    def test_answers_cli_exit_codes(self):
        result = self.run_cli("answers", str(FIXTURES / "questions.md"))
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout.splitlines(), [
            "Q1: B - porque o mobile entra depois",
            "Q2: X) SMS",
            "Q3: EMPTY",
            "Q4: sim, com retenção de cinco anos",
            "Q5: B",
        ])
        complete = self.write("all.md", "## Question 1: A\n[Answer]: a\n")
        result = self.run_cli("answers", str(complete))
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "Q1: A\n")


class TestSensorCli(TempRootMixin, unittest.TestCase):
    def test_sensor_cli_prints_findings_and_sets_exit_code(self):
        cases = [
            (["sensor", "required-sections", str(GAPS), "--sections", "Risks", "Compliance"], 1,
             'empty section: "Risks"\nmissing section: "Compliance"\n'),
            (["sensor", "required-sections", str(COMPLETE), "--sections", "Goals"], 0, ""),
            (["sensor", "upstream-coverage", str(COMPLETE), "--upstream", str(UPSTREAM)], 0, ""),
            (["sensor", "traceability", str(FIXTURES / "trace-ok.json")], 0, ""),
            (["sensor", "claim-sources", str(GAPS), "--sections", "Goals"], 1,
             'untagged paragraph in "Goals": Password reset by email is planned for later.\n'),
            (["sensor", "unit-dag", str(FIXTURES / "units-cycle.md")], 1,
             "CYCLE:UNIT-001->UNIT-003->UNIT-002->UNIT-001\n"),
        ]
        for args, code, stdout in cases:
            with self.subTest(args=args[1]):
                result = self.run_cli(*args)
                self.assertEqual(result.returncode, code, result.stderr)
                self.assertEqual(result.stdout, stdout)

    def test_sensor_cli_usage_error_exits_2(self):
        result = self.run_cli("sensor", "unit-dag")
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
