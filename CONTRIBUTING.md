# Contributing

Thanks for looking. This skill has one promise: the README it writes is designed, and every line in it is true. A change is welcome when it makes either half of that stronger.

## Set up

There is nothing to install. The scripts and the tests use the Python standard library (3.11 or newer).

```bash
python3 -m unittest discover -s tests
python3 scripts/common.py --check
python3 scripts/lint_readme.py --strict README.md examples/*/README.md
```

To try your checkout as a live skill, symlink it into your agent's skills directory:

```bash
./install.sh --link
```

## Where things live

| Path | What it is |
| --- | --- |
| `SKILL.md` | The seven-step method the agent follows. Keep it short. Detail goes in `references/`. |
| `references/` | The design system, the section catalog, the GitHub rendering rules, and the voice guide. |
| `scripts/` | Helpers the agent runs. Each one prints `--help`. |
| `assets/` | The two banner templates, plus this repository's own hero and screenshots. |
| `examples/` | Two small working projects, each with the README it started with and the README the skill wrote. |
| `tests/` | `unittest` suite. It never touches the network. |

## Rules for changes

**A rendering rule needs evidence.** Before you write "GitHub strips X" in `references/github-rendering.md` or add a lint rule for it, check it: put the markup in a file and run `python3 scripts/preview.py FILE --check`. Say what GitHub returned in the pull request. One rule in the first version of this file was wrong because it was written from memory.

**A color needs to pass.** Palettes live in `scripts/common.py`. `python3 scripts/common.py --check` fails when a text color drops under 4.5:1 on any surface the hero puts under text. Update the tables in `references/design-system.md` from `python3 scripts/common.py --report`.

**A script stays dependency-free.** Standard library only, so the skill runs anywhere Python does and never asks an agent to `pip install`. Scripts that use the network (`check_published.py`, `preview.py`) take the fetch function as a parameter, and the tests inject a fake.

**The generator refuses instead of guessing.** A new badge, install command, or section needs an include rule that names the file it reads. If the evidence is missing, the output is nothing, and the refusal says why.

**Banners are reproducible.** If you change a template or the generator, regenerate this repository's hero. A test compares the committed files with fresh output.

```bash
python3 scripts/generate_banner.py --name "beautiful-readme" \
  --tagline "Write READMEs that are designed and true." \
  --eyebrow "Agent skill" --palette ink \
  --out assets/banner.svg --out-dark assets/banner-dark.svg \
  --social assets/social-preview.png
```

## Ideas that fit

- A detector for an ecosystem it does not know yet (Maven, Gradle, .NET, Swift, Elixir), with a fixture test
- A lint rule for a README mistake you have seen in the wild, with a test and the GitHub evidence
- A fifth palette, with its contrast rows
- A section for the catalog, with an include rule that can fail

## Ideas that do not

- Stars, downloads, or coverage badges
- Anything that calls an image-generation service
- A dependency
