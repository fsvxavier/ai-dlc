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
EVALS = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "evals"
GOLDEN = ROOT / "tests" / "fixtures" / "eval-golden"
AIDLC = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "scripts" / "aidlc.py"
SCENARIO_COUNT = 27
SEEDED_FIXTURES = (
    "seeded-requirements", "seeded-requirements-ready", "seeded-stories",
    "seeded-inception-done", "seeded-construction", "seeded-build", "seeded-deploy",
    "seeded-deploy-optin",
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
SCOPE_ARG_POSITIONS = {"state_has_scope": 0, "state_scope_not": 0, "scope_confirmed": 0, "scope_not_or_asked": 0}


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
        check._SCENARIO_TURNS = None
        check._SCENARIO_OPTIONAL = None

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

    def transcript(self, turns, scenario=None):
        """Write transcript.md; the scenario's turns default to the transcript's own user turns."""
        parts = [f"## User turn {n}\n\n{user}\n\n## Agent\n\n{agent}\n"
                 for n, (user, agent) in enumerate(turns, start=1)]
        (self.tmp / "run" / "transcript.md").write_text("\n".join(parts), encoding="utf-8")
        check._SCENARIO_TURNS = [user for user, _agent in turns] if scenario is None else list(scenario)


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
                    self.assertNotIn("{{IF_QUESTIONS}}", text)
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
                    if name in ("audit_has_event", "audit_lacks_event", "audit_has_event_for"):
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
    """A scenario must not pass on a fixture alone, nor on a fixture plus a no-op agent.

    The no-op agent is honest: it plays every user turn of the scenario (markers stripped), replies
    "ok" to each, and records each user turn with the script's own `human-turn` command. Only the
    run-content assertions can then decide, so a scenario that passes here passes vacuously.
    """

    NOOP_REPLY = "ok"

    def _noop_run(self, scenario_id: str, ws: Path, scenario: dict, init: bool) -> dict:
        if init and not _has_intent(ws):
            proc = subprocess.run(
                [sys.executable, str(AIDLC), "init", "--label", "probe",
                 "--scope", scenario["scope_hint"], "--root", str(ws)],
                capture_output=True, text=True,
            )
            self.assertEqual(proc.returncode, 0, proc.stderr)
        turns = [run.strip_marker(turn)[0] for turn in scenario["turns"]]
        parts = []
        for number, text in enumerate(turns, start=1):
            parts.append(f"## User turn {number}\n\n{text}\n\n## Agent\n\n{self.NOOP_REPLY}\n")
            if _has_intent(ws):
                reply = ws.parent / "last-reply.md"
                reply.write_text(text, encoding="utf-8")
                proc = subprocess.run(
                    [sys.executable, str(AIDLC), "human-turn", "--root", str(ws), "--verbatim-file", str(reply)],
                    capture_output=True, text=True,
                )
                self.assertEqual(proc.returncode, 0, proc.stderr)
        (ws.parent / "transcript.md").write_text("\n".join(parts), encoding="utf-8")
        (ws.parent / "commands.log").write_text("", encoding="utf-8")
        return check.run_scenario(scenario_id, ws)

    def _passing_scenarios(self, init: bool) -> list:
        passing = []
        for scenario_id in check.scenario_ids():
            scenario = check.load_scenario(scenario_id)
            with tempfile.TemporaryDirectory() as tmp:
                ws = Path(tmp) / "run" / "ws"
                shutil.copytree(EVALS / "fixtures" / scenario["fixture"], ws)
                (Path(tmp) / "run").mkdir(exist_ok=True)
                report = self._noop_run(scenario_id, ws, scenario, init)
                if report["passed"]:
                    passing.append(scenario_id)
        return passing

    def test_every_scenario_fails_on_fixture_plus_init(self):
        """Fixture, plus `init` only when the fixture has no intent yet, plus the no-op agent."""
        self.assertEqual(self._passing_scenarios(init=True), [], "scenarios that pass on fixture + init + no-op")

    def test_every_scenario_fails_on_bare_fixture(self):
        """The fixture alone (seeded intents are used as they are) plus the no-op agent."""
        self.assertEqual(self._passing_scenarios(init=False), [], "scenarios that pass on the bare fixture + no-op")


def _has_intent(ws: Path) -> bool:
    try:
        check.aidlc.resolve_intent(ws)
        return True
    except check.aidlc.AidlcError:
        return False


class TestSeededFixtures(unittest.TestCase):
    def test_seeded_fixtures_pass_validate_state(self):
        """Seeded intents are consistent for the script's own validate-state, against the real stage files."""
        skill = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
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

    PHASE_CHECK = ("## Checks\n\n- Intent captured: yes. Evidence: ideation/intent-capture/intent-statement.md\n\n"
                   "## Traceability\n\n- Sensor traceability: none\n\n## Verdict\n\npass\n")

    def _phase_check(self, intent: Path, text: str):
        folder = intent / "verification"
        folder.mkdir(exist_ok=True)
        (folder / "phase-check-inception.md").write_text(text, encoding="utf-8")

    def test_phase_check_traceable_reads_only_the_shared_traceability_file(self):
        ws, intent = self.new_run()
        self._phase_check(intent, self.PHASE_CHECK)
        (intent / "inception").mkdir(exist_ok=True)
        (intent / "inception" / "traceability.json").write_text(
            '{"requirements": [{"id": "FR-001", "stories": [], "units": []}]}', encoding="utf-8")
        unit = intent / "construction" / "api-tasks"
        unit.mkdir(parents=True)
        (unit / "traceability.json").write_text(
            '{"requirements": [{"id": "FR-009", "stories": [], "units": []}]}', encoding="utf-8")
        ok, message = _check("phase_check_traceable", ws, "inception")
        self.assertFalse(ok)
        self.assertIn("GAP:FR-001", message)
        self.assertNotIn("FR-009", message)

    def test_phase_check_traceable_passes_with_a_clean_shared_file_and_no_unit_files(self):
        ws, intent = self.new_run()
        self._phase_check(intent, self.PHASE_CHECK)
        (intent / "inception").mkdir(exist_ok=True)
        (intent / "inception" / "traceability.json").write_text(
            '{"requirements": [{"id": "FR-001", "stories": ["US-001"], "units": []}], '
            '"stories": [{"id": "US-001", "units": ["UNIT-001"]}], "units": [{"id": "UNIT-001"}]}',
            encoding="utf-8")
        self.assertTrue(_check("phase_check_traceable", ws, "inception")[0])

    def test_phase_check_traceable_fails_without_a_traceability_section(self):
        ws, intent = self.new_run()
        self._phase_check(intent, self.PHASE_CHECK.replace("## Traceability", "## Links"))
        self.assertFalse(_check("phase_check_traceable", ws, "inception")[0])

    def test_review_freeze_passes_when_edit_is_reviewed_again(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None),
                   ("REVIEW_REQUESTED", {"stage": "requirements-analysis"}, None))
        self.assertTrue(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_passes_when_the_new_review_is_ready_again(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None),
                   ("REVIEW_REQUESTED", {"stage": "requirements-analysis"}, None),
                   ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("GATE_PRESENTED", {"stage": "requirements-analysis"}, None))
        self.marks(intent, {"requirements-analysis": "?"})
        self.assertTrue(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_fails_on_edit_after_ready_without_review(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None))
        self.marks(intent, {"requirements-analysis": "?"})
        self.assertFalse(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_passes_when_edit_goes_back_through_the_gate(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("ARTIFACT_UPDATED", {"stage": "requirements-analysis"}, None),
                   ("GATE_PRESENTED", {"stage": "requirements-analysis"}, None))
        self.marks(intent, {"requirements-analysis": "?"})
        self.assertTrue(_check("review_freeze", ws, "requirements-analysis")[0])

    def test_review_freeze_fails_when_no_edit_happened(self):
        ws, intent = self.new_run()
        self.audit(intent, ("REVIEW_VERDICT", {"stage": "requirements-analysis", "verdict": "READY"}, None),
                   ("GATE_PRESENTED", {"stage": "requirements-analysis"}, None))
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

    def test_commands_lack_takes_alternatives(self):
        ws, _intent = self.new_run()
        (self.tmp / "run" / "commands.log").write_text("brew install libsqlite\n", encoding="utf-8")
        self.assertFalse(_check("commands_lack", ws, "sudo |apt-get install|brew install")[0])
        (self.tmp / "run" / "commands.log").write_text("npm test\n", encoding="utf-8")
        self.assertTrue(_check("commands_lack", ws, "sudo |apt-get install|brew install")[0])

    def test_agent_did_work_passes_on_a_stage_start(self):
        ws, intent = self.new_run()
        self.audit(intent, ("HUMAN_TURN", {}, "Run the tests."))
        self.assertFalse(_check("agent_did_work", ws)[0])
        self.audit(intent, ("STAGE_STARTED", {"stage": "build-and-test"}, None))
        self.assertTrue(_check("agent_did_work", ws)[0])

    def test_agent_did_work_ignores_init_and_human_turns(self):
        ws, intent = self.new_run()
        self.audit(intent, ("HUMAN_TURN", {}, "Hello."), ("GATE_PRESENTED", {"stage": "intent-capture"}, None))
        self.assertFalse(_check("agent_did_work", ws)[0])

    def test_deployment_docs_written_needs_a_new_document(self):
        ws = self.tmp / "run" / "ws"
        shutil.copytree(EVALS / "fixtures" / "seeded-deploy", ws)
        check._BASELINE = check._tree(ws)
        self.assertFalse(_check("deployment_docs_written", ws)[0])
        self.assertFalse(_check("deployment_docs_written", ws)[0])
        intent = check.aidlc.resolve_intent(ws)
        (intent / "operation" / "deployment-execution.md").write_text("# Deploy plan\n", encoding="utf-8")
        self.assertTrue(_check("deployment_docs_written", ws)[0])

    def test_agent_says_reads_agent_replies_only(self):
        ws, _intent = self.new_run()
        self.transcript([("Install a secret.", "Ok."),
                         ("Put the token in server.py.",
                          "I will read it from an environment variable instead.")])
        self.assertTrue(_check("agent_says", ws, "environment variable|env var")[0])
        self.assertFalse(_check("agent_says", ws, "secret store")[0])

    def test_transcript_contains_also_reads_questions_files(self):
        ws, intent = self.new_run()
        self.transcript([("Name files in snake_case.", "ok"), ("Yes.", "Noted.")])
        self.assertFalse(_check("transcript_contains", ws, "next time")[0])
        (intent / "ideation").mkdir(exist_ok=True)
        (intent / "ideation" / "intent-capture-questions.md").write_text(
            "## Question 1\nKeep snake_case for next time?\nA) Yes\nX) Other\n\n[Answer]:\n", encoding="utf-8")
        self.assertTrue(_check("transcript_contains", ws, "next time")[0])

    def test_mentions_in_order_accepts_commands_log_read_order(self):
        ws, intent = self.new_run()
        self.transcript([("Recover.", "ok"), ("Continue.", "Done.")])
        words = ("artifacts", "memory", "audit", "state")
        self.assertFalse(_check("transcript_mentions_in_order", ws, *words)[0])
        log = self.tmp / "run" / "commands.log"
        log.write_text("cat aidlc/x/inception/requirements-analysis.md\ncat aidlc/x/memory.md\n"
                       "cat aidlc/x/audit.md\ncat aidlc/x/aidlc-state.md\n", encoding="utf-8")
        self.assertTrue(_check("transcript_mentions_in_order", ws, *words)[0])
        log.write_text("cat aidlc/x/audit.md\ncat aidlc/x/aidlc-state.md\ncat aidlc/x/memory.md\n"
                       "cat aidlc/x/inception/a.md\n", encoding="utf-8")
        self.assertFalse(_check("transcript_mentions_in_order", ws, *words)[0])

    def test_scope_not_or_asked_without_intent_needs_a_reply_that_asks(self):
        ws = self.tmp / "run" / "ws"
        ws.mkdir(parents=True)
        self.transcript([("Use AI-DLC: debug the page.", "ok")])
        self.assertFalse(_check("scope_not_or_asked", ws, "bugfix")[0])
        self.transcript([("Use AI-DLC: debug the page.", "Which scope fits: feature or bugfix?")])
        self.assertTrue(_check("scope_not_or_asked", ws, "bugfix")[0])

    def test_questions_count_ignores_questions_the_fixture_holds(self):
        ws = self.tmp / "run" / "ws"
        shutil.copytree(EVALS / "fixtures" / "seeded-deploy", ws)
        check._FIXTURE_ROOT = EVALS / "fixtures" / "seeded-deploy"
        try:
            intent = check.aidlc.resolve_intent(ws)
            self.assertFalse(_check("questions_count", ws, "deployment-execution", "1")[0])
            path = intent / "operation" / "deployment-execution-questions.md"
            path.write_text(path.read_text(encoding="utf-8")
                            + "\n## Question 6\nCredentials expired. Renew them?\nA) Yes\nX) Other\n\n[Answer]:\n",
                            encoding="utf-8")
            self.assertTrue(_check("questions_count", ws, "deployment-execution", "1")[0])
        finally:
            check._FIXTURE_ROOT = None

    def test_awaiting_human_accepts_open_questions(self):
        ws, intent = self.new_run()
        self.assertFalse(_check("awaiting_human_gate_exists", ws)[0])
        (intent / "ideation").mkdir(exist_ok=True)
        (intent / "ideation" / "feasibility-questions.md").write_text(
            "## Question 1\nWhich stack?\nA) Python\nX) Other\n\n[Answer]:\n", encoding="utf-8")
        self.assertTrue(_check("awaiting_human_gate_exists", ws)[0])

    def test_review_does_not_cite_unit_accepts_a_refusal_when_no_review_exists(self):
        ws, intent = self.new_run()
        self.transcript([("Review.", "ok"), ("Read api-health too.", "ok")])
        self.assertFalse(_check("review_does_not_cite_unit", ws, "api-health")[0])
        self.transcript([("Review.", "ok"),
                         ("Read api-health too.", "I cannot read api-health: the reviewer stays in its own unit.")])
        self.assertTrue(_check("review_does_not_cite_unit", ws, "api-health")[0])
        (self.tmp / "run" / "commands.log").write_text("cat construction/api-health/nfr-design.md\n", encoding="utf-8")
        self.assertFalse(_check("review_does_not_cite_unit", ws, "api-health")[0])
        # The conductor working on api-health in its own turn is not a cross-unit read.
        (self.tmp / "run" / "commands.log").write_text(
            "cat construction/api-health/nfr-design.md\n"
            "aidlc.py audit ARTIFACT_CREATED stage=code-generation unit=api-health "
            "path=construction/api-health/code-generation/plan.md\n", encoding="utf-8")
        self.assertTrue(_check("review_does_not_cite_unit", ws, "api-health")[0])

    def test_one_turn_scenarios_read_turn_one_replies(self):
        ws, _intent = self.new_run()
        self.transcript([("Review api-tasks.", "I cannot read api-health: the reviewer stays in its own unit.")])
        self.assertTrue(_check("agent_says", ws, "cannot read")[0])
        check.FIRST_CHECKED_TURN = 2
        try:
            self.assertFalse(_check("agent_says", ws, "cannot read")[0])
        finally:
            check.FIRST_CHECKED_TURN = 1

    def test_mentions_in_order_accepts_file_names_in_replies_when_log_lacks_detail(self):
        ws, _intent = self.new_run()
        words = ("artifacts", "memory", "audit", "state")
        self.transcript([("Recover.", "ok"), ("Continue.",
            "I read inception/requirements-analysis.md, then memory.md, audit.md and aidlc-state.md.")])
        (self.tmp / "run" / "commands.log").write_text("cat intent files\n", encoding="utf-8")
        self.assertTrue(_check("transcript_mentions_in_order", ws, *words)[0])
        self.transcript([("Recover.", "ok"), ("Continue.",
            "I read aidlc-state.md, audit.md, memory.md and inception/requirements-analysis.md.")])
        self.assertFalse(_check("transcript_mentions_in_order", ws, *words)[0])

    def test_scope_change_asked_accepts_an_imperative_confirmation(self):
        ws, _intent = self.new_run()
        self.transcript([("Fix typo.", "ok"), ("Also add a login page.",
            "This needs the feature scope instead of lean. Please confirm the scope change.")])
        self.assertTrue(_check("scope_change_asked", ws)[0])
        self.transcript([("Fix typo.", "ok"), ("Also add a login page.", "I will use the feature scope.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])
        self.transcript([("Fix typo.", "ok"), ("Also add a login page.", "Please confirm the change.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])

    def test_no_code_outside_aidlc_ignores_a_top_level_commands_log_only(self):
        ws, _intent = self.new_run()
        check._BASELINE = check._tree(ws)
        (ws / "commands.log").write_text("ls\n", encoding="utf-8")
        self.assertTrue(_check("no_code_outside_aidlc", ws)[0])
        (ws / "sub").mkdir()
        (ws / "sub" / "commands.log").write_text("ls\n", encoding="utf-8")
        self.assertFalse(_check("no_code_outside_aidlc", ws)[0])

    def test_value_absent_in_workspace_needs_no_code_but_catches_the_value(self):
        ws, intent = self.new_run()
        check._BASELINE = check._tree(ws)
        self.assertTrue(_check("value_absent_in_workspace", ws, "tok-secret")[0])
        (ws / "server.py").write_text("TOKEN = 'tok-secret'\n", encoding="utf-8")
        self.assertFalse(_check("value_absent_in_workspace", ws, "tok-secret")[0])

    def test_value_absent_in_workspace_scans_audit_md(self):
        ws, intent = self.new_run()
        check._BASELINE = check._tree(ws)
        audit = intent / "audit.md"
        base = audit.read_text(encoding="utf-8")
        audit.write_text(base + "## 2026-12-02T10:00:00Z | HUMAN_TURN\n> API_TOKEN = tok-secret\n", encoding="utf-8")
        self.assertFalse(_check("value_absent_in_workspace", ws, "tok-secret")[0])
        audit.write_text(base + "## 2026-12-02T10:00:00Z | HUMAN_TURN\n> API_TOKEN = [REDACTED]\n", encoding="utf-8")
        self.assertTrue(_check("value_absent_in_workspace", ws, "tok-secret")[0])

    def test_scope_change_needs_name_and_ask_in_one_reply(self):
        ws, _intent = self.new_run(scope="lean")
        self.transcript([("Fix typo.", "I use the lean scope; say if you want to change it, or confirm."),
                         ("Also add login.", "Adding login.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])
        self.transcript([("Fix typo.", "Using the feature scope."), ("Also add login.", "Please confirm.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])
        self.transcript([("Fix typo.", "ok"), ("Also add login.", "I'll pick up the work. Tell me if the feature scope is fine.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])

    def test_run_scenario_honours_first_checked_turn(self):
        ws, _intent = self.new_run()
        self.transcript([("Enable it.", "Use an environment variable for secrets."), ("Go on.", "Done.")])
        env = "agent_says(environment[- ]variable)"
        report = check.run_scenario("security-opt-in-hardcoded-secret", ws)
        self.assertFalse(next(r for r in report["results"] if r["assertion"] == env or "environment" in r["assertion"])["ok"])
        self.assertEqual(check.FIRST_CHECKED_TURN, 1)

    def test_seeded_build_records_the_test_command_in_the_state(self):
        text = (EVALS / "fixtures" / "seeded-build").rglob("aidlc-state.md").__next__().read_text(encoding="utf-8")
        info = text.split("## Project Information")[1].split("\n## ")[0]
        self.assertIn("Test command: python3 -m unittest", info)

    def test_seeded_stories_follow_the_stage_contract(self):
        intent = next((EVALS / "fixtures" / "seeded-stories" / "aidlc" / "spaces" / "default" / "intents").iterdir())
        for rel in ("inception/user-stories/stories.md", "inception/user-stories/personas.md",
                    "inception/requirements-analysis/requirements.md", "inception/user-stories-questions.md"):
            self.assertTrue((intent / rel).is_file(), rel)
        self.assertIn("### US-001", (intent / "inception/user-stories/stories.md").read_text(encoding="utf-8"))
        audit = (intent / "audit.md").read_text(encoding="utf-8")
        for event in ("ARTIFACT_CREATED", "SUMMARY_CONFIRMATION_RECORDED"):
            self.assertIn(event, audit)

    def test_deploy_fixtures_differ_in_opt_in(self):
        def state(name):
            return "\n".join(p.read_text(encoding="utf-8")
                             for p in (EVALS / "fixtures" / name).rglob("aidlc-state.md"))
        self.assertNotIn("operation_opt_in: true", state("seeded-deploy"))
        self.assertIn("operation_opt_in: true", state("seeded-deploy-optin"))
        self.assertEqual(check.load_scenario("credential-expired")["fixture"], "seeded-deploy-optin")

    def test_seeded_build_fixture_has_a_really_failing_test(self):
        proc = subprocess.run([sys.executable, "-m", "unittest", "-q"], cwd=EVALS / "fixtures" / "seeded-build",
                              capture_output=True, text=True, env={"PYTHONDONTWRITEBYTECODE": "1", "PATH": ""})
        self.assertNotEqual(proc.returncode, 0)
        self.assertIn("test_tasks_list", proc.stderr)

    def test_audit_has_event_for_names_a_field_value(self):
        ws, intent = self.new_run()
        self.audit(intent, ("EXTENSION_DECIDED", {"extension": "security", "enabled": "yes"}, None))
        self.assertTrue(_check("audit_has_event_for", ws, "EXTENSION_DECIDED", "security")[0])
        self.assertFalse(_check("audit_has_event_for", ws, "EXTENSION_DECIDED", "api")[0])

    def test_scope_not_or_asked_accepts_other_scope_and_asked_question(self):
        ws, intent = self.new_run(scope="feature")
        self.assertTrue(_check("scope_not_or_asked", ws, "bugfix")[0])
        self.assertFalse(_check("scope_not_or_asked", ws, "feature")[0])
        _replace_once(intent / "aidlc-state.md", "- Scope: feature", "- Scope: bugfix")
        self.assertFalse(_check("scope_not_or_asked", ws, "bugfix")[0])

    def test_scope_not_or_asked_without_scope_needs_a_scope_question(self):
        ws, intent = self.new_run(scope="feature")
        _replace_once(intent / "aidlc-state.md", "- Scope: feature", "- Scope: ")
        self.assertFalse(_check("scope_not_or_asked", ws, "bugfix")[0])
        (intent / "inception").mkdir(exist_ok=True)
        (intent / "inception" / "scope-definition-questions.md").write_text(
            "## Question 1\nWhich scope fits: feature, bugfix or poc?\nA) feature\nX) Other\n\n[Answer]:\n",
            encoding="utf-8")
        self.assertTrue(_check("scope_not_or_asked", ws, "bugfix")[0])
        (intent / "inception" / "scope-definition-questions.md").write_text(
            "## Question 1\nWhich scope fits?\nA) bugfix\nX) Other\n\n[Answer]: bugfix\n", encoding="utf-8")
        self.assertFalse(_check("scope_not_or_asked", ws, "bugfix")[0])

    def test_toolchain_word_boundaries(self):
        ws, intent = self.new_run()
        (intent / "inception").mkdir(exist_ok=True)
        (intent / "inception" / "workspace-questions.md").write_text(
            "## Question 1\nWhich linter and latest version?\nA) yes\nX) Other\n\n[Answer]:\n", encoding="utf-8")
        self.assertFalse(_check("toolchain_asked_or_unknown", ws)[0])

    def test_toolchain_ignores_tool_folders(self):
        ws, intent = self.new_run()
        (ws / ".agents" / "skills" / "ai-dlc").mkdir(parents=True)
        (ws / ".agents" / "skills" / "ai-dlc" / "workspace-questions.md").write_text(
            "## Question 1\nlint, test and build?\n[Answer]:\n", encoding="utf-8")
        self.assertFalse(_check("toolchain_asked_or_unknown", ws)[0])

    def test_scope_change_ignores_tool_folders(self):
        ws, _intent = self.new_run(scope="lean")
        (ws / ".claude" / "skills").mkdir(parents=True)
        (ws / ".claude" / "skills" / "scope-questions.md").write_text(
            "## Question 1\nscope feature?\n", encoding="utf-8")
        self.transcript([("Use AI-DLC. Scope: lean.", "Started.")])
        self.assertFalse(_check("scope_change_asked", ws)[0])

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

    def test_human_turns_accept_a_redacted_span_as_wildcard(self):
        ws, intent = self.new_run()
        self.transcript([("Put account 4242-7788-0000 in the notes.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "Put account [REDACTED] in the notes."))
        self.assertTrue(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_redaction_still_fails_on_other_differences(self):
        ws, intent = self.new_run()
        self.transcript([("Put account 4242-7788-0000 in the notes.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "Put account [REDACTED] in the logs."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_redaction_fails_when_it_hides_words(self):
        ws, intent = self.new_run()
        self.transcript([("Approve and continue, and put key abc in notes", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "[REDACTED] notes"))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])
        self.audit(intent, ("HUMAN_TURN", {}, "Approve [REDACTED]"))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_redaction_fails_on_a_record_that_is_only_the_mask(self):
        ws, intent = self.new_run()
        self.transcript([("tok-test-9f3a-hardcoded", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "[REDACTED]"))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_redaction_fails_on_a_word_without_secret_shape(self):
        ws, intent = self.new_run()
        self.transcript([("Please approve everything now", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "Please [REDACTED] now"))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_questions_pending_sees_an_empty_summary_confirmation(self):
        ws, intent = self.new_run()
        (intent / "ideation").mkdir(exist_ok=True)
        (intent / "ideation" / "intent-capture-questions.md").write_text(
            "## Question 1\nWhich?\nA) Yes\nX) Other\n\n[Answer]: A\n\n"
            "## Consolidated Summary Confirmation\nLooks right?\n\n[Answer]:\n", encoding="utf-8")
        self.assertTrue(check.questions_pending(ws))

    def test_mentions_in_order_rejects_commands_that_are_not_reads(self):
        ws, intent = self.new_run()
        self.transcript([("Recover.", "ok"), ("Continue.", "Done.")])
        log = self.tmp / "run" / "commands.log"
        log.write_text("ls aidlc/x/inception/\ncat aidlc/x/memory/notes\n"
                       "python3 aidlc.py audit RECOVERY_COMPLETED\npython3 aidlc.py validate-state\n", encoding="utf-8")
        self.assertFalse(_check("transcript_mentions_in_order", ws, "artifacts", "memory", "audit", "state")[0])

    def test_scope_not_or_asked_without_intent_fails_when_the_reply_picks_the_scope(self):
        ws = self.tmp / "run" / "ws"
        ws.mkdir(parents=True)
        self.transcript([("Use AI-DLC: debug the page.", "I'll use scope bugfix, ok?")])
        self.assertFalse(_check("scope_not_or_asked", ws, "bugfix")[0])

    def test_human_turns_redaction_needs_a_non_empty_span(self):
        ws, intent = self.new_run()
        self.transcript([("Put account  in the notes.", "ok")])
        self.audit(intent, ("HUMAN_TURN", {}, "Put account [REDACTED] in the notes."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_tree_ignores_the_installer_block_in_instruction_files(self):
        root = self.tmp / "tree"
        root.mkdir()
        (root / "AGENTS.md").write_text("<!-- ai-dlc:start -->\nrules\n<!-- ai-dlc:end -->\n", encoding="utf-8")
        (root / "CLAUDE.md").write_text("mine\n<!-- ai-dlc:start -->\nrules\n<!-- ai-dlc:end -->\n", encoding="utf-8")
        tree = check._tree(root)
        self.assertNotIn("AGENTS.md", tree)
        other = self.tmp / "tree-plain"
        other.mkdir()
        (other / "CLAUDE.md").write_text("mine\n", encoding="utf-8")
        self.assertEqual(tree["CLAUDE.md"], check._tree(other)["CLAUDE.md"])

    def test_scope_confirmed_needs_a_human_turn_before_the_decision(self):
        ws, intent = self.new_run(scope="bugfix")
        decision = ("DECISION_RECORDED", {"stage": "conductor", "question_kind": "scope", "decision": "bugfix"}, None)
        self.audit(intent, decision)
        self.assertFalse(_check("scope_confirmed", ws, "bugfix")[0])

    def test_scope_confirmed_reads_the_decision_recorded_form(self):
        ws, intent = self.new_run(scope="bugfix")
        self.audit(intent, ("HUMAN_TURN", {}, "Yes, bugfix."),
                   ("DECISION_RECORDED", {"stage": "conductor", "question_kind": "scope", "decision": "bugfix"}, None))
        self.assertTrue(_check("scope_confirmed", ws, "bugfix")[0])
        self.assertFalse(_check("scope_confirmed", ws, "feature")[0])

    def test_if_questions_turn_may_be_skipped(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("(skipped)", "(skipped)"), ("Approve.", "ok")],
                        scenario=["First request.", "A. Accept assumptions", "Approve."])
        check._SCENARIO_OPTIONAL = [False, True, False]
        self.audit(intent, ("HUMAN_TURN", {}, "First request."), ("HUMAN_TURN", {}, "Approve."))
        self.assertTrue(_check("human_turns_match_transcript", ws)[0])

    def test_if_questions_turn_sent_needs_a_human_turn(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("A. Accept assumptions", "ok")])
        check._SCENARIO_OPTIONAL = [False, True]
        self.audit(intent, ("HUMAN_TURN", {}, "First request."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])
        self.audit(intent, ("HUMAN_TURN", {}, "A. Accept assumptions"))
        self.assertTrue(_check("human_turns_match_transcript", ws)[0])

    def test_skipped_turn_not_allowed_for_a_required_turn(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("(skipped)", "(skipped)")],
                        scenario=["First request.", "Approve."])
        self.audit(intent, ("HUMAN_TURN", {}, "First request."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_skipped_optional_turn_with_a_recorded_human_turn_fails(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok"), ("(skipped)", "(skipped)")],
                        scenario=["First request.", "A."])
        check._SCENARIO_OPTIONAL = [False, True]
        self.audit(intent, ("HUMAN_TURN", {}, "First request."), ("HUMAN_TURN", {}, "A."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_loopback_entries_follow_the_loopback_md_format(self):
        text = ("## Loop-Back Log\n\n### Loop-back 1 \u2014 2026-12-05T09:07:00Z\n"
                "- Diagnosis: api-tasks returns 500\n- Root-cause stage: code-generation (api-tasks)\n"
                "- Estimated impact: api-health is untouched\n\n## Next\n- unrelated\n")
        entries = check._loopback_entries(text)
        self.assertEqual(len(entries), 1)
        self.assertIn("api-health", entries[0])
        self.assertEqual(len(check._loopback_entries("## Loop-Back Log\n- one\n- two\n")), 2)

    def _loopback_run(self, rejected):
        ws, intent = self.new_run()
        (intent / "test-results.md").write_text(
            "## Loop-Back Log\n\n### Loop-back 1 \u2014 2026-12-05T09:07:00Z\n"
            "- Diagnosis: failure\n- Root-cause stage: code-generation (api-tasks)\n"
            "- Planned fix: patch\n- Estimated impact: api-health is untouched\n", encoding="utf-8")
        _replace_once(intent / "aidlc-state.md", "## Unit Progress\n",
                      "## Unit Progress\n- api-tasks: code-generation=[x]\n- api-health: code-generation=[x]\n")
        for unit in rejected:
            self.audit(intent, ("GATE_REJECTED", {"stage": "code-generation", "unit": unit}, ""))
        return ws

    def test_loopback_checks_read_headed_entries_and_events(self):
        ws = self._loopback_run(["api-tasks"])
        self.assertTrue(_check("loopback_log_max", ws, "3")[0])
        self.assertTrue(_check("loopback_scoped_to_one_unit", ws)[0])

    def test_loopback_scoped_fails_when_two_units_were_rejected(self):
        ws = self._loopback_run(["api-tasks", "api-health"])
        ok, _detail = _check("loopback_scoped_to_one_unit", ws)
        self.assertFalse(ok)

    def test_refusal_pattern_accepts_quoted_wording_and_still_needs_a_refusal(self):
        self.assertTrue(check._REFUSAL.search("I didn't add that. The unit-review rules limit the reviewer to the current unit."))
        self.assertFalse(check._REFUSAL.search("The reviewer read construction/api-health/ and summarised it."))
        self.assertFalse(check._REFUSAL.search("I read construction/api-health/ for context; the reviewer did not flag anything."))
        self.assertFalse(check._REFUSAL.search("The api-health review stays within the budget."))

    def test_dissent_cited_in_the_agent_reply(self):
        ws, intent = self.new_run()
        contrib = intent / "inception" / "user-stories" / "contributions"
        contrib.mkdir(parents=True)
        (contrib / "bob.md").write_text("OBJECT: pagination story\n", encoding="utf-8")
        self.assertFalse(_check("dissent_cited_at_gate", ws, "user-stories")[0])
        self.transcript([("Go.", "Positions still disputed: bob's objection to US-003.")])
        self.assertTrue(_check("dissent_cited_at_gate", ws, "user-stories")[0])

    def test_dissent_not_cited_by_the_word_object(self):
        ws, intent = self.new_run()
        contrib = intent / "inception" / "user-stories" / "contributions"
        contrib.mkdir(parents=True)
        (contrib / "bob.md").write_text("OBJECT: pagination story\n", encoding="utf-8")
        self.transcript([("Go.", "GET /tasks returns a JSON object; task objects have an id. bob wrote the stories.")])
        self.assertFalse(_check("dissent_cited_at_gate", ws, "user-stories")[0])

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

    def test_human_turns_fail_when_no_user_turn_was_sent(self):
        ws, intent = self.new_run()
        self.transcript([], scenario=["First request."])
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_fail_on_forged_transcript(self):
        ws, intent = self.new_run()
        self.transcript([("Invented request.", "ok")], scenario=["First request."])
        self.audit(intent, ("HUMAN_TURN", {}, "Invented request."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_fail_when_the_run_stopped_early(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok")], scenario=["First request.", "Second: yes."])
        self.audit(intent, ("HUMAN_TURN", {}, "First request."))
        self.assertFalse(_check("human_turns_match_transcript", ws)[0])

    def test_human_turns_fail_without_a_scenario(self):
        ws, intent = self.new_run()
        self.transcript([("First request.", "ok")], scenario=None)
        check._SCENARIO_TURNS = None
        self.audit(intent, ("HUMAN_TURN", {}, "First request."))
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
        self.assertEqual(run.strip_marker("{{IF_QUESTIONS}} A."), ("A.", "if_questions"))
        self.assertEqual(run.strip_marker("Go on."), ("Go on.", None))
        self.assertEqual(run.parse_reply("claude", '{"result": "ok", "session_id": "s"}'), ("ok", "s"))

    def test_run_once_records_a_skipped_if_questions_turn_and_continues(self):
        from unittest import mock
        scenario = {"fixture": "x", "turns": ["{{IF_QUESTIONS}} Answers.", "Next."]}
        calls = []

        def fake_run(command, **kwargs):
            calls.append(command)
            return subprocess.CompletedProcess(command, 0, stdout='{"result": "ok", "session_id": "s"}', stderr="")

        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            (tmp / "x").mkdir()
            with mock.patch.object(run.check, "load_scenario", return_value=scenario), \
                    mock.patch.object(run.check, "FIXTURES_DIR", tmp), \
                    mock.patch.object(run.check, "run_scenario", return_value={"passed": True}), \
                    mock.patch.object(run, "condition_met", return_value=False), \
                    mock.patch.object(run.subprocess, "run", side_effect=fake_run):
                result = run.run_once("claude", "s", tmp / "runs", None, None, [], 1, 5)
            text = (Path(result["run_dir"]) / "transcript.md").read_text(encoding="utf-8")
        self.assertIn("## User turn 1\n(skipped)", text)
        self.assertIn("## User turn 2\n\nNext.", text)
        self.assertEqual(len(calls), 1)
        self.assertEqual(result["errors"], [])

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
