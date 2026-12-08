import unittest

from helpers import MIT_TEXT, RepoCase, git_config
from detect_stack import detect, parse_remote_url, sniff_license


class LicenseSniffing(RepoCase):
    CASES = {
        "MIT": MIT_TEXT,
        "Apache-2.0": "                                 Apache License\n                           Version 2.0, January 2004\n",
        "GPL-3.0": "                    GNU GENERAL PUBLIC LICENSE\n                       Version 3, 29 June 2007\n",
        "GPL-2.0": "                    GNU GENERAL PUBLIC LICENSE\n                       Version 2, June 1991\n",
        # These two mention the GPL in their bodies and used to be misread as GPL-3.0.
        "LGPL-3.0": "                   GNU LESSER GENERAL PUBLIC LICENSE\n                       Version 3, 29 June 2007\n\n"
        "This version of the GNU Lesser General Public License incorporates the terms of the GNU General Public License\n",
        "AGPL-3.0": "                    GNU AFFERO GENERAL PUBLIC LICENSE\n                       Version 3, 19 November 2007\n\n"
        "based on the GNU General Public License\n",
        "MPL-2.0": "Mozilla Public License Version 2.0\n==================================\n",
        "BSD-3-Clause": "BSD 3-Clause License\n\nRedistribution and use in source and binary forms, with or without\n"
        "modification, are permitted provided that the following conditions are met:\n"
        "3. Neither the name of the copyright holder nor the names of its contributors may be used\n",
        "BSD-2-Clause": "BSD 2-Clause License\n\nRedistribution and use in source and binary forms, with or without\n"
        "modification, are permitted provided that the following conditions are met:\n",
        "ISC": "ISC License\n\nPermission to use, copy, modify, and/or distribute this software for any purpose\n",
        "Unlicense": "This is free and unencumbered software released into the public domain.\n",
    }

    def test_each_family_is_named_from_its_own_text(self):
        for spdx, text in self.CASES.items():
            with self.subTest(spdx=spdx):
                root = self.make_repo({})
                (root / "LICENSE").write_text(text, encoding="utf-8")
                self.assertEqual(sniff_license(root)["spdx"], spdx)

    def test_no_license_file(self):
        self.assertIsNone(sniff_license(self.make_repo({"main.py": "print(1)\n"})))

    def test_unrecognized_text_is_reported_without_a_guess(self):
        root = self.make_repo({"LICENSE": "You may look at this code on Tuesdays.\n"})
        found = sniff_license(root)
        self.assertEqual(found["file"], "LICENSE")
        self.assertIsNone(found["spdx"])


class RemoteParsing(unittest.TestCase):
    def test_https_ssh_and_scp_forms(self):
        for url in (
            "https://github.com/acme/widget.git",
            "https://github.com/acme/widget",
            "git@github.com:acme/widget.git",
            "ssh://git@github.com/acme/widget.git",
        ):
            with self.subTest(url=url):
                parsed = parse_remote_url(url)
                self.assertEqual((parsed["host"], parsed["owner"], parsed["repo"]), ("github.com", "acme", "widget"))
                self.assertTrue(parsed["github"])

    def test_credentials_never_survive(self):
        parsed = parse_remote_url("https://user:s3cret-token@github.com/acme/widget.git")
        self.assertNotIn("s3cret-token", repr(parsed))
        self.assertEqual(parsed["owner"], "acme")

    def test_other_hosts_are_not_github(self):
        parsed = parse_remote_url("https://gitlab.com/acme/widget.git")
        self.assertFalse(parsed["github"])


