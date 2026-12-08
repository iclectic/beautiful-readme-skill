#!/usr/bin/env python3
"""Render a README through GitHub's own markdown API and report what changed.

lint_readme.py checks the rules offline. This script asks the real renderer.
It posts the README text to https://api.github.com/markdown, compares the
HTML that comes back with what the file asked for, and writes a preview
page you can open in a browser.

    python3 scripts/preview.py README.md                  # report + preview file
    python3 scripts/preview.py README.md --theme dark     # force the dark hero
    python3 scripts/preview.py README.md --check          # report only

Uses the network. The README text is sent to GitHub, so do not run it on a
README you are not allowed to publish. Unauthenticated calls are limited to
60 an hour. Set GITHUB_TOKEN to raise that.

The preview page loads GitHub's markdown stylesheet from a CDN. It is a
close match for github.com, not a pixel copy: fonts and the page chrome
around the README differ.
"""

from __future__ import annotations

import argparse
import html
import json
import os
import re
import sys
import tempfile
import urllib.error
import urllib.request
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from lint_readme import TagCollector, mask_code  # noqa: E402

API_URL = "https://api.github.com/markdown"
STYLESHEET = "https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown{suffix}.css"

# GitHub rewrites these on purpose (image proxy, anchor prefixes), so a
# changed value is not a stripped one.
REWRITTEN_ATTRS = {"src", "href", "srcset", "id", "name"}


