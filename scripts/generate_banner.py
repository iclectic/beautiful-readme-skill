#!/usr/bin/env python3
"""Generate a light and dark hero SVG from a palette, a name, and a tagline.

The banners are self-contained files. Commit them and reference them with
<picture>. Do not call an image API and do not inline the SVG in the README.

Examples:

    python3 scripts/generate_banner.py \\
        --name "beautiful-readme" \\
        --tagline "A GitHub README, grounded in the code." \\
        --palette ink \\
        --out assets/banner.svg \\
        --out-dark assets/banner-dark.svg
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import PALETTES, xml_escape  # noqa: E402

# Content width inside the 960-wide viewBox. The corner arcs occupy the edges,
# so the wordmark stays in the middle 860px.
MAX_TEXT_WIDTH = 860
VIEWBOX_HEIGHT = 400

# Width factors are deliberately a bit high so Arial (wider than Inter, and
# what many GitHub viewers fall back to) still fits.
NAME_WIDTH_FACTOR = 0.62
TAG_WIDTH_FACTOR = 0.55


def estimate_width(text: str, font_size: int, factor: float) -> float:
    """Rough advance width. SVG has no layout engine in the stdlib."""
    return len(text) * font_size * factor


def fit_name(name: str) -> int:
    """Pick a wordmark size that fits one line. Short names stay large."""
    if len(name) <= 12:
        size = 72
    elif len(name) <= 20:
        size = 60
    else:
        size = 48
    while size > 32 and estimate_width(name, size, NAME_WIDTH_FACTOR) > MAX_TEXT_WIDTH:
        size -= 2
    if estimate_width(name, size, NAME_WIDTH_FACTOR) > MAX_TEXT_WIDTH:
        raise SystemExit(
            "Name is too long for one hero line. Use the project name, not a sentence."
        )
    return size


def wrap_tagline(tagline: str, size: int) -> list[str]:
    """One line when it fits, otherwise two. Never three: the hero would grow."""
    if estimate_width(tagline, size, TAG_WIDTH_FACTOR) <= MAX_TEXT_WIDTH:
        return [tagline]
    words = tagline.split()
    if len(words) < 2:
        raise SystemExit("Tagline is one long token and does not fit the hero. Shorten it.")
    first: list[str] = []
    for word in words:
        trial = " ".join(first + [word])
        if estimate_width(trial, size, TAG_WIDTH_FACTOR) <= MAX_TEXT_WIDTH:
            first.append(word)
        else:
            break
    if not first:
        raise SystemExit("Tagline does not fit the hero. Shorten it to under 90 characters.")
    rest = words[len(first) :]
    if not rest:
        return [" ".join(first)]
    second = " ".join(rest)
    if estimate_width(second, size, TAG_WIDTH_FACTOR) > MAX_TEXT_WIDTH:
        raise SystemExit(
            "Tagline needs more than two lines. Keep it under about 90 characters."
        )
    return [" ".join(first), second]


def layout(name_size: int, tag_lines: int, tag_size: int) -> dict[str, int]:
    """Vertical positions, tuned so one line and two lines both sit in the frame.

    Baselines, not box tops. The rule sits above the wordmark.
    """
    if tag_lines == 1:
        return {
            "RULE_Y": 118,
            "NAME_Y": 210,
            "TAG_Y": 268,
            # Park the unused second line on top of the first so an empty
            # <text> cannot add a stray gap. The node is empty.
            "TAG2_Y": 268,
            "NAME_SIZE": name_size,
            "TAG_SIZE": tag_size,
        }
    return {
        "RULE_Y": 100,
        "NAME_Y": 190,
        "TAG_Y": 252,
        "TAG2_Y": 292,
        "NAME_SIZE": name_size,
        "TAG_SIZE": tag_size,
    }


def fill_template(template: str, tokens: dict[str, str]) -> str:
    missing = [key for key in tokens if "{{" + key + "}}" not in template]
    # TAGLINE2 may be an empty replacement; the token still has to exist.
    if missing:
        raise SystemExit(
            "Banner template is missing tokens: " + ", ".join(missing)
        )
    rendered = template
    for key, value in tokens.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", rendered)
    if leftover:
        raise SystemExit("Banner template still contains unreplaced tokens: " + ", ".join(leftover))
    return rendered


def build_tokens(name: str, tagline: str, colors: dict[str, str], positions: dict[str, int], tag_lines: list[str]) -> dict[str, str]:
    tokens = {
        "NAME": xml_escape(name),
        "TAGLINE": xml_escape(tag_lines[0]),
        "TAGLINE2": xml_escape(tag_lines[1]) if len(tag_lines) > 1 else "",
        "BG0": colors["bg0"],
        "BG1": colors["bg1"],
        "INK": colors["ink"],
        "MUTED": colors["muted"],
        "ACCENT": colors["accent"],
        "MOTIF": colors["motif"],
    }
    for key, value in positions.items():
        tokens[key] = str(value)
    return tokens


def generate(name: str, tagline: str, palette_name: str, light_template: str, dark_template: str) -> tuple[str, str]:
    if palette_name not in PALETTES:
        known = ", ".join(PALETTES)
        raise SystemExit(f"Unknown palette {palette_name!r}. Choose one of: {known}")
    palette = PALETTES[palette_name]
    name_size = fit_name(name)
    tag_size = 28 if len(tagline) > 42 else 32
    lines = wrap_tagline(tagline, tag_size)
    if len(lines) == 2 and tag_size > 26:
        # Two lines at 32px crowd the frame. Step down and re-wrap.
        tag_size = 26
        lines = wrap_tagline(tagline, tag_size)
    positions = layout(name_size, len(lines), tag_size)
    light = fill_template(
        light_template, build_tokens(name, tagline, palette["light"], positions, lines)
    )
    dark = fill_template(
        dark_template, build_tokens(name, tagline, palette["dark"], positions, lines)
    )
    note = (
        f"<!-- Generated by scripts/generate_banner.py. "
        f"Palette: {palette_name}. Edit the template, then regenerate. -->"
    )
    return _stamp(light, note), _stamp(dark, note)


def _stamp(svg: str, note: str) -> str:
    """Insert a generator note after the XML declaration so the file stays well-formed."""
    lines = svg.splitlines()
    if lines and lines[0].startswith("<?xml"):
        return "\n".join([lines[0], note, *lines[1:]]) + "\n"
    return note + "\n" + svg


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Generate light and dark hero SVGs.")
    parser.add_argument("--name", required=True, help="Project name. One line, not a sentence.")
    parser.add_argument("--tagline", required=True, help="Short true tagline. Aim for under 48 characters.")
    parser.add_argument("--palette", default="ink", choices=sorted(PALETTES), help="Palette name. Default: ink.")
    parser.add_argument("--out", required=True, type=Path, help="Light SVG path to write.")
    parser.add_argument("--out-dark", type=Path, help="Dark SVG path to write.")
    parser.add_argument("--template", type=Path, help="Light template. Defaults to assets/banner-template.svg.")
    parser.add_argument("--template-dark", type=Path, help="Dark template. Defaults to assets/banner-template-dark.svg.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    name = " ".join(args.name.split())
    tagline = " ".join(args.tagline.split())
    if not name:
        raise SystemExit("--name is empty.")
    if not tagline:
        raise SystemExit("--tagline is empty.")
    if len(tagline) > 140:
        raise SystemExit("Tagline is over 140 characters. The hero holds two short lines.")

    skill_assets = Path(__file__).resolve().parent.parent / "assets"
    light_path = args.template or skill_assets / "banner-template.svg"
    dark_path = args.template_dark or skill_assets / "banner-template-dark.svg"
    light_template = light_path.read_text(encoding="utf-8")
    dark_template = dark_path.read_text(encoding="utf-8")

    light_svg, dark_svg = generate(name, tagline, args.palette, light_template, dark_template)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(light_svg, encoding="utf-8")
    print(f"wrote {args.out}")
    if args.out_dark:
        args.out_dark.parent.mkdir(parents=True, exist_ok=True)
        args.out_dark.write_text(dark_svg, encoding="utf-8")
        print(f"wrote {args.out_dark}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
