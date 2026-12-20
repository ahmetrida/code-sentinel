<h1 align="center">Code Sentinel</h1>

<p align="center">Local-first code quality scans for small Python projects.</p>

<p align="center">
  <a href="docs/beginner-guide.md">Beginner Guide</a> ·
  <a href="docs/support.md">Supported Features And Limits</a> ·
  <a href="https://github.com/ahmetrida/code-sentinel/releases/latest">Latest Release</a>
</p>

## Quick Start

Install the release with Python 3.11 or later, then run these commands from a project directory. New to the terminal? Follow the [Beginner Guide](docs/beginner-guide.md).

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

Code Sentinel works best on small Python projects. Default scans are offline and read source without running it. See [Supported Features And Limits](docs/support.md) for file types, unsupported tools and features, scan limits, and future scope.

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
