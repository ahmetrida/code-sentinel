"""Render local reports without loading remote resources."""
from collections import Counter
import json
import re

from .baseline import FINDING_ID_VERSION, identify_findings
from .dashboard import render_dashboard
from .finding_context import finding_evidence, finding_scope


def safe_requirement(requirement):
    """Keep ordinary package constraints, omit URLs and other free-form input."""
    pattern = r"\s*([A-Za-z0-9][A-Za-z0-9._-]*(?:\[[A-Za-z0-9._, -]+\])?)(\s*(?:(?:===|==|!=|~=|>=|<=|>|<)\s*[A-Za-z0-9.*+!_-]+\s*(?:,\s*(?:===|==|!=|~=|>=|<=|>|<)\s*[A-Za-z0-9.*+!_-]+\s*)*)?)"
    match = re.fullmatch(pattern, requirement.split(";", 1)[0].split(" #", 1)[0])
    if match:
        return match.group(0).strip()
    return "[non-standard declaration omitted]"


def make_report(findings, dependencies, coverage, gate, thresholds, scan_summary, advisory_check=None):
    return {
        "schema_version": 1,
        "finding_id_version": FINDING_ID_VERSION,
        "scan": scan_summary,
        "gate": gate,
        "thresholds": thresholds,
        "coverage": coverage,
        "advisory_check": advisory_check if advisory_check is not None else {
            "status": "disabled", "checked": 0, "skipped": 0,
        },
        "findings": [
            {**item, "scope": finding_scope(item), "evidence": finding_evidence(item)}
            for item in identify_findings(findings)
        ],
        "finding_counts": {
            "total": len(findings),
            "by_category": dict(sorted(Counter(item["category"] for item in findings).items())),
            "by_scope": dict(sorted(Counter(finding_scope(item) for item in findings).items())),
            "by_severity": dict(sorted(Counter(item["severity"] for item in findings).items())),
        },
        "dependencies": [
            {**entry, "requirement": safe_requirement(entry["requirement"])}
            for entry in dependencies
        ],
        "limitations": [
            "Static findings require review.",
            "Duplication compares aligned 50-token blocks.",
            "Optional advisory checks cover exact PyPI pins in root manifests only.",
            "Imported coverage is supplied by the caller and is not independently verified.",
        ],
    }


def _text(value):
    return "".join(char if char.isprintable() else repr(char)[1:-1] for char in str(value))


def _coverage_label(coverage):
    rate = coverage["line_rate"]
    return "Unavailable" if rate is None else f"{rate:.2%}"


def _advisory_label(check):
    if check["status"] == "no_inputs":
        return "Not run. No supported dependency declarations were found."
    status = check["status"].replace("_", " ").capitalize()
    return (f"{status} · {check['checked']} unique pin(s) checked, "
            f"{check['skipped']} declaration(s) skipped")


def _threshold_label(thresholds):
    minimum = thresholds["min_coverage"]
    coverage = "not required" if minimum is None else f"{minimum:g}%"
    return (f"Maximum errors: {thresholds['max_errors']} · "
            f"Maximum warnings: {thresholds['max_warnings']} · "
            f"Minimum coverage: {coverage}")


def _baseline_label(comparison):
    return (f"{comparison['new']} new, {comparison['existing']} existing, "
            f"{comparison['resolved']} resolved")


def render_terminal(report, *, details=False):
    scan = report["scan"]
    gate = report["gate"]
    lines = [f"Scan: {scan['status'].upper()}",
             f"Python files analysed: {scan['python_files']}",
             f"Quality gate: {gate['status'].upper()}",
             _threshold_label(report["thresholds"]),
             f"Line coverage: {_coverage_label(report['coverage'])}",
             f"Dependency advisories: {_advisory_label(report['advisory_check'])}"]
    if gate.get("scope") == "new_findings":
        lines.append("Finding limits apply to new findings only.")
    comparison = report.get("baseline")
    if comparison is not None:
        lines.append(f"Baseline comparison: {_baseline_label(comparison)}")
    counts = report["finding_counts"]
    lines.append(f"{counts['total']} finding(s)")
    if counts["by_scope"]:
        lines.append("Finding scope: " + ", ".join(
            f"{count} {scope}" for scope, count in counts["by_scope"].items()
        ))
    lines.extend(gate["failures"])
    lines.append(f"{len(report['dependencies'])} declared dependency entry(s)")
    if not details:
        if counts["total"] or (comparison and comparison["resolved"]):
            lines.append("Use --verbose for details or --format html for the dashboard.")
        return "\n".join(_text(line) for line in lines) + "\n"
    for finding in report["findings"]:
        status = f"[{finding['baseline_status']}] " if comparison is not None else ""
        lines.append(f"{status}{finding['path']}:{finding['line']}:{finding['column']} "
                     f"{finding['rule']} {finding['message']}")
        if "documentation_url" in finding:
            lines.append(f"  Suggested action: {finding['suggested_action']}")
            lines.append(f"  Rule documentation: {finding['documentation_url']}")
        if finding.get("related_paths"):
            lines.append(f"  Also declared in: {', '.join(finding['related_paths'])}")
    if comparison is not None:
        for finding in comparison["resolved_findings"]:
            lines.append(f"[resolved] {finding['path']}:{finding['line']}:{finding['column']} {finding['rule']}")
    for entry in report["dependencies"]:
        lines.append(f"{entry['manifest']} [{entry['group']}]: {entry['requirement']}")
    return "\n".join(_text(line) for line in lines) + "\n"


def render_json(report):
    return json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def render_html(report):
    return render_dashboard(
        report,
        coverage_label=_coverage_label(report["coverage"]),
        advisory_label=_advisory_label(report["advisory_check"]),
        threshold_label=_threshold_label(report["thresholds"]),
    )
