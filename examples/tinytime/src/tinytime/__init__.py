"""Format a number of seconds as a short duration, and parse it back."""

from __future__ import annotations

import re

__all__ = ["format_duration", "parse_duration"]
__version__ = "0.1.0"

# Largest unit first, so formatting reads "1h 2m" and not "2m 1h".
_UNITS = (("d", 86400), ("h", 3600), ("m", 60), ("s", 1))
_SECONDS = dict(_UNITS)
_TOKEN = re.compile(r"(\d+)\s*([dhms])")


def format_duration(seconds: int) -> str:
    """Return a short duration such as "1m 30s" for a whole number of seconds.

    Units with a zero count are left out, so 3600 is "1h". Zero is "0s".
    Raises TypeError for a non-integer and ValueError for a negative number.
    """
    if isinstance(seconds, bool) or not isinstance(seconds, int):
        raise TypeError("seconds must be an int")
    if seconds < 0:
        raise ValueError("seconds must not be negative")
    if seconds == 0:
        return "0s"
    parts = []
    for suffix, size in _UNITS:
        count, seconds = divmod(seconds, size)
        if count:
            parts.append(f"{count}{suffix}")
    return " ".join(parts)


def parse_duration(text: str) -> int:
    """Return the number of seconds in a duration such as "1h 2m".

    Accepts the units d, h, m, and s, in any order, with or without spaces.
    Raises ValueError for an empty string or for anything it does not recognize.
    """
    cleaned = text.strip().lower()
    if not cleaned:
        raise ValueError("empty duration")
    total = 0
    position = 0
    for match in _TOKEN.finditer(cleaned):
        if cleaned[position : match.start()].strip():
            raise ValueError(f"cannot parse duration: {text!r}")
        total += int(match.group(1)) * _SECONDS[match.group(2)]
        position = match.end()
    if position == 0 or cleaned[position:].strip():
        raise ValueError(f"cannot parse duration: {text!r}")
    return total
