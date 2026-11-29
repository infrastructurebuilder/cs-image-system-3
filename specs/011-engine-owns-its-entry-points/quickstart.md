# Quickstart: proving the engine declares its own plugin and modules

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

The acceptance, step by step, on your local machine from the repository
root. Steps 1 to 6 need no cloud session. Step 7 is the operator's, in
the reference configuration, after the release that carries the change.

Each box is one step. The line whose output you check is the last line
of its box.

## What each step proves

| Step | Proves | Spec |
| --- | --- | --- |
| 1 | The kit, installed alone, declares nothing it cannot load | Story 1; FR-001; SC-001 |
| 2 | The base plugin and the module are found once, from the engine | Story 1; FR-002, FR-003, FR-007 |
| 3 | A tree's copy of the moved module is refreshed, an edited one refused, a named one left | Story 2; FR-004; SC-002 |
| 4 | The old qualified word is refused, with the new form named | Story 3; FR-006 |
| 5 | No golden moved | Story 3; FR-005; SC-003 |
| 6 | The acceptance tests | all |
| 7 | The reference configuration takes the release | Story 2, scenario 4; SC-002, SC-003 |

## Step 1: the kit alone

Under a minute: the kit's wheel is built and installed with only what
it declares, and each entry point it declares is loaded there.

```sh
# step 1 -- box 1 of 1 -- v1
just test-kit-alone
```

Expect the last line to say the run passed with `0 skipped`.

## Step 2: found once, from the engine

```sh
# step 2 -- box 1 of 1 -- v1
just test-one tests/test_registration_namespaces.py tests/test_module_sources.py -q
```

Expect every test to pass. These hold the base plugin's namespace
(`engine`), and `bootstrap_github` listed once under it.

## Step 3: a tree's take

```sh
# step 3 -- box 1 of 1 -- v1
just test-one tests/test_module_sources.py tests/test_changes_since.py tests/test_take_recipe.py -q
```

Expect every test to pass. Among them: a copy stamped `plugin: base`,
unedited, is listed as `refresh` and re-stamped `plugin: engine`; an
edited one is refused by name; one named in `config: module_sources` is
left alone.

## Step 4: the old qualified word

```sh
# step 4 -- box 1 of 1 -- v1
just test-one tests/test_version_checks.py -q
```

Expect every test to pass. Among them: an executable written
`type: base/executable` fails validation, and the line names
`engine/executable` and `executable`.

## Step 5: no golden moved

```sh
# step 5 -- box 1 of 1 -- v1
just test-one tests/test_golden.py -q
```

Expect every test to pass. The core's and the docker family's goldens
are compared in step 6, in their own isolated runs.

## Step 6: the acceptance tests

About 25 to 30 minutes. Needs a container daemon.

```sh
# step 6 -- box 1 of 1 -- v1
just test
```

Expect exit 0: lint clean, the type check with 0 errors, the tests
passed, and every isolated run, `the kit alone` among them, passed with
`0 skipped`.

## Step 7: the reference configuration takes the release (the operator's)

After the release that carries the change is out. In the reference
configuration, on `develop`, with its sessions live. A few minutes.

```sh
# step 7 -- box 1 of 2 -- v1
just take <version>
grep '^plugin:' tfmodules/bootstrap_github/.csis-module
```

Expect the take to have printed
`take: refresh tfmodules/bootstrap_github/` (and the same for
`docker_container` and `docker_volume`, whose stamps named
`docker-runtime`), and the last line to read `plugin: engine`.

```sh
# step 7 -- box 2 of 2 -- v1
# A few minutes: a dry run of every lifecycle over a copy
just config-drift
```

Expect exit 0: the committed emission is current with the
configuration.
