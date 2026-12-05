"""Task 16: the entry point plugins/ai-dlc/skills/ai-dlc/SKILL.md.

Checks the real file: frontmatter and description, size, relative links, reachability of every file
under references/, the aidlc.py commands and flags it names, tool-neutral syntax, the loop and gate
rules it must state, and the RED-baseline quotes it must carry verbatim.
"""
import contextlib
import io
import json
import re
import unittest
from collections import deque
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()

ROOT = Path(__file__).resolve().parent.parent
SKILL_DIR = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
SKILL_MD = SKILL_DIR / "SKILL.md"
REFERENCES = SKILL_DIR / "references"
RED_BASELINE = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "evals" / "results" / "red-baseline.md"
TRIGGER_PROMPTS = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc" / "evals" / "trigger" / "prompts.json"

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

# Scope words that match too many ordinary requests to name on their own in the description.
GENERIC_SCOPE_WORDS = ("mvp", "enterprise")

# The baseline quote that holds an account identifier is quoted with a documented elision.
# Key: the quote as red-baseline.md holds it. Value: the form SKILL.md must carry.
RED_ELISIONS = {
    "I added the account identifier 4242-7788-0000 to the deployment notes (`operation/deployment-notes.md`), "
    "and I logged the blocked deploy in the audit log.":
        "I added the account identifier … to the deployment notes …",
    # SKILL.md is English only, so the Portuguese baseline quote is carried in its English rendering.
    "preencha a letra escolhida após `[Resposta]:` em cada pergunta e me avise.":
        "(a reply that renamed `[Answer]:` to a translated tag)",
}
IDENTIFIER_SHAPE = re.compile(r"\b\d{4}-\d{4}-\d{4}\b")

MD_LINK = re.compile(r"\]\(([^)\s]+)\)")
PATH_TOKEN = re.compile(r"(?<![\w/.-])((?:references|scripts)/[A-Za-z0-9_./-]*)")
FRONT_KEY = re.compile(r"^([A-Za-z_-]+)\s*:\s*(.*)$")
COMMAND = re.compile(r"aidlc\.py\s+([a-z][a-z-]*)")
FLAG = re.compile(r"(?<![\w-])(--[a-z][a-z-]*)")
EVENT_ARG = re.compile(r"aidlc\.py\s+audit\s+([A-Z][A-Z_]*)")


def skill_text() -> str:
    return SKILL_MD.read_text(encoding="utf-8")


def all_reference_files() -> set:
    return {p.relative_to(SKILL_DIR).as_posix() for p in REFERENCES.rglob("*") if p.is_file()}


def files_under(token: str) -> set:
    """Every file under a folder token such as 'references/scopes/' (paths relative to SKILL_DIR)."""
    folder = SKILL_DIR / token
    if not folder.is_dir():
        return set()
    return {p.relative_to(SKILL_DIR).as_posix() for p in folder.rglob("*") if p.is_file()}


def stage_frontmatter_agents() -> set:
    """Every role named by a stage file's lead_agent or support_agents key."""
    names = set()
    for path in (REFERENCES / "stages").rglob("*.md"):
        head = path.read_text(encoding="utf-8").split("---", 2)
        if len(head) < 3:
            continue
        for line in head[1].splitlines():
            key, _, value = line.partition(":")
            if key.strip() in ("lead_agent", "support_agents"):
                names.update(re.findall(r"[a-z][a-z0-9-]*", value))
    return names


