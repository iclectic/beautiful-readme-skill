---
name: beautiful-readme
description: >
  Generate a README, write a beautiful README, or turn project documentation
  into a GitHub landing page. Use when someone asks to generate README,
  create a beautiful README, write a README, make a README for my repo,
  refresh repo docs, add badges, add a hero banner, or replace a plain
  README. Inspects the repository and writes an accurate README.md with a
  hero banner, a badge row, a feature grid, and a quickstart. Does not
  invent metrics, badges, or commands.
---

# Beautiful README

Write a README for the repository the user pointed at. It should look designed, and it should contain only facts you can point at in that repository.

Paths below (`references/`, `assets/`, `scripts/`) are relative to the directory that contains this SKILL.md. The repository you are documenting is a different directory unless the user asked you to document this skill itself.

Do the seven steps in order. The output of each step is the input to the next. Do not jump to the draft.

## 1. Inspect

Read the tree before you describe it. Run the helpers from this skill, with `TARGET` set to the repository root:

```bash
python3 "$SKILL_DIR/scripts/detect_stack.py" "$TARGET"
python3 "$SKILL_DIR/scripts/read_manifest.py" "$TARGET"
python3 "$SKILL_DIR/scripts/badges.py" "$TARGET"
```

Python 3.11 or newer. The scripts use the standard library only. If Python is missing, do the same inspection by reading files, and say that you did.

Also open, when they exist:

- The current `README.md` and any `docs/` index
- `LICENSE` or `COPYING`
- CI config reported by the detector (`.github/workflows/`, and the other CI files it lists)
- The entry points it listed
- `CONTRIBUTING.md`, `ROADMAP.md`, `CHANGELOG.md`

Write a fact sheet for yourself. Every line is something you opened:

- Project name, from the manifest or the repository directory
- Description, from the manifest, quoted
- Primary language, framework, project type (`library`, `cli`, `app`, `api`, `skill`, `unknown`)
- Install hints, each with its confidence
- Scripts (`dev`, `start`, `test`, and any other you might mention)
- Entry points and the public functions, commands, or routes you actually saw
- License SPDX id, and the file it came from
- CI workflows, by filename
- Existing screenshots or GIFs, by path
- Claims in the old README that you could not verify

`install_hints` marked `low` are not facts. A low-confidence `pip install name` means the manifest has a name, not that a registry serves it.

Do not invent a framework, a test command, a user count, or a benchmark. If the detector says `unknown`, the type is unknown until you can see otherwise.

## 2. Gather

Fill this deck from the fact sheet. Ask the user only for a slot you cannot fill, and ask in one message.

| Slot | Where it usually comes from | Ask only if |
| --- | --- | --- |
| Name | Manifest `name`, or the repo directory | The directory name is a scratch name and no manifest exists |
| Tagline | Manifest `description`, rewritten to one short clause | The description is empty, "TODO", or "A new project" |
| One-liner | A second sentence, not a copy of the tagline | You cannot say what the project does in one true sentence |
| Features | Code, docs, the old README | You cannot name three real ones. Then skip the grid. |
| Install | A high-confidence hint | Every hint is low confidence and the old README does not show a command that matches the manifest |
| Example | A real entry point | You cannot find a call, a command, or a route |
| Demo image | A file already in the repo | The layout wants a demo and none exists. If they have none, omit the demo. |

Propose the tagline you would use, so the user can accept it in one reply. Do not send a questionnaire.

Keep the tagline under about 48 characters when you can. The hero wraps a longer one onto two lines and refuses a third.

## 3. Choose a layout

Read `references/section-library.md`. Select the order for the project type from step 1.

Override the detector when the evidence is stronger than the heuristic, and write down why. A React component library that happens to depend on `react` is a library, not an app. A Next.js app is an app even if it also has a `bin` field.

Then delete every section whose include rule fails. A landing-page order (star line, before/after) is for this skill and for repos the user explicitly wants as a GitHub landing page. Do not add a star line to an ordinary library.

## 4. Apply the design system

Read `references/design-system.md`. Choose one palette:

