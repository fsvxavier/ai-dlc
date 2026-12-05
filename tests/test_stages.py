"""Stage files: frontmatter contract for the initialization, ideation and inception groups.

Later tasks extend this file with the construction and operation groups and
with the cross-stage checks (total count, ALWAYS and for_each sets, consumes
producers).
"""
import re
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skill" / "ai-dlc"
STAGES_DIR = SKILL_DIR / "references" / "stages"

REQUIRED_FIELDS = (
    "slug", "phase", "order", "execution", "condition", "lead_agent",
    "support_agents", "mode", "consumes", "requires_stage",
)
# Fixed list of the 14 roles plus the conductor (persona-less init owner).
KNOWN_AGENTS = {
    "conductor",
    "architect", "architecture-reviewer", "platform-engineer", "compliance",
    "composer", "delivery", "design", "developer", "devsecops", "operations",
    "pipeline-deploy", "product", "product-lead", "quality",
}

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
GROUP = {**INITIALIZATION, **IDEATION, **INCEPTION}
EXPECTED_ORDER = {
    "initialization": INITIALIZATION,
    "ideation": IDEATION,
    "inception": INCEPTION,
}
ALWAYS = {
    "workspace-scaffold", "workspace-detection", "state-init",
    "intent-capture", "scope-definition", "approval-handoff",
    "requirements-analysis", "units-generation", "delivery-planning",
}
# The lean scope takes the three init stages and requirements-analysis of this group.
LEAN = {*INITIALIZATION, "requirements-analysis"}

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

    def test_group_has_three_init_seven_ideation_and_nine_inception_files(self):
        for phase, expected in EXPECTED_ORDER.items():
            found = sorted(slug for group, slug in self.files if group == phase)
            self.assertEqual(found, sorted(expected), msg=phase)
        self.assertEqual(len(self.files), 19)

    def test_every_file_parses(self):
        self.assertEqual(len(self.parsed), 19)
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

    def test_lean_scope_only_on_initialization_stages(self):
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
            [s.slug for s in stages], [*INITIALIZATION, *IDEATION, *INCEPTION],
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
QUESTION_FILE = re.compile(r"[\w./-]*-questions\.md")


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
                self.assertEqual(path, f"{phase}/{slug}-questions.md", msg=slug)
            if phase == "ideation":
                self.assertTrue(paths, msg=f"{slug}: no questions file named")


AUDIT_CALL = re.compile(r"aidlc\.py audit ([A-Z_]+)([^`\n]*)")
TRACE_FILE = re.compile(r"[\w./-]*traceability\.json")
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


class TestInceptionStageRules(unittest.TestCase):
    """Protocol rules the inception stages must follow (task 9 review fixes)."""

    def setUp(self):
        self.bodies = {}
        self.fm = {}
        for key, path in _group_files().items():
            if key[0] != "inception":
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

    def test_traceability_is_one_shared_file(self):
        for slug, body in self.bodies.items():
            for token in TRACE_FILE.findall(body):
                self.assertEqual(token, "inception/traceability.json", msg=slug)

    def test_every_wait_step_records_the_reply(self):
        for slug, body in self.bodies.items():
            for step in _steps(body):
                if WAIT_WORD.search(step):
                    self.assertIn("human-turn --verbatim-stdin", step,
                                  msg=f"{slug}: wait without verbatim record: {step[:80]!r}")

    def test_no_repo_dot_in_codekb_commands(self):
        for slug, body in self.bodies.items():
            self.assertNotIn("--repo .", body, msg=slug)

    def test_stage_skipped_always_carries_reason(self):
        for slug, body in self.bodies.items():
            for match in re.finditer(r"STAGE_SKIPPED stage=[\w-]+", body):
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


if __name__ == "__main__":
    unittest.main()
