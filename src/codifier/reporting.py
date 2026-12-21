"""Render local reports without loading remote resources."""
from collections import Counter
from html import escape
import json
import re

from .scanner import RUFF_RULE_DOCS
from .baseline import FINDING_ID_VERSION, identify_findings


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
        "findings": identify_findings(findings),
        "finding_counts": {
            "total": len(findings),
            "by_category": dict(sorted(Counter(item["category"] for item in findings).items())),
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


def render_terminal(report):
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
    for finding in report["findings"]:
        status = f"[{finding['baseline_status']}] " if comparison is not None else ""
        lines.append(f"{status}{finding['path']}:{finding['line']}:{finding['column']} "
                     f"{finding['rule']} {finding['message']}")
        if "documentation_url" in finding:
            lines.append(f"  Suggested action: {finding['suggested_action']}")
            lines.append(f"  Rule documentation: {finding['documentation_url']}")
    if comparison is not None:
        for finding in comparison["resolved_findings"]:
            lines.append(f"[resolved] {finding['path']}:{finding['line']}:{finding['column']} {finding['rule']}")
    lines.append(f"{len(report['findings'])} finding(s)")
    lines.extend(gate["failures"])
    lines.append(f"{len(report['dependencies'])} declared dependency entry(s)")
    for entry in report["dependencies"]:
        lines.append(f"{entry['manifest']} [{entry['group']}]: {entry['requirement']}")
    return "\n".join(_text(line) for line in lines) + "\n"


def render_json(report):
    return json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"


def render_html(report):
    def cell(value):
        return escape(str(value), quote=True)

    def finding_cell(item, key):
        if key != "suggested_action":
            return cell(item[key])
        action = cell(item[key])
        url = item.get("documentation_url", "")
        if url.startswith(RUFF_RULE_DOCS):
            return f'{action} <a href="{cell(url)}">Rule documentation</a>'
        return action

    def rows(items, keys, empty):
        return "".join("<tr>" + "".join(f"<td>{finding_cell(item, key)}</td>" for key in keys)
                       + "</tr>" for item in items) or (
                           f'<tr><td colspan="{len(keys)}">{cell(empty)}</td></tr>')

    gate = report["gate"]
    gate_scope = "<p>Finding limits apply to new findings only.</p>" if gate.get("scope") == "new_findings" else ""
    failures = "".join(f"<li>{cell(reason)}</li>" for reason in gate["failures"])
    limitations = "".join(f"<li>{cell(note)}</li>" for note in report["limitations"])
    scan = report["scan"]
    empty_findings = "No Python files were analysed." if scan["status"] == "unsupported" else "No findings."
    metadata = report["metadata"]
    versions = metadata["versions"]
    git = metadata["git"]
    analysis_details = "".join(
        f"<div><dt>{label}</dt><dd>{cell(value if value is not None else 'Unavailable')}</dd></div>"
        for label, value in (
            ("Scan Started (UTC)", metadata["started_at"]),
            ("Duration", f"{metadata['duration_seconds']:g} s"),
            ("Codifier Version", versions["codifier"]),
            ("Python Version", versions["python"]),
            ("Ruff Package Version", versions["ruff"]),
            ("Git Branch", git["branch"]),
            ("Git Commit", git["commit"]),
            ("Python Checks", "Ruff and duplicate tokens" if scan["python_files"] else "Not run"),
        )
    )
    category_summary = "".join(
        f"<div>{cell(category.title())}<strong>{count}</strong></div>"
        for category, count in report["finding_counts"]["by_category"].items()
    )
    if category_summary:
        category_summary = f'<h2>Findings By Category</h2><section class="summary">{category_summary}</section>'
    comparison = report.get("baseline")
    baseline_summary = baseline_column = resolved = ""
    baseline_keys = ()
    if comparison is not None:
        baseline_cards = "".join(f"<div>{label.title()}<strong>{comparison[label]}</strong></div>"
                                 for label in ("new", "existing", "resolved"))
        baseline_summary = f'<h2>Baseline Comparison</h2><section class="summary">{baseline_cards}</section>'
        baseline_column = "<th>Baseline</th>"
        baseline_keys = ("baseline_status",)
        if comparison["resolved"]:
            resolved_rows = rows(comparison["resolved_findings"], ("path", "line", "rule"), "")
            resolved = (
                '<h2>Resolved Findings</h2><div class="scroll"><table><thead>'
                '<tr><th>Previous File</th><th>Previous Line</th><th>Rule</th></tr></thead>'
                f'<tbody>{resolved_rows}</tbody></table></div>'
            )
    findings = rows(report["findings"], ("path", "line", "column", "rule", "category",
                    "severity", *baseline_keys, "message", "suggested_action", "analyser"), empty_findings)
    dependencies = rows(report["dependencies"], ("manifest", "group", "requirement"),
                        "No supported declarations found.")
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'">
<title>Codifier | Scan Report</title>
<style>
:root {{color-scheme:light dark;font-family:system-ui,sans-serif;--surface:#fff;--line:#d9cfe5;--accent:#5d358a}}
@media (prefers-color-scheme:dark) {{
  :root {{--surface:#241d2c;--line:#594668;--accent:#e0c3ff}}
}}
body {{max-width:1200px;margin:auto;padding:clamp(1rem,3vw,2rem);line-height:1.5}}
header {{border-bottom:1px solid var(--line);margin-bottom:1.5rem}}
header h1 {{font-size:clamp(1.7rem,5vw,2.7rem);overflow-wrap:anywhere;margin-bottom:.3rem}}
header p {{color:var(--accent);margin-top:0}} a {{color:var(--accent)}}
.summary {{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,10rem),1fr));gap:.75rem}}
.summary div {{border:1px solid var(--line);border-radius:12px;padding:1rem;background:var(--surface)}}
.summary strong {{display:block;font-size:1.5rem}}
details {{border-top:1px solid var(--line);padding:.75rem 0}}
summary {{font-weight:600;cursor:pointer}}
dl {{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,14rem),1fr));gap:.75rem}}
dt {{font-weight:600}} dd {{margin:0;overflow-wrap:anywhere}}
.scroll {{overflow:auto;border:1px solid #8888;border-radius:10px}}
table {{border-collapse:collapse;width:100%;font-size:.9rem}}
th,td {{padding:.65rem;text-align:left;vertical-align:top;border-bottom:1px solid #8885;overflow-wrap:anywhere}}
th {{background:#8882}} h2 {{margin-top:2rem}}
</style></head><body>
<header><h1>{cell(metadata['project'])}</h1><p>Codifier · Local Python Analysis Report</p></header>
<section class="summary" aria-label="Scan summary">
<div>Scan<strong>{cell(scan['status'].upper())}</strong>{scan['python_files']} Python file(s) analysed</div>
<div>Quality Gate<strong>{cell(gate['status'].upper())}</strong></div>
<div>Errors<strong>{gate['errors']}</strong></div>
<div>Warnings<strong>{gate['warnings']}</strong></div>
<div>Line Coverage<strong>{cell(_coverage_label(report['coverage']))}</strong></div>
<div>Total Findings<strong>{report['finding_counts']['total']}</strong></div>
</section>
<h2>Gate Details</h2><p>{cell(_threshold_label(report['thresholds']))}</p>
{gate_scope}
<ul>{failures or '<li>No threshold failures.</li>'}</ul>
{baseline_summary}
{category_summary}
<h2>Findings</h2><div class="scroll"><table><thead><tr>
<th>File</th><th>Line</th><th>Column</th><th>Rule</th><th>Category</th><th>Severity</th>{baseline_column}<th>Finding</th><th>Suggested Action</th><th>Analyser</th>
</tr></thead><tbody>{findings}</tbody></table></div>
{resolved}
<h2>Dependency Inventory</h2><p>Advisory check: {cell(_advisory_label(report["advisory_check"]))}</p><div class="scroll"><table><thead><tr><th>Manifest</th><th>Group</th><th>Requirement</th></tr></thead><tbody>{dependencies}</tbody></table></div>
<h2>Limitations</h2><ul>{limitations}</ul>
<details><summary>Analysis Details</summary><dl>{analysis_details}</dl></details>
</body></html>"""
