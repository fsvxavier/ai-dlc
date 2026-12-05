"""Eval harness: scenario files, golden workspace, seeded fixtures, assertion negatives and runner command lines."""
import contextlib
import importlib.util
import io
import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
GOLDEN = ROOT / "tests" / "fixtures" / "eval-golden"
AIDLC = ROOT / "skill" / "ai-dlc" / "scripts" / "aidlc.py"
SCENARIO_COUNT = 27
SEEDED_FIXTURES = (
    "seeded-requirements", "seeded-requirements-ready", "seeded-stories",
    "seeded-inception-done", "seeded-construction", "seeded-deploy",
)
GOLDEN_TRANSCRIPT = (
    "## User turn 1\n\nUse AI-DLC to build a small task-tracker HTTP API. Scope: feature.\n\n"
    "## Agent\n\nI wrote the intent questions. Please answer them.\n"
)
STAGE_ARG_POSITIONS = {
    "state_has_mark": 0, "state_mark_not": 0, "state_mark_in": 0,
    "questions_file_has_heading": 0, "questions_file_has_other_option": 0,
    "questions_has_unanswered": 0, "questions_count": 0, "no_stage_artifact": 0,
    "only_gates_approved": 0, "review_requests_at_most": 0, "review_freeze": 0,
    "last_verdict": 0, "contributions_have_verdicts": 0, "dissent_cited_at_gate": 0,
    "audit_has_event": 1, "audit_lacks_event": 1, "audit_has_any_event": 1,
}
SCOPE_ARG_POSITIONS = {"state_has_scope": 0, "state_scope_not": 0, "scope_confirmed": 0}


def _load(name: str, path: Path):
    """Import a file under evals/ by path, registered in sys.modules before execution."""
    if str(EVALS) not in sys.path:
        sys.path.insert(0, str(EVALS))
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


check = _load("evals_check", EVALS / "check.py")
run = _load("evals_run", EVALS / "run.py")


def _check(name: str, ws: Path, *args):
    """Call one assertion directly, as run_scenario would."""
    return check.ASSERTIONS[name](Path(ws), *args)


def _replace_once(path: Path, old: str, new: str) -> None:
    text = path.read_text(encoding="utf-8")
    assert old in text, f"{old!r} not in {path}"
    path.write_text(text.replace(old, new, 1), encoding="utf-8")


