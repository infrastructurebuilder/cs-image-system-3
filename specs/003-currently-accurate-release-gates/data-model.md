# Data model: Release gates that cannot report a pass they did not earn

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

Redone 2026-12-01. No record or field of the system's configuration
changes, and nothing the system emits. What this feature defines are the
release tooling's own records.

## Leg (a check)

One row of the leg table in [scripts/release.py](../../scripts/release.py),
the one source; `just full-test-legs list` prints it (research R2).

| Field | Meaning | Rule |
| --- | --- | --- |
| `name` | the leg's name, as the recipe it runs (`test-mods`, `dry-run-all`) | unique; an exclusion may name it |
| `needs` | its prerequisites: none, `docker`, `reference` | asked once per run, before the first leg |
| `command` | what it runs, through the script's `run` callable | its exit status is its verdict |
| `strict` | whether it runs pytest under the strict session | an all-skipped leg fails |

The table, in run order (D1 keeps the Podman legs out):

| Leg | Needs |
| --- | --- |
| `dev-pin-resolves` | none (the network) |
| `test-cloud-starters` | none (the network) |
| `test-quickstart` | `docker` |
| `test-docker-live` | `docker` |
| `test-mods` | `docker`, `reference` |
| `test-posix-accounts` | `docker` |
| `test-bake-steps` | `docker` |
| `runner-image` | `docker` |
| `test-docker-bake` | `docker` |
| `test-docker-cycle` | `docker` |
| `dry-run-all` | `reference` |
| `state-query-strict` | `reference` |

## Prerequisite

| Name | Asked by | Fails when, said as |
| --- | --- | --- |
| `docker` | `docker info` | the daemon does not answer |
| `reference` | the configuration at `config_root`, its load, `just preflight` | no configuration; it does not load; a session absent or expired (named) (research R5) |
| `podman-service` | `CSIS_PODMAN_HOST` set (`just test-podman` only) | unset |
| `podman-desktop` | `scripts/podman-machine-host` exits 0 (`just test-podman` only) | no machine, or a stopped one (its exit and reason quoted) |

## Exclusion

A name the caller wrote after `without=`: a leg's or a prerequisite's
(which excludes every leg that needs it). Validation: an unknown name is
refused before any leg runs. Nothing in the environment creates one
(FR-003). `release` and `release-take` refuse the word (FR-006).

## Run summary (the verdict)

| Field | Meaning |
| --- | --- |
| `ran` | the legs that ran, each with its exit status |
| `excluded` | the legs left out by an exclusion |
| `failed` | the legs that failed, and the legs a missing prerequisite stopped |
| `result` | `passed`, `passed WITH EXCLUSIONS`, or `FAILED` |

The last line and the exit status are in
[contracts/full-test-verdict.md](contracts/full-test-verdict.md).

## Release record

The tag's message (research R9): `release <version>`; a `gate:` line
naming the gate and, for `--full`, how many legs ran and that none was
excluded, and the modification-test evidence; `fully proven: full-test`
under `--full` (read by the advisory).

## Expected run

A CI run a release should have started (research R11).

| Field | Meaning |
| --- | --- |
| `workflow` | the workflow file (`ci.yml`, `publish.yml`, `ci-from-scratch.yml`) |
| `ref` | the branch or tag |
| `commit` | the commit it runs on |
| `state` | pending, running, passed, failed, or never started |

State transitions: pending → running → passed or failed; pending → never
started, five minutes after another of the release's runs in the same
repository started (the release's own `after release` commit carries
`main`'s and `develop`'s runs, so the commit alone would miss it), or
at the timeout. The run judged is the newest for the commit and ref,
pushed or dispatched.

## Starter publication

Per template repository: `done` (it holds the tag on the tree this
release builds), `published`, or refused (it holds the tag on another
tree) (research R12).
