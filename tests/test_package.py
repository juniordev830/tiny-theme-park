"""Protect the complete, reproducible source package."""
import hashlib
import io
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile

from scripts.package_candidate import build, FILES, PREFIX, ROOT


class PackageTests(unittest.TestCase):
    def test_manifest_contains_all_versioned_sources(self):
        if (ROOT / ".git").exists():
            tracked = subprocess.check_output(["git", "ls-files"], cwd=ROOT, text=True).splitlines()
            self.assertEqual(set(tracked), set(FILES))

    def test_reproducible_archive_integrity_and_extracted_cli(self):
        contents = build()
        self.assertEqual(contents, build())
        with tempfile.TemporaryDirectory() as scratch:
            with ZipFile(io.BytesIO(contents)) as archive:
                self.assertIsNone(archive.testzip())
                self.assertEqual(set(archive.namelist()),
                                 {f"{PREFIX}/{name}" for name in (*FILES, "SHA256SUMS")})
                archive.extractall(scratch)
            root = Path(scratch) / PREFIX
            for line in (root / "SHA256SUMS").read_text().splitlines():
                digest, name = line.split("  ", 1)
                self.assertEqual(hashlib.sha256((root / name).read_bytes()).hexdigest(), digest)
                self.assertEqual((root / name).read_bytes(), (ROOT / name).read_bytes())
            snapshot = Path(scratch) / "park.json"
            subprocess.run([sys.executable, "core.py", "--save", str(snapshot)],
                           cwd=root, capture_output=True, check=True, timeout=5)
            self.assertIn("E+A.....", subprocess.check_output(
                [sys.executable, "core.py", "--load", str(snapshot), "--map"],
                cwd=root, text=True, timeout=5))
            rebuilt = Path(scratch) / "rebuilt.zip"
            subprocess.run([sys.executable, "scripts/package_candidate.py", str(rebuilt)],
                           cwd=root, capture_output=True, check=True, timeout=5)
            self.assertEqual(rebuilt.read_bytes(), contents)
            result = subprocess.run([sys.executable, "scripts/package_candidate.py", str(rebuilt)],
                                    cwd=root, capture_output=True, timeout=5)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(rebuilt.read_bytes(), contents)


if __name__ == "__main__":
    unittest.main()
