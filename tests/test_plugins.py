"""The marketplace plugin (plugins/ai-dlc): one copy of the skill, manifests per tool, hooks that find the plugin root."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PLUGIN = ROOT / "plugins" / "ai-dlc"
AIDLC = PLUGIN / "skills" / "ai-dlc" / "scripts" / "aidlc.py"
HOOK_FILES = ("hooks/hooks.json", "cursor/hooks.json", "com.github.copilot/hooks/hooks.json")
ROOT_VARS = ("CLAUDE_PLUGIN_ROOT", "PLUGIN_ROOT", "CURSOR_PLUGIN_ROOT", "COPILOT_PLUGIN_ROOT")


def _load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _commands(node) -> list:
    if isinstance(node, dict):
        return [v for k, v in node.items() if k in ("command", "bash") and isinstance(v, str)] + \
            [c for k, v in node.items() if not (k in ("command", "bash") and isinstance(v, str)) for c in _commands(v)]
    if isinstance(node, list):
        return [c for item in node for c in _commands(item)]
    return []


class SingleSource(unittest.TestCase):
    def test_the_repository_holds_one_skill_md(self):
        found = [p.relative_to(ROOT).as_posix() for p in ROOT.rglob("SKILL.md")
                 if ".git" not in p.parts and "evals" not in p.parts]
        self.assertEqual(found, ["plugins/ai-dlc/skills/ai-dlc/SKILL.md"])

    def test_reviewer_agents_are_not_duplicated(self):
        bodies = {}
        for path in list(PLUGIN.rglob("aidlc-reviewer*")) + list((ROOT / "adapters").rglob("aidlc-reviewer*")):
            bodies.setdefault(path.read_bytes(), []).append(path.relative_to(ROOT).as_posix())
        self.assertEqual([paths for paths in bodies.values() if len(paths) > 1], [])


class Manifests(unittest.TestCase):
    def test_each_manifest_names_the_plugin(self):
        for rel in ("plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json"):
            with self.subTest(manifest=rel):
                data = _load(PLUGIN / rel)
                self.assertEqual(data["name"], "ai-dlc")
                self.assertRegex(data["version"], r"^\d+\.\d+\.\d+$")
        root = _load(PLUGIN / "plugin.json")
        for key in ("$schema", "description", "author", "keywords"):
            self.assertIn(key, root)

    def test_versions_agree(self):
        versions = {_load(PLUGIN / rel)["version"] for rel in
                    ("plugin.json", ".claude-plugin/plugin.json", ".cursor-plugin/plugin.json")}
        versions |= {_load(ROOT / rel)["plugins"][0].get("version", next(iter(versions)))
                     for rel in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json")}
        self.assertEqual(len(versions), 1, versions)

    def test_cursor_manifest_paths_exist(self):
        data = _load(PLUGIN / ".cursor-plugin" / "plugin.json")
        for key in ("skills", "agents", "hooks"):
            with self.subTest(key=key):
                self.assertTrue(data[key].startswith("./"))
                self.assertTrue((PLUGIN / data[key]).exists(), data[key])

    def test_fixed_component_paths_exist(self):
        for rel in ("skills/ai-dlc/SKILL.md", "agents/aidlc-reviewer.md", "hooks/hooks.json",
                    "com.github.copilot/agents/aidlc-reviewer.agent.md", "com.github.copilot/hooks/hooks.json"):
            with self.subTest(path=rel):
                self.assertTrue((PLUGIN / rel).is_file())

    def test_catalogs_point_at_the_plugin(self):
        for rel in (".claude-plugin/marketplace.json", ".cursor-plugin/marketplace.json"):
            data = _load(ROOT / rel)
            self.assertEqual(data["owner"]["name"], "fsvxavier")
            self.assertEqual(data["plugins"][0]["source"], "./plugins/ai-dlc")
        entry = _load(ROOT / ".agents" / "plugins" / "marketplace.json")["plugins"][0]
        self.assertEqual(entry["source"], {"source": "local", "path": "./plugins/ai-dlc"})
        self.assertIn(entry["policy"]["installation"], ("AVAILABLE", "INSTALLED_BY_DEFAULT", "NOT_AVAILABLE"))
        self.assertIn("category", entry)


class PluginHooks(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.project = Path(self._tmp.name) / "project"
        self.project.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _env(self, **extra) -> dict:
        env = {k: v for k, v in os.environ.items() if k not in ROOT_VARS + ("CLAUDE_PROJECT_DIR",)}
        env["PYTHONDONTWRITEBYTECODE"] = "1"
        env.update(extra)
        return env

    def _run(self, command: str, payload: dict, env: dict):
        return subprocess.run(command, shell=True, input=json.dumps(payload).encode(), capture_output=True,
                              env=env, cwd=self.project)

    def test_hook_denies_through_each_plugin_root_variable(self):
        subprocess.run([sys.executable, str(AIDLC), "init", "--label", "x", "--scope", "feature",
                        "--root", str(self.project)], check=True, capture_output=True)
        command = next(c for c in _commands(_load(PLUGIN / "hooks/hooks.json")) if "pre-tool" in c)
        payload = {"cwd": str(self.project), "tool_name": "Write", "tool_input": {"file_path": "src/app.py"}}
        for variable in ROOT_VARS:
            with self.subTest(variable=variable):
                result = self._run(command, payload, self._env(**{variable: str(PLUGIN)}))
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(json.loads(result.stdout)["hookSpecificOutput"]["permissionDecision"], "deny")

    def test_hooks_do_nothing_without_a_plugin_root(self):
        for rel in HOOK_FILES:
            for command in _commands(_load(PLUGIN / rel)):
                with self.subTest(file=rel):
                    result = self._run(command, {"cwd": str(self.project), "prompt": "hi"}, self._env())
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout, b"")


if __name__ == "__main__":
    unittest.main()
