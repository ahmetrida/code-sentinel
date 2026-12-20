"""Evaluate explicit quality thresholds."""
import math


def evaluate(findings, coverage, max_errors=0, max_warnings=0, min_coverage=None):
    if max_errors < 0 or max_warnings < 0:
        raise ValueError("Finding thresholds must be non-negative.")
    if min_coverage is not None and (not math.isfinite(min_coverage) or not 0 <= min_coverage <= 100):
        raise ValueError("Minimum coverage must be between 0 and 100.")
    errors = sum(item["severity"] == "error" for item in findings)
    warnings = sum(item["severity"] == "warning" for item in findings)
    failures = []
    if errors > max_errors:
        failures.append(f"Error threshold exceeded: found {errors}, allowed {max_errors}.")
    if warnings > max_warnings:
        failures.append(f"Warning threshold exceeded: found {warnings}, allowed {max_warnings}.")
    if min_coverage is not None:
        if coverage["status"] != "available":
            return {"status": "incomplete", "errors": errors, "warnings": warnings,
                    "failures": failures + [f"Required coverage is unavailable. Minimum: {min_coverage:g}%."]}
        if coverage["line_rate"] < min_coverage / 100:
            failures.append(f"Minimum coverage not met: found {coverage['line_rate']:.4%}, "
                            f"required {min_coverage:g}%.")
    return {"status": "failed" if failures else "passed", "errors": errors,
            "warnings": warnings, "failures": failures}
