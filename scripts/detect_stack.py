#!/usr/bin/env python3
"""Detect the language, framework, project type, and commands of a repository.

Prints JSON to stdout. Facts come from filenames, manifests, and the git
config only. Nothing is executed and nothing is fetched.

install_hints carry a confidence. "high" means the command works from a
checkout. "low" means the manifest has a name, which does not prove a
registry serves it. Run check_published.py before printing a low one.

    python3 scripts/detect_stack.py .
    python3 scripts/detect_stack.py /path/to/repo
"""

from __future__ import annotations

import argparse
import json
import os
import re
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
    ".zig": "Zig",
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
    ("expo", "Expo", "app"),
    ("electron", "Electron", "app"),
    ("@nestjs/core", "NestJS", "api"),
    ("express", "Express", "api"),
    ("fastify", "Fastify", "api"),
    ("hono", "Hono", "api"),
    ("koa", "Koa", "api"),
    ("react", "React", "app"),
]

JS_CLI = ["commander", "yargs", "meow", "cac", "clipanion", "citty"]

PY_FRAMEWORKS = [
    ("fastapi", "FastAPI", "api"),
    ("django", "Django", "app"),
    ("flask", "Flask", "app"),
    ("streamlit", "Streamlit", "app"),
    ("gradio", "Gradio", "app"),
    ("starlette", "Starlette", "api"),
    ("litestar", "Litestar", "api"),
]

PY_CLI = ["typer", "click"]

RUST_API = ["axum", "actix-web", "rocket", "warp"]
RUST_CLI = ["clap"]

GO_API = ["gin-gonic/gin", "labstack/echo", "gofiber/fiber", "go-chi/chi"]
GO_CLI = ["spf13/cobra", "urfave/cli"]

# Image and video files worth mentioning as a possible demo.
MEDIA_EXT = {".png", ".jpg", ".jpeg", ".gif", ".webp", ".mp4", ".webm"}
MEDIA_DIRS = ("docs", "assets", "media", "images", "img", "screenshots", ".github", "public", "static")
MEDIA_WORDS = ("screenshot", "demo", "preview", "hero", "banner", "logo", "example", "screen")

# Top-level directories whose code is not the project's own source. Sample
# projects and fixtures must not decide the primary language or the test
# command of the repository that contains them.
NON_SOURCE_DIRS = {"examples", "example", "samples", "fixtures", "testdata", "third_party", "docs"}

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


def walk_files(root: Path) -> tuple[list[str], bool]:
    """Relative POSIX paths of every file outside SKIP_DIRS, capped at MAX_FILES.

    Skipped directories are pruned before they are walked, so a node_modules
    tree does not dominate the scan. The bool is True when the cap was hit.
    """
    found: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = sorted(name for name in dirnames if name not in SKIP_DIRS)
        for filename in sorted(filenames):
            if len(found) >= MAX_FILES:
                return found, True
            found.append(Path(dirpath, filename).relative_to(root).as_posix())
    return found, False


def own_source(files: list[str]) -> list[str]:
    """Drop files under sample, fixture, and docs directories at the top level."""
    return [f for f in files if "/" not in f or f.split("/", 1)[0] not in NON_SOURCE_DIRS]


def count_languages(files: list[str]) -> Counter:
    counts: Counter = Counter()
    for relative in files:
        language = LANGUAGE_BY_EXT.get(Path(relative).suffix.lower())
        if language:
            counts[language] += 1
    return counts