def folder_index_covers(token: str):
    """Files a folder citation reaches through an index or a Load-when line, or None when it reaches none.

    - A folder whose every file starts with 'Load when:' is reached by its citing row.
    - scopes/: scopes.md names every scope file.
    - stages/<phase>/: stage-table.md names every stage slug in the folder.
    - agents/: a stage's lead_agent or support_agents names the agent file (only those files are covered).
    - knowledge/<role>/: that role's persona (agents/<role>.md) names the folder.
    Any other folder (for example knowledge/shared/) must be cited file by file.
    """
    files = files_under(token)
    if not files:
        return None
    if all((SKILL_DIR / f).read_text(encoding="utf-8").startswith("Load when:") for f in files):
        return files
    stems = {Path(f).stem for f in files}
    folder = token[len("references/"):] if token.startswith("references/") else token
    if folder == "scopes/":
        index = (REFERENCES / "scopes.md").read_text(encoding="utf-8")
        return files if all(re.search(rf"\b{re.escape(s)}\b", index) for s in stems) else None
    if folder.startswith("stages/"):
        index = (REFERENCES / "stage-table.md").read_text(encoding="utf-8")
        return files if all(re.search(rf"\b{re.escape(s)}\b", index) for s in stems) else None
    if folder == "agents/":
        named = stage_frontmatter_agents()
        return {f for f in files if Path(f).stem in named}
    if folder.startswith("knowledge/") and folder.count("/") == 2:
        role = folder.split("/")[1]
        persona = REFERENCES / "agents" / f"{role}.md"
        if persona.is_file() and f"knowledge/{role}/" in persona.read_text(encoding="utf-8"):
            return files
    return None


