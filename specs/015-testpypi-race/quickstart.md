# Quickstart: proving the feature

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) |
**Contract**: [contracts/installable.md](contracts/installable.md)

Every box runs on your local machine at this repository's root.

| Step | Proves | Spec |
| --- | --- | --- |
| 1 | The mode, the release-take's wait, the watcher, the isolated run's choice, the starters' wait, the take's retry | FR-001 to FR-008, FR-010; SC-002 to SC-004 |
| 2 | The acceptance tests | Principle II |
| 3 | The mode against TestPyPI, for real | FR-002 |
| 4 | The next release, no step by hand | SC-001 |

## Step 1: the behaviour

Under five minutes (the release family's rehearsals).

```sh
# step 1 -- box 1 of 1 -- v2
just test-one tests/test_index_knows.py tests/test_release_script.py tests/test_release_watch.py tests/test_isolated_run.py tests/test_take_recipe.py tests/test_ci_workflow.py -q -n auto
```

Expect every test to pass.

## Step 2: the acceptance tests

About ten minutes.

```sh
# step 2 -- box 1 of 1 -- v1
just test
```

Expect no `skipped`, the type check at zero errors.

## Step 3: the mode, for real

Under a minute; needs the network. A direct ask by hand (no recipe
runs the mode alone; the release-take, `just wait-installable` (a final
release's starters), `just release-watch` and CI's isolated runs call
it): it reads TestPyPI and changes nothing.

```sh
# step 3 -- box 1 of 1 -- v1
uv run --no-sync python scripts/index-knows --installable 'cs-image-system[all]==0.1.15.dev1'; echo "exit $?"
```

Expect `exit 0` (that release is installable), and for a version that
was never published (`==0.0.0`) `exit 1` with the resolver's reason.

## Step 4: the next release

About an hour: `just release-take patch` (with `--full` when asked),
then `GH_PAGER=cat just release-watch <version>`. Expect the take at its
first try and every run passing with no rerun; record any step done by
hand (SC-001; 003's SC-008).
