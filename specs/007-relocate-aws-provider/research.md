# Research: The AWS provider family in a repository of its own

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Each decision is marked **read** (seen in the code, the index or the
reference configuration on 2026-11-19), **re-read** (seen again on
2026-11-21, after spec 005 completed), **decided** (the operator's
answer in the spec's Clarifications or to a **YOUR DECISION**) or
**chosen** (this plan's, with the alternatives). The two decisions the
first plan left open (R6, R7) are decided. The revision of 2026-11-21
left five open; the operator answered them that day (the plan's
"Operator decisions of 2026-11-21").

**Re-read 2026-12-05** marks what was seen again after specs 008 to 017
landed, before any work on this specification. Package names are
today's throughout (spec 016 renamed two of the three; the plan's note
of 2026-12-04). The revision adds R14 (Spec Kit and the installable
rule in the AWS family's repository) and R15 (the Okta plugin's copy of
the AWS stubs), and leaves two actions open, the operator's, listed in
the plan's "Decisions in this plan".

## R1. The order of work, reused from spec 005

**Decision** (**chosen**): spec 005's four phases, unchanged in shape.

0. **Spec 008 first** (R7, **YOUR DECISION**, default: wholly, before
   this specification's branch starts).
1. **Here, prepare, then release.** The AWS family's SDK pins become
   ranges, its stubs move out of `tests/harness.py` into its own package
   (`cs_image_system.aws_runtime.testing`), the test kit's double grows
   (R6), the starters' selection is fixed (R9), and the core's tests
   that run through AWS move onto their new vehicles (R5 to R7). This
   repository releases (its next 0.1 version, to TestPyPI), which also
   gives spec 008's instance suite the AWS stubs it now copies (R15).
2. **There, stand alone, then release.** History carried by `git
   filter-repo`; the AWS family's own fixture, golden, harness, CI and
   release in `infrastructurebuilder/cs-image-system-aws`, with Spec Kit
   and the installable rule (R14); its first release, 0.2.0, to
   TestPyPI, above every version either index holds (0.1.17.dev1 on
   TestPyPI, 0.1.12 on PyPI, on 2026-12-05).
3. **Here, remove, then release.** The three packages and the shared
   suite's AWS parts leave; the `aws` and `all` extras name the AWS
   family by a range; the released-elsewhere mechanism takes it (R12).
4. **The reference** takes that release; its drift check exits 0. The
   Okta plugin's repository replaces its copy of the AWS stubs (R15)
   once phase 1's release is on TestPyPI; it may run at any point after.
   The Google Cloud family releases 0.2.4, its READMEs linking the AWS
   family's repository, so each of the three repositories releases once
   without touching the others (SC-004). Since 2026-12-06 that release
   is the family's first under its `gcp` names, cut by its own
   specification 002 (T085's record).
5. **Done**: convergence, the quickstart walk, the merges, the status
   lines (the plan's "Definition of done").

**Rests on**: spec 005's records (its research R1 to R13, its tasks).

**Difference from spec 005**: phase 1 is much larger here, because the
core's tests move vehicle before anything leaves (R5).

## R2. Spec 005 first

**Decision** (**chosen**): this specification starts after spec 005 is
merged. Spec 005 re-hosted thirteen core test files on AWS; they move
again here (R5), and the shared suite this plan changes is the one spec
005 leaves (AWS and docker).

**Re-read**: spec 005 is complete (2026-11-21: merged, converged,
released in 0.1.12, the Google Cloud family at 0.2.0). Besides the
thirteen files (its T039: `test_convergent_bakes`, `test_bake_fingerprints`,
`test_bake_selection`, `test_decommission`, `test_detach`,
`test_ephemeral`, `test_retention`, `test_post_bake_tests`,
`test_runtime_facts`, `test_ci_perform`, `test_vendor_images`; its
T040: `test_nested_run_in_this_process`,
`test_two_runs_in_one_process_share_nothing`), two cases moved onto AWS:
`test_decommission`'s overlay case on
`overlays/aws-cycle-decommission.yaml` (T046) and the two core rules of
T074 (`test_instance_roots`, `test_pins_per_runtime`).

## R3. What the AWS family is

**Decision** (**read**; **re-read** 2026-11-21): three distributions,
today at the workspace's 0.1.12, twelve releases each on PyPI.

| Distribution | Import package | Entry points | Package data |
| --- | --- | --- | --- |
| `cs-image-system-aws-runtime-plugin` | `cs_image_system.aws_runtime` | runtime `aws_plugin`; bootstrap `aws`; modules | `tfmodules/` (5 modules, 19 files), `data/image-sources.yml` |
| `cs-image-system-aws-tofu-ebs-instance-plugin` | `cs_image_system.aws_tofu_ebs_instance_plugin` | instance `aws-tofu-ebs-instance-plugin` (words `tofu`, `tf-aws*`) | none |
| `cs-image-system-aws-state-plugin` | `cs_image_system.aws_state_plugin` | state `aws_state_plugin` (word `s3`) | none |

Source: 21 files, 3,632 lines; their own tests: 31 in 651 lines. One
edge: `tf_storage_builder.py` imports `aws_runtime.aws_utils`. The
contract is already a range (`>=0.5,<0.6`); the pins on `base`,
`hashicorp-utils` and `tofu-roots` are exact at 0.2.1 (**re-read**; they
were 0.2.0 when this was first written, and moved at release 0.1.12);
phase 1 makes them `>=0.2,<0.3`, as the Google Cloud family declares.
`aws-tofu-ebs-instance-plugin`'s pin on `aws-runtime-plugin` stays exact, at
the AWS family's number.

**Noted** (**read**): the word `tofu` is the AWS family's instance
builder and version checker; the docker family registers its checker
under `tofu-docker`. A tree that names an executable of `type: tofu`
must still resolve once the AWS family is gone; phase 1 proves it on
docker's fixture.

**Re-read** 2026-12-05: the three distributions are at the workspace's
0.1.17.dev1, released to TestPyPI since spec 013 (PyPI's last is
0.1.12). Spec 016 renamed two of them (the table above is today's);
their entry points are runtime `aws_plugin`, bootstrap `aws`, modules,
instance `aws-tofu-ebs-instance-plugin` and state `aws_state_plugin`.
Source: 21 files, 3,624 lines; their own tests: 33 in 739 lines. The
pins are exact on `base==0.2.6`, `hashicorp-utils==0.2.5` and
`tofu-roots==0.2.5` (the kit and the Terraform line moved apart at
0.1.17.dev1); the contract is still `>=0.5,<0.6` (the contract at
0.5.5). Phase 1 makes the three pins `>=0.2,<0.3`, as the Google Cloud
family declares them.

**Re-read**: the same word misleads a test helper here (R9):
`tests/starter_support.py` maps every `type:` word to an extra without
its classification, so an executable's `type: tofu` reads as the AWS
family's instance builder, and `standard-docker` and `standard-gce` read
as needing the `aws` extra.

## R4. The destination

**Decision** (**decided**, Q1: A): `infrastructurebuilder/cs-image-system-aws`,
created by the operator. **Read**: it exists locally with `develop` and
`main` at one commit (`88cdab3`, LICENSE, README, `.gitignore`,
`REUSE.toml`); GitHub's default branch is `main`, while the Google Cloud
family's is `develop`. The plan works on `develop`, as spec 005 did; the
default branch is the operator's to set.

**Re-read** 2026-11-21: unchanged. One commit (`88cdab3`) on `develop`
and `main`, both pushed; the repository is public; GitHub's default
branch is still `main`; it holds no Actions secret. Its `live` job
(`validate --online` against the AWS family's fixture account) needs
its own `AWS_ROLE_ARN` and the read-only role's trust of this
repository's name, as the Google Cloud family's needed its federation's
admission (spec 005's T056): IAM writes and secrets are the operator's
(**YOUR DECISION**, default: set before the first dispatch of its `live`
job; the default branch set to `develop`).

**Re-read** 2026-12-05: unchanged. One commit (`88cdab3`, "first
commit") on `develop` and `main`, both pushed; public; GitHub's default
branch is still `main`, though the operator answered on 2026-11-21 that
it becomes `develop` (**YOUR DECISION**, default: the operator sets it
before phase 2's first push). No trusted publisher names it yet (R11).

## R5. The core's tests move onto the docker family

**Decision** (**decided**, Q2: A): the core's behaviours proven through
AWS move onto the docker family's runtime and roots.

**Rests on** (**read**, the inventory of 2026-11-19): 133 of 172
top-level test files use the shared harness, which imports the AWS
family; about 40 files and 450 tests prove the core through AWS, plus
the 13 files (101 tests) spec 005 just moved onto AWS; about 6 files and
48 tests are AWS-only and move to the AWS family's repository.

**Re-read** 2026-11-21 (177 tracked test files under `tests/`, fixtures
left out; a test is a `def test_`):

| Dependence on the AWS family | Files | Tests |
| --- | --- | --- |
| Import its code (`aws_runtime`, `aws_tofu_ebs_instance_plugin`, `aws_state_plugin`), `tests/harness.py` left out | 46 | 526 |
| Name the fixture's AWS entries without importing it (`aws-east2-runtime`, `aws-east1`, `pckr-ebs-ans`, `some-other-builder`, `open-tofu`, `aws-ebs`, `aws-efs`, `aws-s3`, `s3-east2`, `test2`, `tf-aws*`) | 34 | 363 |
| Together: the files phase 1 reads one by one | 80 | 889 |
| Use the harness only, over the fixture whose defaults are AWS's | about 54 | about 290 |

The first plan's "about 53 files" counted only the first kind. The last
row's files change only where their output depends on the default
runtime; the golden comparison finds them. The clearly AWS-only files
include `test_aws_parity.py`, `test_bootstrap_aws.py` and
`test_preflight_refresh.py`; phase 1's first task writes the full table
of AWS-only cases, as spec 005's T073 scan did, and each goes to the AWS
family's repository.

**The second move of spec 005's re-hosted tests** (**chosen**, by Q2 A
and R6 (a)):

| Spec 005's task | Files or cases | New vehicle |
| --- | --- | --- |
| T039 | `test_convergent_bakes`, `test_bake_fingerprints`, `test_bake_selection`, `test_retention`, `test_ci_perform`, `test_vendor_images` | docker: `docker-fixture` and the second docker runtime, `pckr-docker`, the POSIX images (after spec 008) |
| T039 | `test_runtime_facts`, `test_post_bake_tests`, `test_decommission`, `test_detach` | docker, whose runtime has `inventory()` and a session (`exec`), so the stubbed AWS inventory spec 005 needed goes; `test_detach`'s unmount over the session |
| T039 | `test_ephemeral` (its SSM case) | docker for ephemerality; the double for a baked session agent (R6) |
| T040 | `test_nested_run_in_this_process`, `test_two_runs_in_one_process_share_nothing` | docker: `docker-fixture` and `docker-volume`; a `docker-cycle-decommission` overlay in place of `aws-cycle-decommission.yaml` |
| T046 | the overlay case of `test_decommission` | docker, on that overlay |
| T074 | `test_instance_roots`' plan-only ephemeral, `test_pins_per_runtime`'s second runtime | docker: `tofu-docker`'s roots; the second docker runtime |

**Re-read** 2026-12-05 (187 tracked test files under `tests/`, 1,698
tests; fixtures and goldens left out; the names searched now include
`aws-tofu-ebs-instance` and `aws-state`):

| Dependence on the AWS family | Files | Tests |
| --- | --- | --- |
| Import its code (`aws_runtime`, `aws_tofu_ebs_instance_plugin`, `aws_state_plugin`), `tests/harness.py` left out | 45 | 495 |
| Name the fixture's AWS entries without importing it | 44 | 503 |
| Together: the files phase 1 reads one by one | 89 | 998 |
| Use the harness only, over the fixture whose defaults are AWS's | 65 | 395 |

Files added since 2026-11-21 are among them
(`test_posix_registry`, spec 010; `test_quickstart_script`, spec 002;
`test_qualified_builder_words`, spec 009), and the wider name search
finds files the first count did not (`test_registration_namespaces`).
Phase 1's first task writes the table file by file, from these lists.

Each file's vehicle is recorded as its task completes; where docker
lacks a capability a case asks for, the case goes to the double (R6),
never away.

**How**: the docker family's runtime already answers most of what those
tests ask of a runtime -- vendor images (by digest), image listing and
disposal, retagging, instance verification, sessions, boot image, power
state and its control, identity, inventory, release commands, image
names, bake users -- and docker's stub covers the four calls a stubbed
run needs. Where a test needs a second runtime of the same type (retention,
pins per runtime, scoping, bake selection), the shared fixture declares
a second docker runtime. Where a test needs a second state backend, a
second `local` backend (the core's).

## R6. The capabilities docker does not have

**Read**: the core proves these through AWS today, and the docker family
has no counterpart:

| Area | Core behaviour proven through AWS | Why docker cannot show it |
| --- | --- | --- |
| Storage | archive and restore of a storage (`supports_archive`, transitions) | docker volumes do not archive |
| Storage | the single-attach cardinality rule and its refusal | docker volumes are multi-attach only |
| Storage | non-POSIX stores (a bucket's wipe before destroy, its lookup) | docker volumes are POSIX only |
| Storage | data lifecycle rules | docker volumes have none |
| Storage | zonal storage and availability-zone checks | docker volumes are not zonal |
| Storage | relabelling a storage in place | docker refuses |
| Runtime | network facts (discovery, `validate --online`, recorded facts) | docker has no network discovery |
| Runtime | an SSH proxy command and a session agent baked into the image | docker sessions are `exec` |
| Runtime | relabelling an instance in place (`lineage relabel`) | docker refuses |
| Runtime | base-image prerequisites a storage type declares | docker volumes declare none |

**Options**:

- **(a)** A **test-double runtime and storage** in the test kit
  (`cs_image_system.system.testing`, which already has a double runtime
  type), each implementing exactly these capabilities, so the core's
  rules stay proven here without a provider. The test kit grows; it is
  released with the system.
- **(b)** **Carry those tests to the AWS family's repository**, where
  AWS implements them. The core's rules are then proven only from
  another repository, against released code.
- **(c)** **Both**: the double for the rules (cardinality, archive
  transitions, network facts as recorded), the AWS repository for the
  AWS-shaped proofs (S3 wipes, EBS zones).

**Decided** by the operator, 2026-11-19: **(a)**, a test-double runtime
and storage in the test kit. Every core rule in the table stays proven
by this repository's own acceptance tests, on the double; the AWS
family's repository proves AWS's own implementation of each, through
its own tests (what it carries from here and its golden).

**Re-read** 2026-11-21: the kit's double today
(`packages/system/src/cs_image_system/system/testing/double.py`, 143
lines, the type word `test-double`) is a container runtime on the kit's
`ContainerBuilderBase`, with no instance and no storage. The core's own
fixture (`packages/system/tests/fixture`) declares it as its one runtime
and no storage builder, and `just test-core` runs that suite with no
provider installed.

**Re-read** 2026-12-05: unchanged. `double.py` is 143 lines, its type
word `test-double`, a container runtime; the kit's `testing` package
gained nothing for this since. The docker family still lacks each
capability in the table.

**How** (**chosen**):

- **A second double runtime type**, cloud-shaped, on the kit's
  `CloudBuilderBase`, beside the container double, which stays as it
  is: the container double's emission is the core golden, and a cloud
  runtime's capabilities (network facts, an SSH proxy, a baked session
  agent, relabelling in place) belong to the cloud base, not the
  container base.
  Alternative rejected: widening the container double, which moves the
  core golden for no behaviour of its own.
- **A double storage type** with the six storage rows of the table.
  How the double's instances are emitted (the rows that need a launched
  subject: single attach, relabel, zones) is settled by phase 1's first
  task: the neutral root of `tofu-roots` if it serves, otherwise a
  double instance builder in the kit. Neither is ever an installed
  entry point.
- **Where its tests run**: in the core's own suite
  (`packages/system/tests`, run alone by `just test-core`), over the
  core's fixture extended with the double's declarations; the core
  golden's additions are read file by file. Alternative rejected: the
  shared fixture, which `just fixture-live` loads with the installed
  command, where no double is registered, so its `validate` would fail.
  The core suite also proves each rule with no provider installed,
  which Principle VI asks of a core rule.

**Settled** 2026-12-05 (T011, the operator's answers to two questions
that surfaced from the design): the double's launched subjects and
storages are emitted by the neutral roots of `tofu-roots`, subclassed in
the test kit (`cs_image_system.system.testing.cloud_double`) and
registered by its stub, never by an entry point. The archive, restore,
wipe and destroy-whitelist ordering and the launch bindings are
`tofu-roots`' code (`tofu_storage_builder.py`,
`tofu_instance_builder.py`), so a double on the kit's bare bases would
leave them proven nowhere here once AWS leaves; the operator chose
"Kit depends on tofu-roots": the `cs-image-system-system` distribution
gains a dependency on `cs-image-system-tofu-roots` (exact, as the
Terraform line's other dependents pin it). Two designs were read: a
minimal one (bare `InstanceBuilderBase`, about 300 lines) and a
faithful one (prototyped: about 600 lines, 28 core golden files added,
the container double's own files byte-identical); the faithful one was
taken, with two storage kinds (a disk shaped like EBS, a bucket shaped
like S3). The operator also kept T014's placement: the double is
declared in the core fixture itself, and the six loaders of that
fixture register its stub.

**Changed** 2026-12-05 (the operator's "Split it"): the arrangement
above broke `tests/test_contract.py::test_the_core_imports_nothing_of_the_terraform_libraries`
(no source of the contract, the kit, the engine or the command line
imports a Terraform library, so those libraries can leave without the
core noticing), which the question had not named. The double is split:
the cloud-shaped runtime stays in the test kit
(`cs_image_system.system.testing.cloud_double`, importing nothing of
`tofu-roots`); its instance, disk and bucket roots, their models, their
metadata and the storages' account are `tofu-roots`' own test support
(`tofu_roots/double_roots.py`, reached through
`cs_image_system.tofu_roots.testing`); a test registers both with
`cloud_double.with_roots(roots_testing.cloud_roots)`. The
`cs-image-system-system` distribution does not depend on `tofu-roots`.
`tofu-roots`' published contents change (a module, 23 surface entries
added), so its line moved by its third number on the branch at once
(0.2.5 to 0.2.6, `just sdk-bump terraform last`): the docker family's
isolated run installs the published library and refuses a tree that
changed it under the same version.

## R7. Okta identity on instances

**Read**: the core's validation refuses an Okta-owned image on a
container runtime (`engine/commands/validate.py`, `check_container_runtimes`;
the Okta group builder's `container_runtime_objection`). Today the
shared fixture's images are owned by Okta groups (`coops`, `tcmet`,
`stofs`, `secofs`) except `imgfile-posix`, and they bake on AWS. Once
AWS leaves, no runtime here can carry an Okta-owned image, so the Okta
plugin's instance-side behaviour (enrollment at launch, the login proof,
the group's activation in the bake, the enrollment in the golden) loses
its vehicle here.

**Options**:

- **(a)** The test-double runtime (R6) accepts an Okta group; the Okta
  plugin's instance behaviour stays proven here, on the double.
- **(b)** Those proofs move to the AWS family's repository, with the
  Okta plugin as its test dependency from the index.
- **(c)** The Okta plugin moves out too, as a family of its own, with a
  cloud runtime as its test dependency; a later specification.

**Decided** by the operator, 2026-11-19: **(c)**, the Okta plugin moves
out too, as a family of its own: specification 008
(`specs/008-relocate-okta-plugin`), into
`infrastructurebuilder/cs-image-system-okta`. Its instance-side proofs
move with it. The double of R6 does not take Okta groups.

**Sequencing**: the Okta plugin's instance proofs ride on AWS here
today. Spec 008 moves the Okta plugin before this specification's phase
3 removes AWS from the shared suite, or this specification's phase 3
waits for it.

**Re-read** 2026-11-21: spec 008 is planned with its tasks written and
not started. Its FR-006 makes the shared fixture's groups and users
POSIX; its instance suite takes the AWS family from PyPI
(`>=0.1.11,<0.3`, its Q1 A) and carries a temporary copy of this
harness's AWS stubs until this specification's phase 1 publishes
`cs_image_system.aws_runtime.testing` (its T017); its T055 adds a note
here when it lands.

**The order, revised** (**YOUR DECISION**, default (a)): six of the
shared fixture's eight images (`imgfile-basic-cloudflow`,
`imgfile-basic-dask`, `imgfile-data-science`,
`imgfile-basic-cloudflow-two`, `imgfile-basic-dask-two`,
`imgfile-basic-cloudflow-notdocker`) are owned by Okta groups, and only
`imgfile-posix` and `imgfile-container` by the POSIX `pxgroup`. The
core refuses an Okta-owned image on a container runtime
(`check_container_runtimes`), so the tests that bake those images on
AWS today cannot move onto docker while the groups are Okta's.

- **(a)** Spec 008 lands wholly (its phase 3 and release) before this
  specification's branch starts; phase 1 then re-vehicles on a POSIX
  fixture. Recommended: one pass over each file.
- **(b)** Phase 1 starts now and moves only the tests of the two POSIX
  images; the rest wait for spec 008. Each waiting file is read twice.

**Landed** 2026-11-23 (spec 008's T055): the Okta plugin is out of this
repository ([specs/008-relocate-okta-plugin](../008-relocate-okta-plugin/spec.md),
its phases 1 to 5 committed on `feature/008-relocate-okta-plugin`, not yet
merged). The shared fixture's groups and users are POSIX: every image is
owned by a POSIX group (`basic` 3100, `pxgroup` 3101, `coops` 3102, `stofs`
3103, `tcmet` 3104, `secofs` 3105), so `check_container_runtimes` no longer
holds any of the six images to AWS, and the Okta plugin's instance-side
proofs ride on AWS in its own repository (`tests/instance/`, the AWS family
from the index). This specification's phase 3 may now remove the cloud
runtime those proofs rode on here; the order of (a) above holds once spec
008 is merged.

**Re-read** 2026-12-05: spec 008 is complete (merged 2026-11-23, its
quickstart walked 2026-12-04, converged). The shared fixture's groups
are POSIX (`group-builders.yml` declares only `posix` builders); both
workflows' `live` gate holds `AWS_ROLE_ARN` alone (its T043 removed the
Okta triple). The Okta plugin's repository takes the AWS family from
TestPyPI (`cs-image-system-aws-runtime-plugin>=0.1.13.dev1,<0.3`, the
two renamed packages `>=0.1.17.dev1,<0.3`) and still carries the
temporary copy of the stubs (R15). Nothing of R7 is left for this
specification but R15.

## R8. The reference configuration needs the AWS family whole

**Read**: every root of the reference keeps its state in S3 (its
default backend, `s3-east2`), the GCE and docker roots included; its
perform runtime is `aws-east2-runtime`. So the reference installs the
AWS family always, by `cs-image-system[aws,gcloud,docker,okta]`, as now.
Spec edge case widened: installing the Google Cloud family without the
AWS family's state backend on a tree that uses S3 must say which extra
it needs.

**Re-read** 2026-11-21: the reference's `.csis-version` is 0.1.12, its
`develop` level with its origin; `s3-east2` is still its default
backend. Every command of this repository that loads the reference
(`just cli`, `full-test`'s dry run and state query over a copy,
`just test-mods`, `just preflight`, the release's session probe) already
runs through `scripts/with-released-families` since spec 005's T056, so
once `aws` is in its `RELEASED_ELSEWHERE` they layer the AWS family in
from PyPI with no further change. The test of the widened edge case is
`tests/test_extras.py::test_validate_names_the_missing_extra_in_one_line`,
which spec 005 proved on a copy of the fixture given a `gcloud` runtime;
phase 3 adds the same case for an `s3` backend.

**Re-read** 2026-12-05: the reference's `.csis-version` is 0.1.17.dev1;
`s3-east2` is still its default backend; its `just extras` maps `aws`,
`s3`, `tf-aws*` and `tofu` to the `aws` extra, which the move leaves
true. `with-released-families` now layers in the Okta plugin too (spec
008), so the reference's commands here need no change for the AWS
family beyond R12.

## R9. Starters

**Decision** (**chosen**, by spec 005's R11, option c): `standard-aws`,
`standard-aws-posix` and `complete` stay in the system's data; this
repository's tests render the starters whose words its plugins
register; the three that declare AWS are checked by `just
test-cloud-starters`, with both cloud families layered in from the
index. The `DEFAULT` starter (`docs/examples/DEFAULT`) stays
`standard-aws`; a system installed without the `aws` extra says which
extra it needs when asked for it.

**Re-read** 2026-11-21, and corrected: `just test-cloud-starters` runs
`tests/cloud_starters/` (outside the default collection) under the
strict session; it is a leg of `full-test-legs` and a step of CI's
`live` job in both workflows, and **not** part of `just test` (spec
005's T077, the operator's decision), so `just test` installs nothing
of a family released elsewhere. It needs the index and no cloud
identity: the starters' clouds are stubbed. Phase 3 adds to it a case
that renders, validates and dry-runs `standard-aws` and
`standard-aws-posix` on the AWS family's own stubs
(`cs_image_system.aws_runtime.testing`), as spec 005's T078 does for
`standard-gce`; `complete` keeps its two cases there.

**A defect that blocks this specification** (**read**, fixed in phase
1): `tests/starter_support.py`'s `extras_a_starter_needs` maps every
`type:` word to an extra without its classification, so the executable
`type: tofu` reads as the AWS family's instance builder.
`standard-docker` reads as needing `{aws, docker}` and `standard-gce`
as needing `aws`. With the AWS family absent, this repository would
stop rendering `standard-docker`, its own docker starter. The helper
takes each word with its classification, by the rule
`src/cs_image_system/extras.py` applies (`extra_for(classification,
word)`), and `tests/test_starters_by_declaration.py` gains the case.

**Recorded, not fixed** (**chosen**): spec 005's T078 found that
`complete`'s dry run fails on `aws-east1` (the chain
`imgfile-basic-cloudflow` names a parent with no build there). It is an
AWS chain in a fresh tree; this specification moves the AWS code without
changing what it does (FR-012), so the defect goes with it to the AWS
family's repository, named in its README, and waits until its code is
touched for another reason.

**Re-read** 2026-12-05: the defect is still in `tests/starter_support.py`
(`extras_a_starter_needs` looks a word up without its classification;
`tofu` is still one of the `aws` extra's words in
`src/cs_image_system/extras.py`). `tests/cloud_starters/` holds
`standard-gce`'s case, `standard-aws`'s (as the Okta starter: spec 008
put it there, since its groups name the Okta plugin, released elsewhere)
and `complete`'s two. So `standard-aws` is already checked there, with
the AWS family taken from the workspace; phase 3 takes it from the index
instead, and adds `standard-aws-posix`, which today renders in the
default collection.

## R10. Live jobs and the runner image

~~**Chosen**: `fixture-live` keeps its AWS identity for the starters'
check (R9), as spec 005 kept the Google Cloud one.~~ Corrected
2026-11-21: the starters' check takes no identity (R9). The shared
fixture `fixture-live` validates loses its AWS declarations, so its
`validate --online` asks no cloud. The CI runner image keeps the AWS
CLI and the SSM plugin: configurations' CI runs in it.

**Re-read** 2026-11-21: both workflows' `live` jobs gate on
`AWS_ROLE_ARN` and the Okta triple, take the federated AWS credentials
(`aws-actions/configure-aws-credentials`), write the `[noaa]` profile
shim the fixture's runtimes name, then run `just fixture-live` and
`just test-cloud-starters`. Only `fixture-live`'s `validate --online`
reads AWS.

**Chosen**, by spec 005's precedent (its T056: the Google Cloud
identity served no step and was dropped): in phase 3 the AWS identity
steps leave `ci.yml` and `ci-from-scratch.yml` (the gate's
`HAVE_AWS_ROLE_ARN` and its name in the list and the SKIPPED line, the
federated-credentials step, the `[noaa]` shim, `AWS_REGION`), with the
rows of `docs/OPERATIONS.md` that describe them. Spec 008 removes the
Okta triple first (its T043); if it leaves the gate with no secret, the
`live` job runs on every push with no gate, which also meets the spec's
edge case ("neither fail nor silently succeed"). `tests/test_ci_workflow.py`
holds the job's commands. Removing the repository secret and the role's
trust of this repository are the operator's (**YOUR DECISION**,
default: after the phase 3 release reaches `main`, as spec 005's were).

**Re-read** 2026-12-05: the Okta triple is gone from both gates (spec
008's T043); the gate holds `HAVE_AWS_ROLE_ARN` alone, then the
federated-credentials step, the `[noaa]` shim and `just fixture-live`.
When phase 3 removes them, the `live` job runs on every push with no
gate, as written above.

## R11. Versions and installing

**Chosen**: the AWS family's own line starts at **0.2.0**, as the
Google Cloud family's did; the system's `aws` and `all` extras name it
by `>=0.2,<0.3` (FR-010). Its first release cuts the number the
manifests already carry, which spec 005's fixed release script now
handles.

**Withdrawn** 2026-12-05: "PyPI only", below. Spec 013 sends every
release of every repository to TestPyPI until the operator declares 1.0.

**Re-read** 2026-11-21: the Google Cloud family's `scripts/release`
commits only when the bump or the lock changed something and tags in
every case (spec 005's T038); the AWS family's repository copies it.
The AWS family releases to **PyPI** only: this repository's release asks
PyPI alone whether a release inside each range exists
(`released_elsewhere_or_refuse`, R12), since TestPyPI holds no family
release and an install from TestPyPI takes what it lacks from PyPI.
The AWS family's pipeline suite takes the system's test kit and the core
plugins its fixture declares by the range of the system's line, in its
workspace's dev group, as the Google Cloud family's does.

**Re-read** 2026-12-05 (**chosen**, replacing the index above): the AWS
family releases to **TestPyPI** only, by trusted publishing when its tag
is pushed (`.github/workflows/publish.yml`, the `testpypi` environment),
as the Google Cloud family's 0.2.1 to 0.2.3 did. Its root manifest takes
every name of the system from TestPyPI (`testpypi` sources and an
`index-pins` group), every third-party name from PyPI, as the Google
Cloud family's does, and its dev group takes the test kit and the core
plugins by the range of the system's line from the release phase 1
cuts. This repository's release probe (`released_elsewhere_or_refuse`)
asks TestPyPI (`with-released-families --check test`) for each extra's
range, and the release pins each such extra at its newest there
(`pin_released_families`); so phase 3's release refuses until 0.2.0 is
on TestPyPI.

The line starts at **0.2.0**, as the Google Cloud family's and the Okta
plugin's did, above every version either index holds; after it, only
its third number moves.

**The publishers** (**read** 2026-12-05): the three names exist on
TestPyPI (`cs-image-system-aws-runtime-plugin` with 49 releases,
`cs-image-system-aws-tofu-ebs-instance-plugin` and
`cs-image-system-aws-state-plugin` with 0.1.17.dev1), published by this
repository's workflow. The AWS family's first release is therefore not
a new project, and spec 016's trap (a pending publisher cannot create a
project when the same workflow also uploads existing ones) does not
arise. Its workflow can publish to them only once each project names
`infrastructurebuilder/cs-image-system-aws`, `publish.yml` and the
`testpypi` environment as a trusted publisher (**YOUR DECISION**: the
operator adds the three before the AWS family's first tag is pushed;
this repository's publisher on them stays unless the operator removes
it). The names on PyPI (twelve releases each of the old three names,
none of the two new ones) are untouched until 1.0.

## R12. The released-elsewhere mechanism takes the AWS family

**Read** 2026-11-21: spec 005 built one mechanism for a family released
from its own repository; phase 3 extends each part of it, never a
second copy.

| Part | Today | Phase 3 |
| --- | --- | --- |
| `scripts/with-released-families` | `RELEASED_ELSEWHERE = ("gcloud", "okta")` (spec 008 added `okta`); `--print`, `--check`, `--pinned` | `("gcloud", "okta", "aws")`; its docstring names the families |
| `Justfile` `init` | `uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra all` | `--no-extra aws` added, and its comment |
| `scripts/release.py` `SYNC` and its messages | the same rule | the same addition; `tests/test_release_script.py` |
| `Justfile` `gcloud-with` (private) | prints the `--with` options | renamed `families-with` (**chosen**: it layers in more than one family); `publish-starters` and `test-cloud-starters` call it |
| `tests/test_with_released_families.py` | asserts `("gcloud",)` | the new tuple |
| `tests/test_package_metadata.py` `RELEASED_ELSEWHERE` | the Google Cloud family's names, by `>=0.2,<0.3` | the AWS family's names too |
| `tests/test_extras.py` `ELSEWHERE` | `{"gcloud": "infrastructurebuilder/cs-image-system-google-cloud"}` | `"aws": "infrastructurebuilder/cs-image-system-aws"` added; the missing-extra case for an `s3` backend (R8) |
| `tests/test_release_whole.py` | the release builds and publishes none of the Google Cloud family | none of the AWS family either |
| the release's probe | `released_elsewhere_or_refuse` asks TestPyPI for each range (spec 013) and refuses an exact pin | unchanged code; it now asks for the AWS family's range too, so the phase 3 release refuses until 0.2.0 is on TestPyPI |
| `publish-starters` | layers the families in from the index | unchanged code |
| `tests/cloud_starters/`, `just test-cloud-starters` | `complete`, `standard-gce`, `standard-aws` (the Okta starter) | `standard-aws-posix` added; `standard-aws` takes the AWS family from the index (R9) |

The sync rule's other trap (spec 005's T049): `uv sync --all-extras`
alone would install the AWS family from the index into this venv once
its extra names a range; every sync names the rule.

## R13. Release traps carried from spec 005

**Read** in spec 005's records (T063, T066, T067, T069):

- **SDK READMEs are inside their wheels.** The READMEs of `base`,
  `hashicorp-utils` and `tofu-roots` name the AWS family (links and
  neighbours). A change to them under the published 0.2.1 makes the
  own-versions probe refuse the release, as it did at 0.1.12; phase 3
  runs `just sdk-bump kit last` and `just sdk-bump terraform last`
  (0.2.1 to 0.2.2) when it changes them. The contract's README names
  `cs-image-system-aws-runtime-plugin` only as a namespace example,
  which stays true (**chosen**: left alone, so the contract, which has
  its own version, does not move).
- **A take right after an upload can outrun PyPI.** When `just take`
  stops because PyPI has not listed the release, `UV_REFRESH=1 just
  take <version>` in the reference minutes later finishes it.
- **Record after an apply.** After any run that applied in the
  reference, `just record` with the pinned release comes before the
  push; a scoped run's committed emission is not the whole tree's, and
  the reference's `develop` CI fails without it.
- **The AWS session never lasts 60 minutes**: a box that needs it is
  gated on 40, and a release re-logs in midway.

**Re-read** 2026-12-05:

- The SDK READMEs still name the AWS family; the kit is at 0.2.6 and the
  Terraform line at 0.2.5, so phase 3's bumps take them to 0.2.7 and
  0.2.6 (`just sdk-bump kit last`, `just sdk-bump terraform last`, with
  `BUMPVERSION_ALLOW_DIRTY=true` when the tree is dirty). The engine's
  README (spec 011) also names the family; the engine is on the
  system's line, so it needs no bump of its own. The contract's README
  still names `cs-image-system-aws-runtime-plugin` only as a namespace
  example, true after the move, and is left alone.
- **Withdrawn**: "a take right after an upload can outrun PyPI". Spec
  015 makes the release walk wait until what it published installs, and
  `just take` with it; no `UV_REFRESH=1` is needed.
- The walk here is `just release <version> [--full]`, then the tag's
  push publishes and `just release-watch <version>` follows every run
  it started. The AWS family's is the Google Cloud family's: `just
  release <version>`, then `just published <version>` (R14).
- Logins are refreshed automatically; a box that needs the AWS session
  still says so.

## R14. Spec Kit and the installable rule in the AWS family's repository

**Read** 2026-12-05: since spec 005, the Google Cloud family's
repository gained two things a family repository now has:

- **Spec Kit** (2026-12-04, the operator's word: "make the google cloud
  a speckit-enabled repo"): `.specify/` with a constitution 1.0.0
  derived from this repository's 1.4.0 and fitted to one family of
  three packages (its Sync Impact Report names the source), the plan,
  spec and tasks templates, `.claude/skills/speckit-*`, and
  `specs/README.md` with the index this repository keeps.
- **The installable rule** (its spec 001, complete 2026-12-05):
  `scripts/installable` asks uv, afresh and installing nothing, whether
  requirements resolve from the release's index form (exit 0
  installable, 1 not yet, 2 TestPyPI silent, 3 refused), and `--wait
  <minutes>` asks every 30 seconds until two yes answers in a row. `just
  init` waits on the lock's TestPyPI versions, `just lock` on the root
  manifest's floors, `just lock-upgrade` on the ranges and then the new
  lock, the release on the floors before its bump, and `just published
  <version>` on the three packages for up to 60 minutes;
  `tests/tooling/test_installable.py` holds it.

**Decision** (**chosen**): phase 2 copies both from the Google Cloud
family's repository as it stands, names changed (`gcloud` to `aws`, the
three distributions), and nothing else redesigned: the constitution as
1.0.0 of `cs-image-system-aws`, derived from this repository's 1.4.0 the
same way; `specs/README.md` with no row until that repository's first
specification; `scripts/installable` and its recipes and tests
verbatim but for the names.

**Alternatives considered**: a family repository without Spec Kit
(rejected: the operator made the Google Cloud family's one before its
next specification, and the AWS family would be the one repository that
cannot be specified the same way); a shared copy of `installable`
fetched from one place (rejected: each family repository stands alone,
spec 005's rule, and the script is small).

## R15. The Okta plugin's copy of the AWS stubs

**Read** 2026-12-05: the Okta plugin's repository keeps
`tests/instance/aws_stubs.py`, marked TEMPORARY: "a copy of the AWS
stubs of cs-image-system-3's shared harness ... kept here until spec
007's phase 1 publishes `cs_image_system.aws_runtime.testing`, which
replaces this file". Its instance suite (`test_golden`,
`test_login_proof`, `test_posix_identity`, `starter/test_standard_aws`)
and `tests/test_aws_only_in_instance.py` use it.

**Decision** (**chosen**): once phase 1's release is on TestPyPI, a
follow-up in the Okta plugin's repository, on a feature branch of its
own there, removes the copy, imports the stubs from
`cs_image_system.aws_runtime.testing`, raises the floor of its
`cs-image-system-aws-runtime-plugin` requirement to that release, and
says in its comments where the AWS family now lives. Its ranges already
reach `<0.3`, so the AWS family's 0.2.0 needs no change there. It needs
no release of the Okta plugin (its test dependencies only), as spec
016's follow-up there needed none.

**Alternatives considered**: leaving the copy (rejected: it is marked
temporary for this specification, and two copies of the stubs drift);
doing it in phase 2 against the AWS family's 0.2.0 (rejected: phase 1's
release already publishes the stubs, and the earlier the copy goes, the
shorter it can drift).

## Vehicles (T004, 2026-12-05)

Every test file that imports the AWS family, names the fixture's AWS
entries, or uses the shared harness, read whole by eight readers on
2026-12-05 (155 files). The vehicles are those of R5 and R6: **docker**
(the shared fixture's docker entries), **docker-2** (the second docker
runtime, T015), **local-2** (the second local backend, T015),
**double** (the test kit's cloud double, R6, proven in
`packages/system/tests`), **aws-only** (carried to the AWS family's
repository by T040) and **unaffected** (needs no change once the family
is gone). "Default" says whether the file's result depends on the
fixture's defaults being AWS's (T023). For a split file the last column
names each case by its vehicle; otherwise it names the cases that differ
from the file's vehicle. The readers' per-case notes (why each vehicle
shows the same behaviour) guided T016 to T023; the table keeps their
verdicts.

Files by vehicle: unaffected 81, docker 33, split 32, aws-only 4, docker-2 3, double 2.
Cases named apart: docker 228, unaffected 169, aws-only 47, double 32, docker-2 18, local-2 16.
T008 (2026-12-05) added one file the readers did not see, since it was then
a package's test: `tests/test_s3_only_tree.py`, aws-only.

| File | Tests | Vehicle | Default | Cases |
| --- | ---: | --- | --- | --- |
| `tests/posix_world.py` | 0 | docker | yes |  |
| `tests/test_a_load_enters_every_child_under_its_own_key.py` | 2 | split | no | docker: `test_each_starter_tree_enters_every_child_under_its_own_key`; unaffected: `test_the_fixture_enters_every_child_under_its_own_key` |
| `tests/test_alias_draws.py` | 2 | docker | yes |  |
| `tests/test_alias_index_agrees_with_the_instance_tables.py` | 4 | docker | no | `test_every_builder_in_an_instance_table_is_in_the_alias_index` unaffected |
| `tests/test_alias_pool.py` | 15 | split | yes | docker: `test_a_new_durable_machine_takes_the_next_name_once_and_the_line_is_burned`, `test_a_standing_machine_keeps_its_recorded_alias_and_draws_nothing`, `test_a_replacement_is_a_new_machine_and_draws`, `test_a_dry_run_draws_nothing_and_says_what_it_would_take`, `test_a_run_that_cannot_launch_draws_nothing`, `test_an_ephemeral_instance_draws_nothing`, `test_no_file_means_no_aliases_and_no_error`, `test_an_empty_pool_is_a_warning_and_the_launch_proceeds`, `test_validate_refuses_a_free_line_a_machine_could_not_take_and_counts_the_rest`, `test_the_alias_pass_writes_the_pool_name_onto_the_machine`; unaffected: `test_the_pool_reads_free_and_spent_lines_and_ignores_blanks`, `test_a_draw_comments_the_first_free_line_out_in_place_with_the_record`, `test_the_record_is_greppable_and_names_when_and_what`, `test_validate_is_silent_without_a_pool`, `test_the_pool_alias_is_one_of_the_names_the_machine_answers_to` |
| `tests/test_availability_zones.py` | 8 | double | no | `test_a_declared_zone_reaches_the_module_call` aws-only |
| `tests/test_aws_parity.py` | 10 | split | yes | aws-only: `test_aws_boot_image_query`, `test_aws_dispose_deregisters_and_deletes_snapshots`, `test_dispose_image_command_now_works_for_amis`, `test_aws_verification_over_ssm`, `test_an_aws_instance_may_be_ephemeral`, `test_session_command_tolerates_the_invocation_race`; docker: `test_user_data_ends_with_the_completion_marker`, `test_instance_userdata_runs_before_the_marker_and_is_a_launch_parameter`, `test_restamp_records_the_current_fingerprint_on_heads_and_retags`, `test_restamp_dry_run_changes_nothing` |
| `tests/test_bake_fingerprints.py` | 7 | docker | yes | `test_an_adopted_build_matches_on_its_tagged_prefix_and_a_baked_one_only_whole` unaffected; `test_a_bake_stamps_and_fingerprints_the_storage_types_of_its_runtime_alone` docker-2 |
| `tests/test_bake_selection.py` | 9 | split | yes | docker: `test_only_runtime_alone_is_every_image_baked_there`, `test_beside_only_it_narrows_to_the_runtime_and_never_adds`, `test_none_stays_the_empty_bake_surface`, `test_the_run_bakes_only_the_named_image_on_the_runtime`; docker-2: `test_every_entry_it_cannot_honour_is_refused_at_once`, `test_the_cli_passes_the_narrowed_selection_and_refuses_with_exit_2`, `test_apply_runtime_implies_the_scope_beside_only`; unaffected: `test_only_runtime_help_says_it_scopes_the_terraform_roots_too`, `test_the_only_runtime_help_says_it_narrows` |
| `tests/test_bake_sources.py` | 14 | split | yes | aws-only: `test_ena_and_sriov_reach_the_amazon_ebs_source_when_declared`, `test_security_group_ids_is_refused`; docker: `test_the_image_query_never_rewrites_the_entrys_own_query`, `test_an_entry_image_id_pins_the_vendor_image_and_skips_the_query`, `test_image_name_on_an_entry_is_refused`, `test_the_entry_disk_size_is_the_bake_disk_and_the_fingerprints`, `test_an_entry_config_reaches_its_own_templates`, `test_an_unsupported_rhel_major_is_refused_at_load_whatever_the_policy`, `test_image_variables_become_packer_variables`, `test_two_images_giving_one_variable_the_same_value_declare_it_once`, `test_two_images_giving_one_variable_different_values_are_refused`; unaffected: `test_an_image_variable_packer_cannot_take_is_refused`, `test_a_packer_string_default_is_quoted_and_the_version_variable_says_what_it_emits`, `test_a_qstring_is_quoted_by_default_and_prints` |
| `tests/test_bake_steps.py` | 19 | split | no | aws-only: `test_the_aws_settle_waits_while_systems_manager_runs_a_document`, `test_the_aws_settle_sees_the_agents_own_updater_too`, `test_the_aws_settle_does_not_judge_a_machine_that_only_just_booted`, `test_the_aws_settle_is_short_on_a_quiet_machine_and_does_not_find_itself`, `test_the_aws_bakes_wait_for_systems_manager`, `test_the_base_bake_itself_installs_what_the_starters_base_test_asserts`; docker: `test_every_bake_settles_before_anything_else`, `test_the_settle_writes_the_runner_and_does_not_use_it`, `test_a_bash_builder_that_says_how_its_script_runs_keeps_its_own_command`, `test_an_image_fingerprint_does_not_see_how_its_steps_run`; double: `test_every_package_step_the_system_emits_runs_through_the_runner`; unaffected: `test_a_step_that_meets_a_held_package_database_is_run_again`, `test_a_step_that_fails_for_another_reason_fails_at_once`, `test_a_database_that_never_comes_free_stops_the_step_after_its_tries`, `test_a_passing_step_runs_once_and_keeps_its_environment`, `test_the_execute_command_runs_through_the_runner_only_where_one_exists`, `test_the_settle_writes_the_runner_it_describes`, `test_a_runtime_without_session_manager_adds_no_wait`, `test_a_starters_base_test_names_only_what_a_base_carries` |
| `tests/test_bake_user.py` | 8 | docker | yes | `test_the_fixture_has_no_bake_user_finding` unaffected; `test_the_resolver_is_what_the_source_emits` aws-only |
| `tests/test_bootstrap.py` | 20 | unaffected | no | `test_a_quiet_interview_over_a_starter_writes_the_answers_and_the_root` docker; `test_the_secrets_script_names_every_guide_secret_and_no_value` docker; `test_the_secrets_keep_the_order_a_committed_root_has` docker; `test_the_generated_root_validates_with_tofu` docker; `test_a_regeneration_never_deletes_the_state_or_what_tofu_left` docker; `test_public_safe_passes_over_a_generated_root` docker; `test_the_command_runs_without_loading_and_refuses_by_name_under_quiet` docker |
| `tests/test_bootstrap_aws.py` | 10 | aws-only | no |  |
| `tests/test_bootstrap_coverage.py` | 9 | aws-only | no | `test_the_facts_know_which_backends_a_root_is_bound_to` local-2; `test_every_sections_coverage_is_a_table_in_the_readme_in_the_audits_words` docker; `test_a_section_audits_what_it_never_makes` unaffected |
| `tests/test_canonical_names.py` | 12 | docker | yes |  |
| `tests/test_capabilities.py` | 20 | split | yes | aws-only: `test_instance_module_keeps_original_image`, `test_the_ssm_profile_wins_the_bake_when_both_profiles_are_set`; docker: `test_base_image_bakes_admin_user_and_declared_prerequisites_dormant`, `test_a_base_image_declaring_posix_bakes_its_prerequisites_and_no_activation`, `test_declared_type_without_a_plugin_is_a_hard_failure`, `test_per_base_image_key_override`, `test_instance_image_bakes_activation_for_its_own_group`, `test_an_instance_image_of_a_posix_group_bakes_its_own_groups_activation`, `test_undeclared_identity_type_breaks_the_cycle`, `test_undeclared_storage_type_breaks_the_cycle`, `test_capabilities_resolve_through_pins_to_the_stamped_build`, `test_chain_inherits_the_root_stamp`, `test_launch_parameters_with_a_declared_enrollment_kind_are_by_reference_and_recorded`, `test_launch_parameters_are_immutable_after_launch`, `test_decommissioned_instance_is_whitelisted_and_forgotten`, `test_a_dry_run_never_asks_the_registry_for_a_hostname_claim`; double: `test_no_key_and_no_session_is_a_dead_end`, `test_session_mechanism_is_a_debug_path_and_bakes_the_agent`; unaffected: `test_private_key_material_is_refused`, `test_malformed_key_is_refused` |
| `tests/test_ci_perform.py` | 5 | docker-2 | no | `test_an_unscoped_run_still_wipes_and_regenerates_each_lifecycle` unaffected |
| `tests/test_committing_run_holds_to_pin.py` | 31 | unaffected | no | `test_a_committing_restamp_is_refused_before_it_computes_or_writes` docker; `test_the_operators_word_lets_a_committing_restamp_go_on` docker; `test_a_dry_restamp_over_a_pinned_tree_is_not_checked` docker; `test_a_committing_disposal_is_not_held_to_the_pin` docker |
| `tests/test_config_loading.py` | 8 | unaffected | no | `test_a_duplicate_state_backend_is_refused_naming_both_declarations` docker |
| `tests/test_config_owned_images.py` | 8 | split | no | docker: `test_the_tag_is_the_configuration_id_made_label_safe`, `test_every_generated_packer_source_carries_the_tag`, `test_another_configurations_image_is_not_foreign_and_an_untagged_one_still_is`, `test_state_import_never_adopts_another_configurations_image`, `test_relabel_adds_the_tag_to_a_recorded_image_that_lacks_it`; unaffected: `test_a_declared_group_never_seen_in_the_provider_is_a_note_not_drift`, `test_once_seen_an_absent_group_is_hard_drift_again`, `test_the_read_model_marks_a_group_seen_from_the_state_query_and_keeps_it` |
| `tests/test_config_resolution_e2e.py` | 5 | docker | no | `test_string_stage_resolves_config_document` unaffected |
| `tests/test_configuration_ownership.py` | 5 | split | yes | aws-only: `test_an_ebs_volume_of_our_name_that_is_theirs_is_absent_and_noted`, `test_an_s3_bucket_of_our_name_that_is_theirs_is_absent`, `test_aws_machine_lookups_skip_another_configurations_machine`; docker: `test_every_storage_and_instance_module_call_carries_the_id`; double: `test_relabel_gives_the_id_to_standing_storages_and_machines_that_lack_it` |
| `tests/test_container_runtime.py` | 15 | unaffected | no | `test_preflight_reads_the_daemon_in_one_line` docker |
| `tests/test_contract.py` | 15 | unaffected | no | `test_the_collector_pulls_the_declared_backends_from_the_context` local-2 |
| `tests/test_contract_example.py` | 8 | split | no | docker: `test_the_entry_structures_from_yaml_and_reaches_the_collector`, `test_a_dry_run_emits_the_backend_for_every_root_that_names_it`, `test_the_builder_reads_the_run_and_a_service_through_the_protocols_alone` |
| `tests/test_convergent_bakes.py` | 9 | docker | yes | `test_strict_state_query_reports_stale_but_does_not_fail_on_it` unaffected |
| `tests/test_credentials.py` | 10 | split | no | aws-only: `test_the_aws_client_config_passes_the_declared_values_through`; docker: `test_a_typo_inside_credentials_is_an_error_naming_its_path`, `test_absent_credentials_are_falsy_so_the_old_question_still_answers`, `test_through_the_loader_an_unknown_key_under_a_storage_roots_variables_names_the_field_and_the_key`; double: `test_declared_credentials_reach_the_model_and_convert_to_a_mapping`, `test_unset_fields_are_omitted_rather_than_passed_as_none`; unaffected: `test_a_runtime_needing_no_declaration_still_works`, `test_a_runtime_naming_no_argument_keeps_the_general_class_and_refuses_an_unknown_key`, `test_a_runtime_naming_its_own_class_gets_it_and_refuses_an_unknown_key_at_the_same_place`, `test_the_core_test_double_keeps_the_general_class` |
| `tests/test_declaration_checks.py` | 7 | unaffected | no | `test_the_builders_bucket_is_the_default_for_storages_naming_none` aws-only |
| `tests/test_decommission.py` | 9 | docker | yes | `test_undeclared_last_instance_still_gets_a_root_and_a_whitelisted_destroy` docker-2; `test_after_apply_hooks_honour_per_root_scoping` docker-2 |
| `tests/test_detach.py` | 7 | docker | yes | `test_aws_detach_whitelists_the_attachment_resource` aws-only; `test_gate_plan_requires_the_unmount_receipt` unaffected |
| `tests/test_docs_examples.py` | 20 | split | no | docker: `test_every_example_loads_and_validates`, `test_the_standard_trees_are_minimal`, `test_the_standard_trees_use_their_cloud_alone`, `test_every_example_is_a_whole_repository_a_team_can_copy`, `test_the_starter_perform_job_records_guards_performs_proves_and_records_again`, `test_an_unconfigured_copy_of_a_starter_skips_even_on_its_first_push_to_main`, `test_the_docker_starters_reach_step_writes_what_ssh_needs_and_refuses_half_a_pair`; unaffected: `test_the_complete_tree_declares_every_plugin_the_workspace_ships`, `test_every_marker_in_the_examples_opens_with_the_test_identity`, `test_the_prose_carries_no_em_dash`, `test_every_overlay_has_the_documented_shape`, `test_the_starter_justfile_parses_and_leads_with_the_contract`, `test_the_starter_workflow_has_the_three_jobs`, `test_the_built_release_carries_the_starters_byte_for_byte`, `test_every_starter_carries_the_same_ci_guide_and_it_is_release_owned`, `test_the_guides_secrets_table_is_the_workflows_gates`, `test_the_guide_has_github_in_full_and_gitlab_as_placeholders`, `test_each_starter_as_written_is_public_safe_once_its_values_are_filled`, `test_each_starter_shows_the_release_model_keys_and_a_release_line` |
| `tests/test_docs_image_sources.py` | 3 | split | no | aws-only: `test_the_translation_table_says_what_the_plugin_declares[aws-runtime-plugin]`, `test_the_readme_names_the_catalog_part_the_plugin_ships[aws-runtime-plugin]`; docker: `test_the_translation_table_says_what_the_plugin_declares[docker-plugin]`, `test_the_readme_names_the_catalog_part_the_plugin_ships[docker-plugin]`; unaffected: `test_the_contract_lists_the_vocabulary_once` |
| `tests/test_ephemeral.py` | 14 | docker | yes | `test_forget_ephemerals_drops_the_records_after_a_real_apply` docker-2 |
| `tests/test_extras.py` | 10 | unaffected | no | `test_a_word_no_extra_carries_is_unknown_with_the_registered_words_listed` docker |
| `tests/test_failure_records.py` | 6 | split | yes | docker: `test_an_earlier_runs_manifests_are_removed_before_the_bake`, `test_a_failed_phase_records_the_builds_that_completed_and_nothing_else`, `test_other_phases_record_nothing_after_a_failure`; unaffected: `test_the_runner_calls_the_failure_hook_instead_of_post`, `test_the_after_apply_hooks_run_after_a_failed_apply_so_what_applied_is_recorded`, `test_an_interrupted_run_is_journalled_as_interrupted_and_not_ok` |
| `tests/test_generations.py` | 15 | split | yes | docker: `test_a_launch_opens_an_inferred_generation_once`, `test_a_sanctioned_replacement_closes_and_reopens`, `test_mark_launched_opens_the_generation_and_forgetting_closes_it`, `test_an_ephemeral_opens_and_closes_within_its_run`, `test_a_machine_that_stood_before_the_ledger_is_adopted_not_invented`, `test_the_observation_confirms_an_inferred_generation`, `test_a_different_id_is_a_new_generation_and_ours_was_not_the_cause`, `test_silence_changes_nothing`, `test_the_same_id_again_is_the_same_machine`, `test_nothing_happens_in_a_dry_run_or_for_an_unlaunched_instance`, `test_the_report_names_the_generation_beside_the_identity`; unaffected: `test_the_ledger_opens_counts_and_archives`, `test_the_two_counters_stay_apart`, `test_noting_the_identity_turns_inferred_into_observed`, `test_the_ledger_is_its_own_file_and_launch_params_never_carry_the_counter` |
| `tests/test_headless_cli.py` | 12 | unaffected | yes | `test_validation_failure_exits_nonzero_with_a_summary` docker |
| `tests/test_hooks_tofu_roots.py` | 5 | docker | no | `test_the_plugin_installs_the_three_hooks` unaffected |
| `tests/test_hostname_claims.py` | 12 | docker | yes | `test_a_hostname_the_machine_can_take_has_no_problems` unaffected; `test_over_long_names_are_refused_with_the_budget_named` unaffected; `test_names_a_hostname_may_not_be_are_refused` unaffected |
| `tests/test_image_sources.py` | 41 | split | yes | aws-only: `test_the_aws_runtime_translates_the_query_into_its_own_words`; docker: `test_the_release_catalog_knows_the_families_the_plugins_serve`, `test_the_split_catalog_merges_back_to_exactly_what_the_one_file_held`, `test_each_runtime_ships_only_its_own_blocks`, `test_the_tree_layer_lands_on_the_releases_and_a_version_on_the_generic`, `test_the_effective_query_is_the_catalog_under_the_declarations`, `test_the_fingerprint_hashes_the_effective_query`, `test_validate_prints_every_resolved_query_in_both_vocabularies`, `test_validate_refuses_an_unknown_key_by_name_and_place`, `test_validate_refuses_an_entry_with_no_source_at_all`, `test_a_pinned_entry_needs_no_query`, `test_the_type_is_defaulted_from_what_the_family_is`, `test_a_type_that_does_not_serve_the_family_is_refused`, `test_a_family_nobody_serves_needs_a_declared_type`, `test_validate_names_a_tree_key_no_runtime_reads_and_refuses_nothing_for_it`, `test_a_qualified_runtime_with_no_source_is_refused_naming_its_word_as_written`; double: `test_the_stand_in_runtime_is_the_one_that_offers_a_local_target`, `test_a_family_is_what_the_catalog_says_it_is`, `test_validate_reads_a_named_stand_in_with_the_registrys_namespaces`; unaffected: `test_the_vocabulary_reads_the_old_spellings_and_refuses_the_unknown`, `test_an_override_lands_on_a_query_key_by_key`, `test_a_conflict_between_two_runtimes_parts_is_said_and_a_disputed_block_is_neithers`, `test_container_references`, `test_the_frozen_fixture_carries_the_trees_layer_and_nothing_else_changed`, `test_what_a_family_is_comes_from_the_declared_runtimes_and_not_from_one_installed_beside_them`, `test_a_qualified_word_names_its_runtime_and_a_word_that_names_none_changes_nothing`, `test_the_stand_in_reads_its_own_block_beside_the_declared_runtimes_and_nothing_else_of_its_part`, `test_where_two_plugins_share_a_runtime_word_the_qualified_word_reads_its_own_part`, `test_a_qualified_runtime_word_reads_the_block_its_bare_word_reads`, `test_every_installed_runtime_type_reads_one_block_whichever_form_it_is_written_in`, `test_two_runtimes_of_one_bare_word_each_read_their_own_part_and_no_collision_is_said`, `test_a_block_one_part_gives_for_another_runtimes_type_is_still_a_collision`, `test_a_trees_block_answers_its_runtime_bare_or_qualified_and_another_namespaces_key_does_not`, `test_a_tree_gives_two_runtimes_of_one_bare_word_blocks_of_their_own_by_qualified_keys`, `test_a_tree_key_that_names_no_installed_runtime_is_named`, `test_the_stand_in_named_by_a_namespace_not_its_own_cannot_serve`, `test_a_runtime_class_two_plugins_carry_is_read_under_either_qualified_form`, `test_a_namespace_that_holds_the_class_under_another_classification_is_not_the_runtimes`, `test_two_runtimes_of_two_classifications_that_share_a_bare_word_each_keep_their_own`, `test_one_runtimes_own_part_that_gives_a_familys_block_twice_differently_is_a_collision`, `test_a_runtime_class_two_plugins_carry_reads_one_query_whichever_qualified_form_is_written` |
| `tests/test_image_tests.py` | 6 | docker | yes |  |
| `tests/test_in_process_steps.py` | 10 | unaffected | no | `test_a_real_run_executes_its_deferred_system_steps_in_process` docker; `test_the_real_runner_releases_in_process_over_the_loaded_context` docker |
| `tests/test_instance_identity_address.py` | 1 | aws-only | yes |  |
| `tests/test_instance_roots.py` | 4 | docker | yes | `test_the_security_group_carries_the_configuration_tag` aws-only |
| `tests/test_justfile_contract.py` | 17 | unaffected | no | `test_preflight_reports_absent_sessions_and_exits_2` docker; `test_preflight_passes_with_static_keys_and_an_adc` double; `test_preflight_fails_on_a_credential_that_is_set_but_empty` docker |
| `tests/test_launch_playbook.py` | 7 | split | yes | docker: `test_playbook_mirrors_user_data`, `test_a_declared_enrollment_kind_is_rendered_into_both_launch_forms_by_reference`, `test_inventory_groups_by_owner_and_identity_type`, `test_launch_params_are_unchanged_by_the_emitter`; double: `test_the_fixture_tree_lists_its_storage_variables_in_declaration_order`; unaffected: `test_a_storage_builders_script_block_and_tasks_are_used_as_is`, `test_launch_variables_are_gathered_in_declaration_order` |
| `tests/test_lineage_pins.py` | 8 | docker | yes |  |
| `tests/test_load_failures.py` | 5 | split | no | aws-only: `test_lapsed_aws_keys_are_the_environments_failure_with_the_remedy_for_keys`; docker: `test_the_classifier_walks_the_cause_chain_and_names_nothing_it_does_not_know`; unaffected: `test_a_reserved_name_is_refused_under_validation_failed_not_a_traceback`, `test_a_shell_with_no_age_identity_is_told_so_in_one_line`, `test_an_unknown_failure_keeps_its_traceback_and_so_does_verbose` |
| `tests/test_login_proof_posix.py` | 6 | split | yes | docker: `test_a_stopped_posix_machine_is_skipped_and_never_started`, `test_only_standing_durable_instances_are_targets_on_posix`, `test_a_duplicate_hostname_fails_before_any_login`, `test_a_silent_registry_is_a_failed_check_not_one_server`; double: `test_a_standing_posix_instance_is_logged_into_and_the_verdict_recorded`, `test_a_refused_posix_login_names_the_client_output` |
| `tests/test_machine_type.py` | 4 | docker | yes |  |
| `tests/test_meta_state.py` | 15 | unaffected | yes | `test_module_sources_resolve_from_every_workspace_depth` docker |
| `tests/test_modifications.py` | 23 | docker | yes | `test_bash_item_requires_script_or_scripts` unaffected; `test_idempotence_is_declared_and_recorded` unaffected; `test_a_malformed_ensure_entry_is_refused_at_load_by_name` unaffected; `test_a_valid_ensure_comes_back_unchanged_so_no_fingerprint_moves` unaffected; `test_an_unquoted_octal_mode_renders_as_octal_not_decimal` unaffected; `test_the_item_renders_an_integer_mode_in_octal_and_stops_at_the_first_package_manager` unaffected; `test_the_package_line_installs_with_the_first_manager_and_fails_with_its_error` unaffected; `test_bash_configuration_user_and_execute_command_together_are_refused` unaffected; `test_bash_extra_arguments_is_refused` unaffected; `test_a_modification_with_no_builder_and_no_default_is_a_named_refusal` unaffected |
| `tests/test_module_sources.py` | 21 | unaffected | no | `test_every_plugin_ships_its_modules_under_its_namespace` docker; `test_every_entry_point_value_resolves_to_an_existing_directory` docker; `test_materialise_writes_and_stamps_every_module` docker; `test_an_edited_copy_survives_a_refresh_and_is_named_even_with_force` docker; `test_an_overridden_module_is_skipped_and_only_narrows` docker; `test_the_command_lists_and_writes` docker |
| `tests/test_nested_run_in_this_process.py` | 9 | docker | yes | `test_a_nested_run_whose_command_line_does_not_parse_is_a_usage_error_from_the_same_directory` unaffected |
| `tests/test_network_facts.py` | 12 | double | yes | `test_a_subnet_outside_the_vpc_is_refused` aws-only |
| `tests/test_neutral_tofu_root.py` | 7 | split | no | aws-only: `test_the_aws_root_imports_no_other_providers_runtime_or_root`; docker: `test_every_root_subclasses_the_neutral_bases`, `test_every_root_plugin_registers_the_tofu_version_checker`; unaffected: `test_the_docker_root_imports_nothing_of_aws`, `test_the_neutral_bases_import_no_provider_plugin`, `test_the_docker_pyproject_names_no_aws_package`, `test_the_docker_root_installs_and_registers_without_the_aws_root` |
| `tests/test_os_builder_entries_name_their_own_parent.py` | 4 | unaffected | no | `test_each_entry_names_its_own_os_builder_after_the_load` docker |
| `tests/test_os_types.py` | 8 | unaffected | no | `test_an_alpine_image_bakes_through_the_hooks` double |
| `tests/test_output_image_name.py` | 12 | split | yes | aws-only: `test_the_runtime_rules_themselves`; docker: `test_the_fixture_declares_its_names_without_a_timestamp`, `test_the_fixtures_prefixes_resolve_as_declared_and_have_no_finding`, `test_a_tree_that_declares_nothing_keeps_todays_names`, `test_the_os_builders_name_is_the_entrys_when_the_entry_names_none`, `test_an_images_entry_names_its_builds_and_the_deferred_lookup`, `test_a_template_naming_the_timestamp_is_refused`, `test_a_template_nothing_renders_is_refused`, `test_a_prefix_that_begins_anothers_on_one_runtime_is_refused`, `test_a_name_the_runtime_cannot_take_is_refused_naming_the_rule`; unaffected: `test_the_shadowing_property_is_gone_and_the_field_is_real_at_three_levels`, `test_the_docs_say_how_a_build_is_named` |
| `tests/test_package_sources.py` | 8 | docker | no |  |
| `tests/test_pins_per_runtime.py` | 4 | docker-2 | yes |  |
| `tests/test_posix_identity.py` | 25 | unaffected | yes | `test_a_launched_running_machine_of_a_posix_group_gets_its_accounts` docker; `test_no_accounts_are_sent_when_they_should_not_be` docker; `test_a_refused_script_is_logged_as_an_error_and_never_stops_the_run` docker; `test_the_aws_tunnel_is_ssm_start_ssh_session_with_the_runtimes_region_and_profile` aws-only; `test_verify_login_proves_a_posix_machine_as_its_proof_user` double; `test_a_posix_group_without_a_proof_user_is_skipped_naming_why` docker |
| `tests/test_posix_registry.py` | 15 | docker | yes |  |
| `tests/test_post_bake_tests.py` | 8 | docker | no |  |
| `tests/test_power_state.py` | 14 | split | yes | aws-only: `test_ec2_states_map_onto_our_words`, `test_ec2_terminated_means_gone`; docker: `test_a_stopped_instance_is_a_note_not_unavailable`, `test_an_unreachable_cloud_is_still_unavailable`, `test_a_pending_replacement_is_a_note_not_drift_in_the_strict_query`; unaffected: `test_silence_is_not_a_state`, `test_off_states_are_off_and_transitional_states_are_not`, `test_describe_names_a_stopped_machine_as_not_drift`, `test_a_running_machine_is_left_alone`, `test_a_runtime_that_cannot_answer_changes_nothing`, `test_a_stopped_machine_that_cannot_be_started_is_a_skip`, `test_a_stopped_machine_is_started_for_the_task_and_put_back`, `test_the_restore_survives_the_task_failing`, `test_provider_running_is_not_reachable` |
| `tests/test_preflight_refresh.py` | 11 | aws-only | no | `test_the_minutes_script_prints_whole_minutes_or_nothing` double |
| `tests/test_preflight_renew_line.py` | 8 | unaffected | no | `test_the_aws_plugins_absent_session_carries_its_login_through_the_line` aws-only |
| `tests/test_preflight_sessions.py` | 2 | split | no | aws-only: `test_static_keys_are_present_and_not_judged`; double: `test_preflight_never_closes_green_over_keys_it_cannot_judge` |
| `tests/test_provider_aliases.py` | 19 | docker | yes | `test_the_label_is_the_first_part_of_the_provider_hostname` unaffected; `test_ec2_gives_back_the_ip_name_and_a_self_named_host_has_nothing_to_give` unaffected; `test_a_suffixed_canonical_name_gives_the_bare_name_back_too` unaffected; `test_every_name_a_record_answers_to_is_a_claim` unaffected; `test_own_record_is_found_by_the_provider_id_not_the_name` unaffected |
| `tests/test_registration_namespaces.py` | 16 | unaffected | no | `test_the_same_class_under_two_namespaces_is_one_registration` docker; `test_the_installed_roots_resolve_the_checker_by_the_bare_word` docker; `test_every_installed_plugin_carries_the_namespace_of_its_distribution` docker |
| `tests/test_registry_takes_the_same_runtime_again.py` | 5 | unaffected | no | `test_the_same_runtime_instance_registers_again` docker-2; `test_another_instance_under_a_runtimes_name_collides` docker |
| `tests/test_release_grace.py` | 2 | docker | yes |  |
| `tests/test_release_lifecycle.py` | 4 | docker | yes |  |
| `tests/test_release_version.py` | 6 | unaffected | no | `test_the_starters_init_line_names_the_release` docker |
| `tests/test_release_whole.py` | 28 | unaffected | no | `test_the_release_owned_parts_are_the_whole_repository_minus_the_teams_yaml` docker; `test_init_config_on_an_existing_tree_writes_only_the_release_owned_parts` docker; `test_init_config_refuses_a_release_owned_file_that_differs_unless_forced` docker; `test_runtime_unchanged_compares_one_runtimes_directories_across_records` docker-2 |
| `tests/test_reserved_names.py` | 18 | unaffected | no | `test_an_item_of_any_kind_named_none_is_refused_where_its_file_is_read` docker; `test_every_word_is_refused_as_a_name_and_as_an_alias_through_a_load` docker; `test_every_named_model_class_refuses_every_word_as_a_name_and_an_alias` docker; `test_a_foreign_key_written_none_is_refused_and_default_still_resolves` docker; `test_a_state_backend_written_none_is_refused_not_put_on_the_default` docker |
| `tests/test_retention.py` | 7 | docker-2 | no | `test_retention_disposal_deletes_only_the_disposable_builds` docker; `test_retention_values_are_validated` docker; `test_transient_storages_on_an_ephemeral_runtime_are_torn_down_by_the_closing_phase` docker |
| `tests/test_roots_with_a_state_backend.py` | 3 | docker | no |  |
| `tests/test_run_scoping.py` | 9 | split | yes | aws-only: `test_sso_expiry_is_read_from_the_cache_without_touching_the_token`; docker: `test_follow_child_bakes_when_its_parent_bakes_in_the_same_run`; docker-2: `test_apply_runtime_implies_the_bake_filter_and_the_plan_says_so`, `test_a_scoped_run_refuses_bakes_outside_its_scope_before_any_bake`, `test_the_operator_may_allow_or_select_explicitly_and_a_dry_run_only_warns`, `test_only_runtime_scopes_the_terraform_roots_too`; double: `test_preflight_lines_flag_a_session_shorter_than_the_expected_run`, `test_an_expired_session_does_not_stop_the_load_and_the_loaded_tree_reports_it`; unaffected: `test_a_run_with_no_apply_scope_bakes_wherever_the_tree_says` |
| `tests/test_runner_gating.py` | 11 | unaffected | yes | `test_regenerating_one_lifecycle_leaves_the_others_untouched` docker |
| `tests/test_runtime_facts.py` | 6 | docker | no | `test_a_runtime_without_an_inventory_refuses` double; `test_describe_reads_the_aws_account_region_and_bucket_name` aws-only (added by T016: the account id and a bucket's cloud name, which no staying runtime declares); `test_apply_runtime_lets_that_runtimes_roots_apply_and_the_check_carries_it` docker-2; `test_every_justfile_recipe_calls_the_cli_with_options_it_actually_has` unaffected |
| `tests/test_s3_only_tree.py` | 1 | aws-only | yes | moved by T008 from `packages/aws-state-plugin/tests` (a whole stubbed run over the shared fixture); it reads the fixture's default `s3` backend, so T023's backend flip must mark one in `s3_only()` |
| `tests/test_scoped_runs.py` | 14 | split | yes | docker: `test_gated_sequences_clear_stale_planfiles_and_recheck_flags`, `test_only_scopes_the_bake_surface`, `test_only_leaves_terraform_roots_declarative`, `test_stale_scripts_of_unrequested_lifecycles_are_skipped`; docker-2: `test_list_valued_flag_scopes_the_apply_to_the_listed_roots`, `test_storage_transitions_are_recorded_only_for_roots_that_applied`, `test_only_with_runtime_scopes_to_that_runtime_alone`; unaffected: `test_apply_check_refuses_when_flag_is_off_now`, `test_apply_check_works_through_the_real_cli`, `test_apply_flag_allows`, `test_apply_check_refuses_an_unlisted_root`, `test_stale_planfile_is_refused_by_the_gate`, `test_only_with_unknown_name_is_a_hard_error`, `test_a_refused_only_changes_nothing_and_records_nothing` |
| `tests/test_shared_bare_words.py` | 6 | unaffected | no | `test_the_workspace_alone_prints_no_line` docker |
| `tests/test_state_backends.py` | 11 | split | yes | aws-only: `test_s3_backend_arguments_pass_through_when_set_and_stay_silent_at_default`, `test_refused_s3_keys_name_what_to_do`; docker: `test_the_flag_off_is_refused_naming_every_root_that_reads_a_producer`, `test_the_flag_off_names_each_consumer_and_its_producer`; local-2: `test_a_state_backend_alias_binds`; unaffected: `test_a_local_backend_path_has_one_spelling`, `test_a_local_backend_path_that_is_fine_still_loads`, `test_a_state_backends_declared_executable_must_exist`, `test_a_decrypted_backend_setting_is_written_as_its_ciphertext`, `test_the_flag_on_raises_nothing`, `test_the_previous_location_file_carries_no_record_only_key` |
| `tests/test_state_encryption.py` | 2 | split | no | aws-only: `test_every_declared_s3_backend_encrypts`, `test_every_emitted_backend_configuration_encrypts` |
| `tests/test_state_locations.py` | 14 | split | yes | docker: `test_two_roots_that_would_share_a_state_object_are_refused_before_anything_is_emitted`, `test_an_undeclared_backend_name_is_refused`, `test_migrate_state_on_a_dry_run_is_refused_before_anything_runs`; local-2: `test_every_root_resolves_a_location_the_run_records_and_the_emission_carries`, `test_the_chain_reads_the_runtimes_backend_when_the_root_is_silent`, `test_a_local_root_is_recorded_read_across_types_and_named_in_its_runner_script`, `test_the_chain_lets_a_root_name_its_own_backend_of_another_type`, `test_a_rebinding_with_nothing_deployed_passes_and_with_live_resources_is_refused`, `test_a_migration_run_emits_the_operation_for_that_root_alone`, `test_the_same_name_under_two_types_is_not_a_collision_but_two_roots_on_one_directory_are` |
| `tests/test_state_query.py` | 16 | docker | no | `test_state_query_is_a_registered_validator` unaffected; `test_an_unimplemented_lookup_is_reported_unavailable_not_dropped` unaffected |
| `tests/test_state_query_on_run.py` | 3 | docker | yes |  |
| `tests/test_state_query_verdicts.py` | 7 | unaffected | yes | `test_a_pinned_instance_never_launched_is_a_note_and_the_cloud_is_not_asked` docker; `test_the_state_query_notes_an_instance_whose_storage_root_has_no_state_yet` docker |
| `tests/test_storage_semantics.py` | 13 | split | yes | aws-only: `test_archived_ebs_lookup_expects_the_snapshot_not_the_volume`; docker: `test_a_declared_storage_with_a_tombstone_is_a_new_generation`, `test_an_undeclared_storage_is_a_whitelisted_destroy_with_its_wipe`, `test_an_undeclared_storage_whose_record_names_no_root_is_refused`, `test_archived_is_refused_where_the_builder_cannot_archive`; double: `test_single_attach_refusal_names_the_shared_alternatives`, `test_archiving_an_ebs_volume_snapshots_first_and_destroys_it`, `test_restoring_an_ebs_volume_creates_it_from_the_snapshot_then_deletes_it`, `test_destroying_an_archived_ebs_volume_deletes_the_archive_and_whitelists_nothing`, `test_declared_lifecycles_reach_the_modules_and_the_read_model`, `test_lifecycle_declarations_are_validated_per_builder`, `test_state_query_reports_a_declared_lifecycle_the_resource_lacks`; local-2: `test_the_instance_root_reads_storage_state_from_the_second_backend` |
| `tests/test_storage_state_machine.py` | 17 | split | yes | aws-only: `test_the_s3_lookup_asks_for_the_storages_own_bucket`; docker: `test_storage_read_model_is_the_instance_inventory`, `test_storage_runner_is_gated`, `test_new_storages_start_active_and_a_tombstone_regenerates`, `test_attach_rule_is_a_hard_failure`, `test_public_read_exempts_the_attach_rule`, `test_unknown_allowed_group_is_a_hard_failure`; double: `test_archiving_an_attached_storage_is_refused`, `test_archive_and_restore_are_legal_when_unattached`, `test_apply_off_run_records_no_transitions`, `test_destroy_transition_fires_plugin_action_and_whitelists_only_that_destroy`, `test_single_attach_cardinality_is_enforced`; local-2: `test_storage_root_takes_the_posix_gids_and_keeps_its_own_state`; unaffected: `test_absent_apply_flag_key_means_false`, `test_a_recorded_storage_that_left_the_yaml_is_a_planned_destroy`, `test_retired_all_value_and_per_instance_groups_are_rejected_at_load`, `test_gate_plan_whitelists_only_operation_driven_destroys` |
| `tests/test_storages_hold_no_parent.py` | 2 | unaffected | yes | `test_after_a_load_each_storage_is_found_by_its_own_id` docker |
| `tests/test_terraform_collector.py` | 27 | split | no | aws-only: `test_backend_config_file_contents`, `test_the_emitted_key_is_normalised`; docker: `test_a_collector_lives_with_its_run_and_sees_nothing_of_another`, `test_backend_block_when_enabled_is_partial`, `test_backend_config_empty_when_gated_off_or_unbound`, `test_default_backend_resolution`, `test_duplicate_backend_conflict`, `test_remote_state_datasource_when_enabled`, `test_remote_state_empty_when_gated_off`, `test_the_backend_record_carries_what_a_migration_needs`; local-2: `test_a_rebinding_to_a_different_backend_is_refused`, `test_the_chain_is_own_value_then_runtime_then_default`, `test_two_names_that_collapse_or_two_backends_on_one_prefix_are_refused`, `test_a_cross_backend_read_carries_the_producers_backend`; unaffected: `test_reset_clears_one_instance`, `test_workspace_isolation_and_dedupe`, `test_merged_version_emission`, `test_source_mismatch_aborts`, `test_global_cross_workspace_conflict`, `test_generate_terraform_block_golden`, `test_variable_redefinition_conflict`, `test_provider_config_and_variable_generation`, `test_provider_alias_and_bindings`, `test_explicit_alias_overrides_derived`, `test_a_state_location_is_the_normalised_tuple`, `test_a_registration_without_a_kind_cannot_render`, `test_the_backend_label_and_a_consumers_backend_are_the_kinds_type_and_the_record_keeps_the_registered_word` |
| `tests/test_two_runs_in_one_process_share_nothing.py` | 4 | docker | yes | `test_the_process_keeps_no_current_context_registry_or_catalog` unaffected |
| `tests/test_unknown_prefix.py` | 6 | docker | no | `test_the_new_prefixes_resolve` aws-only; `test_the_bare_word_is_named_only_when_one_class_answers_to_it` unaffected |
| `tests/test_update_policy.py` | 7 | docker | no | `test_apt_family_realizes_every_policy` unaffected; `test_dnf_pins_use_versionlock` unaffected; `test_a_bare_update_policy_name_stays_refused` unaffected |
| `tests/test_vendor_images.py` | 8 | split | yes | docker since T090 (each runtime declares its vendor line): `test_config_drift_passes_on_a_vendor_image_move_alone`, `test_the_guard_passes_the_vendors_image_moving_under_an_unbaked_base`, `test_the_guard_still_fails_a_vendor_move_beside_a_change_of_the_runtimes`; docker: `test_validate_prints_the_stand_in_per_os_builder_and_warns_on_a_query_naming_another_family`; unaffected: `test_the_vendors_image_moving_under_an_unbaked_base_is_named_and_not_behind`, `test_a_diff_cut_short_is_never_read_as_a_vendor_move`, `test_a_change_past_the_cut_is_not_excused`, `test_a_family_that_says_what_the_image_is_draws_no_warning` |
| `tests/test_version_checks.py` | 6 | unaffected | no | `test_a_checker_is_found_by_name_then_type_then_the_generic_default` docker |
| `tests/test_workload_probe.py` | 1 | docker | no |  |

Unaffected whole (55): `tests/cloud_starters/test_complete_starter.py`, `tests/containers/test_bake_steps_containers.py`, `tests/containers/test_docker_bake_live.py`, `tests/containers/test_docker_cycle_live.py`, `tests/containers/test_docker_starter_live.py`, `tests/containers/test_posix_containers.py`, `tests/golden.py`, `tests/stubbed_cli_child.py`, `tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py`, `tests/test_ci_runner.py`, `tests/test_ci_workflow.py`, `tests/test_committed_files.py`, `tests/test_contract_version.py`, `tests/test_docker_live_strict.py`, `tests/test_docs_parity.py`, `tests/test_editor_paths.py`, `tests/test_emit_by_reference.py`, `tests/test_encrypt_anywhere.py`, `tests/test_encrypted_values.py`, `tests/test_fixture_independence.py`, `tests/test_fixture_personas.py`, `tests/test_golden.py`, `tests/test_groups_and_users_name_their_own_builder.py`, `tests/test_identity_attributes.py`, `tests/test_identity_leaves_core.py`, `tests/test_identity_roots.py`, `tests/test_image_source_catalog_is_per_run.py`, `tests/test_import_closure.py`, `tests/test_in_bake_tests_enforce.py`, `tests/test_index_pins.py`, `tests/test_membership_removal.py`, `tests/test_mod_test_containers.py`, `tests/test_mod_tests.py`, `tests/test_package_metadata.py`, `tests/test_plugin_hooks.py`, `tests/test_podman_machine_host.py`, `tests/test_portable_run_scripts.py`, `tests/test_public_safe.py`, `tests/test_publish_tree.py`, `tests/test_qualified_builder_words.py`, `tests/test_quickstart_script.py`, `tests/test_recorded_ids.py`, `tests/test_registry_index_holds_current_ids_after_a_load.py`, `tests/test_release_probes.py`, `tests/test_retired_surfaces.py`, `tests/test_reuse_headers.py`, `tests/test_run_context_identity.py`, `tests/test_runner_scripts.py`, `tests/test_stale_attachments.py`, `tests/test_starter_publish.py`, `tests/test_starter_recipes.py`, `tests/test_take_recipe.py`, `tests/test_tests_named_for_behaviour.py`, `tests/test_tofu_lock.py`, `tests/test_with_released_families.py`.
