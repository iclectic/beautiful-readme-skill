#!/usr/bin/env python3
"""Generate the hero SVGs (light and dark) and an optional social card.

Every output is a self-contained file drawn from a palette, a project name,
and a tagline. Commit the heroes and reference them with <picture>. Nothing
here calls an image API or needs a package outside the standard library.

    python3 scripts/generate_banner.py \\
        --name "beautiful-readme" \\
        --tagline "A GitHub README, grounded in the code." \\
        --eyebrow "Agent skill" \\
        --palette ink \\
        --out assets/banner.svg \\
        --out-dark assets/banner-dark.svg \\
        --social assets/social-preview.svg

--motif picks the corner pattern (arcs, grid, contours, tiles, none). It
defaults to the palette's own pattern.

--social writes a 1280x640 card for GitHub's "Social preview" setting.
GitHub wants a PNG there. Give --social a .png path and the script converts
it with rsvg-convert, Inkscape, or ImageMagick if one is installed.
"""

from __future__ import annotations

import argparse
import re
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import FONT_STACK, MOTIFS, PALETTES, xml_escape  # noqa: E402

# Width factors run a little high on purpose. Arial is wider than Inter, and
# Arial is what many GitHub viewers fall back to.
NAME_WIDTH_FACTOR = 0.62
TAG_WIDTH_FACTOR = 0.55


@dataclass(frozen=True)
class Canvas:
    """A drawing surface. `scale` multiplies every type size and motif size."""

    width: int
    height: int
    scale: float
    margin: int  # clear space on each side of the text block
    radius: int
    border: float

    @property
    def text_width(self) -> int:
        return self.width - 2 * self.margin


# 960 wide means a 360px phone shows the wordmark at about 24px and the
# tagline at 11 to 13px. Do not widen the hero to make it "cinematic".
HERO = Canvas(width=960, height=400, scale=1.0, margin=50, radius=20, border=1.5)

# GitHub's recommended social preview size. Link previews crop the edges,
# so the card is full bleed (no radius, no border) with a wide margin.
SOCIAL = Canvas(width=1280, height=640, scale=1.4, margin=100, radius=0, border=0)


def estimate_width(text: str, font_size: float, factor: float) -> float:
    """Rough advance width. The standard library has no text layout engine."""
    return len(text) * font_size * factor


def fit_name(name: str, canvas: Canvas) -> int:
    """Pick a wordmark size that fits one line. Short names stay large."""
    if len(name) <= 12:
        base = 72
    elif len(name) <= 18:
        base = 64
    else:
        base = 54
    size = round(base * canvas.scale)
    floor = round(34 * canvas.scale)
    while size > floor and estimate_width(name, size, NAME_WIDTH_FACTOR) > canvas.text_width:
        size -= 2
    if estimate_width(name, size, NAME_WIDTH_FACTOR) > canvas.text_width:
        raise SystemExit(
            "Name is too long for one hero line. Use the project name, not a sentence."
        )
    return size


def wrap_tagline(tagline: str, size: float, canvas: Canvas) -> list[str]:
    """One line when it fits, otherwise two balanced lines. Never three."""
    if estimate_width(tagline, size, TAG_WIDTH_FACTOR) <= canvas.text_width:
        return [tagline]
    words = tagline.split()
    if len(words) < 2:
        raise SystemExit("Tagline is one long token and does not fit the hero. Shorten it.")
    # Try every break point and keep the most even split that fits.
    best: tuple[float, list[str]] | None = None
    for index in range(1, len(words)):
        first = " ".join(words[:index])
        second = " ".join(words[index:])
        widths = [estimate_width(line, size, TAG_WIDTH_FACTOR) for line in (first, second)]
        if max(widths) > canvas.text_width:
            continue
        # A slightly longer first line reads better than a longer second one.
        score = abs(widths[0] - widths[1]) + (12 if widths[1] > widths[0] else 0)
        if best is None or score < best[0]:
            best = (score, [first, second])
    if best is None:
        raise SystemExit(
            "Tagline needs more than two lines. Keep it under about 90 characters."
        )
    return best[1]


def tagline_size(tagline: str, canvas: Canvas) -> int:
    """34 for a short tagline, 30 otherwise. Never smaller, so a phone can read it."""
    base = 34 if len(tagline) <= 44 else 30
    return round(base * canvas.scale)


