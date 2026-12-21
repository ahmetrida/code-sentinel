"""Collect local report context without accessing remotes."""
from importlib.metadata import PackageNotFoundError, version
import platform
import subprocess


def _package_version(package):
    try:
        return version(package)
    except PackageNotFoundError:
        return None


def _git_value(root, *args):
    try:
        result = subprocess.run(
            ["git", "-C", str(root), *args], capture_output=True, check=True,
            encoding="utf-8", errors="replace", timeout=2,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    return result.stdout.strip() or None


def scan_provenance(root):
    commit = _git_value(root, "rev-parse", "--verify", "HEAD")
    branch = _git_value(root, "symbolic-ref", "--quiet", "--short", "HEAD") if commit else None
    return {
        "project": root.name or "Project",
        "git": {"commit": commit, "branch": branch},
        "versions": {
            "codifier": _package_version("codifier"),
            "python": platform.python_version(),
            "ruff": _package_version("ruff"),
        },
    }