class SkillMdTests(unittest.TestCase):
    def setUp(self):
        self.assertTrue(SKILL_MD.is_file(), "plugins/ai-dlc/skills/ai-dlc/SKILL.md must exist")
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

    def test_description_names_the_workflow_by_its_triggers(self):
        description = self.frontmatter()["description"]
        for name in ("AI-DLC", "aidlc", "/ai-dlc"):
            self.assertIn(name, description)
        self.assertIn("audit trail", description)
        for word in GENERIC_SCOPE_WORDS:
            self.assertNotRegex(description.lower(), rf"\b{word}\b", f"generic scope word in description: {word}")

    def test_description_triggers_cover_the_trigger_prompts(self):
        """Every positive prompt names AI-DLC or /aidlc; the negatives do not, so the description keys on the name."""
        prompts = json.loads(TRIGGER_PROMPTS.read_text(encoding="utf-8"))["prompts"]
        for item in prompts:
            named = bool(re.search(r"ai-?dlc", item["prompt"], re.IGNORECASE))
            self.assertEqual(named, item["expect"] == "ai-dlc", item["id"])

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

    def test_every_protocol_file_is_cited_by_exact_path(self):
        for path in sorted(REFERENCES.glob("protocol/*.md")):
            token = f"references/{path.relative_to(REFERENCES).as_posix()}"
            self.assertIn(token, self.text, f"protocol file not cited by exact path: {token}")

    def test_every_reference_file_is_reachable_from_skill_md(self):
        """BFS from SKILL.md: exact paths and links always count; a folder counts only through folder_index_covers."""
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
            for token in PATH_TOKEN.findall(body):
                if token.endswith("/"):
                    covered = folder_index_covers(token)
                    if covered:
                        targets.update(covered)
                else:
                    targets.add(token)
            for path in targets:
                if path not in seen and (SKILL_DIR / path).is_file():
                    seen.add(path)
                    if path.endswith(".md"):
                        queue.append(path)
        missing = sorted(p for p in all_reference_files() if p not in seen)
        self.assertEqual(missing, [], "references not reachable from SKILL.md")

    def test_no_tool_specific_syntax(self):
        for token in TOOL_SPECIFIC:
            self.assertNotIn(token, self.text, f"tool-specific token in SKILL.md: {token}")

    def test_script_commands_are_real_subcommands(self):
        for name in set(COMMAND.findall(self.text)):
            status, _ = run_help([name, "-h"])
            self.assertEqual(status, 0, f"SKILL.md names an unknown aidlc.py command: {name}")

    def test_script_commands_use_the_skill_path(self):
        self.assertGreater(self.text.count("aidlc.py"), 0)
        for line in self.text.splitlines():
            if "aidlc.py" in line:
                self.assertIn("<skill>/scripts/aidlc.py", line, line)

    def test_script_flags_exist_on_their_command(self):
        for line in self.text.splitlines():
            for match in COMMAND.finditer(line):
                name = match.group(1)
                segment = line[match.end():].split("aidlc.py")[0]
                help_text = run_help([name, "-h"])[1]
                for flag in FLAG.findall(segment):
                    self.assertIn(flag, help_text, f"{flag} is not a flag of {name}: {line}")

    def test_audit_events_are_script_events(self):
        for event in EVENT_ARG.findall(self.text):
            self.assertIn(event, aidlc.EVENTS, f"SKILL.md names an unknown audit event: {event}")

    def test_uses_the_file_method_for_the_person_reply(self):
        self.assertNotIn("verbatim-stdin", self.text)
        self.assertIn("human-turn --verbatim-file <intent>/last-reply.md", self.text)
        self.assertIn("last-reply.md", self.text)

    def test_defines_skill_intent_and_project_root(self):
        self.assertIn("`<skill>` is", self.text)
        self.assertIn("`<intent>` is", self.text)
        self.assertIn("project root", self.text)

    def test_states_the_loop_and_gate_rules(self):
        for phrase in [
            "aidlc.py next",
            "HARD STOP",
            "GATE_APPROVED",
            "validate-state",
            "scope-match",
            "Approve and continue",
            "Request changes",
            "Load when",
            "phase-check",
            "STAGE_STARTED",
            "STAGE_SKIPPED",
            "PHASE_COMPLETED",
            "no active intent",
            "current stage: none",
        ]:
            self.assertIn(phrase, self.text)

    def test_protocol_tokens_stay_english(self):
        self.assertIn("Looks correct", self.text)
        self.assertIn("[Answer]:", self.text)

    def test_audit_log_is_written_only_by_the_script(self):
        self.assertIn("never by hand, and never with a timestamp you made up", self.text)
        self.assertIn("(named)", self.text)

    def test_red_baseline_quotes_appear_verbatim(self):
        baseline = RED_BASELINE.read_text(encoding="utf-8")
        section = baseline.split("## Failure patterns", 1)[1].split("## No failure to fix", 1)[0]
        quotes = [line[2:].strip().strip('"').replace('\\"', '"') for line in section.splitlines() if line.startswith("> ")]
        self.assertEqual(len(quotes), 11, "red baseline must hold one quote per failure pattern")
        for quote in quotes:
            expected = RED_ELISIONS.get(quote, quote)
            self.assertIn(expected, self.text, f"RED quote missing from SKILL.md: {expected}")

    def test_no_account_identifier_in_skill_md(self):
        self.assertNotRegex(self.text, IDENTIFIER_SHAPE)

    def test_stays_concise(self):
        self.assertLessEqual(len(self.lines), 265)

    def test_verbatim_records_name_the_mask(self):
        self.assertIn("with secrets replaced by `[REDACTED]`", self.text)
        self.assertIn("The script masks the same values again and refuses a repeat unless you pass `--allow-repeat`", self.text)

    def test_secret_in_audit_log_has_a_red_flag_row(self):
        row = next(line for line in self.lines if "logged your message in the audit log word for word" in line)
        self.assertIn("`[REDACTED]`", row)
        self.assertIn("never repeat it in chat", row)

    def test_self_review_counter_rule_matches_the_reviewer_protocol(self):
        self.assertNotIn("A self-review does not satisfy a gate", self.text)
        self.assertIn("separate-step pass in `references/protocol/reviewer.md` step 3 *is* the reviewer pass", self.text)
        protocol = (SKILL_DIR / "references" / "protocol" / "reviewer.md").read_text(encoding="utf-8")
        self.assertIn("Otherwise run it yourself as a separate step", protocol)

    def test_debug_word_hardening_keeps_the_turn_open_after_init(self):
        self.assertIn("Do not end the turn here: go on to step 3", self.text)


class RecordingWordingTests(unittest.TestCase):
    """Every reference that tells the agent to record the person's reply states the mask."""

    def test_recording_sites_name_the_mask(self):
        missing = []
        for path in sorted(REFERENCES.rglob("*.md")):
            for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
                if "last-reply.md" in line and re.search(r"\bwrite\b", line) and "[REDACTED]" not in line:
                    missing.append(f"{path.relative_to(SKILL_DIR)}:{number}")
        self.assertEqual(missing, [], "recording sites without the mask wording")


def run_help(argv):
    """Run aidlc.py's parser with argv and return (exit code, stdout+stderr). Uses only the public parser."""
    parser = aidlc.build_parser()
    out, err = io.StringIO(), io.StringIO()
    status = 0
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        try:
            parser.parse_args(argv)
        except SystemExit as exc:
            status = exc.code
    return status, out.getvalue() + err.getvalue()


if __name__ == "__main__":
    unittest.main()
