# Rxp

A tabletop role-playing system where everything is an entity: a container of characteristics that hold Resources. The rules are kept in a separate document; this repository holds the simulator that tests them.

`fast/` is the engine, in Rust:

    cargo test --release --manifest-path fast/Cargo.toml

`fast/tests/reference/` holds games played by this engine under the rules of 2 January 2027. They are the check for any new version: the same questions have to give the same answers.

The earlier Python version, its trials and all their results are on the branch `archive-python-2027-01-02`.
