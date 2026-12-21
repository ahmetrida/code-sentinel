<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/hero-dark.webp">
    <img src="docs/assets/hero-light.webp" alt="Codifier — Local-First Code Quality Scans For Python" width="884">
  </picture>
</h1>

<p align="center">
  <a href="#quick-start"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/quick-start-dark.webp">
    <img src="docs/assets/quick-start-light.webp" alt="Quick Start" width="146">
  </picture></a>
  <a href="docs/beginner-guide.md"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/beginner-guide-dark.webp">
    <img src="docs/assets/beginner-guide-light.webp" alt="Beginner Guide" width="178">
  </picture></a>
  <a href="https://github.com/ahmetrida/codifier/releases/latest"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/latest-release-dark.webp">
    <img src="docs/assets/latest-release-light.webp" alt="Latest Release" width="169">
  </picture></a>
  <a href="https://github.com/ahmetrida/codifier/actions/workflows/python-tests.yml"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/ci-checks-dark.webp">
    <img src="docs/assets/ci-checks-light.webp" alt="CI Checks" width="128">
  </picture></a>
  <a href="LICENSE"><picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/assets/mit-licence-dark.webp">
    <img src="docs/assets/mit-licence-light.webp" alt="MIT Licence" width="140">
  </picture></a>
</p>

## Quick Start

Install Codifier from the GitHub source archive with Python 3.11 or later, then run these commands from a project directory. New to the terminal? Follow the [Beginner Guide](docs/beginner-guide.md).

```sh
python -m pip install https://github.com/ahmetrida/codifier/archive/refs/heads/main.zip
codifier scan .
codifier scan . --format html --output report.html
```

Open `report.html` in a browser. For automation, use `--format json`. Reports go to stdout by default. Pass `--output` to write a new file.

The standalone HTML dashboard opens offline. Check the gate and coverage first, then search, filter, sort, or expand findings. Baseline comparisons distinguish new, existing, and resolved findings. Use the theme switcher to choose light, dark, or system mode.

HTML and JSON include the project folder name, scan timing, tool versions, and Git branch and commit when available. Review those details before sharing a report. Documentation links open only when selected.

## Preview A Report

After creating an HTML report, run `codifier view report.html`. Open the printed local URL in a browser. Press Ctrl+C to stop the viewer. Use `--port 8000` to choose a fixed port.

In VS Code or GitHub Codespaces, forward the port from the **Ports** tab and open the forwarded link in a browser. Keep the port private. The viewer serves only the selected report.

Use `--verbose` on a scan for progress on stderr. Use `--quiet` to hide the default terminal report. JSON, HTML, and explicit output files still work with either flag.

## What It Checks

| Area | Checks |
| --- | --- |
| Python Code | Syntax errors, selected Ruff bug and security rules, unused imports, and complexity |
| Duplication | Repeated blocks of 50 significant tokens |
| Dependencies | Root manifest inventory and optional OSV checks for exact PyPI pins |
| Coverage | Aggregate line coverage from an existing XML report |

Codifier works best on small Python projects. Default scans are offline and read source without running it. See [Supported Features And Limits](docs/support.md) for file types, unsupported tools and features, scan limits, and future scope.

## Quality Gates

Scans allow zero errors and warnings by default. Set `--max-errors` or `--max-warnings` to adjust those limits. Use `--coverage coverage.xml --min-coverage 80` to require at least 80% line coverage.

| Exit Code | Result |
| --- | --- |
| `0` | Gate passed |
| `1` | Gate failed |
| `2` | Scan incomplete or invocation invalid |

Scan status and quality gate status are shown separately. A completed scan can fail the gate. If there are no supported Python files, the scan reports `unsupported` and exits with code 2.

## Dependency Advisories

```sh
codifier scan . --check-advisories
```

This option sends package names and exact `==` pins from root manifests to the [Public OSV API](https://google.github.io/osv.dev/api/). Use it only with declarations that can be shared. Matches count as warnings. Skipped declarations or a failed lookup make the scan incomplete.

If there are no supported dependency declarations, the report shows that the advisory check had no inputs. Check the [Supported Features And Limits](docs/support.md) for accepted manifests.

## Compare Scans

Save a completed JSON scan, then pass it to the next scan.

```sh
codifier scan . --format json --output baseline.json
codifier scan . --baseline baseline.json --format html --output comparison.html
```

Save the baseline even if its quality gate fails. Use the same project folder, Ruff version, and advisory check setting for both scans. Reports from releases without finding IDs need to be regenerated. The comparison shows new, existing, and resolved findings. Ordinary quality gates still count all current findings.

Use `--baseline baseline.json --gate-new-findings` to apply the error and warning limits only to new findings. Required coverage still applies. See the [GitHub Actions Example](docs/ci.md).

Finding IDs ignore line numbers. They use the rule, file path, and diagnostic context. A file rename or an edit on the flagged line can show up as a resolved finding plus a new one. Identical findings are counted separately.

## Project Settings

Add a `[tool.codifier]` table to the `pyproject.toml` in the folder being scanned.

```toml
[tool.codifier]
exclude = ["generated", "src/legacy.py"]
select = ["E9", "F", "C90", "S"]
max_errors = 0
max_warnings = 2
min_coverage = 80
```

`exclude` uses exact file or directory paths relative to the scan root, with `/` as the separator. Built-in exclusions still apply. `select` chooses Ruff rule codes or prefixes. Duplicate detection and other enabled checks still run. Omit settings to use the defaults. Command-line gate thresholds override project values. Set the thresholds explicitly in CI when scanning pull requests. Save a new baseline after changing exclusions or Ruff rules.

## Development

```sh
python -m pip install .
python -m unittest discover -s tests -v
```

[Technical Specification](docs/design.md) · [Changelog](CHANGELOG.md) · [Licence](LICENSE)
