"""Persona, knowledge, memory seed, template and traceability schema files (task 14, parts A and B).

Every test reads the real files. The traceability schema is checked by a small validator kept in this
file: the example document must match what the schema says, not only what the sensor accepts.
"""
import json
import re
import tempfile
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
REFS = SKILL_DIR / "references"
AGENTS_DIR = REFS / "agents"
MEMORY_DIR = REFS / "memory-seeds"
TEMPLATES_DIR = REFS / "templates"
STAGES_DIR = REFS / "stages"
KNOWLEDGE_DIR = REFS / "knowledge"

ROLES = {
    "architect", "architecture-reviewer", "platform-engineer", "compliance", "composer", "delivery",
    "design", "developer", "devsecops", "operations", "pipeline-deploy", "product", "product-lead", "quality",
}
TIER_OF = {
    "architect": "judgment",
    "compliance": "judgment",
    "design": "judgment",
    "developer": "judgment",
    "devsecops": "judgment",
    "platform-engineer": "judgment",
    "product": "judgment",
    "quality": "judgment",
    "delivery": "execution",
    "operations": "execution",
    "pipeline-deploy": "execution",
    "architecture-reviewer": "review",
    "product-lead": "review",
    "composer": "compose",
}
READ_ONLY = {"architecture-reviewer", "product-lead"}
REVIEWERS = READ_ONLY

PERSONA_HEADINGS = ("## Responsibilities", "## Works with", "## Memory", "## Principles")
# Text a persona must never carry: engine calls, tool bindings and the source agent prefix.
FORBIDDEN_IN_PERSONA = (
    r"\{\{", r"aidlc-orchestrate", r"aidlc-state\.ts", r"aidlc-worktree", r"\bengine\b",
    r"-agent\b", r"\borchestrat", r"\bdisallowedTools\b", r"\bmaxTurns\b", r"\bSKILL\.md\b",
)

MEMORY_LAYERS = ("org", "team", "project")
MEMORY_HEADINGS = (
    "Way of Working", "Walking Skeleton", "Testing Posture", "Guard Policy", "Deployment",
    "Code Style", "Forbidden", "Mandated", "Corrections",
)
PHASE_SEEDS = ("ideation", "inception", "construction", "operation")
PRECEDENCE = "most specific non-empty layer wins"

# Keywords the example validator below understands. Any other keyword in the schema fails the test.
SCHEMA_KEYWORDS = {"type", "required", "properties", "items", "additionalProperties", "pattern"}
SCHEMA_ANNOTATIONS = {"$schema", "$id", "title", "description"}
JSON_TYPES = {"object": dict, "array": list, "string": str, "boolean": bool, "integer": int}
TRACE_SCHEMA = TEMPLATES_DIR / "traceability.schema.json"


def _frontmatter_and_body(path: Path):
    text = path.read_text(encoding="utf-8")
    return aidlc.parse_frontmatter(text), text


def _body(text: str) -> str:
    lines = text.replace("\r\n", "\n").split("\n")
    end = lines.index("---", 1)
    return "\n".join(lines[end + 1:])


def _stage_roles():
    """(stage file, role) for every role a stage file names: lead, support and reviewer."""
    for path in sorted(STAGES_DIR.glob("*/*.md")):
        fm = aidlc.parse_frontmatter(path.read_text(encoding="utf-8"))
        names = [fm["lead_agent"], *fm["support_agents"]]
        if fm.get("reviewer"):
            names.append(fm["reviewer"])
        for name in names:
            yield path, name


def _errors(schema, value, where="$"):
    """Errors of value against the keywords the schema uses. Unknown keywords raise AssertionError."""
    for keyword in schema:
        if keyword not in SCHEMA_KEYWORDS and keyword not in SCHEMA_ANNOTATIONS:
            raise AssertionError(f"schema keyword not supported by this test: {keyword}")
    errors = []
    expected = schema.get("type")
    if expected is not None:
        python_type = JSON_TYPES[expected]
        ok = isinstance(value, python_type) and not (expected == "integer" and isinstance(value, bool))
        if not ok:
            return [f"{where}: expected {expected}"]
    if isinstance(value, dict):
        for key in schema.get("required", []):
            if key not in value:
                errors.append(f"{where}: missing {key}")
        properties = schema.get("properties", {})
        for key, item in value.items():
            if key in properties:
                errors += _errors(properties[key], item, f"{where}.{key}")
            elif schema.get("additionalProperties") is False:
                errors.append(f"{where}: unexpected {key}")
    if isinstance(value, list) and "items" in schema:
        for index, item in enumerate(value):
            errors += _errors(schema["items"], item, f"{where}[{index}]")
    if isinstance(value, str) and "pattern" in schema:
        if not re.search(schema["pattern"], value):
            errors.append(f"{where}: {value!r} does not match {schema['pattern']}")
    return errors


