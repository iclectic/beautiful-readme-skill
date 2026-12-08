#!/usr/bin/env python3
"""Shared data for the beautiful-readme scripts.

Palettes here are the machine-readable copy of references/design-system.md.
If you change a hex, change it in both places, then run:

    python3 scripts/common.py --check
"""

from __future__ import annotations

import sys
from typing import Dict, Mapping

# Directories that must not skew language detection. Matched by name, at any depth.
SKIP_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".next",
    ".nuxt",
    ".output",
    ".turbo",
    ".cache",
    ".parcel-cache",
    ".pytest_cache",
    ".mypy_cache",
    ".ruff_cache",
    ".venv",
    "venv",
    "env",
    "node_modules",
    "bower_components",
    "vendor",
    "dist",
    "build",
    "out",
    "target",
    "coverage",
    "__pycache__",
    "site-packages",
    ".idea",
    ".vscode",
}

# Font stack for hero SVGs. Inter is listed first for machines that have it.
# GitHub renders the SVG in the viewer's browser, which falls through to a
# system sans. Do not embed a font file: GitHub's SVG pipeline strips it.
FONT_STACK = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"

# Text roles that must clear WCAG AA for normal text (4.5:1) on BOTH
# background stops. accent_soft is a thick decorative rule, not text.
TEXT_ROLES = ("ink", "muted", "accent")
GRAPHIC_ROLES = ("accent_soft",)


PALETTES: Dict[str, dict] = {
    "ink": {
        "label": "Ink",
        "vibe": "Default. Documentation, general tools, and any repo without a strong theme.",
        "light": {
            "bg0": "#F7F4EE",
            "bg1": "#EBE4D6",
            "ink": "#1A1714",
            "muted": "#5E584E",
            "accent": "#9A3412",
            "accent_soft": "#C45C26",
            "motif": "#D9CBB6",
            "card": "#FBF8F3",
            "line": "#E4D9C8",
        },
        "dark": {
            "bg0": "#12100E",
            "bg1": "#1C1916",
            "ink": "#F6F1E8",
            "muted": "#C9BFAF",
            "accent": "#E8A36A",
            "accent_soft": "#E8A36A",
            "motif": "#3A332B",
            "card": "#221E1A",
            "line": "#4A433A",
        },
    },
    "harbor": {
        "label": "Harbor",
        "vibe": "CLIs, infrastructure, systems, and devops tools.",
        "light": {
            "bg0": "#F2F6F6",
            "bg1": "#E3EEEE",
            "ink": "#102124",
            "muted": "#3E5558",
            "accent": "#0F5E5B",
            "accent_soft": "#0F5E5B",
            "motif": "#C5DADA",
            "card": "#F8FBFB",
            "line": "#D5E4E4",
        },
        "dark": {
            "bg0": "#0C1516",
            "bg1": "#152224",
            "ink": "#E7F3F2",
            "muted": "#B7CECC",
            "accent": "#8ED4CF",
            "accent_soft": "#8ED4CF",
            "motif": "#24383A",
            "card": "#122022",
            "line": "#3A5557",
        },
    },
    "orchard": {
        "label": "Orchard",
        "vibe": "Libraries, data, science, and education projects.",
        "light": {
            "bg0": "#F4F6F0",
            "bg1": "#E5EBDD",
            "ink": "#172016",
            "muted": "#3E4A38",
            "accent": "#2F5D28",
            "accent_soft": "#2F5D28",
            "motif": "#CDD6C4",
            "card": "#F9FBF6",
            "line": "#D7E0CC",
        },
        "dark": {
            "bg0": "#10140E",
            "bg1": "#1A2116",
            "ink": "#F1F5EC",
            "muted": "#C5D2BA",
            "accent": "#B5D39A",
            "accent_soft": "#B5D39A",
            "motif": "#2A3524",
            "card": "#1A2216",
            "line": "#46543C",
        },
    },
    "dusk": {
        "label": "Dusk",
        "vibe": "Apps, design tools, and frontend projects.",
        "light": {
            "bg0": "#F5F4F8",
            "bg1": "#E7E4F0",
            "ink": "#1A1722",
            "muted": "#4A4558",
            "accent": "#4C3D86",
            "accent_soft": "#4C3D86",
            "motif": "#D4D0E2",
            "card": "#FBFAFD",
            "line": "#DAD6E6",
        },
        "dark": {
            "bg0": "#12101A",
            "bg1": "#1C1828",
            "ink": "#F4F1F8",
            "muted": "#C9C2D8",
            "accent": "#C9B8F2",
            "accent_soft": "#C9B8F2",
            "motif": "#322C44",
            "card": "#241F32",
            "line": "#4A4460",
        },
    },
}