def sniff_license(root: Path) -> dict | None:
    """Identify the license from the license file's own text.

    Returns the SPDX id only for texts it recognizes. An unrecognized file
    is reported with spdx None, so nobody guesses.
    """
    candidates = []
    for path in sorted(root.iterdir()) if root.is_dir() else []:
        name = path.name.lower()
        if path.is_file() and (
            name in {"license", "licence", "copying", "unlicense"}
            or name.startswith(("license.", "licence.", "license-", "licence-", "copying."))
        ):
            candidates.append(path)
    if not candidates:
        return None
    path = candidates[0]
    text = " ".join(read_text(path, limit=6000).lower().split())
    title = text[:400]
    spdx = None
    # Order matters. The LGPL and AGPL texts both mention "GNU General Public
    # License" in their body, so the family is read from the title, and the
    # more specific names are tested before plain GPL.
    if "gnu affero general public license" in title:
        spdx = "AGPL-3.0"
    elif "gnu lesser general public license" in title or "gnu library general public license" in title:
        if "version 3" in title:
            spdx = "LGPL-3.0"
        elif "version 2.1" in title:
            spdx = "LGPL-2.1"
    elif "gnu general public license" in title:
        if "version 3" in title:
            spdx = "GPL-3.0"
        elif "version 2" in title:
            spdx = "GPL-2.0"
    elif "mozilla public license" in title and "2.0" in title:
        spdx = "MPL-2.0"
    elif "apache license" in title and "version 2.0" in title:
        spdx = "Apache-2.0"
    elif "this is free and unencumbered software released into the public domain" in text:
        spdx = "Unlicense"
    elif "cc0 1.0 universal" in title:
        spdx = "CC0-1.0"
    elif "permission to use, copy, modify, and/or distribute this software" in text:
        spdx = "ISC"
    elif "permission is hereby granted, free of charge, to any person obtaining a copy" in text:
        spdx = "MIT"
    elif "redistribution and use in source and binary forms" in text:
        # The third clause is what separates BSD-3 from BSD-2.
        if "neither the name" in text or "names of its contributors" in text:
            spdx = "BSD-3-Clause"
        else:
            spdx = "BSD-2-Clause"
    return {
        "file": path.name,
        "spdx": spdx,
        "spdx_source": "license file text" if spdx else None,
    }


def parse_remote_url(url: str) -> dict | None:
    """Split a git remote into host, owner, and repo. Credentials are dropped."""
    url = url.strip()
    match = re.match(r"^(?:[a-z+]+://)(?:[^@/]+@)?([^/:]+)(?::\d+)?/(.+?)(?:\.git)?/?$", url, re.IGNORECASE)
    if not match:
        # scp-style: git@github.com:owner/repo.git
        match = re.match(r"^(?:[^@/]+@)?([^/:]+):(.+?)(?:\.git)?/?$", url)
    if not match:
        return None
    host, path = match.group(1).lower(), match.group(2).strip("/")
    if "/" not in path:
        return None
    owner, repo = path.rsplit("/", 1)
    return {"host": host, "owner": owner, "repo": repo, "github": host == "github.com"}


def git_remote(root: Path) -> dict | None:
    """Read the origin remote from .git/config without running git."""
    git_dir = root / ".git"
    if git_dir.is_file():
        # Worktrees and submodules keep a pointer file instead of a directory.
        pointer = read_text(git_dir, limit=2000).strip()
        if not pointer.startswith("gitdir:"):
            return None
        git_dir = (root / pointer.split(":", 1)[1].strip()).resolve()
        common = git_dir / "commondir"
        if common.is_file():
            git_dir = (git_dir / read_text(common, limit=2000).strip()).resolve()
    config = git_dir / "config"
    if not config.is_file():
        return None
    remotes: dict[str, str] = {}
    current = None
    for line in read_text(config).splitlines():
        header = re.match(r'^\s*\[remote "(.+)"\]\s*$', line)
        if header:
            current = header.group(1)
            continue
        if line.strip().startswith("["):
            current = None
            continue
        if current:
            entry = re.match(r"^\s*url\s*=\s*(.+?)\s*$", line)
            if entry and current not in remotes:
                remotes[current] = entry.group(1)
    if not remotes:
        return None
    name = "origin" if "origin" in remotes else sorted(remotes)[0]
    parsed = parse_remote_url(remotes[name])
    if not parsed:
        return None
    parsed["source"] = f".git/config remote {name}"
    return parsed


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


def requirement_name(spec: str) -> str:
    """'fastapi[all]>=0.110 ; python_version > "3.8"' -> 'fastapi'."""
    return re.split(r"[\s\[<>=!~;@]", spec.strip(), maxsplit=1)[0].lower()


