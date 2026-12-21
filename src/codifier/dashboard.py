"""Render a self-contained, progressively enhanced HTML scan report."""
from base64 import b64encode
from functools import lru_cache
from hashlib import sha256
from html import escape
from importlib.resources import files
import re

from .scanner import RUFF_RULE_DOCS
from .finding_context import source_scope


def _text(value):
    return escape(str(value), quote=True)


def _icon(name):
    return (f'<svg class="icon" aria-hidden="true" fill="none" stroke="currentColor" '
            f'stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            f'<use href="#icon-{name}"></use></svg>')


@lru_cache(maxsize=1)
def _assets():
    assets = files("codifier").joinpath("assets")
    fonts = []
    for family, filename, max_weight in (
        ("Google Sans", "googlesans", 700), ("Google Sans Code", "googlesanscode", 600)
    ):
        font = b64encode(assets.joinpath(filename + ".woff2").read_bytes()).decode("ascii")
        fonts.append(f'@font-face{{font-family:"{family}";font-weight:400 {max_weight};font-display:swap;'
                     f'src:url(data:font/woff2;base64,{font}) format("woff2")}}')
    script = assets.joinpath("dashboard.js").read_text(encoding="utf-8")
    digest = b64encode(sha256(script.encode("utf-8")).digest()).decode("ascii")
    css = "".join(fonts) + assets.joinpath("dashboard.css").read_text(encoding="utf-8")
    licences = "\n\n".join(assets.joinpath(name).read_text(encoding="utf-8")
                           for name in ("googlesans-OFL.txt", "googlesanscode-OFL.txt", "lucide-LICENSE.txt"))
    return css, script, digest, assets.joinpath("icons.svg").read_text(encoding="utf-8"), licences


def _badge(value):
    label = _text(value)
    return f'<span class="badge {label}">{label.title()}</span>'


def _metric(label, value, icon, note=""):
    note_html = f"<small>{_text(note)}</small>" if note else ""
    return (f'<div class="metric"><span>{_icon(icon)}{_text(label)}</span>'
            f'<strong>{_text(value)}</strong>{note_html}</div>')


def _chart(title, counts):
    if not counts:
        content = '<p class="muted">No current findings.</p>'
    else:
        total = sum(counts.values())
        bars = "".join(
            f'<li><span>{_text(label.title())}</span>'
            f'<meter value="{value}" max="{total}" aria-label="{_text(label.title())}: '
            f'{value} of {total} findings"></meter><b>{value}</b></li>'
            for label, value in counts.items()
        )
        content = f'<ul class="chart">{bars}</ul>'
    return f'<section class="panel"><h3>{title}</h3>{content}</section>'


def _finding(finding):
    rule, path = _text(finding["rule"]), _text(finding["path"])
    severity = finding["severity"]
    status = finding.get("baseline_status", "")
    category = finding.get("category", "")
    scope = finding.get("scope") or ("dependency" if finding["line"] == 0 else source_scope(finding["path"]))
    location = path
    if finding["line"]:
        location += f':{finding["line"]}:{finding["column"]}'
    data = (f'data-path="{path}" data-line="{finding["line"]}" data-category="{_text(category)}" '
            f'data-severity="{_text(severity)}" data-baseline="{_text(status)}" '
            f'data-scope="{_text(scope)}" data-rule="{rule}"')
    labels = {"syntax_error": "Syntax Error", "advisory_match": "Advisory Match", "review_needed": "Needs Review"}
    evidence = finding.get("evidence")
    badges = _badge(scope) + (_badge(status) if status else "")
    if evidence:
        badges += _badge(labels[evidence])
    if status == "resolved":
        title = f'<code>{rule}</code>'
        details = '<p>This finding appeared at this location in the baseline.</p>'
    else:
        title = f'<code>{rule}</code><span>{_text(finding["message"])}</span>'
        action = _text(finding["suggested_action"])
        url = finding.get("documentation_url", "")
        if not url and finding["analyser"] == "osv" and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}", finding["rule"]):
            url = f'https://osv.dev/vulnerability/{finding["rule"]}'
        link = ""
        if url.startswith((RUFF_RULE_DOCS, "https://osv.dev/vulnerability/")):
            link = f'<p><a href="{_text(url)}" rel="noreferrer">Rule Documentation</a></p>'
        details = (f'<p><strong>Suggested Fix</strong><br>{action}</p>{link}'
                   f'<p class="muted">{_text(category.title())} · {_text(finding["analyser"])} · Gate level: {_text(severity)}</p>')
        if finding.get("related_paths"):
            related = ", ".join(f"<code>{_text(path)}</code>" for path in finding["related_paths"])
            details += f"<p>Also Declared In {related}</p>"
    return f"""<details class="finding" {data}>
<summary><span><span class="finding-title">{badges}{title}</span>
<code class="finding-location">{location}</code></span>
<span class="chevron">{_icon("chevron-down")}</span></summary>
<div class="finding-detail">{details}</div></details>"""


