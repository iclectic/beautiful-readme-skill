import unittest

import helpers  # noqa: F401 - puts scripts/ on the path
from common import (
    DARK_GLOW_OPACITY,
    GRAPHIC_ROLES,
    MOTIFS,
    PALETTES,
    TEXT_ROLES,
    badge_color,
    blend,
    check_palettes,
    contrast_ratio,
    html_attr,
    relative_luminance,
    text_backgrounds,
    xml_escape,
)


class ContrastMath(unittest.TestCase):
    def test_black_on_white_is_21(self):
        self.assertAlmostEqual(contrast_ratio("#000000", "#FFFFFF"), 21.0, places=2)

    def test_ratio_is_symmetric(self):
        self.assertAlmostEqual(contrast_ratio("#1A1714", "#EBE4D6"), contrast_ratio("#EBE4D6", "#1A1714"))

    def test_worked_example_from_the_design_system(self):
        # references/design-system.md walks through this pair by hand.
        self.assertAlmostEqual(relative_luminance("#1A1714"), 0.00883, places=4)
        self.assertAlmostEqual(relative_luminance("#EBE4D6"), 0.78004, places=4)
        self.assertAlmostEqual(contrast_ratio("#1A1714", "#EBE4D6"), 14.11, places=2)

    def test_blend_endpoints(self):
        self.assertEqual(blend("#FFFFFF", "#000000", 0.0).upper(), "#000000")
        self.assertEqual(blend("#FFFFFF", "#000000", 1.0).upper(), "#FFFFFF")


class Palettes(unittest.TestCase):
    def test_four_palettes_pass(self):
        self.assertEqual(sorted(PALETTES), ["dusk", "harbor", "ink", "orchard"])
        self.assertEqual(check_palettes(), [])

    def test_every_text_role_clears_aa_on_every_surface(self):
        for name, palette in PALETTES.items():
            for scheme in ("light", "dark"):
                colors = palette[scheme]
                for label, background in text_backgrounds(colors, scheme):
                    for role in TEXT_ROLES:
                        with self.subTest(palette=name, scheme=scheme, role=role, surface=label):
                            self.assertGreaterEqual(contrast_ratio(colors[role], background), 4.5)
                    for role in GRAPHIC_ROLES:
                        with self.subTest(palette=name, scheme=scheme, role=role, surface=label):
                            self.assertGreaterEqual(contrast_ratio(colors[role], background), 3.0)

    def test_dark_surfaces_include_the_glow(self):
        colors = PALETTES["ink"]["dark"]
        surfaces = dict(text_backgrounds(colors, "dark"))
        self.assertEqual(surfaces["bg1+glow"].upper(), blend(colors["accent"], colors["bg1"], DARK_GLOW_OPACITY).upper())
        self.assertNotIn("bg1+glow", dict(text_backgrounds(PALETTES["ink"]["light"], "light")))

    def test_each_palette_names_a_known_pattern(self):
        for name, palette in PALETTES.items():
            with self.subTest(palette=name):
                self.assertIn(palette["pattern"], MOTIFS)

    def test_badge_color_is_the_light_ink_without_hash(self):
        self.assertEqual(badge_color("ink"), "1A1714")
        self.assertEqual(badge_color("harbor"), "102124")

    def test_white_badge_text_is_readable_on_every_badge_color(self):
        for name in PALETTES:
            with self.subTest(palette=name):
                self.assertGreaterEqual(contrast_ratio("#FFFFFF", "#" + badge_color(name)), 4.5)

    def test_xml_escape(self):
        self.assertEqual(xml_escape("a & b < c > d"), "a &amp; b &lt; c &gt; d")
        self.assertEqual(html_attr('say "hi" & go'), "say &quot;hi&quot; &amp; go")


if __name__ == "__main__":
    unittest.main()
