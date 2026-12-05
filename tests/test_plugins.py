"""Marketplace plugin folders (build_plugins.py): in sync with the sources, valid manifests, working hook paths."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUILD = ROOT / "build_plugins.py"
PLUGIN = ROOT / "plugins" / "ai-dlc"
KIRO = ROOT / "plugins" / "ai-dlc-kiro"
SKILL_SRC = ROOT / "skill" / "ai-dlc"
AIDLC = SKILL_SRC / "scripts" / "aidlc.py"


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _commands(node) -> list:
    found = []
    if isinstance(node, dict):
        for key, value in node.items():
            if key in ("command", "bash") and isinstance(value, str):
                found.append(value)
            else:
                found += _commands(value)
    elif isinstance(node, list):
        for item in node:
            found += _commands(item)
    return found


class BuildInSync(unittest.TestCase):
    def test_committed_plugins_match_a_fresh_build(self):
        result = subprocess.run([sys.executable, str(BUILD), "--check"], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_plugin_skill_is_the_skill_without_evals(self):
        for folder in (PLUGIN, KIRO):
            copy = folder / "skills" / "ai-dlc"
            self.assertTrue((copy / "SKILL.md").is_file())
            self.assertFalse((copy / "evals").exists())
            self.assertEqual((copy / "SKILL.md").read_bytes(), (SKILL_SRC / "SKILL.md").read_bytes())


class Manifests(unittest.TestCase):
    def test_each_tool_manifest_names_the_plugin(self):
        for rel in (".claude-plugin/plugin.json", ".codex-plugin/plugin.json", ".cursor-plugin/plugin.json",
                    ".github/plugin/plugin.json"):
            with self.subTest(manifest=rel):
                data = _load(PLUGIN / rel)
                self.assertEqual(data["name"], "ai-dlc")
                self.assertRegex(data["version"], r"^\d+\.\d+\.\d+$")
        kiro = _load(KIRO / "plugin.json")
        for key in ("$schema", "name", "version", "description", "author", "keywords"):
            self.assertIn(key, kiro)

    def test_manifest_paths_exist_inside_the_plugin(self):
        for rel in (".codex-plugin/plugin.json", ".cursor-plugin/plugin.json", ".github/plugin/plugin.json"):
            data = _load(PLUGIN / rel)
            for key in ("skills", "agents", "hooks"):
                if key in data:
                    with self.subTest(manifest=rel, key=key):
                        self.assertTrue(data[key].startswith("./"))
                        self.assertTrue((PLUGIN / data[key]).exists(), data[key])

    def test_catalogs_point_at_the_plugin(self):
        claude = _load(ROOT / ".claude-plugin" / "marketplace.json")
        self.assertEqual(claude["owner"]["name"], "fsvxavier")
        self.assertEqual(claude["plugins"][0]["source"], "./plugins/ai-dlc")
        codex = _load(ROOT / ".agents" / "plugins" / "marketplace.json")
        entry = codex["plugins"][0]
        self.assertEqual(entry["source"], {"source": "local", "path": "./plugins/ai-dlc"})
        self.assertIn(entry["policy"]["installation"], ("AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"))
        self.assertIn("category", entry)
        cursor = _load(ROOT / ".cursor-plugin" / "marketplace.json")
        self.assertEqual(cursor["plugins"][0]["source"], "./plugins/ai-dlc")


class PluginHooks(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "project"
        self.project.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT", "CURSOR_PLUGIN_ROOT", "COPILOT_PLUGIN_ROOT",
                            "CLAUDE_PROJECT_DIR")}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.update(extra)
        return env

    def _run(self, command: str, payload: dict, env: dict):
        return subprocess.run(command, shell=True, input=json.dumps(payload).encode(), capture_output=True, env=env)

    def test_hooks_use_no_installer_placeholder(self):
        for rel in ("hooks/hooks.json", "cursor/hooks.json", "copilot/hooks.json"):
            text = (PLUGIN / rel).read_text(encoding="utf-8")
            self.assertNotIn("{{SKILL_DIR}}", text)
            self.assertIn("CLAUDE_PLUGIN_ROOT", text)

    def test_claude_hook_denies_through_the_plugin_root(self):
        subprocess.run([sys.executable, str(AIDLC), "init", "--label", "x", "--scope", "feature",
                        "--root", str(self.project)], check=True, capture_output=True)
        command = next(c for c in _commands(_load(PLUGIN / "hooks/hooks.json")) if "pre-tool" in c)
        payload = {"cwd": str(self.project), "tool_name": "Write", "tool_input": {"file_path": "src/app.py"}}
        for variable in ("CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT"):
            with self.subTest(variable=variable):
                result = self._run(command, payload, self._env(**{variable: str(PLUGIN)}))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hooks_do_nothing_without_a_plugin_root(self):
        for rel in ("hooks/hooks.json", "cursor/hooks.json", "copilot/hooks.json"):
            for command in _commands(_load(PLUGIN / rel)):
                with self.subTest(file=rel):
                    result = self._run(command, {"cwd": str(self.project), "prompt": "hi"}, self._env())
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
