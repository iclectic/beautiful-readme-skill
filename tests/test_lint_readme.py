import subprocess
import sys
import unittest

from helpers import SCRIPTS, RepoCase
from lint_readme import lint, slugify

GOOD = """
<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/hero.svg">
  <img alt="widget: Resize images from the command line." src="assets/hero.svg" width="100%">
</picture>
<p>widget resizes a folder of images with one command.</p>
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=1A1714&amp;style=flat-square"></a>
</p>
<p><a href="#quick-start">Quick start</a> · <a href="#license">License</a></p>
</div>

## Quick start

```bash
widget resize photos/ --width 800
```

<details>
<summary>What the flags mean</summary>

- `--width` sets the target width.

</details>

## License

MIT. See [LICENSE](LICENSE).
"""

GOOD_FILES = {"assets/hero.svg": "<svg/>", "assets/hero-dark.svg": "<svg/>", "LICENSE": "MIT License\n"}


class LintCase(RepoCase):
    def rules(self, text: str, files: dict[str, str] | None = None) -> set[str]:
        """Lint `text` as README.md in a repo that holds `files`."""
        root = self.make_repo({**(files or {}), "README.md": text})
        readme = root / "README.md"
        return {finding.rule for finding in lint(readme.read_text(encoding="utf-8"), readme)}

    def body(self, extra: str) -> set[str]:
        """The good README with `extra` appended, so only the new rules fire."""
        return self.rules(GOOD + "\n" + extra + "\n", GOOD_FILES)


class CleanReadme(LintCase):
    def test_a_well_formed_readme_has_no_findings(self):
        self.assertEqual(self.rules(GOOD, GOOD_FILES), set())


class Sanitizer(LintCase):
    def test_style_and_script_blocks(self):
        self.assertIn("stripped-tag", self.body("<style>h1 { color: red }</style>"))
        self.assertIn("stripped-tag", self.body("<script>alert(1)</script>"))
        self.assertIn("stripped-tag", self.body('<iframe src="https://example.com"></iframe>'))

    def test_inline_style_and_class(self):
        self.assertIn("stripped-attr", self.body('<p style="color: red">hi</p>'))
        self.assertIn("stripped-attr", self.body('<div class="hero">hi</div>'))

    def test_presentational_tags_are_unwrapped(self):
        self.assertIn("unwrapped-tag", self.body("<center>hi</center>"))
        self.assertIn("unwrapped-tag", self.body('<font color="red">hi</font>'))

    def test_markup_inside_code_is_ignored(self):
        self.assertEqual(self.body('```html\n<style>p { color: red }</style>\n<p class="x">hi</p>\n```'), set())
        self.assertEqual(self.body("Do not use `<style>` or `<script>`."), set())

    def test_unclosed_fence(self):
        self.assertIn("fence-unclosed", self.body("```bash\nwidget --help"))

    def test_markdown_inside_an_html_block(self):
        self.assertIn("markdown-in-html", self.body('<div align="center">\n**Bold** here\n</div>'))
        self.assertNotIn("markdown-in-html", self.body('<div align="center">\n\n**Bold** here\n\n</div>'))


class Images(LintCase):
    def test_missing_and_weak_alt_text(self):
        self.assertIn("img-alt-missing", self.body('<img src="assets/hero.svg" width="100%">'))
        self.assertIn("img-alt-weak", self.body('<img alt="banner" src="assets/hero.svg" width="100%">'))
        self.assertIn("img-alt-weak", self.body("![image](assets/hero.svg)"))

    def test_missing_file(self):
        self.assertIn("missing-file", self.body('<img alt="The settings page." src="assets/nope.png" width="600">'))
        self.assertIn("missing-file", self.body("See [the guide](docs/guide.md)."))

    def test_data_uri_and_fixed_width(self):
        self.assertIn("img-data-uri", self.body('<img alt="A red dot on white." src="data:image/png;base64,AAAA">'))
        self.assertIn("img-fixed-width", self.body('<img alt="The settings page." src="assets/hero.svg" width="1400">'))

    def test_picture_needs_reachable_sources_and_a_fallback(self):
        dead_source = (
            '<picture>\n  <source srcset="assets/hero.svg">\n'
            '  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">\n'
            '  <img alt="widget: Resize images." src="assets/hero.svg" width="100%">\n</picture>'
        )
        self.assertIn("picture-order", self.body(dead_source))
        no_img = '<picture>\n  <source media="(prefers-color-scheme: dark)" srcset="assets/hero-dark.svg">\n</picture>'
        self.assertIn("picture-no-img", self.body(no_img))


