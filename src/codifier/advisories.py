"""Check exact PyPI pins against OSV without installing packages."""
from http.client import HTTPException
import json
import re
from urllib.request import Request, urlopen

from packaging.requirements import InvalidRequirement, Requirement
from packaging.utils import canonicalize_name
from packaging.version import InvalidVersion, Version

OSV_ENDPOINT = "https://api.osv.dev/v1/querybatch"
MAX_PINS = 1000
MAX_RESPONSE_BYTES = 2_000_000
ADVISORY_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,99}")


def _exact_pin(declaration):
    try:
        requirement = Requirement(re.split(r"\s+#", declaration, maxsplit=1)[0])
        specifiers = list(requirement.specifier)
        if requirement.url or len(specifiers) != 1 or specifiers[0].operator != "==":
            return None
        version = str(Version(specifiers[0].version))
        return canonicalize_name(requirement.name), version
    except (InvalidRequirement, InvalidVersion):
        return None


def _query_osv(pins):
    queries = [
        {"package": {"name": name, "ecosystem": "PyPI"}, "version": version}
        for name, version in pins
    ]
    request = Request(OSV_ENDPOINT, json.dumps({"queries": queries}).encode(),
                      {"Content-Type": "application/json"})
    try:
        with urlopen(request, timeout=10) as response:
            data = response.read(MAX_RESPONSE_BYTES + 1)
    except (OSError, HTTPException) as error:
        raise ValueError("OSV advisory lookup failed.") from error
    if len(data) > MAX_RESPONSE_BYTES:
        raise ValueError("OSV response exceeds size limit.")
    try:
        results = json.loads(data)["results"]
        if not isinstance(results, list) or len(results) != len(pins):
            raise ValueError
        advisories = []
        for result in results:
            if result.get("next_page_token"):
                raise ValueError
            entries = result.get("vulns", [])
            if not isinstance(entries, list):
                raise ValueError
            identifiers = {entry["id"] for entry in entries}
            if any(not ADVISORY_ID.fullmatch(identifier) for identifier in identifiers):
                raise ValueError
            advisories.append(sorted(identifiers))
        return advisories
    except (AttributeError, KeyError, TypeError, ValueError) as error:
        raise ValueError("OSV returned an invalid or incomplete advisory response.") from error


def check_advisories(dependencies):
    """Return findings and counts of checked pins and skipped declarations."""
    manifests_by_pin = {}
    skipped = 0
    for entry in dependencies:
        pin = _exact_pin(entry["requirement"])
        if pin is None:
            skipped += 1
            continue
        manifests_by_pin.setdefault(pin, set()).add(entry["manifest"])
        if len(manifests_by_pin) > MAX_PINS:
            raise ValueError("Dependency pin count exceeds OSV lookup limit.")

    pins = sorted(manifests_by_pin)
    results = _query_osv(pins) if pins else []
    findings = []
    for pin, identifiers in zip(pins, results, strict=True):
        name, version = pin
        manifest, *related = sorted(manifests_by_pin[pin])
        for identifier in identifiers:
            findings.append({
                "rule": identifier, "category": "dependency", "severity": "warning",
                "path": manifest, "line": 0, "column": 0,
                "message": f"{name} {version} has a known advisory.",
                "suggested_action": "Check the advisory for affected versions and an available fix. "
                                    "If a compatible fixed version exists, update the pins in all listed "
                                    "manifests, run project tests, and scan again.",
                "documentation_url": f"https://osv.dev/vulnerability/{identifier}",
                "related_paths": related,
                "analyser": "osv",
            })
    status = "complete" if pins else "no_inputs"
    if skipped:
        status = "partial" if pins else "unavailable"
    return findings, {"status": status, "checked": len(pins), "skipped": skipped}
