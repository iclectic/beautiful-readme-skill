import unittest
import urllib.error

from helpers import RepoCase, git_config
from check_published import check, go_escape, repo_key


def registry(answers: dict[str, tuple[int, dict | None]]):
    """A fake registry. Records every URL it is asked for."""
    calls: list[str] = []

    def fetch(url: str):
        calls.append(url)
        return answers.get(url, (404, None))

    fetch.calls = calls
    return fetch


class RepoKeys(unittest.TestCase):
    def test_all_spellings_reduce_to_one_key(self):
        for url in (
            "https://github.com/Acme/Widget",
            "https://github.com/acme/widget.git",
            "git+https://github.com/acme/widget.git",
            "git@github.com:acme/widget.git",
            "ssh://git@github.com/acme/widget.git",
            "https://www.github.com/acme/widget/tree/main/packages/x",
            "github.com/acme/widget",
            {"type": "git", "url": "git+https://github.com/acme/widget.git"},
        ):
            with self.subTest(url=url):
                self.assertEqual(repo_key(url), "github.com/acme/widget")

    def test_non_repositories_have_no_key(self):
        for url in (None, "", "https://example.com", 42):
            with self.subTest(url=url):
                self.assertIsNone(repo_key(url))

    def test_go_module_escaping(self):
        self.assertEqual(go_escape("github.com/BurntSushi/toml"), "github.com/!burnt!sushi/toml")


class Verdicts(RepoCase):
    PYPROJECT = '[project]\nname = "widget"\nversion = "0.1.0"\n'
    PYPI_URL = "https://pypi.org/pypi/widget/json"

    def python_repo(self, remote: str | None = "https://github.com/acme/widget.git"):
        files = {"pyproject.toml": self.PYPROJECT}
        if remote:
            files[".git/config"] = git_config(remote)
        return self.make_repo(files)

    def pypi(self, source_url: str | None):
        urls = {"Source": source_url} if source_url else {}
        return registry({self.PYPI_URL: (200, {"info": {"version": "2.3.1", "project_urls": urls}})})

    def test_confirmed_when_the_registry_points_at_this_repo(self):
        report = check(self.python_repo(), fetch=self.pypi("https://github.com/acme/widget"))
        self.assertEqual(report["verdict"], "confirmed")
        self.assertEqual(report["latest"], "2.3.1")

    def test_name_taken_when_the_registry_points_elsewhere(self):
        report = check(self.python_repo(), fetch=self.pypi("https://github.com/someone-else/widget"))
        self.assertEqual(report["verdict"], "name-taken")
        self.assertIn("Do not print", report["advice"])

    def test_unverified_when_nothing_links_the_two(self):
        self.assertEqual(check(self.python_repo(), fetch=self.pypi(None))["verdict"], "unverified")
        self.assertEqual(check(self.python_repo(remote=None), fetch=self.pypi("https://github.com/acme/widget"))["verdict"], "unverified")

    def test_not_published_on_404(self):
        fetch = registry({})
        report = check(self.python_repo(), fetch=fetch)
        self.assertEqual(report["verdict"], "not-published")
        self.assertEqual(fetch.calls, [self.PYPI_URL])

    def test_unknown_when_the_registry_is_unreachable_or_broken(self):
        def offline(url):
            raise urllib.error.URLError("no route to host")

        self.assertEqual(check(self.python_repo(), fetch=offline)["verdict"], "unknown")
        self.assertEqual(check(self.python_repo(), fetch=registry({self.PYPI_URL: (503, None)}))["verdict"], "unknown")

    def test_private_package_is_never_looked_up(self):
        root = self.make_repo({"package.json": '{"name": "shop", "private": true}'})
        fetch = registry({})
        self.assertEqual(check(root, fetch=fetch)["verdict"], "private")
        self.assertEqual(fetch.calls, [])

    def test_no_manifest(self):
        self.assertEqual(check(self.make_repo({"main.py": "print(1)\n"}), fetch=registry({}))["verdict"], "no-manifest")

    def test_npm_scoped_name_and_repository_object(self):
        root = self.make_repo({
            "package.json": '{"name": "@acme/widget", "version": "1.0.0", "repository": "github:acme/widget"}',
            ".git/config": git_config("git@github.com:acme/widget.git"),
        })
        fetch = registry({
            "https://registry.npmjs.org/@acme%2Fwidget": (200, {
                "dist-tags": {"latest": "1.2.0"},
                "repository": {"type": "git", "url": "git+https://github.com/acme/widget.git"},
            })
        })
        report = check(root, fetch=fetch)
        self.assertEqual(report["verdict"], "confirmed", fetch.calls)
        self.assertEqual(report["latest"], "1.2.0")

    def test_crates_lookup(self):
        root = self.make_repo({
            "Cargo.toml": '[package]\nname = "keel"\nversion = "0.1.0"\n',
            ".git/config": git_config("https://github.com/acme/keel.git"),
        })
        fetch = registry({
            "https://crates.io/api/v1/crates/keel": (200, {"crate": {"max_stable_version": "0.3.0", "repository": "https://github.com/aaronfriel/keel"}})
        })
        # The case that motivated this script: the name belongs to another project.
        self.assertEqual(check(root, fetch=fetch)["verdict"], "name-taken")

    def test_go_module_is_confirmed_by_the_proxy(self):
        root = self.make_repo({"go.mod": "module github.com/Acme/widget\n\ngo 1.22\n", "main.go": "package main\nfunc main() {}\n"})
        fetch = registry({"https://proxy.golang.org/github.com/!acme/widget/@latest": (200, {"Version": "v1.4.0"})})
        report = check(root, fetch=fetch)
        self.assertEqual(report["verdict"], "confirmed")
        self.assertEqual(report["latest"], "v1.4.0")


if __name__ == "__main__":
    unittest.main()
