#!/usr/bin/env python3
"""Build a single row of shields.io badges from facts in the repository.

Prints an HTML snippet that belongs inside <div align="center">. Every URL
is a real shields.io endpoint. Coverage, stars, downloads, and registry
versions are omitted unless you opt in after verifying them.

    python3 scripts/badges.py .
    python3 scripts/badges.py . --published --owner OWNER --repo NAME

--published emits an npm, PyPI, or crates version badge. Pass it only after
you have confirmed that exact name is published. A badge that renders
"package not found" is a fabricated-looking claim. Do not pass it by default.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import PALETTES, SKIP_DIRS, badge_color  # noqa: E402
from detect_stack import LANGUAGE_BY_EXT, detect  # noqa: E402
from read_manifest import read_manifests  # noqa: E402


def static_badge_url(label: str, message: str, color: str) -> str:
    """shields.io static badge. Query form avoids the path parser's underscore rules."""
    query = urllib.parse.urlencode(
        {
            "label": label,
            "message": message,
            "color": color,
            "style": "flat-square",
        },
        quote_via=urllib.parse.quote,
    )
    return f"https://img.shields.io/static/v1?{query}"


def badge(alt: str, src: str, href: str | None) -> str:
    image = f'<img alt="{alt}" src="{src}">'
    if href:
        return f'<a href="{href}">{image}</a>'
    return image


