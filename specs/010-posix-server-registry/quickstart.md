# Quickstart: Every machine and every id recorded once

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

The acceptance. Steps 1 to 3 are this repository's; step 4 is the
reference configuration's, the operator's.

## Step 1: the ids refuse what collides

About 1 minute.

```sh
# step 1 -- box 1 of 1 -- v2
just test-one tests/test_recorded_ids.py tests/test_posix_identity.py -q
```

Expect every case passing: a POSIX id an external identity holds is
refused, naming both; an undeclared name takes its pool's lowest free id
and keeps it across reorderings and pool changes; a POSIX name an
external identity holds takes that identity's id; two external
identities that collide are refused; a removed name's id is never given
away; a dry run shows ids and records none.

## Step 2: one name, one machine, on POSIX

About 3 minutes.

```sh
# step 2 -- box 1 of 1 -- v3
just test-one tests/test_posix_registry.py tests/test_hostname_claims.py tests/test_provider_aliases.py tests/test_login_proof_posix.py tests/test_canonical_names.py tests/test_alias_pool.py tests/test_generations.py tests/test_capabilities.py -q
```

*Note, added 2026-12-03:* the box is v3, naming
`tests/test_login_proof_posix.py` in place of `tests/test_login_proof.py`,
a file whose cases were Okta's and which
[specification 008](../008-relocate-okta-plugin/spec.md)'s task T036
removed with the Okta plugin. `tests/test_login_proof_posix.py` was
added by this specification's own squash (`6bd23ee7`) and has held the
POSIX login proof's cases since; nothing moved into it. The v2 walk
recorded under T045 in [tasks.md](tasks.md) ran the Okta file.

Expect every case passing on the POSIX identity's recorded registry,
none on Okta's.

## Step 3: the acceptance tests with the Okta plugin absent

Once specification 008's Phase 4 has removed the plugin.

```sh
# step 3 -- box 1 of 1 -- v1   (about 25 minutes)
just test
```

Expect lint clean, the type check at zero errors, every test passing,
the isolated runs each `0 skipped`.

## Step 4: the reference records its ids and registers its machines

The operator's, after the reference configuration's reset, with the
release it holds then (T047).

```sh
# step 4 -- box 1 of 1 -- v2   (about 3 minutes)
cd ../cs-image-system-testconfig && just record && git diff --stat meta-state/ids.yaml meta-state/servers.yaml
```

Expect `meta-state/ids.yaml` to hold the ids this specification
records, the POSIX identity's groups and users and what an external
identity claims, with none changed from what the machines hold; Okta's
ids are not among them until the Okta repository's specification 003
gives the plugin its claims. After the next applying run, expect
`meta-state/servers.yaml` to hold every launched POSIX-owned machine,
with no relaunch. (v2, 2026-12-09: v1 expected every group's and
user's id, Okta's among them, which the Okta plugin does not claim
(D3); and v1 ran after the release that carried this specification,
which the operator's word of 2026-12-09 moved to after the reset.)
