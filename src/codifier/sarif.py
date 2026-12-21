"""Export current findings as SARIF 2.1.0."""
import json
from urllib.parse import quote

SARIF_SCHEMA = "https://json.schemastore.org/sarif-2.1.0-rtm.5.json"
PROJECT_URL = "https://github.com/ahmetrida/codifier"


def _location(path):
    return {"physicalLocation": {"artifactLocation": {"uri": quote(path, safe="/", errors="surrogatepass")}}}


def render_sarif(report):
    rules = {}
    results = []
    for finding in report["findings"]:
        rule_id = finding["rule"]
        if rule_id not in rules:
            rule = {
                "id": rule_id,
                "shortDescription": {"text": f"{finding['analyser']} {rule_id}"},
                "help": {"text": finding["suggested_action"]},
            }
            if finding.get("documentation_url"):
                rule["helpUri"] = finding["documentation_url"]
            rules[rule_id] = rule

        location = _location(finding["path"])
        if finding["line"] > 0:
            region = {"startLine": finding["line"]}
            if finding["column"] > 0:
                region["startColumn"] = finding["column"]
            location["physicalLocation"]["region"] = region
        result = {
            "ruleId": rule_id,
            "level": finding["severity"],
            "message": {"text": finding["message"]},
            "locations": [location],
            "partialFingerprints": {"codifierFindingId/v1": finding["id"]},
        }
        if finding.get("related_paths"):
            result["relatedLocations"] = [
                {"id": index, **_location(path)} for index, path in enumerate(finding["related_paths"], 1)
            ]
        if finding.get("baseline_status") in {"new", "existing"}:
            result["baselineState"] = "new" if finding["baseline_status"] == "new" else "unchanged"
        results.append(result)

    driver = {"name": "Codifier", "informationUri": PROJECT_URL, "rules": list(rules.values())}
    version = report["metadata"]["versions"]["codifier"]
    if version is not None:
        driver["version"] = version
    document = {
        "$schema": SARIF_SCHEMA,
        "version": "2.1.0",
        "runs": [{
            "tool": {"driver": driver},
            "columnKind": "unicodeCodePoints",
            "invocations": [{"executionSuccessful": report["scan"]["status"] == "completed"}],
            "results": results,
        }],
    }
    return json.dumps(document, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
