# Quickstart: proving the feature

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) |
**Contract**: [contracts/package-sources.md](contracts/package-sources.md)

Every box runs on your local machine at this repository's root, on
`feature/014-debian-archive` (or `develop` once merged). Nothing is
published or applied until step 5.

| Step | Proves | Spec |
| --- | --- | --- |
| 1 | The hook per version, the record extended, the bake's lines, the stand-in's order | FR-001 to FR-006, FR-008; SC-002, SC-003, SC-005 |
| 2 | The acceptance tests, the golden unmoved | Principle IV |
| 3 | The real archive installs on a Debian 11 container, which stands for a docker bake of a Debian 11 base image (decision D2; no bake is run) | FR-001, FR-005; SC-004 and User Story 2's first scenario, as noted 2026-12-03 |
| 4 | The reference's modification tests pass on Debian 11 | SC-001, first half |
| 5 | The release | SC-001 |

## Step 1: the behaviour

Under a minute.

```sh
# step 1 -- box 1 of 1 -- v1
just test-one packages/default-os-plugin/tests tests/test_package_sources.py -q
```

Expect every test to pass.

## Step 2: the acceptance tests

About ten minutes.

```sh
# step 2 -- box 1 of 1 -- v1
just test
```

Expect no `skipped`, the type check at zero errors, and the golden
emission unchanged.

## Step 3: the archive, for real

A few minutes; needs docker.

```sh
# step 3 -- box 1 of 1 -- v1
just test-bake-steps -q
```

Expect every test to pass, the Debian 11 archive case among them.

## Step 4: the reference's modification tests

About fifteen minutes; needs docker and the reference configuration. It
runs from this repository's root, so this checkout's code tests the
reference configuration (the reference's own recipes run its pinned
release instead); this repository's `.envrc` gives it the configuration's
identity.

```sh
# step 4 -- box 1 of 1 -- v2
(set -a; . ./.envrc; set +a; export AWS_PROFILE=noaa; just test-mods --strict --force)
```

Expect `imgfile-data-science/data-science-setup` to pass on Debian 11,
and no modification `skipped` or `fail`.

## Step 5: the release

About an hour (D4, specification 003's T046):
`just release-take patch --full`, then `GH_PAGER=cat just release-watch
<version>`. Expect the gate's `test-mods` leg to pass.
