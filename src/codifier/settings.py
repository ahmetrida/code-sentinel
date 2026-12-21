"""Read explicit scan settings from a project manifest."""
import math
import re

DEFAULT_RULES = ("C90", "E9", "F", "S")
DEFAULT_SCAN_SCOPE = {"exclude": [], "select": list(DEFAULT_RULES)}
THRESHOLD_DEFAULTS = {"max_errors": 0, "max_warnings": 0, "min_coverage": None}
SELECTOR = re.compile(r"[A-Z][A-Z0-9]*")


def _exclude_paths(values):
    if not isinstance(values, list):
        raise ValueError("tool.codifier.exclude must be an array of relative paths.")
    paths = []
    for value in values:
        if (not isinstance(value, str) or not value or any(char in value for char in "\\:*?[]")
                or any(not part or part in {".", ".."} for part in value.split("/"))):
            raise ValueError("tool.codifier.exclude requires exact root-relative paths using '/'.")
        paths.append(value)
    return sorted(set(paths))


def _rule_selectors(values):
    if (not isinstance(values, list) or not values
            or not all(isinstance(value, str) and SELECTOR.fullmatch(value) for value in values)):
        raise ValueError("tool.codifier.select must contain Ruff rule codes or prefixes.")
    return sorted(set(values))


def project_settings(manifest):
    tool = manifest.get("tool", {})
    if not isinstance(tool, dict):
        raise ValueError("Expected a [tool] table in pyproject.toml.")
    options = tool.get("codifier", {})
    if not isinstance(options, dict):
        raise ValueError("Expected a [tool.codifier] table in pyproject.toml.")
    unsupported = options.keys() - (THRESHOLD_DEFAULTS.keys() | DEFAULT_SCAN_SCOPE.keys())
    if unsupported:
        raise ValueError("Unknown [tool.codifier] settings: " + ", ".join(sorted(unsupported)))
    scope = {
        "exclude": _exclude_paths(options.get("exclude", [])),
        "select": _rule_selectors(options.get("select", list(DEFAULT_RULES))),
    }
    thresholds = {key: options.get(key, default) for key, default in THRESHOLD_DEFAULTS.items()}
    for key in ("max_errors", "max_warnings"):
        value = thresholds[key]
        if type(value) is not int or value < 0:
            raise ValueError(f"tool.codifier.{key} must be a non-negative integer.")
    coverage = thresholds["min_coverage"]
    if coverage is not None and (type(coverage) not in (int, float)
                                 or not 0 <= coverage <= 100 or not math.isfinite(coverage)):
        raise ValueError("tool.codifier.min_coverage must be a number from 0 to 100.")
    return scope, thresholds
