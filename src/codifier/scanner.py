"""Read-only Python scanning."""
import json
import os
from pathlib import Path
import subprocess
import sys

from .duplication import detect_duplicates

EXCLUDED = {".git", ".venv", "venv", "__pycache__", ".ruff_cache", ".pytest_cache", "node_modules", "build", "dist"}
MAX_BYTES = 2_000_000
MAX_FILES = 1000

def discover(root: Path):
    def on_error(error):
        raise error
    for directory, dirs, files in os.walk(root, followlinks=False, onerror=on_error):
        base = Path(directory)
        dirs[:] = sorted(d for d in dirs if d not in EXCLUDED
                         and not (base / d).is_symlink()
                         and (base / d).resolve().is_relative_to(root))
        for name in sorted(files):
            path = base / name
            if path.suffix == ".py" and not path.is_symlink() and path.is_file() and path.resolve().is_relative_to(root):
                yield path

def scan(root: Path):
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Scan root must be a directory.")
    findings = []
    sources = []
    total_bytes = 0
    for index, path in enumerate(discover(root)):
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
        result = subprocess.run(
            [sys.executable, "-m", "ruff", "check", "--isolated", "--no-cache",
             "--no-fix", "--select", "E9,F,C90,S", "--output-format", "json", "--stdin-filename", "source.py", "-"],
            input=data, capture_output=True, timeout=30, cwd=Path(__file__).resolve().parent,
        )
        if result.returncode not in (0, 1):
            raise RuntimeError(f"Ruff failed for {relative}")
        for item in json.loads(result.stdout):
            rule = item.get("code") or "invalid-syntax"
            findings.append({
                "rule": rule, "category": ("security" if rule.startswith("S") else
                             "maintainability" if rule.startswith("C90") or rule == "F401"
                             else "reliability"),
                "severity": "warning" if rule == "F401" or rule.startswith(("C90", "S")) else "error",
                "path": relative, "line": item["location"]["row"],
                "column": item["location"]["column"],
                "message": item["message"], "suggested_action": "Review the Ruff rule and correct the source.",
                "analyser": "ruff",
            })
    return findings + detect_duplicates(sources)