def layout(canvas: Canvas, name_size: int, tag_size: int, tag_lines: int, has_eyebrow: bool) -> dict[str, int]:
    """Center the kicker, wordmark, and tagline as one block. Values are baselines."""
    s = canvas.scale
    kicker_h = (13 if has_eyebrow else 4) * s
    gap_kicker = 34 * s
    cap = 0.73 * name_size
    gap_tag = 32 * s + 0.72 * tag_size
    line_step = 1.42 * tag_size
    block = kicker_h + gap_kicker + cap + gap_tag + (tag_lines - 1) * line_step + 0.22 * tag_size
    top = (canvas.height - block) / 2
    name_y = top + kicker_h + gap_kicker + cap
    tag_y = name_y + gap_tag
    return {
        "KICKER_Y": round(top + kicker_h) if has_eyebrow else round(top),
        "NAME_Y": round(name_y),
        "TAG_Y": round(tag_y),
        # With one line, the empty second <text> is parked on the first.
        "TAG2_Y": round(tag_y + line_step) if tag_lines > 1 else round(tag_y),
    }


def kicker_layer(canvas: Canvas, colors: dict[str, str], y: int, eyebrow: str | None) -> str:
    """A short accent rule, or a letterspaced eyebrow label when one is given."""
    s = canvas.scale
    cx = canvas.width / 2
    if not eyebrow:
        width = 56 * s
        return (
            f'  <rect x="{cx - width / 2:g}" y="{y}" width="{width:g}" height="{4 * s:g}" '
            f'rx="{2 * s:g}" fill="{colors["accent"]}"/>'
        )
    size = 15 * s
    track = 3.2 * s
    # Letter spacing adds a trailing gap. Shift by half of it to stay centered.
    return (
        f'  <text x="{cx + track / 2:g}" y="{y}" text-anchor="middle" fill="{colors["accent"]}" '
        f'font-family="{FONT_STACK}" font-size="{size:g}" font-weight="600" '
        f'letter-spacing="{track:g}">{xml_escape(eyebrow.upper())}</text>'
    )


# --- Corner patterns ---------------------------------------------------------
# Each returns (defs, layer). They stay in the corners and along the bottom
# edge so they never sit under the wordmark, and they use the palette's
# low-contrast "motif" color with a single accent detail.


def motif_arcs(canvas: Canvas, colors: dict[str, str], scheme: str) -> tuple[str, str]:
    s, w, h = canvas.scale, canvas.width, canvas.height
    accent_opacity = 0.45 if scheme == "light" else 0.55
    top = (w + 20 * s, -20 * s)
    bottom = (-20 * s, h + 20 * s)
    lines = [f'    <g fill="none" stroke="{colors["motif"]}" stroke-width="{1.5 * s:g}">']
    for radius in (170, 250, 330):
        lines.append(f'      <circle cx="{top[0]:g}" cy="{top[1]:g}" r="{radius * s:g}"/>')
    for radius in (110, 180):
        lines.append(f'      <circle cx="{bottom[0]:g}" cy="{bottom[1]:g}" r="{radius * s:g}"/>')
    lines.append("    </g>")
    lines.append(
        f'    <circle cx="{top[0]:g}" cy="{top[1]:g}" r="{210 * s:g}" fill="none" '
        f'stroke="{colors["accent"]}" stroke-opacity="{accent_opacity}" stroke-width="{1.5 * s:g}"/>'
    )
    return "", "\n".join(lines)


