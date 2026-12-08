<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="beautiful-readme — A GitHub README, grounded in the code." src="assets/banner.svg" width="100%">
</picture>
<p>Point it at a repository. It reads the project and writes a README that looks considered, and only says what is true.</p>
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=1A1714&amp;style=flat-square"></a>
  <a href="scripts"><img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&amp;message=Python&amp;color=1A1714&amp;style=flat-square"></a>
  <a href="SKILL.md"><img alt="Agent skill: beautiful-readme" src="https://img.shields.io/static/v1?label=skill&amp;message=beautiful-readme&amp;color=1A1714&amp;style=flat-square"></a>
</p>
<p><b>⭐ Star this repo</b> if the next README you open should look like this page.</p>
</div>

## Before and after

<table>
  <tr>
    <th width="50%">A plain README</th>
    <th width="50%">This page</th>
  </tr>
  <tr>
    <td valign="top"><pre><code># my-project

TODO write the readme

pip? npm? check the code.
PRs welcome??</code></pre></td>
    <td valign="top">A hero for light and dark, a badge row that names real facts, a feature grid, and a quickstart you can follow.</td>
  </tr>
</table>

<details>
<summary>A plain README, written out</summary>

```markdown
# beautiful-readme

skill that makes readmes. clone it and tell your agent to use it.

there are some python scripts. mit license.

TODO: badges, screenshot, a real quickstart
```

</details>

Two full samples, with the ugly input beside the generated page: [a Python library](examples/tinytime/README.after.md) and [a Rust CLI](examples/keel/README.after.md).

## What you get

| | |
| --- | --- |
| **Inspect** | Language, framework, entry points, scripts, license, and CI. If it is not in the tree, it does not go in the README. |
| **Layout** | Library, CLI, app, or API. Each has a section order, and sections that do not apply are left out. |
| **Hero** | A light SVG and a dark SVG, drawn from a palette. No image API. |
| **Badges** | One flat-square row. Real shields.io URLs. No invented coverage. |
| **Quickstart** | The install command and the smallest example that actually runs. |
| **Self-check** | GitHub's HTML allow-list, contrast, and a ban on invented facts. |

## Quickstart

About thirty seconds.

1. Put this folder where your agent loads skills, so `SKILL.md` is at the root of that folder.

```text
~/.cursor/skills/beautiful-readme/     Cursor
~/.claude/skills/beautiful-readme/     Claude Code
.agents/skills/beautiful-readme/       project-local
```

2. Open the repository you want to document and ask:

```text
Write a beautiful README for this repo.
```

3. The agent follows [SKILL.md](SKILL.md). It inspects the tree, asks only for what it cannot infer, and writes `README.md`.

To preview the pieces without an agent, from a checkout of this repository (Python 3.11+):

```bash
python3 scripts/detect_stack.py .
python3 scripts/read_manifest.py .
python3 scripts/badges.py .
python3 scripts/generate_banner.py \
  --name "your-project" \
  --tagline "What it actually does." \
  --palette ink \
  --out /tmp/banner.svg \
  --out-dark /tmp/banner-dark.svg
```

## Demo

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/demo-placeholder-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/demo-placeholder.svg">
  <img alt="Placeholder for a 12-second demo. The plain README first, then the page this skill writes." src="assets/demo-placeholder.svg" width="720">
</picture>
<sub>Replace this frame with a short GIF. The slot is empty on purpose.</sub>
</div>

## How a run goes

The method in [SKILL.md](SKILL.md) is the product. In short:

1. Inspect the repo with the scripts. Never invent a fact to fill a gap.
2. Gather the name, a one-line value, the features, the install command, and one example. Ask only for what is missing.
3. Choose the library, CLI, app, or API layout.
4. Apply one palette from the design system.
5. Generate the light and dark heroes.
6. Assemble a README that GitHub will actually render.
7. Self-check, then write `README.md`.

It will not invent download counts, coverage, or a registry install for a package it cannot see published. It will not replace a tutorial you already wrote; verified parts are folded into the new page.

## Layouts

| Project | Order, with gaps removed |
| --- | --- |
| Library | Hero, features, install, quickstart, usage, API |
| CLI | Hero, install, quickstart, command table, config |
| App | Hero, demo, features, quickstart, config |
| API | Hero, one real request, endpoints, config |
| Skill / landing page | Hero, star line, before and after, features, quickstart |

The full include rules are in [references/section-library.md](references/section-library.md).

## Palettes

One palette per README. Text colors clear WCAG AA on both ends of the gradient. The check is `python3 scripts/common.py --check`.

| Palette | Use | Ink | Accent |
| --- | --- | --- | --- |
| Ink | Default | `#1A1714` | `#9A3412` |
| Harbor | CLIs and infra | `#102124` | `#0F5E5B` |
| Orchard | Libraries and data | `#172016` | `#2F5D28` |
| Dusk | Apps and frontend | `#1A1722` | `#4C3D86` |

Badges use the light ink as their fill, flat-square, one color for the whole row. Spec and contrast math: [references/design-system.md](references/design-system.md). What GitHub will and will not render: [references/github-rendering.md](references/github-rendering.md).

## Scripts

Standard library only. Python 3.11+ (`tomllib` reads `pyproject.toml` and `Cargo.toml`).

| Script | What it prints |
| --- | --- |
| `scripts/detect_stack.py` | Language, framework, project type, license, CI, install hints with a confidence |
| `scripts/read_manifest.py` | `package.json`, `pyproject.toml`, and `Cargo.toml` in one shape |
| `scripts/badges.py` | A shields.io row, plus a refusal list for anything it will not invent |
| `scripts/generate_banner.py` | The light and dark hero SVGs |

`scripts/common.py --check` fails if a text color drops under 4.5:1.

## Contributing

The scripts stay on the standard library. A new badge has to name a fact the script can see in the tree. `python3 scripts/common.py --check` has to pass.

## License

MIT. See [LICENSE](LICENSE).