def pyproject_dependencies(data: dict) -> list[str]:
    """Runtime and development dependency names from every common layout."""
    names: list[str] = []
    project = data.get("project") or {}
    for dep in project.get("dependencies") or []:
        if isinstance(dep, str):
            names.append(requirement_name(dep))
    for group in (project.get("optional-dependencies") or {}).values():
        for dep in group or []:
            if isinstance(dep, str):
                names.append(requirement_name(dep))
    for group in (data.get("dependency-groups") or {}).values():
        for dep in group or []:
            if isinstance(dep, str):
                names.append(requirement_name(dep))
    poetry = (data.get("tool") or {}).get("poetry") or {}
    for block in [poetry.get("dependencies"), poetry.get("dev-dependencies")]:
        if isinstance(block, dict):
            names.extend(name.lower() for name in block if name.lower() != "python")
    for group in (poetry.get("group") or {}).values():
        block = (group or {}).get("dependencies")
        if isinstance(block, dict):
            names.extend(name.lower() for name in block)
    return [name for name in names if name]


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


def parse_go_mod(root: Path) -> dict | None:
    """Module path, Go version, and required module paths from go.mod."""
    path = root / "go.mod"
    if not path.is_file():
        return None
    module = None
    version = None
    requires: list[str] = []
    in_block = False
    for raw in read_text(path).splitlines():
        line = raw.split("//", 1)[0].strip()
        if not line:
            continue
        if in_block:
            if line == ")":
                in_block = False
            else:
                requires.append(line.split()[0])
            continue
        if line.startswith("module "):
            module = line.split(None, 1)[1].strip().strip('"')
        elif line.startswith("go "):
            version = line.split(None, 1)[1].strip()
        elif line.startswith("require ("):
            in_block = True
        elif line.startswith("require "):
            requires.append(line.split()[1])
    return {"module": module, "go": version, "requires": requires}


def go_main_packages(root: Path, files: list[str]) -> list[str]:
    """Directories that hold a `package main`. '.' is the repository root."""
    found = []
    for relative in files:
        if not relative.endswith(".go") or relative.endswith("_test.go"):
            continue
        parts = Path(relative).parts
        is_root = len(parts) == 1
        is_cmd = len(parts) == 3 and parts[0] == "cmd"
        if not (is_root or is_cmd):
            continue
        if re.search(r"^\s*package\s+main\b", read_text(root / relative, limit=4000), re.MULTILINE):
            directory = "." if is_root else f"./{parts[0]}/{parts[1]}"
            if directory not in found:
                found.append(directory)
    return found


def list_workflows(root: Path) -> list[str]:
    workflow_dir = root / ".github" / "workflows"
    found = []
    if workflow_dir.is_dir():
        for path in sorted(workflow_dir.iterdir()):
            if path.suffix.lower() in {".yml", ".yaml"} and path.is_file():
                found.append(path.relative_to(root).as_posix())
    for extra in (".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml", ".circleci/config.yml"):
        if (root / extra).is_file():
            found.append(extra)
    return found


def list_docs(root: Path) -> list[str]:
    docs = []
    wanted = {
        "changelog.md",
        "contributing.md",
        "skill.md",
        "code_of_conduct.md",
        "roadmap.md",
        "security.md",
        "architecture.md",
    }
    for path in sorted(root.iterdir()) if root.is_dir() else []:
        if not path.is_file():
            continue
        lowered = path.name.lower()
        if lowered.startswith("readme") or lowered in wanted or lowered.startswith(("license", "licence")):
            docs.append(path.name)
    if (root / "docs").is_dir():
        docs.append("docs/")
    return docs


def readme_summary(root: Path) -> dict | None:
    """Size of the existing README, so the caller can pick refresh over rewrite."""
    for name in ("README.md", "readme.md", "Readme.md", "README.rst", "README.txt", "README"):
        path = root / name
        if path.is_file():
            text = read_text(path)
            lines = text.splitlines()
            return {
                "file": name,
                "lines": len(lines),
                "words": len(text.split()),
                "headings": sum(1 for line in lines if re.match(r"^#{1,6}\s", line)),
                "images": len(re.findall(r"!\[[^\]]*\]\(|<img\b", text, re.IGNORECASE)),
            }
    return None


