"""Classify finding context without importing scanned code."""
from pathlib import PurePosixPath


def source_scope(path):
    parts = PurePosixPath(path).parts
    name = parts[-1]
    if "tests" in parts[:-1] or "test" in parts[:-1] or name.startswith("test_") or name.endswith("_test.py"):
        return "test"
    return "production"


def finding_scope(finding):
    return "dependency" if finding["category"] == "dependency" else source_scope(finding["path"])


def finding_evidence(finding):
    if finding["rule"] == "invalid-syntax":
        return "syntax_error"
    if finding["category"] == "dependency":
        return "advisory_match"
    return "review_needed"
