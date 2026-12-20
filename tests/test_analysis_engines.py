import tempfile
import unittest
from pathlib import Path

from code_sentinel.dependencies import inventory
from code_sentinel.duplication import detect_duplicates
from code_sentinel.scanner import scan


class AnalysisTests(unittest.TestCase):
    def test_duplicate_blocks(self):
        data = b"print(1)\n" * 30
        self.assertTrue(detect_duplicates([("a.py", data), ("b.py", data)]))
        self.assertEqual(detect_duplicates([("a.py", b"print(1)")]), [])

    def test_inventory(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            (root / "pyproject.toml").write_text('[project]\ndependencies = ["ruff>=0.11"]\n')
            (root / "requirements.txt").write_text("# comment\nrequests==2.32.0\n")
            self.assertEqual([item["requirement"] for item in inventory(root)],
                             ["ruff>=0.11", "requests==2.32.0"])

    def test_security_and_complexity(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            code = "def check(x):\n" + "".join(
                f"    if x == {i}:\n        print(x)\n" for i in range(12)
            ) + "    assert x\n"
            (root / "app.py").write_text(code)
            rules = {finding["rule"] for finding in scan(root)}
            self.assertTrue({"C901", "S101"}.issubset(rules))
