import unittest

from helpers import MIT_TEXT, RepoCase, git_config
from badges import MAX_BADGES, build, static_badge_url

PYTHON_LIBRARY = {
    "pyproject.toml": '[project]\nname = "widget"\nversion = "0.1.0"\ndependencies = ["click>=8"]\n',
    "src/widget/__init__.py": "VALUE = 1\n",
    "LICENSE": MIT_TEXT,
}


def verdict(value: str):
    return lambda root: {"verdict": value, "advice": "Use the local install command."}


class BadgeRow(RepoCase):
    def kinds(self, result: dict) -> list[str]:
        return [item["kind"] for item in result["badges"]]

    def test_default_row_is_license_and_language_only(self):
        result = build(self.make_repo(PYTHON_LIBRARY))
        self.assertEqual(self.kinds(result), ["license", "language"])
        self.assertTrue(any(note.startswith("version: omitted") for note in result["refused"]))

    def test_every_badge_is_flat_square_shields_with_alt_text(self):
        result = build(self.make_repo(PYTHON_LIBRARY), palette="orchard")
        for item in result["badges"]:
            with self.subTest(kind=item["kind"]):
                self.assertTrue(item["src"].startswith("https://img.shields.io/"))
                self.assertIn("style=flat-square", item["src"])
                self.assertIn("color=172016", item["src"])
                self.assertTrue(item["alt"])
        self.assertNotIn("&style", result["html"].replace("&amp;style", ""))

    def test_version_badge_needs_a_confirmed_registry_verdict(self):
        root = self.make_repo(PYTHON_LIBRARY)
        for value in ("not-published", "name-taken", "unverified", "unknown", "private"):
            with self.subTest(verdict=value):
                result = build(root, verify=True, checker=verdict(value))
                self.assertNotIn("version", self.kinds(result))
                self.assertTrue(any(value in note for note in result["refused"]))
        confirmed = build(root, verify=True, checker=verdict("confirmed"))
        self.assertIn("version", self.kinds(confirmed))
        version = next(item for item in confirmed["badges"] if item["kind"] == "version")
        self.assertIn("img.shields.io/pypi/v/widget", version["src"])

    def test_argument_parsers_are_not_frameworks(self):
        self.assertNotIn("framework", self.kinds(build(self.make_repo(PYTHON_LIBRARY))))

    def test_framework_badge_for_a_real_framework(self):
        root = self.make_repo({
            "package.json": '{"name": "shop", "private": true, "dependencies": {"next": "15.0.0", "react": "19.0.0"}}',
            "app/page.tsx": "export default function Page() { return null }\n",
        })
        result = build(root)
        framework = next(item for item in result["badges"] if item["kind"] == "framework")
        self.assertEqual(framework["alt"], "Framework: Next.js")

    def test_no_license_means_no_license_badge(self):
        files = {key: value for key, value in PYTHON_LIBRARY.items() if key != "LICENSE"}
        result = build(self.make_repo(files))
        self.assertNotIn("license", self.kinds(result))
        self.assertTrue(any(note.startswith("license:") for note in result["refused"]))

    def test_ci_badge_needs_a_github_remote_and_the_flag(self):
        files = {**PYTHON_LIBRARY, ".github/workflows/ci.yml": "name: CI\non: push\n"}
        no_remote = build(self.make_repo(files), ci=True)
        self.assertNotIn("ci", self.kinds(no_remote))

        with_remote = {**files, ".git/config": git_config("git@github.com:acme/widget.git")}
        without_flag = build(self.make_repo(with_remote))
        self.assertNotIn("ci", self.kinds(without_flag))
        self.assertTrue(any("Pass --ci" in note for note in without_flag["refused"]))

        result = build(self.make_repo(with_remote), ci=True)
        badge = next(item for item in result["badges"] if item["kind"] == "ci")
        self.assertIn("/acme/widget/ci.yml", badge["src"])
        # The status color carries the meaning, so the palette color is not forced.
        self.assertNotIn("color=", badge["src"])

    def test_two_workflows_get_no_ci_badge(self):
        files = {
            **PYTHON_LIBRARY,
            ".github/workflows/ci.yml": "name: CI\non: push\n",
            ".github/workflows/release.yml": "name: Release\non: push\n",
            ".git/config": git_config("git@github.com:acme/widget.git"),
        }
        result = build(self.make_repo(files), ci=True)
        self.assertNotIn("ci", self.kinds(result))
        self.assertTrue(any("more than one" in note for note in result["refused"]))

    def test_vanity_and_coverage_are_always_refused(self):
        result = build(self.make_repo(PYTHON_LIBRARY))
        text = " ".join(result["refused"])
        self.assertIn("coverage: never emitted", text)
        self.assertIn("stars and downloads: never emitted", text)
        for item in result["badges"]:
            self.assertNotRegex(item["src"], r"stars|downloads|coverage|forks")

    def test_row_never_exceeds_the_ceiling(self):
        files = {
            "package.json": '{"name": "shop", "version": "1.0.0", "dependencies": {"next": "15.0.0"}}',
            "app/page.tsx": "export default function Page() { return null }\n",
            "SKILL.md": "---\nname: shop\ndescription: x\n---\n",
            "LICENSE": MIT_TEXT,
            ".github/workflows/ci.yml": "name: CI\non: push\n",
            ".git/config": git_config("git@github.com:acme/shop.git"),
        }
        result = build(self.make_repo(files), published=True, ci=True, github_release=True)
        self.assertLessEqual(len(result["badges"]), MAX_BADGES)

    def test_static_url_escapes_the_message(self):
        url = static_badge_url("license", "BSD 3-Clause & more", "1A1714")
        self.assertIn("message=BSD+3-Clause+%26+more", url.replace("%20", "+"))


if __name__ == "__main__":
    unittest.main()
