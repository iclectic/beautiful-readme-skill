# tinytime

python library for time stuff. it can format durations and parse a few strings. super fast!!

install:

    pip install tinytime

usage:

    import tinytime
    print(tinytime.format_duration(90))  # 1m 30s
    print(tinytime.parse_duration("1h 2m"))  # 3720

tests are in tests/. mit license i think. TODO: add badges and docs
