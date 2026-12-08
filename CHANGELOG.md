# Changelog

## 1.1.0

The skill now checks its own work.

### Added

- `scripts/inspect_repo.py`: one command that prints a fact sheet for a repository, with each install command marked `USE` or `DO NOT USE`.
- `scripts/check_published.py`: asks npm, PyPI, crates.io, or the Go module proxy whether the project is published under its manifest name, and whether the registry entry points back at this repository. A registry install command or a version badge needs a `confirmed` verdict.
- `scripts/lint_readme.py`: an offline linter for GitHub rendering, badges, headings, links, placeholders, and unverifiable claims.
- `scripts/preview.py`: renders a README through GitHub's markdown API, reports what the sanitizer removed, and writes a page that looks like the repository view in light or dark.
- Hero: four corner patterns (`arcs`, `grid`, `contours`, `tiles`), an optional eyebrow label, a rounded frame with a hairline border, and a 1280 by 640 social card (`--social`).
- Three modes in `SKILL.md`: Generate, Refresh, and Audit.
- `references/voice.md`: how to write the tagline, the one-liner, and the feature cells.
- Section catalog: card grid, link row, callout, FAQ, and a monorepo order.
- Detection: git remote (with credentials removed), Go modules, workspaces, existing media, and the commands a repo defines.
- `install.sh`, a `unittest` suite, and a CI workflow.
- The showcase README: rendered before-and-after pages for both examples, a palette gallery, and a social preview card.

### Changed

- The examples are now two small working projects. Their READMEs were written by running the skill on them.
- The contrast check covers the glow behind the wordmark on the dark hero.
- The CI badge keeps its status color.
- Sample and fixture directories no longer count toward the primary language.

### Fixed

- `references/github-rendering.md` said a blank line inside the centered `<div>` breaks the layout. It does not. A blank line is what lets markdown inside an HTML block be parsed. Every rule in that file is now checked against GitHub's markdown API.
- LGPL and AGPL license files were reported as GPL-3.0, and BSD-2-Clause as BSD-3-Clause.
- The first examples printed `pip install` and `cargo install` commands for packages that were never published. One of the names belonged to an unrelated crate.
- The design system gave the wrong text sizes for the hero on a phone.

## 1.0.0

First version: `SKILL.md`, the design system, the section library, the GitHub rendering reference, banner templates, and the detection, manifest, badge, and banner scripts.
