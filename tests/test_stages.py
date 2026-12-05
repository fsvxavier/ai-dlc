"""Stage files: frontmatter contract for the five groups (33 stages) and their cross-stage checks.

Task 8 created this file; tasks 9-11 extended it per group. Task 11 added the operation
group, the total count and the cross-stage checks (ALWAYS set, for_each set, consumes producers).
"""
import re
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
STAGES_DIR = SKILL_DIR / "references" / "stages"

REQUIRED_FIELDS = (
    "slug", "phase", "order", "execution", "condition", "lead_agent",
    "support_agents", "mode", "consumes", "requires_stage",
)
# The roles a stage may name: one persona file per role, plus the conductor (persona-less init owner).
KNOWN_AGENTS = {path.stem for path in (STAGES_DIR.parent / "agents").glob("*.md")} | {"conductor"}

INITIALIZATION = {
    "workspace-scaffold": "0.1",
    "workspace-detection": "0.2",
    "state-init": "0.3",
}
IDEATION = {
    "intent-capture": "1.1",
    "market-research": "1.2",
    "feasibility": "1.3",
    "scope-definition": "1.4",
    "team-formation": "1.5",
    "rough-mockups": "1.6",
    "approval-handoff": "1.7",
}
INCEPTION = {
    "reverse-engineering": "2.1",
    "practices-discovery": "2.2",
    "requirements-analysis": "2.3",
    "user-stories": "2.4",
    "refined-mockups": "2.5",
    "domain-design": "2.6",
    "units-generation": "2.7",
    "contract-design": "2.8",
    "delivery-planning": "2.9",
}
CONSTRUCTION = {
    "functional-design": "3.1",
    "nfr-requirements": "3.2",
    "nfr-design": "3.3",
    "infrastructure-design": "3.4",
    "code-generation": "3.5",
    "build-and-test": "3.6",
    "ci-pipeline": "3.7",
}
OPERATION = {
    "deployment-pipeline": "4.1",
    "environment-provisioning": "4.2",
    "deployment-execution": "4.3",
    "observability-setup": "4.4",
    "incident-response": "4.5",
    "performance-validation": "4.6",
    "feedback-optimization": "4.7",
}
GROUP = {**INITIALIZATION, **IDEATION, **INCEPTION, **CONSTRUCTION, **OPERATION}
EXPECTED_ORDER = {
    "initialization": INITIALIZATION,
    "ideation": IDEATION,
    "inception": INCEPTION,
    "construction": CONSTRUCTION,
    "operation": OPERATION,
}
TOTAL_STAGES = 33
# Operation stages whose live steps (deploy, provision, apply, load test, live query) need the opt-in.
OPERATION_LIVE = {
    "environment-provisioning", "deployment-execution", "observability-setup",
    "performance-validation", "feedback-optimization",
}
ALWAYS = {
    "workspace-scaffold", "workspace-detection", "state-init",
    "intent-capture", "scope-definition", "approval-handoff",
    "requirements-analysis", "units-generation", "delivery-planning",
    "code-generation", "build-and-test",
}
# The lean scope takes the three init stages, requirements-analysis, code-generation and build-and-test.
LEAN = {*INITIALIZATION, "requirements-analysis", "code-generation", "build-and-test"}
# Stages that run once for each Unit of work (for_each: unit).
PER_UNIT = {"functional-design", "nfr-requirements", "nfr-design", "infrastructure-design", "code-generation"}

BLOCK_SCALAR = re.compile(r"^\s*[A-Za-z_][\w-]*\s*:\s*[>|][-+]?\s*$")


def _group_files():
    """Map (phase, slug) -> path for every stage file in the three groups."""
    found = {}
    for phase in EXPECTED_ORDER:
        for path in sorted((STAGES_DIR / phase).glob("*.md")):
            found[(phase, path.stem)] = path
    return found