class Detection(RepoCase):
    def test_python_library(self):
        root = self.make_repo({
            "pyproject.toml": """
                [project]
                name = "tinytime"
                version = "0.1.0"
                description = "Format durations."
                [project.optional-dependencies]
                test = ["pytest>=7"]
            """,
            "src/tinytime/__init__.py": "def format_duration(seconds):\n    return str(seconds)\n",
            "tests/test_tinytime.py": "def test_ok():\n    assert True\n",
            "LICENSE": MIT_TEXT,
        })
        info = detect(root)
        self.assertEqual(info["primary_language"], "Python")
        self.assertEqual(info["project_type"], "library")
        self.assertEqual(info["license"]["spdx"], "MIT")
        self.assertIsNone(info["repository"])
        commands = {hint["command"]: hint["confidence"] for hint in info["install_hints"]}
        self.assertEqual(commands["pip install -e ."], "high")
        self.assertEqual(commands["pip install tinytime"], "low")
        self.assertIn("pytest", [command["command"] for command in info["commands"]])

    def test_rust_cli(self):
        root = self.make_repo({
            "Cargo.toml": '[package]\nname = "logsift"\nversion = "0.1.0"\nedition = "2021"\n',
            "src/main.rs": "fn main() {}\n#[cfg(test)]\nmod tests { #[test] fn ok() {} }\n",
        })
        info = detect(root)
        self.assertEqual(info["primary_language"], "Rust")
        self.assertEqual(info["project_type"], "cli")
        self.assertIn("src/main.rs", info["entry_points"])
        commands = {hint["command"]: hint["confidence"] for hint in info["install_hints"]}
        self.assertEqual(commands["cargo install --path ."], "high")
        self.assertEqual(commands["cargo install logsift"], "low")

    def test_next_app_uses_the_lockfile_package_manager(self):
        root = self.make_repo({
            "package.json": """
                {"name": "shop", "private": true,
                 "scripts": {"dev": "next dev", "build": "next build", "test": "vitest"},
                 "dependencies": {"next": "15.0.0", "react": "19.0.0"}}
            """,
            "pnpm-lock.yaml": "lockfileVersion: '9.0'\n",
            "app/page.tsx": "export default function Page() { return null }\n",
        })
        info = detect(root)
        self.assertEqual(info["project_type"], "app")
        self.assertEqual(info["framework"], "Next.js")
        self.assertEqual(info["primary_language"], "TypeScript")
        self.assertIn("pnpm install", [hint["command"] for hint in info["install_hints"]])
        self.assertIn("pnpm dev", [command["command"] for command in info["commands"]])
        self.assertNotIn("npm install shop", [hint["command"] for hint in info["install_hints"]])

    def test_go_cli(self):
        root = self.make_repo({
            "go.mod": "module github.com/acme/widget\n\ngo 1.22\n",
            "main.go": "package main\n\nfunc main() {}\n",
        })
        info = detect(root)
        self.assertEqual(info["primary_language"], "Go")
        self.assertEqual(info["project_type"], "cli")

    def test_skill_repo(self):
        root = self.make_repo({
            "SKILL.md": "---\nname: tidy-notes\ndescription: >\n  Tidy up notes.\n  Use when asked.\n---\n\n# Tidy notes\n",
            "scripts/run.py": "print(1)\n",
        })
        info = detect(root)
        self.assertEqual(info["project_type"], "skill")
        self.assertEqual(info["skill_name"], "tidy-notes")
        self.assertEqual(info["skill_description"], "Tidy up notes. Use when asked.")

    def test_empty_repo_is_unknown(self):
        info = detect(self.make_repo({"notes.txt": "hello\n"}))
        self.assertEqual(info["project_type"], "unknown")
        self.assertIsNone(info["primary_language"])
        self.assertEqual(info["install_hints"], [])

    def test_sample_projects_do_not_decide_the_language(self):
        root = self.make_repo({
            "src/lib.rs": "pub fn one() -> u8 { 1 }\n",
            "Cargo.toml": '[package]\nname = "one"\nversion = "0.1.0"\n',
            "examples/a.py": "print(1)\n",
            "examples/b.py": "print(2)\n",
            "examples/c.py": "print(3)\n",
        })
        self.assertEqual(detect(root)["primary_language"], "Rust")

    def test_vendored_directories_are_skipped(self):
        root = self.make_repo({
            "index.js": "module.exports = 1\n",
            "package.json": '{"name": "one", "version": "1.0.0", "main": "index.js"}',
            "node_modules/dep/a.ts": "export {}\n",
            "node_modules/dep/b.ts": "export {}\n",
        })
        self.assertEqual(detect(root)["primary_language"], "JavaScript")

    def test_git_remote_is_read_without_credentials(self):
        root = self.make_repo({
            ".git/config": git_config("https://x-access-token:ghs_secret@github.com/acme/widget.git"),
            "main.py": "print(1)\n",
        })
        info = detect(root)
        self.assertEqual(info["repository"]["owner"], "acme")
        self.assertEqual(info["repository"]["repo"], "widget")
        self.assertNotIn("ghs_secret", repr(info))

    def test_existing_readme_and_media_are_summarized(self):
        root = self.make_repo({
            "README.md": "# Widget\n\nA thing.\n\n## Usage\n\n![shot](docs/shot.png)\n",
            "docs/shot.png": "not really a png",
            "main.py": "print(1)\n",
        })
        info = detect(root)
        self.assertEqual(info["readme"]["file"], "README.md")
        self.assertEqual(info["readme"]["headings"], 2)
        self.assertEqual(info["readme"]["images"], 1)
        self.assertIn("docs/shot.png", info["media"])

    def test_ci_workflows_are_listed(self):
        root = self.make_repo({".github/workflows/ci.yml": "name: CI\non: push\n", "main.py": "print(1)\n"})
        self.assertEqual(detect(root)["ci"], [".github/workflows/ci.yml"])


if __name__ == "__main__":
    unittest.main()
