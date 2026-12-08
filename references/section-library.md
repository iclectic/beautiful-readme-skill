# Section library

Build the README from this catalog. Copy a section only when its "include when" line is true. Padding a page with empty sections is how READMEs start to look generated.

The header (hero, one-liner, badges, and the optional link row) is centered HTML inside one `<div align="center">`. Everything from the first `##` down is normal markdown. Wording rules are in `references/voice.md`. Markup rules are in `references/github-rendering.md`.

## Default order

Drop any row whose include rule fails. Do not backfill.

### Library

1. Hero
2. One-liner
3. Badge row
4. Link row, if the README has five or more sections
5. Feature grid
6. Install
7. Quick start
8. Usage
9. API or options
10. Config, if any
11. Contributing
12. License

### CLI

1. Hero
2. One-liner
3. Badge row
4. Link row, if the README has five or more sections
5. Install
6. Quick start (one command, and what it prints)
7. Usage (command table)
8. Config, if any
9. Contributing
10. License

### App

1. Hero
2. One-liner
3. Badge row
4. Demo
5. Feature grid
6. Quick start
7. Config
8. Roadmap, if one exists
9. Contributing
10. License

### API

1. Hero
2. One-liner
3. Badge row
4. Quick start (one request, with auth only if auth is real)
5. Endpoints or operations
6. Config
7. Errors, if the repo documents them
8. License

### Skill or landing page

Use this when the repo's job is to be shown to someone who might adopt it. It is the library order with two additions near the top.

1. Hero
2. One-liner
3. Badge row
4. Star line
5. Demo, if a real image exists
6. Before and after
7. Feature grid
8. Quick start
9. Usage
10. FAQ, if real questions exist
11. Contributing
12. License

Product libraries, CLIs, and APIs do not get a star line or a before/after. Those read as a pitch. This repository uses the landing-page order because the README is the demo.

### Unknown

When the type is `unknown`, read the code and choose one of the orders above. If nothing fits, use: hero, one-liner, badge row, quick start, usage, license.

### Monorepo