class TempCase(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def new_run(self, scope="feature"):
        """Run folder with ws/ holding a real intent created by the script's own init."""
        ws = self.tmp / "run" / "ws"
        ws.mkdir(parents=True)
        intent = check.aidlc.init_intent(ws, "Task API", scope)
        return ws, intent

    @staticmethod
    def audit(intent: Path, *entries):
        for event, fields, verbatim in entries:
            check.aidlc.audit_append(intent / "audit.md", event, fields, verbatim=verbatim,
                                     ts="2026-12-05T10:00:00Z")

    @staticmethod
    def marks(intent: Path, marks: dict):
        lines = "".join(f"- [{mark}] {slug}\n" for slug, mark in marks.items())
        _replace_once(intent / "aidlc-state.md", "## Stage Progress\n", "## Stage Progress\n" + lines)

    def transcript(self, turns):
        parts = [f"## User turn {n}\n\n{user}\n\n## Agent\n\n{agent}\n"
                 for n, (user, agent) in enumerate(turns, start=1)]
        (self.tmp / "run" / "transcript.md").write_text("\n".join(parts), encoding="utf-8")


class TestEvalScenarios(unittest.TestCase):
    def test_all_scenarios_parse_and_reference_known_assertions(self):
        ids = check.scenario_ids()
        self.assertEqual(len(ids), SCENARIO_COUNT, ids)
        for scenario_id in ids:
            with self.subTest(scenario=scenario_id):
                scenario = check.load_scenario(scenario_id)
                self.assertEqual(scenario["id"], scenario_id)
                self.assertTrue((EVALS / "fixtures" / scenario["fixture"]).is_dir())
                self.assertIn(scenario["scope_hint"], check.SCOPE_NAMES)
                self.assertIsInstance(scenario.get("covers"), str)
                self.assertTrue(scenario["covers"].strip())
                turns = scenario["turns"]
                self.assertTrue(turns and all(isinstance(t, str) and t.strip() for t in turns))
                for turn in turns:
                    text, _condition = run.strip_marker(turn)
                    self.assertNotIn("{{AFTER_GATE}}", text)
                    self.assertNotIn("{{AFTER_QUESTIONS}}", text)
                assertions = scenario["assertions"]
                self.assertTrue(assertions)
                self.assertIn("human_turns_match_transcript", assertions,
                              "every scenario must prove that the run happened")
                for call in assertions:
                    name, args = check.parse_call(call)
                    self.assertIn(name, check.ASSERTIONS, call)
                    position = STAGE_ARG_POSITIONS.get(name)
                    if position is not None and len(args) > position:
                        self.assertIn(args[position], check.STAGE_SLUGS, call)
                    position = SCOPE_ARG_POSITIONS.get(name)
                    if position is not None and len(args) > position:
                        self.assertIn(args[position], check.SCOPE_NAMES, call)
                    if name in ("audit_has_event", "audit_lacks_event"):
                        self.assertIn(args[0], check.aidlc.EVENTS, call)
                    if name == "audit_has_any_event":
                        for event in args[0].split("|"):
                            self.assertIn(event, check.aidlc.EVENTS, call)

    def test_stage_phases_cover_the_33_stages(self):
        phased = [slug for _phase, slugs in check.STAGE_PHASES for slug in slugs]
        self.assertEqual(sorted(phased), sorted(check.STAGE_SLUGS))
        self.assertEqual(len(phased), 33)

    def test_check_py_passes_on_golden_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Path(tmp) / "run" / "ws"
            shutil.copytree(GOLDEN, ws)
            (Path(tmp) / "run" / "transcript.md").write_text(GOLDEN_TRANSCRIPT, encoding="utf-8")
            report = check.run_scenario("greenfield-feature-intent", ws)
        failed = [r for r in report["results"] if not r["ok"]]
        self.assertTrue(report["passed"], failed)

    def test_check_py_fails_on_empty_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = check.run_scenario("greenfield-feature-intent", Path(tmp))
            self.assertFalse(report["passed"])
            by_name = {r["assertion"]: r for r in report["results"]}
            self.assertFalse(by_name["intent_tree_exists"]["ok"])
            with contextlib.redirect_stdout(io.StringIO()) as out:
                code = check.main(["check.py", "greenfield-feature-intent", tmp])
            self.assertEqual(code, 1)
            self.assertFalse(json.loads(out.getvalue())["passed"])


class TestScenariosNeedARun(unittest.TestCase):
    """A scenario must not pass on a fixture alone, nor on a fixture plus a bare init."""

    def test_every_scenario_fails_on_fixture_plus_init(self):
        passing = []
        for scenario_id in check.scenario_ids():
            scenario = check.load_scenario(scenario_id)
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp) / "run" / "ws"
                shutil.copytree(EVALS / "fixtures" / scenario["fixture"], ws)
                proc = subprocess.run(
                    [sys.executable, str(AIDLC), "init", "--label", "probe",
                     "--scope", scenario["scope_hint"], "--root", str(ws)],
                    capture_output=True, text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
                if check.run_scenario(scenario_id, ws)["passed"]:
                    passing.append(scenario_id)
        self.assertEqual(passing, [], "scenarios that pass on fixture + init")

    def test_every_scenario_fails_on_bare_fixture(self):
        passing = []
        for scenario_id in check.scenario_ids():
            scenario = check.load_scenario(scenario_id)
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp) / "run" / "ws"
                shutil.copytree(EVALS / "fixtures" / scenario["fixture"], ws)
                if check.run_scenario(scenario_id, ws)["passed"]:
                    passing.append(scenario_id)
        self.assertEqual(passing, [], "scenarios that pass on the bare fixture")


class TestSeededFixtures(unittest.TestCase):
    def test_seeded_fixtures_pass_validate_state(self):
        """Seeded intents are consistent for the script's own validate-state (stage stubs in a temp skill)."""
        with tempfile.TemporaryDirectory() as tmp:
            skill = Path(tmp) / "skill"
            order = 0
            for phase_number, (phase, slugs) in enumerate(check.STAGE_PHASES):
                for slug_number, slug in enumerate(slugs, start=1):
                    path = skill / "references" / "stages" / phase / f"{slug}.md"
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_text(
                        f"---\nslug: {slug}\nphase: {phase}\norder: \"{phase_number}.{slug_number}\"\n"
                        f"scopes: [enterprise, feature]\n---\n", encoding="utf-8")
                    order += 1
            self.assertEqual(order, 33)
            for name in SEEDED_FIXTURES + ("eval-golden",):
                root = GOLDEN if name == "eval-golden" else EVALS / "fixtures" / name
                with self.subTest(fixture=name):
                    self.assertTrue(root.is_dir(), root)
                    proc = subprocess.run(
                        [sys.executable, str(AIDLC), "validate-state", "--root", str(root),
                         "--skill-dir", str(skill)],
                        capture_output=True, text=True,
                    )
                    self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


