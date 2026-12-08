# Design system

One palette per README. One badge row. One hero. The page should look considered on a phone and on a desktop GitHub view, and every text color below is checked against WCAG AA.

Machine-readable copy: `scripts/common.py`. After any hex change, run `python3 scripts/common.py --check`. It fails if a text color drops under 4.5:1 on any surface the hero puts under text: both ends of the gradient, and on dark the center glow.

## Palettes

Pick from the project, not from taste alone.

| Palette | Pattern | Use it for | Leave it when |
| --- | --- | --- | --- |
| Ink | Arcs | The default. Docs, skills, mixed repos, anything without a strong theme. | The repo is clearly a CLI, a library, or a visual app and one of the others fits. |
| Harbor | Grid | CLIs, infrastructure, systems, devops. | The project is a GUI or a data library. |
| Orchard | Contours | Libraries, data, science, education. | The project is a hosted app or a CLI. |
| Dusk | Tiles | Apps, design tools, frontend. | The project is a library or a CLI with no UI. |

`scripts/inspect_repo.py` suggests a palette from the project type. Override it when the README has a reason to.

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
| motif | `#D9CBB6` | `#3A332B` | Corner pattern |
| card | `#FBF8F3` | `#221E1A` | Light hero: the soft highlight in the top left corner |
| line | `#E4D9C8` | `#4A433A` | Hero border |

`accent_soft` on Ink light is **not** for text. `#C45C26` on `#EBE4D6` is 3.38:1, which passes the 3:1 bar for a graphical mark and fails the 4.5:1 bar for body text. The hero rule and the eyebrow label use `accent`, which passes 4.5:1.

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

Text sits on a gradient, so each text color has to pass on **both** stops. The ratio that matters is the worst one. The corner pattern (`motif`) is exempt. It does not encode a control or a word.

The dark hero also has a glow: the accent color at 10% opacity, strongest behind the wordmark. The check blends the accent over each stop at that opacity and tests the text against the result, so the glow cannot push the tagline under the bar. The light hero's highlight is in the top left corner, away from the text, and is lighter than the paper, so it only raises contrast.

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

### Worst surface for every text pair

Each row is the lowest ratio that role reaches anywhere in the hero. On light that is the darker paper stop. On dark it is the lighter stop under the glow. `pass` means the role clears its bar (4.5 for text, 3.0 for `accent_soft`).

| Palette | Scheme | Role | Foreground | On | Ratio | Bar |
| --- | --- | --- | --- | --- | ---: | --- |
| Ink | light | ink | `#1A1714` | `#EBE4D6` (bg1) | 14.11 | pass |
| Ink | light | muted | `#5E584E` | `#EBE4D6` (bg1) | 5.57 | pass |
| Ink | light | accent | `#9A3412` | `#EBE4D6` (bg1) | 5.78 | pass |
| Ink | light | accent_soft | `#C45C26` | `#EBE4D6` (bg1) | 3.38 | pass (graphic only) |
| Ink | dark | ink | `#F6F1E8` | `#30271E` (bg1+glow) | 13.01 | pass |
| Ink | dark | muted | `#C9BFAF` | `#30271E` (bg1+glow) | 8.05 | pass |
| Ink | dark | accent | `#E8A36A` | `#30271E` (bg1+glow) | 6.89 | pass |
| Harbor | light | ink | `#102124` | `#E3EEEE` (bg1) | 14.02 | pass |
| Harbor | light | muted | `#3E5558` | `#E3EEEE` (bg1) | 6.70 | pass |
| Harbor | light | accent | `#0F5E5B` | `#E3EEEE` (bg1) | 6.40 | pass |
| Harbor | dark | ink | `#E7F3F2` | `#213435` (bg1+glow) | 11.51 | pass |
| Harbor | dark | muted | `#B7CECC` | `#213435` (bg1+glow) | 7.91 | pass |
| Harbor | dark | accent | `#8ED4CF` | `#213435` (bg1+glow) | 7.76 | pass |
| Orchard | light | ink | `#172016` | `#E5EBDD` (bg1) | 13.76 | pass |
| Orchard | light | muted | `#3E4A38` | `#E5EBDD` (bg1) | 7.70 | pass |
| Orchard | light | accent | `#2F5D28` | `#E5EBDD` (bg1) | 6.35 | pass |
| Orchard | dark | ink | `#F1F5EC` | `#2A3323` (bg1+glow) | 11.91 | pass |
| Orchard | dark | muted | `#C5D2BA` | `#2A3323` (bg1+glow) | 8.33 | pass |
| Orchard | dark | accent | `#B5D39A` | `#2A3323` (bg1+glow) | 7.99 | pass |
| Dusk | light | ink | `#1A1722` | `#E7E4F0` (bg1) | 14.08 | pass |
| Dusk | light | muted | `#4A4558` | `#E7E4F0` (bg1) | 7.34 | pass |
| Dusk | light | accent | `#4C3D86` | `#E7E4F0` (bg1) | 7.22 | pass |
| Dusk | dark | ink | `#F4F1F8` | `#2D283C` (bg1+glow) | 12.69 | pass |
| Dusk | dark | muted | `#C9C2D8` | `#2D283C` (bg1+glow) | 8.24 | pass |
| Dusk | dark | accent | `#C9B8F2` | `#2D283C` (bg1+glow) | 7.85 | pass |

