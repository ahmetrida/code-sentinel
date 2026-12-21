# Changelog

## Unreleased

- Show a short terminal summary by default. Use `--verbose` for detailed findings.
- Label production and test findings, distinguish directly detected syntax errors and advisory matches from findings that need review, and omit direct assertions in conventional test functions.
- Add a scope filter, rule grouping, and paged results to the offline dashboard. Improve keyboard navigation between report sections.

## v0.3.0

- Replace the HTML overview with an offline dashboard. Add quality metrics, finding distributions, searchable and expandable findings, and light and dark themes.
- Preview a report locally with `codifier view`. Use `--quiet` or `--verbose` to control scan output.
- Export SARIF 2.1.0 findings for GitHub Code Scanning. Count each OSV advisory once per package version and list all matching manifests. Add guidance for assertions and hardcoded passwords.
- Update GitHub Actions to Node 24 versions.

## v0.2.0

- Add a compact HTML overview with finding counts and baseline cards. Include scan timing, tool versions, and optional Git context in HTML and JSON reports.
- Add specific next steps and Ruff rule links for common findings, including the S603 and S607 subprocess warnings.
- Configure file exclusions, Ruff rules, and quality gate defaults in `pyproject.toml`. Reject baseline comparisons when scan scope differs.
- Distinguish advisory checks with no eligible declarations from completed lookups. Explain when a coverage XML file is missing.
- Compare a scan with a saved JSON baseline and show new, existing, and resolved findings in terminal, HTML, and JSON reports.
- Optionally apply finding limits only to new findings. Add a GitHub Actions example that reads a trusted baseline and posts one job summary.

## v0.1.1

- Rename the project, Python package, and command to Codifier. Install the new package and use `codifier scan` in terminal scripts and CI.
- Launch Ruff directly when available to reduce startup time during multi-file scans.
- Show scan status, Python file counts, and quality gate thresholds separately. Return exit code 2 when no supported Python files are found.

## v0.1.0

First release for Python 3.11 and later.

- Scan Python projects for syntax errors, selected Ruff bug and security rules, complexity, and duplicate token blocks.
- Inventory dependencies from root manifests and optionally check exact PyPI pins against OSV.
- Import aggregate line coverage from existing XML reports. Apply configurable quality gates with exit codes for pass, fail, and incomplete scans.
- Generate terminal, JSON, and standalone HTML reports. Default scans run offline and read project files without executing them.

Duplication checks compare aligned 50-token blocks. Advisory checks cover exact pins in root manifests. Dependency resolution and transitive advisory checks are outside this release.