def list_media(files: list[str]) -> list[str]:
    """Screenshots, GIFs, and logos already in the repo. Capped at 20 paths."""
    found = []
    for relative in files:
        path = Path(relative)
        if path.suffix.lower() not in MEDIA_EXT:
            continue
        stem = path.stem.lower()
        in_media_dir = path.parts[0] in MEDIA_DIRS if len(path.parts) > 1 else False
        if in_media_dir or any(word in stem for word in MEDIA_WORDS):
            found.append(relative)
        if len(found) >= 20:
            break
    return found


def skill_frontmatter(root: Path) -> dict[str, str]:
    """Read top-level string fields from SKILL.md frontmatter.

    Handles `key: value` and folded or literal blocks (`key: >`). That covers
    name and description without a YAML dependency.
    """
    path = root / "SKILL.md"
    if not path.is_file():
        return {}
    text = read_text(path, limit=8000)
    if not text.startswith("---"):
        return {}
    end = text.find("\n---", 3)
    if end == -1:
        return {}
    fields: dict[str, str] = {}
    key = None
    for line in text[3:end].splitlines():
        if line[:1] in (" ", "\t"):
            if key and line.strip():
                fields[key] = (fields[key] + " " + line.strip()).strip()
            continue
        key = None
        if ":" not in line:
            continue
        name, value = line.split(":", 1)
        name, value = name.strip(), value.strip()
        if value[:1] in (">", "|"):
            key, fields[name] = name, ""
        else:
            fields[name] = value.strip("\"'")
    return {k: v for k, v in fields.items() if v}


def skill_name(root: Path) -> str | None:
    """Read the name field from SKILL.md frontmatter. Returns None if it is absent."""
    return skill_frontmatter(root).get("name")


def entry_points(
    root: Path,
    package_json: dict | None,
    pyproject: dict | None,
    cargo: dict | None,
    go_mains: list[str],
) -> list[str]:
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
    for directory in go_mains:
        found.append(f"go main package: {directory}")
    conventional = [
        "src/main.rs",
        "src/lib.rs",
        "main.go",
        "main.py",
        "app.py",
        "manage.py",
        "src/index.ts",
        "src/index.js",
        "src/main.ts",
        "src/main.tsx",
        "app/page.tsx",
        "app/page.jsx",
        "src/app/page.tsx",
        "index.html",
        "SKILL.md",
    ]
    for relative in conventional:
        if (root / relative).is_file() and relative not in found:
            found.append(relative)
    # A src-layout or flat Python package: the import root.
    for candidate in sorted(root.glob("src/*/__init__.py")) + sorted(root.glob("*/__init__.py")):
        relative = candidate.relative_to(root).as_posix()
        if candidate.parent.name not in SKIP_DIRS | {"tests", "test"} and relative not in found:
            found.append(relative)
    return found


def js_package_manager(root: Path, package_json: dict) -> tuple[str, str]:
    """(manager, install command), decided by the lockfile that is present."""
    if (root / "pnpm-lock.yaml").is_file():
        return "pnpm", "pnpm install"
    if (root / "yarn.lock").is_file():
        return "yarn", "yarn install"
    if (root / "bun.lockb").is_file() or (root / "bun.lock").is_file():
        return "bun", "bun install"
    declared = package_json.get("packageManager")
    if isinstance(declared, str):
        name = declared.split("@", 1)[0]
        if name in {"pnpm", "yarn", "bun"}:
            return name, f"{name} install"
    return "npm", "npm install"


