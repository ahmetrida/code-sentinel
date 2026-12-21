import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from codifier.cli import main


class ProjectSettingsTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.manifest = self.root / "pyproject.toml"
        (self.root / "app.py").write_text("import os\nassert True\n", encoding="utf-8")

    def scan(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(["scan", str(self.root), "--format", "json", *args])
        output = stdout.getvalue()
        return code, json.loads(output) if output else None, stderr.getvalue()

    def test_config_uses_exact_exclusions_and_selects_rules(self):
        nested = self.root / "src"
        nested.mkdir()
        (nested / "ignored.py").write_text("import json\n", encoding="utf-8")
        (nested / "other.py").write_text("import pathlib\n", encoding="utf-8")
        generated = self.root / "generated"
        generated.mkdir()
        (generated / "broken.py").write_text("def broken(:\n", encoding="utf-8")
        self.manifest.write_text(
            '[project]\ndependencies = ["example==1.0"]\n'
            '[tool.codifier]\nexclude = ["src/ignored.py", "generated"]\nselect = ["F401"]\nmax_warnings = 2\n',
            encoding="utf-8",
        )
        code, report, errors = self.scan()
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(report["scan"]["python_files"], 2)
        self.assertEqual([(item["path"], item["rule"]) for item in report["findings"]],
                         [("app.py", "F401"), ("src/other.py", "F401")])
        self.assertEqual(report["scan_scope"],
                         {"exclude": ["generated", "src/ignored.py"], "select": ["F401"]})
        self.assertEqual(report["dependencies"][0]["requirement"], "example==1.0")
        code, report, _ = self.scan("--max-warnings", "0")
        self.assertEqual(code, 1)
        self.assertEqual(report["thresholds"]["max_warnings"], 0)

    def test_configured_coverage_can_be_overridden(self):
        coverage = self.root / "coverage.xml"
        coverage.write_text('<coverage line-rate="0.5"/>', encoding="utf-8")
        self.manifest.write_text("[tool.codifier]\nmax_warnings = 2\nmin_coverage = 80\n", encoding="utf-8")
        code, _, _ = self.scan("--coverage", str(coverage))
        self.assertEqual(code, 1)
        code, report, _ = self.scan("--coverage", str(coverage), "--min-coverage", "50")
        self.assertEqual(code, 0)
        self.assertEqual(report["thresholds"]["min_coverage"], 50)

    def test_invalid_project_options_stop_the_scan(self):
        for setting in ('exclude = ["../outside.py"]', "select = []", "max_errors = true",
                        "min_coverage = inf", "unknown = 1"):
            with self.subTest(setting=setting):
                self.manifest.write_text(f"[tool.codifier]\n{setting}\n", encoding="utf-8")
                code, report, errors = self.scan()
                self.assertEqual((code, report), (2, None))
                self.assertIn("codifier", errors)

    def test_baseline_requires_matching_scope(self):
        _, report, _ = self.scan()
        baseline = self.root / "baseline.json"
        baseline.write_text(json.dumps(report), encoding="utf-8")
        self.manifest.write_text('[tool.codifier]\nexclude = ["generated"]\n', encoding="utf-8")
        code, report, errors = self.scan("--baseline", str(baseline))
        self.assertEqual((code, report), (2, None))
        self.assertIn("same file exclusions and Ruff rule selection", errors)
