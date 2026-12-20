<h1 align="center">Code Sentinel</h1>

<p align="center">
  Local-first code quality analysis for small software projects.
</p>

<p align="center">
  <strong>Python · Static analysis · HTML reports</strong>
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#capabilities">Capabilities</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#development">Development</a> ·
  <a href="#licence">Licence</a>
</p>

---

## Overview

A code review tool that brings common static analysis checks into one readable report. The initial focus is Python projects, with a command-line interface and a standalone HTML report.

The core analysis runs locally without a server, database or account.

## Capabilities

| Area | Initial scope |
| --- | --- |
| Reliability | Syntax errors and supported bug rules |
| Maintainability | Complexity, unused imports and duplicate code |
| Security | Selected static security rules |
| Dependencies | Root manifest inventory and optional OSV advisory checks |
| Coverage | Import existing test coverage reports |
| Quality gates | Configurable limits and clear exit codes |
| Reporting | Terminal, JSON and standalone HTML |

## Usage

Install from a checkout with Python 3.11 or newer.

```sh
python -m pip install .
code-sentinel scan .
code-sentinel scan . --format json --output report.json
code-sentinel scan . --format html --output report.html --coverage coverage.xml --min-coverage 80
```

Reports go to stdout by default. Use `--output` to write a new file.
The default gate allows zero errors and warnings. Set `--max-errors`
and `--max-warnings` to allow findings up to those limits.
Coverage is optional unless `--min-coverage` requires it. Coverage input
must be a UTF-8 XML report of at most 2 MB with a root `coverage`
element and a `line-rate` between 0 and 1.

Exit codes are 0 for a passing gate, 1 for a failed gate, and 2 for
an incomplete scan or invalid invocation. Missing required coverage
makes the gate incomplete.

### Dependency Advisories

```sh
code-sentinel scan . --check-advisories
```

Scans are offline by default. This flag sends package names and exact
`==` version pins to the public [OSV API](https://google.github.io/osv.dev/api/).
Use it only for declarations that can be shared with OSV. The check
covers declared pins in root manifests, including optional groups and
pins with environment markers. It does not resolve or install packages.
Matches count as warnings. Skipped declarations or an unavailable OSV
response make the scan incomplete.

## Development

```sh
python -m unittest discover -s tests -v
```

See the [Technical Specification](docs/design.md) for the analysis model, supported inputs and release criteria.

## Licence

[MIT](LICENSE)
