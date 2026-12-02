# Contract: the release, its record, its finish, the watcher and the starters

**Feature**: [spec.md](../spec.md) | **Data model**: [../data-model.md](../data-model.md)

Redone 2026-12-01 against the release of specification 013 (TestPyPI
until 1.0; the tag's push publishes; the lighter check or `--full`).

## `just release <target> [--full] [yes]` and `just release-take <target> [--full] [main] [yes]`

Unchanged: the words they accept, the order of the probes, the advisory
(constitution 1.3.0), the gate (the lighter check, or `full-test` with
`--full`), the bump, the tag pushed by name.

Changed:

| Moment | Today | After |
| --- | --- | --- |
| A word it does not know, `without=...` included | refused by name, exit 2 | the same, tested for both commands and for the probes |
| After the gate, before the bump | TestPyPI asked again | TestPyPI, **and** the remote fetched again (moved: refused, the checkout returned); with `--full`, the reference's preflight and its minutes again; for `release-take`, the reference's preflight in either form |
| `--full`'s evidence | `meta-state/mod-tests.yaml` exists | the leg runner reports `test-mods` ran in this gate |
| The minutes left, unreadable | `SESSIONS_OK`, nothing refused | refused under `--full`, naming the probe |
| The tag's message | `release V` (+ `fully proven: full-test`) | `release V`, a `gate:` line naming the gate and, for `--full`, the legs run and none excluded, then `fully proven: full-test` as before |
| A push after the tag fails | `ENDING_FAILED` with a `&&` chain "by hand" | `ENDING_FAILED` names `just release-finish V` and says whether the tag is up (or that origin could not be asked) |
| Restoring the released families' ranges fails after the tag | the whole ending as a `&&` chain "by hand" | the restore steps left, by hand, then `just release-finish V` |
| A failure between the bump and the tag | git's error | the commands that return the checkout are named; none is run |

## `just release-finish <version>`

A subcommand of `scripts/release.py` (no new script). Pushes `main` and
`v<version>` by name, moves `develop` to `main` and pushes it, syncs the
venv; each step is skipped when already done, so it is safe to run
again. Refuses when `v<version>` does not exist locally.

## `just release-watch <version>`

| Case | Today | After |
| --- | --- | --- |
| An expected run that does not exist | `NEVER STARTED` at the timeout (60 minutes) | `NEVER STARTED` five minutes after another of the release's runs in the same repository started (its start time, as `gh` reports it), said once, with `gh workflow run <file> --ref <ref>` (`-f mode=record` for the configuration's `main`); a repository where nothing started still waits for the timeout |
| A run started by hand on the same commit and ref | taken only when no push run exists | the newest run, pushed or dispatched, is judged |
| Publish never started | delete and push the tag again | `gh workflow run publish.yml --ref v<version>` (Publish takes a dispatch on a `v*` tag) |

## `just publish-starters [yes]`

| Case | Today | After |
| --- | --- | --- |
| A repository already holds `v<version>` on this release's tree | every repository refused, nothing pushed | that one reported `done`, the others published |
| A repository holds `v<version>` on another tree | (the same refusal) | that one refused by name, nothing pushed |
| Where it pushes | `https://github.com/<repo>.git` | `${STARTER_REMOTE_BASE:-https://github.com/}<repo>.git` |
