"""install.py, the per-tool adapter templates and the optional hook helpers.

Every installer call uses a temporary target and an explicit fake home, so no test touches the real home.
"""
import contextlib
import importlib.util
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

ROOT = Path(__file__).resolve().parent.parent
INSTALL = ROOT / "install.py"
ADAPTERS = ROOT / "adapters"
SKILL_SRC = ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc"
AIDLC = SKILL_SRC / "scripts" / "aidlc.py"
HOOK_HUMAN_TURN = SKILL_SRC / "scripts" / "hook_human_turn.py"
HOOK_GUARD = SKILL_SRC / "scripts" / "hook_guard.py"

SKILL_NAME_DIRS = {
    "claude-code": ".claude/skills/ai-dlc",
    "codex": ".agents/skills/ai-dlc",
    "cursor": ".agents/skills/ai-dlc",
    "copilot": ".agents/skills/ai-dlc",
    "opencode": ".agents/skills/ai-dlc",
    "kilo": ".agents/skills/ai-dlc",
    "kiro": ".kiro/skills/ai-dlc",
}
TOOLS = sorted(SKILL_NAME_DIRS)

# Destinations for the default run (no optional adapters).
EXPECTED_DEFAULT = {
    tool: {SKILL_NAME_DIRS[tool], "AGENTS.md"} | ({"CLAUDE.md"} if tool == "claude-code" else set())
    for tool in TOOLS
}
# Extra destinations written by --with-hooks and --with-reviewers.
EXPECTED_ADAPTERS = {
    "claude-code": {".claude/settings.json", ".claude/agents/aidlc-reviewer.md"},
    "codex": {".codex/hooks.json", ".codex/agents/aidlc-reviewer.toml"},
    "cursor": {".cursor/hooks.json", ".cursor/agents/aidlc-reviewer.md"},
    "copilot": {".github/hooks/aidlc.json", ".github/agents/aidlc-reviewer.agent.md"},
    "opencode": {".opencode/agents/aidlc-reviewer.md"},
    "kilo": {".kilo/agents/aidlc-reviewer.md"},
    "kiro": {".kiro/hooks/aidlc.json", ".kiro/agents/aidlc-reviewer.md"},
}
VERBS = {"create", "update", "merge", "noop", "conflict"}
BLOCK_START = "<!-- ai-dlc:start -->"
BLOCK_END = "<!-- ai-dlc:end -->"


def _load_install():
    spec = importlib.util.spec_from_file_location("install_script", INSTALL)
    module = importlib.util.module_from_spec(spec)
    # Registered before execution: dataclasses look the module up in sys.modules.
    sys.modules["install_script"] = module
    spec.loader.exec_module(module)
    return module


install = _load_install()


def run_install(argv: List[str], home: Optional[Path] = None) -> Tuple[int, str, str]:
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = install.main(argv, home=home)
    return code, out.getvalue(), err.getvalue()


def plan_rows(out: str) -> List[Tuple[str, str]]:
    """(verb, path) for each plan line printed by the installer."""
    rows = []
    for line in out.splitlines():
        parts = line.split(maxsplit=1)
        if len(parts) == 2 and parts[0] in VERBS:
            rows.append((parts[0], parts[1].rstrip("/")))
    return rows


def destinations(out: str) -> set:
    return {path for _, path in plan_rows(out)}


def tree_files(root: Path, skip_top: Sequence[str] = ()) -> Dict[str, bytes]:
    """Relative path to bytes for every file under root, excluding bytecode caches and the top folders in skip_top."""
    found = {}
    if not root.is_dir():
        return found
    for path in root.rglob("*"):
        if path.relative_to(root).parts[0] in skip_top:
            continue
        if path.is_file() and "__pycache__" not in path.parts and path.suffix != ".pyc":
            found[path.relative_to(root).as_posix()] = path.read_bytes()
    return found


def _clean_env(extra: Optional[Dict[str, str]] = None) -> Dict[str, str]:
    env = {key: value for key, value in os.environ.items() if key != "CLAUDE_PROJECT_DIR"}
    env.update(extra or {})
    return env


def run_script(script: Path, args: List[str], payload=None, raw: Optional[str] = None,
               env: Optional[Dict[str, str]] = None):
    stdin = raw if raw is not None else json.dumps(payload if payload is not None else {})
    return subprocess.run(
        [sys.executable, str(script), *args],
        input=stdin.encode("utf-8"),
        capture_output=True,
        env=_clean_env(env),
    )


