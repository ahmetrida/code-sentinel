"""Read-only Python scanning."""
import ast
import json
import os
from pathlib import Path
import subprocess
import sys

from .baseline import finding_fingerprint
from .duplication import detect_duplicates
from .finding_context import source_scope
from .settings import DEFAULT_RULES

EXCLUDED = {".git", ".venv", "venv", "__pycache__", ".ruff_cache", ".pytest_cache", "node_modules", "build", "dist"}
MAX_BYTES = 2_000_000
MAX_FILES = 1000
RUFF_CWD = Path(__file__).resolve().parent
RUFF_MODULE = (sys.executable, "-m", "ruff")
RUFF_RULE_DOCS = "https://docs.astral.sh/ruff/rules/"
RUFF_GUIDANCE = {
    "S101": (
        "assert",
        "Check whether the assertion enforces a condition the application needs at runtime. "
        "For required checks, use an explicit condition and handle failure. Assertions in tests "
        "may be intentional.",
    ),
    "S105": (
        "hardcoded-password-string",
        "Check whether the string is a real secret or a test value. For a real credential, "
        "replace it with a runtime secret and rotate the exposed value.",
    ),
    "S603": (
        "subprocess-without-shell-equals-true",
        "Check whether external input can choose the command or its arguments. "
        "Keep the program fixed, validate inputs against the values the program expects, "
        "and pass arguments as a list.",
    ),
    "S607": (
        "start-process-with-partial-path",
        "Check which executable the program will find on PATH. Use a trusted absolute "
        "path or resolve the executable from an approved installation directory.",
    ),
    "F821": (
        "undefined-name",
        "Check the spelling and ensure the name is assigned or imported on every path "
        "that reaches this line. Run the tests for the affected code.",
    ),
    "F841": (
        "unused-variable",
        "Remove the unused assignment if its value is unnecessary. Preserve the call "
        "if it has side effects. Prefix an intentionally unused local name with an underscore.",
    ),
    "F401": (
        "unused-import",
        "Remove the unused import. If it is part of the module's public API, "
        "make the re-export explicit and check that callers can still import it.",
    ),
    "C901": (
        "complex-structure",
        "Identify which branches handle separate tasks. Extract those tasks into "
        "small functions and test the original decision paths.",
    ),
}


def _ruff_command():
    # Resolve Ruff from the same directory as the module launcher. Importing
    # Ruff here could load a same-named module from the project being scanned.
    try:
        result = subprocess.run(
            [sys.executable, "-c",
             "import json; from ruff import find_ruff_bin; print(json.dumps(find_ruff_bin()))"],
            cwd=RUFF_CWD, capture_output=True, timeout=5, check=True,
        )
        binary = Path(json.loads(result.stdout))
        if binary.is_absolute() and binary.is_file():
            return (str(binary),)
    except (OSError, subprocess.SubprocessError, ValueError, TypeError):
        pass
    return RUFF_MODULE

def discover(root: Path, *, excluded_paths=()):
    excluded_paths = frozenset(excluded_paths)

    def on_error(error):
        raise error
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=on_error):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED
                         and (base / d).relative_to(root).as_posix() not in excluded_paths
                         and not (base / d).is_symlink()
                         and (base / d).resolve().is_relative_to(root))
        for name in sorted(files):
            path = base / name
            if (path.suffix == ".py" and path.relative_to(root).as_posix() not in excluded_paths
                    and not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(root)):
                yield path

def scan(root: Path):
    findings, _ = scan_project(root)
    return findings


def _test_assertions(path, data, diagnostics):
    if source_scope(path) != "test" or not any(item.get("code") == "S101" for item in diagnostics):
        return set()
    try:
        tree = ast.parse(data)
    except (SyntaxError, ValueError, RecursionError):
        return set()
    return {
        statement.lineno
        for node in ast.walk(tree)
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)) and node.name.startswith("test_")
        for statement in node.body
        if isinstance(statement, ast.Assert)
    }


def scan_project(root: Path, *, excluded_paths=(), select=DEFAULT_RULES):
    """Return findings and the number of Python files analysed."""
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Scan root must be a directory.")
    findings = []
    sources = []
    total_bytes = 0
    ruff = None
    selection = ",".join(select)
    for index, path in enumerate(discover(root, excluded_paths=excluded_paths)):
        if index >= MAX_FILES:
            raise ValueError("Source count exceeds scan limit.")
        relative = path.relative_to(root).as_posix()
        with path.open("rb") as source:
            data = source.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError(f"Source exceeds size limit: {relative}")
        total_bytes += len(data)
        if total_bytes > 20_000_000:
            raise ValueError('Total source size exceeds scan limit.')
        sources.append((relative, data))
        if ruff is None:
            ruff = _ruff_command()
        result = subprocess.run(
            [*ruff, "check", "--isolated", "--no-cache",
             "--no-fix", "--select", selection, "--output-format", "json", "--stdin-filename", "source.py", "-"],
            input=data, capture_output=True, timeout=30, cwd=RUFF_CWD,
        )
        if result.returncode not in (0, 1):
            raise RuntimeError(f"Ruff failed for {relative}")
        diagnostics = json.loads(result.stdout)
        source_lines = data.splitlines() if diagnostics else []
        test_assertions = _test_assertions(relative, data, diagnostics)
        for item in diagnostics:
            rule = item.get("code") or "invalid-syntax"
            if rule == "S101" and item["location"]["row"] in test_assertions:
                continue
            finding = {
                "rule": rule, "category": ("security" if rule.startswith("S") else
                             "maintainability" if rule.startswith("C90") or rule == "F401"
                             else "reliability"),
                "severity": "warning" if rule == "F401" or rule.startswith(("C90", "S")) else "error",
                "path": relative, "line": item["location"]["row"],
                "column": item["location"]["column"],
                "message": item["message"], "suggested_action": "Review the Ruff rule and correct the source.",
                "analyser": "ruff",
            }
            if rule in RUFF_GUIDANCE:
                slug, action = RUFF_GUIDANCE[rule]
                finding["suggested_action"] = action
                finding["documentation_url"] = RUFF_RULE_DOCS + slug + "/"
            line = finding["line"]
            context = source_lines[line - 1].strip() if 1 <= line <= len(source_lines) else b""
            finding["fingerprint"] = finding_fingerprint(
                finding, context + b"\0" + item["message"].encode("utf-8", errors="surrogatepass")
            )
            findings.append(finding)
    return findings + detect_duplicates(sources), len(sources)
