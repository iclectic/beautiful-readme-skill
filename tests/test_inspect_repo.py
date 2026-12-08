import subprocess
import sys
import unittest

from helpers import MIT_TEXT, SCRIPTS, RepoCase, git_config
from inspect_repo import gather, suggest_eyebrow, to_markdown

RUST_CLI = {
    "Cargo.toml": '[package]\nname = "logsift"\nversion = "0.1.0"\nedition = "2021"\nrust-version = "1.74"\n'
    'description = "Tail a log file and keep the lines that contain a substring."\nlicense = "MIT"\n',
    "src/main.rs": "fn main() {}\n#[cfg(test)]\nmod tests { #[test] fn ok() {} }\n",
    "LICENSE": MIT_TEXT,
}


def verdict(value: str):
    return lambda root: {"verdict": value, "ecosystem": "crates", "advice": "Advice text."}


class FactSheet(RepoCase):
    def test_offline_sheet_marks_registry_commands_unverified(self):
        facts = gather(self.make_repo(RUST_CLI))
        status = {hint["command"]: hint["status"] for hint in facts["install"]}
        self.assertEqual(status["cargo install --path ."], "usable")
        self.assertEqual(status["cargo install logsift"], "unverified")
        self.assertIsNone(facts["registry"])
        self.assertIn("UNVERIFIED: `cargo install logsift`", to_markdown(facts))

    def test_unpublished_package_is_refused(self):
        facts = gather(self.make_repo(RUST_CLI), verify=True, checker=verdict("not-published"))
        status = {hint["command"]: hint["status"] for hint in facts["install"]}
        self.assertEqual(status["cargo install logsift"], "refused")
        self.assertNotIn("version", [badge["kind"] for badge in facts["badges"]["badges"]])
        sheet = to_markdown(facts)
        self.assertIn("DO NOT USE: `cargo install logsift`", sheet)
        self.assertIn("USE: `cargo install --path .`", sheet)

    def test_confirmed_package_unlocks_the_command_and_the_badge(self):
        facts = gather(self.make_repo(RUST_CLI), verify=True, checker=verdict("confirmed"))
        status = {hint["command"]: hint["status"] for hint in facts["install"]}
        self.assertEqual(status["cargo install logsift"], "usable")
        self.assertIn("version", [badge["kind"] for badge in facts["badges"]["badges"]])

    def test_identity_and_suggestions(self):
        facts = gather(self.make_repo(RUST_CLI))
        self.assertEqual(facts["name"], "logsift")
        self.assertEqual(facts["version"], "0.1.0")
        self.assertEqual(facts["suggest"], {"palette": "harbor", "motif": "grid", "eyebrow": "Rust CLI"})
        self.assertEqual(facts["unknown"], [])
        sheet = to_markdown(facts)
        self.assertIn("- License: MIT (from LICENSE)", sheet)
        self.assertIn("- Requires: rust version 1.74", sheet)
        self.assertIn("- test: `cargo test`", sheet)

    def test_palette_override_recolors_the_badges(self):
        facts = gather(self.make_repo(RUST_CLI), palette="dusk")
        self.assertEqual(facts["suggest"]["palette"], "dusk")
        self.assertIn("color=1A1722", facts["badges"]["html"])

    def test_unknowns_are_listed_not_guessed(self):
        facts = gather(self.make_repo({"notes.txt": "hello\n"}))
        unknown = " ".join(facts["unknown"])
        for phrase in ("one-line description", "license", "install or run", "usage example", "project type"):
            with self.subTest(phrase=phrase):
                self.assertIn(phrase, unknown)
        self.assertEqual(facts["name_source"], "directory name")

    def test_template_descriptions_count_as_missing(self):
        root = self.make_repo({"pyproject.toml": '[project]\nname = "x"\nversion = "0.1.0"\ndescription = "Add your description here"\n', "x.py": "A = 1\n"})
        self.assertIsNone(gather(root)["description"])

    def test_remote_is_shown_without_credentials(self):
        files = {**RUST_CLI, ".git/config": git_config("https://x-access-token:ghs_secret@github.com/acme/logsift.git")}
        sheet = to_markdown(gather(self.make_repo(files)))
        self.assertIn("- Repository: github.com/acme/logsift", sheet)
        self.assertNotIn("ghs_secret", sheet)

    def test_eyebrow_by_type(self):
        self.assertEqual(suggest_eyebrow({"project_type": "skill"}), "Agent skill")
        self.assertEqual(suggest_eyebrow({"project_type": "library", "primary_language": "Python"}), "Python library")
        self.assertEqual(suggest_eyebrow({"project_type": "app", "framework": "Next.js", "primary_language": "TypeScript"}), "Next.js app")
        self.assertIsNone(suggest_eyebrow({"project_type": "unknown", "primary_language": "Python"}))

    def test_cli_runs_offline(self):
        root = self.make_repo(RUST_CLI)
        result = subprocess.run([sys.executable, str(SCRIPTS / "inspect_repo.py"), str(root)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(result.stdout.startswith("# Fact sheet: logsift"))


if __name__ == "__main__":
    unittest.main()
