"""Core of aidlc.py: frontmatter parser, timestamps, intent init, cursors, audit log."""
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date, datetime, timezone
from pathlib import Path

from tests._load import SCRIPT_PATH, load_aidlc

aidlc = load_aidlc()
FIXTURES = Path(__file__).resolve().parent / "fixtures"
TODAY = date(2026, 12, 5)


class TempRootMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def run_cli(self, *args, stdin=None):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args],
            input=stdin,
            capture_output=True,
            cwd=self.root,
        )


class TestParseFrontmatter(unittest.TestCase):
    def test_parse_frontmatter_lists_and_maps(self):
        text = (FIXTURES / "requirements-analysis-frontmatter.md").read_text(encoding="utf-8")
        fm = aidlc.parse_frontmatter(text)
        self.assertEqual(fm["slug"], "requirements-analysis")
        self.assertEqual(fm["lead_agent"], "product")
        self.assertEqual(fm["reviewer"], "product-lead")
        self.assertEqual(fm["support_agents"], [])
        self.assertEqual(fm["reviewer_max_iterations"], 2)
        self.assertTrue(fm["condition"].startswith("Always executes"))
        self.assertEqual(fm["produces"], ["requirements", "requirements-analysis-questions"])
        self.assertEqual(fm["requires_stage"], ["approval-handoff", "reverse-engineering"])
        self.assertEqual(fm["consumes"][0], {"artifact": "intent-statement", "required": False, "cited": True})
        self.assertEqual(
            fm["consumes"][2],
            {"artifact": "business-overview", "required": False, "conditional_on": "brownfield"},
        )
        self.assertEqual(fm["consumes"][-1], {"artifact": "team-practices", "required": False})

    def test_parse_frontmatter_map_of_lists_comments_and_quotes(self):
        text = (
            "---\n"
            "# full-line comment\n"
            "required_sections:\n"
            "  requirements:\n"
            "    - Intent\n"
            "    - \"Scope: draft\"\n"
            "order: \"2.3\"\n"
            "name: 'quoted' # trailing comment\n"
            "tags: [a, b]\n"
            "---\n"
            "body text\n"
        )
        fm = aidlc.parse_frontmatter(text)
        self.assertEqual(fm["required_sections"], {"requirements": ["Intent", "Scope: draft"]})
        self.assertEqual(fm["order"], "2.3")
        self.assertEqual(fm["name"], "quoted")
        self.assertEqual(fm["tags"], ["a", "b"])

    def test_parse_frontmatter_without_block_raises(self):
        with self.assertRaises(ValueError):
            aidlc.parse_frontmatter("# no frontmatter here\n")


class TestNow(unittest.TestCase):
    def test_now_format(self):
        value = aidlc.now()
        self.assertRegex(value, r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")
        parsed = datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ")
        drift = abs((datetime.now(timezone.utc).replace(tzinfo=None) - parsed).total_seconds())
        self.assertLess(drift, 5)


class TestInit(TempRootMixin, unittest.TestCase):
    def test_init_creates_tree_and_cursors(self):
        intent = aidlc.init_intent(self.root, "Login API!", "feature", today=TODAY)
        space = self.root / "aidlc" / "spaces" / "default"
        self.assertEqual(intent, space / "intents" / "261205-login-api")
        self.assertEqual((self.root / "aidlc" / "active-space").read_text(encoding="utf-8"), "default\n")
        self.assertEqual((space / "active-intent").read_text(encoding="utf-8"), "intents/261205-login-api\n")
        for sub in ("memory", "knowledge", "codekb"):
            self.assertTrue((space / sub).is_dir())
        for name in ("ideation", "inception", "construction", "operation", "verification"):
            self.assertTrue((intent / name).is_dir())
        self.assertTrue((intent / "memory.md").is_file())
        self.assertEqual(aidlc.resolve_intent(self.root), intent)

    def test_init_state_from_template(self):
        intent = aidlc.init_intent(self.root, "Login API!", "feature", today=TODAY)
        state = (intent / "aidlc-state.md").read_text(encoding="utf-8")
        self.assertIn("- Scope: feature\n", state)
        self.assertIn("Login API!", state)
        self.assertIn("## Stage Progress", state)
        self.assertNotRegex(state, r"(?m)^- \[.\] ")
        self.assertNotIn("{{", state)
        audit = (intent / "audit.md").read_text(encoding="utf-8")
        self.assertNotRegex(audit, r"(?m)^## \d{4}-")

    def test_slug_limited_to_40_chars(self):
        intent = aidlc.init_intent(self.root, "a" * 30 + " " + "b" * 30, "poc", today=TODAY)
        slug = intent.name.split("-", 1)[1]
        self.assertLessEqual(len(slug), 40)
        self.assertEqual(slug, ("a" * 30 + "-" + "b" * 30)[:40].strip("-"))

    def test_init_refuses_existing_intent(self):
        aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)
        with self.assertRaises(aidlc.AidlcError):
            aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)

    def test_resolve_intent_missing_cursor_errors(self):
        with self.assertRaises(aidlc.AidlcError):
            aidlc.resolve_intent(self.root)


