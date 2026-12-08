> Sample input for beautiful-readme. tinytime is fictional. The after file may use only the facts in this file.

# tinytime

python library for time stuff. it can format durations and parse a few strings.

90 seconds becomes 1m 30s. "1h 2m" becomes 3720 seconds.

install:

    pip install tinytime

usage:

    import tinytime
    print(tinytime.format_duration(90))  # 1m 30s
    print(tinytime.parse_duration("1h 2m"))  # 3720

python 3.9 or newer. tests are in tests/ and you run them with pytest. mit license. contributions welcome i guess.