def _keywords(node) -> set:
    """Every schema keyword used at any depth (property names are data, not keywords)."""
    found = set()
    if isinstance(node, dict):
        for key, value in node.items():
            found.add(key)
            if key == "properties":
                for child in value.values():
                    found |= _keywords(child)
            elif key == "items":
                found |= _keywords(value)
    return found


def _example_traceability():
    return {
        "requirements": [
            {"id": "FR-001", "stories": ["US-001"], "units": ["UNIT-001"]},
            {"id": "NFR-001", "units": ["UNIT-001"]},
        ],
        "stories": [{"id": "US-001", "units": ["UNIT-001"]}],
        "units": [{"id": "UNIT-001"}],
    }


class TestPersonaFiles(unittest.TestCase):
    def setUp(self):
        self.personas = {}
        self.texts = {}
        for path in sorted(AGENTS_DIR.glob("*.md")):
            self.personas[path.stem], self.texts[path.stem] = _frontmatter_and_body(path)

    def test_fourteen_personas_exactly(self):
        self.assertEqual(set(self.personas), ROLES)
        self.assertEqual(len(self.personas), 14)

    def test_frontmatter_fields(self):
        for role, fm in self.personas.items():
            self.assertEqual(fm.get("name"), role, msg=role)
            self.assertIsInstance(fm.get("role"), str, msg=role)
            self.assertTrue(fm["role"].strip(), msg=role)
            self.assertIs(fm.get("can_spawn"), False, msg=role)
            self.assertIsInstance(fm.get("read_only"), bool, msg=role)

    def test_tier_is_pinned_per_role(self):
        for role, fm in self.personas.items():
            self.assertEqual(fm["tier"], TIER_OF[role], msg=role)
        self.assertEqual(set(TIER_OF), ROLES)

    def test_read_only_only_for_the_two_reviewers(self):
        read_only = {role for role, fm in self.personas.items() if fm["read_only"] is True}
        self.assertEqual(read_only, READ_ONLY)

    def test_bodies_carry_no_engine_call_or_tool_binding(self):
        for role, text in self.texts.items():
            body = _body(text)
            for pattern in FORBIDDEN_IN_PERSONA:
                self.assertIsNone(re.search(pattern, body), msg=f"{role}: {pattern}")

    def test_every_heading_follows_a_blank_line(self):
        for role, text in self.texts.items():
            lines = text.replace("\r\n", "\n").split("\n")
            for index, line in enumerate(lines[1:], start=1):
                if line.startswith("## "):
                    self.assertEqual(lines[index - 1].strip(), "", msg=f"{role}: no blank line before {line!r}")

    def test_bodies_have_the_common_sections(self):
        for role, text in self.texts.items():
            body = _body(text)
            for heading in PERSONA_HEADINGS:
                self.assertIn(heading, body, msg=f"{role}: missing {heading}")

    def test_reviewers_write_the_identity_line_and_the_verdict_contract(self):
        for role in REVIEWERS:
            body = _body(self.texts[role])
            self.assertIn("## Output contract", body, msg=role)
            self.assertIn(f"**Reviewer:** {role}", body, msg=role)
            self.assertIn("READY", body, msg=role)
            self.assertIn("NOT-READY", body, msg=role)
            self.assertIn("R-01", body, msg=role)

    def test_reviewers_never_edit_the_artifact_they_review(self):
        for role in REVIEWERS:
            sections = [s for s in _sections(_body(self.texts[role])) if s.heading == "Boundaries"]
            self.assertEqual(len(sections), 1, msg=role)
            text = _normalized("\n".join(sections[0].body))
            self.assertIn("Never write to the artifact under review", text, msg=role)
            self.assertIn("Write exactly one review file", text, msg=role)

    def test_composer_carries_the_ars_rubric_and_both_sides_of_the_decision(self):
        body = _body(self.texts["composer"])
        for token in ("IAE", "CSU", "VE", "UA", "aidlc.py ars", "scope-match"):
            self.assertIn(token, body, msg=token)
        self.assertRegex(body, r"(?i)justify inclusion and exclusion")
        self.assertRegex(body, r"(?i)never write .*scope")

    def test_every_role_a_stage_names_has_a_persona(self):
        known = ROLES | {"conductor"}
        for path, name in _stage_roles():
            self.assertIn(name, known, msg=f"{path.name}: unknown role {name!r}")
            if name != "conductor":
                self.assertTrue((AGENTS_DIR / f"{name}.md").is_file(), msg=f"{path.name}: {name}")

    def test_stage_reviewers_are_read_only_roles(self):
        for path in sorted(STAGES_DIR.glob("*/*.md")):
            fm = aidlc.parse_frontmatter(path.read_text(encoding="utf-8"))
            if fm.get("reviewer"):
                self.assertIn(fm["reviewer"], READ_ONLY, msg=path.name)


