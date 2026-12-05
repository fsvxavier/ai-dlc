"""State parsing, next-stage rule, gate validation and status of aidlc.py."""
import dataclasses
import re
import subprocess
import sys
import tempfile
import unittest
from datetime import date
from pathlib import Path

from tests._load import SCRIPT_PATH, load_aidlc

aidlc = load_aidlc()
FIXTURE_SKILL = Path(__file__).resolve().parent / "fixtures" / "mini-skill"
TEMPLATE = Path(__file__).resolve().parent.parent / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "references" / "templates" / "aidlc-state.md"
TODAY = date(2026, 12, 5)


def write_state(path: Path, scope: str, marks: dict, units=(), eol: str = "\n") -> None:
    lines = [
        "# AI-DLC State: Login",
        "",
        "## Scope Configuration",
        f"- Scope: {scope}",
        "- Depth: pending",
        "",
        "## Extensions",
        "| Extension | Enabled | Decided At |",
        "|-----------|---------|------------|",
        "| security | no | 2026-12-05T03:00:00Z |",
        "",
        "## Stage Progress",
    ]
    lines += [f"- [{mark}] {slug}" for slug, mark in marks.items()]
    lines += ["", "## Unit Progress"] + list(units)
    lines += ["", "## Current Status", "- Status: in progress", ""]
    path.write_bytes(eol.join(lines).encode("utf-8"))


class IntentMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.stages = aidlc.load_stages(FIXTURE_SKILL)
        self.by_slug = {s.slug: s for s in self.stages}

    def tearDown(self):
        self._tmp.cleanup()

    def intent_with_state(self, scope, marks, units=(), entries=()):
        intent = aidlc.init_intent(self.root, "Login", scope, today=TODAY)
        write_state(intent / "aidlc-state.md", scope, marks, units)
        for event, fields, verbatim, ts in entries:
            aidlc.audit_append(intent / "audit.md", event, fields, verbatim=verbatim, ts=ts)
        return intent

    def state(self, scope, marks, units=()):
        path = self.root / "state.md"
        write_state(path, scope, marks, units)
        return aidlc.read_state(path)

    def run_cli(self, *args):
        return subprocess.run(
            [sys.executable, str(SCRIPT_PATH), *args, "--skill-dir", str(FIXTURE_SKILL), "--root", str(self.root)],
            capture_output=True,
            cwd=self.root,
        )


class TestLoadStages(unittest.TestCase):
    def test_load_stages_sorted_by_order(self):
        stages = aidlc.load_stages(FIXTURE_SKILL)
        self.assertEqual(
            [s.slug for s in stages],
            ["zeta-intake", "beta-plan", "gamma-design", "delta-build", "epsilon-release"],
        )
        self.assertEqual(stages[3].order, (2, 3))
        self.assertEqual(stages[0].phase, "initialization")
        self.assertEqual(stages[2].for_each, "unit")
        self.assertEqual(stages[4].requires_stage, ["delta-build", "gamma-design"])
        self.assertEqual(stages[1].required_sections, {"plan": ["Goal", "Scope"]})
        self.assertEqual(stages[1].consumes, [{"artifact": "intake-notes", "required": True}])

    def test_missing_optional_fields_get_defaults(self):
        stage = {s.slug: s for s in aidlc.load_stages(FIXTURE_SKILL)}["zeta-intake"]
        self.assertIsNone(stage.reviewer)
        self.assertIsNone(stage.for_each)
        self.assertEqual(stage.optional_produces, [])
        self.assertEqual(stage.sensors, [])
        self.assertEqual(stage.required_sections, {})

    def test_load_stages_rejects_bad_order(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp) / "references" / "stages"
            folder.mkdir(parents=True)
            (folder / "bad.md").write_text('---\nslug: bad\norder: "two"\n---\n', encoding="utf-8")
            with self.assertRaises(aidlc.AidlcError):
                aidlc.load_stages(Path(tmp))


