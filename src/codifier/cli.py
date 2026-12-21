"""Command-line entry point."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
import subprocess
import sys
from time import perf_counter

from .advisories import check_advisories
from .baseline import compare_findings, load_baseline
from .coverage import read_coverage
from .dependencies import inventory, read_project_manifest
from .gates import evaluate
from .provenance import scan_provenance
from .reporting import make_report, render_html, render_json, render_terminal
from .sarif import render_sarif
from .scanner import scan_project
from .settings import project_settings
from .viewer import view_report

RENDERERS = {
    "terminal": render_terminal, "json": render_json, "html": render_html, "sarif": render_sarif,
}
EXIT_CODES = {"passed": 0, "failed": 1, "incomplete": 2}

def main(argv=None):
    parser = argparse.ArgumentParser(prog="codifier")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("scan", help="Analyse Python sources")
    command.add_argument("root", type=Path)
    command.add_argument("--format", choices=RENDERERS, default="terminal")
    command.add_argument("--output", type=Path, help="Write to a new file instead of stdout")
    command.add_argument("--coverage", type=Path, help="Import an existing coverage XML report")
    command.add_argument("--max-errors", type=int)
    command.add_argument("--max-warnings", type=int)
    command.add_argument("--min-coverage", type=float, help="Require this line coverage percentage")
    command.add_argument("--check-advisories", action="store_true",
                         help="Send exact PyPI package pins to OSV for advisory checks")
    command.add_argument("--baseline", type=Path, help="Compare findings with a saved JSON report")
    command.add_argument("--gate-new-findings", action="store_true",
                         help="Apply finding limits only to new findings in a baseline comparison")
    verbosity = command.add_mutually_exclusive_group()
    verbosity.add_argument("--verbose", action="store_true", help="Show scan progress on stderr and expand terminal details")
    verbosity.add_argument("--quiet", action="store_true", help="Suppress the default terminal report")
    viewer = commands.add_parser("view", help="Serve one saved HTML report on loopback")
    viewer.add_argument("report", type=Path)
    viewer.add_argument("--port", type=int, default=0, help="Local port (default: choose an available port)")
    args = parser.parse_args(argv)
    if args.command == "view":
        try:
            view_report(args.report, args.port)
        except (OSError, ValueError) as error:
            print(f"Report viewer: {error}", file=sys.stderr)
            return 2
        return 0
    if args.gate_new_findings and args.baseline is None:
        command.error("--gate-new-findings requires --baseline")
    try:
        started = datetime.now(timezone.utc)
        clock = perf_counter()
        baseline = load_baseline(args.baseline) if args.baseline is not None else None
        root = args.root.resolve(strict=True)
        manifest = read_project_manifest(root)
        scope, thresholds = project_settings(manifest)
        for key in thresholds:
            override = getattr(args, key)
            if override is not None:
                thresholds[key] = override
        coverage = read_coverage(args.coverage)
        if args.verbose:
            print("Analysing Python files with Ruff and duplicate detection.", file=sys.stderr)
        findings, python_files = scan_project(root, excluded_paths=scope["exclude"], select=scope["select"])
        if args.verbose:
            print(f"Analysed {python_files} Python file(s). Checking report inputs.", file=sys.stderr)
        dependencies = inventory(root, project_manifest=manifest)
        advisory_check = None
        if args.check_advisories and python_files:
            advisory_findings, advisory_check = check_advisories(dependencies)
            findings.extend(advisory_findings)
        gate = evaluate(findings, coverage, **thresholds)
        if advisory_check and advisory_check["status"] in {"partial", "unavailable"}:
            gate["status"] = "incomplete"
            gate["failures"].append(
                f"Advisory checks skipped {advisory_check['skipped']} declaration(s) "
                "without a supported exact PyPI version."
            )
        scan_status = "incomplete" if gate["status"] == "incomplete" else "completed"
        if not python_files:
            scan_status = "unsupported"
            gate["status"] = "incomplete"
            gate["failures"].insert(0, "No supported Python files were found in the scan folder.")
            if args.check_advisories:
                advisory_check = {"status": "not_run", "checked": 0, "skipped": 0}
        scan_summary = {"status": scan_status, "python_files": python_files}
        report = make_report(findings, dependencies, coverage, gate, thresholds,
                             scan_summary, advisory_check)
        report["scan_scope"] = scope
        report["metadata"] = scan_provenance(root)
        report["metadata"]["started_at"] = started.isoformat(timespec="seconds")
        report["metadata"]["duration_seconds"] = round(perf_counter() - clock, 3)
        if baseline is not None:
            if args.verbose:
                print("Comparing findings with the saved baseline.", file=sys.stderr)
            report["baseline"] = compare_findings(report, baseline)
        if args.gate_new_findings:
            new_findings = [
                item for item in report["findings"] if item["baseline_status"] == "new"
            ]
            gate = evaluate(new_findings, coverage, **thresholds)
            gate["scope"] = "new_findings"
            report["gate"] = gate
        if args.verbose:
            print(f"Scan {scan_status}. Quality gate {gate['status']}.", file=sys.stderr)
        if not (args.quiet and args.format == "terminal" and args.output is None):
            renderer = RENDERERS[args.format]
            rendered = renderer(report, details=args.verbose) if args.format == "terminal" else renderer(report)
            if args.output is None:
                sys.stdout.write(rendered)
            else:
                with args.output.open("x", encoding="utf-8", newline="\n") as stream:
                    stream.write(rendered)
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Scan incomplete: {error}", file=sys.stderr)
        return 2
    return EXIT_CODES[gate["status"]]

if __name__ == "__main__":
    raise SystemExit(main())
