#!/usr/bin/env python3
"""Check whether this project is really published on its package registry.

A manifest with a name does not prove `pip install name` works. The name may
be unpublished, or it may belong to somebody else's package. This script
asks the registry (npm, PyPI, crates.io, or the Go module proxy) and compares
the repository the registry lists with this repository.

    python3 scripts/check_published.py .

It prints JSON with one of these verdicts:

    confirmed      Published, and the registry points at this repository.
    unverified     The name is published, but nothing ties it to this repo.
    name-taken     The name is published by a different repository.
    not-published  The registry has no package with this name.
    private        The manifest marks the package private.
    unknown        The registry could not be reached.
    no-manifest    There is no package manifest to check.

Only "confirmed" permits a registry install command or a version badge.
This is the one script here that uses the network. It sends the package
name to the public registry and nothing else.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Callable

sys.path.insert(0, str(Path(__file__).resolve().parent))

from detect_stack import git_remote  # noqa: E402
from read_manifest import read_manifests  # noqa: E402

USER_AGENT = "beautiful-readme-skill (README generator; checks package existence)"

ADVICE = {
    "confirmed": "Safe to print the registry install command, and to pass --published to badges.py.",
    "unverified": (
        "The name exists on the registry, but nothing links it to this repository. "
        "Ask the user before printing a registry command or a version badge."
    ),
    "name-taken": (
        "A different project owns this name on the registry. Do not print a registry "
        "install command or a version badge. Use the local install command."
    ),
    "not-published": "Do not print a registry install command or a version badge. Use the local install command.",
    "private": "The package is private. Document the local install only.",
    "unknown": "The registry could not be reached. Treat the package as unpublished unless the user confirms.",
    "no-manifest": "Nothing to check. Document how to run the project from a checkout.",
}

# (status code, parsed JSON or None). A 404 is a normal answer, not an error.
Fetcher = Callable[[str], tuple[int, dict | None]]


def fetch_json(url: str, timeout: float = 10.0) -> tuple[int, dict | None]:
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            body = response.read().decode("utf-8", errors="replace")
            status = response.status
    except urllib.error.HTTPError as exc:
        return exc.code, None
    try:
        data = json.loads(body)
    except json.JSONDecodeError:
        return status, None
    return status, data if isinstance(data, dict) else None


def repo_key(url: object) -> str | None:
    """Reduce any repository URL to 'host/owner/repo' in lowercase."""
    if isinstance(url, dict):
        url = url.get("url")
    if not isinstance(url, str) or not url.strip():
        return None
    text = re.sub(r"^git\+", "", url.strip())
    if "://" in text:
        parsed = urllib.parse.urlparse(text)
        host, path = parsed.hostname or "", parsed.path
    else:
        scp = re.match(r"^(?:[^@/]+@)?([^:/]+):(.+)$", text)
        if scp:
            # git@github.com:owner/repo.git
            host, path = scp.group(1), scp.group(2)
        else:
            # A bare path such as a Go module: github.com/owner/repo
            parsed = urllib.parse.urlparse("https://" + text)
            host, path = parsed.hostname or "", parsed.path
    parts = [part for part in path.strip("/").split("/") if part]
    if not host or len(parts) < 2:
        return None
    repo = re.sub(r"\.git$", "", parts[1])
    return f"{host.lower().removeprefix('www.')}/{parts[0].lower()}/{repo.lower()}"


def go_escape(module: str) -> str:
    """The module proxy writes an uppercase letter as '!' plus its lowercase form."""
    return "".join("!" + char.lower() if char.isupper() else char for char in module)


def lookup(ecosystem: str, name: str, fetch: Fetcher) -> dict:
    """Ask one registry about one name. Returns published, latest, page, and repository URLs."""
    result = {"published": None, "latest": None, "page": None, "repositories": []}
    if ecosystem == "npm":
        quoted = urllib.parse.quote(name, safe="@")
        status, data = fetch(f"https://registry.npmjs.org/{quoted}")
        result["page"] = f"https://www.npmjs.com/package/{name}"
        if data:
            result["latest"] = (data.get("dist-tags") or {}).get("latest")
            result["repositories"] = [data.get("repository"), data.get("homepage")]
    elif ecosystem == "pypi":
        status, data = fetch(f"https://pypi.org/pypi/{urllib.parse.quote(name)}/json")
        result["page"] = f"https://pypi.org/project/{name}/"
        if data:
            info = data.get("info") or {}
            result["latest"] = info.get("version")
            urls = info.get("project_urls") or {}
            result["repositories"] = [*urls.values(), info.get("home_page")]
    elif ecosystem == "crates":
        status, data = fetch(f"https://crates.io/api/v1/crates/{urllib.parse.quote(name)}")
        result["page"] = f"https://crates.io/crates/{name}"
        if data:
            crate = data.get("crate") or {}
            result["latest"] = crate.get("max_stable_version") or crate.get("max_version")
            result["repositories"] = [crate.get("repository"), crate.get("homepage")]
    elif ecosystem == "go":
        status, data = fetch(f"https://proxy.golang.org/{go_escape(name)}/@latest")
        result["page"] = f"https://pkg.go.dev/{name}"
        if data:
            result["latest"] = data.get("Version")
            # A Go module path is its own address, so the path is the link.
            result["repositories"] = [name]
    else:
        raise ValueError(f"Unsupported ecosystem: {ecosystem}")
    if status == 200:
        result["published"] = True
    elif status in (404, 410):
        result["published"] = False
    result["status"] = status
    result["repositories"] = [url for url in result["repositories"] if url]
    return result


def check(root: Path, fetch: Fetcher = fetch_json, ecosystem: str | None = None, name: str | None = None) -> dict:
    """Decide whether a registry install command would be true for this repository."""
    manifests = read_manifests(root)
    primary = manifests.get("primary") or {}
    if ecosystem and not name:
        # Pick the manifest for the requested ecosystem, not just the first one.
        primary = next((m for m in manifests.get("manifests") or [] if m.get("ecosystem") == ecosystem), {})
    ecosystem = ecosystem or primary.get("ecosystem")
    name = name or primary.get("name")
    report = {
        "ecosystem": ecosystem,
        "name": name,
        "verdict": "no-manifest",
        "published": None,
        "latest": None,
        "local_version": primary.get("version"),
        "registry_page": None,
        "registry_repositories": [],
        "local_repositories": [],
    }
    if not ecosystem or not name:
        report["advice"] = ADVICE["no-manifest"]
        return report
    if primary.get("private"):
        report["verdict"] = "private"
        report["advice"] = ADVICE["private"]
        return report

    local = []
    remote = git_remote(root)
    if remote:
        local.append(f"https://{remote['host']}/{remote['owner']}/{remote['repo']}")
    if primary.get("repository"):
        local.append(primary["repository"])
    report["local_repositories"] = local

    try:
        found = lookup(ecosystem, name, fetch)
    except (urllib.error.URLError, TimeoutError, OSError) as exc:
        report["verdict"] = "unknown"
        report["error"] = str(getattr(exc, "reason", exc))
        report["advice"] = ADVICE["unknown"]
        return report

    report["published"] = found["published"]
    report["latest"] = found["latest"]
    report["registry_page"] = found["page"]
    report["registry_repositories"] = found["repositories"]

    if found["published"] is False:
        verdict = "not-published"
    elif found["published"] is None:
        verdict = "unknown"
        report["error"] = f"registry answered HTTP {found['status']}"
    else:
        ours = {key for key in map(repo_key, local) if key}
        theirs = {key for key in map(repo_key, found["repositories"]) if key}
        if ecosystem == "go":
            # The proxy served this exact module path, so the install is real.
            verdict = "confirmed"
        elif ours and theirs:
            verdict = "confirmed" if ours & theirs else "name-taken"
        else:
            verdict = "unverified"
    report["verdict"] = verdict
    report["advice"] = ADVICE[verdict]
    return report


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Check that the package is published by this repository.")
    parser.add_argument("path", nargs="?", default=".", help="Repository root.")
    parser.add_argument("--ecosystem", choices=("npm", "pypi", "crates", "go"), help="Override the detected registry.")
    parser.add_argument("--name", help="Override the package name from the manifest.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    root = Path(args.path)
    if not root.is_dir():
        print(f"Not a directory: {root}", file=sys.stderr)
        return 1
    json.dump(check(root, ecosystem=args.ecosystem, name=args.name), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