class TestReadState(IntentMixin, unittest.TestCase):
    def test_read_state_crlf(self):
        path = self.root / "state.md"
        write_state(path, "full", {"zeta-intake": "x", "beta-plan": "-"},
                    units=["- unit-a: gamma-design=[x]", "- unit-b: gamma-design=[ ]"], eol="\r\n")
        self.assertIn(b"\r\n", path.read_bytes())
        state = aidlc.read_state(path)
        self.assertEqual(state.scope, "full")
        self.assertEqual(state.depth, "pending")
        self.assertEqual(state.marks, {"zeta-intake": "x", "beta-plan": "-"})
        self.assertEqual(state.units, {"unit-a": {"gamma-design": "x"}, "unit-b": {"gamma-design": " "}})
        self.assertEqual(state.extensions, {"security": False})


class TestNextStage(IntentMixin, unittest.TestCase):
    def test_next_respects_skip_and_scope(self):
        # gamma-design is outside the small scope: its pending line must not be chosen.
        state = self.state("small", {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " "})
        self.assertEqual(aidlc.next_stage(self.stages, state), "delta-build")
        # A [S] requirement counts as satisfied.
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "S"})
        self.assertEqual(aidlc.next_stage(self.stages, state), "gamma-design")

    def test_next_resumes_open_stage_first(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " ", "delta-build": "-"})
        self.assertEqual(aidlc.next_stage(self.stages, state), "delta-build")
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x", "gamma-design": "?"})
        self.assertEqual(aidlc.next_stage(self.stages, state), "gamma-design")

    def test_next_returns_none_when_nothing_is_ready(self):
        state = self.state("small", {"zeta-intake": "x", "beta-plan": "x", "delta-build": "x", "epsilon-release": "x"})
        self.assertIsNone(aidlc.next_stage(self.stages, state))

    def test_next_unknown_requirement_errors(self):
        broken = [
            dataclasses.replace(s, requires_stage=["ghost-stage"]) if s.slug == "epsilon-release" else s
            for s in self.stages
        ]
        state = self.state("small", {"zeta-intake": "x"})
        with self.assertRaises(aidlc.AidlcError):
            aidlc.next_stage(broken, state)

    def test_next_unit_skips_skipped_unit(self):
        state = self.state(
            "full",
            {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " "},
            units=["- unit-a: gamma-design=[S]", "- unit-b: gamma-design=[ ]"],
        )
        self.assertEqual(aidlc._next_line(self.stages, state), "gamma-design unit=unit-b")

    def test_next_uses_active_intent_cursor(self):
        older = aidlc.init_intent(self.root, "Old work", "full", today=date(2026, 11, 1))
        newer = aidlc.init_intent(self.root, "New work", "full", today=TODAY)
        write_state(older / "aidlc-state.md", "full", {"zeta-intake": "x"})
        write_state(newer / "aidlc-state.md", "full", {"zeta-intake": " "})
        # The cursor was moved to the older intent: next must follow it, not the newest by date.
        (self.root / "aidlc" / "spaces" / "default" / "active-intent").write_text(
            f"intents/{older.name}\n", encoding="utf-8"
        )
        result = self.run_cli("next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().strip(), "beta-plan")

    def test_cli_next_prints_first_open_unit(self):
        self.intent_with_state(
            "full",
            {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " "},
            units=["- unit-a: gamma-design=[x]", "- unit-b: gamma-design=[ ]"],
            entries=[("GATE_APPROVED", {"stage": "gamma-design", "unit": "unit-a"}, "", "2026-12-05T03:00:00Z")],
        )
        result = self.run_cli("next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().strip(), "gamma-design unit=unit-b")

    def test_cli_next_does_not_pass_an_unapproved_unit_mark(self):
        self.intent_with_state(
            "full",
            {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " "},
            units=["- unit-a: gamma-design=[x]", "- unit-b: gamma-design=[ ]"],
        )
        result = self.run_cli("next")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.decode().strip(), "gamma-design unit=unit-a")

    def test_cli_next_and_status_fail_on_unknown_scope(self):
        self.intent_with_state("nosuch", {"zeta-intake": " "})
        for command in ("next", "status"):
            result = self.run_cli(command)
            self.assertEqual(result.returncode, 1, command)
            self.assertIn("unknown scope", result.stderr.decode())


class TestValidateState(IntentMixin, unittest.TestCase):
    def test_validate_flags_unknown_scope(self):
        state = self.state("Full", {"zeta-intake": " "})
        errors = aidlc.validate_state(self.stages, state, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("unknown scope Full", errors[0])
        self.intent_with_state("nosuch", {"zeta-intake": " "})
        result = self.run_cli("validate-state")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unknown scope", result.stdout.decode())

    def test_validate_flags_unit_x_without_unit_gate(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": " ", "gamma-design": " "},
                           units=["- unit-a: gamma-design=[x]", "- unit-b: gamma-design=[x]"])
        entries = [aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_APPROVED", {"stage": "gamma-design", "unit": "unit-a"})]
        errors = aidlc.validate_state(self.stages, state, entries)
        unit_errors = [e for e in errors if "unit-" in e and "[x] without" in e]
        self.assertEqual(len(unit_errors), 1, errors)
        self.assertIn("unit-b", unit_errors[0])

    def test_validate_flags_x_without_gate_approved(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        errors = aidlc.validate_state(self.stages, state, [])
        self.assertEqual(len(errors), 1)
        self.assertIn("beta-plan", errors[0])
        self.assertIn("GATE_APPROVED stage=beta-plan", errors[0])

    def test_validate_flags_approval_without_human_turn(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_PRESENTED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
        ]
        errors = aidlc.validate_state(self.stages, state, entries)
        self.assertEqual(len(errors), 1)
        self.assertIn("without HUMAN_TURN", errors[0])

    def test_validate_flags_self_approval_after_gate(self):
        # The HUMAN_TURN comes after the approval, so the model approved its own gate.
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_PRESENTED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:02:00Z", "HUMAN_TURN", {}, "Pode seguir"),
        ]
        errors = aidlc.validate_state(self.stages, state, entries)
        self.assertTrue(any("beta-plan" in e and "without HUMAN_TURN" in e for e in errors), errors)

    def test_validate_flags_approval_without_presentation(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "HUMAN_TURN", {}, "Pode seguir"),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
        ]
        errors = aidlc.validate_state(self.stages, state, entries)
        self.assertTrue(any("beta-plan" in e and "GATE_PRESENTED" in e for e in errors), errors)

    def test_validate_flags_second_approval_on_same_presentation(self):
        # One presentation and one human turn cannot authorize two approvals.
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_PRESENTED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "HUMAN_TURN", {}, "Pode seguir"),
            aidlc.AuditEntry("2026-12-05T03:02:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:03:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
        ]
        errors = aidlc.validate_state(self.stages, state, entries)
        self.assertEqual(len(errors), 1, errors)
        self.assertIn("beta-plan", errors[0])

    def test_validate_allows_pending_next_unit(self):
        # gamma-design unit-a is approved; unit-b is presented and still waiting for the human.
        state = self.state(
            "full",
            {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " "},
            units=["- unit-a: gamma-design=[x]", "- unit-b: gamma-design=[ ]"],
        )
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_PRESENTED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "HUMAN_TURN", {}, "Pode seguir"),
            aidlc.AuditEntry("2026-12-05T03:02:00Z", "GATE_APPROVED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:03:00Z", "GATE_PRESENTED", {"stage": "gamma-design", "unit": "unit-a"}),
            aidlc.AuditEntry("2026-12-05T03:04:00Z", "HUMAN_TURN", {}, "Aprovado"),
            aidlc.AuditEntry("2026-12-05T03:05:00Z", "GATE_APPROVED", {"stage": "gamma-design", "unit": "unit-a"}),
            aidlc.AuditEntry("2026-12-05T03:06:00Z", "GATE_PRESENTED", {"stage": "gamma-design", "unit": "unit-b"}),
        ]
        self.assertEqual(aidlc.validate_state(self.stages, state, entries), [])

    def test_validate_accepts_human_turn_after_last_presented(self):
        state = self.state("full", {"zeta-intake": "x", "beta-plan": "x"})
        entries = [
            aidlc.AuditEntry("2026-12-05T03:00:00Z", "GATE_PRESENTED", {"stage": "beta-plan"}),
            aidlc.AuditEntry("2026-12-05T03:01:00Z", "HUMAN_TURN", {}, "Pode seguir"),
            aidlc.AuditEntry("2026-12-05T03:01:01Z", "GATE_APPROVED", {"stage": "beta-plan"}),
        ]
        self.assertEqual(aidlc.validate_state(self.stages, state, entries), [])

    def test_validate_reads_audit_path(self):
        intent = self.intent_with_state("full", {"zeta-intake": "x", "beta-plan": "x"}, entries=[
            ("GATE_PRESENTED", {"stage": "beta-plan"}, None, "2026-12-05T03:00:00Z"),
            ("HUMAN_TURN", {}, "Pode seguir", "2026-12-05T03:01:00Z"),
            ("GATE_APPROVED", {"stage": "beta-plan"}, None, "2026-12-05T03:02:00Z"),
        ])
        state = aidlc.read_state(intent / "aidlc-state.md")
        self.assertEqual(aidlc.validate_state(self.stages, state, intent / "audit.md"), [])

    def test_validate_flags_invalid_and_out_of_scope_marks(self):
        state = self.state("small", {"beta-plan": "X", "gamma-design": " "})
        errors = aidlc.validate_state(self.stages, state, [])
        self.assertTrue(any("beta-plan" in e and "invalid mark [X]" in e for e in errors), errors)
        self.assertTrue(any("gamma-design" in e and "expected [S]" in e for e in errors), errors)

    def test_validate_skips_initialization_gate_rules(self):
        state = self.state("full", {"zeta-intake": "x"})
        self.assertEqual(aidlc.validate_state(self.stages, state, []), [])

    def test_cli_validate_state_exit_codes(self):
        self.intent_with_state("full", {"zeta-intake": "x", "beta-plan": "x"})
        result = self.run_cli("validate-state")
        self.assertEqual(result.returncode, 1)
        self.assertIn(b"GATE_APPROVED stage=beta-plan", result.stdout)


