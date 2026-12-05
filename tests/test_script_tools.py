"""ARS, codekb snapshot and diff, stage table and doctor of aidlc.py."""
import contextlib
import io
import json
import shutil
import tempfile
import unittest
from pathlib import Path

from tests._load import load_aidlc

aidlc = load_aidlc()
FIXTURE_SKILL = Path(__file__).resolve().parent / "fixtures" / "mini-skill"


def run_cli(*argv):
    """Run main() and return (exit code, stdout, stderr)."""
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = aidlc.main(list(argv))
    return code, out.getvalue(), err.getvalue()


class TempMixin:
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


class TestArs(unittest.TestCase):
    def test_ars_bands_edges(self):
        cases = [
            ((0, 0, 0, 0, 0), (0, "near-direct")),
            ((1, 1, 1, 1, 1), (100, "full-ceremony")),
            ((1, 0, 0, 0, 0), (20, "near-direct")),
            ((1, 0, 0, 0, 0.1), (21, "focused")),
            ((0, 1, 1, 0, 0.5), (60, "standard")),
            ((0.05, 1, 1, 0, 0.5), (61, "comprehensive")),
            ((0, 1, 1, 1, 1), (80, "comprehensive")),
            ((0.05, 1, 1, 1, 1), (81, "full-ceremony")),
        ]
        for factors, expected in cases:
            with self.subTest(factors=factors):
                self.assertEqual(aidlc.ars(*factors), expected)

    def test_ars_rejects_out_of_range(self):
        for factors in [(1.01, 0, 0, 0, 0), (0, -0.1, 0, 0, 0), (0, 0, float("nan"), 0, 0)]:
            with self.subTest(factors=factors), self.assertRaises(ValueError):
                aidlc.ars(*factors)

    def test_cli_ars_prints_score_and_band(self):
        code, out, _ = run_cli("ars", "--iae", "1", "--csu", "0", "--ve", "0", "--r", "0", "--ua", "0")
        self.assertEqual((code, out), (0, "20 near-direct\n"))

    def test_cli_ars_out_of_range_is_usage_error(self):
        code, _, err = run_cli("ars", "--iae", "2", "--csu", "0", "--ve", "0", "--r", "0", "--ua", "0")
        self.assertEqual(code, 2)
        self.assertIn("[0, 1]", err)


class TestCodekb(TempMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.repo = self.root / "repo"
        write(self.repo / ".gitignore", "build/\n*.log\n")
        write(self.repo / "src" / "app.py", "print(1)\n")
        write(self.repo / "src" / "util.py", "X = 1\n")
        write(self.repo / "docs" / "notes.md", "notes\n")
        write(self.repo / "build" / "out.bin", "b\n")
        write(self.repo / "debug.log", "log\n")
        write(self.repo / "aidlc" / "audit.md", "audit\n")
        write(self.repo / ".superpowers" / "task.md", "task\n")
        write(self.repo / "node_modules" / "pkg" / "index.js", "x\n")
        write(self.repo / "__pycache__" / "m.pyc", "x\n")
        write(self.repo / ".git" / "HEAD", "ref\n")

    def test_codekb_snapshot_skips_ignored_and_keeps_sorted_keys(self):
        snapshot = aidlc.codekb_snapshot(self.repo)
        self.assertEqual(
            list(snapshot),
            [".gitignore", "docs/notes.md", "src/app.py", "src/util.py"],
        )
        self.assertTrue(all(len(digest) == 64 for digest in snapshot.values()))

    def test_codekb_diff_detects_changes(self):
        snap = self.root / "snap.json"
        snap.write_text(json.dumps(aidlc.codekb_snapshot(self.repo)), encoding="utf-8")
        write(self.repo / "src" / "app.py", "print(2)\n")
        (self.repo / "docs" / "notes.md").unlink()
        write(self.repo / "src" / "new.py", "N = 1\n")
        write(self.repo / "aidlc" / "audit.md", "changed but ignored\n")
        write(self.repo / "build" / "out.bin", "changed but ignored\n")

        changes = aidlc.codekb_diff(self.repo, snap)
        self.assertEqual(changes, {
            "added": ["src/new.py"],
            "removed": ["docs/notes.md"],
            "changed": ["src/app.py"],
        })

    def test_cli_codekb_round_trip_exit_0(self):
        snap = self.root / "out" / "snap.json"
        code, _, _ = run_cli("codekb", "snapshot", "--repo", str(self.repo), "--out", str(snap))
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(snap.read_text(encoding="utf-8")),
                         aidlc.codekb_snapshot(self.repo))

        write(self.repo / "src" / "util.py", "X = 2\n")
        code, out, _ = run_cli("codekb", "diff", "--repo", str(self.repo), "--snapshot", str(snap))
        self.assertEqual(code, 0)
        self.assertEqual(out.splitlines(), [
            "added: none",
            "removed: none",
            "changed: src/util.py",
        ])


