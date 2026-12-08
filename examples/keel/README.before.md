> Sample input for beautiful-readme. keel is fictional. The after file may use only the facts in this file.

# keel

cli tool written in rust. tails a log file and filters lines by a substring.

    cargo install keel
    keel tail app.log --contains ERROR

it can also follow with -f, like tail -f. config is optional via a .keel.toml with a default contains pattern. mit license. built with rust 1.74.