def motif_grid(canvas: Canvas, colors: dict[str, str], scheme: str) -> tuple[str, str]:
    """A dot lattice that fades out from two opposite corners."""
    s, w, h = canvas.scale, canvas.width, canvas.height
    step = 24 * s
    defs = "\n".join(
        [
            f'    <pattern id="dots" width="{step:g}" height="{step:g}" patternUnits="userSpaceOnUse">',
            # The muted text color at low opacity reads as a dot. The paler
            # "motif" color disappears at this size.
            f'      <circle cx="{step / 2:g}" cy="{step / 2:g}" r="{2 * s:g}" fill="{colors["muted"]}" fill-opacity="0.42"/>',
            "    </pattern>",
            f'    <radialGradient id="fade-a" gradientUnits="userSpaceOnUse" cx="{w}" cy="0" r="{0.56 * w:g}">',
            '      <stop offset="0" stop-color="#fff"/>',
            '      <stop offset="1" stop-color="#000"/>',
            "    </radialGradient>",
            f'    <radialGradient id="fade-b" gradientUnits="userSpaceOnUse" cx="0" cy="{h}" r="{0.38 * w:g}">',
            '      <stop offset="0" stop-color="#fff"/>',
            '      <stop offset="1" stop-color="#000"/>',
            "    </radialGradient>",
            f'    <mask id="mask-a" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">',
            f'      <rect width="{w}" height="{h}" fill="url(#fade-a)"/>',
            "    </mask>",
            f'    <mask id="mask-b" maskUnits="userSpaceOnUse" x="0" y="0" width="{w}" height="{h}">',
            f'      <rect width="{w}" height="{h}" fill="url(#fade-b)"/>',
            "    </mask>",
        ]
    )
    layer = [
        f'    <rect width="{w}" height="{h}" fill="url(#dots)" mask="url(#mask-a)"/>',
        f'    <rect width="{w}" height="{h}" fill="url(#dots)" mask="url(#mask-b)"/>',
    ]
    # Three accent crosshairs on lattice points near the top right corner.
    arm = 5 * s
    for column, row in ((3, 2), (6, 1), (4, 4)):
        x = w - column * step + step / 2 - step
        y = row * step + step / 2
        layer.append(
            f'    <path d="M{x - arm:g} {y:g}H{x + arm:g}M{x:g} {y - arm:g}V{y + arm:g}" '
            f'stroke="{colors["accent"]}" stroke-width="{1.5 * s:g}" stroke-linecap="round" fill="none"/>'
        )
    return defs, "\n".join(layer)


def motif_contours(canvas: Canvas, colors: dict[str, str], scheme: str) -> tuple[str, str]:
    """Four slow waves along the bottom edge. One of them carries the accent."""
    s, w, h = canvas.scale, canvas.width, canvas.height
    lines = []
    for index in range(4):
        y = h - (18 + index * 17) * s
        amp = (26 + index * 9) * s
        shift = index * 34 * s
        d = (
            f"M{-20 * s:g} {y:g} "
            f"C{w * 0.18 + shift:g} {y - amp:g} {w * 0.32 + shift:g} {y + amp:g} {w * 0.5:g} {y:g} "
            f"S{w * 0.82 - shift:g} {y - amp:g} {w + 20 * s:g} {y:g}"
        )
        if index == 2:
            stroke = f'stroke="{colors["accent"]}" stroke-opacity="0.55"'
        else:
            stroke = f'stroke="{colors["motif"]}" stroke-opacity="{1 - index * 0.14:.2f}"'
        lines.append(f'    <path d="{d}" fill="none" {stroke} stroke-width="{1.5 * s:g}"/>')
    return "", "\n".join(lines)


def motif_tiles(canvas: Canvas, colors: dict[str, str], scheme: str) -> tuple[str, str]:
    """Two staircases of rounded tiles in opposite corners."""
    s, w, h = canvas.scale, canvas.width, canvas.height
    tile = 36 * s
    gap = 10 * s
    edge = 28 * s
    pitch = tile + gap
    fills = (0.55, 0.0, 0.25)
    lines = []

    def tile_rect(x: float, y: float, order: int, accent: bool) -> str:
        if accent:
            return (
                f'    <rect x="{x:g}" y="{y:g}" width="{tile:g}" height="{tile:g}" rx="{9 * s:g}" '
                f'fill="none" stroke="{colors["accent"]}" stroke-opacity="0.7" stroke-width="{1.5 * s:g}"/>'
            )
        opacity = fills[order % len(fills)]
        return (
            f'    <rect x="{x:g}" y="{y:g}" width="{tile:g}" height="{tile:g}" rx="{9 * s:g}" '
            f'fill="{colors["motif"]}" fill-opacity="{opacity}" stroke="{colors["motif"]}" stroke-width="{1.5 * s:g}"/>'
        )

    order = 0
    for row, count in enumerate((3, 2, 1)):
        for column in range(count):
            x = w - edge - tile - column * pitch
            y = edge + row * pitch
            lines.append(tile_rect(x, y, order, accent=(row == 1 and column == 1)))
            order += 1
    for row, count in enumerate((2, 1)):
        for column in range(count):
            x = edge + column * pitch
            y = h - edge - tile - row * pitch
            lines.append(tile_rect(x, y, order, accent=False))
            order += 1
    return "", "\n".join(lines)


def motif_none(canvas: Canvas, colors: dict[str, str], scheme: str) -> tuple[str, str]:
    return "", ""


MOTIF_BUILDERS = {
    "arcs": motif_arcs,
    "grid": motif_grid,
    "contours": motif_contours,
    "tiles": motif_tiles,
    "none": motif_none,
}