class TestAudit(TempRootMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.audit = self.root / "audit.md"
        self.audit.write_bytes(
            (Path(aidlc.__file__).resolve().parents[1] / "references" / "templates" / "audit.md").read_bytes()
        )

    def test_events_include_pinned_set(self):
        for event in ("WORKFLOW_STARTED", "GATE_APPROVED", "HUMAN_TURN", "SENSOR_OVERRIDDEN", "EXTENSION_DECIDED"):
            self.assertIn(event, aidlc.EVENTS)

    def test_audit_rejects_unknown_event(self):
        with self.assertRaises(ValueError):
            aidlc.audit_append(self.audit, "NOT_AN_EVENT", {})

    def test_cli_audit_rejects_unknown_event_with_exit_2(self):
        aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)
        result = self.run_cli("audit", "NOT_AN_EVENT", "--root", str(self.root))
        self.assertEqual(result.returncode, 2)
        self.assertIn(b"unknown event", result.stderr)

    def test_audit_append_never_rewrites_prefix(self):
        snapshots = [self.audit.read_bytes()]
        aidlc.audit_append(self.audit, "WORKFLOW_STARTED", {"scope": "feature"}, ts="2026-12-05T03:31:00Z")
        snapshots.append(self.audit.read_bytes())
        aidlc.audit_append(self.audit, "GATE_PRESENTED", {"stage": "requirements-analysis"}, ts="2026-12-05T03:32:00Z")
        snapshots.append(self.audit.read_bytes())
        aidlc.audit_append(
            self.audit, "HUMAN_TURN", {}, verbatim="Pode seguir.\nCom ressalva.", ts="2026-12-05T03:33:00Z"
        )
        final = self.audit.read_bytes()
        for earlier, later in zip(snapshots, snapshots[1:] + [final]):
            self.assertTrue(later.startswith(earlier))
        self.assertTrue(final.startswith(snapshots[0]))

    def test_audit_append_preserves_crlf_prefix(self):
        crlf = (
            b"# Audit Log\r\n"
            b"## 2026-12-05T03:31:22Z | GATE_APPROVED | stage=requirements-analysis\r\n"
            b"> Aprovado\r\n"
            b"> com ressalva\r\n"
        )
        self.audit.write_bytes(crlf)
        aidlc.audit_append(self.audit, "HUMAN_TURN", {}, verbatim="Mais uma fala", ts="2026-12-05T03:40:00Z")
        data = self.audit.read_bytes()
        self.assertTrue(data.startswith(crlf))
        self.assertIn(b"\n## 2026-12-05T03:40:00Z | HUMAN_TURN\n> Mais uma fala\n", data)
        entries = aidlc.read_audit(self.audit)
        self.assertEqual([e.event for e in entries], ["GATE_APPROVED", "HUMAN_TURN"])
        self.assertEqual(entries[0].verbatim, "Aprovado\ncom ressalva")
        self.assertEqual(entries[0].fields, {"stage": "requirements-analysis"})

    def test_audit_append_after_missing_final_newline(self):
        self.audit.write_bytes(b"# Audit Log\n## 2026-12-05T03:31:22Z | HUMAN_TURN\n> sem fim de linha")
        aidlc.audit_append(self.audit, "HUMAN_TURN", {}, verbatim="segunda", ts="2026-12-05T03:41:00Z")
        entries = aidlc.read_audit(self.audit)
        self.assertEqual([e.verbatim for e in entries], ["sem fim de linha", "segunda"])

    def test_read_audit_roundtrip_verbatim_multiline(self):
        text = "Linha 1\n\n- item com \"aspas\"\n> citação\nÚltima"
        aidlc.audit_append(
            self.audit,
            "DECISION_RECORDED",
            {"stage": "requirements-analysis", "question": "Q1"},
            verbatim=text,
            ts="2026-12-05T03:31:22Z",
        )
        aidlc.audit_append(self.audit, "STAGE_COMPLETED", {"stage": "requirements-analysis"}, ts="2026-12-05T03:50:00Z")
        entries = aidlc.read_audit(self.audit)
        self.assertEqual(len(entries), 2)
        first = entries[0]
        self.assertEqual(first.ts, "2026-12-05T03:31:22Z")
        self.assertEqual(first.event, "DECISION_RECORDED")
        self.assertEqual(first.fields, {"stage": "requirements-analysis", "question": "Q1"})
        self.assertEqual(first.verbatim, text)
        self.assertEqual(entries[1].verbatim, "")
        self.assertEqual(entries[1].fields, {"stage": "requirements-analysis"})

    def test_audit_field_value_cannot_forge_a_field(self):
        with self.assertRaises(ValueError):
            aidlc.audit_append(self.audit, "ERROR_LOGGED", {"msg": "x stage=y"})

    def test_cli_human_turn_reads_stdin(self):
        aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)
        result = self.run_cli("human-turn", "--verbatim-stdin", "--root", str(self.root), stdin="Pode seguir\n".encode("utf-8"))
        self.assertEqual(result.returncode, 0, result.stderr)
        intent = aidlc.resolve_intent(self.root)
        entries = aidlc.read_audit(intent / "audit.md")
        self.assertEqual([(e.event, e.verbatim) for e in entries], [("HUMAN_TURN", "Pode seguir")])

    def test_cli_audit_reads_verbatim_file_and_fields(self):
        aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)
        source = self.root / "answer.txt"
        source.write_bytes("Sim\nCom ajustes".encode("utf-8"))
        result = self.run_cli(
            "audit", "GATE_APPROVED", "stage=requirements-analysis", "--verbatim-file", str(source), "--root", str(self.root)
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        entry = aidlc.read_audit(aidlc.resolve_intent(self.root) / "audit.md")[0]
        self.assertEqual(entry.event, "GATE_APPROVED")
        self.assertEqual(entry.fields, {"stage": "requirements-analysis"})
        self.assertEqual(entry.verbatim, "Sim\nCom ajustes")


class TestCli(TempRootMixin, unittest.TestCase):
    def test_cli_now_prints_timestamp(self):
        result = self.run_cli("now")
        self.assertEqual(result.returncode, 0)
        self.assertRegex(result.stdout.decode().strip(), r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

    def test_cli_init_then_audit_without_verbatim(self):
        result = self.run_cli("init", "--label", "Login API!", "--scope", "lean", "--root", str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        result = self.run_cli("audit", "WORKFLOW_STARTED", "scope=lean", "--root", str(self.root))
        self.assertEqual(result.returncode, 0, result.stderr)
        entries = aidlc.read_audit(aidlc.resolve_intent(self.root) / "audit.md")
        self.assertEqual([e.event for e in entries], ["WORKFLOW_STARTED"])

    def test_cli_usage_error_on_bad_field_exit_2(self):
        aidlc.init_intent(self.root, "Login API", "feature", today=TODAY)
        result = self.run_cli("audit", "HUMAN_TURN", "sem-igual", "--root", str(self.root))
        self.assertEqual(result.returncode, 2)


if __name__ == "__main__":
    unittest.main()
