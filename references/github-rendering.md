# GitHub rendering

GitHub sanitizes README HTML. A layout that looks right in a local preview can lose its styling on github.com. Stay inside the set below. When a rule here conflicts with a visual idea, the rule wins.

Every statement in this file was checked by posting markup to GitHub's markdown API (`POST /markdown`, mode `gfm`) and reading what came back. `scripts/preview.py` runs the same check on any README, and `scripts/lint_readme.py` applies these rules offline.

## What GitHub keeps

| Need | Use |
| --- | --- |
| Center the header | `<div align="center">` |
| Hero, light and dark | `<picture>`, `<source media="…" srcset="…">`, `<img alt="…" src="…" width="100%">` |
| Badge or other link | `<a href="…">` around an `<img>` |
| Card grid, before and after | `<table>`, `<tr>`, `<th>`, `<td>` with `width`, `valign`, `align` |
| A long sample, a roadmap, an FAQ | `<details>`, `<summary>` |
| A caption under an image | `<sub>` |
| Keyboard keys | `<kbd>` |
| Line break inside a cell or a paragraph | `<br>` |

Attributes that survive: `align`, `width`, `height`, `valign`, `colspan`, `rowspan`, `title`, `alt`, `href`, `src`, `srcset`, `media`, `open` on `<details>`.

GitHub also keeps `<sup>`, `<samp>`, `<mark>`, `<ins>`, `<del>`, `<dl>`, and `<video>`. This skill has no use for them in a default README.

## What GitHub changes

| You write | GitHub does |
| --- | --- |
| `style="…"`, `class="…"`, `target`, `bgcolor`, `border`, `onclick` and other handlers | Removes the attribute and keeps the tag |
| `<style>`, `<script>`, `<iframe>` | Prints the tag as visible text |
| `<link>`, an inline `<svg>`, `<form>`, `<input>`, `<button>`, `<object>`, `<embed>`, `<canvas>` | Removes the element |
| `<font>`, `<center>`, `<small>`, `<big>`, `<u>`, `<abbr>` | Removes the tag and keeps the text |
| `<img src="data:…">` | Removes the image |
| `id="x"` | Renames it to `user-content-x`. Links to `#x` still work. |
| An `<img>` with no link around it | Wraps it in a link to the image file |

So: no inline `style`, no `class`, no `<style>` block. Center with `align="center"`. Size with `width`. Commit SVG files and reference them with `<img>`. Do not paste SVG markup into the README.

## Markdown inside HTML

This is the rule people get wrong, and an earlier version of this file got it wrong too.

A line that follows an HTML tag with no blank line between them is HTML. Markdown on that line is printed as typed, asterisks and all. A blank line switches back to markdown, and the content stays inside the element.

```html
<div align="center">
**not bold** and ![not an image](a.svg)
</div>
```

```html
<div align="center">

**Bold**, centered, and parsed as markdown.

</div>
```

So a blank line inside the centered `<div>` does not break centering. It is what allows markdown there.

Two ways to write the header, both correct:

1. All HTML: `<picture>`, `<p>`, `<a>`, `<img>`, `<b>`. No markdown syntax anywhere inside the div. This is the default, because nothing in it depends on blank lines.
2. Markdown between blank lines. Use it when the header needs a markdown link or a code span.

Do not indent markdown four spaces inside an HTML block. After the blank line it becomes a code block.

The same rule applies to `<td>` and `<details>`. Put a blank line after the opening tag and before the closing tag when the content is markdown.

## Light and dark hero

Put the dark `<source>` first. The browser takes the first source that matches. The `<img>` is the fallback for clients that ignore `<picture>`. Paths are relative to the README's directory.

Working example, as used by this repository:

```html
<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="beautiful-readme: Write READMEs that are designed and true." src="assets/banner.svg" width="100%">
</picture>
</div>
```

Both files have to be committed. A `srcset` that returns 404 looks fine in one theme and broken in the other.

The older form, two images with `#gh-dark-mode-only` and `#gh-light-mode-only` on the URLs, still works on github.com. Prefer `<picture>`. It also works on other sites that render the README, and it loads one image, not two.

## Alt text

Every image needs alt text that states what the image says. The hero's alt is the project name, a colon, and the tagline, so the title exists as text for screen readers and for search.

| Do not write | Write |
| --- | --- |
| `alt="banner"` | `alt="tinytime: Format durations, and parse them back."` |
| `alt="badge"` | `alt="License: MIT"` |
| `alt="screenshot"` | `alt="The settings page with the dark theme selected."` |

## Badges in the header

Use HTML for the badge row, inside a `<p>`, so it does not depend on the blank-line rule.