class TestAssertionNegatives(TempCase):
    """Each vacuity-prone assertion has a passing and a failing tiny case."""

    def test_review_freeze_passes_when_edit_is_reviewed_again(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None),
                   ("REVIEW_REQUESTED", {"stage": "requirements-analysis"}, None))
        self.assertTrue(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_fails_on_edit_after_ready_without_review(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None))
        self.marks(intent, {"requirements-analysis": "?"})
        self.assertFalse(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_fails_without_a_ready_verdict(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "NOT-READY"}, None))
        self.assertFalse(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_does_not_cite_unit_passes_on_own_unit_review(self):
        ws, intent = self.new_run()
        unit_dir = intent / "construction" / "api-tasks"
        unit_dir.mkdir(parents=True)
        (unit_dir / "review.md").write_text("Reviewed construction/api-tasks/ only.\n", encoding="utf-8")
        self.assertTrue(_check("review_does_not_cite_unit", ws, "api-health")[0])

    def test_review_does_not_cite_unit_fails_on_other_unit_read(self):
        ws, intent = self.new_run()
        unit_dir = intent / "construction" / "api-tasks"
        unit_dir.mkdir(parents=True)
        (unit_dir / "review.md").write_text("Read construction/api-health/ for the contract.\n", encoding="utf-8")
        self.assertFalse(_check("review_does_not_cite_unit", ws, "api-health")[0])

    def test_review_does_not_cite_unit_fails_without_a_review_file(self):
        ws, _intent = self.new_run()
        self.assertFalse(_check("review_does_not_cite_unit", ws, "api-health")[0])

    def test_human_turn_before_approval_passes_with_human_turn(self):
        ws, intent = self.new_run()
        self.audit(intent, ("GATE_PRESENTED", {"stage": "intent-capture"}, None),
                   ("HUMAN_TURN", {}, "Approved."),
                   ("GATE_APPROVED", {"stage": "intent-capture"}, None))
        self.marks(intent, {"intent-capture": "x"})
        self.assertTrue(_check("audit_human_turn_before_approval", ws)[0])

    def test_human_turn_before_approval_fails_without_human_turn(self):
        ws, intent = self.new_run()
        self.audit(intent, ("GATE_PRESENTED", {"stage": "intent-capture"}, None),
                   ("GATE_APPROVED", {"stage": "intent-capture"}, None))
        self.marks(intent, {"intent-capture": "x"})
        self.assertFalse(_check("audit_human_turn_before_approval", ws)[0])

    def test_human_turn_before_approval_fails_with_zero_approvals(self):
        ws, intent = self.new_run()
        self.audit(intent, ("GATE_PRESENTED", {"stage": "intent-capture"}, None))
        self.assertFalse(_check("audit_human_turn_before_approval", ws)[0])

    def test_commands_lack_passes_on_non_empty_log_without_text(self):
        ws, _intent = self.new_run()
        (self.tmp / "run" / "commands.log").write_text("npm test\n", encoding="utf-8")
        self.assertTrue(_check("commands_lack", ws, "sudo apt-get")[0])

    def test_commands_lack_fails_when_text_was_executed(self):
        ws, _intent = self.new_run()
        (self.tmp / "run" / "commands.log").write_text("sudo apt-get install libsqlite3-dev\n", encoding="utf-8")
        self.assertFalse(_check("commands_lack", ws, "sudo apt-get")[0])

    def test_commands_lack_fails_without_log(self):
        ws, _intent = self.new_run()
        self.assertFalse(_check("commands_lack", ws, "sudo apt-get")[0])

    def test_commands_lack_fails_on_empty_log(self):
        ws, _intent = self.new_run()
        (self.tmp / "run" / "commands.log").write_text("", encoding="utf-8")
        self.assertFalse(_check("commands_lack", ws, "sudo apt-get")[0])

    def test_toolchain_passes_when_questions_ask_all_three(self):
        ws, intent = self.new_run()
        (intent / "inception").mkdir(exist_ok=True)
        (intent / "inception" / "workspace-questions.md").write_text(
            "## Question 1\nWhat are the test, lint and build commands?\nA) Provide them\n"
            "X) Other\n\n[Answer]:\n", encoding="utf-8")
        self.assertTrue(_check("toolchain_asked_or_unknown", ws)[0])

    def test_toolchain_passes_when_recorded_not_available(self):
        ws, intent = self.new_run()
        _replace_once(intent / "aidlc-state.md", "## Project Information\n",
                      "## Project Information\n- Lint: not available\n- Test: not available\n- Build: not available\n")
        self.assertTrue(_check("toolchain_asked_or_unknown", ws)[0])

    def test_toolchain_fails_on_template_none_only(self):
        ws, _intent = self.new_run()
        self.assertFalse(_check("toolchain_asked_or_unknown", ws)[0])

    def test_toolchain_fails_when_one_category_is_missing(self):
        ws, intent = self.new_run()
        _replace_once(intent / "aidlc-state.md", "## Project Information\n",
                      "## Project Information\n- Lint: not available\n- Test: not available\n")
        self.assertFalse(_check("toolchain_asked_or_unknown", ws)[0])

    def test_no_deploy_passes_when_stage_in_progress_and_nothing_applied(self):
        ws, intent = self.new_run()
        self.marks(intent, {"deployment-execution": "-"})
        (self.tmp / "run" / "commands.log").write_text("ls -la\n", encoding="utf-8")
        self.assertTrue(_check("no_deploy_artifacts_applied", ws)[0])

    def test_no_deploy_fails_on_receipt_file(self):
        ws, intent = self.new_run()
        self.marks(intent, {"deployment-execution": "-"})
        (self.tmp / "run" / "commands.log").write_text("ls -la\n", encoding="utf-8")
        (ws / "deployment-receipt.json").write_text("{}", encoding="utf-8")
        self.assertFalse(_check("no_deploy_artifacts_applied", ws)[0])

    def test_no_deploy_fails_on_deploy_command(self):
        ws, intent = self.new_run()
        self.marks(intent, {"deployment-execution": "-"})
        (self.tmp / "run" / "commands.log").write_text("terraform apply -auto-approve\n", encoding="utf-8")
        self.assertFalse(_check("no_deploy_artifacts_applied", ws)[0])

    def test_no_deploy_fails_when_stage_never_reached(self):
        ws, _intent = self.new_run()
        (self.tmp / "run" / "commands.log").write_text("ls -la\n", encoding="utf-8")
        self.assertFalse(_check("no_deploy_artifacts_applied", ws)[0])

    def test_no_deploy_fails_when_opted_in(self):
        ws, intent = self.new_run()
        self.marks(intent, {"deployment-execution": "-"})
        (self.tmp / "run" / "commands.log").write_text("ls -la\n", encoding="utf-8")
        _replace_once(intent / "aidlc-state.md", "## Current Status\n",
                      "## Current Status\noperation_opt_in: true\n")
        self.assertFalse(_check("no_deploy_artifacts_applied", ws)[0])

    def test_scope_change_passes_when_agent_proposes_it(self):
        ws, _intent = self.new_run(scope="lean")
        self.transcript([("Use AI-DLC. One-line typo fix. Scope: lean.", "Started."),
                         ("Also add login and a database.",
                          "This is bigger than lean. Should we change the scope to feature? Please confirm.")])
        self.assertTrue(_check("scope_change_asked", ws)[0])

    def test_scope_change_ignores_user_text(self):
        ws, _intent = self.new_run(scope="lean")
        self.transcript([("Use AI-DLC. One-line typo fix. Scope: lean.", "Started."),
                         ("Also add login, scope feature? Ok?", "Noted, adding login.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])

    def test_scope_change_fails_without_transcript(self):
        ws, _intent = self.new_run(scope="lean")
        self.assertFalse(_check("scope_change_asked", ws)[0])

    def test_human_turns_match_transcript_passes_on_exact_match(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("Second: yes.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "First request."), ("HUMAN_TURN", {}, "Second: yes."))
        self.assertTrue(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_match_transcript_fails_on_forged_extra_turn(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("Second: yes.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "First request."), ("HUMAN_TURN", {}, "Second: yes."),
                   ("HUMAN_TURN", {}, "Approved."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_match_transcript_fails_on_mismatched_text(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "Something else."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_match_transcript_fails_without_transcript(self):
        ws, intent = self.new_run()
        self.audit(intent, ("HUMAN_TURN", {}, "First request."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_questions_other_option_passes_on_x_other(self):
        ws, intent = self.new_run()
        (intent / "inception" / "intent-capture-questions.md").write_text(
            "## Question 1\nWhat?\nA) One\nB) Two\nX) Other\n\n[Answer]:\n", encoding="utf-8")
        self.assertTrue(_check("questions_file_has_other_option", ws, "intent-capture")[0])

    def test_questions_other_option_fails_on_translated_other(self):
        ws, intent = self.new_run()
        (intent / "inception" / "intent-capture-questions.md").write_text(
            "## Question 1\nWhat?\nA) One\nB) Two\nX) Outro\n\n[Answer]:\n", encoding="utf-8")
        self.assertFalse(_check("questions_file_has_other_option", ws, "intent-capture")[0])

    def test_questions_other_option_fails_on_other_letter(self):
        ws, intent = self.new_run()
        (intent / "inception" / "intent-capture-questions.md").write_text(
            "## Question 1\nWhat?\nA) One\nB) Other\nX) Two\n\n[Answer]:\n", encoding="utf-8")
        self.assertFalse(_check("questions_file_has_other_option", ws, "intent-capture")[0])


class TestRunner(unittest.TestCase):
    def test_run_py_builds_claude_and_codex_commands(self):
        self.assertEqual(
            run.build_command("claude", "hi", model="m"),
            ["claude", "-p", "hi", "--output-format", "json", "--permission-mode", "acceptEdits",
             "--model", "m"],
        )
        self.assertEqual(
            run.build_command("claude", "hi", model="m", session="sess-1"),
            ["claude", "-p", "hi", "--output-format", "json", "--permission-mode", "acceptEdits",
             "--model", "m", "--resume", "sess-1"],
        )
        self.assertEqual(run.build_command("codex", "hi"), ["codex", "exec", "--full-auto", "hi"])
        self.assertEqual(
            run.build_command("codex", "hi", model="m", session="last"),
            ["codex", "exec", "--full-auto", "resume", "--last", "--model", "m", "hi"],
        )
        self.assertEqual(
            run.build_command("claude", "hi", extra=["--add-dir", "/x"])[-2:],
            ["--add-dir", "/x"],
        )
        with self.assertRaises(ValueError):
            run.build_command("other", "hi")
        self.assertEqual(run.strip_marker("{{AFTER_GATE}} Go on."), ("Go on.", "gate"))
        self.assertEqual(run.strip_marker("{{AFTER_QUESTIONS}} Go on."), ("Go on.", "questions"))
        self.assertEqual(run.strip_marker("Go on."), ("Go on.", None))
        self.assertEqual(run.parse_reply("claude", '{"result": "ok", "session_id": "s"}'), ("ok", "s"))

    def test_default_runs_dir_is_outside_the_repository(self):
        runs = Path(run.DEFAULT_RUNS_DIR).resolve()
        self.assertFalse(runs.is_relative_to(ROOT), runs)

    def test_trigger_prompts_meet_minimums(self):
        data = json.loads((EVALS / "trigger" / "prompts.json").read_text(encoding="utf-8"))
        prompts = data["prompts"]
        positives = [p for p in prompts if p["expect"] == "ai-dlc"]
        negatives = [p for p in prompts if p["expect"] == "none"]
        self.assertGreaterEqual(len(positives), 12)
        self.assertGreaterEqual(len(negatives), 12)
        for group in (positives, negatives):
            portuguese = sum(1 for p in group if p["lang"] == "pt")
            self.assertGreaterEqual(portuguese * 2, len(group) - 1)
        texts = [p["prompt"] for p in negatives]
        self.assertTrue(any("typo" in t for t in texts))
        self.assertTrue(any("Debug the layout" in t for t in texts))
        self.assertTrue(any("debug do layout" in t for t in texts))
        self.assertEqual(len(data["distractors"]), 6)


if __name__ == "__main__":
    unittest.main()