def fill_template(template: str, tokens: dict[str, str]) -> str:
    missing = [key for key in tokens if "{{" + key + "}}" not in template]
    if missing:
        raise SystemExit("Banner template is missing tokens: " + ", ".join(missing))
    rendered = template
    for key, value in tokens.items():
        rendered = rendered.replace("{{" + key + "}}", value)
    leftover = re.findall(r"\{\{[A-Z0-9_]+\}\}", rendered)
    if leftover:
        raise SystemExit("Banner template still contains unreplaced tokens: " + ", ".join(leftover))
    # The template's header comment explains the template, not the output.
    rendered = re.sub(r"<!--.*?-->\s*", "", rendered, count=1, flags=re.DOTALL)
    # An empty pattern or kicker leaves a blank line behind. Drop those.
    return "\n".join(line for line in rendered.splitlines() if line.strip()) + "\n"


def render(
    template: str,
    canvas: Canvas,
    name: str,
    tagline: str,
    palette_name: str,
    scheme: str,
    motif: str | None = None,
    eyebrow: str | None = None,
) -> str:
    """Fill one template for one canvas and one color scheme."""
    if palette_name not in PALETTES:
        raise SystemExit(f"Unknown palette {palette_name!r}. Choose one of: {', '.join(PALETTES)}")
    palette = PALETTES[palette_name]
    colors = palette[scheme]
    motif = motif or palette["pattern"]
    if motif not in MOTIF_BUILDERS:
        raise SystemExit(f"Unknown motif {motif!r}. Choose one of: {', '.join(MOTIFS)}")

    name_size = fit_name(name, canvas)
    tag_size = tagline_size(tagline, canvas)
    lines = wrap_tagline(tagline, tag_size, canvas)
    positions = layout(canvas, name_size, tag_size, len(lines), bool(eyebrow))
    motif_defs, motif_layer = MOTIF_BUILDERS[motif](canvas, colors, scheme)

    tokens = {
        "W": str(canvas.width),
        "H": str(canvas.height),
        "W_IN": f"{canvas.width - 1.5:g}",
        "H_IN": f"{canvas.height - 1.5:g}",
        "CX": f"{canvas.width / 2:g}",
        "RADIUS": str(canvas.radius),
        "BORDER": f"{canvas.border:g}",
        "NAME": xml_escape(name),
        "DESC": xml_escape(tagline),
        "TAGLINE": xml_escape(lines[0]),
        "TAGLINE2": xml_escape(lines[1]) if len(lines) > 1 else "",
        "BG0": colors["bg0"],
        "BG1": colors["bg1"],
        "INK": colors["ink"],
        "MUTED": colors["muted"],
        "LINE": colors["line"],
        "NAME_SIZE": str(name_size),
        # Large bold type reads better slightly tightened.
        "NAME_TRACK": f"{-0.012 * name_size:.2f}",
        "TAG_SIZE": str(tag_size),
        "NAME_Y": str(positions["NAME_Y"]),
        "TAG_Y": str(positions["TAG_Y"]),
        "TAG2_Y": str(positions["TAG2_Y"]),
        "MOTIF_DEFS": motif_defs,
        "MOTIF": motif_layer,
        "KICKER": kicker_layer(canvas, colors, positions["KICKER_Y"], eyebrow),
    }
    # The light template uses CARD for its sheen and the dark one uses ACCENT
    # for its glow. Offer both and require only what the template mentions.
    for key, value in (("CARD", colors["card"]), ("ACCENT", colors["accent"])):
        if "{{" + key + "}}" in template:
            tokens[key] = value
    svg = fill_template(template, tokens)
    note = (
        "<!-- Generated by scripts/generate_banner.py. "
        f"Palette: {palette_name}. Motif: {motif}. Edit the template, then regenerate. -->"
    )
    return _stamp(svg, note)


def _stamp(svg: str, note: str) -> str:
    """Put the generator note after the XML declaration so the file stays well formed."""
    lines = svg.splitlines()
    if lines and lines[0].startswith("<?xml"):
        return "\n".join([lines[0], note, *lines[1:]]) + "\n"
    return note + "\n" + svg


def generate(
    name: str,
    tagline: str,
    palette_name: str,
    light_template: str,
    dark_template: str,
    motif: str | None = None,
    eyebrow: str | None = None,
) -> tuple[str, str]:
    """Return (light_svg, dark_svg) for the README hero."""
    light = render(light_template, HERO, name, tagline, palette_name, "light", motif, eyebrow)
    dark = render(dark_template, HERO, name, tagline, palette_name, "dark", motif, eyebrow)
    return light, dark


