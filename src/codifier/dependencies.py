"""Read declared dependencies without installing or resolving packages."""
import tomllib

MAX_BYTES = 2_000_000


def inventory(root):
    result = []
    for name in ("pyproject.toml", "requirements.txt"):
        path = root / name
        if not path.exists():
            continue
        if path.is_symlink() or not path.is_file() or not path.resolve().is_relative_to(root):
            raise ValueError(f"Unsafe dependency manifest: {name}")
        with path.open("rb") as stream:
            data = stream.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError(f"Manifest exceeds size limit: {name}")
        if name == "pyproject.toml":
            project = tomllib.loads(data.decode("utf-8")).get("project", {})
            if not isinstance(project, dict):
                raise ValueError("Expected a project table in pyproject.toml.")
            optional = project.get("optional-dependencies", {})
            if not isinstance(optional, dict):
                raise ValueError("Expected an optional-dependencies table in pyproject.toml.")
            groups = [("default", project.get("dependencies", [])), *optional.items()]
            for group, entries in groups:
                if not isinstance(entries, list) or not all(isinstance(entry, str) for entry in entries):
                    raise ValueError("Expected dependency lists of strings in pyproject.toml.")
                for entry in entries:
                    result.append({"manifest": name, "group": group, "requirement": entry})
        else:
            for line in data.decode("utf-8-sig").splitlines():
                line = line.strip()
                if line and not line.startswith(("#", "-")):
                    result.append({"manifest": name, "group": "default", "requirement": line})
    return result
