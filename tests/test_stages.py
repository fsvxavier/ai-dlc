"""Stage files: frontmatter contract for the initialization and ideation groups.

Later tasks extend this file with the inception, construction and operation
groups and with the cross-stage checks (total count, ALWAYS and for_each sets,
consumes producers).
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
GROUP = {**INITIALIZATION, **IDEATION}
EXPECTED_ORDER = {"initialization": INITIALIZATION, "ideation": IDEATION}
ALWAYS = {
    "workspace-scaffold", "workspace-detection", "state-init",
    "intent-capture", "scope-definition", "approval-handoff",
}
LEAN = set(INITIALIZATION)  # the lean scope takes the three init stages of this group

BLOCK_SCALAR = re.compile(r"^\s*[A-Za-z_][\w-]*\s*:\s*[>|][-+]?\s*$")


def _group_files():
    """Map (phase, slug) -> path for every stage file in the two groups."""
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

    def test_group_has_three_initialization_and_seven_ideation_files(self):
        init = sorted(slug for phase, slug in self.files if phase == "initialization")
        ideation = sorted(slug for phase, slug in self.files if phase == "ideation")
        self.assertEqual(init, sorted(INITIALIZATION))
        self.assertEqual(ideation, sorted(IDEATION))
        self.assertEqual(len(self.files), 10)

    def test_every_file_parses(self):
        self.assertEqual(len(self.parsed), 10)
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
        self.assertEqual([s.slug for s in stages], [*INITIALIZATION, *IDEATION])
        self.assertEqual(
            [s.order for s in stages],
            [tuple(map(int, GROUP[s.slug].split("."))) for s in stages],
        )


if __name__ == "__main__":
    unittest.main()
