"""Checks on this repository itself: the skill must follow its own rules."""

import re
import unittest
import xml.dom.minidom

from helpers import REPO
from detect_stack import skill_frontmatter
from lint_readme import lint

REQUIRED_TRIGGERS = (
    "generate README",
    "beautiful README",
    "write a README",
    "README for my repo",
    "project documentation",
    "GitHub landing page",
    "repo docs",
    "add badges",
    "hero banner",
)

STEPS = ("Inspect", "Gather", "Choose a layout", "Apply the design system", "Generate the hero", "Assemble", "Self-check")


class SkillFile(unittest.TestCase):
    def setUp(self):
        self.text = (REPO / "SKILL.md").read_text(encoding="utf-8")
        self.fields = skill_frontmatter(REPO)

    def test_name_follows_the_agent_skills_rules(self):
        name = self.fields["name"]
        self.assertEqual(name, "beautiful-readme")
        self.assertRegex(name, r"^[a-z0-9]+(-[a-z0-9]+)*$")
        self.assertLessEqual(len(name), 64)

    def test_description_is_short_enough_and_has_every_trigger(self):
        description = self.fields["description"]
        self.assertLessEqual(len(description), 1024)
        for phrase in REQUIRED_TRIGGERS:
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, description)

    def test_method_has_seven_numbered_steps_in_order(self):
        headings = re.findall(r"^## (\d)\. (.+)$", self.text, flags=re.MULTILINE)
        self.assertEqual(headings, [(str(index), title) for index, title in enumerate(STEPS, start=1)])

    def test_every_file_the_skill_mentions_exists(self):
        mentioned = set(re.findall(r"`((?:references|scripts)/[\w./-]+\.\w+)`", self.text))
        mentioned |= {f"scripts/{name}" for name in re.findall(r"\$SKILL_DIR/scripts/(\w+\.py)", self.text)}
        self.assertTrue(mentioned)
        for relative in sorted(mentioned):
            with self.subTest(file=relative):
                self.assertTrue((REPO / relative).is_file(), f"{relative} is referenced but missing")

    def test_skill_stays_short_enough_to_load_whole(self):
        # Detail belongs in references/, which the agent reads on demand.
        self.assertLess(len(self.text.splitlines()), 500)


class References(unittest.TestCase):
    def test_references_only_point_at_files_that_exist(self):
        for path in sorted((REPO / "references").glob("*.md")):
            text = path.read_text(encoding="utf-8")
            for relative in set(re.findall(r"`((?:references|scripts)/[\w./-]+\.(?:md|py))`", text)):
                with self.subTest(reference=path.name, file=relative):
                    self.assertTrue((REPO / relative).is_file())


class Readmes(unittest.TestCase):
    def assert_clean(self, readme):
        findings = lint(readme.read_text(encoding="utf-8"), readme)
        self.assertEqual([f"{f.line}: [{f.rule}] {f.message}" for f in findings], [])

    def test_showcase_readme_passes_its_own_linter(self):
        self.assert_clean(REPO / "README.md")

    def test_example_readmes_pass_the_linter(self):
        readmes = sorted((REPO / "examples").glob("*/README.md"))
        self.assertGreaterEqual(len(readmes), 2)
        for readme in readmes:
            with self.subTest(example=readme.parent.name):
                self.assert_clean(readme)

    def test_each_example_keeps_its_before(self):
        for directory in sorted(path for path in (REPO / "examples").iterdir() if path.is_dir()):
            with self.subTest(example=directory.name):
                self.assertTrue((directory / "README.before.md").is_file())
                self.assertTrue((directory / "README.md").is_file())


class Assets(unittest.TestCase):
    def test_every_committed_svg_is_well_formed_and_script_free(self):
        svgs = sorted(REPO.glob("assets/**/*.svg")) + sorted(REPO.glob("examples/*/assets/*.svg"))
        self.assertTrue(svgs)
        for path in svgs:
            text = path.read_text(encoding="utf-8")
            if "{{" in text:
                continue  # A template. The generator tests cover those.
            with self.subTest(svg=str(path.relative_to(REPO))):
                xml.dom.minidom.parseString(text.encode("utf-8"))
                for banned in ("<script", "<style", "<foreignObject", "<image"):
                    self.assertNotIn(banned, text)


if __name__ == "__main__":
    unittest.main()