def render_markdown(text: str, token: str | None = None, timeout: float = 20.0) -> str:
    """Return GitHub's HTML for a markdown document."""
    headers = {
        "Accept": "application/vnd.github+json",
        "Content-Type": "application/json",
        "User-Agent": "beautiful-readme-skill (README preview)",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    body = json.dumps({"text": text, "mode": "gfm"}).encode("utf-8")
    request = urllib.request.Request(API_URL, data=body, headers=headers)
    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            return response.read().decode("utf-8")
    except urllib.error.HTTPError as exc:
        if exc.code in (403, 429):
            raise SystemExit("GitHub rate limit reached. Set GITHUB_TOKEN, or try again later.") from exc
        raise SystemExit(f"GitHub's markdown API answered HTTP {exc.code}.") from exc
    except (urllib.error.URLError, TimeoutError) as exc:
        raise SystemExit(f"Could not reach api.github.com: {getattr(exc, 'reason', exc)}") from exc


def sanitizer_report(source: str, rendered: str) -> list[str]:
    """Describe what the renderer removed or showed literally. Empty means nothing."""
    notes: list[str] = []
    masked, _, _ = mask_code(source)
    wanted = TagCollector()
    wanted.feed(masked)
    got = TagCollector()
    got.feed(rendered)

    asked = Counter(tag for tag, _, _ in wanted.tags)
    kept = Counter(tag for tag, _, _ in got.tags)
    for tag in sorted(asked):
        missing = asked[tag] - kept.get(tag, 0)
        if missing > 0:
            escaped = f"&lt;{tag}" in rendered
            how = "printed as literal text" if escaped else "removed"
            notes.append(f"<{tag}>: {missing} of {asked[tag]} {how}.")

    kept_attrs = {(tag, name, value) for tag, attrs, _ in got.tags for name, value in attrs.items()}
    seen = set()
    for tag, attrs, line in wanted.tags:
        for name, value in attrs.items():
            if name in REWRITTEN_ATTRS or (tag, name) in seen:
                continue
            if (tag, name, value) not in kept_attrs:
                seen.add((tag, name))
                notes.append(f'{name}="{value}" on <{tag}> (line {line}) did not survive.')

    # Markdown syntax that reached the page as text was inside an HTML block.
    text_only = re.sub(r"<pre\b.*?</pre>|<code\b.*?</code>", "", rendered, flags=re.DOTALL)
    text_only = html.unescape(re.sub(r"<[^>]+>", "", text_only))
    literal = re.findall(r"!\[[^\]\n]*\]\([^)\n]+\)|\*\*[^*\n]+\*\*", text_only)
    for sample in literal[:5]:
        notes.append(f"Markdown shown literally: {sample[:60]}")
    return notes


def force_theme(rendered: str, theme: str) -> str:
    """Make every <picture> show the light or dark source regardless of the viewer."""
    other = "dark" if theme == "light" else "light"
    rendered = re.sub(
        rf'<source[^>]*media="\(prefers-color-scheme: {other}\)"[^>]*>\s*', "", rendered
    )
    return rendered.replace(f'media="(prefers-color-scheme: {theme})"', 'media="all"')


def build_page(rendered: str, readme: Path, theme: str) -> str:
    suffix = {"auto": "", "light": "-light", "dark": "-dark"}[theme]
    background = {"auto": "Canvas", "light": "#ffffff", "dark": "#0d1117"}[theme]
    border = {"auto": "color-mix(in srgb, CanvasText 22%, Canvas)", "light": "#d1d9e0", "dark": "#3d444d"}[theme]
    text = {"auto": "CanvasText", "light": "#1f2328", "dark": "#f0f6fc"}[theme]
    if theme != "auto":
        rendered = force_theme(rendered, theme)
    base = readme.resolve().parent.as_uri() + "/"
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="{'light dark' if theme == 'auto' else theme}">
<title>Preview: {html.escape(readme.name)}</title>
<base href="{html.escape(base)}">
<link rel="stylesheet" href="{STYLESHEET.format(suffix=suffix)}">
<style>
  /* The same box GitHub draws around a README on the repository page. */
  body {{ margin: 0; padding: 24px; background: {background}; }}
  .readme-box {{ box-sizing: border-box; max-width: 896px; margin: 0 auto; border: 1px solid {border}; border-radius: 6px; overflow: hidden; }}
  .readme-name {{ padding: 12px 16px; border-bottom: 1px solid {border}; font: 600 14px/20px -apple-system, "Segoe UI", Helvetica, Arial, sans-serif; color: {text}; }}
  .markdown-body {{ box-sizing: border-box; padding: 32px; }}
  @media (max-width: 600px) {{
    body {{ padding: 0; }}
    .readme-box {{ border-width: 1px 0; border-radius: 0; }}
    .markdown-body {{ padding: 16px; }}
  }}
</style>
</head>
<body>
<div class="readme-box">
<div class="readme-name">{html.escape(readme.name)}</div>
<article class="markdown-body">
{rendered}
</article>
</div>
</body>
</html>
"""


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Render a README with GitHub's markdown API.")
    parser.add_argument("readme", type=Path, help="README file to render.")
    parser.add_argument("--out", type=Path, help="Where to write the preview page. Defaults to a temp file.")
    parser.add_argument("--theme", choices=("auto", "light", "dark"), default="auto", help="Force a color scheme for the preview.")
    parser.add_argument("--check", action="store_true", help="Print the report only. Exit 1 if GitHub changed the markup.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    try:
        source = args.readme.read_text(encoding="utf-8")
    except OSError as exc:
        print(f"{args.readme}: {exc}", file=sys.stderr)
        return 2
    token = os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")
    rendered = render_markdown(source, token)
    notes = sanitizer_report(source, rendered)
    if notes:
        print(f"GitHub changed {len(notes)} thing(s) in {args.readme}:")
        for note in notes:
            print(f"  - {note}")
    else:
        print(f"{args.readme}: GitHub kept every tag and attribute.")
    if args.check:
        return 1 if notes else 0
    if args.out:
        destination = args.out
        destination.parent.mkdir(parents=True, exist_ok=True)
    else:
        handle = tempfile.NamedTemporaryFile(
            "w", prefix="readme-preview-", suffix=".html", delete=False, encoding="utf-8"
        )
        handle.close()
        destination = Path(handle.name)
    destination.write_text(build_page(rendered, args.readme, args.theme), encoding="utf-8")
    print(f"preview: {destination}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
