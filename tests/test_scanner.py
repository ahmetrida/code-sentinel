import contextlib
import io
from pathlib import Path
import tempfile
import unittest

from code_sentinel.cli import main
from code_sentinel.scanner import discover, scan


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

    def test_unused_import(self):
        (self.root / "app.py").write_text("import os")
        findings = scan(self.root)
        self.assertTrue(any(f["rule"] == "F401" and f["path"] == "app.py"
                            for f in findings))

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
