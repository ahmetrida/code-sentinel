import contextlib
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from urllib.error import URLError

from codifier.cli import main


class AdvisoryTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)
        (self.root / "app.py").write_text("print(1)\n", encoding="utf-8")
        self.requirements = self.root / "requirements.txt"
        self.lookup = self.enterContext(patch("codifier.advisories.urlopen"))

    def run_scan(self, *args):
        stdout = io.StringIO()
        stderr = io.StringIO()
        with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
            status = main(["scan", str(self.root), "--format", "json", *args])
        output = stdout.getvalue()
        return status, json.loads(output) if output else None, stderr.getvalue()

    def respond(self, results):
        self.lookup.return_value = io.BytesIO(json.dumps({"results": results}).encode())

    def test_default_scan_stays_offline(self):
        self.requirements.write_text("example==1.0\n", encoding="utf-8")
        code, report, _ = self.run_scan()
        self.assertEqual(code, 0)
        self.assertEqual(report["advisory_check"]["status"], "disabled")
        self.lookup.assert_not_called()

    def test_deduplicated_pins_become_gate_warnings(self):
        self.requirements.write_text(
            'Some_Package==1.0 # pinned\nsome-package==1.0; python_version >= "3.11"\n',
            encoding="utf-8",
        )
        self.respond([{"vulns": [{"id": "GHSA-demo"}]}])
        code, report, _ = self.run_scan("--check-advisories")
        self.assertEqual(code, 1)
        self.assertEqual(report["advisory_check"], {"status": "complete", "checked": 1, "skipped": 0})
        self.assertEqual([finding["rule"] for finding in report["findings"]], ["GHSA-demo"])
        self.assertEqual(report["gate"]["warnings"], 1)
        payload = json.loads(self.lookup.call_args.args[0].data)
        self.assertEqual(payload, {
            "queries": [{"package": {"name": "some-package", "ecosystem": "PyPI"}, "version": "1.0"}]
        })

    def test_duplicate_advisory_across_manifests_counts_once(self):
        self.requirements.write_text("example==1.0\n", encoding="utf-8")
        (self.root / "pyproject.toml").write_text(
            '[project]\ndependencies = ["example==1.0"]\n', encoding="utf-8"
        )
        self.respond([{"vulns": [{"id": "GHSA-demo"}, {"id": "GHSA-demo"}, {"id": "PYSEC-demo"}]}])
        code, report, _ = self.run_scan("--check-advisories")
        self.assertEqual(code, 1)
        self.lookup.assert_called_once()
        self.assertEqual(report["gate"]["warnings"], 2)
        self.assertEqual({finding["rule"] for finding in report["findings"]}, {"GHSA-demo", "PYSEC-demo"})
        for finding in report["findings"]:
            self.assertEqual(finding["path"], "pyproject.toml")
            self.assertEqual(finding["related_paths"], ["requirements.txt"])
            self.assertTrue(finding["documentation_url"].endswith(finding["rule"]))

    def test_partial_lookup_omits_unpinned_and_direct_urls(self):
        self.requirements.write_text(
            "checked==1.0\nranged>=1\nwildcard==1.*\ndirect @ https://example.com/private\n",
            encoding="utf-8",
        )
        self.respond([{}])
        code, report, _ = self.run_scan("--check-advisories")
        self.assertEqual(code, 2)
        self.assertEqual(report["advisory_check"], {"status": "partial", "checked": 1, "skipped": 3})
        self.assertEqual(report["gate"]["status"], "incomplete")
        self.assertNotIn(b"private", self.lookup.call_args.args[0].data)

    def test_no_pins_skips_network(self):
        self.requirements.write_text("example>=1\n", encoding="utf-8")
        code, report, _ = self.run_scan("--check-advisories")
        self.assertEqual(code, 2)
        self.assertEqual(report["advisory_check"]["status"], "unavailable")
        self.lookup.assert_not_called()

    def test_no_declarations_reports_no_inputs_without_querying_osv(self):
        code, report, _ = self.run_scan("--check-advisories")
        self.assertEqual(code, 0)
        self.assertEqual(report["advisory_check"], {"status": "no_inputs", "checked": 0, "skipped": 0})
        self.lookup.assert_not_called()

    def test_truncated_and_invalid_responses_make_scan_incomplete(self):
        self.requirements.write_text("example==1.0\n", encoding="utf-8")
        for results in ([], [{"next_page_token": "more"}], [{"vulns": [{"id": "<script>"}]}]):
            with self.subTest(results=results):
                self.respond(results)
                code, report, errors = self.run_scan("--check-advisories")
                self.assertEqual((code, report), (2, None))
                self.assertIn("invalid or incomplete advisory response", errors)

    def test_service_failure_makes_scan_incomplete(self):
        self.requirements.write_text("example==1.0\n", encoding="utf-8")
        self.lookup.side_effect = URLError("offline")
        code, report, errors = self.run_scan("--check-advisories")
        self.assertEqual((code, report), (2, None))
        self.assertIn("OSV advisory lookup failed", errors)