Harbor, Orchard, and Dusk set `accent_soft` equal to `accent`, so those graphic ratios match the accent row. `python3 scripts/common.py --report` prints every surface.

## Badges

One horizontal row. Same color on every badge. `flat-square` only.

- Color is the palette's **light** ink, without the `#`. Ink is `1A1714`, Harbor is `102124`, Orchard is `172016`, Dusk is `1A1722`. Shields paints white text on that fill, which stays readable in GitHub's light and dark themes. Do not use the paper color as a badge fill.
- One exception: the CI badge keeps the status color shields gives it. Green and red carry the meaning there, and a build badge painted one fixed color cannot show a failing build.
- Build the row with `scripts/badges.py`. Static facts use `https://img.shields.io/static/v1`. Registry versions use the npm, PyPI, or crates endpoint. Go modules get no version badge.
- Keep the row on one line, inside the centered header. Separate badges with a single space or a newline inside the same `<p>`. Do not stack them.
- Order: license, version, language, framework, CI, skill. Skip any item you cannot verify. Six is the ceiling. Three or four fit a phone on one line.
- Link each badge to the thing it claims. License links to `LICENSE`. Language links to the source directory. CI links to the workflow's runs.

### Where each badge comes from

| Badge | Emitted when | Flag |
| --- | --- | --- |
| License | A license file with a recognized text, or a manifest license field | none |
| Language | Source files exist | none |
| Framework | A framework dependency is in the manifest. Argument parsers such as `clap`, `click`, and `typer` do not count. | none |
| Skill | A `SKILL.md` with a `name` is at the root | none |
| Version | `scripts/check_published.py` returned `confirmed`: the registry has that exact name and its repository field points at this repo | `--verify` |
| CI | A GitHub Actions workflow exists and the GitHub remote is known | `--ci` |
| Release | You saw a GitHub release | `--github-release` |

### Never emit

- A coverage percentage, a grade, or a "tests passing" badge that is not wired to a reporter you opened.
- Stars, forks, downloads, commit activity, "awesome", "PRs welcome", or "made with love".
- A version badge when the registry verdict is anything but `confirmed`. `name-taken` means someone else's package has that name, and the badge would show their version.
- A GitHub release badge when no release exists.
- A CI badge when several workflows exist and nobody named which one matters. One status, or none.
- A badge whose color, style, or message you typed by hand in a different shape from the rest of the row.
- A badge from any host other than `img.shields.io`.

`scripts/badges.py` prints each refusal with its reason on stderr. `scripts/lint_readme.py` reports all of the above in a finished README.

## Typography

- The project name appears once, in the hero SVG. Do not add a markdown `#` title under it. GitHub draws a rule under `h1`, and the name would show twice (the repository header already shows it a third time). The image `alt` starts with the project name, so the title still exists as text.
- Body sections start at `##`. Do not skip a level: `###` sits under a `##`.
- Sentence case: "Quick start", not "Quick Start" and not "QUICK START". No trailing colon, period, or question mark.
- At most one emoji in the whole README, and only when it is doing a job. The star line may use ⭐. Headings do not get emoji.
- One idea per paragraph. Do not bold entire sentences.
- Prefer a table to a wall of bullets once you have more than four parallel facts (flags, endpoints, options). Prefer the card grid for features.
- Code spans for commands, flags, filenames, and identifiers. Fenced blocks for anything the reader runs, with a language tag.
- Do not center the whole document. Center the header only. Body text stays left aligned, which is what stays readable on a phone.

Wording has its own reference: `references/voice.md`.

## Hero banner

The hero is an SVG committed in the target repo. It is not a screenshot and not a remote render. No image-generation tool and no external service is involved, so the file is small, diffable, and reproducible.

