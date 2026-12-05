"""Scope files, the scopes index, the keyword matcher and the generated stage table (task 12)."""
import re
import subprocess
import sys
import unittest
from pathlib import Path

from tests._load import load_aidlc
from tests.test_repo import VENDOR_PATTERNS

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
SCOPES_DIR = SKILL_DIR / "references" / "scopes"
SCRIPT = SKILL_DIR / "scripts" / "aidlc.py"

# Pinned in the Global Constraints: stages whose scopes list names each scope.
SCOPE_COUNTS = {
    "enterprise": 33, "feature": 33, "workshop": 26, "mvp": 23, "classic": 18, "infra": 15,
    "refactor": 10, "security-patch": 10, "express": 10, "bugfix": 9, "poc": 8, "lean": 6,
}
SCOPE_FIELDS = (
    "name", "depth", "keywords", "description", "skeleton", "guard_policy", "sensors",
    "learnings", "summary_confirmation", "plan_approval", "collaborators",
)
# Keys that the v2 sources set on only some scopes. An absent key means the default in scopes.md.
OPTIONAL_KEYS = {
    "existing_code": {"bugfix", "lean", "refactor", "security-patch"},
    "review_cap": {"bugfix", "classic", "express", "lean", "poc", "workshop"},
}
LEAN_STAGES = {
    "workspace-scaffold", "workspace-detection", "state-init",
    "requirements-analysis", "code-generation", "build-and-test",
}
# The three gates of lean: plan, code and closing. Initialization stages have no gate.
LEAN_GATES = ("requirements-analysis", "code-generation", "build-and-test")


def _scope_frontmatter() -> dict:
    """Frontmatter of every file in references/scopes/, keyed by file stem."""
    return {
        path.stem: aidlc.parse_frontmatter(path.read_text(encoding="utf-8"))
        for path in sorted(SCOPES_DIR.glob("*.md"))
    }


class TestScopeFiles(unittest.TestCase):
    def setUp(self):
        self.fm = _scope_frontmatter()

    def test_twelve_scope_files_with_the_pinned_names(self):
        self.assertEqual(sorted(self.fm), sorted(SCOPE_COUNTS))
        self.assertEqual(len(self.fm), 12)

    def test_every_scope_has_the_v2_fields_and_no_runner(self):
        for name, fm in self.fm.items():
            for field in SCOPE_FIELDS:
                self.assertIn(field, fm, msg=f"{name}: missing {field}")
            self.assertNotIn("runner", fm, msg=f"{name}: runner must be dropped")
            self.assertEqual(fm["name"], name, msg=name)

    def test_optional_keys_only_where_v2_sets_them(self):
        for key, names in OPTIONAL_KEYS.items():
            present = {name for name, fm in self.fm.items() if key in fm}
            self.assertEqual(present, names, msg=key)

    def test_workshop_test_strategy_is_minimal(self):
        self.assertEqual(self.fm["workshop"]["testStrategy"], "Minimal")

    def test_depth_is_one_of_the_three_levels(self):
        for name, fm in self.fm.items():
            self.assertIn(fm["depth"], ("Minimal", "Standard", "Comprehensive"), msg=name)

    def test_keywords_are_lists_of_strings(self):
        for name, fm in self.fm.items():
            self.assertIsInstance(fm["keywords"], list, msg=name)
            for keyword in fm["keywords"]:
                self.assertIsInstance(keyword, str, msg=name)

    def test_scope_counts(self):
        stages = aidlc.load_stages(SKILL_DIR)
        counts = {scope: 0 for scope in SCOPE_COUNTS}
        for stage in stages:
            for scope in stage.scopes:
                counts[scope] = counts.get(scope, 0) + 1
        self.assertEqual(counts, SCOPE_COUNTS)

    def test_lean_frontmatter(self):
        fm = self.fm["lean"]
        self.assertEqual(fm["depth"], "Minimal")
        self.assertEqual(fm["keywords"], ["typo", "tweak", "one-line", "small change", "quick fix"])
        self.assertEqual(fm["review_cap"], "off")
        self.assertEqual(fm["sensors"], "advisory")
        self.assertEqual(fm["learnings"], "off")
        self.assertEqual(fm["summary_confirmation"], "off")
        self.assertEqual(fm["plan_approval"], "on")
        self.assertEqual(fm["collaborators"], "off")

    def test_lean_has_three_gated_stages(self):
        stages = aidlc.load_stages(SKILL_DIR)
        self.assertEqual({s.slug for s in stages if "lean" in s.scopes}, LEAN_STAGES)
        gated = [
            s.slug for s in stages
            if "lean" in s.scopes and s.phase != "initialization"
        ]
        self.assertEqual(sorted(gated), sorted(LEAN_GATES))
        body = (SCOPES_DIR / "lean.md").read_text(encoding="utf-8")
        for slug in LEAN_GATES:
            self.assertIn(slug, body, msg=f"lean.md must explain the gate at {slug}")
        self.assertRegex(body, r"(?i)escalat", msg="lean.md must state the scope escalation rule")
        self.assertRegex(body, r"(?i)confirm", msg="lean.md must require the person's confirmation")

    def test_scope_bodies_do_not_name_cloud_vendors_or_tools(self):
        compiled = [re.compile(pattern, re.IGNORECASE) for pattern in VENDOR_PATTERNS]
        for path in sorted(SCOPES_DIR.glob("*.md")):
            text = path.read_text(encoding="utf-8")
            for rx in compiled:
                self.assertIsNone(rx.search(text), msg=f"{path.name}: {rx.pattern}")


