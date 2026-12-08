import unittest
from pathlib import Path

import helpers  # noqa: F401 - puts scripts/ on the path
from preview import build_page, force_theme, sanitizer_report

PICTURE = (
    '<picture>'
    '<source media="(prefers-color-scheme: dark)" srcset="a-dark.svg">'
    '<source media="(prefers-color-scheme: light)" srcset="a.svg">'
    '<img alt="demo: Tagline." src="a.svg" width="100%">'
    '</picture>'
)


class SanitizerReport(unittest.TestCase):
    """These feed the report the HTML GitHub returned for each source."""

    def test_identical_markup_reports_nothing(self):
        source = '<div align="center">\n<p>hello</p>\n</div>\n'
        rendered = '<div align="center">\n<p>hello</p>\n</div>'
        self.assertEqual(sanitizer_report(source, rendered), [])

    def test_removed_attribute(self):
        source = '<p style="color: red" align="center">hello</p>\n'
        rendered = '<p align="center">hello</p>'
        notes = sanitizer_report(source, rendered)
        self.assertEqual(len(notes), 1)
        self.assertIn('style="color: red"', notes[0])
        self.assertIn("did not survive", notes[0])

    def test_removed_and_escaped_tags(self):
        source = "<style>p { color: red }</style>\n\n<form><input></form>\n"
        rendered = "<p>&lt;style&gt;p { color: red }&lt;/style&gt;</p>"
        notes = " ".join(sanitizer_report(source, rendered))
        self.assertIn("<style>: 1 of 1 printed as literal text", notes)
        self.assertIn("<form>: 1 of 1 removed", notes)

    def test_markdown_left_literal_inside_html(self):
        source = '<div align="center">\n**Bold** text\n</div>\n'
        rendered = '<div align="center">\n**Bold** text\n</div>'
        self.assertTrue(any("Markdown shown literally" in note for note in sanitizer_report(source, rendered)))

    def test_tags_inside_code_fences_are_not_expected(self):
        source = "```html\n<style>p{}</style>\n```\n"
        rendered = '<div class="highlight"><pre>&lt;style&gt;p{}&lt;/style&gt;</pre></div>'
        self.assertEqual(sanitizer_report(source, rendered), [])


class PreviewPage(unittest.TestCase):
    def test_force_theme_keeps_only_the_chosen_source(self):
        dark = force_theme(PICTURE, "dark")
        self.assertIn("a-dark.svg", dark)
        self.assertNotIn('srcset="a.svg"', dark)
        self.assertIn('media="all"', dark)
        light = force_theme(PICTURE, "light")
        self.assertNotIn("a-dark.svg", light)

    def test_page_resolves_relative_images_from_the_readme_directory(self):
        readme = Path("/tmp/example-project/README.md")
        page = build_page("<p>hi</p>", readme, "light")
        self.assertIn("<base href=", page)
        self.assertIn("/tmp/example-project/", page)
        self.assertIn("markdown-body", page)
        self.assertIn("<p>hi</p>", page)


if __name__ == "__main__":
    unittest.main()
