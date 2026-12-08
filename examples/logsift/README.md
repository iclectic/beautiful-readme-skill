<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme-banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/readme-banner.svg">
  <img alt="logsift: Keep the log lines that contain a substring." src="assets/readme-banner.svg" width="100%">
</picture>
<p>logsift reads a file once or follows it as it grows, and matches with or without regard to case. One binary, no dependencies.</p>
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=102124&amp;style=flat-square"></a>
  <a href="src/main.rs"><img alt="Primary language: Rust" src="https://img.shields.io/static/v1?label=language&amp;message=Rust&amp;color=102124&amp;style=flat-square"></a>
</p>
<p>
  <a href="#install">Install</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#config">Config</a>
</p>
</div>

## Install

Requires Rust 1.74 or newer. From a checkout of this repository:

```bash
cargo install --path .
```

## Quick start

Say `app.log` holds these five lines:

```text
07:41:02 INFO  listening on :8080
07:41:15 ERROR disk full on /var/data
07:41:16 WARN  retrying write in 5s
07:41:21 error write failed
07:41:30 ERROR gave up after 3 tries
```

Print the lines that contain `ERROR`:

```bash
logsift app.log --contains ERROR
```

```text
07:41:15 ERROR disk full on /var/data
07:41:30 ERROR gave up after 3 tries
```

## Usage

```text
logsift <FILE> [OPTIONS]
```

| Option | What it does |
| --- | --- |
| `-c`, `--contains <TEXT>` | Keep lines that contain `TEXT`. |
| `-i`, `--ignore-case` | Match without regard to case. |
| `-f`, `--follow` | Keep reading as the file grows, like `tail -f`. |
| `-h`, `--help` | Print the help. |
| `-V`, `--version` | Print the version. |

Add `-i` to ignore case. The lowercase `error` line now matches too:

```bash
logsift app.log --contains error --ignore-case
```

```text
07:41:15 ERROR disk full on /var/data
07:41:21 error write failed
07:41:30 ERROR gave up after 3 tries
```

Add `-f` to follow the file. logsift prints the lines that match so far, then each new match as it is written. Stop it with <kbd>Ctrl</kbd> + <kbd>C</kbd>.

```bash
logsift app.log --contains ERROR --follow
```

logsift exits with 0 on success, 1 when it cannot read the file or has no pattern, and 2 when an argument is wrong.

## Config

Optional. A `.logsift.toml` in the working directory sets the default pattern.

```toml
contains = "ERROR"
```

With that file in place, `logsift app.log` prints the same two lines as the quick start. `--contains` on the command line wins over the file.

## Contributing

logsift is one file, `src/main.rs`, with its tests at the bottom. Run them before you change anything, and again after:

```bash
cargo test
```

## License

MIT. See [LICENSE](LICENSE).