When the detector reports a workspace, the root README is an index. Hero, one-liner, badge row, a table of packages (name, path, one sentence each, taken from each member's manifest), the commands that run from the root, contributing, license. Do not document every package's API at the root. Link to each package's own README.

## Sections

### Hero banner

Include when: always.

Generate both SVGs. Follow `references/github-rendering.md` for the `<picture>` block. Alt text is the name, a colon, and the tagline. Palette, pattern, and eyebrow are in `references/design-system.md`.

### Badge row

Include when: at least one badge survived `scripts/badges.py`. A single license or language badge is enough. No row is better than a fake row.

Place it in the centered header, directly under the one-liner. One line. See the design system for color, order, and the list of badges that are never allowed.

### One-liner

Include when: always.

One or two sentences under the hero, in a `<p>`, saying what the project does for the reader. It is not a second copy of the SVG tagline. If the manifest `description` is a real sentence, start from it. If it is empty, "TODO", or "A new project", ask the user for one sentence and stop there.

### Star line

Include when: the user asked for a GitHub landing page, or the README is the product (as with this skill). Default off.

One line, in the header, under the badges. ⭐ is allowed here and nowhere else.

```html
<p><b>⭐ Star this repo</b> if the next README you open should look like this page.</p>
```

Rewrite the second half so it is specific to the project. Do not add a star-count badge next to it.

### Link row

Include when: the README has five or more `##` sections. Shorter pages do not need navigation.

Three to five links to the sections a visitor wants first, in the header under the badges, separated by a middle dot.

```html
<p>
  <a href="#quick-start">Quick start</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#config">Config</a>
</p>
```

Each target is the heading's anchor: lowercase, spaces to hyphens, punctuation removed. `scripts/lint_readme.py` reports a link whose heading does not exist.

### Demo

Include when: an image or GIF already in the repo shows the product, or the user just handed you a path. For an app with no image, ask once. If they have nothing, omit the section.

Do not invent a screenshot, and do not leave a "replace me" frame in a README. An empty slot is worse than no slot.

```html
<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/demo.svg">
  <img alt="What the image actually shows." src="assets/demo.svg" width="720">
</picture>
<br>
<sub>One line saying what the reader is looking at.</sub>
</div>
```

A CLI demo is usually a fenced transcript of a command and its real output, not a GIF. Only paste output you generated or found in the docs.

### Feature grid

Include when: you can name at least three capabilities that are visible in the code, the manifest, or the existing docs. Fewer than three: write a short paragraph, not a table with one lonely row.

Use the card grid: an HTML table with no header row, two columns, one capability per cell. Each cell is a bold label of two to four words, a `<br>`, and one sentence of evidence. Four or six cells. With three or five, the last cell spans both columns with `colspan="2"`.

```html
<table>
<tr>
<td width="50%" valign="top">

**Two functions**<br>
`format_duration` and `parse_duration`, and each reverses the other.

</td>
<td width="50%" valign="top">

**No dependencies**<br>
The package imports only the standard library.

</td>
</tr>
</table>
```

The blank lines inside each `<td>` are required. Without them the bold markers and code spans print as typed.

Do not write a markdown table with an empty header (`| | |`). GitHub renders the empty header as a blank gray band above the first row.

No emoji in the cells. No "blazing fast", "seamless", or "powerful". See `references/voice.md` for what a feature cell should say.

### Install

Include when: the fact sheet marks at least one install command `USE`.

Print that command. A local install (`pip install -e .`, `npm install`, `cargo install --path .`, `go install .`) is always safe, because it does not depend on a registry.

A registry command (`npm install name`, `pip install name`, `cargo install name`) is allowed only when `scripts/check_published.py` returned `confirmed`. A name in a manifest is not a release. The name may be unpublished, or it may belong to someone else's package, and then the README would tell readers to install a stranger's code.

When the project is not published and has a GitHub remote, show the clone step with the real URL from the fact sheet, then the local install. With no remote, start from "from a checkout of this repository".

Show one path. A matrix of npm, yarn, pnpm, and bun is noise unless more than one lockfile is in the repo. Use the package manager whose lockfile is present.

State a version requirement the manifest declares (`requires-python`, `engines.node`, `rust-version`, the `go` directive) in one sentence above the command.

### Quick start

Include when: always, if there is any way to run or import the project. If there is not, say what is missing in a sentence rather than inventing a session.

The smallest path to a result: the install from the previous section, then one command or a few lines of code that call a real entry point. Thirty seconds, not a tour.

~~~~markdown
## Quick start

```python
from tinytime import format_duration

format_duration(3725)  # "1h 2m 5s"
```
~~~~

The code in the fence must be a subset of the real API. If you only saw `format_duration` in the source, that is the example. Do not add a second function to make the block look complete.

Show the result. For a library, a comment with the return value. For a CLI, the output in a second block. Get the output by running the command, or from the repo's tests or docs. If you cannot run it and cannot find it, show the command alone.

### Usage

Include when: there is more to show than the quickstart (several commands, several calls, a non-obvious flag).

CLI: a table of commands and flags you found in `--help` output, the argument parser's definition, or the existing docs. Skip flags you did not see. Building the tool and running `--help` is the best source when the toolchain is installed.

```markdown
| Command | What it does |
| --- | --- |
| `logsift <file> --contains <text>` | Print the lines that contain the text. |
| `logsift <file> --contains <text> --follow` | Keep reading as the file grows. |
```

Library: a second example only when it shows a different entry point. Do not narrate the source file line by line.

### Config

Include when: a config file, a documented environment variable, or a settings table exists. Quote the keys you saw. Do not draft a config schema from the name of the project.

~~~~markdown
## Config

Optional. A `.logsift.toml` in the working directory sets the default pattern.

```toml
contains = "ERROR"
```
~~~~

### API or options

Include when: you read the public surface. For a library, that is exports, a `__all__`, the functions the existing README already documents, or the types in the entry file. For an HTTP API, that is routes you found in the source.

A table:

```markdown
| Method | Path | What it does |
| --- | --- | --- |
| `GET` | `/health` | Returns 200 when the process is up. |
```

If the surface is large, document the entry points and link to the doc file that already lists the rest. Do not paste a generated dump of every symbol.

### Roadmap

Include when: `ROADMAP.md` exists, or the user gave you the list. Never invent quarters, version numbers, or features.

Five items or fewer can be a normal list. More than that goes in `<details>`.

```html
<details>
<summary>Roadmap</summary>

- Ship the filter flag.
- Read the pattern from `.logsift.toml`.

</details>
```

### Callout

Include when: something would stop the reader's first run. A required runtime version, a command that deletes data, a platform that is not supported. At most one per README.

```markdown
> [!NOTE]
> Requires Python 3.11 or newer.
```

Put it directly above the step it affects. Do not use a callout for emphasis, for a tip the reader can live without, or to announce a release.

### FAQ

Include when: real questions exist. They come from the issue tracker, the existing docs, or a constraint the reader will hit (a platform, a version, a known limit in the code). Do not invent questions to fill the page.

Each question is a `<details>` block, so the section stays short until the reader opens one.

```html
<details>
<summary><b>Does it work on Windows?</b></summary>

The answer, in two or three sentences, with the file or command that backs it.

</details>
```

### Contributing

Include when: the repo has a license that allows contributions, or a `CONTRIBUTING.md`. Link that file if it exists. List test and lint commands only when the fact sheet has them under "Commands the repo defines" (`npm test`, `pytest`, `cargo test`).

Two or three sentences. Do not add a code of conduct, a DCO, or a release process that is not written down.

### License

Include when: a license file or a manifest license field exists. Name the SPDX id you found. Link the file.

```markdown
## License

MIT. See [LICENSE](LICENSE).
```

If there is no license, omit the section and omit the badge. You may tell the user, once, in the conversation. Do not write "All rights reserved" as a guess, and do not suggest they adopt MIT inside the README.

### Star history

Include when: this is a landing-page README, `owner` and `repo` are the real public GitHub path, and you opened the image URL. Omit it for a brand-new repo, a private repo, or any README where a chart would be the loudest thing on the page.

The markup is in `references/github-rendering.md`. It is not a badge and it does not go in the badge row.

### Before and after

Include when: the landing-page order is in effect. The "before" must be the repo's actual previous README, shortened if it is long, or a clearly labeled sample. Do not invent a strawman that the project never shipped. Screenshots of both, side by side in a two-cell table, are the strongest form.

```html
<table>
  <tr>
    <th width="50%">Before</th>
    <th width="50%">After</th>
  </tr>
  <tr>
    <td valign="top"><pre><code># my-project
TODO write the readme</code></pre></td>
    <td valign="top">The page you are reading.</td>
  </tr>
</table>
```

A `<details>` block can hold the full previous text so the table stays short.
