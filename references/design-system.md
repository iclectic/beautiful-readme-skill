# Design system

One palette per README. One badge row. One hero. The page should look considered on a phone and on a desktop GitHub view, and every color below is checked against WCAG AA.

Machine-readable copy: `scripts/common.py`. After any hex change, run `python3 scripts/common.py --check`. It fails if a text color drops under 4.5:1 on either end of the gradient.

## Palettes

Pick from the project, not from taste alone.

| Palette | Use it for | Leave it when |
| --- | --- | --- |
| Ink | The default. Docs, mixed repos, anything without a strong theme. | The repo is clearly a CLI, a library, or a visual app and one of the others fits. |
| Harbor | CLIs, infrastructure, systems, devops. | The project is a GUI or a data library. |
| Orchard | Libraries, data, science, education. | The project is a hosted app or a CLI. |
| Dusk | Apps, design tools, frontend. | The project is a library or a CLI with no UI. |

Swap only when the user names a vibe ("make it warmer", "this is a security tool"). Do not mix palettes inside one README.

### Ink

Default. Warm paper, near-black ink, terracotta accent.

| Role | Light | Dark | What it is for |
| --- | --- | --- | --- |
| bg0 | `#F7F4EE` | `#12100E` | Gradient start |
| bg1 | `#EBE4D6` | `#1C1916` | Gradient end |
| ink | `#1A1714` | `#F6F1E8` | Project name |
| muted | `#5E584E` | `#C9BFAF` | Tagline |
| accent | `#9A3412` | `#E8A36A` | Rule, small labels |
| accent_soft | `#C45C26` | `#E8A36A` | Non-text mark only |
| motif | `#D9CBB6` | `#3A332B` | Decorative arcs |
| card | `#FBF8F3` | `#221E1A` | Unused by the default hero; available for a document mark |
| line | `#E4D9C8` | `#4A433A` | Hairlines |

`accent_soft` on Ink light is **not** for text. `#C45C26` on `#EBE4D6` is 3.38:1, which passes the 3:1 bar for a graphical mark and fails the 4.5:1 bar for body text. The hero rule uses `accent`, which passes 4.5:1.

### Harbor

| Role | Light | Dark |
| --- | --- | --- |
| bg0 | `#F2F6F6` | `#0C1516` |
| bg1 | `#E3EEEE` | `#152224` |
| ink | `#102124` | `#E7F3F2` |
| muted | `#3E5558` | `#B7CECC` |
| accent | `#0F5E5B` | `#8ED4CF` |
| accent_soft | `#0F5E5B` | `#8ED4CF` |
| motif | `#C5DADA` | `#24383A` |
| card | `#F8FBFB` | `#122022` |
| line | `#D5E4E4` | `#3A5557` |

### Orchard

| Role | Light | Dark |
| --- | --- | --- |
| bg0 | `#F4F6F0` | `#10140E` |
| bg1 | `#E5EBDD` | `#1A2116` |
| ink | `#172016` | `#F1F5EC` |
| muted | `#3E4A38` | `#C5D2BA` |
| accent | `#2F5D28` | `#B5D39A` |
| accent_soft | `#2F5D28` | `#B5D39A` |
| motif | `#CDD6C4` | `#2A3524` |
| card | `#F9FBF6` | `#1A2216` |
| line | `#D7E0CC` | `#46543C` |

### Dusk

| Role | Light | Dark |
| --- | --- | --- |
| bg0 | `#F5F4F8` | `#12101A` |
| bg1 | `#E7E4F0` | `#1C1828` |
| ink | `#1A1722` | `#F4F1F8` |
| muted | `#4A4558` | `#C9C2D8` |
| accent | `#4C3D86` | `#C9B8F2` |
| accent_soft | `#4C3D86` | `#C9B8F2` |
| motif | `#D4D0E2` | `#322C44` |
| card | `#FBFAFD` | `#241F32` |
| line | `#DAD6E6` | `#4A4460` |

## Contrast

Text sits on a gradient, so each text color has to pass on **both** stops. The ratio that matters is the worse one. Decorative arcs (`motif`) are exempt. They do not encode a control or a word.