class TestScopesIndex(unittest.TestCase):
    def setUp(self):
        self.text = (SKILL_DIR / "references" / "scopes.md").read_text(encoding="utf-8")

    def test_index_lists_every_scope_in_the_ceremony_table(self):
        for name in SCOPE_COUNTS:
            self.assertRegex(self.text, rf"(?m)^\|\s*`?{re.escape(name)}`?\s*\|", msg=name)

    def test_index_documents_the_matcher_and_the_ars_command(self):
        self.assertIn("scope-match", self.text)
        self.assertIn("aidlc.py ars", self.text)
        self.assertIn("SCOPE_CHANGED", self.text)


class TestKeywordMatching(unittest.TestCase):
    def test_keyword_matching_word_boundary(self):
        self.assertEqual(aidlc.match_scopes("debugger", SKILL_DIR), [])
        self.assertNotIn("bugfix", aidlc.match_scopes("the fixture runs in debug mode", SKILL_DIR))
        self.assertIn("bugfix", aidlc.match_scopes("fix a bug", SKILL_DIR))
        self.assertIn("lean", aidlc.match_scopes("a quick fix please", SKILL_DIR))

    def test_matching_is_case_insensitive(self):
        self.assertIn("security-patch", aidlc.match_scopes("Patch the CVE today", SKILL_DIR))
        self.assertIn("bugfix", aidlc.match_scopes("FIX THE BUG", SKILL_DIR))

    def test_multi_word_keyword_needs_the_whole_phrase(self):
        self.assertIn("poc", aidlc.match_scopes("a proof of concept for search", SKILL_DIR))
        self.assertNotIn("poc", aidlc.match_scopes("a proof of search", SKILL_DIR))

    def test_result_is_sorted_scope_names(self):
        found = aidlc.match_scopes("fix a bug, a quick fix, one-line change", SKILL_DIR)
        self.assertEqual(found, sorted(found))
        self.assertEqual(sorted(set(found)), found)

    def test_scope_match_cli_prints_one_name_per_line(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "scope-match", "fix a bug", "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("bugfix", proc.stdout.split("\n"))

    def test_scope_match_cli_exits_zero_without_matches(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "scope-match", "nothing relevant here", "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout, "")


class TestNamedScope(unittest.TestCase):
    """A scope the person names explicitly ("Scope: feature.", "use the lean scope") is their choice."""

    def test_scope_colon_name_is_named(self):
        self.assertEqual(aidlc.match_named_scopes("Scope: feature. Add CSV export.", SKILL_DIR), ["feature"])

    def test_label_name_is_named_case_insensitively(self):
        self.assertEqual(aidlc.match_named_scopes("SCOPE: Security-Patch for the login form", SKILL_DIR),
                         ["security-patch"])

    def test_label_without_a_colon_is_not_named(self):
        self.assertEqual(aidlc.match_named_scopes("scope Security-Patch for the login form", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Scope feature creep is a risk.", SKILL_DIR), [])

    def test_label_at_the_start_of_a_later_sentence_or_line_is_named(self):
        self.assertEqual(aidlc.match_named_scopes("Add CSV export. Scope: feature", SKILL_DIR), ["feature"])
        self.assertEqual(aidlc.match_named_scopes("Context first\nScope: lean", SKILL_DIR), ["lean"])

    def test_use_the_name_scope_is_named(self):
        self.assertEqual(aidlc.match_named_scopes("Please use the lean scope for this.", SKILL_DIR), ["lean"])
        self.assertEqual(aidlc.match_named_scopes("use the lean scope", SKILL_DIR), ["lean"])

    def test_negated_use_is_not_named(self):
        self.assertEqual(aidlc.match_named_scopes("Don't use the lean scope for this", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Do not use the lean scope", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("I do not want to use the lean scope", SKILL_DIR), [])

    def test_question_or_alternative_is_not_named(self):
        self.assertEqual(aidlc.match_named_scopes("Scope: lean or feature?", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Scope: feature or lean", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Use the lean scope or feature?", SKILL_DIR), [])

    def test_out_of_scope_and_scope_inside_a_phrase_are_not_named(self):
        self.assertEqual(aidlc.match_named_scopes("out of scope: infra changes are excluded", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Add a scope feature to the OAuth tokens", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Widen the token scope classic users get", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("the feature scope is too big", SKILL_DIR), [])

    def test_two_named_scopes_name_neither(self):
        self.assertEqual(aidlc.match_named_scopes("Scope: feature. Use the lean scope instead.", SKILL_DIR), [])

    def test_unknown_or_partial_names_are_not_named(self):
        self.assertEqual(aidlc.match_named_scopes("Scope: banana", SKILL_DIR), [])
        self.assertEqual(aidlc.match_named_scopes("Scope: featurex", SKILL_DIR), [])

    def test_cli_marks_a_named_scope(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "scope-match", "Scope: feature. Add CSV export.",
             "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.split("\n"), ["feature (named)", ""])

    def test_cli_prints_a_named_scope_once_even_when_keywords_also_match(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "scope-match", "Scope: bugfix. Fix a bug in the export.",
             "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertEqual(proc.stdout.split("\n"), ["bugfix (named)", ""])

    def test_cli_keyword_only_match_is_not_marked(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "scope-match", "fix a bug", "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.stdout.split("\n"), ["bugfix", ""])


class TestStageTable(unittest.TestCase):
    def test_stage_table_up_to_date(self):
        proc = subprocess.run(
            [sys.executable, str(SCRIPT), "table", "--check", "--skill-dir", str(SKILL_DIR)],
            capture_output=True, text=True,
        )
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
