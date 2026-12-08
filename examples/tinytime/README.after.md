<!--
  Sample output. tinytime is fictional. Every claim is taken from README.before.md.
  The PyPI version badge is omitted because this sample package is not published.
-->

<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/banner.svg">
  <img alt="tinytime — Format durations, and parse them back." src="assets/banner.svg" width="100%">
</picture>
<p>Turn a number of seconds into a short duration, and turn that text back into seconds.</p>
<p>
  <a href="#license"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=172016&amp;style=flat-square"></a>
  <img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&amp;message=Python&amp;color=172016&amp;style=flat-square">
</p>
</div>

## Features

| | |
| --- | --- |
| **Format** | `format_duration(90)` returns `1m 30s`. |
| **Parse** | `parse_duration("1h 2m")` returns `3720`. |
| **Runtime** | Python 3.9 or newer. |

## Install

```bash
pip install tinytime
```

## Quickstart

```python
import tinytime

print(tinytime.format_duration(90))
print(tinytime.parse_duration("1h 2m"))
```

## Tests

Tests live in `tests/`.

```bash
pytest
```

## Contributing

Contributions are welcome.

## License

MIT.
