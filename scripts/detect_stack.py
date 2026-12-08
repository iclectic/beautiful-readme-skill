#!/usr/bin/env python3
"""Detect the primary language, framework, and project type of a repository.

Prints JSON to stdout. Facts come from filenames and manifests only. The
install_hints are labeled with a confidence so a README writer can refuse
the low-confidence ones (a registry install for a package that may be
unpublished).

    python3 scripts/detect_stack.py .
    python3 scripts/detect_stack.py /path/to/repo
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import SKIP_DIRS  # noqa: E402

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.11+ has tomllib
    tomllib = None  # type: ignore

# Extensions that count toward the primary language. Config, docs, and
# generated lockfiles are intentionally absent.
LANGUAGE_BY_EXT = {
    ".py": "Python",
    ".js": "JavaScript",
    ".mjs": "JavaScript",
    ".cjs": "JavaScript",
    ".jsx": "JavaScript",
    ".ts": "TypeScript",
    ".tsx": "TypeScript",
    ".rs": "Rust",
    ".go": "Go",
    ".rb": "Ruby",
    ".php": "PHP",
    ".java": "Java",
    ".kt": "Kotlin",
    ".kts": "Kotlin",
    ".swift": "Swift",
    ".cs": "C#",
    ".cpp": "C++",
    ".cc": "C++",
    ".cxx": "C++",
    ".c": "C",
    ".h": "C",
    ".hpp": "C++",
    ".sh": "Shell",
    ".bash": "Shell",
    ".ps1": "PowerShell",
    ".lua": "Lua",
    ".ex": "Elixir",
    ".exs": "Elixir",
    ".scala": "Scala",
    ".dart": "Dart",
    ".vue": "Vue",
    ".svelte": "Svelte",
    ".r": "R",
    ".jl": "Julia",
}

# Dependency name -> (framework label, project type it implies).
# First match in this order wins, so specific frameworks beat generic ones
# (Next.js before React, FastAPI before a generic web label).
JS_FRAMEWORKS = [
    ("next", "Next.js", "app"),
    ("nuxt", "Nuxt", "app"),
    ("@sveltejs/kit", "SvelteKit", "app"),
    ("svelte", "Svelte", "app"),
    ("astro", "Astro", "app"),
    ("@remix-run/node", "Remix", "app"),
    ("@remix-run/react", "Remix", "app"),
    ("gatsby", "Gatsby", "app"),
    ("@angular/core", "Angular", "app"),
    ("vue", "Vue", "app"),
    ("react-native", "React Native", "app"),
    ("electron", "Electron", "app"),
    ("express", "Express", "api"),
    ("fastify", "Fastify", "api"),
    ("hono", "Hono", "api"),
    ("koa", "Koa", "api"),
    ("react", "React", "app"),
]

JS_CLI = ["commander", "yargs", "meow", "cac", "clipanion"]

PY_FRAMEWORKS = [
    ("fastapi", "FastAPI", "api"),
    ("django", "Django", "app"),
    ("flask", "Flask", "app"),
    ("streamlit", "Streamlit", "app"),
    ("starlette", "Starlette", "api"),
]

PY_CLI = ["typer", "click"]

RUST_API = ["axum", "actix-web", "rocket", "warp"]
RUST_CLI = ["clap"]

GO_API = ["gin-gonic/gin", "labstack/echo", "gofiber/fiber", "go-chi/chi"]
GO_CLI = ["spf13/cobra", "urfave/cli"]

MAX_FILES = 20000


def read_text(path: Path, limit: int = 200_000) -> str:
    try:
        return path.read_text(encoding="utf-8", errors="replace")[:limit]
    except OSError:
        return ""


def load_json(path: Path) -> dict | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def load_toml(path: Path) -> dict | None:
    if tomllib is None or not path.is_file():
        return None
    try:
        with path.open("rb") as handle:
            data = tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return None
    return data if isinstance(data, dict) else None


def walk_code(root: Path) -> tuple[Counter, bool]:
    """Count source files by language. The bool is True when the walk hit the cap.

    Directories in SKIP_DIRS are pruned before they are walked, so a
    node_modules tree does not dominate the scan.
    """
    counts: Counter = Counter()
    seen = 0
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for filename in filenames:
            seen += 1
            if seen > MAX_FILES:
                return counts, True
            language = LANGUAGE_BY_EXT.get(Path(filename).suffix.lower())
            if language:
                counts[language] += 1
    return counts, False


def rel(root: Path, path: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


def sniff_license(root: Path) -> dict | None:
    """Read a license file. Does not guess a license that is not written down."""
    candidates = []
    for path in sorted(root.iterdir()) if root.is_dir() else []:
        name = path.name.lower()
        if path.is_file() and (name == "license" or name.startswith("license.") or name.startswith("licence")):
            candidates.append(path)
    if not candidates:
        copying = root / "COPYING"
        if copying.is_file():
            candidates.append(copying)
    if not candidates:
        return None
    path = candidates[0]
    text = read_text(path, limit=4000)
    head = text.lower()
    spdx = None
    if "permission is hereby granted, free of charge" in head or "mit license" in head:
        spdx = "MIT"
    elif "apache license" in head and "version 2.0" in head:
        spdx = "Apache-2.0"
    elif "gnu general public license" in head and "version 3" in head:
        spdx = "GPL-3.0"
    elif "gnu general public license" in head and "version 2" in head:
        spdx = "GPL-2.0"
    elif "gnu lesser general public license" in head:
        spdx = "LGPL"
    elif "mozilla public license" in head and "2.0" in head:
        spdx = "MPL-2.0"
    elif "bsd 3-clause" in head or "redistribution and use in source and binary forms" in head:
        spdx = "BSD-3-Clause"
    elif "isc license" in head:
        spdx = "ISC"
    elif "unlicense" in head:
        spdx = "Unlicense"
    return {"file": path.name, "spdx": spdx, "spdx_source": "license file text" if spdx else None}


def dependency_names(package_json: dict) -> list[str]:
    names: list[str] = []
    for key in ("dependencies", "devDependencies", "peerDependencies"):
        block = package_json.get(key) or {}
        if isinstance(block, dict):
            names.extend(block.keys())
    return names


def detect_js(package_json: dict) -> tuple[str | None, str | None, list[str]]:
    names = set(dependency_names(package_json))
    signals = []
    framework = None
    implied = None
    for dep, label, kind in JS_FRAMEWORKS:
        if dep in names:
            framework = label
            implied = kind
            signals.append(f"package.json depends on {dep}")
            break
    for dep in JS_CLI:
        if dep in names:
            signals.append(f"package.json depends on {dep}")
            if implied is None:
                implied = "cli"
                framework = framework or dep
            break
    return framework, implied, signals


def pyproject_dependencies(data: dict) -> list[str]:
    names: list[str] = []
    project = data.get("project") or {}
    for dep in project.get("dependencies") or []:
        if isinstance(dep, str):
            names.append(dep.split("[", 1)[0].split(">", 1)[0].split("<", 1)[0].split("=", 1)[0].split(";", 1)[0].strip().lower())
    poetry = ((data.get("tool") or {}).get("poetry") or {}).get("dependencies") or {}
    if isinstance(poetry, dict):
        names.extend(name.lower() for name in poetry if name.lower() != "python")
    return names


def detect_python(dep_names: list[str]) -> tuple[str | None, str | None, list[str]]:
    signals = []
    framework = None
    implied = None
    lookup = set(dep_names)
    for dep, label, kind in PY_FRAMEWORKS:
        if dep in lookup:
            framework = label
            implied = kind
            signals.append(f"Python dependency {dep}")
            break
    for dep in PY_CLI:
        if dep in lookup:
            signals.append(f"Python dependency {dep}")
            if implied is None:
                implied = "cli"
                framework = framework or dep.capitalize()
            break
    return framework, implied, signals


def list_workflows(root: Path) -> list[str]:
    workflow_dir = root / ".github" / "workflows"
    found = []
    if workflow_dir.is_dir():
        for path in sorted(workflow_dir.iterdir()):
            if path.suffix.lower() in {".yml", ".yaml"} and path.is_file():
                found.append(rel(root, path))
    extras = [
        ".gitlab-ci.yml",
        "Jenkinsfile",
        "azure-pipelines.yml",
        ".circleci/config.yml",
    ]
    for extra in extras:
        if (root / extra).is_file():
            found.append(extra)
    return found


def list_docs(root: Path) -> list[str]:
    docs = []
    for path in sorted(root.iterdir()) if root.is_dir() else []:
        if not path.is_file():
            continue
        lowered = path.name.lower()
        if lowered.startswith("readme") or lowered in {"changelog.md", "contributing.md", "skill.md", "code_of_conduct.md"} or lowered.startswith("license"):
            docs.append(path.name)
    docs_dir = root / "docs"
    if docs_dir.is_dir():
        docs.append("docs/")
    return docs


def skill_name(root: Path) -> str | None:
    """Read the name field from SKILL.md frontmatter. Returns None if it is absent."""
    path = root / "SKILL.md"
    if not path.is_file():
        return None
    text = read_text(path, limit=4000)
    if not text.startswith("---"):
        return None
    end = text.find("\n---", 3)
    if end == -1:
        return None
    for line in text[3:end].splitlines():
        if line.startswith("name:"):
            value = line.split(":", 1)[1].strip().strip("\"'")
            return value or None
    return None


def entry_points(root: Path, package_json: dict | None, pyproject: dict | None, cargo: dict | None) -> list[str]:
    found: list[str] = []
    if package_json:
        main = package_json.get("main")
        if isinstance(main, str):
            found.append(f"package.json main: {main}")
        bin_field = package_json.get("bin")
        if isinstance(bin_field, str):
            found.append(f"package.json bin: {bin_field}")
        elif isinstance(bin_field, dict):
            for key, value in bin_field.items():
                found.append(f"package.json bin {key}: {value}")
    if pyproject:
        scripts = (pyproject.get("project") or {}).get("scripts") or {}
        if isinstance(scripts, dict):
            for key, value in scripts.items():
                found.append(f"pyproject script {key}: {value}")
        poetry_scripts = (((pyproject.get("tool") or {}).get("poetry") or {}).get("scripts")) or {}
        if isinstance(poetry_scripts, dict):
            for key, value in poetry_scripts.items():
                found.append(f"poetry script {key}: {value}")
    if cargo:
        for bin_entry in cargo.get("bin") or []:
            if isinstance(bin_entry, dict):
                found.append(
                    f"cargo bin {bin_entry.get('name', '')}: {bin_entry.get('path', 'src/main.rs')}"
                )
    conventional = [
        "src/main.rs",
        "src/lib.rs",
        "src/main.go",
        "main.go",
        "main.py",
        "app.py",
        "manage.py",
        "src/index.ts",
        "src/index.js",
        "app/page.tsx",
        "app/page.jsx",
        "index.html",
        "SKILL.md",
    ]
    for relative in conventional:
        if (root / relative).is_file() and relative not in found:
            found.append(relative)
    return found


def install_hints(root: Path, package_json: dict | None, pyproject: dict | None, cargo: dict | None, project_type: str) -> list[dict]:
    """Commands a README might show. Low confidence means do not print it yet."""
    hints = []
    if package_json:
        manager = "npm"
        install = "npm install"
        if (root / "pnpm-lock.yaml").is_file():
            manager, install = "pnpm", "pnpm install"
        elif (root / "yarn.lock").is_file():
            manager, install = "yarn", "yarn"
        elif (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
            manager, install = "bun", "bun install"
        hints.append({
            "command": install,
            "confidence": "high",
            "reason": f"{manager} lockfile or package.json is in the repo. This installs local dependencies.",
        })
        scripts = package_json.get("scripts") or {}
        if isinstance(scripts, dict):
            for script_name in ("dev", "start", "test"):
                if script_name in scripts:
                    runner = {"npm": "npm run", "pnpm": "pnpm", "yarn": "yarn", "bun": "bun run"}[manager]
                    command = f"{runner} {script_name}" if manager != "yarn" else f"yarn {script_name}"
                    if manager == "pnpm":
                        command = f"pnpm {script_name}"
                    hints.append({
                        "command": command,
                        "confidence": "high",
                        "reason": f"package.json scripts.{script_name} exists.",
                    })
        name = package_json.get("name")
        if isinstance(name, str) and not package_json.get("private") and project_type in {"library", "cli"}:
            hints.append({
                "command": f"npm install {name}",
                "confidence": "low",
                "reason": "package.json has a public name. Confirm the package is actually published before printing this.",
            })
    if pyproject is not None or (root / "setup.py").is_file() or (root / "requirements.txt").is_file():
        if (root / "poetry.lock").is_file():
            hints.append({
                "command": "poetry install",
                "confidence": "high",
                "reason": "poetry.lock is present.",
            })
        elif (root / "uv.lock").is_file():
            hints.append({
                "command": "uv sync",
                "confidence": "high",
                "reason": "uv.lock is present.",
            })
        if pyproject is not None or (root / "setup.py").is_file():
            hints.append({
                "command": "pip install -e .",
                "confidence": "high",
                "reason": "Local editable install from the checkout. Safe when the package is not confirmed on PyPI.",
            })
        elif (root / "requirements.txt").is_file():
            hints.append({
                "command": "pip install -r requirements.txt",
                "confidence": "high",
                "reason": "requirements.txt is present.",
            })
        project = (pyproject or {}).get("project") or {}
        poetry_name = (((pyproject or {}).get("tool") or {}).get("poetry") or {}).get("name")
        name = project.get("name") or poetry_name
        if isinstance(name, str):
            hints.append({
                "command": f"pip install {name}",
                "confidence": "low",
                "reason": "Manifest has a name. Confirm the package is on PyPI before printing this.",
            })
    if cargo is not None:
        package = cargo.get("package") or {}
        name = package.get("name")
        if project_type == "cli":
            hints.append({
                "command": "cargo install --path .",
                "confidence": "high",
                "reason": "Installs the binary from this checkout. Does not assume crates.io.",
            })
        else:
            hints.append({
                "command": "cargo build",
                "confidence": "high",
                "reason": "Cargo.toml is present.",
            })
        if isinstance(name, str):
            hints.append({
                "command": f"cargo add {name}" if project_type == "library" else f"cargo install {name}",
                "confidence": "low",
                "reason": "Confirm the crate is published before printing a crates.io command.",
            })
    return hints


def choose_type(
    implied: str | None,
    package_json: dict | None,
    pyproject: dict | None,
    cargo: dict | None,
    root: Path,
    skill: str | None,
) -> tuple[str, list[str]]:
    """Priority: app, api, cli, skill, library, unknown. The agent may override."""
    signals: list[str] = []
    bin_field = (package_json or {}).get("bin")
    has_bin = bool(bin_field)
    scripts = ((pyproject or {}).get("project") or {}).get("scripts") or {}
    poetry_scripts = (((pyproject or {}).get("tool") or {}).get("poetry") or {}).get("scripts") or {}
    has_py_scripts = bool(scripts) or bool(poetry_scripts)
    has_cargo_bin = bool((cargo or {}).get("bin")) or (root / "src" / "main.rs").is_file()
    has_lib = (root / "src" / "lib.rs").is_file() or bool((package_json or {}).get("main"))

    if implied == "app":
        signals.append("framework implies an app")
        return "app", signals
    if implied == "api":
        signals.append("framework implies an API")
        return "api", signals
    if implied == "cli" or has_bin or has_py_scripts or (has_cargo_bin and not has_lib):
        signals.append("a bin, script entry, or CLI dependency is present")
        return "cli", signals
    if skill and implied is None:
        signals.append("SKILL.md with a name field is at the repo root")
        return "skill", signals
    if package_json or pyproject or cargo:
        signals.append("a package manifest is present and no app or CLI signal won")
        return "library", signals
    if (root / "index.html").is_file():
        signals.append("index.html is present")
        return "app", signals
    return "unknown", signals


def primary_language(counts: Counter, root: Path) -> str | None:
    if not counts:
        return None
    # TypeScript wins a near-tie when a tsconfig exists, because a Next/Vite
    # app often has a handful of leftover .js config files.
    ts = counts.get("TypeScript", 0)
    js = counts.get("JavaScript", 0)
    if ts and js and (root / "tsconfig.json").is_file() and ts >= js * 0.5:
        counts = counts.copy()
        counts["TypeScript"] += js
        counts["JavaScript"] = 0
    return counts.most_common(1)[0][0]


def detect(root: Path) -> dict:
    root = root.resolve()
    counts, truncated = walk_code(root)
    total = sum(counts.values()) or 1
    languages = [
        {"name": name, "files": n, "share": round(n / total, 3)}
        for name, n in counts.most_common()
    ]
    package_json = load_json(root / "package.json") if (root / "package.json").is_file() else None
    pyproject = load_toml(root / "pyproject.toml") if (root / "pyproject.toml").is_file() else None
    cargo = load_toml(root / "Cargo.toml") if (root / "Cargo.toml").is_file() else None

    framework = None
    implied = None
    signals: list[str] = []
    if package_json:
        framework, implied, signals = detect_js(package_json)
    py_deps: list[str] = []
    if pyproject:
        py_deps.extend(pyproject_dependencies(pyproject))
    requirements = root / "requirements.txt"
    if requirements.is_file():
        for line in read_text(requirements).splitlines():
            line = line.strip()
            if not line or line.startswith("#") or line.startswith("-"):
                continue
            py_deps.append(line.split("=", 1)[0].split("<", 1)[0].split(">", 1)[0].split("[", 1)[0].strip().lower())
    if py_deps and framework is None:
        framework, implied, py_signals = detect_python(py_deps)
        signals.extend(py_signals)

    if cargo and framework is None:
        dep_table = cargo.get("dependencies") or {}
        dep_names = set(dep_table) if isinstance(dep_table, dict) else set()
        for dep in RUST_API:
            if dep in dep_names:
                framework, implied = dep, "api"
                signals.append(f"Cargo.toml depends on {dep}")
                break
        if framework is None:
            for dep in RUST_CLI:
                if dep in dep_names:
                    framework, implied = "clap", "cli"
                    signals.append("Cargo.toml depends on clap")
                    break

    go_mod = root / "go.mod"
    if go_mod.is_file() and framework is None:
        text = read_text(go_mod)
        for needle in GO_API:
            if needle in text:
                framework, implied = needle.split("/")[-1], "api"
                signals.append(f"go.mod requires {needle}")
                break
        if framework is None:
            for needle in GO_CLI:
                if needle in text:
                    framework, implied = needle.split("/")[-1], "cli"
                    signals.append(f"go.mod requires {needle}")
                    break

    skill = skill_name(root)
    project_type, type_signals = choose_type(implied, package_json, pyproject, cargo, root, skill)
    signals.extend(type_signals)

    manifests = []
    for relative in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", "requirements.txt", "setup.py"):
        if (root / relative).is_file():
            manifests.append(relative)

    license_info = sniff_license(root)
    language = primary_language(counts, root)
    return {
        "path": str(root),
        "primary_language": language,
        "languages": languages,
        "framework": framework,
        "project_type": project_type,
        "skill_name": skill,
        "manifests": manifests,
        "entry_points": entry_points(root, package_json, pyproject, cargo),
        "ci": list_workflows(root),
        "docs": list_docs(root),
        "license": license_info,
        "install_hints": install_hints(root, package_json, pyproject, cargo, project_type),
        "signals": signals,
        "truncated": truncated,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Detect language, framework, and project type.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root. Defaults to the current directory.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    json.dump(detect(root), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