class TestStatus(IntentMixin, unittest.TestCase):
    def test_status_output(self):
        self.intent_with_state("full", {"zeta-intake": "x", "beta-plan": "x", "gamma-design": " ", "delta-build": "-"})
        result = self.run_cli("status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.decode().splitlines(),
            [
                "scope: full",
                "depth: pending",
                "current stage: delta-build",
                "[ ] pending: 1",
                "[-] in progress: 1",
                "[?] awaiting human: 0",
                "[R] in review: 0",
                "[x] approved: 2",
                "[S] skipped: 0",
            ],
        )


class TestTemplate(unittest.TestCase):
    def test_unit_progress_comment_describes_line_format(self):
        text = TEMPLATE.read_text(encoding="utf-8")
        section = text.split("## Unit Progress", 1)[1].split("\n## ", 1)[0]
        comment = section[section.index("<!--"): section.index("-->") + 3]
        self.assertNotIn("block", comment)
        example = [line.split("Example:", 1)[1].strip() for line in comment.splitlines() if "Example:" in line]
        self.assertEqual(len(example), 1, comment)
        match = aidlc._UNIT_LINE.match(example[0])
        self.assertIsNotNone(match, example[0])
        marks = {slug: mark for slug, mark in aidlc._UNIT_MARK.findall(match.group(2))}
        self.assertEqual(marks, {"functional-design": "x", "nfr-requirements": "-"})


if __name__ == "__main__":
    unittest.main()
