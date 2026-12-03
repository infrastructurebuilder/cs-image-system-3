# Contract: is it installable now?

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md)

## `scripts/index-knows --installable [--no-deps] <requirement>...`

| Exit | Meaning | Says |
| --- | --- | --- |
| 0 | the installer, asked afresh, resolves every requirement | nothing |
| 1 | it does not | the resolver's reason (its `cause:` line, or its last lines) |
| 2 | the index could not be asked | the error |

It installs nothing; it asks with the index form every install of a
release uses and with no cache. The existing form, `index-knows <simple
url> <project> <version>` (is it listed?), is unchanged; the release's
refusal of a version the index already knows still uses it.

## Who asks it

| Caller | Requirement | On no |
| --- | --- | --- |
| `release.py` release-take | `cs-image-system[all]==<version>` | asks again in 30 s; the take only after two yes answers in a row; refused at 60 min with the reason |
| `scripts/isolated-run` | `--no-deps <sdk library>==<version>` for a version the page lists | this checkout's build, said ("listed but not yet installable"), when that version is the build's; otherwise the run refuses that end of the range by name; and an install from the index that cannot find the version is treated the same way (T027) |
| `scripts/release-watch` (FR-010) | `cs-image-system[all]==<version>`, asked once | asks the listed form: listed, its own "listed but not installable" verdict with the installer's reason; not listed, that the index lacks it; on exit 2, that TestPyPI could not be asked; "what it published is there" only on yes |
| `.github/workflows/publish.yml` `starters` (a final release), through `just wait-installable <version>` (the release-take's own wait, `release.py wait-installable`) | `cs-image-system[all]==<version>` | the same wait: asks again in 30 s; `just publish-starters` only after two yes answers in a row; fails at 60 min naming the reason (T028) |

## The take (the skeleton's recipe, its own repository)

Not a caller (it cannot reach this script): its install is retried
every 30 s for 10 min; at the bound it refuses, nothing changed, with
the installer's last lines. Its index form and `--refresh` are the same.
