import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from codifier.cli import main


class ReportingCliTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "app.py"
        self.source.write_text("print(1)\n", encoding="utf-8")

    def run_scan(self, *args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(["scan", str(self.root), *map(str, args)])
        return status, stdout.getvalue(), stderr.getvalue()

    def test_coverage_threshold_boundary(self):
        coverage = self.root / "coverage.xml"
        coverage.write_text('<coverage line-rate="0.29"/>', encoding="utf-8")
        for threshold, expected_code, expected_status in (
            ("29", 0, "passed"),
            ("30", 1, "failed"),
        ):
            with self.subTest(threshold=threshold):
                code, output, errors = self.run_scan(
                    "--format", "json", "--coverage", coverage, "--min-coverage", threshold
                )
                report = json.loads(output)
                self.assertEqual((code, errors), (expected_code, ""))
                self.assertEqual(report["gate"]["status"], expected_status)
                self.assertEqual(report["coverage"], {"status": "available", "line_rate": 0.29})

    def test_missing_required_coverage_is_incomplete(self):
        code, output, errors = self.run_scan("--format", "json", "--min-coverage", "80")
        report = json.loads(output)
        self.assertEqual((code, errors), (2, ""))
        self.assertEqual(report["coverage"]["status"], "unavailable")
        self.assertEqual(report["gate"]["status"], "incomplete")
        self.assertEqual(report["scan"], {"status": "incomplete", "python_files": 1})

    def test_completed_scan_can_fail_the_gate(self):
        self.source.write_text("import os\n", encoding="utf-8")
        reason = "Warning threshold exceeded: found 1, allowed 0."
        code, terminal, errors = self.run_scan()
        self.assertEqual((code, errors), (1, ""))
        for text in ("Scan: COMPLETED", "Quality gate: FAILED", "Maximum warnings: 0", reason):
            self.assertIn(text, terminal)
        code, output, _ = self.run_scan("--format", "json")
        report = json.loads(output)
        self.assertEqual(code, 1)
        self.assertEqual(report["scan"], {"status": "completed", "python_files": 1})
        self.assertEqual(report["gate"]["failures"], [reason])
        code, html, _ = self.run_scan("--format", "html")
        self.assertEqual(code, 1)
        for text in ('class="badge completed">Completed', 'class="badge failed">Failed', reason):
            self.assertIn(text, html)

    def test_test_assertion_context_does_not_hide_other_findings(self):
        tests = self.root / "tests"
        tests.mkdir()
        (tests / "test_app.py").write_text(
            "import os\n\ndef test_example():\n    assert True\n\n"
            "def helper():\n    assert True\n", encoding="utf-8"
        )
        self.source.write_text("assert True\n", encoding="utf-8")
        code, output, errors = self.run_scan("--format", "json")
        self.assertEqual((code, errors), (1, ""))
        report = json.loads(output)
        self.assertEqual(report["finding_counts"]["by_scope"], {"production": 1, "test": 2})
        self.assertEqual(
            {(row["scope"], row["rule"], row["line"], row["evidence"]) for row in report["findings"]},
            {("production", "S101", 1, "review_needed"), ("test", "F401", 1, "review_needed"),
             ("test", "S101", 7, "review_needed")},
        )

    def test_sarif_uses_relative_encoded_locations_and_preserves_exit_codes(self):
        self.source.rename(self.root / "café example.py")
        (self.root / "café example.py").write_text("import os\n", encoding="utf-8")
        code, output, errors = self.run_scan("--format", "sarif")
        self.assertEqual((code, errors), (1, ""))
        self.assertNotIn(str(self.root), output)
        sarif = json.loads(output)
        self.assertEqual(sarif["version"], "2.1.0")
        run, = sarif["runs"]
        self.assertTrue(run["invocations"][0]["executionSuccessful"])
        result, = run["results"]
        self.assertEqual((result["ruleId"], result["level"]), ("F401", "warning"))
        self.assertEqual(result["locations"][0]["physicalLocation"], {
            "artifactLocation": {"uri": "caf%C3%A9%20example.py"},
            "region": {"startLine": 1, "startColumn": 8},
        })
        self.assertTrue(result["partialFingerprints"]["codifierFindingId/v1"])
        code, output, errors = self.run_scan("--format", "sarif", "--min-coverage", "80")
        self.assertEqual((code, errors), (2, ""))
        self.assertFalse(json.loads(output)["runs"][0]["invocations"][0]["executionSuccessful"])

    def test_scan_without_supported_files_cannot_pass(self):
        self.source.unlink()
        for filename in (None, "app.js"):
            with self.subTest(filename=filename):
                if filename is not None:
                    (self.root / filename).write_text("console.log(1)", encoding="utf-8")
                code, output, errors = self.run_scan("--format", "json")
                report = json.loads(output)
                self.assertEqual((code, errors), (2, ""))
                self.assertEqual(report["scan"], {"status": "unsupported", "python_files": 0})
                self.assertEqual(report["gate"]["status"], "incomplete")
                self.assertIn("No supported Python files", report["gate"]["failures"][0])

    def test_unsupported_scan_skips_advisory_lookup(self):
        self.source.unlink()
        (self.root / "requirements.txt").write_text("example==1.0\n", encoding="utf-8")
        with patch("codifier.cli.check_advisories") as lookup:
            code, output, _ = self.run_scan("--format", "json", "--check-advisories")
        self.assertEqual(code, 2)
        self.assertEqual(json.loads(output)["advisory_check"]["status"], "not_run")
        lookup.assert_not_called()

    def test_invalid_coverage_returns_error(self):
        coverage = self.root / "coverage.xml"
        for contents in ('<coverage line-rate="nan"/>', "<coverage", "<coverage/>"):
            with self.subTest(contents=contents):
                coverage.write_text(contents, encoding="utf-8")
                code, output, errors = self.run_scan("--coverage", coverage)
                self.assertEqual((code, output), (2, ""))
                self.assertIn("Scan incomplete", errors)

    def test_oversized_coverage_returns_error(self):
        coverage = self.root / "coverage.xml"
        coverage.write_text('<coverage line-rate="0.29"/>', encoding="utf-8")
        with patch("codifier.coverage.MAX_BYTES", 16):
            code, output, errors = self.run_scan("--coverage", coverage)
        self.assertEqual((code, output), (2, ""))
        self.assertIn("Coverage report exceeds size limit", errors)

    def test_missing_coverage_file_explains_how_to_continue(self):
        code, output, errors = self.run_scan("--coverage", self.root / "missing.xml")
        self.assertEqual((code, output), (2, ""))
        self.assertIn("Check the --coverage path or generate the XML first", errors)

    def test_report_overview_shares_counts_and_provenance(self):
        self.source.write_text("import os\nassert True\n", encoding="utf-8")
        git_values = ["a" * 40, "topic/<example>"]
        with patch("codifier.provenance._git_value", side_effect=git_values * 2):
            code, output, errors = self.run_scan("--format", "json")
            _, html, _ = self.run_scan("--format", "html")
        self.assertEqual((code, errors), (1, ""))
        report = json.loads(output)
        self.assertEqual(report["finding_counts"], {
            "total": 2, "by_category": {"maintainability": 1, "security": 1},
            "by_scope": {"production": 2},
            "by_severity": {"warning": 2},
        })
        metadata = report["metadata"]
        self.assertEqual(metadata["project"], self.root.name)
        self.assertEqual(metadata["git"], {"branch": "topic/<example>", "commit": "a" * 40})
        self.assertTrue(metadata["versions"]["python"])
        self.assertTrue(metadata["started_at"].endswith("+00:00"))
        self.assertGreaterEqual(metadata["duration_seconds"], 0)
        self.assertIn(">2 current findings</span>", html)
        self.assertIn("topic/&lt;example&gt;", html)
        self.assertIn('<use href="#icon-code-logo">', html)
        self.assertIn('href="https://github.com/ahmetrida/codifier" rel="noreferrer">Codifier On GitHub', html)

    def test_report_without_git_metadata_still_completes(self):
        with patch("codifier.provenance._git_value", return_value=None):
            code, output, errors = self.run_scan("--format", "json")
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(json.loads(output)["metadata"]["git"], {"branch": None, "commit": None})

    def test_subprocess_findings_have_distinct_guidance(self):
        self.source.write_text(
            'import subprocess\n\ndef inspect(path):\n    subprocess.run(["tool", path])\n',
            encoding="utf-8",
        )
        code, output, errors = self.run_scan("--format", "json")
        self.assertEqual((code, errors), (1, ""))
        findings = {finding["rule"]: finding for finding in json.loads(output)["findings"]}
        self.assertEqual(findings["S603"]["line"], findings["S607"]["line"])
        self.assertIn("validate inputs", findings["S603"]["suggested_action"])
        self.assertIn("trusted absolute path", findings["S607"]["suggested_action"])
        self.assertNotEqual(findings["S603"]["documentation_url"], findings["S607"]["documentation_url"])
        _, summary, _ = self.run_scan()
        self.assertNotIn("S603", summary)
        _, terminal, _ = self.run_scan("--verbose")
        self.assertIn(findings["S603"]["suggested_action"], terminal)
        _, html, _ = self.run_scan("--format", "html")
        self.assertIn(f'href="{findings["S607"]["documentation_url"]}"', html)

    def test_finding_threshold(self):
        (self.root / "app.py").write_text("import os\n", encoding="utf-8")
        code, output, _ = self.run_scan("--format", "json", "--max-warnings", "1")
        report = json.loads(output)
        self.assertEqual(code, 0)
        self.assertEqual(report["gate"]["warnings"], 1)
        self.assertEqual(report["findings"][0]["rule"], "F401")

    def test_invalid_dependency_declarations_return_error(self):
        manifest = self.root / "pyproject.toml"
        for contents in (
            'project = "invalid"',
            '[project]\noptional-dependencies = []',
            '[project]\ndependencies = "example"',
            "[project]\ndependencies = [42]",
        ):
            with self.subTest(contents=contents):
                manifest.write_text(contents, encoding="utf-8")
                code, output, errors = self.run_scan("--format", "json")
                self.assertEqual((code, output), (2, ""))
                self.assertIn("pyproject.toml", errors)

    def test_html_escapes_report_and_redacts_direct_url(self):
        (self.root / "pyproject.toml").write_text(
            '[project.optional-dependencies]\n"<script>" = '
            '["example @ https://example.com/private-token"]\n',
            encoding="utf-8",
        )
        output_path = self.root / "report.html"
        self.assertEqual(self.run_scan("--format", "html", "--output", output_path), (0, "", ""))
        report = output_path.read_text(encoding="utf-8")
        self.assertIn("<title>Codifier | Scan Report</title>", report)
        self.assertIn("&lt;script&gt;", report)
        self.assertNotIn("<script>", report)
        self.assertEqual(report.count('<script type="text/javascript">'), 1)
        self.assertNotIn("private-token", report)
        code, output, _ = self.run_scan("--format", "html", "--output", output_path)
        self.assertEqual((code, output), (2, ""))
        self.assertEqual(output_path.read_text(encoding="utf-8"), report)
