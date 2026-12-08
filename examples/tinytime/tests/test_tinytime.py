import pytest

import tinytime


@pytest.mark.parametrize(
    ("seconds", "expected"),
    [(0, "0s"), (59, "59s"), (90, "1m 30s"), (3600, "1h"), (3720, "1h 2m"), (90061, "1d 1h 1m 1s")],
)
def test_format_duration(seconds, expected):
    assert tinytime.format_duration(seconds) == expected


@pytest.mark.parametrize(
    ("text", "expected"),
    [("1h 2m", 3720), ("90s", 90), ("1m30s", 90), (" 2D ", 172800), ("1h 1h", 7200)],
)
def test_parse_duration(text, expected):
    assert tinytime.parse_duration(text) == expected


@pytest.mark.parametrize("seconds", [1, 61, 3661, 86399, 90061])
def test_round_trip(seconds):
    assert tinytime.parse_duration(tinytime.format_duration(seconds)) == seconds


@pytest.mark.parametrize("text", ["", "soon", "1x", "h", "1h later"])
def test_parse_rejects_garbage(text):
    with pytest.raises(ValueError):
        tinytime.parse_duration(text)


def test_format_rejects_bad_input():
    with pytest.raises(ValueError):
        tinytime.format_duration(-1)
    with pytest.raises(TypeError):
        tinytime.format_duration(1.5)