### Formula

WCAG 2.x relative luminance. For each sRGB channel `c` in 0–255:

```text
s = c / 255
linear = s / 12.92                  if s <= 0.04045
linear = ((s + 0.055) / 1.055) ^ 2.4  otherwise
L = 0.2126 * R + 0.7152 * G + 0.0722 * B
ratio = (lighter + 0.05) / (darker + 0.05)
```

Normal text, including the hero tagline and any label under 18pt, needs **4.5:1**. Large text (18pt / 24px regular, or 14pt / 18.5px bold) and non-text UI marks need **3:1**.

### Worked example

Ink `#1A1714` on the darker paper stop `#EBE4D6`.

| | R | G | B | Linear R | Linear G | Linear B | L |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `#1A1714` | 26 | 23 | 20 | 0.01033 | 0.00857 | 0.00700 | 0.00883 |
| `#EBE4D6` | 235 | 228 | 214 | 0.83077 | 0.77582 | 0.67244 | 0.78004 |

```text
(0.78004 + 0.05) / (0.00883 + 0.05) = 14.11
```

14.11 is above 4.5, so the wordmark is legal on the darker end of the wash. The lighter stop is higher still (16.26).

### Worse stop for every text pair

`bg1` is the worse stop in every row below. `pass` means the role clears its bar (4.5 for text, 3.0 for `accent_soft`).

| Palette | Scheme | Role | Foreground | On | Ratio | Bar |
| --- | --- | --- | --- | ---: | ---: | --- |
| Ink | light | ink | `#1A1714` | `#EBE4D6` | 14.11 | pass |
| Ink | light | muted | `#5E584E` | `#EBE4D6` | 5.57 | pass |
| Ink | light | accent | `#9A3412` | `#EBE4D6` | 5.78 | pass |
| Ink | light | accent_soft | `#C45C26` | `#EBE4D6` | 3.38 | pass (graphic only) |
| Ink | dark | ink | `#F6F1E8` | `#1C1916` | 15.55 | pass |
| Ink | dark | muted | `#C9BFAF` | `#1C1916` | 9.63 | pass |
| Ink | dark | accent | `#E8A36A` | `#1C1916` | 8.23 | pass |
| Harbor | light | ink | `#102124` | `#E3EEEE` | 14.02 | pass |
| Harbor | light | muted | `#3E5558` | `#E3EEEE` | 6.70 | pass |
| Harbor | light | accent | `#0F5E5B` | `#E3EEEE` | 6.40 | pass |
| Harbor | dark | ink | `#E7F3F2` | `#152224` | 14.38 | pass |
| Harbor | dark | muted | `#B7CECC` | `#152224` | 9.89 | pass |
| Harbor | dark | accent | `#8ED4CF` | `#152224` | 9.69 | pass |
| Orchard | light | ink | `#172016` | `#E5EBDD` | 13.76 | pass |
| Orchard | light | muted | `#3E4A38` | `#E5EBDD` | 7.70 | pass |
| Orchard | light | accent | `#2F5D28` | `#E5EBDD` | 6.35 | pass |
| Orchard | dark | ink | `#F1F5EC` | `#1A2116` | 14.93 | pass |
| Orchard | dark | muted | `#C5D2BA` | `#1A2116` | 10.45 | pass |
| Orchard | dark | accent | `#B5D39A` | `#1A2116` | 10.01 | pass |
| Dusk | light | ink | `#1A1722` | `#E7E4F0` | 14.08 | pass |
| Dusk | light | muted | `#4A4558` | `#E7E4F0` | 7.34 | pass |
| Dusk | light | accent | `#4C3D86` | `#E7E4F0` | 7.22 | pass |
| Dusk | dark | ink | `#F4F1F8` | `#1C1828` | 15.52 | pass |
| Dusk | dark | muted | `#C9C2D8` | `#1C1828` | 10.07 | pass |
| Dusk | dark | accent | `#C9B8F2` | `#1C1828` | 9.60 | pass |

