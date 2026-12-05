"""Repository-level checks: vendor-term scan and skill layout.

The blocklist lives only in this file, which the scan excludes.
"""
import os
import re
import unittest
from pathlib import Path
from typing import Iterator

ROOT = Path(__file__).resolve().parent.parent

VENDOR_PATTERNS = [
    r"\baws\b",
    r"amazon",
    r"azure",
    r"\bgcp\b",
    r"google cloud",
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

EXCLUDED_DIRS = {".git", ".superpowers"}
EXCLUDED_FILES = {Path("tests/test_repo.py")}
BINARY_PROBE_BYTES = 8192


def _is_binary(path: Path) -> bool:
    with open(path, "rb") as handle:
        return b"\x00" in handle.read(BINARY_PROBE_BYTES)


def iter_repo_text_files(root: Path) -> Iterator[Path]:
    """Yield text files under root, skipping excluded dirs, excluded files and binaries."""
    root = Path(root)
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(d for d in dirnames if d not in EXCLUDED_DIRS)
        for name in sorted(filenames):
            path = Path(dirpath) / name
            if path.relative_to(root) in EXCLUDED_FILES:
                continue
            if _is_binary(path):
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


class TestLayout(unittest.TestCase):
    def test_skill_dir_exists(self):
        self.assertTrue((ROOT / "skill" / "ai-dlc").is_dir())


if __name__ == "__main__":
    unittest.main()
