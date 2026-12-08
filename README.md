<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="beautiful-readme: Write READMEs that are designed and true." src="assets/banner.svg" width="100%">
</picture>
<p>Point an agent at a repository. It reads the code, checks the package registry, and writes a README that GitHub can render.</p>
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=1A1714&amp;style=flat-square"></a>
  <a href="scripts"><img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&amp;message=Python&amp;color=1A1714&amp;style=flat-square"></a>
  <a href="SKILL.md"><img alt="Agent skill: beautiful-readme" src="https://img.shields.io/static/v1?label=skill&amp;message=beautiful-readme&amp;color=1A1714&amp;style=flat-square"></a>
</p>
<p>
  <a href="#before-and-after">Before and after</a> ·
  <a href="#install">Install</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#palettes">Palettes</a>
</p>
<p><b>⭐ Star this repo</b> if the next README you open should look like this page.</p>
</div>

## Before and after

[examples](examples) holds two small projects that build and test. Each one kept the README it started with. The new README was produced by following [SKILL.md](SKILL.md) on that project, including the registry check. The screenshots were rendered by GitHub's markdown API.

logsift is a Rust CLI. The old README told readers to run `cargo install logsift`. crates.io has no crate by that name, so the command fails, and the page also claimed a speed and a user base the repository cannot show.

<table>
<tr>
<th width="50%">Before</th>
<th width="50%">After</th>
</tr>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/compare/logsift-before-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/compare/logsift-before-light.png">
  <img alt="The logsift README before. Eight lines, a crates.io install command for a crate that does not exist, and a speed claim." src="assets/compare/logsift-before-light.png" width="100%">
</picture>
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/compare/logsift-after-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/compare/logsift-after-light.png">
  <img alt="The logsift README after. Harbor hero, license and language badges, install from the checkout, and a quick start whose output was run." src="assets/compare/logsift-after-light.png" width="100%">
</picture>
</td>
</tr>
</table>

The files: [before](examples/logsift/README.before.md), [after](examples/logsift/README.md). The after page installs with `cargo install --path .` and shows output from the binary.

tinytime is a Python library. The old README gave `pip install tinytime`. PyPI has no package by that name. The new page installs from the checkout, and the quick start calls `format_duration`, which the tests cover.

<table>
<tr>
<th width="50%">Before</th>
<th width="50%">After</th>
</tr>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/compare/tinytime-before-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/compare/tinytime-before-light.png">
  <img alt="The tinytime README before. A short note and a PyPI install command for a package that is not published." src="assets/compare/tinytime-before-light.png" width="100%">
</picture>
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/compare/tinytime-after-dark.png">
  <source media="(prefers-color-scheme: light)" srcset="assets/compare/tinytime-after-light.png">
  <img alt="The tinytime README after. Orchard hero, a four-cell feature grid, and a quick start that calls format_duration." src="assets/compare/tinytime-after-light.png" width="100%">
</picture>
</td>
</tr>
</table>

The files: [before](examples/tinytime/README.before.md), [after](examples/tinytime/README.md).

## What you get

<table>
<tr>
<td width="50%" valign="top">

**Reads the repo**<br>
Language, framework, license, entry points, commands, and the git remote, from the files on disk.

</td>
<td width="50%" valign="top">

**Checks the registry**<br>
npm, PyPI, crates.io, and the Go module proxy. A registry install needs the registry to point back at this repo.

</td>
</tr>
<tr>
<td width="50%" valign="top">

**One palette**<br>
Ink, Harbor, Orchard, or Dusk. Text is checked at 4.5:1, including the glow behind the wordmark on the dark hero.

</td>
<td width="50%" valign="top">

**A hero for both themes**<br>
Two SVGs from a template. No image service and no network call.

</td>
</tr>
<tr>
<td width="50%" valign="top">

**A linter**<br>
`scripts/lint_readme.py` checks rendering, badges, headings, links, and claims before the file is written.

</td>
<td width="50%" valign="top">

**A preview**<br>
`scripts/preview.py` posts the README to GitHub's markdown API and reports whatever the sanitizer removed.

</td>
</tr>
</table>

## Install

> [!NOTE]
> The helper scripts need Python 3.11 or newer. They use the standard library only.

From a checkout of this repository:

```bash
./install.sh
```

That copies the skill into `~/.claude/skills/beautiful-readme` for Claude Code and `~/.agents/skills/beautiful-readme` for Cursor and other agents that read that directory. It copies `SKILL.md`, `references/`, `scripts/`, and the two banner templates. Nothing else, and nothing is downloaded.