| If the repo is | Palette |
| --- | --- |
| A CLI, infra, systems, or devops tool | `harbor` |
| A library, data, science, or education project | `orchard` |
| An app, design tool, or frontend | `dusk` |
| Anything else, or mixed | `ink` |

Pass that palette to the banner and badge commands so the hero and the badges match. Do not mix palettes. Do not put text on a color that the contrast table does not clear. `accent_soft` on Ink light is a graphical mark only.

## 5. Generate the hero

Write both files into the target repo. Default paths: `assets/readme-banner.svg` and `assets/readme-banner-dark.svg`. If the repo already stores images under `docs/` or `.github/`, use that directory instead. Do not overwrite an application asset that is already called `banner.svg`.

```bash
python3 "$SKILL_DIR/scripts/generate_banner.py" \
  --name "Exact project name" \
  --tagline "Short true tagline." \
  --palette ink \
  --out "$TARGET/assets/readme-banner.svg" \
  --out-dark "$TARGET/assets/readme-banner-dark.svg"
```

The script reads `assets/banner-template.svg` and `assets/banner-template-dark.svg` next to this skill. Commit the generated files with the README. Do not inline the SVG, and do not call an image API.

Re-run `badges.py` with the same `--palette`. Add `--published` only after you have confirmed that exact package name is on npm, PyPI, or crates.io. Add `--owner` and `--repo` only when you know the public GitHub path. Add `--github-release` only after you have seen a release. The script prints a refusal list on stderr. Those refusals are decisions, not hints to route around.

## 6. Assemble

Read `references/github-rendering.md` before you write markup.

The header is one `<div align="center">` with no blank lines inside it:

1. The `<picture>` pair. Dark `<source>` first, then light, then `<img>` with alt `"{name} — {tagline}"` and `width="100%"`.
2. The one-liner, in a `<p>`.
3. The badge HTML from `badges.py`, inside a `<p>`. Escape ampersands in URLs as `&amp;` (the script already does).
4. The star line, only if step 3 kept it.

Then the sections from step 3, in that order, as markdown. Sentence case `##` headings. No second copy of the project name as a `#` heading. Body text stays left aligned.

Install and quickstart use the verified command and a real example. Feature grid is a two-column table of real capabilities, and only when you have at least three. Config quotes keys you saw. Contributing lists commands you saw.

If a README already exists, fold in the tutorials and examples you could verify. Drop claims you could not (download counts, "blazing fast", customer logos, coverage). The user asked for a README, so write `README.md`. Do not also write `README.old.md` unless they ask.

## 7. Self-check

Run this list against the draft. Fix failures before you write the file. If an item cannot be made true, delete the offending sentence rather than shipping it.

- Every command appears in a manifest script, a lockfile hint you ranked high, or a file you opened.
- Every badge is a shields.io URL from `badges.py`, and its alt text states the fact. No coverage, stars, downloads, or "not found" version badge.
- The license section and the license badge name the same SPDX id as the license file.
- The hero is two committed SVGs, referenced with `<picture>`, dark source first. The alt text starts with the project name.
- No `<style>`, `<script>`, `class`, or inline `style`. The centered header has no blank line inside the `<div>`.
- The project name appears in the hero and in the alt text, and not again as a markdown `#` title.
- Headings are sentence case. At most one emoji, on the star line, and only if that line is present.
- The feature grid is a table, or it is absent because there were fewer than three real features.
- The tagline fits the hero (one line near 48 characters, or two short lines). The longer pitch is HTML under the image, so a phone can read it at body size.
- Nothing in the draft contradicts the fact sheet. Placeholder words (`TODO`, `lorem`, "insert screenshot") are gone, unless this repository is the skill itself and the demo frame is the declared empty slot.
- You did not invent users, customers, benchmarks, or a roadmap.

Then write `README.md`.

## Quality bar

The README is done when all of these are true:

- Zero fabricated facts, badges, or metrics.
- It renders on github.com, because it stays inside `references/github-rendering.md`.
- It is readable on a phone: a 960×400 hero, a short badge row, two-column tables, commands that fit.
- Install and usage were taken from the repository, not from memory of similar projects.
- It looks like the design system: one palette, one hero, one badge row, generous space, no emoji spam.