def html_attr(value: str) -> str:
    return (
        value.replace("&", "&amp;")
        .replace('"', "&quot;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def registry_badge(ecosystem: str, name: str, color: str) -> dict | None:
    """Version badge for a package the caller has confirmed is published."""
    if ecosystem == "npm":
        # shields accepts scoped names as npm/v/@scope/name
        src = f"https://img.shields.io/npm/v/{name}?style=flat-square&color={color}"
        href = "https://www.npmjs.com/package/" + urllib.parse.quote(name)
        alt = f"{name} on npm"
    elif ecosystem == "pypi":
        src = f"https://img.shields.io/pypi/v/{urllib.parse.quote(name)}?style=flat-square&color={color}"
        href = f"https://pypi.org/project/{urllib.parse.quote(name)}/"
        alt = f"{name} on PyPI"
    elif ecosystem == "crates":
        src = f"https://img.shields.io/crates/v/{urllib.parse.quote(name)}?style=flat-square&color={color}"
        href = f"https://crates.io/crates/{urllib.parse.quote(name)}"
        alt = f"{name} on crates.io"
    else:
        return None
    return {"alt": alt, "src": src, "href": href, "kind": "version"}


def _source_href(root: Path, entry_points: list[str], language: str | None) -> str | None:
    """Link the language badge to a file or directory that exists.

    Prefer a declared entry point. Otherwise link the directory that holds
    the primary language, so the badge does not point at a guess.
    """
    extensions = {ext for ext, name in LANGUAGE_BY_EXT.items() if name == language} if language else set()
    for entry in entry_points:
        candidate = entry.split(": ", 1)[-1].strip() if ": " in entry else entry
        # A SKILL.md entry point is not the language source. Only link a file
        # whose extension matches the language the badge names.
        if Path(candidate).suffix.lower() in extensions and (root / candidate).is_file():
            return candidate
    if not language:
        return None
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for filename in filenames:
            if Path(filename).suffix.lower() not in extensions:
                continue
            files.append(Path(dirpath, filename).relative_to(root).as_posix())
    if not files:
        return None
    tops = {Path(path).parts[0] for path in files}
    if len(tops) == 1:
        top = next(iter(tops))
        if (root / top).is_dir():
            return top
    return sorted(files, key=lambda path: (path.count("/"), path))[0]


def build(root: Path, palette: str, published: bool, owner: str | None, repo: str | None, github_release: bool) -> dict:
    if palette not in PALETTES:
        raise SystemExit(f"Unknown palette {palette!r}. Choose one of: {', '.join(PALETTES)}")
    color = badge_color(palette)
    info = detect(root)
    manifests = read_manifests(root)
    primary = manifests.get("primary") or {}
    refused: list[str] = []
    items: list[dict] = []

    license_info = info.get("license") or {}
    spdx = license_info.get("spdx")
    manifest_license = primary.get("license") if isinstance(primary.get("license"), str) else None
    # Prefer the license file we opened. A manifest field is accepted when it
    # is a short SPDX-like token and does not point at a file we did not read.
    if spdx:
        items.append({
            "alt": f"License: {spdx}",
            "src": static_badge_url("license", spdx, color),
            "href": license_info.get("file") or "#license",
            "kind": "license",
        })
    elif manifest_license and not manifest_license.startswith("file:"):
        items.append({
            "alt": f"License: {manifest_license}",
            "src": static_badge_url("license", manifest_license, color),
            "href": "#license",
            "kind": "license",
        })
    else:
        refused.append("license: no license file with a recognized SPDX id, and no manifest license field")

    if published and primary.get("name") and primary.get("ecosystem"):
        version = registry_badge(primary["ecosystem"], primary["name"], color)
        if version:
            items.append(version)
        else:
            refused.append("version: ecosystem is not npm, PyPI, or crates.io")
    else:
        refused.append(
            "version: omitted. Pass --published only after you confirm this exact package name is on the registry. "
            "A live version badge for an unpublished name renders as a broken claim."
        )

    if github_release:
        if owner and repo:
            items.append({
                "alt": f"GitHub release for {owner}/{repo}",
                "src": (
                    f"https://img.shields.io/github/v/release/{urllib.parse.quote(owner)}/"
                    f"{urllib.parse.quote(repo)}?style=flat-square&color={color}"
                ),
                "href": f"https://github.com/{owner}/{repo}/releases",
                "kind": "release",
            })
        else:
            refused.append("github release: --github-release needs --owner and --repo")
    else:
        refused.append("github release: omitted. Pass --github-release only after you confirm a release exists.")

    language = info.get("primary_language")
    if language:
        source_href = _source_href(root, info.get("entry_points") or [], language)
        items.append({
            "alt": f"Primary language: {language}",
            "src": static_badge_url("language", language, color),
            "href": source_href,
            "kind": "language",
        })
    else:
        refused.append("language: no recognized source files")

    framework = info.get("framework")
    if framework and framework.lower() not in {str(language or "").lower(), "clap", "click", "typer"}:
        items.append({
            "alt": f"Framework: {framework}",
            "src": static_badge_url("framework", framework, color),
            "href": None,
            "kind": "framework",
        })

    workflows = [item for item in (info.get("ci") or []) if item.startswith(".github/workflows/")]
    if owner and repo and len(workflows) == 1:
        filename = workflows[0].rsplit("/", 1)[-1]
        items.append({
            "alt": f"CI status for {filename}",
            "src": (
                "https://img.shields.io/github/actions/workflow/status/"
                f"{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/"
                f"{urllib.parse.quote(filename)}?style=flat-square&label=ci&color={color}"
            ),
            "href": workflows[0],
            "kind": "ci",
        })
    elif len(workflows) > 1:
        refused.append(
            "ci: more than one GitHub Actions workflow. Name the one status badge you want, or omit CI. Do not badge all of them."
        )
    elif workflows and not (owner and repo):
        refused.append("ci: a workflow file exists. Pass --owner and --repo to build its status badge, after you confirm the workflow is the one you want.")
    else:
        refused.append("ci: no single GitHub Actions workflow to badge")

    skill = info.get("skill_name")
    if skill:
        items.append({
            "alt": f"Agent skill: {skill}",
            "src": static_badge_url("skill", skill, color),
            "href": "SKILL.md",
            "kind": "skill",
        })

    refused.append("coverage: never emitted. A coverage percentage that is not wired to a real reporter is a fabricated metric.")
    refused.append("stars and downloads: never emitted. They go stale and they are not a fact about the source tree.")

    parts = []
    for item in items:
        parts.append(badge(html_attr(item["alt"]), html_attr(item["src"]), item.get("href")))
    snippet = "\n".join(parts)
    return {
        "palette": palette,
        "color": color,
        "badges": items,
        "html": snippet,
        "refused": refused,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a shields.io badge row from the repo.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root.")
    parser.add_argument("--palette", default="ink", choices=sorted(PALETTES))
    parser.add_argument("--published", action="store_true", help="Emit a registry version badge. Confirm the name is published first.")
    parser.add_argument("--owner", help="GitHub owner. Required for a CI badge.")
    parser.add_argument("--repo", help="GitHub repository name. Required for a CI badge.")
    parser.add_argument("--github-release", action="store_true", help="Emit a release badge. Confirm a release exists first.")
    parser.add_argument("--json", action="store_true", help="Print the badge records as JSON instead of HTML.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    result = build(root, args.palette, args.published, args.owner, args.repo, args.github_release)
    if args.json:
        json.dump(result, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        print(result["html"])
        for note in result["refused"]:
            print(f"refused: {note}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