def install_hints(
    root: Path,
    package_json: dict | None,
    pyproject: dict | None,
    cargo: dict | None,
    go_mod: dict | None,
    go_mains: list[str],
    project_type: str,
) -> list[dict]:
    """Install commands a README might show. Low confidence means verify first."""
    hints = []
    if package_json:
        manager, install = js_package_manager(root, package_json)
        hints.append({
            "command": install,
            "confidence": "high",
            "reason": f"Installs this checkout's dependencies with {manager}.",
        })
        name = package_json.get("name")
        if isinstance(name, str) and not package_json.get("private") and project_type in {"library", "cli"}:
            command = f"npm install -g {name}" if project_type == "cli" else f"npm install {name}"
            hints.append({
                "command": command,
                "confidence": "low",
                "reason": "package.json has a public name. Run check_published.py before printing this.",
            })
    has_python_project = pyproject is not None or (root / "setup.py").is_file() or (root / "setup.cfg").is_file()
    if has_python_project or (root / "requirements.txt").is_file():
        if (root / "uv.lock").is_file():
            hints.append({"command": "uv sync", "confidence": "high", "reason": "uv.lock is present."})
        elif (root / "poetry.lock").is_file():
            hints.append({"command": "poetry install", "confidence": "high", "reason": "poetry.lock is present."})
        if has_python_project:
            hints.append({
                "command": "pip install -e .",
                "confidence": "high",
                "reason": "Editable install from the checkout. Works whether or not the package is on PyPI.",
            })
        else:
            hints.append({
                "command": "pip install -r requirements.txt",
                "confidence": "high",
                "reason": "requirements.txt is present.",
            })
        project = (pyproject or {}).get("project") or {}
        poetry_name = (((pyproject or {}).get("tool") or {}).get("poetry") or {}).get("name")
        name = project.get("name") or poetry_name
        if isinstance(name, str) and project_type in {"library", "cli"}:
            hints.append({
                "command": f"pip install {name}",
                "confidence": "low",
                "reason": "The manifest has a name. Run check_published.py before printing this.",
            })
    if cargo is not None:
        name = (cargo.get("package") or {}).get("name")
        if project_type == "cli":
            hints.append({
                "command": "cargo install --path .",
                "confidence": "high",
                "reason": "Builds and installs the binary from this checkout. Does not assume crates.io.",
            })
        else:
            hints.append({"command": "cargo build", "confidence": "high", "reason": "Cargo.toml is present."})
        if isinstance(name, str) and project_type in {"library", "cli"}:
            hints.append({
                "command": f"cargo install {name}" if project_type == "cli" else f"cargo add {name}",
                "confidence": "low",
                "reason": "Run check_published.py before printing a crates.io command.",
            })
    if go_mod is not None:
        module = go_mod.get("module")
        if go_mains:
            target = go_mains[0]
            hints.append({
                "command": f"go install {target}",
                "confidence": "high",
                "reason": "Builds and installs the main package from this checkout.",
            })
            if isinstance(module, str):
                suffix = "" if target == "." else target[1:]
                hints.append({
                    "command": f"go install {module}{suffix}@latest",
                    "confidence": "low",
                    "reason": "Works only if the module path is public and reachable. Run check_published.py first.",
                })
        else:
            hints.append({"command": "go build ./...", "confidence": "high", "reason": "go.mod is present."})
            if isinstance(module, str):
                hints.append({
                    "command": f"go get {module}",
                    "confidence": "low",
                    "reason": "Works only if the module path is public and reachable. Run check_published.py first.",
                })
    return hints


def makefile_targets(root: Path) -> list[str]:
    path = root / "Makefile"
    if not path.is_file():
        return []
    return re.findall(r"^([A-Za-z0-9_.-]+)\s*:(?!=)", read_text(path), re.MULTILINE)


