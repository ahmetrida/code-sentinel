"""Command-line entry point."""
import argparse
from pathlib import Path
import subprocess
import sys

from .scanner import scan
from .dependencies import inventory

def main(argv=None):
    parser = argparse.ArgumentParser(prog="code-sentinel")
    commands = parser.add_subparsers(dest="command", required=True)
    command = commands.add_parser("scan", help="Analyse Python sources")
    command.add_argument("root", type=Path)
    args = parser.parse_args(argv)
    try:
        findings = scan(args.root)
        dependencies = inventory(args.root.resolve(strict=True))
    except (OSError, ValueError, RuntimeError, subprocess.SubprocessError) as error:
        print(f"Scan incomplete: {error}", file=sys.stderr)
        return 2
    for finding in findings:
        print(f"{finding['path']}:{finding['line']}:{finding['column']} {finding['rule']} {finding['message']}")
    print(f"{len(findings)} finding(s)")
    print(f"{len(dependencies)} declared dependency entry(s)")
    for entry in dependencies:
        print(f"{entry['manifest']} [{entry['group']}]: {entry['requirement']!r}")
    return int(bool(findings))

if __name__ == "__main__":
    raise SystemExit(main())
