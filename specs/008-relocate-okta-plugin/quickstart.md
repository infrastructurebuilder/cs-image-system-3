# Quickstart: proving the feature

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each step passes or fails; nothing is applied, and no OPA group or user
changes.

| Step | Proves | Spec |
| --- | --- | --- |
| 1 | The Okta plugin passes its acceptance tests from a fresh clone | Story 1; FR-001 to FR-004; SC-001 |
| 2 | This repository passes without it, and nothing imports it | Story 2; FR-005, FR-006; SC-002 |
| 3 | The reference's emission did not move, and no OPA group or user changes | Story 3; FR-007, FR-008; SC-003 |

## Step 1: the Okta plugin alone

About 10 minutes.

```sh
# step 1 -- box 1 of 1 -- v1
rm -rf /tmp/okta-plugin && git clone -b develop https://github.com/infrastructurebuilder/cs-image-system-okta /tmp/okta-plugin
cd /tmp/okta-plugin && just init && just test
```

Expect every test passing under the strict session.

## Step 2: this repository without it

About 30 minutes.

```sh
# step 2 -- box 1 of 2 -- v1
grep -rln "okta_opa_plugin" --include='*.py' packages src tests scripts; echo "searched"
```

Expect the single line `searched`.

```sh
# step 2 -- box 2 of 2 -- v1
just test
```

Expect all the acceptance tests to pass, the isolated runs each with
`0 skipped`.

## Step 3: the reference

About 10 minutes; needs the AWS session (gate on 40 minutes), the
reference's Okta credentials in its `.envrc`, and Google Cloud
application-default credentials (box 2: the reference declares the
`gcloud-east1` runtime, and the state query asks it, as the reference's
CI does after federating Google Cloud). Both boxes run the release
the reference takes, installed as a tool, never whichever
`cs-image-system` is first on `PATH` (in a session that works on this
repository, that is the development venv, which lacks the Google Cloud
family the reference declares, so the load fails; specification 013's
records, "Taken (2026-11-29)"). SC-003 has two halves, and each box
proves one.

About 6 minutes.

```sh
# step 3 -- box 1 of 2 -- v2
cd ../cs-image-system-testconfig && CSIS="$HOME/.local/bin/cs-image-system" just config-drift
```

Expect exit 0, "the committed emission is current with the
configuration": nothing the tree emits moved, the identity roots
included. This box alone cannot show the second half: `config-drift` is
a dry run over a private copy compared with `generated/`, and a dry run
plans nothing and never touches the roots' remote state, so it cannot
say what a plan of the identity roots would change in OPA.

About 2 minutes.

```sh
# step 3 -- box 2 of 2 -- v3
cd ../cs-image-system-testconfig && CSIS="$HOME/.local/bin/cs-image-system" just state-query --strict
```

Expect exit 0 and the report's line `no drift: meta-state agrees with
reality`, with no drift line and no `unavailable: groups/...` line for
OPA. Two such lines fail the box: `unavailable: groups/<group name>`, a
group OPA could not be asked about, and
`unavailable: groups/<builder name>`, the Okta group builder's whole
query failing, which leaves none of its groups in the report at all, so
none was compared. (An `unavailable:` line for another runtime, such
as a docker context this machine lacks, says nothing about OPA; and an
`unavailable:` line does not by itself exit 1, so it must be read.) In
strict form any drift class but `stale` exits 1. Read the report whole,
never its tail. The
query is read-only: the Okta plugin asks OPA for every managed group by
its gid, its members, its admins, its enrollment tokens and its
resource group and policies against what the identity module makes,
and diffs them with `meta-state/`, writing
`generated/state-report.json` and nothing else. Only a group that could
not be read at all, or a builder whose query failed whole, gets an
`unavailable:` line: when OPA answers for the group but not for its
members, its admins, its tokens or its resource group and policies, the
plugin leaves those out of the report with no line of their own. So
read the report too: in `generated/state-report.json`, each group under
`reality.groups` must carry `members`, `admins`, `enrollment_token` and
`module_objects`; a group missing one of them was not compared on it,
and fails the box. The reference's CI `live` job runs the same two
commands, in this order, with the pinned release, on every push and
nightly. With box 1 green, the identity roots' declarations and
emission are unchanged, and with this box green, and every group's
entry whole, OPA agrees with everything the query could read of what
they make, so a plan of them has no change to any OPA group or user to
make that the query can see. The one plan of the identity roots is the
applying run's: the reference sets `apply_identity: true`, so `just run
identity` would apply, and is not a step here.
