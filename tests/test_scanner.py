import contextlib
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from codifier.cli import main
from codifier.scanner import RUFF_MODULE, _ruff_command, discover, scan


class ScannerTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name).resolve()

    def test_discovery_excludes_virtual_environments(self):
        (self.root / ".venv").mkdir()
        (self.root / ".venv" / "ignored.py").write_text("import os")
        source = self.root / "app.py"
        source.write_text("print(1)")
        (self.root / "notes.txt").write_text("import os")
        self.assertEqual(list(discover(self.root)), [source])

    def test_clean_source(self):
        (self.root / "app.py").write_text("print(1)")
        self.assertEqual(scan(self.root), [])

    def test_discovery_skips_external_symlink(self):
        with tempfile.TemporaryDirectory() as external:
            target = Path(external) / "external.py"
            target.write_text("import os", encoding="utf-8")
            try:
                (self.root / "linked.py").symlink_to(target)
            except OSError as error:
                if getattr(error, "winerror", None) == 1314:
                    self.skipTest("Creating symlinks requires privileges on this runner")
                raise
            self.assertEqual(list(discover(self.root)), [])

    def test_syntax_error_is_a_finding(self):
        (self.root / "broken.py").write_text("def broken(:\n", encoding="utf-8")
        finding = scan(self.root)[0]
        self.assertEqual(finding["rule"], "invalid-syntax")
        self.assertEqual(finding["severity"], "error")
        self.assertEqual((finding["path"], finding["line"]), ("broken.py", 1))

    def test_source_size_limit(self):
        (self.root / "app.py").write_bytes(b"print(1)")
        with patch("codifier.scanner.MAX_BYTES", 7):
            with self.assertRaisesRegex(ValueError, "Source exceeds size limit"):
                scan(self.root)

    def test_source_count_limit(self):
        (self.root / "app.py").write_bytes(b"print(1)")
        with patch("codifier.scanner.MAX_FILES", 0):
            with self.assertRaisesRegex(ValueError, "Source count exceeds scan limit"):
                scan(self.root)

    def test_unused_import(self):
        (self.root / "app.py").write_text("import os")
        findings = scan(self.root)
        self.assertTrue(any(f["rule"] == "F401" and f["path"] == "app.py"
                            for f in findings))

    def test_direct_ruff_matches_module_launcher(self):
        (self.root / "app.py").write_text("import os\n", encoding="utf-8")
        (self.root / "broken.py").write_text("def broken(:\n", encoding="utf-8")
        command = _ruff_command()
        if command == RUFF_MODULE:
            self.skipTest("Installed Ruff does not expose a native launcher")
        actual = scan(self.root)
        with patch("codifier.scanner._ruff_command", return_value=RUFF_MODULE):
            self.assertEqual(actual, scan(self.root))

    def test_ruff_discovery_failure_uses_module_launcher(self):
        with patch("codifier.scanner.subprocess.run",
                   side_effect=subprocess.CalledProcessError(1, "ruff discovery")):
            self.assertEqual(_ruff_command(), RUFF_MODULE)

    def test_invalid_root(self):
        with contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(main(["scan", str(self.root / "missing")]), 2)

    def test_target_code_is_not_executed(self):
        (self.root / "app.py").write_text("raise RuntimeError('never execute')")
        self.assertEqual(scan(self.root), [])

    def test_cli_exit_codes(self):
        source = self.root / "app.py"
        with contextlib.redirect_stdout(io.StringIO()):
            source.write_text("print(1)")
            self.assertEqual(main(["scan", str(self.root)]), 0)
            source.write_text("import os")
            self.assertEqual(main(["scan", str(self.root)]), 1)


if __name__ == "__main__":
    unittest.main()
