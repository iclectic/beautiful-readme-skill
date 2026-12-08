#!/usr/bin/env python3
"""Lint a README against what GitHub renders and what the design system allows.

Offline and standard library only. It reads the file, never the network.

    python3 scripts/lint_readme.py README.md
    python3 scripts/lint_readme.py README.md --strict     # warnings fail too
    python3 scripts/lint_readme.py README.md --json

Errors are things that render wrong on github.com or state something the
file cannot back up: markup the sanitizer strips, an image with no alt text,
a link to a file that is not there, a hand-typed "coverage 98%" badge.
Warnings are taste and mobile problems: Title Case headings, a wide table,
hype words, a badge from a second badge service.

Exit code 0 means no errors (and, with --strict, no warnings). 1 means the
README needs work. 2 means the file could not be read.

The sanitizer rules here were checked against GitHub's own markdown API.
See references/github-rendering.md, and preview.py to run that check on a
specific README.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.parse
from dataclasses import asdict, dataclass
from html.parser import HTMLParser
from pathlib import Path

# GitHub shows these tags as literal text, or drops them and their effect.
STRIPPED_TAGS = {
    "style": "GitHub prints a <style> block as text. There is no CSS in a README.",
    "script": "GitHub prints a <script> block as text.",
    "iframe": "GitHub prints an <iframe> as text. Link to the page instead.",
    "link": "GitHub removes <link>. There is no stylesheet to load.",
    "svg": "GitHub removes inline <svg>. Commit the SVG and reference it with <img>.",
    "object": "GitHub removes <object>.",
    "embed": "GitHub removes <embed>.",
    "form": "GitHub removes <form>.",
    "input": "GitHub removes <input>.",
    "button": "GitHub removes <button>.",
    "canvas": "GitHub removes <canvas>.",
    "meta": "GitHub removes <meta>.",
    "base": "GitHub removes <base>.",
    "marquee": "GitHub removes <marquee>.",
}

# The tag is removed and its text kept, so the styling silently disappears.
UNWRAPPED_TAGS = {"font", "center", "small", "big", "u", "abbr", "blink"}

# Attributes the sanitizer deletes. The first group breaks a layout that
# depends on it, so it is an error. The second is only dead weight.
STRIPPED_ATTRS_ERROR = {"style", "class"}
STRIPPED_ATTRS_WARN = {"bgcolor", "border", "target", "color", "face", "cellspacing"}

# CommonMark "type 6" HTML block starters. A block that starts with one of
# these runs to the next blank line, and markdown inside it is not parsed.
BLOCK_TAGS = {
    "address", "article", "aside", "blockquote", "center", "details", "dialog", "dd", "div", "dl",
    "dt", "fieldset", "figcaption", "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header",
    "hr", "li", "main", "nav", "ol", "p", "section", "source", "summary", "table", "tbody", "td",
    "tfoot", "th", "thead", "tr", "ul",
}

WEAK_ALT = {
    "image", "img", "picture", "photo", "banner", "logo", "screenshot", "screen shot", "demo", "gif",
    "badge", "icon", "hero", "header", "alt", "alt text", "untitled", "preview",
}

OTHER_BADGE_HOSTS = {"badgen.net", "flat.badgen.net", "badge.fury.io", "forthebadge.com", "badges.gitter.im", "badges.frapsoft.com"}

# Remote images that are expected in a README and do not need a warning.
TRUSTED_IMAGE_HOSTS = (
    "img.shields.io",
    "api.star-history.com",
    "raw.githubusercontent.com",
    "user-images.githubusercontent.com",
    "private-user-images.githubusercontent.com",
    "github.com",
    "camo.githubusercontent.com",
)

VANITY_BADGE = re.compile(
    r"/(github/(stars|forks|watchers|followers|downloads)|npm/d[wmyt]|pypi/d[dwm]|crates/dr?|"
    r"twitter/|docker/pulls|visitor|hits)\b",
    re.IGNORECASE,
)
# A static badge whose label claims a measurement.
FAKE_METRIC_LABEL = re.compile(
    r"^(coverage|cov|tests?|build|ci|passing|downloads?|stars?|uptime|grade|quality|score|users?|rating)$",
    re.IGNORECASE,
)

PLACEHOLDER_ANYWHERE = re.compile(
    r"your[-_ ]?(?:user)?name|your[-_ ]repo|\bOWNER/REPO\b|<owner>|<repo>|<your[- ][^>]+>|\busername/repo\b",
    re.IGNORECASE,
)
PLACEHOLDER_PROSE = re.compile(
    r"\bTODO\b|\bTBD\b|lorem ipsum|coming soon|insert (?:a |an |the )?(?:screenshot|image|gif|logo|description)|"
    r"\badd (?:a |your )?description here\b|\bproject title\b",
    re.IGNORECASE,
)
HYPE = re.compile(
    r"\b(blazing(?:ly)?[- ]fast|lightning[- ]fast|seamless(?:ly)?|cutting[- ]edge|state[- ]of[- ]the[- ]art|"
    r"revolutionary|next[- ]generation|world[- ]class|best[- ]in[- ]class|enterprise[- ]grade|game[- ]chang\w+|"
    r"supercharge\w*|effortless(?:ly)?|robust|powerful|performant|battle[- ]tested|production[- ]ready|"
    r"just works|trusted by|used by (?:thousands|millions|lots|many))\b",
    re.IGNORECASE,
)

EMOJI = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF\U0001F1E6-\U0001F1FF]"
)
EMOJI_SHORTCODE = re.compile(r"(?<![\w/:]):[a-z][a-z0-9_+-]*:(?![\w/])")

# Words that are lowercase in a sentence case heading unless they come first.
COMMON_WORDS = {
    "a", "an", "and", "the", "of", "in", "for", "on", "to", "with", "is", "it", "do", "does", "you",
    "your", "get", "how", "what", "why", "works", "work", "use", "used", "using", "usage", "run",
    "running", "build", "building", "test", "testing", "tests", "start", "started", "guide", "quick",
    "reference", "options", "overview", "features", "notes", "setup", "example", "examples", "install",
    "installation", "configuration", "config", "contributing", "license", "roadmap", "documentation",
    "docs", "project", "structure", "requirements", "support", "acknowledgements", "acknowledgments",
    "credits", "changelog", "development", "deployment", "commands", "command", "table", "contents",
    "more", "status", "demo", "before", "after", "layouts", "palettes", "scripts", "history", "star",
}


@dataclass
class Finding:
    line: int
    level: str  # "error" or "warning"
    rule: str
    message: str


def mask_code(text: str) -> tuple[str, list[tuple[int, str]], list[int]]:
    """Blank out fenced blocks and inline code, keeping line numbers.

    Returns (masked text, [(line number, code line)], [lines of unclosed fences]).
    """
    masked_lines: list[str] = []
    code_lines: list[tuple[int, str]] = []
    fence = None  # (char, length, opening line)
    for number, line in enumerate(text.split("\n"), start=1):
        opener = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if fence is None:
            if opener:
                fence = (opener.group(1)[0], len(opener.group(1)), number)
                masked_lines.append("")
            else:
                masked_lines.append(line)
            continue
        # Inside a fence: it closes on a line of the same character, at least as long.
        closer = re.match(r"^ {0,3}(`{3,}|~{3,})\s*$", line)
        if closer and closer.group(1)[0] == fence[0] and len(closer.group(1)) >= fence[1]:
            fence = None
        else:
            code_lines.append((number, line))
        masked_lines.append("")
    unclosed = [fence[2]] if fence else []
    masked = "\n".join(masked_lines)

    def blank(match: re.Match) -> str:
        # Keep newlines and length so line numbers and columns still line up.
        return re.sub(r"[^\n]", " ", match.group(0))

    # Inline code spans, then the contents of HTML <pre> and <code> elements.
    masked = re.sub(r"(`+)(?!`)(.+?)(?<!`)\1(?!`)", blank, masked)
    masked = re.sub(
        r"(?<=<pre>)(.*?)(?=</pre>)|(?<=<code>)(.*?)(?=</code>)",
        blank,
        masked,
        flags=re.DOTALL | re.IGNORECASE,
    )
    return masked, code_lines, unclosed


class TagCollector(HTMLParser):
    """Collects (tag, attrs, line) for every start tag, plus closing tags."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.tags: list[tuple[str, dict[str, str | None], int]] = []
        self.closed: list[tuple[str, int]] = []

    def handle_starttag(self, tag, attrs):
        self.tags.append((tag, dict(attrs), self.getpos()[0]))

    def handle_startendtag(self, tag, attrs):
        self.tags.append((tag, dict(attrs), self.getpos()[0]))

    def handle_endtag(self, tag):
        self.closed.append((tag, self.getpos()[0]))


