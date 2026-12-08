## What changed

## Why

## Checks

- [ ] `python3 -m unittest discover -s tests` passes
- [ ] `python3 scripts/common.py --check` passes, if a color changed
- [ ] `python3 scripts/lint_readme.py --strict README.md examples/*/README.md` passes
- [ ] A new rendering rule was checked against GitHub (`python3 scripts/preview.py FILE --check`), and the pull request says what GitHub returned
- [ ] No new dependency. The scripts use the Python standard library only.
