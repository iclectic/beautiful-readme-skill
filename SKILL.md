---
name: beautiful-readme
description: >
  Generate a beautiful README for a code repository. Use when someone asks to
  generate README, make a beautiful README, write a README, create a README
  for my repo, improve or redesign a README, audit or lint a README, refresh
  project documentation or repo docs, turn a repository into a GitHub landing
  page, add badges, or add a hero banner or social preview image. Inspects
  the repository, then writes an accurate, GitHub-ready README.md with a
  light and dark hero banner, a badge row, a feature grid, and a quick start.
  Verifies install commands against the package registry, lints the result,
  and never invents metrics, badges, or commands.
license: MIT
compatibility: >
  Helper scripts need Python 3.11 or newer and use only the standard library.
  Network access is optional. It is used to check package registries and to
  preview the README through GitHub's markdown API.
metadata:
  version: "1.1.0"
---

# Beautiful README

Write a README for the repository the user pointed at. It should look designed, and it should contain only facts you can point at in that repository.

Paths below (`references/`, `assets/`, `scripts/`) are relative to the directory that contains this SKILL.md. Call that directory `SKILL_DIR`. The repository you are documenting is `TARGET`, a different directory unless the user asked you to document this skill itself.

## Pick a mode

| The user wants | Mode | What you do |
| --- | --- | --- |
| A README for a repo that has none, or has a stub | Generate | All seven steps. Write `README.md`. |
| A better README for a repo that already has a real one | Refresh | All seven steps. Keep every verified fact, example, link, and credit from the old file. Report what you removed. |
| An opinion on a README, or a check before publishing | Audit | Step 1, then step 7 on the existing file. Report findings by severity with line numbers. Change nothing unless asked. |

A stub is a README under about 15 lines with no install step and no example. When you cannot tell which mode applies, use Refresh. It loses nothing.

Do the seven steps in order. The output of each step is the input to the next. Do not jump to the draft.

## 1. Inspect

Read the repository before you describe it. One command collects the facts:

```bash
python3 "$SKILL_DIR/scripts/inspect_repo.py" "$TARGET" --verify
```

It prints a fact sheet: name, description, type, language, framework, version requirements, license, git remote, CI, install commands marked `USE` or `DO NOT USE`, the commands the repo defines, entry points, existing docs and media, a suggested palette and eyebrow, a badge row, and a list of what is still unknown.

`--verify` asks the package registry (npm, PyPI, crates.io, or the Go module proxy) whether this project is published under its manifest name. It sends the package name and nothing else. Without network access, drop `--verify`. Every registry command is then `UNVERIFIED`, and you treat it as `DO NOT USE`.

Then open what the sheet lists, because the sheet says where things are and not what they do:

- The entry points, and enough of the source to name the public functions, commands, flags, or routes
- The current `README.md` and any `docs/` index
- The tests, for real inputs and outputs you can quote
- `CONTRIBUTING.md`, `ROADMAP.md`, `CHANGELOG.md`, when they exist
- The CI workflow files it named

If a toolchain is installed and the project builds in seconds, run it. `--help` output and the real output of one command are the best material a README can have. Do not run anything that needs credentials, writes outside the repo, or starts a server you would have to leave running.

Add what you learned to the fact sheet: the public surface, one real example with its output, and each claim in the old README that you could not verify.

If Python is missing, do the same inspection by reading files, and say that you did.

The individual scripts are `detect_stack.py`, `read_manifest.py`, `check_published.py`, and `badges.py`. Each one prints `--help`.

## 2. Gather

Fill this deck from the fact sheet. Ask the user only for a slot you cannot fill, and ask in one message.

| Slot | Where it comes from | Ask only if |
| --- | --- | --- |
| Name | Manifest `name`, or the repo directory | The directory name is a scratch name and no manifest exists |
| Tagline | Manifest `description`, rewritten to one short clause | The description is empty, "TODO", or a template default |
| Eyebrow | Language or framework plus the type, from the fact sheet | Never. Leave it off when unsure. |
| One-liner | A second sentence, not a copy of the tagline | You cannot say what the project does in one true sentence |
| Features | Code, tests, docs, the old README | You cannot name three real ones. Then skip the grid. |
| Install | A command the fact sheet marks `USE` | No command is marked `USE` |
| Example | A real entry point, with output you ran or found | You cannot find a call, a command, or a route |
| Demo image | A file already in the repo | The layout wants a demo and none exists. If they have none, omit the demo. |

Read `references/voice.md` before you write the tagline, the one-liner, and the feature cells. Those three decide whether a visitor keeps reading.

When you have to ask, propose your best draft with the question, so the user can accept it in one reply. Do not send a questionnaire. When the sheet's "Still unknown" list is empty, ask nothing.

Keep the tagline at 44 characters or fewer when you can. The hero wraps a longer one onto two lines and refuses a third.

## 3. Choose a layout

Read `references/section-library.md`. Select the order for the project type from step 1.

Override the detector when the evidence is stronger than the heuristic, and write down why. A React component library that depends on `react` is a library, not an app. A Next.js app is an app even if it also has a `bin` field.

Then delete every section whose include rule fails. The landing-page order (star line, before and after) is for skills and for repos the user explicitly wants as a GitHub landing page. Do not add a star line to an ordinary library.

## 4. Apply the design system