class TestMemorySeeds(unittest.TestCase):
    def setUp(self):
        self.layers = {name: (MEMORY_DIR / f"{name}.md").read_text(encoding="utf-8") for name in MEMORY_LAYERS}

    def test_layer_files_and_phase_seeds_exist(self):
        for name in MEMORY_LAYERS:
            self.assertTrue((MEMORY_DIR / f"{name}.md").is_file(), msg=name)
        found = sorted(path.stem for path in (MEMORY_DIR / "phases").glob("*.md"))
        self.assertEqual(found, sorted(PHASE_SEEDS))

    def test_every_layer_has_the_practice_and_rule_headings(self):
        for name, text in self.layers.items():
            for heading in MEMORY_HEADINGS:
                self.assertRegex(text, rf"(?m)^## {re.escape(heading)}[ \t]*$", msg=f"{name}: {heading}")

    def test_every_layer_states_the_precedence_rule(self):
        for name, text in self.layers.items():
            prose = _normalized(re.sub(r"(?m)^> ?", "", text))  # the quote markers of the header are not prose
            self.assertIn(PRECEDENCE, prose, msg=name)
            self.assertIn("Mandated and Forbidden rules of org always apply", prose, msg=name)

    def test_team_and_project_sections_are_empty_templates(self):
        for name in ("team", "project"):
            for section in _sections(self.layers[name]):
                for line in section.body:
                    self.assertTrue(line.strip() == "" or line.lstrip().startswith("<!--"),
                                    msg=f"{name} {section.heading}: affirmed content in a seed: {line!r}")

    def test_org_seed_carries_the_five_practice_defaults(self):
        org = {section.heading: section.body for section in _sections(self.layers["org"])}
        for heading in ("Way of Working", "Walking Skeleton", "Testing Posture", "Deployment", "Code Style"):
            self.assertTrue(any(line.strip() and not line.lstrip().startswith("<!--")
                                for line in org[heading]), msg=heading)

    def test_phase_seeds_have_rules_and_a_corrections_heading(self):
        for phase in PHASE_SEEDS:
            text = (MEMORY_DIR / "phases" / f"{phase}.md").read_text(encoding="utf-8")
            self.assertRegex(text, r"(?m)^## Corrections[ \t]*$", msg=phase)
            self.assertGreaterEqual(len(re.findall(r"(?m)^- ", text)), 3, msg=phase)


class TestMemoryWiring(unittest.TestCase):
    """The layer order, the seed copy at scaffold and the guard modes are the same in every file (task 14 I7, Minors)."""

    ORDER = "org, team, project, phase"

    def test_the_precedence_order_is_stated_the_same_way_everywhere(self):
        paths = [MEMORY_DIR / "org.md", MEMORY_DIR / "team.md", MEMORY_DIR / "project.md",
                 *sorted((MEMORY_DIR / "phases").glob("*.md")),
                 KNOWLEDGE_DIR / "shared" / "rules-reading.md", REFS / "conductor.md"]
        for path in paths:
            prose = _normalized(re.sub(r"(?m)^> ?", "", path.read_text(encoding="utf-8")))
            self.assertIn(self.ORDER, prose, msg=path.name)

    def test_the_org_floor_is_written_in_the_reader_and_the_seeds(self):
        for path in (MEMORY_DIR / "org.md", KNOWLEDGE_DIR / "shared" / "rules-reading.md", REFS / "conductor.md"):
            prose = _normalized(re.sub(r"(?m)^> ?", "", path.read_text(encoding="utf-8")))
            self.assertIn("Mandated and Forbidden rules of", prose, msg=path.name)

    def test_only_strict_and_off_are_guard_modes_in_the_seeds(self):
        for path in [*MEMORY_DIR.glob("*.md"), *MEMORY_DIR.glob("phases/*.md")]:
            self.assertNotIn("relaxed", path.read_text(encoding="utf-8"), msg=path.name)

    def test_org_seed_has_no_bolt_worktree_rule(self):
        self.assertNotIn("Bolt", (MEMORY_DIR / "org.md").read_text(encoding="utf-8"))

    def test_no_vendor_branded_branching_name_in_the_skill(self):
        for path in sorted(SKILL_DIR.rglob("*.md")):
            self.assertNotIn("GitHub", path.read_text(encoding="utf-8"), msg=str(path.relative_to(ROOT)))

    def test_scaffold_seeds_the_layers_without_overwriting_and_leaves_phases_in_the_skill(self):
        text = _normalized((STAGES_DIR / "initialization" / "workspace-scaffold.md").read_text(encoding="utf-8"))
        self.assertIn("Copy each file only when its target is absent, and never overwrite an existing file", text)
        self.assertIn("Copy `references/memory-seeds/org.md`, `team.md` and `project.md`", text)
        self.assertIn("are not copied", text)

    def test_conductor_records_the_scope_decision_under_the_conductor_stage(self):
        self.assertIn("DECISION_RECORDED stage=conductor question_kind=scope",
                      _normalized((REFS / "conductor.md").read_text(encoding="utf-8")))


