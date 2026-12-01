# Quickstart: proving the feature

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) |
**Contracts**: [contracts/](contracts/)

Redone 2026-12-01. Each step is a command that passes or fails. Nothing
is published, pushed or applied until step 9. Every box runs on your
local machine in a shell at this repository's root, on the feature
branch `feature/003-currently-accurate-release-gates` (or `develop` once
it is merged).

## What each step proves

| Step | Proves | Spec |
| --- | --- | --- |
| 1 | The leg runner: a missing prerequisite fails, an exclusion by name passes and says so, the three counts | Story 2; FR-001 to FR-004; SC-002, SC-003 |
| 2 | The leg table is one source | Principle VIII |
| 3 | `just test` has no skip | FR-001; SC-002 |
| 4 | The release, rehearsed: the remote moving and a session lapsing during the gate stop it before the bump; `--full`'s evidence; no exclusion accepted; the record | Stories 1 and 4; FR-006 to FR-009; SC-001, SC-005 |
| 5 | `release-finish` from each step after the tag | Story 5 scenario 2; FR-013 |
| 6 | The watcher: a missing run in five minutes with its remedy; a dispatched run | Story 3; FR-010, FR-011; SC-004 |
| 7 | The starters: a second attempt finishes a partial one | Story 5 scenario 1; FR-012; SC-006 |
| 8 | The CI gates and the acceptance tests | FR-005; Principle II |
| 9 | The release of D6, its walk, and SC-008 | SC-008 |

## Step 1: the leg runner

Under a minute.

```sh
# step 1 -- box 1 of 1 -- v1
just test-one tests/test_full_test_legs.py -q
```

Expect every test to pass.

## Step 2: the leg table

Under 10 seconds.

```sh
# step 2 -- box 1 of 1 -- v1
just full-test-legs list
```

Expect twelve legs, each with what it needs, and no Podman leg.

## Step 3: `just test` has no skip

About 30 minutes.

```sh
# step 3 -- box 1 of 1 -- v1
just test
```

Expect lint clean, the type check at zero errors, the pytest line with
no `skipped`, and every isolated run with `0 skipped`.

## Step 4: the release, rehearsed

Under two minutes.

```sh
# step 4 -- box 1 of 1 -- v1
just test-one tests/test_release_script.py tests/test_release_probes.py -q
```

Expect every test to pass, the rehearsals of the remote moving and the
session lapsing during the gate among them.

## Step 5: finishing after the tag

Under a minute.

```sh
# step 5 -- box 1 of 1 -- v1
just test-one tests/test_release_script.py -q -k finish
```

Expect every test to pass.

## Step 6: the watcher

Under a minute.

```sh
# step 6 -- box 1 of 1 -- v1
just test-one tests/test_release_watch.py -q
```

Expect every test to pass, the run that never started settled within
five minutes of its sibling among them.

## Step 7: the starters

Under a minute.

```sh
# step 7 -- box 1 of 1 -- v1
just test-one tests/test_starter_publish.py -q
```

Expect every test to pass: a second attempt reports the published
repositories `done` and publishes the rest.

## Step 8: the CI gates

Under a minute.

```sh
# step 8 -- box 1 of 1 -- v1
just test-one tests/test_ci_workflow.py -q
```

Expect every test to pass: the gates run from the workflow files fail on
a missing or empty secret.

## Step 9: the release, its walk, and SC-008

**Decided** (D6, 2026-11-30): the next release after the merge, on
TestPyPI, with `--full`. About an hour: the full proof, then its runs.
It needs the reference's sessions; read the minutes left first (the
release asks them again after the gate).

```sh
# step 9 -- box 1 of 2 -- v1
just release-take patch --full
```

Expect the release to print its gate's legs with none excluded, tag and
push, and the take to finish with `config-drift` green. A refusal names
its cause and leaves the checkout where it started.

```sh
# step 9 -- box 2 of 2 -- v1
GH_PAGER=cat just release-watch <version>
```

Expect every run to pass, and no step done by hand that the walk did not
plan for (SC-008).
