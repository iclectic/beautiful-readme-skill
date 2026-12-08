#!/usr/bin/env python3
"""Build a single row of shields.io badges from facts in the repository.

Prints an HTML snippet that belongs inside <div align="center">. Every URL
is a real shields.io endpoint, and every badge states something the script
found in the tree. Anything it cannot stand behind goes on a refusal list,
printed to stderr, instead of into the row.

    python3 scripts/badges.py .
    python3 scripts/badges.py . --verify          # version badge, if the registry confirms it
    python3 scripts/badges.py . --ci              # CI badge for a public GitHub repo
    python3 scripts/badges.py . --json            # badge records and refusals

--verify calls check_published.py (network) and emits a version badge only
on a "confirmed" verdict. --published skips that check: pass it only when
you have confirmed the package yourself. A version badge for an unpublished
name renders as "not found", which is a false claim sitting in the header.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import urllib.parse
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import PALETTES, SKIP_DIRS, badge_color, html_attr  # noqa: E402
from detect_stack import LANGUAGE_BY_EXT, detect, own_source  # noqa: E402
from read_manifest import read_manifests  # noqa: E402

# Argument parsers, not frameworks. They do not earn a badge.
NOT_A_FRAMEWORK = {"clap", "click", "typer", "cobra", "cli", "commander", "yargs", "meow", "cac", "clipanion", "citty"}

# A row longer than this wraps into a stack on a phone.
MAX_BADGES = 6


def static_badge_url(label: str, message: str, color: str) -> str:
    """shields.io static badge. The query form avoids the path form's escaping rules."""
    query = urllib.parse.urlencode(
        {"label": label, "message": message, "color": color, "style": "flat-square"},
        quote_via=urllib.parse.quote,
    )
    return f"https://img.shields.io/static/v1?{query}"


def badge_html(item: dict) -> str:
    image = f'<img alt="{html_attr(item["alt"])}" src="{html_attr(item["src"])}">'
    if item.get("href"):
        return f'<a href="{html_attr(item["href"])}">{image}</a>'
    return image


def registry_badge(ecosystem: str, name: str, color: str) -> dict | None:
    """Live version badge. Only for a package confirmed on its registry."""
    quoted = urllib.parse.quote(name, safe="@/")
    if ecosystem == "npm":
        src = f"https://img.shields.io/npm/v/{quoted}?style=flat-square&color={color}"
        href, alt = f"https://www.npmjs.com/package/{name}", f"{name} on npm"
    elif ecosystem == "pypi":
        src = f"https://img.shields.io/pypi/v/{quoted}?style=flat-square&color={color}"
        href, alt = f"https://pypi.org/project/{name}/", f"{name} on PyPI"
    elif ecosystem == "crates":
        src = f"https://img.shields.io/crates/v/{quoted}?style=flat-square&color={color}"
        href, alt = f"https://crates.io/crates/{name}", f"{name} on crates.io"
    else:
        return None
    return {"kind": "version", "alt": alt, "src": src, "href": href}


def source_href(root: Path, entry_points: list[str], language: str | None) -> str | None:
    """Link the language badge to a file or directory that exists.

    Prefer a declared entry point written in that language. Otherwise link
    the directory that holds the language's files.
    """
    if not language:
        return None
    extensions = {ext for ext, name in LANGUAGE_BY_EXT.items() if name == language}
    for entry in entry_points:
        candidate = entry.split(": ", 1)[-1].strip() if ": " in entry else entry
        # A SKILL.md entry point is not the language source. Only link a file
        # whose extension matches the language the badge names.
        if Path(candidate).suffix.lower() in extensions and (root / candidate).is_file():
            return candidate
    files: list[str] = []
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames[:] = [name for name in dirnames if name not in SKIP_DIRS]
        for filename in filenames:
            if Path(filename).suffix.lower() in extensions:
                files.append(Path(dirpath, filename).relative_to(root).as_posix())
    files = own_source(files)
    if not files:
        return None
    # Link the top-level directory that holds most of that language, and
    # prefer real source over tests.
    tops = Counter(path.split("/", 1)[0] for path in files if "/" in path)
    for name in ("tests", "test"):
        if len(tops) > 1:
            tops.pop(name, None)
    if tops:
        top, count = tops.most_common(1)[0]
        if count >= len([path for path in files if "/" not in path]):
            return top
    return sorted(files, key=lambda path: (path.count("/"), path))[0]


