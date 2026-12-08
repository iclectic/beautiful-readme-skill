#!/usr/bin/env python3
"""Print one fact sheet for a repository: everything a README may state.

Runs detect_stack.py, read_manifest.py, and badges.py together, and with
--verify also check_published.py. This is step 1 of SKILL.md in one command.

    python3 scripts/inspect_repo.py /path/to/repo            # offline
    python3 scripts/inspect_repo.py /path/to/repo --verify   # also ask the package registry
    python3 scripts/inspect_repo.py /path/to/repo --palette dusk --ci
    python3 scripts/inspect_repo.py /path/to/repo --json

The sheet marks each install command as usable or not, lists what is still
unknown, and suggests a palette, pattern, and eyebrow for the hero. Treat
anything that is not on the sheet as unverified.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from badges import build as build_badges  # noqa: E402
from common import PALETTES  # noqa: E402
from detect_stack import detect  # noqa: E402
from read_manifest import read_manifests  # noqa: E402

# Project type -> palette. The agent may override with a reason.
PALETTE_BY_TYPE = {
    "cli": "harbor",
    "api": "harbor",
    "library": "orchard",
    "app": "dusk",
    "skill": "ink",
    "unknown": "ink",
}

TYPE_WORD = {"cli": "CLI", "api": "API", "library": "library", "app": "app", "skill": "skill"}

EMPTY_DESCRIPTIONS = {"", "todo", "tbd", "a new project", "description", "my project", "add your description here"}


def suggest_eyebrow(info: dict) -> str | None:
    """Two or three factual words for the hero, such as "Rust CLI"."""
    kind = info.get("project_type")
    if kind == "skill":
        return "Agent skill"
    word = TYPE_WORD.get(kind or "")
    if not word:
        return None
    lead = info.get("framework") if kind in {"app", "api"} else info.get("primary_language")
    lead = lead or info.get("primary_language")
    return f"{lead} {word}" if lead else None


def gather(root: Path, verify: bool = False, checker=None, palette: str | None = None, ci: bool = False) -> dict:
    """Collect every fact into one dictionary. `checker` is injectable for tests."""
    info = detect(root)
    manifests = read_manifests(root)
    primary = manifests.get("primary") or {}

    registry = None
    if verify and primary.get("name"):
        if checker is None:
            from check_published import check as checker  # noqa: PLC0415 - network only when asked
        registry = checker(root)

    palette = palette or PALETTE_BY_TYPE.get(info["project_type"], "ink")
    confirmed = bool(registry and registry["verdict"] == "confirmed")
    badges = build_badges(root, palette=palette, published=confirmed, ci=ci)
    if registry and not confirmed:
        # Replace the generic "pass --verify" refusal with the verdict we have.
        badges["refused"] = [
            note for note in badges["refused"] if not note.startswith("version:")
        ] + [f"version: registry verdict is {registry['verdict']!r}. {registry['advice']}"]

    name = primary.get("name") or info.get("skill_name") or info["directory"]
    name_source = primary.get("source") if primary.get("name") else ("SKILL.md" if info.get("skill_name") else "directory name")
    description = primary.get("description")
    description_source = primary.get("source")
    if isinstance(description, str) and description.strip().lower().rstrip(".") in EMPTY_DESCRIPTIONS:
        description = None
    if not description and info.get("skill_description"):
        description, description_source = info["skill_description"], "SKILL.md"

    install = []
    for hint in info["install_hints"]:
        usable = hint["confidence"] == "high" or confirmed
        if hint["confidence"] == "high":
            status = "usable"
        elif registry is None:
            status = "unverified"
        else:
            status = "usable" if confirmed else "refused"
        reason = hint["reason"]
        if hint["confidence"] == "low" and registry is not None:
            reason = f"Registry verdict: {registry['verdict']}."
        install.append({**hint, "reason": reason, "status": status, "usable": usable})

    unknown = []
    if not description:
        unknown.append("A one-line description. No manifest has one. Ask the user.")
    if not info["license"] and not primary.get("license"):
        unknown.append("The license. There is no license file. Leave the section and the badge out.")
    if not any(item["usable"] for item in install):
        unknown.append("How to install or run it. No command could be verified. Ask the user.")
    if not info["entry_points"]:
        unknown.append("A usage example. No entry point was found. Read the source or ask.")
    if info["project_type"] == "app" and not info["media"]:
        unknown.append("A screenshot or GIF. None is in the repo. Ask once, and omit the demo if there is none.")
    if info["project_type"] == "unknown":
        unknown.append("The project type. Read the code and pick library, CLI, app, or API.")

    return {
        "name": name,
        "name_source": name_source,
        "description": description,
        "description_source": description_source if description else None,
        "version": primary.get("version"),
        "detect": info,
        "manifests": manifests,
        "registry": registry,
        "install": install,
        "badges": badges,
        "suggest": {
            "palette": palette,
            "motif": PALETTES[palette]["pattern"],
            "eyebrow": suggest_eyebrow(info),
        },
        "unknown": unknown,
    }


def to_markdown(facts: dict) -> str:
    info = facts["detect"]
    primary = facts["manifests"].get("primary") or {}
    lines = [f"# Fact sheet: {facts['name']}", ""]
    lines.append("Only what is listed here may appear in the README as fact.")
    lines += ["", "## Identity", ""]
    lines.append(f"- Name: {facts['name']} (from {facts['name_source']})")
    if facts["description"]:
        lines.append(f'- Description: "{facts["description"]}" (from {facts["description_source"]})')
    else:
        lines.append("- Description: none found")
    if facts["version"]:
        lines.append(f"- Version: {facts['version']}")
    lines.append(f"- Type: {info['project_type']}" + (f" ({'; '.join(info['signals'])})" if info["signals"] else ""))
    if info["languages"]:
        top = info["languages"][0]
        lines.append(f"- Language: {info['primary_language']} ({round(top['share'] * 100)}% of {sum(l['files'] for l in info['languages'])} source files)")
    else:
        lines.append("- Language: no recognized source files")
    lines.append(f"- Framework: {info['framework'] or 'none detected'}")
    for key in ("python_requires", "rust_version"):
        if primary.get(key):
            lines.append(f"- Requires: {key.replace('_', ' ')} {primary[key]}")
    for engine, version in (primary.get("engines") or {}).items():
        lines.append(f"- Requires: {engine} {version}")
    license_info = info["license"]
    if license_info and license_info["spdx"]:
        lines.append(f"- License: {license_info['spdx']} (from {license_info['file']})")
    elif license_info:
        lines.append(f"- License: {license_info['file']} exists, text not recognized")
    elif primary.get("license"):
        lines.append(f"- License: {primary['license']} (manifest field, no license file)")
    else:
        lines.append("- License: none found")
    remote = info["repository"]
    if remote:
        lines.append(f"- Repository: {remote['host']}/{remote['owner']}/{remote['repo']} (from {remote['source']})")
    else:
        lines.append("- Repository: no git remote")
    if info["workspace"]:
        lines.append(f"- Workspace: {info['workspace']['kind']} with members {', '.join(info['workspace']['members']) or 'unlisted'}")
    lines.append(f"- CI: {', '.join(info['ci']) if info['ci'] else 'none'}")

    lines += ["", "## Install", ""]
    if facts["registry"]:
        registry = facts["registry"]
        lines.append(f"Registry check ({registry['ecosystem']}): **{registry['verdict']}**. {registry['advice']}")
        lines.append("")
    marks = {"usable": "USE", "refused": "DO NOT USE", "unverified": "UNVERIFIED"}
    for hint in facts["install"]:
        lines.append(f"- {marks[hint['status']]}: `{hint['command']}`. {hint['reason']}")
    if not facts["install"]:
        lines.append("- No install command found.")
    if any(hint["status"] == "unverified" for hint in facts["install"]):
        lines.append("")
        lines.append("Run again with --verify before printing an UNVERIFIED command.")

    lines += ["", "## Commands the repo defines", ""]
    for command in info["commands"]:
        lines.append(f"- {command['kind']}: `{command['command']}` ({command['reason']})")
    if not info["commands"]:
        lines.append("- None found.")

    lines += ["", "## Entry points", ""]
    lines += [f"- {entry}" for entry in info["entry_points"]] or ["- None found."]

    lines += ["", "## Existing docs and media", ""]
    readme = info["readme"]
    if readme:
        lines.append(f"- {readme['file']}: {readme['lines']} lines, {readme['words']} words, {readme['headings']} headings, {readme['images']} images")
    else:
        lines.append("- No README yet.")
    others = [doc for doc in info["docs"] if not doc.lower().startswith("readme")]
    if others:
        lines.append(f"- Other docs: {', '.join(others)}")
    lines.append(f"- Media: {', '.join(info['media']) if info['media'] else 'none'}")

    suggest = facts["suggest"]
    lines += ["", "## Hero", ""]
    lines.append(f"- Palette: {suggest['palette']}")
    lines.append(f"- Motif: {suggest['motif']}")
    lines.append(f"- Eyebrow: {suggest['eyebrow'] or 'none (use the accent rule)'}")

    lines += ["", "## Badge row", "", "```html", facts["badges"]["html"] or "<!-- no badge could be verified -->", "```", ""]
    lines.append("Refused:")
    lines += [f"- {note}" for note in facts["badges"]["refused"]]

    lines += ["", "## Still unknown", ""]
    lines += [f"- {item}" for item in facts["unknown"]] or ["- Nothing. Every slot can be filled from the repository."]
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Print a fact sheet for a repository.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root.")
    parser.add_argument("--verify", action="store_true", help="Ask the package registry whether the project is published (network).")
    parser.add_argument("--palette", choices=sorted(PALETTES), help="Use this palette, not the one suggested from the project type.")
    parser.add_argument("--ci", action="store_true", help="Add a CI status badge. The GitHub repository must be public.")
    parser.add_argument("--json", action="store_true", help="Print the facts as JSON.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    facts = gather(root, verify=args.verify, palette=args.palette, ci=args.ci)
    if args.json:
        json.dump(facts, sys.stdout, indent=2)
        sys.stdout.write("\n")
    else:
        sys.stdout.write(to_markdown(facts))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
