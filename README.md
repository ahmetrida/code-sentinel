<h1 align="center">Code Sentinel</h1>

<p align="center">
  Local-first code quality analysis for small software projects.
</p>

<p align="center">
  <strong>Python · Static analysis · HTML reports</strong>
</p>

<p align="center">
  <a href="#overview">Overview</a> ·
  <a href="#planned-capabilities">Capabilities</a> ·
  <a href="#development">Development</a> ·
  <a href="#licence">Licence</a>
</p>

---

## Overview

A code review tool that brings common static analysis checks into one readable report. The initial focus is Python projects, with a command-line interface and a standalone HTML report.

The core analysis will run locally without a server, database or account.

## Planned Capabilities

| Area | Initial scope |
| --- | --- |
| Reliability | Syntax errors and supported bug rules |
| Maintainability | Complexity, unused imports and duplicate code |
| Security | Selected static security rules |
| Dependencies | Declared dependency inventory and optional advisory checks |
| Coverage | Import existing test coverage reports |
| Quality gates | Configurable limits and clear exit codes |
| Reporting | Terminal, JSON and standalone HTML |

## Development

Code Sentinel is currently in development. Installation and usage instructions will be published with the first working release.

See the [Technical Specification](docs/design.md) for the analysis model, supported inputs and release criteria.

## Licence

[MIT](LICENSE)