The [skills CLI](https://github.com/vercel-labs/skills) installs the same checkout. This was checked with Claude Code and Cursor:

```bash
npx skills add ./beautiful-readme
```

Open a new session so the agent picks the skill up.

## Quick start

Open the repository you want to document and ask:

```text
Make a beautiful README for this repo.
```

The agent follows [SKILL.md](SKILL.md). A repository with no real README is generated. A README that already explains the project is refreshed, and claims the repo cannot support are listed back to you. Ask for an audit when you want the findings and no file changes.

To see the fact sheet the agent starts from, without an agent:

```bash
python3 scripts/inspect_repo.py examples/logsift
```

Add `--verify` when you have a network connection. It asks the registry about the package name and marks each install command `USE` or `DO NOT USE`.

## What it will not write

- A `pip install`, `npm install`, or `cargo install` of a name, unless the registry lists that exact name and points it at this repository. `name-taken` means the badge would advertise someone else's version.
- A version badge on the same terms. A shields image that says "not found" is a false claim.
- Coverage, stars, downloads, or a commit graph.
- A CI badge when the repository is private, the remote is not GitHub, or more than one workflow exists and nobody chose one.
- A screenshot that is not already in the repository.
- A second `#` title under the hero. The name is in the image, and the repository header shows it again.

## How a run goes

The method in [SKILL.md](SKILL.md) is the product. Seven steps, in order:

1. Inspect the tree and, with a network, the registry. Write down only what a file or a response supports.
2. Fill the name, tagline, one-liner, features, install command, and one example. Ask once, and only for a slot that is still empty.
3. Pick the library, CLI, app, API, or landing-page order. Drop every section whose include rule fails.
4. Apply one palette.
5. Generate the light and dark heroes.
6. Assemble the page inside what GitHub actually renders.
7. Lint the draft. With a network, preview it through GitHub's markdown API. Delete any sentence that cannot be made true.

## Layouts

| Project | What the page leads with |
| --- | --- |
| Library | Features, then install and a short quick start |
| CLI | Install, one command, and the output it prints |
| App | A screenshot that already exists, then features |
| API | One real request, then the routes found in the source |
| Skill or landing page | This shape: a star line, a before and after, then the quick start |

Include rules, and the sections that stay out by default: [references/section-library.md](references/section-library.md). Wording: [references/voice.md](references/voice.md).

## Palettes

One palette per README. The suggestion comes from the project type: Harbor for a CLI, Orchard for a library, Dusk for an app, Ink otherwise. These four are specimens, not projects.

<table>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/gallery/ink-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/gallery/ink.svg">
  <img alt="Ink, the default palette. Warm paper, a terracotta eyebrow reading Default, and arcs in the corners." src="assets/gallery/ink.svg" width="100%">
</picture>
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/gallery/harbor-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/gallery/harbor.svg">
  <img alt="Harbor, for CLIs and infrastructure. Cool paper, a teal eyebrow, and a dot grid with three crosshairs." src="assets/gallery/harbor.svg" width="100%">
</picture>
</td>
</tr>
<tr>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/gallery/orchard-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/gallery/orchard.svg">
  <img alt="Orchard, for libraries and data. Green paper and slow contour lines along the bottom edge." src="assets/gallery/orchard.svg" width="100%">
</picture>
</td>
<td width="50%" valign="top">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/gallery/dusk-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/gallery/dusk.svg">
  <img alt="Dusk, for apps and frontend. A violet wash and two staircases of rounded tiles." src="assets/gallery/dusk.svg" width="100%">
</picture>
</td>
</tr>
</table>

Hex values, the contrast math, badge color, and the hero spec: [references/design-system.md](references/design-system.md). `python3 scripts/common.py --check` fails if a text color drops under 4.5:1. What GitHub keeps and what it strips: [references/github-rendering.md](references/github-rendering.md).

## Social preview

GitHub shows a 1280 by 640 image when someone shares the repository link. The same generator writes it, in the same palette. This repository's card:

<div align="center">
<img alt="Social card for beautiful-readme. Warm paper, the words Agent skill, the project name, and the tagline on two lines." src="assets/social-preview.png" width="100%">
</div>

GitHub does not read this file from the repo. Upload `assets/social-preview.png` under the repository's Settings, General, Social preview.

## Scripts

Python 3.11 or newer. Standard library only. Each script prints `--help`.

| Script | What it prints |
| --- | --- |
| `scripts/inspect_repo.py` | One fact sheet: identity, install commands marked usable or refused, badges, and what is still unknown |
| `scripts/detect_stack.py` | Language, framework, project type, license, remote, CI, commands, and entry points |
| `scripts/read_manifest.py` | `package.json`, `pyproject.toml`, `Cargo.toml`, and `go.mod` in one shape |
| `scripts/check_published.py` | Whether npm, PyPI, crates.io, or the Go proxy lists this project |
| `scripts/badges.py` | A shields.io row, and a reason for every badge it refuses |
| `scripts/generate_banner.py` | The light hero, the dark hero, and an optional social card |
| `scripts/lint_readme.py` | Rendering, badge, heading, link, and claim findings. Offline |
| `scripts/preview.py` | GitHub's HTML for the file, and a page that looks like the repository view |

## FAQ

<details>
<summary><b>Does it call an image model?</b></summary>

No. The hero is an SVG filled from a template and a palette by `scripts/generate_banner.py`. Both files are committed next to the README. Nothing is sent to an image service.

</details>

<details>
<summary><b>What if the package name is already taken?</b></summary>

`scripts/check_published.py` returns `name-taken` when the registry lists that name under a different repository. The README then shows the local install only. A version badge is refused, because it would display the other project's version.

</details>

<details>
<summary><b>Will it replace a README that already has real content?</b></summary>

Refresh mode keeps the examples, links, and credits it can verify, and writes `README.md`. The previous text stays in git history. It does not also write a `README.old.md` unless you ask. Ask for an audit when you want a report and no edits.

</details>

<details>
<summary><b>Does it need a public GitHub repository?</b></summary>

No. The hero, the linter, and install from a checkout work on a local tree. A CI badge and a star-history chart need a public GitHub repository, so this page has neither. The workflow that runs the tests is [`.github/workflows/ci.yml`](.github/workflows/ci.yml).

</details>

## Contributing

The scripts stay on the standard library, and a new badge has to name a fact a script can see. [CONTRIBUTING.md](CONTRIBUTING.md) has the setup and the rules. The tests:

```bash
python3 -m unittest discover -s tests
```

## License

MIT. See [LICENSE](LICENSE).