```bash
python3 scripts/generate_banner.py \
  --name "logsift" \
  --tagline "Keep the log lines that matter." \
  --eyebrow "Rust CLI" \
  --palette harbor \
  --out assets/readme-banner.svg \
  --out-dark assets/readme-banner-dark.svg
```

### Anatomy

From back to front:

| Layer | What it is | Token |
| --- | --- | --- |
| Paper | A diagonal gradient, clipped to a 20 px corner radius | `bg0` to `bg1` |
| Light | Light: a soft highlight in the top left corner. Dark: the accent at 10% opacity behind the wordmark. | `card`, `accent` |
| Pattern | One of four motifs, at the corners and edges, with a single accent detail | `motif`, `accent` |
| Border | A 1.5 px hairline, so the card has an edge on a white page | `line` |
| Kicker | A 56 px accent rule, or the eyebrow label | `accent` |
| Wordmark | The project name, weight 700, 54 to 72 px | `ink` |
| Tagline | One or two lines, weight 400, 30 or 34 px | `muted` |

The text block is centered as a group, so a hero with an eyebrow and a two-line tagline has the same optical center as one with neither.

### Pattern

Each palette has its own motif. Pass `--motif` to override it.

| Motif | Shape | Default for |
| --- | --- | --- |
| `arcs` | Concentric quarter circles | Ink |
| `grid` | A dot grid that fades toward the center, with three crosshairs | Harbor |
| `contours` | Four slow waves along the bottom edge | Orchard |
| `tiles` | Two staircases of rounded squares | Dusk |
| `none` | Paper only | |

The pattern stays at the corners and edges. Nothing is drawn behind the text.

### Eyebrow

`--eyebrow` replaces the accent rule with two or three uppercase words above the name. Use it to say what kind of thing the project is: "Python library", "Rust CLI", "Next.js app", "Agent skill". It must be a fact from the fact sheet. It is not a slogan, a version number, or "Open source".

Leave it off when the tagline already says the type.

### Size

The viewBox is 960 by 400. GitHub's README column is about 850 px on a desktop and about 340 px on a phone, so the hero is drawn close to its desktop size and scales to 0.35 on a phone.

| Element | In the SVG | Desktop | Phone |
| --- | ---: | ---: | ---: |
| Wordmark, 12 characters or fewer | 72 px | 64 px | 25 px |
| Wordmark, 18 characters or fewer | 64 px | 57 px | 23 px |
| Tagline, one line, 44 characters or fewer | 34 px | 30 px | 12 px |
| Tagline, two lines | 30 px | 27 px | 11 px |
| Eyebrow | 15 px | 13 px | 5 px |

The tagline is at the floor of what a phone can read, and the eyebrow is decoration there. That is why the hero carries only the name and a short tagline, and why the full pitch goes in HTML under the image at body size. Do not widen the viewBox to "make it more cinematic". A 1600 px banner halves every number in the phone column.

The generator wraps a long tagline onto two balanced lines and refuses a third. Shorten the tagline; do not shrink the type.

### Rules

- Font stack: `Inter, 'Segoe UI', Helvetica, Arial, sans-serif`. Do not embed a font, and do not add `<style>`, `<script>`, `<foreignObject>`, or an external image to the SVG. GitHub serves README images through a proxy with a strict content policy.
- No logo lockups, no fake screenshots, no icon fonts, no gradients on text.
- Default output paths in a target repo: `assets/readme-banner.svg` and `assets/readme-banner-dark.svg`. If the repo already keeps images in `docs/` or `.github/`, write there. Do not overwrite an unrelated `banner.svg` that belongs to the app.
- Reference the pair with the `<picture>` pattern in `references/github-rendering.md`. Alt text is the name, a colon, and the tagline.
- To restyle, edit the templates in `assets/`. The generator fails when a template token is missing or left over.

### Social card

GitHub shows a repository's social preview image when someone shares the link. The same generator writes one in the same palette, at GitHub's recommended 1280 by 640:

```bash
python3 scripts/generate_banner.py --name "logsift" --tagline "Keep the log lines that matter." \
  --palette harbor --social assets/social-preview.png
```

PNG output needs `rsvg-convert`, Inkscape, or ImageMagick on the path. Without one, write `.svg` and convert it elsewhere. The card has square corners and no border, because the site that shows it crops and frames it.

The file is not picked up from the repo. The owner uploads it under Settings, General, Social preview. Offer the card on a landing-page README, and tell the user about the upload step.

## What tasteful means here

Quiet paper, one accent, a lot of empty space, real words. If a section exists only to look full, delete it. A short README that is true beats a long one that performs.
