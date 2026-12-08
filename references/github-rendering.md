# GitHub rendering

GitHub sanitizes README HTML. A layout that looks right in a local preview can vanish on github.com. Stay inside the set below. When a constraint here conflicts with a visual idea, the constraint wins.

## Allowed

These are the tags and attributes this skill uses. GitHub's sanitizer allows a wider set (`p`, `h2`–`h6`, `pre`, `code`, `strong`, `em`, `ul`, `ol`, `li`, `br`, `hr`, `blockquote`, `thead`, `tbody`, `tr`, `th`, `td`). Prefer markdown for those, and HTML only where markdown cannot do the job (centering, picture, a badge row).

| Need | Use |
| --- | --- |
| Center the header | `<div align="center">` … `</div>` |
| Hero, light and dark | `<picture>`, `<source media="…">`, `<img alt="…" src="…" width="100%">` |
| Badge or other link | `<a href="…">` around an `<img>` |
| Feature grid when cells need more than one line | `<table>`, `<tr>`, `<th>`, `<td>` |
| A long sample or a roadmap | `<details>`, `<summary>` |
| A footnote under the demo | `<sub>` |
| Keyboard keys | `<kbd>` |
| Exponents, if a real formula needs one | `<sup>` |

`width` on `<img>` is allowed. `width="100%"` lets the hero scale down on a phone. Do not set a fixed pixel width that forces horizontal scroll.

## Not allowed

Do not put any of these in a README. GitHub strips them, and a stripped style block leaves unstyled markup that looks broken.

- `<style>`, `<script>`, `<link>`, `<iframe>`, event handlers (`onclick` and the rest)
- `class` attributes. There is no stylesheet to attach them to.
- Inline `style`, including `style="color:…"`, flexbox, grid, and `margin`
- A raw `<svg>` pasted into the markdown. Gradients and `<text>` get stripped. Commit the SVG and reference it with `<img>`.
- `<foreignObject>`, external font files, and images inside the SVG
- Centering with CSS. Use `align="center"`.
- A heading inside the centered `<div>` that depends on markdown parsing. See the blank-line rule.

## The blank-line rule

In CommonMark, a `<div>` HTML block ends at the next blank line, not at `</div>`. GitHub follows that. A blank line inside the header drops the rest of the block out of the div, and the markdown below it is no longer centered.

Keep the header as one uninterrupted HTML block.

## Light and dark hero

Put the dark `<source>` first. The browser uses the first matching source. The `<img>` is the fallback for clients that ignore `<picture>`, including some email and RSS views. Paths are relative to the README's directory.

Working example, as used by this repository:

```html
<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="beautiful-readme — A GitHub README, grounded in the code." src="assets/banner.svg" width="100%">
</picture>
</div>
```

Both SVG files have to be committed. A `srcset` that 404s falls through looking broken in one theme and fine in the other.

Alt text is required on every image, including badges and the demo. Write the claim, not the filename. `alt="banner"` is not alt text. `alt="tinytime — Format durations, and parse them back."` is.

## Badges inside the header

Markdown image syntax is not reliable inside a `<div>` HTML block, because that block is not parsed as markdown. Use HTML for the badge row.

```html
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&message=MIT&color=1A1714&style=flat-square"></a>
  <a href="scripts"><img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&message=Python&color=1A1714&style=flat-square"></a>
</p>
```

`&` in a URL inside HTML must be written as `&amp;`. `scripts/badges.py` does this. If you hand-edit a URL, escape the ampersands or the sanitizer may cut the query string.

Only shields.io URLs the badge script emits, plus a star-history chart when that section is included. Do not hotlink a generated social card from an image API.

## Details

GitHub renders markdown inside `<details>` when a blank line follows `</summary>`. Use that for a before/after sample or a roadmap. Keep the summary on one line.

```html
<details>
<summary>The README this replaces</summary>

# my-project

TODO write the readme

</details>
```

Do not put a second blank-line-sensitive `<div>` inside the details body unless you are ready to keep that div free of blank lines too.

## Tables

A markdown table is enough for two columns of short cells. Use an HTML table when a cell needs a line break or a code span that a markdown table would choke on.

Two columns survive a phone better than four. GitHub does not stack table columns; it scrolls them. A wide flag matrix is harder to read than a short list of the flags that matter.

Do not use `colspan`. Do not rely on `valign` for the design. `width` on a `<th>` is acceptable when a before/after split should be even.

## Headings, links, and code

- One visual title, and it lives in the hero image. The first markdown heading is an `##`.
- Sentence case. GitHub's heading anchors are derived from the visible words, so punctuation-heavy headings produce ugly anchors. Avoid trailing colons and question marks.
- Relative links for files in the repo (`LICENSE`, `SKILL.md`, `examples/tinytime/README.after.md`). They resolve from the file that contains them, not from the repository root.
- Fenced code blocks with a language tag. Keep each command a reader is meant to run on its own line.
- `<kbd>` for a real key chord (`<kbd>Ctrl</kbd> + <kbd>C</kbd>`). Do not wrap ordinary flags in `<kbd>`.

## Images other than the hero

- A screenshot or GIF that already exists in the repo can be an `<img>` with alt text and a `width`.
- If no image exists, omit the demo. Do not commit a stock photo, a fake terminal, or a placeholder into someone else's repository. The placeholder in this skill's own README is a declared empty slot, and it says so in the image.
- Star-history is a third-party image. Include it only for a public `owner/repo` you have confirmed, and only on a landing-page README. Open the URL before committing.

```html
<div align="center">
<a href="https://star-history.com/#OWNER/REPO&Date">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="https://api.star-history.com/svg?repos=OWNER/REPO&type=Date&theme=dark">
  <source media="(prefers-color-scheme: light)" srcset="https://api.star-history.com/svg?repos=OWNER/REPO&type=Date">
  <img alt="Star history for OWNER/REPO" src="https://api.star-history.com/svg?repos=OWNER/REPO&type=Date" width="720">
</picture>
</a>
</div>
```

Replace `OWNER/REPO`. If you do not know them, leave the section out. An empty chart is noise.

## Mobile

The hero's viewBox is the mobile strategy. 960 by 400 means a 360px-wide phone renders the wordmark near 27px and a short tagline near 14px. A 1600-pixel banner would cut that in half.

Under the image, the one-line pitch is HTML, at the body's font size. Do not put a paragraph of explanation inside the SVG.

Avoid:

- ASCII art wider than about 60 columns
- Tables with more than three columns
- Code samples that only work if the reader scrolls sideways. Break a long command, or show the two-line form.
- A badge row so long it wraps into a messy stack. Four badges is plenty. Six is the ceiling.