def project_commands(
    root: Path,
    files: list[str],
    package_json: dict | None,
    py_deps: list[str],
    pyproject: dict | None,
    cargo: dict | None,
    go_mod: dict | None,
) -> list[dict]:
    """Run, build, and test commands that the repository itself defines."""
    commands: list[dict] = []

    def add(kind: str, command: str, reason: str) -> None:
        if not any(item["command"] == command for item in commands):
            commands.append({"kind": kind, "command": command, "reason": reason})

    if package_json:
        manager, _ = js_package_manager(root, package_json)
        scripts = package_json.get("scripts") or {}
        if isinstance(scripts, dict):
            for script, kind in (("dev", "dev"), ("start", "run"), ("build", "build"), ("test", "test"), ("lint", "lint")):
                if script not in scripts:
                    continue
                # npm needs "run" for everything except its built-in aliases.
                if manager == "npm" and script not in {"start", "test"}:
                    command = f"npm run {script}"
                elif manager == "bun":
                    command = f"bun run {script}"
                else:
                    command = f"{manager} {script}"
                add(kind, command, f"package.json scripts.{script}")

    python_tests = [f for f in files if re.search(r"(^|/)(test_[^/]+|[^/]+_test)\.py$", f)]
    if python_tests:
        uses_pytest = (
            "pytest" in py_deps
            or (root / "pytest.ini").is_file()
            or any(f.endswith("conftest.py") for f in files)
            or bool(((pyproject or {}).get("tool") or {}).get("pytest"))
            or any("import pytest" in read_text(root / f, limit=4000) for f in python_tests[:5])
        )
        if uses_pytest:
            add("test", "pytest", "Test files are present and the project references pytest.")
        elif any("unittest" in read_text(root / f, limit=4000) for f in python_tests[:5]):
            directory = Path(python_tests[0]).parent.as_posix()
            command = "python -m unittest" if directory == "." else f"python -m unittest discover -s {directory}"
            add("test", command, "Test files import unittest.")

    if cargo is not None:
        has_tests = any(f.startswith("tests/") and f.endswith(".rs") for f in files) or any(
            "#[test]" in read_text(root / f, limit=200_000) for f in files if f.endswith(".rs")
        )
        if has_tests:
            add("test", "cargo test", "Rust tests are present.")

    if go_mod is not None and any(f.endswith("_test.go") for f in files):
        add("test", "go test ./...", "Go test files are present.")

    for target in makefile_targets(root):
        if target in {"test", "build", "dev", "run", "lint", "install"}:
            kind = "run" if target == "run" else target
            add(kind, f"make {target}", f"Makefile target {target}")
    return commands


def workspace_info(root: Path, package_json: dict | None, cargo: dict | None) -> dict | None:
    """Monorepo markers. The README documents the root and links the members."""
    if package_json and package_json.get("workspaces"):
        members = package_json["workspaces"]
        if isinstance(members, dict):
            members = members.get("packages") or []
        return {"kind": "npm workspaces", "members": [m for m in members if isinstance(m, str)]}
    if (root / "pnpm-workspace.yaml").is_file():
        members = re.findall(r"^\s*-\s*['\"]?([^'\"\n]+)['\"]?\s*$", read_text(root / "pnpm-workspace.yaml"), re.MULTILINE)
        return {"kind": "pnpm workspace", "members": members}
    if cargo and isinstance(cargo.get("workspace"), dict):
        members = cargo["workspace"].get("members") or []
        return {"kind": "cargo workspace", "members": [m for m in members if isinstance(m, str)]}
    if (root / "go.work").is_file():
        return {"kind": "go workspace", "members": re.findall(r"^\s*(?:use\s+)?(\./\S+)", read_text(root / "go.work"), re.MULTILINE)}
    return None


