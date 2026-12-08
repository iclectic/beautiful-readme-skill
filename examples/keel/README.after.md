<!--
  Sample output. keel is fictional. Every claim is taken from README.before.md.
  The crates.io badge is omitted because this sample crate is not published.
-->

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="keel — Tail a log and keep the lines that matter." src="assets/banner.svg" width="100%">
</picture>
<p>A Rust CLI that tails a log file and prints the lines that contain a substring.</p>
<p>
  <a href="#license"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=102124&amp;style=flat-square"></a>
  <img alt="Primary language: Rust" src="https://img.shields.io/static/v1?label=language&amp;message=Rust&amp;color=102124&amp;style=flat-square">
</p>
</div>

## Install

```bash
cargo install keel
```

Built with Rust 1.74.

## Quickstart

```bash
keel tail app.log --contains ERROR
```

## Usage

| Command | What it does |
| --- | --- |
| `keel tail <file> --contains <text>` | Print lines from the file that include the substring. |
| `keel tail <file> -f` | Keep reading as the file grows, the way `tail -f` does. |

## Config

Optional. A `.keel.toml` in the working directory sets a default `contains` pattern.

## License

MIT.
