import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest

from codifier.cli import main


class BaselineTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        self.source = self.root / "app.py"
        self.baseline = self.root / "baseline.json"
        self.source.write_text("import os\nimport sys\n", encoding="utf-8")

    def scan(self, *args, format="json"):
        stdout, stderr = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            code = main(["scan", str(self.root), "--format", format, *args])
        return code, stdout.getvalue(), stderr.getvalue()

    def save_baseline(self):
        code, output, errors = self.scan()
        self.assertEqual((code, errors), (1, ""))
        self.baseline.write_text(output, encoding="utf-8")
        return json.loads(output)

    def test_comparison_tracks_moved_added_and_resolved_findings(self):
        original = self.save_baseline()
        self.source.write_text("\n\nimport os\nimport math\n", encoding="utf-8")
        code, output, errors = self.scan("--baseline", str(self.baseline))
        report = json.loads(output)
        self.assertEqual((code, errors), (1, ""))
        moved, added = report["findings"]
        self.assertEqual((moved["line"], moved["id"], moved["baseline_status"]),
                         (3, original["findings"][0]["id"], "existing"))
        self.assertEqual(added["baseline_status"], "new")
        resolved = report["baseline"]["resolved_findings"]
        self.assertEqual([item["id"] for item in resolved], [original["findings"][1]["id"]])
        self.assertEqual([report["baseline"][key] for key in ("new", "existing", "resolved")],
                         [1, 1, 1])
        _, terminal, _ = self.scan("--baseline", str(self.baseline), format="terminal")
        self.assertIn("1 new, 1 existing, 1 resolved", terminal)
        previous_column = original["findings"][1]["column"]
        self.assertIn(f"[resolved] app.py:2:{previous_column} F401", terminal)
        _, html, _ = self.scan("--baseline", str(self.baseline), format="html")
        self.assertIn("<h2>Resolved Findings</h2>", html)
        self.assertIn("<td>existing</td>", html)
        self.assertIn("<td>new</td>", html)

    def test_identical_repeated_findings_are_counted_separately(self):
        self.source.write_text(
            "def a():\n    import os\n\ndef b():\n    import os\n", encoding="utf-8"
        )
        original = self.save_baseline()
        self.assertEqual(len({item["id"] for item in original["findings"]}), 2)
        with self.source.open("a", encoding="utf-8") as file:
            file.write("\ndef c():\n    import os\n")
        _, output, _ = self.scan("--baseline", str(self.baseline))
        report = json.loads(output)
        self.assertEqual(report["baseline"]["existing"], 2)
        self.assertEqual(report["baseline"]["new"], 1)

    def test_incomplete_or_incompatible_baselines_are_rejected(self):
        original = self.save_baseline()
        for updates, expected in (
            ({"finding_id_version": 0}, "format is incompatible"),
            ({"scan": {"status": "incomplete"}}, "must be complete"),
            ({"findings": original["findings"] * 2}, "invalid or duplicate finding IDs"),
        ):
            with self.subTest(updates=updates):
                self.baseline.write_text(json.dumps({**original, **updates}), encoding="utf-8")
                code, output, errors = self.scan("--baseline", str(self.baseline))
                self.assertEqual((code, output), (2, ""))
                self.assertIn(expected, errors)

    def test_advisory_settings_must_match(self):
        self.save_baseline()
        code, output, errors = self.scan("--baseline", str(self.baseline), "--check-advisories")
        self.assertEqual((code, output), (2, ""))
        self.assertIn("same advisory check setting", errors)

    def test_new_findings_gate_uses_only_new_occurrences(self):
        self.save_baseline()
        args = ("--baseline", str(self.baseline), "--gate-new-findings")
        code, output, errors = self.scan(*args)
        report = json.loads(output)
        self.assertEqual((code, errors), (0, ""))
        self.assertEqual(len(report["findings"]), 2)
        self.assertEqual(report["gate"]["scope"], "new_findings")
        self.assertEqual(report["gate"]["warnings"], 0)
        self.source.write_text("import os\nimport sys\nimport math\n", encoding="utf-8")
        code, output, _ = self.scan(*args)
        report = json.loads(output)
        self.assertEqual(code, 1)
        self.assertEqual(report["gate"]["warnings"], 1)
        code, terminal, _ = self.scan(*args, format="terminal")
        self.assertEqual(code, 1)
        self.assertIn("Finding limits apply to new findings only.", terminal)

    def test_new_findings_gate_keeps_coverage_requirements(self):
        self.save_baseline()
        args = ("--baseline", str(self.baseline), "--gate-new-findings", "--min-coverage", "80")
        coverage = self.root / "coverage.xml"
        coverage.write_text('<coverage line-rate="0.5"/>', encoding="utf-8")
        code, output, _ = self.scan(*args, "--coverage", str(coverage))
        report = json.loads(output)
        self.assertEqual(code, 1)
        self.assertEqual(report["gate"]["warnings"], 0)
        self.assertIn("Minimum coverage not met", report["gate"]["failures"][0])
        code, output, errors = self.scan(*args)
        self.assertEqual((code, output), (2, ""))
        self.assertIn("must be complete", errors)

    def test_new_findings_gate_requires_a_baseline(self):
        with contextlib.redirect_stderr(io.StringIO()) as stderr:
            with self.assertRaises(SystemExit) as result:
                main(["scan", str(self.root), "--gate-new-findings"])
        self.assertEqual(result.exception.code, 2)
        self.assertIn("--gate-new-findings requires --baseline", stderr.getvalue())
