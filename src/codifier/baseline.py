"""Identify findings and compare completed scans."""
from collections import Counter
from hashlib import sha256
import json
import re

from .settings import DEFAULT_SCAN_SCOPE

FINDING_ID_VERSION = 1
MAX_BASELINE_BYTES = 20_000_000
FINDING_ID = re.compile(r"[0-9a-f]{64}:[1-9][0-9]*")
RESOLVED_FIELDS = ("id", "rule", "path", "line", "column", "severity")


def finding_fingerprint(finding, context=b""):
    """Hash a diagnostic and its context without retaining source text."""
    identity = [finding[key] for key in ("analyser", "rule", "path", "severity")]
    if not context:
        identity.append(finding["message"])
    payload = json.dumps(identity, separators=(",", ":")).encode("ascii")
    digest = sha256(payload)
    if context:
        digest.update(b"\0")
        digest.update(context)
    return digest.hexdigest()


def identify_findings(findings):
    occurrences = Counter()
    identified = []
    for finding in findings:
        item = finding.copy()
        fingerprint = item.pop("fingerprint", None) or finding_fingerprint(item)
        occurrences[fingerprint] += 1
        item["id"] = f"{fingerprint}:{occurrences[fingerprint]}"
        identified.append(item)
    return identified


def load_baseline(path):
    if path.is_symlink() or not path.is_file():
        raise ValueError("Baseline must be an existing JSON report file.")
    with path.open("rb") as stream:
        data = stream.read(MAX_BASELINE_BYTES + 1)
    if len(data) > MAX_BASELINE_BYTES:
        raise ValueError("Baseline report exceeds the size limit.")
    try:
        report = json.loads(data)
    except (ValueError, RecursionError) as error:
        raise ValueError("Baseline is not a valid JSON report.") from error
    if (not isinstance(report, dict) or type(report.get("schema_version")) is not int
            or report["schema_version"] != 1
            or type(report.get("finding_id_version")) is not int
            or report["finding_id_version"] != FINDING_ID_VERSION):
        raise ValueError("Baseline format is incompatible. Save a new baseline with this version of Codifier.")
    return report


def _check_inputs(report, label):
    scan = report.get("scan")
    advisories = report.get("advisory_check")
    if (not isinstance(scan, dict) or scan.get("status") != "completed"
            or not isinstance(advisories, dict)
            or advisories.get("status") not in ("disabled", "complete", "no_inputs")):
        raise ValueError(f"{label} scan must be complete to compare findings.")
    return advisories["status"] != "disabled"


def _baseline_findings(report):
    findings = report.get("findings")
    if not isinstance(findings, list):
        raise ValueError("Baseline report has invalid findings.")
    by_id = {}
    for item in findings:
        if (not isinstance(item, dict)
                or not all(isinstance(item.get(key), str) and item[key] for key in ("id", "rule", "path"))
                or not FINDING_ID.fullmatch(item["id"]) or item["id"] in by_id
                or item.get("severity") not in ("warning", "error")
                or not all(type(item.get(key)) is int and item[key] >= 0 for key in ("line", "column"))):
            raise ValueError("Baseline report has invalid or duplicate finding IDs or fields.")
        by_id[item["id"]] = {key: item[key] for key in RESOLVED_FIELDS}
    return by_id


def compare_findings(report, baseline):
    if _check_inputs(report, "Current") != _check_inputs(baseline, "Baseline"):
        raise ValueError("Use the same advisory check setting for the baseline and current scan.")
    if report.get("scan_scope", DEFAULT_SCAN_SCOPE) != baseline.get("scan_scope", DEFAULT_SCAN_SCOPE):
        raise ValueError("Use the same file exclusions and Ruff rule selection for both scans.")
    previous = _baseline_findings(baseline)
    counts = {"new": 0, "existing": 0}
    for item in report["findings"]:
        status = "new" if previous.pop(item["id"], None) is None else "existing"
        item["baseline_status"] = status
        counts[status] += 1
    return {**counts, "resolved": len(previous), "resolved_findings": list(previous.values())}
