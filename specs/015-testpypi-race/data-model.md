# Data model: A release's walk waits until what it published can be installed

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

No configuration field and no emission changes. What this feature
defines are the release tooling's own notions.

## The release's package set

What `cs-image-system[all]==<version>` resolves to at a release: the
umbrella, every workspace package at its version, every SDK library at
its, and every family released elsewhere at the exact version the
release pinned (D1).

## Installable (one answer)

| Field | Meaning |
| --- | --- |
| requirement | one or more requirement strings (`cs-image-system[all]==0.1.15.dev1`, `cs-image-system-tofu-roots==0.2.4`) |
| answer | yes (exit 0), no (exit 1, with the resolver's reason), unasked (exit 2, the index did not answer) |
| asked | afresh: no cached page, no cached wheel |

## The waits

| Who | Asks | Every | At most | Then |
| --- | --- | --- | --- | --- |
| the release-take (D1) | the package set | 30 s | 60 min | two yes answers in a row: the take; the bound: refused, naming the reason, the release done |
| an isolated run (D2) | one SDK library, `--no-deps` | once | — | yes: from the index (an install that then cannot find it is treated as no); no or unasked: this checkout's build, said, when it is the build's version, otherwise that end refused by name |
| the `starters` job, a final release | the package set | 30 s | 60 min | two yes answers in a row: the starters published; the bound: failed, naming the reason |
| the take (D3) | its own install | 30 s | 10 min | success: as today; the bound: refused with the installer's last lines, nothing changed |