class TestStageTable(TempMixin, unittest.TestCase):
    def setUp(self):
        super().setUp()
        self.stages = aidlc.load_stages(FIXTURE_SKILL)

    def test_table_counts_row(self):
        text = aidlc.render_stage_table(self.stages, ["full", "small"])
        lines = text.split("\n")
        self.assertTrue(text.endswith("\n"))
        self.assertEqual(lines[0], "| # | slug | phase | exec | lead | reviewer | for_each | full | small |")
        self.assertTrue(lines[1].startswith("|---|"))
        self.assertIn("| 2.1 | gamma-design | construction | CONDITIONAL | designer | | unit | E | · |", lines)
        self.assertIn("| 2.3 | delta-build | construction | ALWAYS | builder | | | E | E |", lines)
        self.assertEqual(lines[-2], "| | **count** | | | | | | 5 | 4 |")
        self.assertEqual(lines[-1], "")

    def test_cli_table_check_detects_drift_and_missing(self):
        skill = self.root / "skill"
        shutil.copytree(FIXTURE_SKILL, skill)
        expected = aidlc.render_stage_table(self.stages, ["full", "small"])
        target = skill / "references" / "stage-table.md"

        code, _, _ = run_cli("table", "--check", "--skill-dir", str(skill))
        self.assertEqual(code, 1, "missing table must fail the check")

        write(target, expected)
        code, _, _ = run_cli("table", "--check", "--skill-dir", str(skill))
        self.assertEqual(code, 0)

        write(target, expected.replace("| 3.1 |", "| 3.9 |"))
        code, _, _ = run_cli("table", "--check", "--skill-dir", str(skill))
        self.assertEqual(code, 1, "a differing table must fail the check")


class TestDoctor(TempMixin, unittest.TestCase):
    def complete_skill(self) -> Path:
        skill = self.root / "skill"
        shutil.copytree(FIXTURE_SKILL, skill)
        write(skill / "SKILL.md", "---\nname: ai-dlc\n---\n")
        write(skill / "scripts" / "aidlc.py", "")
        return skill

    def test_doctor_reports_missing_toolchain_without_failing(self):
        project = self.root / "project"
        project.mkdir()
        lines = aidlc.doctor(project, self.complete_skill())
        self.assertEqual([line for line in lines if line.startswith("ERROR")], [])
        for category in ("lint", "test", "build"):
            self.assertTrue(
                any(line.startswith(f"WARN {category}: not available") for line in lines),
                f"no WARN for {category}: {lines}",
            )

    def test_doctor_detects_package_scripts(self):
        project = self.root / "project"
        write(project / "package.json", json.dumps({"scripts": {"lint": "x", "test": "y", "build": "z"}}))
        lines = aidlc.doctor(project, self.complete_skill())
        for category in ("lint", "test", "build"):
            self.assertTrue(any(line.startswith(f"OK {category}:") for line in lines), lines)

    def test_doctor_missing_skill_file_is_error_and_exit_1(self):
        project = self.root / "project"
        project.mkdir()
        lines = aidlc.doctor(project, FIXTURE_SKILL)
        self.assertTrue(any(line.startswith("ERROR") and "SKILL.md" in line for line in lines))
        code, out, _ = run_cli("doctor", "--root", str(project), "--skill-dir", str(FIXTURE_SKILL))
        self.assertEqual(code, 1)
        self.assertIn("ERROR", out)

    def test_doctor_broken_cursor_is_warning(self):
        project = self.root / "project"
        write(project / "aidlc" / "active-space", "default\n")
        lines = aidlc.doctor(project, self.complete_skill())
        self.assertEqual([line for line in lines if line.startswith("ERROR")], [])
        self.assertTrue(any(line.startswith("WARN") and "cursor" in line for line in lines), lines)


if __name__ == "__main__":
    unittest.main()