def build(
    root: Path,
    palette: str = "ink",
    published: bool = False,
    verify: bool = False,
    ci: bool = False,
    owner: str | None = None,
    repo: str | None = None,
    github_release: bool = False,
    checker=None,
) -> dict:
    """Return the badge records, the HTML row, and the list of refusals.

    `checker` is the registry check, injectable so tests never touch the network.
    """
    if palette not in PALETTES:
        raise SystemExit(f"Unknown palette {palette!r}. Choose one of: {', '.join(PALETTES)}")
    color = badge_color(palette)
    info = detect(root)
    primary = read_manifests(root).get("primary") or {}
    refused: list[str] = []
    items: list[dict] = []

    # An explicit owner and repo is the caller vouching for a public GitHub
    # path. Otherwise fall back to the origin remote, if it is on GitHub.
    explicit_repo = bool(owner and repo)
    remote = info.get("repository") or {}
    if not explicit_repo and remote.get("github"):
        owner, repo = remote["owner"], remote["repo"]

    # License: prefer the file we opened over a manifest field.
    license_info = info.get("license") or {}
    spdx = license_info.get("spdx")
    manifest_license = primary.get("license") if isinstance(primary.get("license"), str) else None
    if spdx:
        items.append({
            "kind": "license",
            "alt": f"License: {spdx}",
            "src": static_badge_url("license", spdx, color),
            "href": license_info.get("file"),
        })
    elif manifest_license and not manifest_license.startswith("file:") and len(manifest_license) <= 40:
        items.append({
            "kind": "license",
            "alt": f"License: {manifest_license}",
            "src": static_badge_url("license", manifest_license, color),
            "href": license_info.get("file"),
        })
    elif license_info:
        refused.append(f"license: {license_info['file']} exists but its text was not recognized. Name the license yourself or leave the badge out.")
    else:
        refused.append("license: no license file and no manifest license field.")

    # Version: only for a package the registry confirms.
    name, ecosystem = primary.get("name"), primary.get("ecosystem")
    if not (name and ecosystem):
        refused.append("version: no package manifest.")
    elif published:
        version = registry_badge(ecosystem, name, color)
        if version:
            items.append(version)
        else:
            refused.append(f"version: no version badge for the {ecosystem} ecosystem.")
    elif verify:
        if checker is None:
            from check_published import check as checker  # noqa: PLC0415 - network only when asked
        report = checker(root)
        version = registry_badge(ecosystem, name, color) if report["verdict"] == "confirmed" else None
        if version:
            items.append(version)
        else:
            refused.append(f"version: registry verdict is {report['verdict']!r}. {report.get('advice', '')}".strip())
    else:
        refused.append(
            "version: omitted. Pass --verify to check the registry, or --published once you have confirmed "
            "this exact package name is published by this project."
        )

    if github_release:
        if owner and repo:
            items.append({
                "kind": "release",
                "alt": f"Latest release of {owner}/{repo}",
                "src": (
                    f"https://img.shields.io/github/v/release/{urllib.parse.quote(owner)}/"
                    f"{urllib.parse.quote(repo)}?style=flat-square&color={color}"
                ),
                "href": f"https://github.com/{owner}/{repo}/releases",
            })
        else:
            refused.append("release: --github-release needs a GitHub remote, or --owner and --repo.")

    language = info.get("primary_language")
    if language:
        items.append({
            "kind": "language",
            "alt": f"Primary language: {language}",
            "src": static_badge_url("language", language, color),
            "href": source_href(root, info.get("entry_points") or [], language),
        })
    else:
        refused.append("language: no recognized source files.")

    framework = info.get("framework")
    if framework and framework.lower() not in NOT_A_FRAMEWORK | {str(language or "").lower()}:
        items.append({
            "kind": "framework",
            "alt": f"Framework: {framework}",
            "src": static_badge_url("framework", framework, color),
            "href": None,
        })

    # CI: one live status badge, and only when the caller says the repo is public.
    workflows = [item for item in (info.get("ci") or []) if item.startswith(".github/workflows/")]
    if len(workflows) == 1 and owner and repo and (ci or explicit_repo):
        filename = workflows[0].rsplit("/", 1)[-1]
        items.append({
            "kind": "ci",
            "alt": f"CI status for {filename}",
            "src": (
                "https://img.shields.io/github/actions/workflow/status/"
                f"{urllib.parse.quote(owner)}/{urllib.parse.quote(repo)}/"
                f"{urllib.parse.quote(filename)}?style=flat-square&label=ci"
            ),
            "href": f"https://github.com/{owner}/{repo}/actions/workflows/{filename}",
        })
    elif len(workflows) > 1:
        refused.append("ci: more than one GitHub Actions workflow. Badge one status or none, never all of them.")
    elif len(workflows) == 1 and owner and repo:
        refused.append(
            f"ci: {workflows[0]} exists and the remote is github.com/{owner}/{repo}. "
            "Pass --ci once you know the repository is public. The badge breaks on a private one."
        )
    elif len(workflows) == 1:
        refused.append("ci: a workflow exists, but the remote is not on GitHub. Pass --owner and --repo for the public path.")
    else:
        refused.append("ci: no GitHub Actions workflow.")

    skill = info.get("skill_name")
    if skill:
        items.append({
            "kind": "skill",
            "alt": f"Agent skill: {skill}",
            "src": static_badge_url("skill", skill, color),
            "href": "SKILL.md",
        })

    refused.append("coverage: never emitted. A percentage that is not wired to a real reporter is a fabricated metric.")
    refused.append("stars and downloads: never emitted. They are vanity counters, not facts about the source tree.")

    if len(items) > MAX_BADGES:
        dropped = [item["kind"] for item in items[MAX_BADGES:]]
        refused.append(f"row length: dropped {', '.join(dropped)} to keep the row at {MAX_BADGES} badges.")
        items = items[:MAX_BADGES]

    return {
        "palette": palette,
        "color": color,
        "badges": items,
        "html": "\n".join(badge_html(item) for item in items),
        "refused": refused,
    }


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Build a shields.io badge row from the repo.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root.")
    parser.add_argument("--palette", default="ink", choices=sorted(PALETTES))
    parser.add_argument("--verify", action="store_true", help="Ask the registry, and emit a version badge only if it confirms this project.")
    parser.add_argument("--published", action="store_true", help="Emit a version badge without checking. Only after you confirmed it yourself.")
    parser.add_argument("--ci", action="store_true", help="Emit a CI status badge. The GitHub repository must be public.")
    parser.add_argument("--owner", help="GitHub owner, when the origin remote is not the public path.")
    parser.add_argument("--repo", help="GitHub repository name, when the origin remote is not the public path.")
    parser.add_argument("--github-release", action="store_true", help="Emit a release badge. Confirm a release exists first.")
    parser.add_argument("--json", action="store_true", help="Print the badge records as JSON instead of HTML.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    result = build(
        root,
        palette=args.palette,
        published=args.published,
        verify=args.verify,
        ci=args.ci,
        owner=args.owner,
        repo=args.repo,
        github_release=args.github_release,
    )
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
