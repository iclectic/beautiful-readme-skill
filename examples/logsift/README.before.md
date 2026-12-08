# logsift

cli tool written in rust. tails a log file and filters lines by a substring. blazing fast, used by lots of teams

    cargo install logsift
    logsift app.log --contains ERROR

it can also follow with -f like tail -f, and -i ignores case. config is optional, put a default pattern in .logsift.toml. mit license.
