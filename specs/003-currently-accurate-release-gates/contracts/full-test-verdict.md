# Contract: what `full-test` says, and its exit

**Feature**: [spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Redone 2026-12-01.

## The commands

| Command | Runs |
| --- | --- |
| `just full-test [without=<name>]...` | `just test`, then the legs |
| `just full-test-legs [without=<name>]...` | the legs alone |
| `just full-test-legs list` | prints the leg table: name, needs, in run order |
| `just test-podman [without=<name>]...` | the two Podman legs (D1), in no gate |
| `just fixture-live [without=docker]` | as today; without docker it fails unless excluded |

`<name>` is a leg's or a prerequisite's (`docker`, `reference`); an
unknown name is refused before anything runs, exit 2.

## What it prints

- Before the first leg: one line per prerequisite asked, and, for one
  missing and not excluded, the legs it stops and why.
- One line per leg as it starts, and `FAILED <leg>` when it fails.
- The last line, one of:

| Last line | Exit |
| --- | --- |
| `full-test: passed (N legs ran)` | 0 |
| `full-test: passed WITH EXCLUSIONS (N ran, E excluded: <names>)` | 0 |
| `full-test: FAILED (N ran, F failed: <names>; E excluded)` | 1 |

There is no `SKIPPED` line and no skip that passes.

## `just test`

Its pytest run takes the strict session: a skipped or uncollected test
fails it. The container tests are not collected by it; their legs run
them.