class Badges(LintCase):
    def badge(self, url: str, alt: str = "A fact") -> str:
        return f'<a href="LICENSE"><img alt="{alt}" src="{url}"></a>'

    def test_vanity_counters(self):
        self.assertIn("badge-vanity", self.body(self.badge("https://img.shields.io/github/stars/acme/widget?style=flat-square", "Stars")))
        self.assertIn("badge-vanity", self.body(self.badge("https://img.shields.io/npm/dm/widget?style=flat-square", "Downloads")))

    def test_hand_typed_metrics(self):
        url = "https://img.shields.io/badge/coverage-100%25-brightgreen?style=flat-square"
        self.assertIn("badge-fake-metric", self.body(self.badge(url, "Coverage: 100%")))

    def test_hand_typed_version(self):
        url = "https://img.shields.io/static/v1?label=version&message=1.2.3&color=1A1714&style=flat-square"
        self.assertIn("badge-static-version", self.body(self.badge(url, "Version 1.2.3")))

    def test_style_must_be_flat_square(self):
        url = "https://img.shields.io/static/v1?label=license&message=MIT&style=for-the-badge"
        # Next to the flat-square badge in the header, the row is mixed.
        self.assertIn("badge-style-mixed", self.body(self.badge(url, "License: MIT")))
        self.assertIn("badge-style", self.rules(self.badge(url, "License: MIT") + "\n", {"LICENSE": "MIT License\n"}))

    def test_other_badge_hosts(self):
        self.assertIn("badge-host", self.body(self.badge("https://badgen.net/npm/v/widget", "npm version")))

    def test_too_many_badges(self):
        row = "\n".join(
            self.badge(f"https://img.shields.io/static/v1?label=k{n}&message=v&color=1A1714&style=flat-square", f"Fact {n}")
            for n in range(8)
        )
        self.assertIn("badge-count", self.body(f"<p>\n{row}\n</p>"))


class Typography(LintCase):
    def test_second_h1(self):
        self.assertIn("multiple-h1", self.rules("# One\n\ntext\n\n# Two\n\ntext\n"))

    def test_skipped_level(self):
        self.assertIn("heading-skip", self.body("#### Too deep"))

    def test_heading_emoji_punctuation_and_case(self):
        self.assertIn("heading-emoji", self.body("## \U0001F680 Launch"))
        self.assertIn("heading-punctuation", self.body("## How it works:"))
        self.assertIn("heading-case", self.body("## Getting Started With The Tool"))
        self.assertNotIn("heading-case", self.body("## Usage with GitHub Actions"))

    def test_emoji_budget(self):
        self.assertIn("emoji-count", self.body("Fast \U0001F680 and fun \U0001F389."))
        self.assertNotIn("emoji-count", self.body("\u2B50 Star this repo."))

    def test_hype_is_a_warning(self):
        root = self.make_repo({**GOOD_FILES, "README.md": GOOD + "\nA blazing fast, battle-tested tool.\n"})
        findings = lint((root / "README.md").read_text(encoding="utf-8"), root / "README.md")
        hype = [finding for finding in findings if finding.rule == "hype"]
        self.assertTrue(hype)
        self.assertTrue(all(finding.level == "warning" for finding in hype))

    def test_wide_table_and_wide_code(self):
        self.assertIn("table-wide", self.body("| a | b | c | d | e |\n| --- | --- | --- | --- | --- |\n| 1 | 2 | 3 | 4 | 5 |"))
        self.assertIn("code-wide", self.body("```bash\n" + "widget " + "--flag value " * 12 + "\n```"))


class LinksAndPlaceholders(LintCase):
    def test_anchor_must_match_a_heading(self):
        self.assertIn("anchor-missing", self.body("Jump to [config](#configuration)."))
        self.assertNotIn("anchor-missing", self.body("Jump to [the start](#quick-start)."))

    def test_slugs_match_github(self):
        self.assertEqual(slugify("Quick start"), "quick-start")
        self.assertEqual(slugify("API & options"), "api--options")
        self.assertEqual(slugify("What's `new`?"), "whats-new")

    def test_placeholders(self):
        self.assertIn("placeholder", self.body("Clone https://github.com/your-username/widget to begin."))
        self.assertIn("placeholder", self.body("[Stars](https://star-history.com/#OWNER/REPO)"))
        self.assertIn("placeholder", self.body("TODO: write this section."))
        self.assertNotIn("placeholder", self.body("```bash\ngrep TODO src/\n```"))


class CommandLine(RepoCase):
    def run_lint(self, *args: str):
        return subprocess.run([sys.executable, str(SCRIPTS / "lint_readme.py"), *args], capture_output=True, text=True)

    def test_exit_codes(self):
        root = self.make_repo({**GOOD_FILES, "README.md": GOOD, "BAD.md": GOOD + "\n<style>p{}</style>\n", "WARN.md": GOOD + "\nA powerful tool.\n"})
        self.assertEqual(self.run_lint(str(root / "README.md")).returncode, 0)
        self.assertEqual(self.run_lint(str(root / "BAD.md")).returncode, 1)
        self.assertEqual(self.run_lint(str(root / "WARN.md")).returncode, 0)
        self.assertEqual(self.run_lint(str(root / "WARN.md"), "--strict").returncode, 1)
        self.assertEqual(self.run_lint(str(root / "missing.md")).returncode, 2)


if __name__ == "__main__":
    unittest.main()
