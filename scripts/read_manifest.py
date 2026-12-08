#!/usr/bin/env python3
"""Read package.json, pyproject.toml, Cargo.toml, and go.mod into one JSON shape.

The output is what a README is allowed to quote: name, version, description,
scripts, bins, dependency names, and the repository URL the manifest
declares. It does not run the project and it does not look up a registry.

    python3 scripts/read_manifest.py .
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except json.JSONDecodeError as exc:
        raise SystemExit(f"{path}: invalid JSON ({exc})") from exc
    except OSError as exc:
        raise SystemExit(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected a JSON object")
    return data


def load_toml(path: Path) -> dict:
    if tomllib is None:
        raise SystemExit(f"{path}: tomllib is required (Python 3.11+).")
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise SystemExit(f"{path}: invalid TOML ({exc})") from exc
    except OSError as exc:
        raise SystemExit(f"{path}: {exc}") from exc
    if not isinstance(data, dict):
        raise SystemExit(f"{path}: expected a TOML table")
    return data


def cap(value: str, limit: int = 500) -> str:
    value = value.strip()
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def string_map(block: object) -> dict[str, str]:
    if not isinstance(block, dict):
        return {}
    result = {}
    for key, value in block.items():
        if isinstance(value, str):
            result[str(key)] = cap(value)
        elif isinstance(value, (int, float)):
            result[str(key)] = str(value)
    return result


def dep_names(block: object) -> dict[str, str]:
    """Keep name -> specifier. Drop nested tables that are not version specs."""
    if not isinstance(block, dict):
        return {}
    result = {}
    for key, value in block.items():
        if isinstance(value, str):
            result[str(key)] = value
        elif isinstance(value, dict):
            # Poetry and Cargo sometimes use { version = "1", features = [...] }.
            version = value.get("version")
            result[str(key)] = version if isinstance(version, str) else ""
        else:
            result[str(key)] = ""
    return result


def license_field(value: object) -> str | None:
    if isinstance(value, str) and value.strip():
        return value.strip()
    if isinstance(value, dict):
        for key in ("text", "name"):
            inner = value.get(key)
            if isinstance(inner, str) and inner.strip():
                return inner.strip()
        file_name = value.get("file")
        if isinstance(file_name, str):
            return f"file:{file_name}"
    return None


def clean_repo_url(value: object) -> str | None:
    """Normalize a manifest repository field to a plain https URL when possible."""
    if isinstance(value, dict):
        value = value.get("url")
    if not isinstance(value, str) or not value.strip():
        return None
    url = value.strip()
    # npm shorthand: "owner/repo" or "github:owner/repo".
    shorthand = re.match(r"^(?:github:)?([\w.-]+)/([\w.-]+)$", url)
    if shorthand:
        return f"https://github.com/{shorthand.group(1)}/{shorthand.group(2)}"
    url = re.sub(r"^git\+", "", url)
    scp = re.match(r"^(?:ssh://)?git@([^:/]+)[:/](.+)$", url)
    if scp:
        url = f"https://{scp.group(1)}/{scp.group(2)}"
    url = re.sub(r"^git://", "https://", url)
    return re.sub(r"\.git$", "", url.rstrip("/"))


def first_url(urls: object, keys: tuple[str, ...]) -> str | None:
    """Pick a URL from a [project.urls] style table, matching keys case-insensitively."""
    if not isinstance(urls, dict):
        return None
    lowered = {str(key).lower(): value for key, value in urls.items()}
    for key in keys:
        value = lowered.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def summarize_exports(exports: object) -> dict | str | None:
    if isinstance(exports, str):
        return exports
    if isinstance(exports, dict):
        # Keys only, plus a couple of common conditions. Avoid dumping a huge map.
        summary: dict[str, object] = {"keys": list(exports.keys())[:30]}
        for key in (".", "import", "require", "default"):
            if key in exports and isinstance(exports[key], str):
                summary[key] = exports[key]
        return summary
    return None


def from_package_json(data: dict) -> dict:
    bin_field = data.get("bin")
    bins: dict[str, str] = {}
    if isinstance(bin_field, str):
        name = data.get("name")
        bins[name if isinstance(name, str) else "bin"] = bin_field
    elif isinstance(bin_field, dict):
        bins = {str(key): str(value) for key, value in bin_field.items() if isinstance(value, str)}
    return {
        "source": "package.json",
        "ecosystem": "npm",
        "name": data.get("name") if isinstance(data.get("name"), str) else None,
        "version": data.get("version") if isinstance(data.get("version"), str) else None,
        "description": data.get("description") if isinstance(data.get("description"), str) else None,
        "license": license_field(data.get("license")),
        "repository": clean_repo_url(data.get("repository")),
        "homepage": data.get("homepage") if isinstance(data.get("homepage"), str) else None,
        "keywords": [k for k in data.get("keywords") or [] if isinstance(k, str)][:12],
        "private": bool(data.get("private")) if "private" in data else None,
        "package_manager": data.get("packageManager") if isinstance(data.get("packageManager"), str) else None,
        "engines": string_map(data.get("engines")),
        "scripts": string_map(data.get("scripts")),
        "bin": bins,
        "main": data.get("main") if isinstance(data.get("main"), str) else None,
        "exports": summarize_exports(data.get("exports")),
        "dependencies": dep_names(data.get("dependencies")),
        "dev_dependencies": dep_names(data.get("devDependencies")),
        "peer_dependencies": dep_names(data.get("peerDependencies")),
        "python_requires": None,
    }


def py_deps(values: object) -> dict[str, str]:
    """PEP 621 dependencies are strings, not a map. Split name from specifier."""
    result: dict[str, str] = {}
    if not isinstance(values, list):
        return result
    for entry in values:
        if not isinstance(entry, str):
            continue
        base = entry.split(";", 1)[0].strip()
        name = base
        spec = ""
        for separator in ("===", "==", ">=", "<=", "~=", "!=", ">", "<"):
            if separator in base:
                name, spec = base.split(separator, 1)
                spec = separator + spec
                break
        name = name.split("[", 1)[0].strip()
        if name:
            result[name] = spec.strip()
    return result


def from_pyproject(data: dict) -> dict:
    project = data.get("project") if isinstance(data.get("project"), dict) else {}
    poetry = {}
    tool = data.get("tool")
    if isinstance(tool, dict) and isinstance(tool.get("poetry"), dict):
        poetry = tool["poetry"]
    name = project.get("name") if isinstance(project.get("name"), str) else None
    if name is None and isinstance(poetry.get("name"), str):
        name = poetry["name"]
    version = project.get("version") if isinstance(project.get("version"), str) else None
    if version is None and isinstance(poetry.get("version"), str):
        version = poetry["version"]
    description = project.get("description") if isinstance(project.get("description"), str) else None
    if description is None and isinstance(poetry.get("description"), str):
        description = poetry["description"]
    scripts = string_map(project.get("scripts"))
    scripts.update(string_map(poetry.get("scripts")))
    dependencies = py_deps(project.get("dependencies"))
    if not dependencies:
        dependencies = dep_names(poetry.get("dependencies"))
        dependencies.pop("python", None)
    requires = project.get("requires-python")
    if not isinstance(requires, str):
        requires = poetry.get("dependencies", {}).get("python") if isinstance(poetry.get("dependencies"), dict) else None
        if not isinstance(requires, str):
            requires = None
    urls = project.get("urls") or poetry.get("urls")
    repository = first_url(urls, ("repository", "source", "source code", "code", "github"))
    if repository is None and isinstance(poetry.get("repository"), str):
        repository = poetry["repository"]
    homepage = first_url(urls, ("homepage", "home", "documentation"))
    if homepage is None and isinstance(poetry.get("homepage"), str):
        homepage = poetry["homepage"]
    keywords = project.get("keywords") or poetry.get("keywords") or []
    return {
        "source": "pyproject.toml",
        "ecosystem": "pypi",
        "name": name,
        "version": version,
        "description": description,
        "license": license_field(project.get("license")) or license_field(poetry.get("license")),
        "repository": clean_repo_url(repository),
        "homepage": homepage,
        "keywords": [k for k in keywords if isinstance(k, str)][:12],
        "private": None,
        "package_manager": None,
        "engines": {},
        "scripts": scripts,
        "bin": scripts,
        "main": None,
        "exports": None,
        "dependencies": dependencies,
        "dev_dependencies": {},
        "peer_dependencies": {},
        "python_requires": requires,
    }


def from_cargo(data: dict) -> dict:
    package = data.get("package") if isinstance(data.get("package"), dict) else {}
    bins = {}
    for entry in data.get("bin") or []:
        if isinstance(entry, dict) and isinstance(entry.get("name"), str):
            bins[entry["name"]] = entry.get("path") if isinstance(entry.get("path"), str) else "src/main.rs"
    lib = data.get("lib") if isinstance(data.get("lib"), dict) else {}
    return {
        "source": "Cargo.toml",
        "ecosystem": "crates",
        "name": package.get("name") if isinstance(package.get("name"), str) else None,
        "version": package.get("version") if isinstance(package.get("version"), str) else None,
        "description": package.get("description") if isinstance(package.get("description"), str) else None,
        "license": license_field(package.get("license")),
        "repository": clean_repo_url(package.get("repository")),
        "homepage": package.get("homepage") if isinstance(package.get("homepage"), str) else None,
        "keywords": [k for k in package.get("keywords") or [] if isinstance(k, str)][:12],
        "private": None,
        "package_manager": None,
        "engines": {},
        "scripts": {},
        "bin": bins,
        "main": lib.get("path") if isinstance(lib.get("path"), str) else ("src/lib.rs" if lib or (data.get("lib") is not None) else None),
        "exports": None,
        "dependencies": dep_names(data.get("dependencies")),
        "dev_dependencies": dep_names(data.get("dev-dependencies")),
        "peer_dependencies": {},
        "python_requires": None,
        "rust_version": package.get("rust-version") if isinstance(package.get("rust-version"), str) else None,
    }


def from_go_mod(path: Path) -> dict:
    """go.mod has no description, license, or version. The module path is the name."""
    module = None
    go_version = None
    requires: dict[str, str] = {}
    in_block = False
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise SystemExit(f"{path}: {exc}") from exc
    for raw in text.splitlines():
        line = raw.split("//", 1)[0].strip()
        if not line:
            continue
        if in_block:
            if line == ")":
                in_block = False
            else:
                parts = line.split()
                requires[parts[0]] = parts[1] if len(parts) > 1 else ""
            continue
        if line.startswith("module "):
            module = line.split(None, 1)[1].strip().strip('"')
        elif line.startswith("go "):
            go_version = line.split(None, 1)[1].strip()
        elif line.startswith("require ("):
            in_block = True
        elif line.startswith("require "):
            parts = line.split()
            requires[parts[1]] = parts[2] if len(parts) > 2 else ""
    repository = None
    if module and re.match(r"^(github\.com|gitlab\.com|bitbucket\.org)/[^/]+/[^/]+", module):
        repository = "https://" + "/".join(module.split("/")[:3])
    return {
        "source": "go.mod",
        "ecosystem": "go",
        "name": module,
        "version": None,
        "description": None,
        "license": None,
        "repository": repository,
        "homepage": None,
        "keywords": [],
        "private": None,
        "package_manager": None,
        "engines": {"go": go_version} if go_version else {},
        "scripts": {},
        "bin": {},
        "main": None,
        "exports": None,
        "dependencies": requires,
        "dev_dependencies": {},
        "peer_dependencies": {},
        "python_requires": None,
    }


def read_manifests(root: Path) -> dict:
    manifests = []
    package_json = root / "package.json"
    pyproject = root / "pyproject.toml"
    cargo = root / "Cargo.toml"
    go_mod = root / "go.mod"
    if package_json.is_file():
        manifests.append(from_package_json(load_json(package_json)))
    if pyproject.is_file():
        manifests.append(from_pyproject(load_toml(pyproject)))
    if cargo.is_file():
        manifests.append(from_cargo(load_toml(cargo)))
    if go_mod.is_file():
        manifests.append(from_go_mod(go_mod))
    primary = manifests[0] if manifests else None
    return {
        "path": str(root.resolve()),
        "found": [item["source"] for item in manifests],
        "primary": primary,
        "manifests": manifests,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Normalize package.json, pyproject.toml, Cargo.toml, and go.mod.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root. Defaults to the current directory.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    json.dump(read_manifests(root), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
