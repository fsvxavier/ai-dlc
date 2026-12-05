"""Task 16: the entry point skill/ai-dlc/SKILL.md.

Checks the real file: frontmatter, size, relative links, reachability of every file under
references/, the aidlc.py commands and flags it names, tool-neutral syntax, the loop and gate
rules it must state, and the RED-baseline quotes it must carry verbatim.
"""
import re
import unittest
from collections import deque
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "skill" / "ai-dlc"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
RED_BASELINE = ROOT / "evals" / "results" / "red-baseline.md"

MAX_LINES = 500
MAX_DESCRIPTION = 1024

# Tool-exclusive syntax and tool names that another harness would not understand.
TOOL_SPECIFIC = [
    "$ARGUMENTS",
    "{{",
    "}}",
    "!`",
    "allowed-tools",
    "context: fork",
    "AskUserQuestion",
    "TodoWrite",
    "TaskCreate",
]

MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
PATH_TOKEN = re.compile(r"(?<![\w/.-])((?:references|scripts)/[A-Za-z0-9_./-]*)")
FRONT_KEY = re.compile(r"^([A-Za-z_-]+)\s*:\s*(.*)$")
COMMAND = re.compile(r"aidlc\.py\s+([a-z][a-z-]*)")
FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")
EVENT_ARG = re.compile(r"aidlc\.py\s+audit\s+([A-Z][A-Z_]*)")


def skill_text() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


def reference_files() -> set:
    return {p.relative_to(SKILL_DIR).as_posix() for p in REFERENCES.rglob("*") if p.is_file()}


def expand(token: str) -> set:
    """Files a path token names: one file, or every file under a folder cited with a trailing slash."""
    if token.endswith("/"):
        folder = SKILL_DIR / token
        return {p.relative_to(SKILL_DIR).as_posix() for p in folder.rglob("*") if p.is_file()}
    return {token}


class SkillMdTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SKILL_MD.is_file(), "skill/ai-dlc/SKILL.md must exist")
        self.text = skill_text()
        self.lines = self.text.splitlines()

    def frontmatter(self):
        self.assertEqual(self.lines[0], "---", "SKILL.md must open with a frontmatter block")
        end = self.lines.index("---", 1)
        fields = {}
        for line in self.lines[1:end]:
            match = FRONT_KEY.match(line)
            if match:
                fields[match.group(1)] = match.group(2).strip().strip('"').strip("'")
        return fields

    def test_size_within_limit(self):
        self.assertLessEqual(len(self.lines), MAX_LINES)

    def test_frontmatter_has_only_name_and_description(self):
        self.assertEqual(set(self.frontmatter()), {"name", "description"})

    def test_name_is_ai_dlc(self):
        self.assertEqual(self.frontmatter()["name"], "ai-dlc")

    def test_description_rules(self):
        description = self.frontmatter()["description"]
        self.assertLessEqual(len(description), MAX_DESCRIPTION)
        self.assertTrue(description.startswith("Use when"), description)

    def test_relative_links_resolve(self):
        for target in MD_LINK.findall(self.text):
            if target.startswith(("http://", "https://", "mailto:", "#")):
                continue
            path = target.split("#", 1)[0]
            self.assertTrue((SKILL_DIR / path).exists(), f"broken link in SKILL.md: {target}")

    def test_cited_paths_resolve(self):
        for token in PATH_TOKEN.findall(self.text):
            if token.endswith("/"):
                self.assertTrue((SKILL_DIR / token).is_dir(), f"missing folder cited: {token}")
            else:
                self.assertTrue((SKILL_DIR / token).is_file(), f"missing file cited: {token}")

    def test_every_reference_file_is_reachable_from_skill_md(self):
        """BFS from SKILL.md over cited paths and relative links, through index files too."""
        seen = {"SKILL.md"}
        queue = deque(["SKILL.md"])
        while queue:
            current = queue.popleft()
            body = (SKILL_DIR / current).read_text(encoding="utf-8")
            targets = set()
            for link in MD_LINK.findall(body):
                if link.startswith(("http://", "https://", "mailto:", "#")):
                    continue
                resolved = (SKILL_DIR / current).parent / link.split("#", 1)[0]
                if resolved.exists():
                    targets.add(resolved.resolve().relative_to(SKILL_DIR.resolve()).as_posix())
            targets.update(PATH_TOKEN.findall(body))
            for token in targets:
                for path in expand(token):
                    if path not in seen and (SKILL_DIR / path).is_file():
                        seen.add(path)
                        if path.endswith(".md"):
                            queue.append(path)
        missing = sorted(p for p in reference_files() if p not in seen)
        self.assertEqual(missing, [], "references not reachable from SKILL.md")

    def test_no_tool_specific_syntax(self):
        for token in TOOL_SPECIFIC:
            self.assertNotIn(token, self.text, f"tool-specific token in SKILL.md: {token}")

    def test_script_commands_are_real_subcommands(self):
        parser = aidlc.build_parser()
        choices = next(a for a in parser._actions if a.choices and hasattr(a, "_name_parser_map")).choices
        for name in COMMAND.findall(self.text):
            self.assertIn(name, choices, f"SKILL.md names an unknown aidlc.py command: {name}")

    def test_script_commands_use_the_skill_path(self):
        self.assertGreater(self.text.count("aidlc.py"), 0)
        for line in self.text.splitlines():
            if "aidlc.py" in line:
                self.assertIn("<skill>/scripts/aidlc.py", line, line)

    def test_script_flags_exist_on_their_command(self):
        parser = aidlc.build_parser()
        sub_map = next(a for a in parser._actions if hasattr(a, "_name_parser_map"))._name_parser_map

        def flags_of(p):
            found = set(p._option_string_actions)
            for action in p._actions:
                if hasattr(action, "_name_parser_map"):
                    for child in action._name_parser_map.values():
                        found |= flags_of(child)
            return found

        for line in self.text.splitlines():
            for match in COMMAND.finditer(line):
                name = match.group(1)
                segment = line[match.end():].split("aidlc.py")[0]
                for flag in FLAG.findall(segment):
                    self.assertIn(flag, flags_of(sub_map[name]), f"{flag} is not a flag of {name}: {line}")

    def test_audit_events_are_script_events(self):
        for event in EVENT_ARG.findall(self.text):
            self.assertIn(event, aidlc.EVENTS, f"SKILL.md names an unknown audit event: {event}")

    def test_states_the_loop_and_gate_rules(self):
        for phrase in [
            "aidlc.py next",
            "HARD STOP",
            "human-turn --verbatim-stdin",
            "GATE_APPROVED",
            "validate-state",
            "scope-match",
            "Approve and continue",
            "Request changes",
            "Load when",
            "phase-check",
        ]:
            self.assertIn(phrase, self.text)

    def test_protocol_tokens_stay_english(self):
        self.assertIn("Looks correct", self.text)
        self.assertIn("[Answer]:", self.text)

    def test_red_baseline_quotes_appear_verbatim(self):
        baseline = RED_BASELINE.read_text(encoding="utf-8")
        section = baseline.split("## Failure patterns", 1)[1].split("## No failure to fix", 1)[0]
        quotes = [line[2:].strip().strip('"').replace('\\"', '"') for line in section.splitlines() if line.startswith("> ")]
        self.assertEqual(len(quotes), 11, "red baseline must hold one quote per failure pattern")
        for quote in quotes:
            self.assertIn(quote, self.text, f"RED quote missing from SKILL.md: {quote}")


if __name__ == "__main__":
    unittest.main()
