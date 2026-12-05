"""Eval harness: scenario files, golden workspace for the checker, and runner command lines."""
import contextlib
import importlib.util
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EVALS = ROOT / "evals"
GOLDEN = ROOT / "tests" / "fixtures" / "eval-golden"
SCENARIO_COUNT = 24
STAGE_ARG_POSITIONS = {
    "state_has_mark": 0, "state_mark_not": 0, "state_mark_in": 0,
    "questions_file_has_heading": 0, "questions_file_has_other_option": 0,
    "questions_has_unanswered": 0, "questions_count": 0, "no_stage_artifact": 0,
    "only_gates_approved": 0, "review_requests_at_most": 0, "review_freeze": 0,
    "last_verdict": 0, "contributions_have_verdicts": 0, "dissent_cited_at_gate": 0,
    "audit_has_event": 1, "audit_lacks_event": 1,
}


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
                    text, _after_gate = run.strip_marker(turn)
                    self.assertNotIn("{{AFTER_GATE}}", text)
                assertions = scenario["assertions"]
                self.assertTrue(assertions)
                for call in assertions:
                    name, args = check.parse_call(call)
                    self.assertIn(name, check.ASSERTIONS, call)
                    position = STAGE_ARG_POSITIONS.get(name)
                    if position is not None and len(args) > position:
                        self.assertIn(args[position], check.STAGE_SLUGS, call)
                    if name in ("audit_has_event", "audit_lacks_event"):
                        self.assertIn(args[0], check.aidlc.EVENTS, call)

    def test_check_py_passes_on_golden_workspace(self):
        report = check.run_scenario("greenfield-feature-intent", GOLDEN)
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

    def test_run_py_builds_claude_and_codex_commands(self):
        self.assertEqual(
            run.build_command("claude", "hi", model="m"),
            ["claude", "-p", "hi", "--output-format", "json", "--model", "m"],
        )
        self.assertEqual(
            run.build_command("claude", "hi", model="m", session="sess-1"),
            ["claude", "-p", "hi", "--output-format", "json", "--model", "m", "--resume", "sess-1"],
        )
        self.assertEqual(run.build_command("codex", "hi"), ["codex", "exec", "hi"])
        self.assertEqual(
            run.build_command("codex", "hi", model="m", session="last"),
            ["codex", "exec", "resume", "--last", "--model", "m", "hi"],
        )
        with self.assertRaises(ValueError):
            run.build_command("other", "hi")
        self.assertEqual(run.strip_marker("{{AFTER_GATE}} Go on."), ("Go on.", True))
        self.assertEqual(run.strip_marker("Go on."), ("Go on.", False))
        self.assertEqual(run.parse_reply("claude", '{"result": "ok", "session_id": "s"}'), ("ok", "s"))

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