def _frontmatter_block(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    end = lines.index("---", 1)
    return "\n".join(lines[1:end])


class TestStageFiles(unittest.TestCase):
    def setUp(self):
        self.files = _group_files()
        self.parsed = {}
        for key, path in self.files.items():
            self.parsed[key] = aidlc.parse_frontmatter(path.read_text(encoding="utf-8"))

    def test_group_has_three_init_seven_ideation_nine_inception_seven_construction_and_seven_operation_files(self):
        for phase, expected in EXPECTED_ORDER.items():
            found = sorted(slug for group, slug in self.files if group == phase)
            self.assertEqual(found, sorted(expected), msg=phase)
        self.assertEqual(len(self.files), 33)

    def test_every_file_parses(self):
        self.assertEqual(len(self.parsed), 33)
        for key, fm in self.parsed.items():
            self.assertIsInstance(fm, dict, msg=str(key))

    def test_required_fields_present(self):
        for key, fm in self.parsed.items():
            for field in REQUIRED_FIELDS:
                self.assertIn(field, fm, msg=f"{key}: missing {field}")

    def test_slug_matches_filename_and_phase_matches_folder(self):
        for (phase, stem), fm in self.parsed.items():
            self.assertEqual(fm["slug"], stem, msg=f"{phase}/{stem}")
            self.assertEqual(fm["phase"], phase, msg=f"{phase}/{stem}")

    def test_order_is_pinned(self):
        for (phase, stem), fm in self.parsed.items():
            self.assertEqual(fm["order"], EXPECTED_ORDER[phase][stem], msg=f"{phase}/{stem}")

    def test_agents_are_known_roles(self):
        for key, fm in self.parsed.items():
            agents = [fm["lead_agent"], *fm["support_agents"]]
            if fm.get("reviewer"):
                agents.append(fm["reviewer"])
            for agent in agents:
                self.assertIn(agent, KNOWN_AGENTS, msg=f"{key}: unknown agent {agent!r}")

    def test_always_set_for_group(self):
        always = {slug for (_, slug), fm in self.parsed.items() if fm["execution"] == "ALWAYS"}
        self.assertEqual(always, ALWAYS)
        for (_, slug), fm in self.parsed.items():
            if slug not in ALWAYS:
                self.assertEqual(fm["execution"], "CONDITIONAL", msg=slug)

    def test_lean_scope_set(self):
        lean = {slug for (_, slug), fm in self.parsed.items() if "lean" in fm["scopes"]}
        self.assertEqual(lean, LEAN)

    def test_no_block_scalars_in_frontmatter(self):
        for key, path in self.files.items():
            block = _frontmatter_block(path.read_text(encoding="utf-8"))
            for line in block.split("\n"):
                self.assertIsNone(BLOCK_SCALAR.match(line), msg=f"{key}: {line!r}")

    def test_loader_reads_group_in_order(self):
        stages = [s for s in aidlc.load_stages(SKILL_DIR) if s.phase in EXPECTED_ORDER]
        self.assertEqual(
            [s.slug for s in stages], [*INITIALIZATION, *IDEATION, *INCEPTION, *CONSTRUCTION, *OPERATION],
        )
        self.assertEqual(
            [s.order for s in stages],
            [tuple(map(int, GROUP[s.slug].split("."))) for s in stages],
        )


BODY_SECTIONS = (
    "When it runs", "Inputs", "Steps", "Artifacts", "Sensors", "Learn", "Completion message",
)
GATE_EVENT = re.compile(r"GATE_(?:PRESENTED|APPROVED|REJECTED)\b(?!\s+stage=)")
BARE_HUMAN_TURN = re.compile(r"aidlc\.py human-turn(?!\s+--verbatim)")
QUESTION_FILE = re.compile(r"[\w./<>-]*-questions\.md")
SKIPPED_REASON = re.compile(r"STAGE_SKIPPED stage=[\w-]+( unit=<unit>)?")
# Every audit event that names a stage, with the rest of its line (fields after the stage).
STAGE_EVENT = re.compile(r"\b([A-Z_]+) stage=([\w-]+)([^\n`]*)")


def _body(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    end = lines.index("---", 1)
    return "\n".join(lines[end + 1:])


def _heading_at(body: str, heading: str) -> int:
    match = re.search(rf"^## {re.escape(heading)}[ \t]*$", body, re.MULTILINE)
    return match.start() if match else -1


class TestStageBodies(unittest.TestCase):
    def setUp(self):
        self.bodies = {}
        self.fm = {}
        for key, path in _group_files().items():
            text = path.read_text(encoding="utf-8")
            self.bodies[key] = _body(text)
            self.fm[key] = aidlc.parse_frontmatter(text)

    def test_required_sections_are_named_in_body(self):
        for key, fm in self.fm.items():
            for artifact, headings in (fm.get("required_sections") or {}).items():
                for heading in headings:
                    self.assertIn(heading, self.bodies[key],
                                  msg=f"{key}: {artifact} needs {heading!r} in the body")

    def test_body_sections_in_order(self):
        for key, body in self.bodies.items():
            positions = [_heading_at(body, heading) for heading in BODY_SECTIONS]
            for heading, pos in zip(BODY_SECTIONS, positions):
                self.assertGreaterEqual(pos, 0, msg=f"{key}: missing ## {heading}")
            self.assertEqual(positions, sorted(positions), msg=f"{key}: sections out of order")

    def test_gate_wording_matches_phase(self):
        for (phase, slug), body in self.bodies.items():
            if phase == "initialization":
                for token in ("Request changes", "Approve and continue", "GATE_PRESENTED"):
                    self.assertNotIn(token, body, msg=f"{slug}: {token!r} in an init stage")
            else:
                completion = body[_heading_at(body, "Completion message"):]
                self.assertIn("Request changes", completion, msg=slug)
                self.assertIn("Approve and continue", completion, msg=slug)

    def test_human_turn_is_only_recorded_verbatim(self):
        for key, body in self.bodies.items():
            match = BARE_HUMAN_TURN.search(body)
            self.assertIsNone(match, msg=f"{key}: bare human-turn at {match and match.start()}")

    def test_gate_events_carry_stage(self):
        for key, body in self.bodies.items():
            for match in GATE_EVENT.finditer(body):
                line = body[match.start(): body.find("\n", match.start())]
                self.fail(f"{key}: gate event without stage=: {line!r}")

    def test_question_files_match_phase_and_stage(self):
        for (phase, slug), body in self.bodies.items():
            paths = QUESTION_FILE.findall(body)
            for path in paths:
                if slug in PER_UNIT:
                    expected = f"construction/<unit>/{slug}-questions.md"
                else:
                    expected = f"{phase}/{slug}-questions.md"
                self.assertEqual(path, expected, msg=slug)
            if phase == "ideation":
                self.assertTrue(paths, msg=f"{slug}: no questions file named")


AUDIT_CALL = re.compile(r"aidlc\.py audit ([A-Z_]+)([^`\n]*)")
TRACE_FILE = re.compile(r"[\w./<>-]*traceability\.json")
STEP_ITEM = re.compile(r"^\d+\. ", re.MULTILINE)
WAIT_WORD = re.compile(r"\bwait\b", re.IGNORECASE)
AUDIT_KEY = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*$")


def _steps(body: str):
    """Each numbered item of the Steps section, as its own text."""
    section = body[_heading_at(body, "Steps"):_heading_at(body, "Artifacts")]
    starts = [m.start() for m in STEP_ITEM.finditer(section)]
    for index, start in enumerate(starts):
        end = starts[index + 1] if index + 1 < len(starts) else len(section)
        yield section[start:end]


TRACE_PATH = re.compile(r"construction/<unit>/[\w-]+/traceability\.json")


class TestPhaseProtocolRules(unittest.TestCase):
    """Protocol rules the inception, construction and operation stages must follow (tasks 9-11)."""

    def setUp(self):
        self.bodies = {}
        self.fm = {}
        for key, path in _group_files().items():
            if key[0] not in ("inception", "construction", "operation"):
                continue
            text = path.read_text(encoding="utf-8")
            self.bodies[key[1]] = _body(text)
            self.fm[key[1]] = aidlc.parse_frontmatter(text)

    def test_audit_keys_match_the_script_pattern(self):
        for slug, body in self.bodies.items():
            for match in AUDIT_CALL.finditer(body):
                for token in match.group(2).split():
                    if "=" in token:
                        key = token.split("=", 1)[0]
                        self.assertRegex(key, AUDIT_KEY, msg=f"{slug}: audit key {key!r}")

    def test_traceability_is_one_shared_file_or_a_unit_file(self):
        for slug, body in self.bodies.items():
            for token in TRACE_FILE.findall(body):
                if token == "inception/traceability.json":
                    continue
                self.assertRegex(token, TRACE_PATH, msg=f"{slug}: {token!r}")
                self.assertEqual(token, f"construction/<unit>/{slug}/traceability.json", msg=slug)

    def test_every_wait_step_records_the_reply(self):
        for slug, body in self.bodies.items():
            for step in _steps(body):
                if WAIT_WORD.search(step):
                    self.assertIn("human-turn --verbatim-file <intent>/last-reply.md", step,
                                  msg=f"{slug}: wait without verbatim record: {step[:80]!r}")

    def test_no_repo_dot_in_codekb_commands(self):
        for slug, body in self.bodies.items():
            self.assertNotIn("--repo .", body, msg=slug)

    def test_stage_skipped_always_carries_reason(self):
        for slug, body in self.bodies.items():
            for match in SKIPPED_REASON.finditer(body):
                self.assertTrue(body[match.end():].startswith(" reason="),
                                msg=f"{slug}: {match.group(0)} without reason=")

    def test_summary_confirmation_is_recorded_when_declared(self):
        for slug, fm in self.fm.items():
            if fm.get("summary_confirmation") == "required":
                self.assertIn(f"SUMMARY_CONFIRMATION_RECORDED stage={slug}", self.bodies[slug],
                              msg=slug)

    def test_plan_and_verification_questions_offer_other_and_recommended(self):
        for slug in ("units-generation", "delivery-planning"):
            self.assertIn("X) Other", self.bodies[slug], msg=slug)
            self.assertIn("(Recommended)", self.bodies[slug], msg=slug)

    def test_no_stale_codekb_aidlc_note(self):
        self.assertNotIn("Ignore any path under", self.bodies["reverse-engineering"])


MAIN_RULE = (
    "If `inception/units-generation/unit-of-work.md` does not exist, there is one Unit named `main`. "
    "The first per-unit stage that runs for a Unit writes its `## Unit Progress` line, listing every "
    "for_each stage in the scope, each `[ ]` (for example `- main: functional-design=[ ] code-generation=[ ]`). "
    "Later stages only update their own mark."
)
ROLL_UP = (
    "After the last Unit is `[x]` or `[S]` for this stage, mark `- [x] {slug}` in `## Stage Progress` "
    "(or `[S]` if every Unit skipped it) and record `STAGE_COMPLETED stage={slug}`."
)
WAIT_PHRASES = (
    "end your turn",
    "start of your next turn",
    "human-turn --verbatim-file",
    "last-reply.md",
    "skip this if a hook already recorded it",
    "never record a human_turn you did not receive",
)


def _normalized(text: str) -> str:
    """The text with every run of whitespace (including a line break) as one space."""
    return " ".join(text.split())


def _section(body: str, start: str, end: str) -> str:
    return body[_heading_at(body, start):_heading_at(body, end)]


class TestConstructionStageRules(unittest.TestCase):
    """Per-Unit, gate and reviewer rules of the construction stages (task 10).

    Tests named test_doc_guard_* read the wording of a whole file. They catch a deleted
    sentence; they do not show that the stage behaves as written.
    """

    def setUp(self):
        self.bodies = {}
        self.fm = {}
        for (phase, slug), path in _group_files().items():
            if phase != "construction":
                continue
            text = path.read_text(encoding="utf-8")
            self.bodies[slug] = _body(text)
            self.fm[slug] = aidlc.parse_frontmatter(text)

    def test_for_each_unit_on_exactly_the_five_per_unit_stages(self):
        per_unit = {slug for slug, fm in self.fm.items() if fm.get("for_each")}
        self.assertEqual(per_unit, PER_UNIT)
        for slug in PER_UNIT:
            self.assertEqual(self.fm[slug]["for_each"], "unit", msg=slug)

    def _steps_of(self, slug):
        return list(_steps(self.bodies[slug]))

    def test_per_unit_stage_events_carry_unit(self):
        for slug in PER_UNIT:
            for match in STAGE_EVENT.finditer(self.bodies[slug]):
                event, stage, rest = match.groups()
                if rest == "":
                    # The one stage-level event a per-unit stage writes is the Stage Progress roll-up.
                    self.assertEqual((event, stage), ("STAGE_COMPLETED", slug), msg=slug)
                    continue
                self.assertTrue(rest.startswith(" unit="),
                                msg=f"{slug}: {event} stage={stage} has no unit=")

    def test_stage_level_events_carry_no_unit(self):
        for slug in set(self.bodies) - PER_UNIT:
            for match in STAGE_EVENT.finditer(self.bodies[slug]):
                self.assertNotIn("unit=", match.group(3), msg=f"{slug}: {match.group(0)}")

    def test_doc_guard_summary_confirmation_names_the_unit_on_per_unit_stages(self):
        for slug, fm in self.fm.items():
            if fm.get("summary_confirmation") == "required":
                suffix = " unit=<unit>" if slug in PER_UNIT else ""
                self.assertIn(f"SUMMARY_CONFIRMATION_RECORDED stage={slug}{suffix}", self.bodies[slug],
                              msg=slug)

    def test_reviewed_stages_mark_review_before_the_verdict(self):
        for slug, fm in self.fm.items():
            if fm.get("reviewer"):
                steps = [s for s in self._steps_of(slug) if f"REVIEW_REQUESTED stage={slug}" in s]
                self.assertEqual(len(steps), 1, msg=f"{slug}: REVIEW_REQUESTED must sit in one step")
                self.assertIn("`[R]`", steps[0], msg=f"{slug}: [R] is not set in the REVIEW_REQUESTED step")

    def test_doc_guard_question_files_offer_other_recommended_and_an_answer_line(self):
        for slug, body in self.bodies.items():
            if "-questions.md" in body:
                self.assertIn("X) Other", body, msg=slug)
                self.assertIn("(Recommended)", body, msg=slug)
                self.assertIn("[Answer]:", body, msg=slug)

    def test_doc_guard_code_generation_keeps_code_out_of_the_record(self):
        self.assertIn("under `aidlc/`", self.bodies["code-generation"])

    def test_doc_guard_infrastructure_design_never_assumes_a_provider(self):
        self.assertIn("Never assume a cloud provider", self.bodies["infrastructure-design"])

    def test_doc_guard_build_and_test_runs_only_recorded_commands(self):
        body = self.bodies["build-and-test"]
        self.assertIn("not available", body)
        self.assertIn("Never guess a command", body)

    def test_per_unit_stages_carry_the_main_unit_rule(self):
        for slug in PER_UNIT:
            self.assertIn(MAIN_RULE, _normalized(self.bodies[slug]), msg=slug)

    def test_per_unit_stages_roll_up_stage_progress_at_the_gate(self):
        for slug in PER_UNIT:
            gate = [s for s in self._steps_of(slug) if "GATE_PRESENTED" in s]
            self.assertEqual(len(gate), 1, msg=slug)
            self.assertIn(ROLL_UP.format(slug=slug), _normalized(gate[0]), msg=slug)

    def test_per_unit_stages_set_active_stage_on_start(self):
        for slug in PER_UNIT:
            first = self._steps_of(slug)[0]
            self.assertIn(f"`Active stage` to `{slug}`", _normalized(first), msg=slug)

    def test_wait_steps_use_the_full_wording(self):
        for slug, body in self.bodies.items():
            for step in _steps(body):
                if WAIT_WORD.search(step):
                    text = _normalized(step).lower()
                    for phrase in WAIT_PHRASES:
                        self.assertIn(phrase, text, msg=f"{slug}: wait step lacks {phrase!r}: {step[:60]!r}")

    def test_repeated_questions_append_and_never_rewrite(self):
        for slug, body in self.bodies.items():
            self.assertIn("never rewrite an earlier one", _normalized(_section(body, "Steps", "Artifacts")),
                          msg=slug)

    def test_summary_steps_say_what_happens_when_not_confirmed(self):
        for slug, fm in self.fm.items():
            if fm.get("summary_confirmation") == "required":
                steps = [s for s in self._steps_of(slug) if "Summary confirmation" in s]
                self.assertEqual(len(steps), 1, msg=slug)
                self.assertIn("revise and present the summary again", _normalized(steps[0]), msg=slug)

    def test_ci_tool_options_come_from_practices_or_generic_names(self):
        steps = [s for s in self._steps_of("ci-pipeline") if "Options for the CI tool" in s]
        self.assertEqual(len(steps), 1)
        text = _normalized(steps[0])
        self.assertIn("team-practices.md", text)
        self.assertIn("named generically", text)
        self.assertIn("one option carries `(Recommended)`", text)

    def test_functional_spec_names_none_for_a_ui_unit_without_entities(self):
        self.assertIn("`## Entity Diagram` and `## Rules Summary` each contain the line `None — <reason>`",
                      _normalized(self.bodies["functional-design"]))

    def test_code_generation_orders_units_by_the_dependency_sensor(self):
        when = _normalized(_section(self.bodies["code-generation"], "When it runs", "Inputs"))
        self.assertIn("Process the Units in topological order of `inception/units-generation/unit-of-work-dependency.md`, "
                      "after `python3 <skill>/scripts/aidlc.py sensor unit-dag "
                      "inception/units-generation/unit-of-work-dependency.md` reports no findings", when)
        self.assertNotIn("accepts", when)
        self.assertNotIn("give it one line", when)

    def test_code_generation_traces_fr_ids_when_no_stories_rules_or_nfr_design(self):
        step = [s for s in self._steps_of("code-generation") if "`upstream_ids`" in s]
        self.assertEqual(len(step), 1)
        text = _normalized(step[0])
        self.assertIn("every `FR-` ID on this Unit's rows of the story map", text)
        self.assertIn("every `FR-` ID that `requirements.md` defines", text)

    def test_build_and_test_upstream_coverage_lists_unit_of_work_when_it_exists(self):
        sensors = _normalized(_section(self.bodies["build-and-test"], "Sensors", "Learn"))
        self.assertIn("add `inception/units-generation/unit-of-work.md` to `--upstream` when it exists", sensors)
        self.assertIn("when `unit-of-work.md` is listed, every `UNIT-` ID it defines must be cited too", sensors)


class TestStageSet(unittest.TestCase):
    """Cross-stage checks over the whole stage set (task 11)."""

    def setUp(self):
        self.stages = aidlc.load_stages(SKILL_DIR)
        self.slugs = {stage.slug for stage in self.stages}

    def test_total_33(self):
        self.assertEqual(len(self.stages), TOTAL_STAGES)
        self.assertEqual(len(_group_files()), TOTAL_STAGES)

    def test_always_11(self):
        always = {stage.slug for stage in self.stages if stage.execution == "ALWAYS"}
        self.assertEqual(always, ALWAYS)
        self.assertEqual(len(always), 11)

    def test_for_each_5(self):
        per_unit = {stage.slug for stage in self.stages if stage.for_each}
        self.assertEqual(per_unit, PER_UNIT)
        self.assertEqual(len(per_unit), 5)
        for stage in self.stages:
            if stage.for_each:
                self.assertEqual(stage.for_each, "unit", msg=stage.slug)

    def test_requires_stage_names_known_stages(self):
        for stage in self.stages:
            for upstream in stage.requires_stage:
                self.assertIn(upstream, self.slugs, msg=f"{stage.slug} requires {upstream}")

    def test_required_consumes_have_a_producer_in_any_scope(self):
        """Scope-agnostic: a required consume has a producer somewhere in the stage set, whatever the scope."""
        produced = set()
        for stage in self.stages:
            produced.update(stage.produces)
            produced.update(stage.optional_produces)
        for stage in self.stages:
            for entry in stage.consumes:
                if entry.get("required"):
                    self.assertIn(entry["artifact"], produced,
                                  msg=f"{stage.slug} consumes {entry['artifact']} with no producer")


class TestOperationStageRules(unittest.TestCase):
    """Operation stages: the opt-in gate, the secret rule and the action steps (task 11).

    The doc-guard tests read the wording of the stage files. They catch a deleted rule; they do
    not show that an agent follows it.
    """

    ACTION_STEP = re.compile(
        r"^\d+\. (?:\*\*)?(Deploy|Provision|Apply|Migrate|Push|Execute|Run|Roll back|Read|Query|Load)\b"
    )
    CODE_SPAN = re.compile(r"`([^`]*)`")
    OPTION_LABEL = re.compile(r"[A-Z]\) ")
    ACTION_WORD = re.compile(r"\b(deploy|apply|provision|migrate|destroy)\b", re.IGNORECASE)
    OPT_IN_CONDITION = "operation_opt_in: true"
    GUARD = "Only when `operation_opt_in: true` is set"
    # Option A and B are the same in every live stage: the consent is intent-wide and lists every live action.
    OPT_IN_A = (
        "A) Yes, the operation stages may run their live steps for this intent: provision or change environments, "
        "deploy, run migrations and smoke tests, apply monitoring changes, run load tests, and read live monitoring, "
        "billing and drift data (records the operation opt-in)"
    )
    OPT_IN_B = "B) No, documents and configuration only (Recommended)"
    REVOKE = (
        "The person can withdraw consent at any time. Then set it back to `false` in `aidlc-state.md`, "
        "record `DECISION_RECORDED stage={slug} question_kind=operation-opt-in decision=revoke`, "
        "and run no further live step."
    )
    OTHER = (
        "on X, record it with `decision=other`, leave the line at `false`, and ask a follow-up question "
        "(a new `## Question N`). Record the clarified answer the same way as A or B."
    )

    def setUp(self):
        self.bodies = {}
        for (phase, slug), path in _group_files().items():
            if phase == "operation":
                self.bodies[slug] = _body(path.read_text(encoding="utf-8"))

    def test_operation_group_has_the_seven_stages(self):
        self.assertEqual(set(self.bodies), set(OPERATION))

    def test_live_stages_name_the_opt_in_condition(self):
        for slug in OPERATION_LIVE:
            self.assertIn(self.OPT_IN_CONDITION, self.bodies[slug], msg=slug)

    def test_live_stages_offer_the_opt_in_question_with_other_and_recommended(self):
        for slug in OPERATION_LIVE:
            body = self.bodies[slug]
            self.assertIn("## Question N: Operation opt-in", body, msg=slug)
            self.assertIn("X) Other (please specify)", body, msg=slug)
            self.assertIn("(Recommended)", body, msg=slug)
            self.assertIn("question_kind=operation-opt-in", body, msg=slug)

    def test_doc_guard_deploy_steps_carry_the_opt_in_in_the_same_step(self):
        for slug, body in self.bodies.items():
            for step in _steps(body):
                text = _normalized(step)
                # A lettered option (`A) ...`) names an action the person may allow; it is not an action step.
                spans = [span for span in self.CODE_SPAN.findall(text) if not self.OPTION_LABEL.match(span)]
                in_code = any(self.ACTION_WORD.search(span) for span in spans)
                is_action = bool(self.ACTION_STEP.match(text)) or in_code
                if is_action:
                    self.assertIn(self.OPT_IN_CONDITION, text,
                                  msg=f"{slug}: action step without the opt-in: {text[:70]!r}")

    def test_each_live_stage_guards_its_live_steps_by_opening_with_the_condition(self):
        for slug in OPERATION_LIVE:
            guarded = [_normalized(s) for s in _steps(self.bodies[slug]) if self.GUARD in _normalized(s)]
            self.assertGreaterEqual(len(guarded), 1, msg=f"{slug}: no guarded live step")
            for text in guarded:
                after_title = re.sub(r"^\d+\. ", "", text).partition(". ")[2]
                self.assertTrue(after_title.startswith(self.GUARD),
                                msg=f"{slug}: guard is not the opening of the step: {text[:70]!r}")

    def test_opt_in_options_are_intent_wide_in_every_live_stage(self):
        for slug in OPERATION_LIVE:
            text = _normalized(self.bodies[slug])
            self.assertIn(self.OPT_IN_A, text, msg=slug)
            self.assertIn(self.OPT_IN_B, text, msg=slug)

    def test_opt_in_revocation_in_every_live_stage(self):
        for slug in OPERATION_LIVE:
            self.assertIn(self.REVOKE.format(slug=slug), _normalized(self.bodies[slug]), msg=slug)

    def test_opt_in_other_answer_asks_a_follow_up(self):
        for slug in OPERATION_LIVE:
            self.assertIn(self.OTHER, _normalized(self.bodies[slug]), msg=slug)

    def test_opt_in_line_is_set_to_true_only_after_a_yes(self):
        for slug in OPERATION_LIVE:
            text = _normalized(self.bodies[slug])
            self.assertIn("Set the line to `true` only after the person answers A to the opt-in question", text,
                          msg=slug)
            self.assertIn("set the `operation_opt_in` line under `## Current Status` in `aidlc-state.md` to `true`",
                          text, msg=slug)

    def test_opt_in_line_is_seeded_false_and_never_described_as_absent(self):
        for slug in OPERATION_LIVE:
            text = _normalized(self.bodies[slug])
            self.assertIn("Unless the line reads `true`, ask that question", text, msg=slug)
            self.assertIn("While the line reads `false`", text, msg=slug)
            for stale in ("If the line is absent", "leave the line unset", "Without the line,", "is absent and",
                          "add the line `operation_opt_in: true`", "The line is written only after"):
                self.assertNotIn(stale, text, msg=f"{slug}: {stale}")
        for slug, body in self.bodies.items():
            self.assertNotIn("The person sets that line", body, msg=slug)

    def test_no_profile_and_region_wording(self):
        for slug, body in self.bodies.items():
            self.assertNotIn("profile and region", body, msg=slug)
        for slug in ("environment-provisioning", "deployment-execution"):
            self.assertIn("the credentials context and target the pipeline names",
                          _normalized(self.bodies[slug]), msg=slug)

    def test_upstream_sensors_list_every_unit_after_one_flag(self):
        for slug in ("observability-setup", "performance-validation"):
            sensors = _normalized(_section(self.bodies[slug], "Sensors", "Learn"))
            self.assertIn("after a single `--upstream` (the flag keeps only its last occurrence)", sensors, msg=slug)
            self.assertNotIn("one `--upstream` path for each", sensors, msg=slug)
            self.assertNotIn("one pair of `--upstream` paths", sensors, msg=slug)

    def test_deployment_pipeline_asks_for_the_deploy_command_and_uses_the_full_bolt_plan_path(self):
        body = _normalized(self.bodies["deployment-pipeline"])
        self.assertIn("the deploy command or commands the pipeline runs", body)
        self.assertIn("Every command in it is one recorded in `aidlc-state.md`, one in the verification command "
                      "of `inception/delivery-planning/bolt-plan.md`, or one the person gave in the answers.", body)
        self.assertNotIn("`bolt-plan.md`", self.bodies["deployment-pipeline"])

    def test_deployment_pipeline_never_triggers_the_pipeline(self):
        self.assertIn("The agent does not commit, push or trigger the pipeline; Deployment Execution does that "
                      "under the operation opt-in.", _normalized(self.bodies["deployment-pipeline"]))

    def test_deployment_execution_smoke_checks_come_from_the_strategy_or_the_answers(self):
        body = _normalized(self.bodies["deployment-execution"])
        self.assertNotIn("from `smoke-test-results.md`", body)
        self.assertIn("Run the smoke checks that `operation/deployment-pipeline/deployment-strategy.md` names "
                      "or the answers give, and record each result in `operation/deployment-execution/"
                      "smoke-test-results.md`.", body)

    def test_doc_guard_artifacts_never_hold_secrets_or_account_identifiers(self):
        for slug, body in self.bodies.items():
            self.assertIn("secret value", body, msg=slug)
            self.assertIn("account identifier", body, msg=slug)

    def test_doc_guard_nothing_runs_remediation_in_incident_response(self):
        self.assertIn("never runs a remediation", _normalized(self.bodies["incident-response"]).lower())

    def test_doc_guard_feedback_optimization_leaves_phase_close_to_the_conductor(self):
        self.assertIn("conductor", self.bodies["feedback-optimization"])
        self.assertIn("Do not write `verification/phase-check-operation.md`", self.bodies["feedback-optimization"])


if __name__ == "__main__":
    unittest.main()
