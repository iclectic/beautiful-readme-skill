<div align="center">
<picture>
  <source media="(prefers-color-scheme: dark)" srcset="assets/readme-banner-dark.svg">
  <source media="(prefers-color-scheme: light)" srcset="assets/readme-banner.svg">
  <img alt="tinytime: Format durations, and parse them back." src="assets/readme-banner.svg" width="100%">
</picture>
<p>tinytime formats a whole number of seconds as a short duration such as <code>1m 30s</code>, and parses a duration such as <code>1h 2m</code> back into seconds. Two functions, no dependencies.</p>
<p>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/static/v1?label=license&amp;message=MIT&amp;color=172016&amp;style=flat-square"></a>
  <a href="src/tinytime/__init__.py"><img alt="Primary language: Python" src="https://img.shields.io/static/v1?label=language&amp;message=Python&amp;color=172016&amp;style=flat-square"></a>
</p>
<p>
  <a href="#install">Install</a> ·
  <a href="#quick-start">Quick start</a> ·
  <a href="#usage">Usage</a> ·
  <a href="#api">API</a>
</p>
</div>

## Features

<table>
<tr>
<td width="50%" valign="top">

**Two functions**<br>
`format_duration` and `parse_duration`. Parsing what `format_duration` returns gives the same number of seconds back.

</td>
<td width="50%" valign="top">

**No dependencies**<br>
`pyproject.toml` lists none, and the package imports only `re` from the standard library.

</td>
</tr>
<tr>
<td width="50%" valign="top">

**Units in any order**<br>
`parse_duration` reads `d`, `h`, `m`, and `s` in any order, in either case, with or without spaces.

</td>
<td width="50%" valign="top">

**Errors for bad input**<br>
Text that is not a duration raises `ValueError`, and so does a negative number of seconds. A non-integer raises `TypeError`.

</td>
</tr>
</table>

## Install

tinytime needs Python 3.9 or newer. From a checkout of this repository:

```bash
pip install -e .
```

## Quick start

```python
import tinytime

print(tinytime.format_duration(90))     # 1m 30s
print(tinytime.format_duration(90061))  # 1d 1h 1m 1s
```

## Usage

`parse_duration` goes the other way and returns seconds. A repeated unit adds up.

```python
import tinytime

print(tinytime.parse_duration("1h 2m"))  # 3720
print(tinytime.parse_duration("1m30s"))  # 90
print(tinytime.parse_duration(" 2D "))   # 172800
print(tinytime.parse_duration("1h 1h"))  # 7200
```

Text that is not a duration raises `ValueError`.

```python
import tinytime

tinytime.parse_duration("1h later")
# ValueError: cannot parse duration: '1h later'
```

## API

The package exports two functions.

| Function | Returns | Raises |
| --- | --- | --- |
| `format_duration(seconds)` | A string such as `1h 2m`. Units with a zero count are left out, and zero is `0s`. | `TypeError` for a non-integer, `ValueError` for a negative number |
| `parse_duration(text)` | The number of seconds, as an `int`. | `ValueError` for an empty string, or for text it does not recognize |

## Contributing

Tests are in `tests/`. Install the `test` extra, then run pytest from the repository root.

```bash
pip install -e ".[test]"
pytest
```

## License

MIT. See [LICENSE](LICENSE).