def lin_channel(channel: int) -> float:
    """sRGB channel (0-255) to WCAG relative-luminance linear value."""
    c = channel / 255.0
    if c <= 0.04045:
        return c / 12.92
    return ((c + 0.055) / 1.055) ** 2.4


def relative_luminance(hex_color: str) -> float:
    """WCAG 2.x relative luminance for a #RRGGBB color."""
    hex_color = normalize_hex(hex_color)
    red = int(hex_color[1:3], 16)
    green = int(hex_color[3:5], 16)
    blue = int(hex_color[5:7], 16)
    return (
        0.2126 * lin_channel(red)
        + 0.7152 * lin_channel(green)
        + 0.0722 * lin_channel(blue)
    )


def contrast_ratio(foreground: str, background: str) -> float:
    """WCAG contrast ratio. 4.5 is AA for normal text, 3.0 for large text and UI graphics."""
    lighter = max(relative_luminance(foreground), relative_luminance(background))
    darker = min(relative_luminance(foreground), relative_luminance(background))
    return (lighter + 0.05) / (darker + 0.05)


def normalize_hex(value: str) -> str:
    """Return #RRGGBB uppercase-stable lowercase form. Rejects shorthand and alpha."""
    raw = value.strip()
    if raw.startswith("#"):
        raw = raw[1:]
    if len(raw) != 6 or any(c not in "0123456789abcdefABCDEF" for c in raw):
        raise ValueError(f"Expected #RRGGBB, got {value!r}")
    return "#" + raw.upper()


def badge_color(palette_name: str) -> str:
    """Hex without '#' for shields.io. Uses the light-scheme ink so the label is white.

    A dark badge stays readable on GitHub's light and dark themes. Pale badge
    fills make shields pick black text that fails on some backgrounds, so the
    badge color is always the ink, never the paper.
    """
    palette = PALETTES[palette_name]
    return palette["light"]["ink"].lstrip("#")


def xml_escape(text: str) -> str:
    """Escape text for an SVG/XML text node."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
    )


def check_palettes() -> list[str]:
    """Return human-readable failures. Empty list means every required pair passes."""
    failures = []
    required_keys = {
        "bg0",
        "bg1",
        "ink",
        "muted",
        "accent",
        "accent_soft",
        "motif",
        "card",
        "line",
    }
    for name, palette in PALETTES.items():
        for scheme in ("light", "dark"):
            colors = palette[scheme]
            missing = required_keys - set(colors)
            if missing:
                failures.append(f"{name} {scheme} missing {sorted(missing)}")
                continue
            backgrounds = (colors["bg0"], colors["bg1"])
            for role in TEXT_ROLES:
                for background in backgrounds:
                    ratio = contrast_ratio(colors[role], background)
                    if ratio < 4.5:
                        failures.append(
                            f"{name} {scheme} {role} {colors[role]} on {background} "
                            f"is {ratio:.2f}, below AA 4.5"
                        )
            for role in GRAPHIC_ROLES:
                for background in backgrounds:
                    ratio = contrast_ratio(colors[role], background)
                    if ratio < 3.0:
                        failures.append(
                            f"{name} {scheme} {role} {colors[role]} on {background} "
                            f"is {ratio:.2f}, below graphical AA 3.0"
                        )
    return failures


def contrast_report() -> str:
    """Markdown table of every text pair, for the design-system doc."""
    lines = [
        "| Palette | Scheme | Role | Foreground | Background | Ratio | AA |",
        "| --- | --- | --- | --- | --- | ---: | --- |",
    ]
    for name, palette in PALETTES.items():
        for scheme in ("light", "dark"):
            colors = palette[scheme]
            # The worse stop for dark-on-light text is the darker background.
            # Report both stops so a gradient cannot hide a failing pair.
            for role in TEXT_ROLES + GRAPHIC_ROLES:
                for key in ("bg0", "bg1"):
                    ratio = contrast_ratio(colors[role], colors[key])
                    need = 4.5 if role in TEXT_ROLES else 3.0
                    mark = "pass" if ratio >= need else "FAIL"
                    lines.append(
                        f"| {name} | {scheme} | {role} | `{colors[role]}` | "
                        f"`{colors[key]}` | {ratio:.2f} | {mark} |"
                    )
    return "\n".join(lines)


def main(argv: list[str]) -> int:
    if "--check" in argv:
        failures = check_palettes()
        if failures:
            print("\n".join(failures), file=sys.stderr)
            return 1
        print(f"{len(PALETTES)} palettes pass WCAG AA text contrast on both background stops.")
        return 0
    if "--report" in argv:
        print(contrast_report())
        return 0
    print(
        "Usage: python3 scripts/common.py --check | --report",
        file=sys.stderr,
    )
    return 2


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