def hook_commands(node) -> List[str]:
    """Every command string in a hook file: `command` (Claude, Codex, Cursor, Kiro), `bash` (Copilot)."""
    found: List[str] = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("command", "bash") and isinstance(value, str):
                found.append(value)
            else:
                found.extend(hook_commands(value))
    elif isinstance(node, list):
        for item in node:
            found.extend(hook_commands(item))
    return found


class TempMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.base = Path(self._tmp.name)
        self.target = self.base / "project"
        self.target.mkdir()
        self.home = self.base / "home"
        self.home.mkdir()

    def tearDown(self):
        self._tmp.cleanup()


class DryRunDestinations(TempMixin, unittest.TestCase):
    def test_each_tool_lists_exactly_its_default_destinations(self):
        for tool in TOOLS:
            with self.subTest(tool=tool):
                code, out, _ = run_install(["--tools", tool, "--target", str(self.target), "--dry-run"])
                self.assertEqual(code, 0)
                self.assertEqual(destinations(out), EXPECTED_DEFAULT[tool])

    def test_optional_adapters_add_exactly_their_destinations(self):
        for tool in TOOLS:
            with self.subTest(tool=tool):
                code, out, _ = run_install([
                    "--tools", tool, "--target", str(self.target),
                    "--with-hooks", "--with-reviewers", "--dry-run",
                ])
                self.assertEqual(code, 0)
                expected = EXPECTED_DEFAULT[tool] | EXPECTED_ADAPTERS.get(tool, set())
                self.assertEqual(destinations(out), expected)

    def test_dry_run_writes_nothing(self):
        code, _, _ = run_install([
            "--tools", "all", "--target", str(self.target),
            "--with-hooks", "--with-reviewers", "--dry-run",
        ])
        self.assertEqual(code, 0)
        self.assertEqual(list(self.target.iterdir()), [])

    def test_all_tools_share_one_codex_style_folder(self):
        code, out, _ = run_install(["--tools", "all", "--target", str(self.target), "--dry-run"])
        self.assertEqual(code, 0)
        skill_rows = {path for _, path in plan_rows(out) if path.endswith("ai-dlc")}
        self.assertEqual(skill_rows, {".claude/skills/ai-dlc", ".agents/skills/ai-dlc", ".kiro/skills/ai-dlc"})


class DuplicateReadWarning(TempMixin, unittest.TestCase):
    def test_claude_code_with_copilot_warns(self):
        code, _, err = run_install(["--tools", "claude-code,copilot", "--target", str(self.target), "--dry-run"])
        self.assertEqual(code, 0)
        self.assertIn("WARNING", err)
        self.assertIn("copilot", err)
        self.assertIn(".claude/skills/ai-dlc", err)
        self.assertIn(".agents/skills/ai-dlc", err)

    def test_claude_code_with_cursor_warns(self):
        _, _, err = run_install(["--tools", "claude-code,cursor", "--target", str(self.target), "--dry-run"])
        self.assertIn("WARNING", err)

    def test_codex_with_copilot_does_not_warn(self):
        _, _, err = run_install(["--tools", "codex,copilot", "--target", str(self.target), "--dry-run"])
        self.assertEqual(err, "")

    def test_warning_does_not_block_install(self):
        code, _, _ = run_install(["--tools", "claude-code,copilot", "--target", str(self.target)])
        self.assertEqual(code, 0)
        self.assertTrue((self.target / ".claude/skills/ai-dlc/SKILL.md").is_file())
        self.assertTrue((self.target / ".agents/skills/ai-dlc/SKILL.md").is_file())