```html
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=1A1714&amp;style=flat-square"></a>
  <a href="scripts"><img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&amp;message=Python&amp;color=1A1714&amp;style=flat-square"></a>
</p>
```

`scripts/badges.py` writes `&amp;` between query parameters because that is valid HTML. A raw `&` renders the same on GitHub. Do not "fix" either form by hand.

GitHub proxies remote images, so a badge is a network request to a third party each time the cache expires. Keep remote images to shields.io badges, plus a star-history chart when that section is in.

## Card grid

A table with no header row, one capability per cell. Markdown tables cannot do this: they need a header row, and an empty one renders as a blank gray band.

```html
<table>
<tr>
<td width="50%" valign="top">

**Reads the repo first**<br>
Every sentence traces to a manifest, a lockfile, or a source file.

</td>
<td width="50%" valign="top">

**Refuses to guess**<br>
No version badge until the registry confirms the package name.

</td>
</tr>
</table>
```

Two columns. On a phone GitHub does not stack table columns, it shrinks them, and a third column leaves about 100 pixels per cell.

Give every cell in a row the same `width`. Write an even number of cells, or let the last row hold one cell with `colspan="2"`.

## Details

Markdown inside `<details>` needs a blank line after `</summary>`. Keep the summary on one line.

```html
<details>
<summary>The README this replaces</summary>

- A list, a table, or a fenced block works here.

</details>
```

Add `open` to show the block expanded on load. Use details for an FAQ, a long option table, or a roadmap. Do not hide the install command in one.

## Alerts

GitHub renders five callouts: `NOTE`, `TIP`, `IMPORTANT`, `WARNING`, `CAUTION`.

```markdown
> [!NOTE]
> Requires Python 3.11 or newer.
```

At most one in a README, for something that would stop the reader's first run: a required runtime version, a destructive command, a platform that is not supported. Other renderers show it as a plain quote starting with `[!NOTE]`, which is acceptable. An alert is not decoration.

## Tables

A markdown table is right for two or three columns of short cells with a real header row. Use an HTML table when a cell needs a line break, a list, or a code block.

Four columns is the ceiling. `scripts/lint_readme.py` warns past it. A wide flag matrix reads worse than a short table of the flags that matter.

## Headings, links, and code

- One title, and it is in the hero image. The first markdown heading is an `##`.
- Sentence case. GitHub builds each anchor from the heading's words: lowercase, spaces to hyphens, punctuation removed. `## Quick start` is `#quick-start`. Avoid trailing colons and question marks.
- Relative links for files in the repo (`LICENSE`, `SKILL.md`, `examples/tinytime/README.md`). They resolve from the file that contains them, and they keep working on forks and branches.
- Fenced code blocks with a language tag. GitHub adds a copy button to each one, so put a command the reader runs in its own block, with no `$` prompt.
- Keep code lines under about 80 characters. A phone shows about 40 before the block scrolls sideways.
- `<kbd>` for a real key chord (`<kbd>Ctrl</kbd> + <kbd>C</kbd>`). Do not wrap flags in `<kbd>`.

## Images other than the hero

- A screenshot or GIF that already exists in the repo can be an `<img>` with alt text and `width="100%"` or a pixel width of 720 or less. GitHub adds `max-width: 100%`, so the image scales down on a phone.
- If no image exists, omit the demo. Do not commit a stock photo, a fake terminal, or a placeholder frame.
- Keep a GIF under about 5 MB. Larger files load slowly on mobile data, and GitHub's image proxy rejects very large ones.
- Star-history is a third-party image. Include it only for a public `owner/repo` you confirmed, and only on a landing-page README. Open the URL before you commit it.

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

Replace `OWNER/REPO` with the real path. If you do not know it, leave the section out. The linter reports a leftover `OWNER/REPO` as an error.

## Mobile

A phone shows the README about 340 pixels wide.

| Element | At 340 px |
| --- | --- |
| Hero, 960 by 400 viewBox | Scales to 0.35. The wordmark is about 25 px and the tagline about 12 px. |
| Sentence under the hero | Body size, 16 px. Put the full pitch here, not in the SVG. |
| Badge row | Three or four badges fit on one line. Six wraps to two. |
| Two-column table | Fits, and the text wraps inside the cells. |
| Code block | About 40 characters before it scrolls. |

Avoid ASCII art wider than 40 columns, tables wider than four columns, and commands that only work when the reader scrolls sideways. Break a long command across lines with `\`.

## Check the result

```bash
python3 scripts/lint_readme.py README.md
python3 scripts/preview.py README.md --check
python3 scripts/preview.py README.md --out preview.html --theme dark
```

The linter is offline and catches the rules above. The preview sends the file to GitHub's markdown API, reports every tag and attribute GitHub removed, and writes an HTML page that looks like the repository view. Both exit non-zero on a problem.