class TestTemplates(unittest.TestCase):
    NAMES = ("questions", "review", "contribution", "subagent-summary", "phase-check")

    def setUp(self):
        self.text = {name: (TEMPLATES_DIR / f"{name}.md").read_text(encoding="utf-8") for name in self.NAMES}

    def test_templates_exist(self):
        for name in self.NAMES:
            self.assertTrue((TEMPLATES_DIR / f"{name}.md").is_file(), msg=name)

    def test_questions_template_follows_the_questions_protocol(self):
        text = self.text["questions"]
        self.assertIn("## Question 1", text)
        self.assertIn("X) Other (please specify)", text)
        self.assertIn("(Recommended)", text)
        self.assertIn("[Answer]:", text)
        protocol = (REFS / "protocol" / "questions.md").read_text(encoding="utf-8")
        self.assertIn("X) Other (please specify)", protocol)

    def test_identity_line_is_the_first_line_of_each_file(self):
        self.assertTrue(self.text["review"].startswith("**Reviewer:** "))
        self.assertTrue(self.text["contribution"].startswith("**Collaborator:** "))

    def test_no_h1_heading_in_the_review_or_contribution_template(self):
        for name in ("review", "contribution"):
            self.assertNotRegex(self.text[name], r"(?m)^# ", msg=name)

    def test_guidance_comments_come_after_the_identity_line(self):
        for name in ("review", "contribution"):
            lines = self.text[name].split("\n")
            comment_at = next(i for i, line in enumerate(lines) if line.lstrip().startswith("<!--"))
            self.assertGreater(comment_at, 0, msg=name)
            self.assertTrue(lines[0].startswith("**"), msg=name)

    def test_review_template_follows_the_reviewer_protocol(self):
        text = self.text["review"]
        for line in ("**Reviewer:**", "**Iteration:**", "**Verdict:** ", "## Findings", "## Dispositions"):
            self.assertIn(line, text)
        self.assertIn("READY", text)
        self.assertIn("NOT-READY", text)
        table = "| ID | Severity | Finding | Evidence |"
        self.assertIn(table, text)
        protocol = (REFS / "protocol" / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn(table, protocol)
        self.assertIn("**Verdict:** READY", protocol)

    def test_contribution_template_follows_the_collaborators_protocol(self):
        text = self.text["contribution"]
        for token in ("**Collaborator:** ", "## Contribution", "## Positions", "AGREE:", "OBJECT:"):
            self.assertIn(token, text)
        protocol = (REFS / "protocol" / "collaborators.md").read_text(encoding="utf-8")
        self.assertIn("## Positions", protocol)
        self.assertIn("**Collaborator:** developer", protocol)

    def test_subagent_summary_template_follows_the_ensemble_protocol(self):
        text = self.text["subagent-summary"]
        for heading in ("## Subagent Summary:", "### Produced", "### Key Decisions",
                        "### Issues / Concerns", "### Next Steps"):
            self.assertIn(heading, text)
        protocol = (REFS / "protocol" / "ensemble.md").read_text(encoding="utf-8")
        for heading in ("### Produced", "### Key Decisions", "### Issues / Concerns", "### Next Steps"):
            self.assertIn(heading, protocol)

    def test_phase_check_template_follows_the_governance_protocol(self):
        text = self.text["phase-check"]
        self.assertIn("## Checks", text)
        self.assertIn("## Traceability", text)
        self.assertIn("## Verdict", text)
        self.assertIn("pass", text)
        self.assertIn("stop", text)
        self.assertIn("Evidence:", text)
        protocol = (REFS / "protocol" / "governance.md").read_text(encoding="utf-8")
        self.assertIn("## Checks", protocol)
        self.assertIn("## Traceability", protocol)
        self.assertIn("## Verdict", protocol)

    def test_state_template_declares_the_operation_opt_in_off(self):
        text = (TEMPLATES_DIR / "aidlc-state.md").read_text(encoding="utf-8")
        match = re.search(r"(?ms)^## Current Status\n(.*?)(?=^## |\Z)", text)
        self.assertIsNotNone(match)
        self.assertIn("- operation_opt_in: false", match.group(1).split("\n"))


class TestTraceabilitySchema(unittest.TestCase):
    def setUp(self):
        self.schema = json.loads(TRACE_SCHEMA.read_text(encoding="utf-8"))

    def test_schema_is_a_json_object_describing_an_object(self):
        self.assertIsInstance(self.schema, dict)
        self.assertEqual(self.schema.get("type"), "object")
        self.assertIn("$schema", self.schema)

    def test_schema_uses_only_keywords_the_validator_knows(self):
        self.assertLessEqual(_keywords(self.schema) - SCHEMA_ANNOTATIONS, SCHEMA_KEYWORDS)

    def test_example_matches_the_schema_and_passes_the_sensor(self):
        example = _example_traceability()
        self.assertEqual(_errors(self.schema, example), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "traceability.json"
            path.write_text(json.dumps(example), encoding="utf-8")
            self.assertEqual(aidlc.sensor_traceability(path), [])

    def test_requirements_is_the_only_required_top_level_key(self):
        self.assertEqual(self.schema.get("required"), ["requirements"])

    def test_a_missing_requirements_key_fails_the_schema(self):
        example = _example_traceability()
        del example["requirements"]
        self.assertTrue(_errors(self.schema, example))

    def test_stories_and_units_may_be_absent_until_later_stages_write_them(self):
        self.assertEqual(_errors(self.schema, {"requirements": [{"id": "FR-001", "stories": [], "units": []}]}), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "traceability.json"
            path.write_text(json.dumps({"requirements": [{"id": "FR-001", "stories": [], "units": []}]}),
                            encoding="utf-8")
            self.assertEqual(aidlc.sensor_traceability(path), ["GAP:FR-001"])

    def test_an_unknown_top_level_key_fails_the_schema(self):
        example = _example_traceability()
        example["notes"] = []
        self.assertTrue(_errors(self.schema, example))

    def test_the_json_block_in_requirements_analysis_matches_the_schema(self):
        stage = (STAGES_DIR / "inception" / "requirements-analysis.md").read_text(encoding="utf-8")
        marker = stage.index("Write the shared traceability file")
        match = re.search(r"^[ \t]*```json\n(.*?)\n[ \t]*```", stage[marker:], flags=re.DOTALL | re.MULTILINE)
        self.assertIsNotNone(match, "no JSON block after the traceability instruction")
        block = json.loads(match.group(1))
        self.assertEqual(_errors(self.schema, block), [])
        self.assertEqual([r["id"] for r in block["requirements"]], ["FR-001", "NFR-001"])

    def test_a_malformed_story_id_fails_the_schema(self):
        example = _example_traceability()
        example["stories"][0]["id"] = "story-1"
        self.assertTrue(_errors(self.schema, example))

    def test_an_uncovered_requirement_is_well_formed_and_a_sensor_gap(self):
        example = _example_traceability()
        example["requirements"].append({"id": "FR-002", "stories": [], "units": []})
        self.assertEqual(_errors(self.schema, example), [])
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "traceability.json"
            path.write_text(json.dumps(example), encoding="utf-8")
            self.assertEqual(aidlc.sensor_traceability(path), ["GAP:FR-002"])


class TestRoleKnowledge(unittest.TestCase):
    @staticmethod
    def _listed(role):
        """File names in the persona's Knowledge section (one backticked bullet per file)."""
        text = (AGENTS_DIR / f"{role}.md").read_text(encoding="utf-8")
        sections = [section for section in _sections(_body(text)) if section.heading == "Knowledge"]
        if len(sections) != 1:
            raise AssertionError(f"{role}: expected one Knowledge section, found {len(sections)}")
        return re.findall(r"^- `([^`]+\.md)`$", "\n".join(sections[0].body), flags=re.MULTILINE)

    def test_each_role_has_a_non_empty_knowledge_folder(self):
        for role in sorted(ROLES):
            folder = KNOWLEDGE_DIR / role
            self.assertTrue(folder.is_dir(), msg=role)
            files = sorted(folder.glob("*.md"))
            self.assertTrue(files, msg=role)
            for path in files:
                self.assertTrue(path.read_text(encoding="utf-8").strip(), msg=str(path))

    def test_every_file_the_persona_lists_exists(self):
        for role in sorted(ROLES):
            listed = self._listed(role)
            self.assertTrue(listed, msg=role)
            for name in listed:
                self.assertTrue((KNOWLEDGE_DIR / role / name).is_file(), msg=f"{role}: {name}")

    def test_every_knowledge_file_is_listed_by_its_persona(self):
        for role in sorted(ROLES):
            on_disk = {path.name for path in (KNOWLEDGE_DIR / role).glob("*.md")}
            self.assertEqual(set(self._listed(role)), on_disk, msg=role)

    def test_knowledge_carries_no_engine_call_or_template_token(self):
        for path in sorted(KNOWLEDGE_DIR.rglob("*.md")):
            text = path.read_text(encoding="utf-8")
            for pattern in (r"\{\{", r"\bengine (?:workspace|worktree|config|audit|state|run|status)\b", r"\borchestrat", r"aidlc-worktree", r"aidlc-state\.ts"):
                self.assertIsNone(re.search(pattern, text), msg=f"{path.name}: {pattern}")

    def test_platform_knowledge_is_vendor_neutral(self):
        """No vendor framework structure, construct hierarchy, API snippet or billing-vendor term (task 14 I4)."""
        forbidden = [
            (r"(?i)\bpillars?\b", "framework pillars"),
            (r"(?i)game days?", "branded drill term"),
            (r"(?i)\bconstructs?\b", "construct layer"),
            (r"(?i)synthes", "synthesis step"),
            (r"\bCDK\b|\.addPermission\(|\.grant[A-Z]\w+\(", "API snippet"),
            (r"(?i)\bTTL\b", "TTL wording"),
            (r"(?i)hot partition", "hot partition wording"),
            (r"(?i)savings plan|instance-specific commitment|billing console", "vendor pricing term"),
            (r"(?i)memory times duration", "function cost formula"),
        ]
        platform = sorted((KNOWLEDGE_DIR / "platform-engineer").glob("*.md"))
        self.assertTrue(platform)
        for path in platform:
            text = path.read_text(encoding="utf-8")
            for pattern, label in forbidden:
                self.assertIsNone(re.search(pattern, text), msg=f"{path.name}: {label}")
        definitions = (KNOWLEDGE_DIR / "platform-engineer" / "infrastructure-definitions.md").read_text(encoding="utf-8")
        self.assertIsNone(re.search(r"(?i)\bstacks?\b", definitions), msg="stack unit in infrastructure-definitions.md")

    def test_no_synthesis_step_in_build_or_compliance_knowledge(self):
        for name in ("pipeline-deploy/cicd-patterns.md", "compliance/regulatory-frameworks.md"):
            self.assertIsNone(re.search(r"(?i)synthes", (KNOWLEDGE_DIR / name).read_text(encoding="utf-8")), msg=name)

    def test_links_between_knowledge_files_resolve(self):
        link = re.compile(r"\]\((\.\.?/[^)#\s]+\.md)(?:#[^)]*)?\)|`(\.\.?/[^`\s#]+\.md)(?:#[^`]*)?`")
        for path in sorted(KNOWLEDGE_DIR.rglob("*.md")):
            for match in link.finditer(path.read_text(encoding="utf-8")):
                target = (path.parent / (match.group(1) or match.group(2))).resolve()
                self.assertTrue(target.is_file(), msg=f"{path.relative_to(KNOWLEDGE_DIR)} -> {match.group(0)}")


def _normalized(text: str) -> str:
    return " ".join(text.split())


class _Section:
    def __init__(self, heading, body):
        self.heading = heading
        self.body = body


def _sections(text: str):
    """Level-2 sections of a memory layer, with the lines under each heading."""
    found = []
    current = None
    for line in text.split("\n"):
        if line.startswith("## "):
            current = _Section(line[3:].strip(), [])
            found.append(current)
        elif current is not None:
            current.body.append(line)
    return found


if __name__ == "__main__":
    unittest.main()