class SkillInstall(TempMixin, unittest.TestCase):
    def test_fresh_install_copies_the_whole_skill(self):
        code, _, _ = run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertEqual(code, 0)
        installed = tree_files(self.target / ".agents/skills/ai-dlc")
        self.assertEqual(installed, tree_files(SKILL_SRC, skip_top=("evals",)))
        self.assertTrue(any(name.startswith("scripts/hook_") for name in installed))

    def test_pycache_is_not_copied(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        for path in (self.target / ".agents/skills/ai-dlc").rglob("*"):
            self.assertNotIn("__pycache__", path.parts)

    def test_copies_not_symlinks(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertFalse((self.target / ".agents/skills/ai-dlc/SKILL.md").is_symlink())

    def test_second_identical_install_is_a_noop(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        files = list((self.target / ".agents/skills/ai-dlc").rglob("*"))
        before = {p: p.stat().st_mtime_ns for p in files if p.is_file()}
        code, out, _ = run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertEqual(code, 0)
        verbs = {verb for verb, _ in plan_rows(out)}
        self.assertEqual(verbs, {"noop"})
        after = {p: p.stat().st_mtime_ns for p in files if p.is_file()}
        self.assertEqual(before, after)

    def test_conflict_without_force_exits_1_and_writes_nothing(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        skill_md = self.target / ".agents/skills/ai-dlc/SKILL.md"
        skill_md.write_bytes(b"local edit\n")
        agents_before = (self.target / "AGENTS.md").read_bytes()
        code, out, err = run_install(["--tools", "codex", "--target", str(self.target), "--with-reviewers"])
        self.assertEqual(code, 1)
        self.assertIn("SKILL.md", err)
        self.assertEqual(skill_md.read_bytes(), b"local edit\n")
        self.assertFalse((self.target / ".codex/agents").exists())
        self.assertEqual((self.target / "AGENTS.md").read_bytes(), agents_before)

    def test_force_overwrites_the_conflicting_file(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        skill_md = self.target / ".agents/skills/ai-dlc/SKILL.md"
        skill_md.write_bytes(b"local edit\n")
        code, _, _ = run_install(["--tools", "codex", "--target", str(self.target), "--force"])
        self.assertEqual(code, 0)
        self.assertEqual(skill_md.read_bytes(), (SKILL_SRC / "SKILL.md").read_bytes())

    def test_dry_run_reports_conflict_and_exits_1(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        (self.target / ".agents/skills/ai-dlc/SKILL.md").write_bytes(b"local edit\n")
        code, out, _ = run_install(["--tools", "codex", "--target", str(self.target), "--dry-run"])
        self.assertEqual(code, 1)
        self.assertIn(("conflict", ".agents/skills/ai-dlc"), plan_rows(out))

    def test_evals_stay_in_the_repository(self):
        code, _, _ = run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertEqual(code, 0)
        self.assertTrue((SKILL_SRC / "evals").is_dir())
        self.assertFalse((self.target / ".agents/skills/ai-dlc/evals").exists())

    def test_user_mode_installs_under_fake_home_only(self):
        code, _, _ = run_install(["--tools", "claude-code,codex", "--user"], home=self.home)
        self.assertEqual(code, 0)
        self.assertEqual(tree_files(self.home / ".claude/skills/ai-dlc"), tree_files(SKILL_SRC, skip_top=("evals",)))
        self.assertEqual(tree_files(self.home / ".agents/skills/ai-dlc"), tree_files(SKILL_SRC, skip_top=("evals",)))
        self.assertEqual(list(self.target.iterdir()), [])

    def test_user_mode_dry_run_lists_home_destinations(self):
        code, out, _ = run_install(["--tools", "kiro", "--user", "--dry-run"], home=self.home)
        self.assertEqual(code, 0)
        self.assertEqual(destinations(out), {".kiro/skills/ai-dlc"})
        self.assertFalse((self.home / ".kiro").exists())

    def test_user_mode_rejects_project_adapters(self):
        code, _, err = run_install(["--tools", "codex", "--user", "--with-hooks"], home=self.home)
        self.assertEqual(code, 2)
        self.assertIn("--user", err)

    def test_target_directory_must_exist(self):
        code, _, _ = run_install(["--tools", "codex", "--target", str(self.base / "missing")])
        self.assertEqual(code, 1)


class InstructionBlocks(TempMixin, unittest.TestCase):
    def test_creates_agents_md_block_for_codex(self):
        run_install(["--tools", "codex", "--target", str(self.target)])
        text = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertEqual(text.count(BLOCK_START), 1)
        self.assertEqual(text.count(BLOCK_END), 1)
        self.assertIn("ai-dlc", text)

    def test_agents_block_is_idempotent_and_keeps_existing_text(self):
        original = "# Project rules\n\nKeep tests green.\n"
        (self.target / "AGENTS.md").write_text(original, encoding="utf-8")
        run_install(["--tools", "codex", "--target", str(self.target)])
        first = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertTrue(first.startswith(original))
        code, out, _ = run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertEqual(code, 0)
        self.assertEqual((self.target / "AGENTS.md").read_text(encoding="utf-8"), first)
        self.assertEqual(first.count(BLOCK_START), 1)

    def test_stale_block_is_replaced_in_place(self):
        before = "# Mine\n\nTop text.\n"
        after = "\n## Mine below\n\nBottom text.\n"
        (self.target / "AGENTS.md").write_text(
            before + BLOCK_START + "\nold instructions\n" + BLOCK_END + after, encoding="utf-8"
        )
        run_install(["--tools", "codex", "--target", str(self.target)])
        text = (self.target / "AGENTS.md").read_text(encoding="utf-8")
        self.assertNotIn("old instructions", text)
        self.assertTrue(text.startswith(before))
        self.assertTrue(text.endswith(after))
        self.assertEqual(text.count(BLOCK_START), 1)

    def test_claude_code_writes_import_block_in_claude_md(self):
        (self.target / "CLAUDE.md").write_text("# Claude notes\n", encoding="utf-8")
        run_install(["--tools", "claude-code", "--target", str(self.target)])
        claude = (self.target / "CLAUDE.md").read_text(encoding="utf-8")
        self.assertTrue(claude.startswith("# Claude notes\n"))
        start = claude.index(BLOCK_START)
        end = claude.index(BLOCK_END)
        self.assertIn("@AGENTS.md", claude[start:end])
        self.assertTrue((self.target / "AGENTS.md").is_file())

    def test_malformed_block_refuses_without_writing(self):
        (self.target / "AGENTS.md").write_text(BLOCK_START + "\nno end marker\n", encoding="utf-8")
        code, _, err = run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertEqual(code, 1)
        self.assertIn("AGENTS.md", err)
        self.assertFalse((self.target / ".agents").exists())

    def test_crlf_file_keeps_crlf(self):
        (self.target / "AGENTS.md").write_bytes(b"# Rules\r\n\r\nKeep it.\r\n")
        run_install(["--tools", "codex", "--target", str(self.target)])
        self.assertIn(b"\r\n", (self.target / "AGENTS.md").read_bytes())


class HookFiles(TempMixin, unittest.TestCase):
    def test_hook_files_are_valid_json_with_expected_shape(self):
        for tool in ["claude-code", "codex", "cursor", "copilot", "kiro"]:
            with self.subTest(tool=tool):
                code, _, _ = run_install(["--tools", tool, "--target", str(self.target), "--with-hooks"])
                self.assertEqual(code, 0)
                for rel in EXPECTED_ADAPTERS[tool]:
                    if rel.endswith(".json"):
                        text = (self.target / rel).read_text(encoding="utf-8")
                        self.assertNotIn("{{", text)
                        json.loads(text)
        claude = json.loads((self.target / ".claude/settings.json").read_text(encoding="utf-8"))
        self.assertEqual(set(claude["hooks"]), {"UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"})
        codex = json.loads((self.target / ".codex/hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(set(codex["hooks"]), {"UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"})
        cursor = json.loads((self.target / ".cursor/hooks.json").read_text(encoding="utf-8"))
        self.assertEqual(cursor["version"], 1)
        self.assertEqual(set(cursor["hooks"]), {"beforeSubmitPrompt", "preToolUse", "beforeShellExecution",
                                                "beforeReadFile", "afterFileEdit", "afterShellExecution", "stop"})
        copilot = json.loads((self.target / ".github/hooks/aidlc.json").read_text(encoding="utf-8"))
        self.assertEqual(copilot["version"], 1)
        self.assertEqual(set(copilot["hooks"]), {"userPromptSubmitted", "preToolUse", "postToolUse", "agentStop"})
        kiro = json.loads((self.target / ".kiro/hooks/aidlc.json").read_text(encoding="utf-8"))
        self.assertEqual(kiro["version"], "v1")
        self.assertEqual([h["trigger"] for h in kiro["hooks"]], ["UserPromptSubmit", "PreToolUse", "PostToolUse", "Stop"])

    def test_hook_commands_point_at_the_installed_skill(self):
        run_install(["--tools", "codex", "--target", str(self.target), "--with-hooks"])
        text = (self.target / ".codex/hooks.json").read_text(encoding="utf-8")
        self.assertIn("'.agents/skills/ai-dlc','scripts','hook_human_turn.py'", text)
        self.assertIn("'.agents/skills/ai-dlc','scripts','hook_guard.py'", text)

    def test_claude_settings_merge_keeps_other_keys_and_hooks(self):
        settings = {
            "theme": "dark",
            "hooks": {
                "Notification": [{"hooks": [{"type": "command", "command": "echo notify"}]}],
                "Stop": [{"hooks": [{"type": "command", "command": "echo other"}]}],
            },
        }
        path = self.target / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text(json.dumps(settings), encoding="utf-8")
        code, _, _ = run_install(["--tools", "claude-code", "--target", str(self.target), "--with-hooks"])
        self.assertEqual(code, 0)
        merged = json.loads(path.read_text(encoding="utf-8"))
        self.assertEqual(merged["theme"], "dark")
        self.assertEqual(merged["hooks"]["Notification"], settings["hooks"]["Notification"])
        stop_commands = [h["command"] for entry in merged["hooks"]["Stop"] for h in entry["hooks"]]
        self.assertEqual(stop_commands[0], "echo other")
        self.assertEqual(len(stop_commands), 2)
        self.assertIn("hook_guard.py", stop_commands[1])
        self.assertIn("'stop'", stop_commands[1])

    def test_claude_settings_merge_is_idempotent(self):
        path = self.target / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        path.write_text('{"theme": "dark"}', encoding="utf-8")
        run_install(["--tools", "claude-code", "--target", str(self.target), "--with-hooks"])
        first = path.read_bytes()
        code, out, _ = run_install(["--tools", "claude-code", "--target", str(self.target), "--with-hooks"])
        self.assertEqual(code, 0)
        self.assertEqual(path.read_bytes(), first)
        self.assertIn(("noop", ".claude/settings.json"), plan_rows(out))

    def test_kiro_hook_list_merge_keeps_user_entries(self):
        path = self.target / ".kiro/hooks/aidlc.json"
        path.parent.mkdir(parents=True)
        user = {"version": "v1", "hooks": [{"name": "lint", "trigger": "PostToolUse",
                                              "action": {"type": "command", "command": "make lint"}}]}
        path.write_text(json.dumps(user), encoding="utf-8")
        run_install(["--tools", "kiro", "--target", str(self.target), "--with-hooks"])
        run_install(["--tools", "kiro", "--target", str(self.target), "--with-hooks"])
        merged = json.loads(path.read_text(encoding="utf-8"))
        names = [h.get("name") for h in merged["hooks"]]
        self.assertEqual(names.count("lint"), 1)
        self.assertEqual(sum("hook_guard.py" in json.dumps(h) for h in merged["hooks"]), 3)

    def test_invalid_existing_hook_json_refuses(self):
        path = self.target / ".codex/hooks.json"
        path.parent.mkdir(parents=True)
        path.write_text("{not json", encoding="utf-8")
        code, _, _ = run_install(["--tools", "codex", "--target", str(self.target), "--with-hooks"])
        self.assertEqual(code, 1)
        self.assertEqual(path.read_text(encoding="utf-8"), "{not json")
        self.assertFalse((self.target / "AGENTS.md").exists())


class Reviewers(TempMixin, unittest.TestCase):
    def test_each_reviewer_carries_its_read_only_rule(self):
        run_install(["--tools", "all", "--target", str(self.target), "--with-reviewers"])
        claude = (self.target / ".claude/agents/aidlc-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("tools: Read, Grep, Glob", claude)
        codex = (self.target / ".codex/agents/aidlc-reviewer.toml").read_text(encoding="utf-8")
        self.assertIn('name = "aidlc-reviewer"', codex)
        self.assertIn("developer_instructions", codex)
        cursor = (self.target / ".cursor/agents/aidlc-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("readonly: true", cursor)
        copilot = (self.target / ".github/agents/aidlc-reviewer.agent.md").read_text(encoding="utf-8")
        self.assertIn('tools: ["read", "search"]', copilot)
        opencode = (self.target / ".opencode/agents/aidlc-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("mode: subagent", opencode)
        self.assertIn("action: edit", opencode)
        self.assertIn("action: shell", opencode)
        kilo = (self.target / ".kilo/agents/aidlc-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("edit: deny", kilo)
        self.assertIn("bash: deny", kilo)
        kiro = (self.target / ".kiro/agents/aidlc-reviewer.md").read_text(encoding="utf-8")
        self.assertIn("skill://.kiro/skills/ai-dlc/SKILL.md", kiro)

    def test_differing_reviewer_is_a_conflict(self):
        path = self.target / ".claude/agents/aidlc-reviewer.md"
        path.parent.mkdir(parents=True)
        path.write_text("my own reviewer\n", encoding="utf-8")
        code, _, err = run_install(["--tools", "claude-code", "--target", str(self.target), "--with-reviewers"])
        self.assertEqual(code, 1)
        self.assertIn("aidlc-reviewer.md", err)
        self.assertEqual(path.read_text(encoding="utf-8"), "my own reviewer\n")


class UsageErrors(unittest.TestCase):
    def _cli(self, *args):
        return subprocess.run([sys.executable, str(INSTALL), *args], capture_output=True, text=True)

    def test_unknown_tool_is_usage_error(self):
        self.assertEqual(self._cli("--tools", "nope", "--dry-run", "--target", ".").returncode, 2)

    def test_target_or_user_is_required(self):
        self.assertEqual(self._cli("--tools", "codex", "--dry-run").returncode, 2)

    def test_help_exits_0(self):
        self.assertEqual(self._cli("--help").returncode, 0)


class HookHelpers(TempMixin, unittest.TestCase):
    def _init_intent(self, scope: str = "feature"):
        result = subprocess.run(
            [sys.executable, str(AIDLC), "init", "--label", "Login", "--scope", scope, "--root", str(self.target)],
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return self.target / "aidlc" / "spaces" / "default" / "intents"

    def _audit(self, *args: str) -> None:
        result = subprocess.run(
            [sys.executable, str(AIDLC), "audit", *args, "--root", str(self.target)], capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def _approve(self, *fields: str) -> None:
        """Present the gate, record a reply, then approve: the script refuses an approval without both."""
        self._audit("GATE_PRESENTED", *fields)
        result = subprocess.run(
            [sys.executable, str(AIDLC), "human-turn", "--verbatim-stdin", "--root", str(self.target)],
            input=b"Approve and continue", capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self._audit("GATE_APPROVED", *fields)

    def _guard_write(self, file_path: str = "src/app.py", payload_cwd: Optional[Path] = None,
                     env: Optional[Dict[str, str]] = None):
        payload = {"cwd": str(payload_cwd or self.target), "tool_name": "Write",
                   "tool_input": {"file_path": file_path}}
        return run_script(HOOK_GUARD, ["pre-write"], payload, env=env)

    def _assert_denied(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        decision = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(decision["hookSpecificOutput"]["permissionDecision"], "deny")

    def _assert_allowed(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, b"")

    def _intent_dir(self) -> Path:
        return next((self.target / "aidlc/spaces/default/intents").iterdir())

    def test_human_turn_without_intent_exits_0_silently(self):
        result = run_script(HOOK_HUMAN_TURN, [], {"prompt": "yes", "cwd": str(self.target)})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")
        self.assertFalse((self.target / "aidlc").exists())

    def test_human_turn_with_bad_stdin_exits_0(self):
        result = run_script(HOOK_HUMAN_TURN, [], raw="not json")
        self.assertEqual(result.returncode, 0)

    def test_human_turn_records_reply_and_audit_entry(self):
        self._init_intent()
        result = run_script(HOOK_HUMAN_TURN, [], {"prompt": "Approve the plan as written", "cwd": str(self.target)})
        self.assertEqual(result.returncode, 0, result.stderr)
        intent = self._intent_dir()
        self.assertEqual((intent / "last-reply.md").read_text(encoding="utf-8"), "Approve the plan as written")
        audit = (intent / "audit.md").read_text(encoding="utf-8")
        self.assertIn("| HUMAN_TURN", audit)
        self.assertIn("Approve the plan as written", audit)

    def test_hook_records_the_same_prompt_twice_as_two_turns(self):
        self._init_intent()
        for _ in range(2):
            result = run_script(HOOK_HUMAN_TURN, [], {"prompt": "continue", "cwd": str(self.target)})
            self.assertEqual(result.returncode, 0, result.stderr)
        audit = (self._intent_dir() / "audit.md").read_text(encoding="utf-8")
        self.assertEqual(audit.count("| HUMAN_TURN"), 2)

    def test_human_turn_ignores_empty_prompt(self):
        self._init_intent()
        result = run_script(HOOK_HUMAN_TURN, [], {"prompt": "  ", "cwd": str(self.target)})
        self.assertEqual(result.returncode, 0)
        self.assertNotIn("HUMAN_TURN", (self._intent_dir() / "audit.md").read_text(encoding="utf-8"))

    def test_stop_guard_is_non_blocking_without_intent(self):
        result = run_script(HOOK_GUARD, ["stop"], {"cwd": str(self.target)})
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

    def test_stop_guard_never_blocks_with_intent(self):
        self._init_intent()
        result = run_script(HOOK_GUARD, ["stop"], {"cwd": str(self.target)})
        self.assertEqual(result.returncode, 0)
        self.assertNotIn(b'"decision"', result.stdout)

    def test_pre_write_allows_paths_inside_aidlc(self):
        self._init_intent()
        payload = {"cwd": str(self.target), "tool_name": "Write", "tool_input": {"file_path": "aidlc/notes.md"}}
        result = run_script(HOOK_GUARD, ["pre-write"], payload)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

    def test_pre_write_denies_outside_aidlc_before_plan_approval(self):
        self._init_intent()
        payload = {"cwd": str(self.target), "tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}
        result = run_script(HOOK_GUARD, ["pre-write"], payload)
        self.assertEqual(result.returncode, 0)
        decision = json.loads(result.stdout.decode("utf-8"))
        self.assertEqual(decision["hookSpecificOutput"]["hookEventName"], "PreToolUse")
        self.assertEqual(decision["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_pre_write_allows_outside_aidlc_after_plan_approval(self):
        self._init_intent()
        self._audit("DECISION_RECORDED", "stage=code-generation", "unit=unit-001",
                    "question_kind=plan-approval", "decision=approve")
        self._assert_allowed(self._guard_write())

    def test_pre_write_plan_revise_keeps_denying(self):
        self._init_intent()
        self._audit("DECISION_RECORDED", "stage=code-generation", "unit=unit-001",
                    "question_kind=plan-approval", "decision=revise")
        self._assert_denied(self._guard_write())

    def test_pre_write_allows_after_code_generation_gate_approved(self):
        self._init_intent()
        self._approve("stage=code-generation", "unit=unit-001")
        self._assert_allowed(self._guard_write())

    def test_pre_write_denies_when_code_generation_only_started(self):
        self._init_intent()
        self._audit("STAGE_STARTED", "stage=code-generation")
        self._assert_denied(self._guard_write())

    def test_plan_approval_off_allows_after_code_generation_starts(self):
        self._init_intent(scope="express")
        self._assert_denied(self._guard_write())
        self._audit("STAGE_STARTED", "stage=code-generation")
        self._assert_allowed(self._guard_write())

    def test_lean_allows_after_requirements_gate_approved(self):
        self._init_intent(scope="lean")
        self._assert_denied(self._guard_write())
        self._approve("stage=requirements-analysis")
        self._assert_allowed(self._guard_write())

    def test_requirements_gate_does_not_unlock_a_non_lean_scope(self):
        self._init_intent(scope="feature")
        self._approve("stage=requirements-analysis")
        self._assert_denied(self._guard_write())

    def test_pre_write_resolves_relative_paths_against_project_root(self):
        self._init_intent()
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        self._assert_denied(self._guard_write("src/app.py", payload_cwd=elsewhere,
                                              env={"CLAUDE_PROJECT_DIR": str(self.target)}))

    def test_claude_project_dir_wins_over_payload_cwd(self):
        self._init_intent()
        elsewhere = self.base / "elsewhere"
        elsewhere.mkdir()
        self._assert_denied(self._guard_write("/nonexistent-root/src/app.py", payload_cwd=elsewhere,
                                              env={"CLAUDE_PROJECT_DIR": str(self.target)}))
        self.assertFalse((elsewhere / "aidlc").exists())

    def test_stop_reminder_is_a_system_message_in_json(self):
        intent = next(self._init_intent().iterdir())
        (intent / "aidlc-state.md").write_text("# state without a scope\n", encoding="utf-8")
        result = run_script(HOOK_GUARD, ["stop"], {"cwd": str(self.target)})
        self.assertEqual(result.returncode, 0)
        self.assertTrue(result.stdout, "expected a reminder for the broken state")
        message = json.loads(result.stdout.decode("utf-8"))
        self.assertIsInstance(message.get("systemMessage"), str)
        self.assertNotIn("decision", message)

    def test_pre_write_allows_without_intent(self):
        payload = {"cwd": str(self.target), "tool_name": "Write", "tool_input": {"file_path": "src/app.py"}}
        result = run_script(HOOK_GUARD, ["pre-write"], payload)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, b"")

    def test_pre_write_bad_payload_exits_0(self):
        self.assertEqual(run_script(HOOK_GUARD, ["pre-write"], raw="{").returncode, 0)
        self.assertEqual(run_script(HOOK_GUARD, ["unknown"], {}).returncode, 0)


class FailOpenHooks(TempMixin, unittest.TestCase):
    def _installed_hooks(self) -> Dict[str, dict]:
        code, _, err = run_install(["--tools", "all", "--target", str(self.target), "--with-hooks"])
        self.assertEqual(code, 0, err)
        loaded = {}
        for name, tool in install.TOOLS.items():
            if tool.hooks:
                loaded[name] = json.loads((self.target / tool.hooks).read_text(encoding="utf-8"))
        return loaded

    def _run_command(self, command: str, payload: dict):
        return subprocess.run(
            command, shell=True, cwd=str(self.target), input=json.dumps(payload).encode("utf-8"),
            capture_output=True, env=_clean_env({"CLAUDE_PROJECT_DIR": str(self.target)}))

    def test_every_installed_hook_command_exits_0_after_the_skill_is_deleted(self):
        hooks = self._installed_hooks()
        for name, tool in install.TOOLS.items():
            shutil.rmtree(self.target / tool.skill_dir, ignore_errors=True)
        payload = {"cwd": str(self.target), "prompt": "approve", "tool_name": "Edit",
                   "tool_input": {"file_path": "src/app.py"}}
        commands = [(name, cmd) for name, doc in hooks.items() for cmd in hook_commands(doc)]
        self.assertTrue(commands)
        for name, command in commands:
            with self.subTest(tool=name, command=command):
                result = self._run_command(command, payload)
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_installed_claude_hooks_run_against_the_installed_skill(self):
        self._init_intent_for_hooks()
        hooks = self._installed_hooks()
        commands = hook_commands(hooks["claude-code"])
        pre_write = next(c for c in commands if "hook_guard.py" in c and "pre-tool" in c)
        stop = next(c for c in commands if "hook_guard.py" in c and "stop" in c)
        payload = {"cwd": str(self.target), "tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}
        denied = self._run_command(pre_write, payload)
        self.assertEqual(denied.returncode, 0, denied.stderr)
        self.assertEqual(json.loads(denied.stdout.decode("utf-8"))["hookSpecificOutput"]["permissionDecision"],
                         "deny")
        self.assertEqual(self._run_command(stop, {"cwd": str(self.target)}).returncode, 0)

    def _init_intent_for_hooks(self):
        result = subprocess.run(
            [sys.executable, str(AIDLC), "init", "--label", "Login", "--scope", "feature", "--root", str(self.target)],
            capture_output=True)
        self.assertEqual(result.returncode, 0, result.stderr)

    def _stub_scripts(self, stub: str) -> Path:
        """Copy the two helpers next to an aidlc.py stub, so the helpers import the stub."""
        folder = self.base / "stub" / "scripts"
        folder.mkdir(parents=True)
        for name in ("hook_human_turn.py", "hook_guard.py"):
            shutil.copy(SKILL_SRC / "scripts" / name, folder / name)
        (folder / "aidlc.py").write_text(stub, encoding="utf-8")
        return folder

    STUB = """
from pathlib import Path

def resolve_intent(root):
    intent = Path(root) / "intent"
    intent.mkdir(parents=True, exist_ok=True)
    return intent

def read_state(path):
    raise SystemExit(2)

def main(argv):
    raise SystemExit(2)
"""

    def test_system_exit_inside_aidlc_main_exits_0(self):
        folder = self._stub_scripts(self.STUB)
        payload = {"cwd": str(self.target), "prompt": "yes"}
        result = run_script(folder / "hook_human_turn.py", [], payload)
        self.assertEqual(result.returncode, 0, result.stderr)

    def test_system_exit_in_stop_and_pre_write_exits_0(self):
        folder = self._stub_scripts(self.STUB)
        payload = {"cwd": str(self.target), "tool_name": "Edit", "tool_input": {"file_path": "src/app.py"}}
        self.assertEqual(run_script(folder / "hook_guard.py", ["stop"], {"cwd": str(self.target)}).returncode, 0)
        self.assertEqual(run_script(folder / "hook_guard.py", ["pre-write"], payload).returncode, 0)


class MergeKeepsUserCommands(TempMixin, unittest.TestCase):
    def test_user_command_in_our_matcher_group_survives_the_merge(self):
        path = self.target / ".claude/settings.json"
        path.parent.mkdir(parents=True)
        mixed = {"hooks": {"Stop": [{"hooks": [
            {"type": "command", "command": "echo mine"},
            {"type": "command", "command": "python3 .claude/skills/ai-dlc/scripts/hook_guard.py stop"},
        ]}]}}
        path.write_text(json.dumps(mixed), encoding="utf-8")
        code, _, err = run_install(["--tools", "claude-code", "--target", str(self.target), "--with-hooks"])
        self.assertEqual(code, 0, err)
        commands = hook_commands(json.loads(path.read_text(encoding="utf-8"))["hooks"]["Stop"])
        self.assertIn("echo mine", commands)
        self.assertEqual(sum("hook_guard.py" in c for c in commands), 1)


class RepoFiles(unittest.TestCase):
    def test_repo_agents_md_names_the_test_command(self):
        text = (ROOT / "AGENTS.md").read_text(encoding="utf-8")
        self.assertIn("python3 -m unittest discover -s tests -q", text)

    def test_every_adapter_has_a_readme(self):
        for tool in TOOLS:
            with self.subTest(tool=tool):
                self.assertTrue((ADAPTERS / tool / "README.md").is_file())
        self.assertTrue((ADAPTERS / "README.md").is_file())


if __name__ == "__main__":
    unittest.main()