def choose_type(
    implied: str | None,
    package_json: dict | None,
    pyproject: dict | None,
    cargo: dict | None,
    go_mod: dict | None,
    go_mains: list[str],
    root: Path,
    skill: str | None,
) -> tuple[str, list[str]]:
    """Priority: app, api, cli, skill, library, unknown. The agent may override."""
    signals: list[str] = []
    has_bin = bool((package_json or {}).get("bin"))
    scripts = ((pyproject or {}).get("project") or {}).get("scripts") or {}
    poetry_scripts = (((pyproject or {}).get("tool") or {}).get("poetry") or {}).get("scripts") or {}
    has_py_scripts = bool(scripts) or bool(poetry_scripts)
    has_cargo_bin = cargo is not None and (bool(cargo.get("bin")) or (root / "src" / "main.rs").is_file())
    has_cargo_lib = (root / "src" / "lib.rs").is_file()

    if implied == "app":
        signals.append("framework implies an app")
        return "app", signals
    if implied == "api":
        signals.append("framework implies an API")
        return "api", signals
    if implied == "cli" or has_bin or has_py_scripts or (has_cargo_bin and not has_cargo_lib) or go_mains:
        signals.append("a bin, script entry, main package, or CLI dependency is present")
        return "cli", signals
    if skill:
        signals.append("SKILL.md with a name field is at the repo root")
        return "skill", signals
    if package_json or pyproject or cargo or go_mod:
        signals.append("a package manifest is present and no app or CLI signal won")
        return "library", signals
    if (root / "index.html").is_file():
        signals.append("index.html is present")
        return "app", signals
    return "unknown", signals


def primary_language(counts: Counter, root: Path) -> str | None:
    if not counts:
        return None
    # TypeScript wins a near-tie when a tsconfig exists, because a Next or
    # Vite app often has a handful of leftover .js config files.
    ts = counts.get("TypeScript", 0)
    js = counts.get("JavaScript", 0)
    if ts and js and (root / "tsconfig.json").is_file() and ts >= js * 0.5:
        counts = counts.copy()
        counts["TypeScript"] += js
        counts["JavaScript"] = 0
    return counts.most_common(1)[0][0]


def detect(root: Path) -> dict:
    root = root.resolve()
    all_files, truncated = walk_files(root)
    files = own_source(all_files)
    counts = count_languages(files)
    total = sum(counts.values()) or 1
    languages = [
        {"name": name, "files": n, "share": round(n / total, 3)}
        for name, n in counts.most_common()
    ]
    package_json = load_json(root / "package.json") if (root / "package.json").is_file() else None
    pyproject = load_toml(root / "pyproject.toml") if (root / "pyproject.toml").is_file() else None
    cargo = load_toml(root / "Cargo.toml") if (root / "Cargo.toml").is_file() else None
    go_mod = parse_go_mod(root)
    go_mains = go_main_packages(root, files) if go_mod else []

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
            if line and not line.startswith(("#", "-")):
                py_deps.append(requirement_name(line))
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

    if go_mod and framework is None:
        required = " ".join(go_mod["requires"])
        for needle in GO_API:
            if needle in required:
                framework, implied = needle.split("/")[-1], "api"
                signals.append(f"go.mod requires {needle}")
                break
        if framework is None:
            for needle in GO_CLI:
                if needle in required:
                    framework, implied = needle.split("/")[-1], "cli"
                    signals.append(f"go.mod requires {needle}")
                    break

    skill = skill_name(root)
    project_type, type_signals = choose_type(
        implied, package_json, pyproject, cargo, go_mod, go_mains, root, skill
    )
    signals.extend(type_signals)

    manifests = [
        relative
        for relative in ("package.json", "pyproject.toml", "Cargo.toml", "go.mod", "requirements.txt", "setup.py")
        if (root / relative).is_file()
    ]

    return {
        "path": str(root),
        "directory": root.name,
        "primary_language": primary_language(counts, root),
        "languages": languages,
        "framework": framework,
        "project_type": project_type,
        "skill_name": skill,
        "skill_description": skill_frontmatter(root).get("description"),
        "manifests": manifests,
        "entry_points": entry_points(root, package_json, pyproject, cargo, go_mains),
        "repository": git_remote(root),
        "ci": list_workflows(root),
        "docs": list_docs(root),
        "readme": readme_summary(root),
        "media": list_media(all_files),
        "license": sniff_license(root),
        "install_hints": install_hints(root, package_json, pyproject, cargo, go_mod, go_mains, project_type),
        "commands": project_commands(root, files, package_json, py_deps, pyproject, cargo, go_mod),
        "workspace": workspace_info(root, package_json, cargo),
        "signals": signals,
        "truncated": truncated,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Detect language, framework, project type, and commands.")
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
