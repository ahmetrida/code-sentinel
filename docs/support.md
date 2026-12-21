# Supported Features And Limits

This page describes Codifier v0.3.1. For the latest stable version, see the [Release Notes](https://github.com/ahmetrida/codifier/releases/latest).

## Best Fit

Use Codifier on small Python projects that fit the scan limits below. Examples include learning exercises, scripts, command-line tools, libraries, and the Python part of a small web app or API. It can check ordinary Python files in frameworks such as Flask, Django, and FastAPI. It does not understand framework-specific behavior, templates, or routes at runtime.

It scans files ending in `.py`, including Python tests written as `.py` files. In a mixed-language project it checks only those files. JavaScript, TypeScript, Java, C, C++, other languages, Jupyter notebooks (`.ipynb`), and Python stub files (`.pyi`) are unsupported.

Run the CLI with Python 3.11 or newer. Project CI runs on Linux, macOS, and Windows with Python 3.11.

## What Works Today

| Area | Available | Limits |
| --- | --- | --- |
| Reliability | Syntax errors, unused imports, and selected Python checks from Ruff | Ruff runs in isolation. Codifier defaults to the `E9`, `F`, `C90`, and `S` rule families. Configure a different selection in `[tool.codifier]`. Other Ruff settings are ignored. |
| Complexity | Flags functions that exceed Ruff's default complexity threshold | The threshold for a function uses Ruff's default. The CLI can control how many warnings are allowed overall. |
| Repeated Code | Compares exact blocks of 50 significant code tokens | Checks fixed, non-overlapping blocks. It can miss copies with edits, renamed variables, or blocks that start in a different position. |
| Security | Flags selected risky code patterns before the program runs | Findings need human review. A clean report cannot prove an app is secure. There is no live testing, secret scanning, or advanced analysis across files. |
| Dependency Inventory | Reads `requirements.txt` and `pyproject.toml` in the selected folder. For TOML, reads `[project]` dependencies and optional groups. | Skips requirements-file options such as `-r`. It does not follow included files, read lockfiles, or inspect installed packages. |
| Dependency Advisories | `--check-advisories` checks exact PyPI `==` pins against OSV. Matches count as warnings. | Opt-in only. Names and versions go to OSV, including exact pins with markers or in optional groups. It does not resolve ranges, check direct URLs, or find indirect dependencies. Skipped declarations or a failed lookup make the scan incomplete. |
| Coverage | Imports the overall line rate from an existing UTF-8 coverage XML file. Supports the `coverage` element with a `line-rate` value from 0 to 1. | No test runner, coverage generation, per-file or branch coverage. Missing optional coverage shows as unavailable. |
| Quality Gates | Set allowed error and warning counts and optionally require a minimum line coverage percentage | Set defaults in `[tool.codifier]`. Command-line thresholds take precedence. |
| Reports | Terminal output, JSON for scripts and CI, an offline HTML dashboard, and SARIF for GitHub Code Scanning | No hosted dashboard, accounts, database, IDE extension, or report history. Existing report files are protected from overwrites. |
| Automation | CLI exit codes work in CI. This repository tests the tool with GitHub Actions. | There is no dedicated GitHub Action or automatic PR annotation. |

Codifier uses conventional test paths to label findings. These include files under `test/` or `tests/` and files named `test_*.py` or `*_test.py`. Other source files are labelled production. Direct assertions inside `test_*` functions in test files are treated as test checks. Assertions in helpers and other security findings remain visible. Gate limits still count findings from both scopes.

HTML reports show evidence separately from gate levels. A syntax error is directly detected. An advisory match identifies a declared version in an OSV advisory. Other static findings need review in project context.

The scan reads files without importing or running project code. It does not install project dependencies or change source files. Install Codifier separately. Network access is used by the installer and by optional OSV checks.

## Scan Limits

| Input | Limit |
| --- | --- |
| Python Sources | 1,000 files, 2 MB per file, and 20 MB in total |
| Duplicate Analysis | 100,000 significant tokens across successfully tokenized files |
| Coverage XML And Dependency Manifests | 2 MB each |
| OSV Lookup | 1,000 unique exact pins and a 2 MB response |
| Ruff | 30-second timeout per file |

The scanner skips symlinked source files and directories and common folders such as `.git`, `.venv`, `venv`, `node_modules`, `build`, and `dist`. If a project exceeds a limit, scan a smaller folder. Keep in mind that dependency inventory then uses that selected folder as its root.

## Future Scope

Priorities under consideration include faster scans, better support for larger projects, and improved help in reports. Later versions may add more languages, better duplicate detection, and dependency checks based on lockfiles. These are possible directions. Versions and dates have yet to be set.

The goal remains local-first code review. Hosted dashboards, automatic code fixes, and enterprise controls are outside the current scope.

[Beginner Guide](beginner-guide.md) · [Technical Specification](design.md)
