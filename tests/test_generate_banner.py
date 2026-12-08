import re
import subprocess
import sys
import tempfile
import unittest
import xml.dom.minidom
from pathlib import Path

from helpers import REPO, SCRIPTS
from common import MOTIFS, PALETTES
from generate_banner import HERO, SOCIAL, fit_name, generate, render, tagline_size, wrap_tagline

LIGHT = (REPO / "assets" / "banner-template.svg").read_text(encoding="utf-8")
DARK = (REPO / "assets" / "banner-template-dark.svg").read_text(encoding="utf-8")
LEFTOVER = re.compile(r"\{\{[A-Z0-9_]+\}\}")


def parse(svg: str):
    return xml.dom.minidom.parseString(svg.encode("utf-8"))


class HeroOutput(unittest.TestCase):
    def test_every_palette_and_motif_is_well_formed(self):
        for palette in PALETTES:
            for motif in MOTIFS:
                with self.subTest(palette=palette, motif=motif):
                    light, dark = generate("demo", "A short true tagline.", palette, LIGHT, DARK, motif=motif)
                    for svg in (light, dark):
                        self.assertIsNone(LEFTOVER.search(svg))
                        root = parse(svg).documentElement
                        self.assertEqual(root.getAttribute("viewBox"), "0 0 960 400")

    def test_text_is_escaped(self):
        light, _ = generate("R&D <kit>", 'Parse "A & B" safely.', "ink", LIGHT, DARK)
        self.assertIn("R&amp;D &lt;kit&gt;", light)
        self.assertNotIn("<kit>", light)
        parse(light)

    def test_colors_come_from_the_palette(self):
        light, dark = generate("demo", "Tagline.", "harbor", LIGHT, DARK)
        self.assertIn(PALETTES["harbor"]["light"]["ink"], light)
        self.assertIn(PALETTES["harbor"]["dark"]["ink"], dark)
        self.assertNotIn(PALETTES["ink"]["light"]["ink"], light)

    def test_nothing_github_would_strip(self):
        light, dark = generate("demo", "Tagline.", "dusk", LIGHT, DARK, eyebrow="Next.js app")
        for svg in (light, dark):
            for banned in ("<style", "<script", "<foreignObject", "<image", "@font-face", "href="):
                self.assertNotIn(banned, svg)

    def test_eyebrow_replaces_the_rule_and_is_uppercased(self):
        plain, _ = generate("demo", "Tagline.", "ink", LIGHT, DARK)
        labelled, _ = generate("demo", "Tagline.", "ink", LIGHT, DARK, eyebrow="Rust CLI")
        self.assertNotIn("RUST CLI", plain)
        self.assertIn(">RUST CLI</text>", labelled)
        self.assertIn('letter-spacing="3.2"', labelled)

    def test_accessible_title_and_description(self):
        light, _ = generate("tinytime", "Format durations.", "orchard", LIGHT, DARK)
        document = parse(light)
        self.assertEqual(document.getElementsByTagName("title")[0].firstChild.data, "tinytime")
        self.assertEqual(document.getElementsByTagName("desc")[0].firstChild.data, "Format durations.")

    def test_output_is_deterministic(self):
        first = generate("demo", "Tagline.", "ink", LIGHT, DARK, eyebrow="Agent skill")
        second = generate("demo", "Tagline.", "ink", LIGHT, DARK, eyebrow="Agent skill")
        self.assertEqual(first, second)

    def test_social_card_is_1280_by_640(self):
        svg = render(LIGHT, SOCIAL, "demo", "Tagline.", "ink", "light")
        self.assertEqual(parse(svg).documentElement.getAttribute("viewBox"), "0 0 1280 640")

    def test_unknown_palette_and_motif_are_rejected(self):
        with self.assertRaises(SystemExit):
            render(LIGHT, HERO, "demo", "Tagline.", "neon", "light")
        with self.assertRaises(SystemExit):
            render(LIGHT, HERO, "demo", "Tagline.", "ink", "light", motif="sparkles")

    def test_template_with_a_missing_token_fails(self):
        with self.assertRaises(SystemExit):
            render(LIGHT.replace("{{TAGLINE}}", ""), HERO, "demo", "Tagline.", "ink", "light")


class Typography(unittest.TestCase):
    def test_name_size_steps_down_with_length(self):
        self.assertEqual(fit_name("tinytime", HERO), 72)
        self.assertEqual(fit_name("beautiful-readme", HERO), 64)
        self.assertLess(fit_name("a-very-long-project-name-here", HERO), 64)

    def test_a_sentence_is_not_a_name(self):
        with self.assertRaises(SystemExit):
            fit_name("x" * 80, HERO)

    def test_short_tagline_stays_on_one_line(self):
        tagline = "Keep the log lines that matter."
        self.assertEqual(tagline_size(tagline, HERO), 34)
        self.assertEqual(wrap_tagline(tagline, 34, HERO), [tagline])

    def test_long_tagline_wraps_to_two_balanced_lines(self):
        tagline = "Generate a GitHub README that is designed, accurate, and grounded in the code."
        size = tagline_size(tagline, HERO)
        self.assertEqual(size, 30)
        lines = wrap_tagline(tagline, size, HERO)
        self.assertEqual(len(lines), 2)
        self.assertEqual(" ".join(lines), tagline)
        self.assertLess(abs(len(lines[0]) - len(lines[1])), 20)

    def test_a_third_line_is_refused(self):
        with self.assertRaises(SystemExit):
            wrap_tagline("word " * 60, 30, HERO)


class CommandLine(unittest.TestCase):
    def test_cli_writes_both_files(self):
        with tempfile.TemporaryDirectory() as directory:
            out = Path(directory) / "assets" / "hero.svg"
            out_dark = Path(directory) / "assets" / "hero-dark.svg"
            result = subprocess.run(
                [sys.executable, str(SCRIPTS / "generate_banner.py"), "--name", "demo", "--tagline", "Tagline.",
                 "--palette", "orchard", "--out", str(out), "--out-dark", str(out_dark)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            parse(out.read_text(encoding="utf-8"))
            parse(out_dark.read_text(encoding="utf-8"))

    def test_committed_heroes_are_reproducible(self):
        # The banners in assets/ must be what the generator writes today.
        light, dark = generate("beautiful-readme", "Write READMEs that are designed and true.", "ink", LIGHT, DARK, eyebrow="Agent skill")
        self.assertEqual((REPO / "assets" / "banner.svg").read_text(encoding="utf-8"), light)
        self.assertEqual((REPO / "assets" / "banner-dark.svg").read_text(encoding="utf-8"), dark)


if __name__ == "__main__":
    unittest.main()
