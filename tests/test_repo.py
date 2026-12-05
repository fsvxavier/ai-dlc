"""Repository-level checks: vendor-term scan and skill layout.

The blocklist lives only in this file, which the scan excludes.
"""
import os
import re
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Iterator, List

ROOT = Path(__file__).resolve().parent.parent

VENDOR_PATTERNS = [
    r"\baws\b",
    r"amazon",
    r"azure",
    r"\bgcp\b",
    r"google cloud",
    r"\bgoogle\b",
    r"bicep",
    r"alibaba",
    r"oracle cloud",
    r"cloudwatch",
    r"cloudformation",
    r"bedrock",
    r"x-ray",
    r"\bssm\b",
    r"\barn\b",
    r"\bcdk\b",
    r"iam role",
]

# Fallback (no .git): directories never worth scanning.
FALLBACK_EXCLUDED_DIRS = {
    ".git",
    ".superpowers",
    "__pycache__",
    ".venv",
    "venv",
    ".pytest_cache",
}
# Fallback: path prefixes (relative to root, as tuples of parts) never scanned.
FALLBACK_EXCLUDED_PREFIXES = [("evals", "runs"), ("plugins", "ai-dlc", "skills", "ai-dlc", "evals", "runs")]

EXCLUDED_FILES = {Path("tests/test_repo.py")}
BINARY_PROBE_BYTES = 8192


def _is_binary(path: Path) -> bool:
    with open(path, "rb") as handle:
        return b"\x00" in handle.read(BINARY_PROBE_BYTES)


def _has_excluded_prefix(parts: tuple) -> bool:
    return any(tuple(parts[: len(prefix)]) == prefix for prefix in FALLBACK_EXCLUDED_PREFIXES)


def _git_tracked_files(root: Path) -> List[Path]:
    """Paths (relative to root) of files tracked by git."""
    out = subprocess.run(
        ["git", "-C", str(root), "ls-files", "-z"],
        check=True,
        capture_output=True,
    ).stdout
    return [Path(os.fsdecode(raw)) for raw in out.split(b"\0") if raw]


def _walk_files(root: Path) -> List[Path]:
    """Paths (relative to root) of every file under root, minus fallback exclusions."""
    found = []
    for dirpath, dirnames, filenames in os.walk(root):
        rel_dir = Path(dirpath).relative_to(root)
        dirnames[:] = sorted(
            d
            for d in dirnames
            if d not in FALLBACK_EXCLUDED_DIRS
            and not _has_excluded_prefix((rel_dir / d).parts)
        )
        for name in sorted(filenames):
            found.append(rel_dir / name)
    return found


def iter_repo_text_files(root: Path) -> Iterator[Path]:
    """Yield text files under root, skipping excluded paths, excluded files and binaries.

    In a git repository only tracked files are yielded (git-ignored and untracked
    content such as evals/runs transcripts or virtualenvs is never scanned).
    Outside a git repository, os.walk is used with the FALLBACK_* exclusions.
    """
    root = Path(root)
    if (root / ".git").exists():
        candidates = _git_tracked_files(root)
    else:
        candidates = _walk_files(root)
    for rel in candidates:
        if rel in EXCLUDED_FILES or _has_excluded_prefix(rel.parts):
            continue
        path = root / rel
        if not path.is_file() or _is_binary(path):
            continue
        yield path


class TestNoVendorTerms(unittest.TestCase):
    def test_no_vendor_terms(self):
        compiled = [re.compile(p, re.IGNORECASE) for p in VENDOR_PATTERNS]
        findings = []
        for path in iter_repo_text_files(ROOT):
            rel = path.relative_to(ROOT).as_posix()
            text = path.read_text(encoding="utf-8", errors="replace")
            for lineno, line in enumerate(text.splitlines(), start=1):
                for rx in compiled:
                    for match in rx.finditer(line):
                        findings.append(f"{rel}:{lineno}:{match.group(0)}")
        if findings:
            self.fail("vendor terms found (file:line:term):\n" + "\n".join(findings))


class TestIterRepoTextFiles(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def _write(self, rel: str, data: bytes):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def _yielded(self) -> List[str]:
        return sorted(p.relative_to(self.root).as_posix() for p in iter_repo_text_files(self.root))

    def test_fallback_skips_evals_runs_and_binaries(self):
        self._write("a.md", b"hello\n")
        self._write("evals/keep.md", b"kept\n")
        self._write("evals/runs/2026-12-05/transcript.md", b"run output\n")
        self._write("bin.dat", b"\x00\x01\x02")
        self.assertEqual(self._yielded(), ["a.md", "evals/keep.md"])

    def test_git_repo_yields_only_tracked_text_files(self):
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        self._write("tracked.md", b"tracked\n")
        self._write("tracked.bin", b"\x00\x01")
        self._write("untracked.md", b"not added\n")
        self._write("evals/runs/transcript.md", b"run output\n")
        subprocess.run(
            ["git", "-C", str(self.root), "add", "tracked.md", "tracked.bin"],
            check=True,
        )
        self.assertEqual(self._yielded(), ["tracked.md"])


class TestLayout(unittest.TestCase):
    def test_skill_dir_exists(self):
        self.assertTrue((ROOT / "plugins" / "ai-dlc" / "skills" / "ai-dlc").is_dir())


if __name__ == "__main__":
    unittest.main()