def _filter(label, name, options):
    values = "".join(f'<option value="{_text(value)}">{_text(text)}</option>' for value, text in options)
    return f'<label>{label}<select name="{name}">{values}</select></label>'


def _findings(report):
    baseline = report.get("baseline")
    resolved = baseline["resolved_findings"] if baseline else ()
    sources = report["findings"]
    if not sources and not resolved:
        message = ("No Python files were analysed." if report["scan"]["status"] == "unsupported"
                   else "No findings were reported by the checks that ran.")
        return f'<p class="info">{message}</p>'
    categories = [("","All Categories"), *((name, name.title()) for name in report["finding_counts"]["by_category"])]
    filters = _filter("Category", "category", categories)
    filters += _filter("Scope", "scope", [
        ("", "All Scopes"), ("production", "Production"), ("test", "Test"), ("dependency", "Dependency"),
    ])
    filters += _filter("Gate Level", "severity", [("", "All Levels"), ("error", "Error"), ("warning", "Warning")])
    if baseline:
        filters += _filter("Change", "baseline", [("", "All Changes"), ("new", "New"),
                                                  ("existing", "Existing"), ("resolved", "Resolved")])
    filters += _filter("Sort By", "sort", [("", "Scan Order"), ("rule", "Group By Rule"), ("severity", "Gate Level"), ("file", "File & Line")])
    items = "".join(_finding(item) for item in sources)
    items += "".join(_finding({**item, "baseline_status": "resolved"}) for item in resolved)
    return f"""<form id="finding-controls" class="controls" hidden>
<label class="search">Search Findings<input type="search" name="search" placeholder="File, rule, or message"></label>
{filters}<button type="reset">Clear Filters</button></form>
<p id="result-count" role="status">{len(sources) + len(resolved)} findings shown</p>
<p id="no-matches" class="info" hidden>No findings match these filters.</p>
<div id="finding-list" class="finding-list">{items}</div>
<nav id="finding-pages" class="finding-pages" aria-label="Finding Pages" hidden>
<button type="button" id="previous-page">Previous</button>
<span id="page-number"></span>
<button type="button" id="next-page">Next</button></nav>"""


def _dependency_table(dependencies):
    if not dependencies:
        return '<p class="muted">No supported dependency declarations were found.</p>'
    rows = "".join(f'<tr><td><code>{_text(item["manifest"])}</code></td>'
                   f'<td>{_text(item["group"])}</td><td><code>{_text(item["requirement"])}</code></td></tr>'
                   for item in dependencies)
    return ('<div class="scroll"><table><thead><tr><th>Manifest</th><th>Group</th>'
            f'<th>Requirement</th></tr></thead><tbody>{rows}</tbody></table></div>')


def _analysis_details(report):
    metadata = report["metadata"]
    versions = metadata["versions"]
    git = metadata["git"]
    scope = report.get("scan_scope", {})
    fields = (
        ("Scan Started (UTC)", metadata["started_at"]),
        ("Duration", f"{metadata['duration_seconds']:g} s"),
        ("Codifier Version", versions["codifier"]),
        ("Python Version", versions["python"]),
        ("Ruff Package Version", versions["ruff"]),
        ("Git Branch", git["branch"]),
        ("Git Commit", git["commit"]),
        ("Ruff Selection", ", ".join(scope.get("select", [])) or "Default"),
        ("Project Exclusions", ", ".join(scope.get("exclude", [])) or "None"),
    )
    return "".join(f"<div><dt>{label}</dt><dd class=\"mono\">{_text(value or 'Unavailable')}</dd></div>"
                   for label, value in fields)


