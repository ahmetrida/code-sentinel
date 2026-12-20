# Technical specification

## Objective

Provide a portable code review workflow for Python repositories. Collect findings from several checks, normalise them and present actionable results in one place.

## v0.1 scope

| Component | Design |
| --- | --- |
| File discovery | Python files within a selected directory. Skip version control, virtual environments, caches and excluded paths. Do not follow symlinks outside the scan root. |
| Reliability | Parse source without executing it. Integrate Ruff for selected lint and bug checks. |
| Complexity | Report cyclomatic complexity by function with a configurable threshold. |
| Duplication | Detect repeated token sequences. Report locations and document the minimum block size. |
| Security | Integrate selected static security rules. Findings indicate potential problems and require review. |
| Dependencies | Read root dependency manifests. The optional OSV batch check sends exact PyPI pins only with explicit network opt-in. It checks up to 1,000 unique pins and marks skipped declarations or failed lookups incomplete. |
| Coverage | Read an existing coverage XML report. Mark coverage unavailable if no valid input exists. |
| Output | Terminal summary, JSON findings and self-contained HTML. No CDN resources. |
| Policy | Fail when configured finding thresholds are exceeded. Distinguish scanner errors from gate failures. |

## Analysis flow

1. Discover eligible files.
2. Run enabled checks with bounded resources.
3. Collect and normalise findings.
4. Evaluate quality gates.
5. Write reports.

Each finding includes a rule identifier, category, severity, relative file path, location, explanation, suggested action and analyser name. Record skipped checks and errors separately. Never treat missing data as a passing result.

## CLI contract

Proposed interface:

```sh
code-sentinel scan . --format html --output report.html
code-sentinel scan . --format json --output report.json
```

Exit codes: 0 for a completed scan that passes the gate, 1 for a failed gate, 2 for an incomplete scan or invalid invocation.

## Milestones

| Milestone | Deliverable |
| --- | --- |
| P00 | Project foundation and technical specification |
| P01 | Package, CLI, file discovery and initial Python checks |
| P02 | Complexity, duplication, security and dependency adapters |
| P03 | Coverage import, quality gates and HTML/JSON reporting |
| P04 | Cross-platform tests, CI, usage documentation and v0.1.0 |

## Release criteria

- A fresh install supports a documented scan of a sample repository.
- Tests cover valid and invalid source, excluded files, missing inputs and report escaping.
- Findings show reproducible locations and rule identifiers.
- Reports distinguish unavailable checks from successful checks.
- The default scan works without network access and never executes target code.
- The README accurately describes available features and known limitations.

## Boundaries

Initial support is Python only. Advanced cross-file data-flow analysis, automatic remediation, remote dashboards and enterprise access controls are outside v0.1. Static analysis cannot prove the absence of defects or vulnerabilities.