def write_png(svg: str, destination: Path, width: int) -> None:
    """Rasterize with whatever converter is installed. Fails with instructions if none is."""
    with tempfile.NamedTemporaryFile("w", suffix=".svg", delete=False, encoding="utf-8") as handle:
        handle.write(svg)
        source = Path(handle.name)
    try:
        if shutil.which("rsvg-convert"):
            command = ["rsvg-convert", "-w", str(width), str(source), "-o", str(destination)]
        elif shutil.which("inkscape"):
            command = ["inkscape", str(source), f"--export-width={width}", f"--export-filename={destination}"]
        elif shutil.which("magick"):
            command = ["magick", "-background", "none", "-density", "192", str(source), "-resize", f"{width}x", str(destination)]
        else:
            raise SystemExit(
                "No SVG converter found (rsvg-convert, inkscape, or magick). "
                "Write the card as .svg instead and export it to PNG from a browser or a design tool."
            )
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode != 0:
            raise SystemExit(f"{command[0]} failed: {result.stderr.strip()}")
    finally:
        source.unlink(missing_ok=True)


def parse_args(argv: list[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Generate light and dark hero SVGs, and an optional social card."
    )
    parser.add_argument("--name", required=True, help="Project name. One line, not a sentence.")
    parser.add_argument("--tagline", required=True, help="Short true tagline. Aim for 44 characters or fewer.")
    parser.add_argument("--palette", default="ink", choices=sorted(PALETTES), help="Palette name. Default: ink.")
    parser.add_argument("--motif", choices=MOTIFS, help="Corner pattern. Defaults to the palette's own.")
    parser.add_argument("--eyebrow", help='Two or three factual words above the name, such as "Python library".')
    parser.add_argument("--out", type=Path, help="Light hero SVG to write.")
    parser.add_argument("--out-dark", type=Path, help="Dark hero SVG to write.")
    parser.add_argument("--social", type=Path, help="1280x640 social card to write (.svg or .png).")
    parser.add_argument("--social-scheme", choices=("light", "dark"), default="light", help="Color scheme of the social card.")
    parser.add_argument("--template", type=Path, help="Light template. Defaults to assets/banner-template.svg.")
    parser.add_argument("--template-dark", type=Path, help="Dark template. Defaults to assets/banner-template-dark.svg.")
    return parser.parse_args(argv)


def main(argv: list[str]) -> int:
    args = parse_args(argv)
    name = " ".join(args.name.split())
    tagline = " ".join(args.tagline.split())
    eyebrow = " ".join(args.eyebrow.split()) if args.eyebrow else None
    if not name:
        raise SystemExit("--name is empty.")
    if not tagline:
        raise SystemExit("--tagline is empty.")
    if len(tagline) > 140:
        raise SystemExit("Tagline is over 140 characters. The hero holds two short lines.")
    if eyebrow and len(eyebrow) > 32:
        raise SystemExit("Eyebrow is over 32 characters. Use two or three words.")
    if not (args.out or args.social):
        raise SystemExit("Nothing to write. Pass --out, --social, or both.")
    if args.out_dark and not args.out:
        raise SystemExit("--out-dark needs --out. The README references both files.")

    skill_assets = Path(__file__).resolve().parent.parent / "assets"
    light_template = (args.template or skill_assets / "banner-template.svg").read_text(encoding="utf-8")
    dark_template = (args.template_dark or skill_assets / "banner-template-dark.svg").read_text(encoding="utf-8")

    if args.out:
        light_svg, dark_svg = generate(
            name, tagline, args.palette, light_template, dark_template, args.motif, eyebrow
        )
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(light_svg, encoding="utf-8")
        print(f"wrote {args.out}")
        if args.out_dark:
            args.out_dark.parent.mkdir(parents=True, exist_ok=True)
            args.out_dark.write_text(dark_svg, encoding="utf-8")
            print(f"wrote {args.out_dark}")

    if args.social:
        template = light_template if args.social_scheme == "light" else dark_template
        card = render(
            template, SOCIAL, name, tagline, args.palette, args.social_scheme, args.motif, eyebrow
        )
        args.social.parent.mkdir(parents=True, exist_ok=True)
        if args.social.suffix.lower() == ".png":
            write_png(card, args.social, SOCIAL.width)
        else:
            args.social.write_text(card, encoding="utf-8")
        print(f"wrote {args.social}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