Harbor, Orchard, and Dusk set `accent_soft` equal to `accent`, so those graphic ratios match the accent row. `python3 scripts/common.py --report` prints both background stops.

## Badges

One horizontal row. Same color on every badge. `flat-square` only.

- Color is the palette's **light** ink, without the `#`. Ink is `1A1714`, Harbor is `102124`, Orchard is `172016`, Dusk is `1A1722`. Shields paints white text on that fill, which stays readable in GitHub's light and dark themes. Do not use the paper color as a badge fill.
- Build URLs with `scripts/badges.py`. Static facts use `https://img.shields.io/static/v1`. Registry versions use the npm, PyPI, or crates endpoint.
- Group the row on one line, inside the centered header. Separate badges with a single space or a newline inside the same `<p>`. Do not stack them.
- Order: license, version, language, framework, CI, skill. Skip any item you cannot verify.
- Link a badge to the thing it claims. License links to `LICENSE`. Language links to the source directory the script found. CI links to the workflow file.

Never emit:

- A coverage percentage, a grade, or a "passing" test badge that is not wired to a reporter you opened.
- Stars, downloads, commit activity, "awesome", or "made with love".
- A version badge for a package you have not confirmed is published under that exact name. A shields "not found" image is a false claim.
- A GitHub release badge unless a release exists.
- A CI badge when several workflows exist and nobody named which one matters. One status, or none.
- A badge whose color, style, or message you typed by hand in a different shape from the rest of the row.

`clap`, `click`, and `typer` are argument parsers. Do not give them a framework badge. Mention them in the usage section if the manifest depends on them.

## Typography

- The project name appears once, in the hero SVG. Do not add a markdown `#` title under it. GitHub draws a rule under `h1`, and the name would show twice (the repository header already shows it a third time). The image `alt` starts with the project name so the title still exists as text.
- Body sections start at `##`. Sentence case: "Quickstart", not "QuickStart" and not "QUICKSTART".
- One idea per paragraph. Leave a blank line between paragraphs. Do not bold entire sentences.
- At most one emoji in the whole README, and only when it is doing a job. The star line may use ⭐. Headings do not get emoji.
- Prefer a two-column table to a wall of bullets once you have more than four parallel facts (features, flags, endpoints).
- Code spans for commands, flags, filenames, and identifiers. Fenced blocks for anything the reader runs, with a language tag.
- Do not center the whole document. Center the header only. Body text stays left aligned, which is what stays readable on a phone.

## Hero banner

The hero is an SVG committed in the target repo. It is not a screenshot and not a remote render.

- Templates: `assets/banner-template.svg` and `assets/banner-template-dark.svg` next to this skill.
- Generator: `scripts/generate_banner.py`. It fills the template from the palette, the repo name, and a short tagline. Both files, light and dark.
- ViewBox is 960 by 400. A wider banner shrinks the wordmark below a readable size when GitHub scales the image to a phone (about 360px). Do not change the viewBox to "make it more cinematic."
- Contents: palette gradient, a few corner arcs in `motif` (plus one arc in `accent`), a short accent rule, the repo name, the tagline. No logo lockups, no fake screenshots, no icon fonts.
- Tagline aim: under 48 characters so it stays one line and about 14px once the image scales down. The generator wraps to two lines and refuses a third.
- The sentence under the banner, in HTML, can be longer. That sentence is body text, so the phone does not depend on the SVG for every word.
- Font stack: `Inter, 'Segoe UI', Helvetica, Arial, sans-serif`. Do not embed a font. GitHub's image pipeline drops it. Do not add `<style>` or `<script>`.
- Default output paths in a target repo: `assets/readme-banner.svg` and `assets/readme-banner-dark.svg`. If the repo already keeps images in `docs/` or `.github/`, write there instead. Do not overwrite an unrelated `banner.svg` that belongs to the app.
- Reference the pair with the `<picture>` pattern in `references/github-rendering.md`. Alt text is `"{name} — {tagline}"`.

## What tasteful means here

Quiet paper, one accent, a lot of empty space, real words. If a section exists only to look full, delete it. A short README that is true beats a long one that performs.
