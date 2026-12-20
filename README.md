# Code Sentinel

Local-first code quality scans for Python projects. Get actionable findings in the terminal, JSON, or a standalone HTML report.

[![Latest Release](https://img.shields.io/github/v/release/ahmetrida/code-sentinel?label=release)](https://github.com/ahmetrida/code-sentinel/releases/latest)
[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB)](#quick-start)
[![Python Scanner Tests](https://github.com/ahmetrida/code-sentinel/actions/workflows/python-tests.yml/badge.svg?branch=main)](https://github.com/ahmetrida/code-sentinel/actions/workflows/python-tests.yml)
[![MIT Licence](https://img.shields.io/badge/Licence-MIT-blue)](LICENSE)

## Quick Start

Install the release with Python 3.11 or later, then run these commands from a project directory.

```sh
python -m pip install https://github.com/ahmetrida/code-sentinel/releases/download/v0.1.0/code_sentinel-0.1.0-py3-none-any.whl
code-sentinel scan .
code-sentinel scan . --format html --output report.html
```

Open `report.html` in a browser. For automation, use `--format json`. Reports go to stdout by default. Pass `--output` to write a new file.

## What It Checks

| Area | Checks |
| --- | --- |
| Python Code | Syntax errors, selected Ruff bug and security rules, unused imports, and complexity |
| Duplication | Repeated blocks of 50 significant tokens |
| Dependencies | Root manifest inventory and optional OSV checks for exact PyPI pins |
| Coverage | Aggregate line coverage from an existing XML report |

Default scans run offline and read project files without executing them.

## Quality Gates

Scans allow zero errors and warnings by default. Set `--max-errors` or `--max-warnings` to adjust those limits. Use `--coverage coverage.xml --min-coverage 80` to require at least 80% line coverage.

| Exit Code | Result |
| --- | --- |
| `0` | Gate passed |
| `1` | Gate failed |
| `2` | Scan incomplete or invocation invalid |

## Dependency Advisories

```sh
code-sentinel scan . --check-advisories
```

This option sends package names and exact `==` pins from root manifests to the [Public OSV API](https://google.github.io/osv.dev/api/). Use it only with declarations that can be shared. Matches count as warnings. Skipped declarations or a failed lookup make the scan incomplete.

## Development

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

[Technical Specification](docs/design.md) · [Changelog](CHANGELOG.md) · [Licence](LICENSE)