def slugify(heading: str) -> str:
    """GitHub's heading anchor: lowercase, punctuation dropped, spaces to hyphens."""
    text = re.sub(r"<[^>]+>", "", heading)
    text = re.sub(r"!?\[([^\]]*)\]\([^)]*\)", r"\1", text)
    text = EMOJI.sub("", text).strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def repo_root(start: Path) -> Path:
    for candidate in (start, *start.parents):
        if (candidate / ".git").exists():
            return candidate
    return start


def is_local(target: str) -> bool:
    return not re.match(r"^(?:[a-z][a-z0-9+.-]*:|//|#)", target, re.IGNORECASE)


def split_srcset(value: str) -> list[str]:
    return [part.strip().split()[0] for part in value.split(",") if part.strip()]


def lint(text: str, readme: Path | None = None) -> list[Finding]:
    """Return every finding for one README. `readme` enables the file checks."""
    findings: list[Finding] = []

    def add(line: int, level: str, rule: str, message: str) -> None:
        findings.append(Finding(line, level, rule, message))

    text = text.replace("\r\n", "\n")
    masked, code_lines, unclosed = mask_code(text)
    lines = masked.split("\n")
    for line in unclosed:
        add(line, "error", "fence-unclosed", "This code fence never closes. Everything after it renders as code.")

    parser = TagCollector()
    parser.feed(masked)
    tags = parser.tags

    # --- Markup the sanitizer removes ------------------------------------
    for tag, attrs, line in tags:
        if tag in STRIPPED_TAGS:
            add(line, "error", "stripped-tag", STRIPPED_TAGS[tag])
        elif tag in UNWRAPPED_TAGS:
            add(line, "warning", "unwrapped-tag", f"GitHub removes <{tag}> and keeps its text, so the styling is lost.")
        for name in attrs:
            if name in STRIPPED_ATTRS_ERROR:
                add(line, "error", "stripped-attr", f'GitHub deletes the {name} attribute on <{tag}>. Use align="center" and width, or plain markdown.')
            elif name.startswith("on"):
                add(line, "error", "stripped-attr", f"GitHub deletes the {name} handler on <{tag}>.")
            elif name in STRIPPED_ATTRS_WARN:
                add(line, "warning", "stripped-attr", f"GitHub deletes the {name} attribute on <{tag}>.")

    # --- Images ----------------------------------------------------------
    images: list[tuple[str, str | None, int]] = []  # (src, alt, line)
    for tag, attrs, line in tags:
        if tag == "img":
            images.append((attrs.get("src") or "", attrs.get("alt"), line))
            width = attrs.get("width") or ""
            if width.isdigit() and int(width) > 900:
                add(line, "warning", "img-fixed-width", f'width="{width}" is wider than GitHub\'s content column. Use width="100%" or 720.')
            if (attrs.get("src") or "").startswith("data:"):
                add(line, "error", "img-data-uri", "GitHub removes data: image sources. Commit the image and reference its path.")
    for match in re.finditer(r"!\[([^\]]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)", masked):
        line = masked.count("\n", 0, match.start()) + 1
        images.append((match.group(2), match.group(1), line))

    for src, alt, line in images:
        stem = Path(urllib.parse.urlparse(src).path).stem.lower()
        if alt is None or not alt.strip():
            add(line, "error", "img-alt-missing", "Image has no alt text. Say what it shows or claims.")
        elif alt.strip().lower() in WEAK_ALT or alt.strip().lower() in {stem, stem.replace("-", " "), stem.replace("_", " ")}:
            add(line, "warning", "img-alt-weak", f'alt="{alt.strip()}" names the file, not the content. Write what the image says.')
        host = (urllib.parse.urlparse(src).hostname or "").lower()
        if host in OTHER_BADGE_HOSTS:
            add(line, "warning", "badge-host", f"Badge from {host}. Use shields.io for the whole row so it looks like one set.")
        elif host and not host.endswith(TRUSTED_IMAGE_HOSTS):
            add(line, "warning", "remote-image", f"Image is hotlinked from {host}. Commit it to the repo so it cannot disappear.")

    # --- Badges ----------------------------------------------------------
    shields = [(src, line) for src, _, line in images if (urllib.parse.urlparse(src).hostname or "") == "img.shields.io"]
    styles = set()
    for src, line in shields:
        parsed = urllib.parse.urlparse(src)
        query = urllib.parse.parse_qs(parsed.query)
        styles.add((query.get("style") or ["flat"])[0])
        path = urllib.parse.unquote(parsed.path)
        if VANITY_BADGE.search(path):
            add(line, "warning", "badge-vanity", "Star, download, and visitor counters are vanity metrics. The design system leaves them out.")
        label = None
        if path.startswith("/static/v1"):
            label = (query.get("label") or [""])[0]
        elif path.startswith("/badge/"):
            # /badge/label-message-color, where "--" is a literal hyphen.
            body = path[len("/badge/"):].replace("--", "\0")
            label = body.split("-", 1)[0].replace("\0", "-").replace("_", " ")
        if label is not None and FAKE_METRIC_LABEL.match(label.strip()):
            add(line, "error", "badge-fake-metric", f'A static "{label.strip()}" badge is typed by hand, so it is not a measurement. Use a live endpoint or remove it.')
        elif label is not None and label.strip().lower() in {"version", "release", "npm", "pypi", "crates.io"}:
            add(line, "warning", "badge-static-version", "A hand-typed version badge goes stale. Use the registry's live shields endpoint.")
    if len(styles) > 1:
        add(shields[0][1], "warning", "badge-style-mixed", f"Badges mix styles ({', '.join(sorted(styles))}). Pick one. The design system uses flat-square.")
    elif styles and styles != {"flat-square"}:
        add(shields[0][1], "warning", "badge-style", f"Badges use style={next(iter(styles))}. The design system uses flat-square.")
    if len(shields) > 6:
        add(shields[0][1], "warning", "badge-count", f"{len(shields)} badges. More than six wraps into a stack on a phone.")

    # --- <picture> -------------------------------------------------------
    unconditional = False  # an earlier <source> in this <picture> has no media query
    for tag, attrs, line in tags:
        if tag == "picture":
            unconditional = False
        elif tag == "source":
            if unconditional:
                add(line, "error", "picture-order", "This <source> can never match: an earlier <source> has no media attribute. Put the dark source first.")
            if not attrs.get("media"):
                unconditional = True
    pictures_opened = [line for tag, _, line in tags if tag == "picture"]
    pictures_closed = [line for tag, line in parser.closed if tag == "picture"]
    for opened in pictures_opened:
        closing = next((line for line in pictures_closed if line >= opened), None)
        has_img = any(tag == "img" and opened <= line <= (closing or opened) for tag, _, line in tags)
        if not has_img:
            add(opened, "error", "picture-no-img", "<picture> has no <img> fallback. Clients that ignore <source> will show nothing.")

    # --- Headings --------------------------------------------------------
    headings: list[tuple[int, int, str]] = []  # (line, level, text)
    for number, line in enumerate(lines, start=1):
        match = re.match(r"^ {0,3}(#{1,6})\s+(.+?)\s*#*\s*$", line)
        if match:
            headings.append((number, len(match.group(1)), match.group(2)))
    html_h1 = [line for tag, _, line in tags if tag == "h1"]
    h1_lines = [line for line, level, _ in headings if level == 1] + html_h1
    for extra in sorted(h1_lines)[1:]:
        add(extra, "error", "multiple-h1", "Second top-level heading. A README has one title. Make this one an h2.")
    hero_image = any(line <= 12 for _, _, line in images)
    if h1_lines and hero_image and min(h1_lines) <= 20:
        add(min(h1_lines), "warning", "title-twice", "The hero image already shows the project name. A title heading next to it repeats it.")

    previous_level = None
    for number, level, title in headings:
        if previous_level and level > previous_level + 1:
            add(number, "warning", "heading-skip", f"Heading jumps from h{previous_level} to h{level}.")
        previous_level = level
        emoji = len(EMOJI.findall(title)) + len(EMOJI_SHORTCODE.findall(title))
        if emoji > 1:
            add(number, "error", "heading-emoji", "More than one emoji in a heading.")
        elif emoji == 1:
            add(number, "warning", "heading-emoji", "Emoji in a heading. The design system keeps headings plain.")
        if title.rstrip().endswith(":"):
            add(number, "warning", "heading-punctuation", "Heading ends with a colon.")
        words = [word.strip("?!.,()") for word in re.sub(r"`[^`]*`", "", EMOJI.sub("", title)).split()]
        offenders = [word for word in words[1:] if word[:1].isupper() and word.lower() in COMMON_WORDS and not word.isupper()]
        # A level-one heading is the project's name, and names keep their capitals.
        if offenders and level > 1:
            add(number, "warning", "heading-case", f'Use sentence case: lowercase "{offenders[0]}".')

    prose = "\n".join(line for line in lines)
    total_emoji = len(EMOJI.findall(prose)) + len(EMOJI_SHORTCODE.findall(prose))
    if total_emoji > 1:
        add(1, "warning", "emoji-count", f"{total_emoji} emoji. The design system allows one, on the star line.")

    # --- Markdown that will not be parsed --------------------------------
    in_block = False
    for number, line in enumerate(lines, start=1):
        stripped = line.strip()
        if not stripped:
            in_block = False
            continue
        if not in_block:
            starter = re.match(r"^ {0,3}</?([a-zA-Z][a-zA-Z0-9]*)(?:[\s/>]|$)", line)
            if starter and starter.group(1).lower() in BLOCK_TAGS:
                in_block = True
            elif re.match(r"^ {0,3}</?[a-zA-Z][^<>]*>\s*$", line):
                in_block = True  # a lone tag on its own line also opens an HTML block
        if in_block and re.search(r"!\[[^\]]*\]\([^)]+\)|(?<!\\)\[[^\]]+\]\([^)]+\)|\*\*[^*\s][^*]*\*\*", line):
            add(number, "error", "markdown-in-html", "Markdown inside an HTML block is shown literally. Put a blank line before it, or write it as HTML.")

    # --- Links and files -------------------------------------------------
    anchors = set()
    seen: dict[str, int] = {}
    for _, _, title in headings:
        slug = slugify(title)
        count = seen.get(slug, 0)
        anchors.add(slug if count == 0 else f"{slug}-{count}")
        seen[slug] = count + 1
    for tag, attrs, _ in tags:
        for key in ("id", "name"):
            if attrs.get(key):
                anchors.add(attrs[key].lower())

    targets: list[tuple[str, int, str]] = []  # (target, line, kind)
    for tag, attrs, line in tags:
        if tag == "a" and attrs.get("href"):
            targets.append((attrs["href"], line, "link"))
        if tag in {"img", "video", "source"} and attrs.get("src"):
            targets.append((attrs["src"], line, "file"))
        if tag in {"img", "source"} and attrs.get("srcset"):
            for item in split_srcset(attrs["srcset"]):
                targets.append((item, line, "file"))
    for match in re.finditer(r"(!?)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)", masked):
        line = masked.count("\n", 0, match.start()) + 1
        targets.append((match.group(2), line, "file" if match.group(1) else "link"))

    base = readme.parent if readme else None
    root = repo_root(base.resolve()) if base else None
    for target, line, kind in targets:
        if target.startswith("#"):
            anchor = urllib.parse.unquote(target[1:]).lower()
            if anchor and anchor not in anchors and not anchor.startswith("user-content-"):
                add(line, "warning", "anchor-missing", f"No heading produces the anchor {target}.")
            continue
        if not is_local(target) or base is None:
            continue
        clean = urllib.parse.unquote(re.split(r"[?#]", target, maxsplit=1)[0])
        if not clean:
            continue
        resolved = (root / clean.lstrip("/")) if clean.startswith("/") else (base / clean)
        resolved = resolved.resolve()
        if root not in (resolved, *resolved.parents):
            continue  # points outside the repository: cannot be checked from here
        if not resolved.exists():
            noun = "Image or media file" if kind == "file" else "Link target"
            add(line, "error", "missing-file", f"{noun} {target} does not exist in the repository.")

    # --- Words -----------------------------------------------------------
    for number, line in enumerate(text.split("\n"), start=1):
        if "<!--" in line and "-->" in line:
            line = re.sub(r"<!--.*?-->", "", line)
        match = PLACEHOLDER_ANYWHERE.search(line)
        if match:
            add(number, "error", "placeholder", f'Placeholder "{match.group(0)}" was left in. Fill it in or remove the line.')
    in_comment = False
    for number, line in enumerate(lines, start=1):
        # Skip HTML comments: notes to maintainers are not rendered.
        if "<!--" in line:
            in_comment = True
        visible = "" if in_comment else line
        if "-->" in line:
            in_comment = False
        match = PLACEHOLDER_PROSE.search(visible)
        if match:
            add(number, "warning", "placeholder", f'"{match.group(0)}" reads as unfinished.')
        match = HYPE.search(visible)
        if match:
            add(number, "warning", "hype", f'"{match.group(0)}" is a claim with no measurement. Say what it does instead.')

    # --- Mobile ----------------------------------------------------------
    for number, line in enumerate(lines, start=1):
        if re.match(r"^\s*\|?\s*:?-{3,}:?\s*(\|\s*:?-{3,}:?\s*)+\|?\s*$", line):
            columns = len([cell for cell in line.strip().strip("|").split("|")])
            if columns > 4:
                add(number, "warning", "table-wide", f"Table has {columns} columns. GitHub scrolls wide tables sideways on a phone.")
    for number, line in code_lines:
        if len(line) > 100:
            add(number, "warning", "code-wide", f"Code line is {len(line)} characters. Break it so it fits without sideways scrolling.")

    findings.sort(key=lambda item: (item.line, item.level, item.rule))
    return findings


def summarize(findings: list[Finding]) -> tuple[int, int]:
    errors = sum(1 for item in findings if item.level == "error")
    return errors, len(findings) - errors


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Lint READMEs for GitHub rendering and design-system rules.")
    parser.add_argument("paths", nargs="+", type=Path, help="README files to check.")
    parser.add_argument("--strict", action="store_true", help="Treat warnings as failures.")
    parser.add_argument("--json", action="store_true", help="Print findings as JSON.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    report = {}
    failed = False
    for path in args.paths:
        try:
            text = path.read_text(encoding="utf-8")
        except OSError as exc:
            print(f"{path}: {exc}", file=sys.stderr)
            return 2
        findings = lint(text, path)
        errors, warnings = summarize(findings)
        if errors or (args.strict and warnings):
            failed = True
        report[str(path)] = findings
        if not args.json:
            for item in findings:
                print(f"{path}:{item.line}: {item.level} [{item.rule}] {item.message}")
            verdict = "clean" if not findings else f"{errors} error(s), {warnings} warning(s)"
            print(f"{path}: {verdict}")
    if args.json:
        json.dump({key: [asdict(item) for item in value] for key, value in report.items()}, sys.stdout, indent=2)
        sys.stdout.write("\n")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