Read `references/design-system.md`. Use one palette. The fact sheet suggests it from the project type:

| If the repo is | Palette | Pattern |
| --- | --- | --- |
| A CLI, infra, systems, or devops tool | `harbor` | Dot grid |
| A library, data, science, or education project | `orchard` | Contours |
| An app, design tool, or frontend | `dusk` | Tiles |
| Anything else, or mixed | `ink` | Arcs |

Change it only when the user names a mood, or the repo's own brand color clearly belongs to another palette. Pass the same palette to the banner and badge commands so the hero and the badges match. Do not mix palettes, and do not put text on a color the contrast table does not clear.

## 5. Generate the hero

Write both files into the target repo. Default paths: `assets/readme-banner.svg` and `assets/readme-banner-dark.svg`. If the repo already stores images under `docs/` or `.github/`, use that directory. Do not overwrite an application asset that is already called `banner.svg`.

```bash
python3 "$SKILL_DIR/scripts/generate_banner.py" \
  --name "Exact project name" \
  --tagline "Short true tagline." \
  --eyebrow "Rust CLI" \
  --palette harbor \
  --out "$TARGET/assets/readme-banner.svg" \
  --out-dark "$TARGET/assets/readme-banner-dark.svg"
```

- `--eyebrow` is optional: two or three factual words about what kind of thing this is. Leave it off and the hero shows a short accent rule.
- `--motif arcs|grid|contours|tiles|none` overrides the palette's own pattern.
- `--social assets/social-preview.png` also writes a 1280 by 640 social card. Offer it on a landing-page README, and tell the user to upload it under the repository's Settings, Social preview. GitHub does not read it from the repo.

The generator needs no image tool and no network. Commit the SVG files with the README. Do not inline the SVG, and do not call an image API.

If you changed the palette, rebuild the badge row to match:

```bash
python3 "$SKILL_DIR/scripts/badges.py" "$TARGET" --palette harbor --verify
```

Add `--ci` only when the GitHub repository is public and has a workflow. Add `--github-release` only after you have seen a release. The script prints a refusal list on stderr. Those refusals are decisions, not hints to route around.

## 6. Assemble

Read `references/github-rendering.md` before you write markup.

The header is one `<div align="center">`, written in HTML only, so that nothing in it depends on markdown parsing:

1. The `<picture>` pair. Dark `<source>` first, then light, then `<img>` with `width="100%"` and alt text of the name, a colon, and the tagline.
2. The one-liner, in a `<p>`.
3. The badge HTML, inside a `<p>`.
4. The link row, when the README has five or more sections.
5. The star line, only if step 3 kept it.

Then the sections from step 3, in that order, as markdown:

- Sentence case `##` headings. No second copy of the project name as a `#` heading.
- Install uses a command marked `USE`. Quick start is the shortest path to a result, with the output shown.
- The feature grid is the two-column card grid from the section library, and only when you have at least three real capabilities.
- Config quotes keys you saw. Usage lists flags you saw. Contributing lists commands from the fact sheet.
- Body text stays left aligned.

In Refresh mode, carry over the tutorials, examples, links, and credits you could verify, and keep the author's terms for things. Drop what the repository cannot support: download counts, speed claims, customer logos, badges with no source. The old file is in git history, so write `README.md` and do not also write `README.old.md` unless asked.

## 7. Self-check

Run the linter on the draft. It works offline and knows the rules in the three references.

```bash
python3 "$SKILL_DIR/scripts/lint_readme.py" "$TARGET/README.md"
```

Fix every error. Fix each warning, or be able to say why it is a false positive for this repo.

With network access, also check what GitHub will actually do with the file:

```bash
python3 "$SKILL_DIR/scripts/preview.py" "$TARGET/README.md" --check
```

It posts the README to GitHub's markdown API and reports each tag and attribute GitHub removed. Add `--out preview.html` to get a page that looks like the repository view, with `--theme dark` for the dark hero. Do not commit the preview.

Then check what no script can:

- Every command is marked `USE` on the fact sheet, or is defined in a file you opened.
- Every output shown was produced by running the command, or copied from the repo's tests or docs.
- Every feature cell names something you saw in the code.
- The license section, the license badge, and the license file name the same SPDX id.
- The tagline and the one-liner say different things, and neither contains a word from the "evidence, not adjectives" table in `references/voice.md`.
- Nothing contradicts the fact sheet. No invented users, benchmarks, roadmap, or screenshot.

If an item cannot be made true, delete the sentence. Do not soften it.

## Report

End with a short message to the user:

- The files you wrote
- The palette and layout you chose, in one line
- Each claim you removed from the old README because the repo could not support it, so they can restore what they can back up
- What you left out and what would unlock it: a published package for a version badge, a public repo for a CI badge, a screenshot for a demo
- For a landing-page README, the social preview upload step

In Audit mode the report is the deliverable: errors first, then warnings, each with its line number and the fix.

## Quality bar

The README is done when all of these are true:

- Zero fabricated facts, badges, or metrics.
- It renders on github.com, because it stays inside `references/github-rendering.md` and the linter is clean.
- It is readable on a phone: a 960 by 400 hero, a short badge row, two-column grids, commands that fit.
- Install and usage were taken from the repository, not from memory of similar projects.
- It looks like the design system: one palette, one hero, one badge row, generous space, no emoji spam.