def render_dashboard(report, *, coverage_label, advisory_label, threshold_label):
    css, script, digest, icons, licences = _assets()
    gate = report["gate"]
    scan = report["scan"]
    counts = report["finding_counts"]
    category = counts["by_category"]
    advisory = report["advisory_check"]
    checked = scan["python_files"] > 0
    scope = report.get("scan_scope", {}).get("select", ("S",))
    security_enabled = any(selector == "ALL" or selector.startswith("S") for selector in scope)
    coverage_note = "Imported line coverage" if report["coverage"]["status"] == "available" else "No coverage XML supplied"
    dependency_count = category.get("dependency", 0) if advisory["checked"] else "Not Checked"
    metrics = "".join((
        _metric("Reliability", category.get("reliability", 0) if checked else "Not Run", "bug", "Findings"),
        _metric("Maintainability", category.get("maintainability", 0) if checked else "Not Run", "blocks", "Findings, Including Duplication"),
        _metric("Security", category.get("security", 0) if checked and security_enabled else "Not Run", "shield-check", "Static Code Findings"),
        _metric("Duplication", sum(item["rule"] == "DUP001" for item in report["findings"]) if checked else "Not Run", "copy", "Repeated Token Blocks"),
        _metric("Line Coverage", coverage_label, "chart-no-axes-column-increasing", coverage_note),
        _metric("Dependency Advisories", dependency_count, "package", advisory_label),
    ))
    baseline = report.get("baseline")
    comparison = ""
    if baseline:
        comparison_cards = "".join(_metric(state.title(), baseline[state], "scan-line")
                                   for state in ("new", "existing", "resolved"))
        comparison = f'<section class="section"><h2>Baseline Comparison</h2><div class="cards">{comparison_cards}</div></section>'
    failures = "".join(f"<li>{_text(reason)}</li>" for reason in gate["failures"])
    reasons = f"<ul>{failures}</ul>" if failures else "<p>No threshold failures.</p>"
    gate_scope = "<p>Finding limits apply to new findings only.</p>" if gate.get("scope") == "new_findings" else ""
    limitations = "".join(f"<li>{_text(note)}</li>" for note in report["limitations"])
    return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'sha256-{digest}'; style-src 'unsafe-inline'; font-src data:; base-uri 'none'; form-action 'none'">
<title>Codifier | Scan Report</title>
<style>{css}</style></head><body>
{icons}
<a class="skip" href="#main">Skip To Report</a>
<header class="top"><div class="shell">
<span class="brand">{_icon("code-logo")} Codifier</span>
<nav aria-label="Report Sections"><a href="#overview">Overview</a><a href="#findings">Findings</a><a href="#dependencies">Dependencies</a></nav>
<label class="theme" hidden>{_icon("sun-moon")} Theme <select id="theme">
<option value="system">System</option><option value="light">Light</option><option value="dark">Dark</option>
</select></label>
</div></header>
<main id="main" class="shell" tabindex="-1">
<section class="project-hero" aria-label="Project And Quality Gate">
<div class="project"><p class="eyebrow">{_icon("scan-line")} Python Scan Report</p>
<h1>{_text(report["metadata"]["project"])}</h1>
<p class="project-stats">{_badge(scan["status"])}<span>{scan["python_files"]} Python files analysed</span>
<span>{counts["total"]} current findings</span></p>
<a class="hero-link" href="#findings">Review Findings <span aria-hidden="true">→</span></a>
</div>
<section class="panel gate" aria-label="Quality Gate">
<div class="gate-heading">{_icon("shield-check")}<h2>Quality Gate</h2>{_badge(gate["status"])}</div>
{reasons}
<details class="gate-details"><summary>Gate Thresholds</summary><p class="muted">{_text(threshold_label)}</p>
<p>{gate["errors"]} error(s) · {gate["warnings"]} warning(s) counted by the gate</p>{gate_scope}</details>
</section>
</section>
<section class="section" id="overview" tabindex="-1"><h2>Code Quality Overview</h2><div class="cards">{metrics}</div></section>
{comparison}
<section class="section"><h2>Finding Distribution</h2><div class="duo">{_chart("By Category", category)}
{_chart("By Gate Level", counts["by_severity"])}</div></section>
<section class="section" id="findings" tabindex="-1"><h2>Findings</h2>{_findings(report)}</section>
<section class="section" id="dependencies" tabindex="-1"><h2>Dependencies</h2><div class="panel"><p>{_text(advisory_label)}</p>
{_dependency_table(report["dependencies"])}</div></section>
<section class="section"><div class="panel"><details><summary>Analysis Details</summary>
<dl>{_analysis_details(report)}</dl></details></div>
<div class="panel"><details><summary>Analysis Limitations</summary><ul>{limitations}</ul></details></div></section>
</main>
<footer class="shell">
<span>Codifier · Offline Scan Report</span>
<a href="https://github.com/ahmetrida/codifier" rel="noreferrer">Codifier On GitHub</a>
</footer>
<script type="text/javascript">{script}</script>
<!-- Third-party licences
{licences}
-->
</body></html>"""
