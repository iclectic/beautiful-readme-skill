# Section library

Build the README from this catalog. Copy a section only when its "include when" line is true. Padding a page with empty sections is how READMEs start to look generated.

The header (hero, badges, one-liner) is always centered HTML, with no blank lines inside the `<div>`. Everything from the first `##` down is normal markdown.

## Default order

Drop any row whose include rule fails. Do not backfill.

### Library

1. Hero
2. Badge row
3. One-liner
4. Feature grid
5. Install
6. Quickstart
7. Usage
8. API or options
9. Config, if any
10. Contributing
11. License

### CLI

1. Hero
2. Badge row
3. One-liner
4. Install
5. Quickstart (install, one command, what it prints)
6. Usage (command table)
7. Config, if any
8. Contributing
9. License

### App

1. Hero
2. Badge row
3. One-liner
4. Demo
5. Feature grid
6. Quickstart
7. Config
8. Roadmap, if one exists
9. Contributing
10. License

### API

1. Hero
2. Badge row
3. One-liner
4. Quickstart (one authenticated request, if auth is real)
5. Endpoints or operations
6. Config
7. Errors, if the repo documents them
8. License

### Skill or landing page

Use this when the repo's job is to be shown to someone who might adopt it. It is the library order with two additions near the top.

1. Hero
2. Badge row
3. One-liner
4. Star line
5. Before and after
6. Feature grid
7. Quickstart
8. Demo, if you have a real image or this repo is explicitly a slot for one
9. Contributing
10. License

Product libraries, CLIs, and APIs do not get a star line or a before/after. Those read as a pitch. This repository uses the landing-page order because the README is the demo.

## Sections

### Hero banner

Include when: always.

Generate both SVGs. Follow `references/github-rendering.md` for the `<picture>` block. Alt text is the name, a dash, and the tagline.

### Badge row

Include when: at least one badge survived `scripts/badges.py`. A single license or language badge is enough. No row is better than a fake row.

Place it in the centered header, directly under the one-liner or directly under the hero. One line. See the design system for color, order, and the list of badges that are never allowed.

### One-liner

Include when: always.

One sentence under the hero, in a `<p>`, saying what the project does for the reader. It is not a second copy of the SVG tagline. If the manifest `description` is a real sentence, start from it. If it is empty, "TODO", or "A new project", ask the user for one sentence and stop there.

### Star line

Include when: the user asked for a GitHub landing page, or the README is the product (as with this skill). Default off.

One line, in the header, under the badges. ⭐ is allowed here and nowhere else.

```html
<p><b>⭐ Star this repo</b> if the next README you open should look like this page.</p>
```

Rewrite the second half so it is specific to the project. Do not add a star-count badge next to it.

### Demo

Include when: an image or GIF already in the repo shows the product, or the user just handed you a path. For an app with no image, ask once. If they have nothing, omit the section.

Do not invent a screenshot. Do not leave a "replace me" frame in someone else's README. The frame in this skill's README is part of the product description, and the alt text says it is a placeholder.

```html
<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/demo.svg">
  <img alt="What the image actually shows." src="assets/demo.svg" width="720">
</picture>
</div>
```

A CLI demo is usually a fenced transcript of a command and its real output, not a GIF. Only paste output you generated or found in the docs.

### Feature grid

Include when: you can name at least three capabilities that are visible in the code, the manifest, or the existing docs. Fewer than three: write a short paragraph instead of a table with one lonely row.

Two columns. The left cell is the capability. The right cell is the evidence, in one sentence.

```markdown
| | |
| --- | --- |
| **Inspect** | Reads the manifest, entry points, scripts, license, and CI. |
| **Layout** | Picks the library, CLI, app, or API section order. |
| **Hero** | Writes a light SVG and a dark SVG from the palette. |
```

No emoji in the cells. No "blazing fast", "seamless", or "powerful" unless you measured it and can say the measurement.

### Install

Include when: you have a command with high confidence from `install_hints`, or the existing README shows a command that matches the manifest (the package name matches, the lockfile matches the package manager).

Print the high-confidence command. A local install (`pip install -e .`, `npm install`, `cargo install --path .`) is the right default when you cannot confirm a registry release.

Do not print `npm install some-name`, `pip install some-name`, or `cargo install some-name` while the hint is low confidence. Ask the user whether it is published, or stay with the local command.

Show one path. A matrix of npm, yarn, pnpm, and bun is noise unless more than one lockfile is actually in the repo. Prefer the lockfile that is present.

### Quickstart

Include when: always, if there is any way to run or import the project. If there is not, say what is missing in a sentence rather than inventing a session.

The smallest path to a result: the install from the previous section, then one command or a few lines of code that call a real entry point. Thirty seconds, not a tour.

~~~~markdown
## Quickstart

```bash
pip install -e .
```

```python
import tinytime
print(tinytime.format_duration(90))
```
~~~~

The code in the fence must be a subset of the real API. If you only saw `format_duration` called in the existing README or the source, that is the example. Do not add a second function to make the block look complete.

### Usage

Include when: there is more to show than the quickstart (several commands, several calls, a non-obvious flag).

CLI: a table of commands and flags you found in `--help` output, a clap/click definition, or the existing docs. Skip flags you did not see.

```markdown
| Command | What it does |
| --- | --- |
| `keel tail <file> --contains <text>` | Print lines that include the substring. |
| `keel tail <file> -f` | Keep reading as the file grows. |
```

Library: a second example only when it shows a different entry point. Do not narrate the source file line by line.

### Config

Include when: a config file, a documented environment variable, or a settings table exists. Quote the keys you saw. Do not draft a config schema from the name of the project.

~~~~markdown
## Config

Optional. A `.keel.toml` in the working directory sets the default filter.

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
- Read the pattern from `.keel.toml`.

</details>
```

### Contributing

Include when: the repo has a license that allows contributions, or a `CONTRIBUTING.md`. Link that file if it exists. List test and lint commands only when they are scripts you saw (`npm test`, `pytest`, `cargo test`).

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

Include when: the landing-page order is in effect. The "before" must be the repo's actual previous README, shortened if it is long, or a clearly labeled sample. Do not invent a strawman that the project never shipped.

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
