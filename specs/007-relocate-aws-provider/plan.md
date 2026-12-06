# Implementation Plan: The AWS provider family in a repository of its own

**Branch**: `feature/007-relocate-aws-provider` (started from `develop` on 2026-12-05; finished before phase 1's release), then `feature/007-remove-aws-provider` (from `develop` after phase 2's release, for phase 3), as spec 005 used two | **Date**: 2026-11-19, revised 2026-11-21 and 2026-12-05 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/007-relocate-aws-provider/spec.md`

## Summary

The AWS family (`cs-image-system-aws-runtime-plugin`,
`cs-image-system-aws-tofu-ebs-instance-plugin`,
`cs-image-system-aws-state-plugin`) leaves this workspace for
`infrastructurebuilder/cs-image-system-aws`, with its history, and
stands alone as it moves, in the shape the Google Cloud family's
repository has today: the SDK and the test kit from the index by range,
its own fixture, golden, harness, acceptance tests, CI, Spec Kit, the
installable rule, and a version line of its own from 0.2.0, released to
TestPyPI until 1.0. Here, the core's behaviours that the shared suite
proves through AWS move onto the docker family (the operator's answer),
and what docker cannot show is proven on a second, cloud-shaped double
runtime and a double storage in the test kit (research R6).

The work is spec 005's four phases (research R1). Phase 1 is the large
one: before anything leaves, the shared suite's vehicle changes from AWS
to docker, or to the test kit's double where docker cannot show a
behaviour (R6), for the 89 test files that name the AWS family's code
or the fixture's AWS entries today (998 tests; research R5). Phase 3
reuses the mechanism spec 005 built for a family released elsewhere
(`scripts/with-released-families`, which spec 008 extended to the Okta
plugin; research R12): the AWS family joins the two families there.

## Revision of 2026-12-05

Re-planned before any work on this specification, after specs 008 to
017 landed. Each change was read in the code, the indexes or the other
repositories on 2026-12-05 and is carried into the documents below.

- **The names** (spec 016): two of the three packages were renamed with
  their import packages, directories and namespaces
  (`aws-tofu-ebs-instance-plugin`, `aws_tofu_ebs_instance_plugin`,
  `aws-tofu-ebs-instance`; `aws-state-plugin`, `aws_state_plugin`,
  `aws-state`). Every document of this specification now uses the
  current names; the note of 2026-12-04 below is applied. The bare type
  words (`aws`, `tofu`, `tf-aws*`, `s3`) did not change.
- **Spec 008 is complete** (research R7): the Okta plugin is in its own
  repository, the shared fixture's groups and users are POSIX, and the
  shared CI gate holds `AWS_ROLE_ARN` alone. The precondition the
  operator set on 2026-11-21 is met. The Okta plugin's instance suite
  still carries a temporary copy of this harness's AWS stubs
  (`tests/instance/aws_stubs.py` there), to be replaced by
  `cs_image_system.aws_runtime.testing` once phase 1's release publishes
  it (research R15).
- **Releases go to TestPyPI until 1.0** (spec 013): the AWS family
  releases to TestPyPI only, by trusted publishing on its tag's push, as
  the Google Cloud family does, and its lock takes every name of the
  system from TestPyPI. This repository's release probe asks TestPyPI
  (`with-released-families --check test`) and pins each extra of a
  family released elsewhere at its newest release there. "PyPI only" in
  the first plan is withdrawn (research R11).
- **The three names already exist on TestPyPI** (research R11):
  `cs-image-system-aws-runtime-plugin` (49 releases there),
  `cs-image-system-aws-tofu-ebs-instance-plugin` and
  `cs-image-system-aws-state-plugin` (0.1.17.dev1 each), each with this
  repository's publisher. The AWS family's first release therefore needs
  no token upload (the trap of spec 016 was a new project); it needs the
  AWS family's repository added as a trusted publisher of each of the
  three projects before its tag is pushed, which is the operator's.
- **The installable rule** (spec 015 here; the Google Cloud family's
  spec 001): the AWS family's repository copies `scripts/installable`
  and the recipes that wait (`init`, `lock`, `lock-upgrade`, the
  release, `published`) from the Google Cloud family's, names changed
  (research R14).
- **Spec Kit there** (research R14): the Google Cloud family's
  repository was made a Spec Kit repository on 2026-12-04, its
  constitution 1.0.0 derived from this one's 1.4.0. Phase 2 does the same
  for the AWS family's repository, from the same sources.
- **The counts, re-read** (research R5, the Budget): 89 test files and
  998 tests depend on the AWS family (45 files and 495 tests import its
  code; 44 files and 503 tests name the fixture's AWS entries); the
  workspace holds 18 packages; the AWS family is 21 source files of
  3,624 lines, with 33 tests of its own in 739 lines; the shared golden
  holds 101 files, 58 of them the AWS family's.
- **The double, re-read** (research R6): unchanged since 2026-11-21
  (`double.py`, 143 lines, a container runtime); the second,
  cloud-shaped double and the double storage are still to be built.
- **The starter-selection defect, re-read** (research R9): still
  present in `tests/starter_support.py`. `tests/cloud_starters/` now
  holds `standard-gce`, `standard-aws` (the Okta starter, since spec
  008) and `complete`; `standard-aws-posix` joins them in phase 3.
- **Versions, re-read** (research R3): the AWS family is at the
  workspace's 0.1.17.dev1, pinned exactly on `base==0.2.6`,
  `hashicorp-utils==0.2.5` and `tofu-roots==0.2.5`; the contract is a
  range (`>=0.5,<0.6`, the contract at 0.5.5). The SDK READMEs that name
  the AWS family move the kit to 0.2.7 and the Terraform line to 0.2.6
  when phase 3 changes them (research R13).
- **Release traps, re-read** (research R13): spec 015 made a take wait
  until the release installs, so `UV_REFRESH=1 just take` is no longer
  needed; the release walk is `just release <version> [--full]` and the
  tag's push publishes.
- **The destination, re-read** (research R4): still one commit
  (`88cdab3`); public; GitHub's default branch still `main` (the
  operator's answer of 2026-11-21 makes it `develop`; not yet done).
- **What else this move makes false** (Principle X, below): the
  engine's README (spec 011), the Okta plugin's repository (its stub
  copy and its dependency comment), and the Google Cloud family's three
  READMEs, now under their new names.
- **Constitution 1.4.0**: this specification was written before 1.4.0,
  so it carries no "Advances (GOALS.md)" line (Principle I: those
  written before are not changed for it). The Constitution Check below
  is made against 1.4.0.

## Note of 2026-12-04: two of the AWS family's packages renamed

[Specification 016](../016-rename-package-consistently/spec.md)
renamed two of the three packages this plan moves, with their import
packages, package directories and namespaces:

| Named in this plan before 2026-12-05 | Now |
| --- | --- |
| `cs-image-system-tf-ebs-instance-plugin` (`packages/tf-ebs-instance-plugin/`, `cs_image_system.tf_ebs_instance_plugin`, namespace `tf-ebs-instance`) | `cs-image-system-aws-tofu-ebs-instance-plugin` (`packages/aws-tofu-ebs-instance-plugin/`, `cs_image_system.aws_tofu_ebs_instance_plugin`, namespace `aws-tofu-ebs-instance`) |
| `cs-image-system-tf-s3-state-plugin` (`packages/tf-s3-state-plugin/`, `cs_image_system.tf_s3_state_plugin`, namespace `tf-s3-state`) | `cs-image-system-aws-state-plugin` (`packages/aws-state-plugin/`, `cs_image_system.aws_state_plugin`, namespace `aws-state`) |

`cs-image-system-aws-runtime-plugin` and every bare type word are
unchanged. *Applied 2026-12-05:* every document of this specification
now names the new packages; the revision of 2026-11-21 below keeps the
names it was written with.

## Revision of 2026-11-21

Re-planned after spec 005 completed (merged, converged, released in
0.1.12, the Google Cloud family at 0.2.0 from its own repository) and
before any work on this specification. Each change was read in the code
on 2026-11-21 and is carried into the documents below.

- **The vehicle for the tests spec 005 re-hosted on AWS** (T039, T040,
  T046, T074 of spec 005: 13 files and two cases). They move a second
  time, onto docker by the operator's Q2 A where docker has the
  capability, and onto the test kit's double where it does not (R6 (a));
  each file's vehicle is listed in research R5. The counts are today's:
  46 test files import the AWS family's code (526 tests), 34 more name
  the fixture's AWS entries (363 tests). The 2026-11-19 figure of "about
  53 files" counted only the first kind.
- **Spec 008 lands before phase 1, not only before phase 3** (research
  R7, an operator's decision, default stated). Six of the shared
  fixture's eight images are owned by Okta groups, and the core refuses
  an Okta-owned image on a container runtime; their tests cannot move
  onto docker until spec 008 makes those groups POSIX.
- **Where the double's tests run** (research R6, chosen): in the core's
  own fixture and suite (`packages/system/tests`, run alone by `just
  test-core`), as a second double runtime type built on the kit's cloud
  base beside today's container double. The shared fixture cannot
  declare the double: `just fixture-live` loads it with the installed
  command, which registers no double.
- **The released-elsewhere mechanism** (research R12): phase 3 adds
  `aws` to `RELEASED_ELSEWHERE` in `scripts/with-released-families`, to
  the sync rule (`--no-extra aws`) in the `Justfile`'s `init` and
  `scripts/release.py`'s `SYNC`, and to the three tests that hold the
  rule. The private recipe `gcloud-with` is renamed `families-with`,
  since it layers in more than one family.
- **The starters' check** (research R9, corrected): `just
  test-cloud-starters` is a `full-test` leg and a step of CI's `live`
  job, not part of `just test`, and needs no cloud identity (its clouds
  are stubbed). `standard-aws` and `standard-aws-posix` join
  `standard-gce` and `complete` in `tests/cloud_starters/`.
- **A defect in the starter selection** (research R9, read): the
  helper `tests/starter_support.py` reads an executable's `type: tofu`
  as the AWS family's instance builder word, so `standard-docker` reads
  as needing the `aws` extra. Once the AWS family is absent, this
  repository would stop rendering its own docker starter. Phase 1 fixes
  the helper, since it blocks this specification.
- **CI identity** (research R10, corrected): once the fixture holds no
  AWS runtime, `AWS_ROLE_ARN` serves no step here. The plan drops the
  AWS identity steps from both workflows, as spec 005 dropped the
  Google Cloud one; removing the repository secret and the role's trust
  of this repository are the operator's.
- **Release traps** (research R13): the SDK READMEs of `base`,
  `hashicorp-utils` and `tofu-roots` name the AWS family; changing them
  under the published 0.2.1 needs `just sdk-bump kit last` and `just
  sdk-bump terraform last`. A take right after an upload can outrun
  PyPI. After any applying run, `just record` comes before the
  reference's push.
- **The destination, re-read** (research R4): still one commit
  (`88cdab3`); public; GitHub's default branch `main`; no Actions
  secret.
- **Versions, re-read** (research R3, R11): the AWS family is at the
  workspace's 0.1.12, twelve releases each on PyPI; its pins on `base`,
  `hashicorp-utils` and `tofu-roots` are exact at 0.2.1; the contract is
  already a range (`>=0.5,<0.6`).
- **The Budget** (below): measured from today's code, with the test
  count Principle VII asks for, which the first plan left out.
- **The statements this change makes false** (below): re-read; they now
  include the mechanism's files, the sync rule's quoted commands, the
  CI identity's rows in `docs/OPERATIONS.md`, and the Google Cloud
  family's READMEs, which link into this repository's AWS packages.
- **Complexity Tracking**: the order (spec 008 first) and the three
  releases are recorded as costs; the file count is today's.
- **The contract and the data model**: the stubs' home, the release
  script, the destination's state, the released-elsewhere table.
- **The definition of done** (constitution 1.2.0): the tasks end in
  convergence, the quickstart walk, the merge, the releases and the
  status lines (section "Definition of done" below).
- **The quickstart**: a step for the starters that need the cloud
  families; the reference step names the installed release, as spec
  005's did; the import search leaves out `tests/cloud_starters`; boxes
  renumbered and their versions bumped.
- **Spec statements the plan departs from** (the operator's to amend,
  listed in "Spec statements to amend" below).

## Technical Context

**Language/Version**: Python 3.13 (all repositories)

**Primary Dependencies**: as spec 005: uv workspaces, hatchling,
pytest, ruff, pyright, `git filter-repo`, bump-my-version; the SDK and
the test kit (`cs-image-system-system[testing]`) from TestPyPI by
range; here, `scripts/with-released-families` layers the families
released elsewhere in from the index for the commands that load a tree
declaring them; there, `scripts/installable` (the Google Cloud family's)
waits until what a lock or a release names can be installed

**Storage**: N/A (fixtures, goldens, Terraform modules as package data)

**Testing**: pytest; here `just test` with its isolated runs (the
double's tests in `test-core`), and `just test-cloud-starters` as a
`full-test` leg and a CI `live` step; there `just test` under the strict
session

**Target Platform**: the operator's local machine; GitHub Actions

**Project Type**: a compiler-like CLI with a plugin SDK; this feature
moves the last cloud provider family out

**Performance Goals**: N/A

**Constraints**: no AWS live cycle; the emission does not move except
as read file by file; every release goes to TestPyPI only and only its
third number moves (the AWS family's line starts at 0.2.0); releases,
the destination repository's settings, secrets and trusted publishers,
and every IAM write (the role's trust of a repository) are the
operator's; spec 008 has landed (research R7)

**Scale/Scope** (read 2026-12-05): three distributions, 21 source files,
3,624 source lines, 33 package tests in 739 lines; 89 top-level test
files name the AWS family's code or the fixture's AWS entries (998
tests), of them 45 import its code (495 tests), and 13 plus two cases
are spec 005's re-hosted ones; about 6 AWS-only files to move (research
R5); 58 of the shared golden's 101 files leave (`pckr-ebs-ans` 38,
`some-other-builder` 5, `open-tofu` 6, `aws-ebs`, `aws-efs`, `aws-s3` 3
each) and the run scripts and meta-state files change; 3 starters
declare AWS (`standard-aws`, `standard-aws-posix`, `complete`;
`standard-docker` and `standard-gce` only read as declaring it, by the
selection defect of research R9); the reference configuration keeps
every root's state in S3

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

Checked against constitution 1.4.0.

| Principle | How this plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | A plugin author, operators, an adopting team (spec). Written before 1.4.0: no "Advances (GOALS.md)" line is owed | Pass |
| II. Acceptance is executable | Quickstart steps 1 to 6; both repositories' `just test`; `just test-cloud-starters` (a `full-test` leg and a CI `live` step, strict, so an absent family fails rather than skips); the reference's drift check | Pass |
| III. Nothing irreversible by default | No live cycle; releases stop for the operator | Pass |
| IV. The emission is the contract | The AWS family's golden read file by file against the shared golden before anything here moves; the shared golden's changes (the second docker runtime in phase 1, the 58 AWS files in phase 3) and the core golden's (the double's additions) read file by file | Pass |
| V. Public by construction | Both repositories public; `just public-safe` on each | Pass |
| VI. Layers and no interference | The AWS family's tests depend on no other provider family; the core's rules stay proven by the core's own tests, on the test kit's double in `test-core`, where no provider is installed (R6, decided (a)); the Okta plugin's instance proofs moved with it (R7, spec 008, complete) | Pass |
| VII. Budget, subtraction | Below: workspace packages, source lines, contract members and test count, each with its reason | Pass |
| VIII. One source per fact | Installing a family released elsewhere is stated once, in `docs/OPERATIONS.md` "Installing a release", which gains the AWS family; its field tables move to its repository, as the Google Cloud family's did; the released-elsewhere extras are named once, in `scripts/with-released-families`; the installable rule there is the Google Cloud family's script, copied, not a second design | Pass |
| IX. Tests guard behaviour | Moved and re-vehicled tests keep their assertions; the double gets tests of behaviour, not of wording | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after the revision of 2026-11-21**: still passes. The
starters' check and the CI identity rows were corrected (research R9,
R10); no principle's result changed.

**Re-check after the revision of 2026-12-05**: still passes. Principle
I's new rule does not reach this specification; the AWS family's
repository adopts the constitution the Google Cloud family's did
(research R14); no principle's result changed.

### Budget (Principle VII)

Measured on `develop` on 2026-12-05 by spec 005's method (lines of
`*.py` under `packages/*/src` and `src`; tracked `*.py` under `tests`
and `packages/*/tests`, fixtures and goldens left out; a test is a
`def test_`). Phase 1 measures again on the branch before its first
change, and the expected column is restated from that figure.

| Measure | Today (2026-12-05) | Expected (this repository) | Reason for any growth |
| --- | --- | --- | --- |
| Workspace packages | 18 | 15 | none |
| Source lines | 51,689 | −3,100 to −3,500 | The AWS family's 3,624 leave, its stubs' new `aws_runtime/testing.py` with them; the test kit's second double runtime and its storage (R6 (a)) add about 150 to 500 |
| Test lines | 49,730 | −800 to −2,500 | The AWS family's own 739 and about 6 AWS-only files leave; most of the mixed files are re-vehicled rather than removed (spec 005's lesson: its fall was smaller than planned for this reason); the double's tests are new |
| Tests | 2,154 | −40 to −100 | The AWS family's 33 and the AWS-only cases leave; the double's cases and the mechanism's added cases are new |
| Contract protocol members | 0 changed | 0 | none |
| Golden files (shared) | 101 | 43, plus what the second docker runtime adds | none expected beyond the second docker runtime's files, read file by file |

**Restated after phase 1 (T025, 2026-12-05)**, measured on the branch by
the same method at `0c0f192a` (the full acceptance tests green):
workspace packages 18; source lines 53,172 (+1,483); test lines 55,919
(+6,189); tests 2,302 (+148); shared golden 101 (unchanged); core golden
60 (+28, the double's, read file by file in T014). The growth so far is
the test support the move needs and was under-estimated:

| Measure | After phase 1 | Expected after phase 3 (from 2026-12-05's figure) | Reason for any growth |
| --- | --- | --- | --- |
| Workspace packages | 18 | 15 | none |
| Source lines | 53,172 | −2,200 to −2,500 (to about 49,400) | The AWS family's 3,778 leave (its `testing.py` with them); what stays and grows is test support the core proofs need: the cloud runtime double (402 lines, the kit), its roots (525, `tofu-roots`' test support), the docker family's in-process daemon (+366 in its `testing.py`); the double alone is over the plan's 150 to 500 because the operator chose the faithful design (R6 "Settled") and the reviewers' gaps (sessions, credentials, a share root, a runtime bake user) were filled in it |
| Test lines | 55,919 | +4,000 to +5,000 | The re-vehicled cases are mostly docker or double twins of AWS originals kept as AWS-only until T053 removes them (116 marks); after T053 the AWS-only originals and the family's own 848 leave; the double's ~2,500 lines of core-suite cases are new |
| Tests | 2,302 | +40 to +100 | The AWS family's 44 and the AWS-only cases leave at T053; the double's, the daemon's and the helpers' cases are new |
| Contract protocol members | 0 changed | 0 | none |
| Golden files (shared) | 101 | 43 | none: T015 added no file |

**Measured after phase 3 (T078, 2026-12-06)**, on
`feature/007-remove-aws-provider` at `7e145bbe` by the same method (the
test files are the tracked `*.py` under `tests` and `packages/*/tests`
whose path holds neither `golden` nor `fixtures`; a test is a line
that starts a `def test_`; this reading gives 53,172, 55,919 and 2,302
at `0c0f192a`, the figures above):

| Measure | Expected after phase 3 | Actual | Reason for any figure outside its range |
| --- | --- | --- | --- |
| Workspace packages | 15 | 15 | in range |
| Source lines | −2,200 to −2,500 from 51,689 (to about 49,400) | 49,466 (−2,223; −3,706 from phase 1's 53,172) | in range |
| Test lines | +4,000 to +5,000 from 49,730 | 52,276 (+2,546; −3,643 from phase 1's 55,919) | Below the range. The estimate was written before T040 counted what leaves: 131 AWS-only cases in 47 files and seven files whole (three carried whole by T029, four left with no case), where the plan had "about 6 AWS-only files"; T053 also removed the helpers those cases alone used. What grew stays: the double's and the daemon's cases |
| Tests | +40 to +100 from 2,154 | 2,129 (−25; −173 from phase 1's 2,302) | Below the range, for the same reason: the 131 carried cases and the family's own 44 left, against the 148 that phase 1 added |
| Contract protocol members | 0 | 1 added | T090 (decided by the operator on 2026-12-05, after this table was restated): the runtime protocol gained `vendor_image_keys()`, so that the engine names no provider's image key; contract 0.5.5 to 0.5.6 |
| Golden files (shared) | 43 | 42 | One fewer: `generated/release/run-release.sh` left too, because the fixture's only image that declared a release was the AWS one (T052's record) |

The core golden holds 60 files, as after phase 1.

**After the converge run's tasks (T093 to T100, 2026-12-06)**, by the
same method: source lines +3 (words in `extras.py`'s docstring, no
code); test lines 52,282 (+6: the table's case for every family, less
the helpers T100 removed); tests 2,130 (+1 by this count, which leaves
out `tests/test_golden.py`'s new case with the other files whose path
says golden); golden files (shared) 48 (+6); the core golden 60.

The six golden files are growth, and this is its reason (Principle
VII): T097, which the operator decided on 2026-12-06 ("T097: a"). The
fixture's docker image declares a release and a second image is built
from it, so the shared golden pins `generated/release/run-release.sh`
and the five files of a second bake block
(`instance-image/pckr-docker/image-generation/block-001/`) again, and
`run-instance-image.sh` gains that block's line. Both are emissions of
the core and the Packer plugin, not of a provider. With the AWS images
gone they were pinned by the AWS family's golden alone, which meets a
change to them only once the system's release is on the index. Each
added file was read (Principle IV): the release script is byte for byte
the one this golden held before T052; the block's setup, plugins and
variables files differ from block-000's by the block's number alone;
its build file carries the settle step, the owning group's activation
and its verification for the second image, and no modification, since
the image declares none; its source file bakes from the first image's
series tag (`csis/fixture:imgfile-container-pckr-docker`) and labels the
build's parent `series:imgfile-container`.

The AWS family's repository starts from its one commit and holds what
left here (3,624 source lines, the 739 lines of its own tests, the
AWS-only files), plus its pipeline tests, fixture, golden, tooling
tests, and the Spec Kit files the Google Cloud family's holds.

### Statements this change makes false (Principle X)

From the inventory of 2026-11-19 (research R3, R8 to R10), re-read on
2026-11-21 and 2026-12-05:
`README.md`, `docs/PLUGINS.md`, `docs/DAILY_DRIVER.md` (and its quoted
sync command), `docs/OPERATIONS.md` (its "Installing a release" section
gains the AWS family; its quoted sync command; its rows for
`AWS_ROLE_ARN`, the federated-credentials step and the `[noaa]` shim),
`docs/CONFIGURATION.md` (its AWS field tables
move to the AWS family's repository), `docs/DESCRIPTION.md`,
`docs/DESIGN.md` (§1's rows stay true of the system with the family
installed; where they say a package is here, they say where it is),
`GOLDEN.md` (this repository's providers),
`docs/CI_RUNNER.md` (the runner image keeps the AWS CLI, for
configurations), `docs/INCIDENTS.md` and
`docs/CHANGES.md` (links only, pointed at the AWS family's repository at
its `v0.2.0` tag), the READMEs of `tofu-roots`, `base`,
`hashicorp-utils` (these three are inside published SDK wheels:
research R13), `engine` (spec 011; on the system's line, so no bump of
its own), `contract` (its namespace example stays true and is left
alone), `system`, `packer-plugin`, `docker-plugin`, `default-os-plugin`,
`local-state-plugin`, the fixture's README and `overlays/README.md`
(`aws-cycle-decommission.yaml` leaves),
`tests/fixtures/config/cfg/executables.yml`'s comments,
`src/cs_image_system/extras.py` and its test (the
`aws` extra's words), the root `pyproject.toml`, `.vscode/settings.json`,
the `Justfile` (`init`'s sync rule and comment, `gcloud-with`,
`test-cloud-starters` and its comment, `full-test-legs`' messages,
`fixture-live`'s comment), `scripts/release.py` (`SYNC`, its messages
and the probe's docstring, which names the families),
`scripts/with-released-families` (its docstring names two families),
the workflows' `live` jobs (the AWS identity steps, the gate and its
SKIPPED line go: research R10), the starters' and `_skeleton`'s
CI_SETUP.md (where they say the AWS family comes from this repository).

In the Google Cloud family's repository, whose READMEs are its own: the
links into this repository's AWS packages
(`packages/gcloud-runtime-plugin/README.md`,
`packages/gcloud-tofu-plugin/README.md`,
`packages/gcloud-state-plugin/README.md`) point at the AWS family's
repository; they reach TestPyPI with that family's 0.2.4 (SC-004: one
release of each repository, cut without touching the other two). This
specification planned to cut that release itself; since 2026-12-06 it is
the family's first release under its `gcp` names, cut by that
repository's own specification 002 (the operator's decision there), and
T085 waits for it.

In the Okta plugin's repository: `tests/instance/aws_stubs.py`, the
temporary copy of this harness's AWS stubs, gives way to
`cs_image_system.aws_runtime.testing` from the AWS family's release, and
the comments of its `pyproject.toml` and
`tests/test_aws_only_in_instance.py` that name this repository as the
AWS family's home say where it is now (research R15).

## Project Structure

### Documentation (this feature)

```text
specs/007-relocate-aws-provider/
├── plan.md
├── research.md
├── data-model.md
├── quickstart.md
├── contracts/aws-family-repository.md
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code

```text
# this repository
packages/{aws-runtime-plugin,aws-tofu-ebs-instance-plugin,aws-state-plugin}/   # phase 1: ranges, aws_runtime/testing.py; phase 3: removed
packages/system/src/cs_image_system/system/testing/                          # phase 1: the cloud-shaped double runtime and its storage (R6)
packages/system/tests/{fixture,golden}/, packages/system/tests/test_*.py     # phase 1: the double's declarations and tests (test-core)
tests/harness.py                    # phase 1: the AWS stubs out (into aws_runtime/testing.py), docker as the default vehicle
tests/starter_support.py            # phase 1: a word is read by its classification (R9)
tests/fixtures/config               # phase 1: a second docker runtime and a second local backend; phase 3: the AWS declarations leave
tests/test_*.py                     # phase 1: the 89 files re-vehicled or split (R5); phase 3: the AWS-only files leave
tests/cloud_starters/               # phase 3: standard-aws-posix joins; standard-aws's case takes the AWS family from the index
scripts/with-released-families, scripts/release.py                           # phase 3: `aws` released elsewhere (R12)
tests/test_with_released_families.py, test_package_metadata.py, test_extras.py, test_release_whole.py, test_release_script.py   # phase 3 (R12)
pyproject.toml, .vscode/settings.json, Justfile, .github/workflows/*.yml, docs/**, README.md, packages/*/README.md

# the AWS family's repository (the Google Cloud family's layout)
packages/{aws-runtime-plugin,aws-tofu-ebs-instance-plugin,aws-state-plugin}/
tests/{fixture,golden,pipeline,tooling,live}/
scripts/{full-test-legs,release,installable}
.specify/, .claude/skills/, specs/README.md   # Spec Kit (R14)
pyproject.toml, Justfile, REUSE.toml, LICENSES/, docs/{RELEASING,CONFIGURATION}.md, .github/workflows/{ci,publish}.yml

# the Okta plugin's repository (follow-up, R15)
tests/instance/aws_stubs.py         # removed: cs_image_system.aws_runtime.testing from the index in its place
```

**Structure Decision**: the AWS family's repository copies the Google
Cloud family's as it stands on 2026-12-05 (its scripts, Justfile,
tooling tests, publish workflow and Spec Kit files included); this
repository loses three more workspace members.

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| 89 test files change vehicle, 13 of them and two cases a second time (spec 005 moved those onto AWS) | AWS stays here throughout spec 005; it leaves now, and the core's proofs must stay here | Moving them straight to docker in spec 005 would have changed spec 005's scope; the operator chose to let spec 005 finish on AWS |
| A test-double runtime and storage in the test kit (R6, the operator's decision), a second runtime type beside today's container double | Ten core behaviours have no counterpart on docker (R6); the container double cannot take a cloud runtime's capabilities without changing the core golden it already emits | Without it, a core rule is proven only from the AWS family's repository, against released code |
| Three releases (R1) and the Google Cloud family's 0.2.4, each after the operator's word, and a follow-up in the Okta plugin's repository | The AWS family's SDK ranges and `aws_runtime.testing` must be on the index before its repository stands alone; the umbrella's `aws` extra must name a release that exists; the Okta plugin's stub copy waits for the published stubs | As spec 005: a path source to a sibling checkout hides the coupling the move removes |
| Spec Kit and the installable rule in a third repository (R14) | The operator made the Google Cloud family's repository a Spec Kit repository before its next specification, and the installable rule is how a family's lock and release stop racing TestPyPI | A family repository without them would be the one that cannot be specified or released the way the other two are |

## Definition of done (the constitution's, unchanged since 1.2.0)

`/speckit-tasks` ends the task list with these, in order, each with a
record of what was done and its evidence:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked step by step on the final code, each result
   recorded, and any box it corrects bumped.
3. The squash-merges into `develop` of `feature/007-relocate-aws-provider`
   (before phase 1's release) and `feature/007-remove-aws-provider`
   (phase 3), each branch kept; the AWS family's own branch squashed
   into its `develop` the same way; the Okta plugin's and the Google
   Cloud family's follow-ups merged on their `develop`.
4. The releases of research R1, each the operator's, each to TestPyPI:
   this repository's phase 1 release, the AWS family's 0.2.0, this
   repository's phase 3 release, and the Google Cloud family's 0.2.4
   (its READMEs' links, and SC-004's third repository; cut by that
   repository's specification 002 as its first `gcp` release); every run each one starts passed (`just
   release-watch <version>` here, its own watch there); the reference
   has taken the phase 3 release (`just take <version>`) with its drift
   check green.
5. `spec.md`'s status line and the row for 007 in `specs/README.md`
   say **complete**, with the date.

## Decisions in this plan

**Chosen** by this plan (the operator may overturn any): research R1
(the order), R6 placement (the double's tests in `test-core`, a second
double runtime type), R9 (the starters' selection fixed in phase 1;
`standard-aws-posix` in `tests/cloud_starters`; the `complete` dry-run
defect of spec 005's T078 recorded, not fixed), R10 (the AWS identity
steps leave both workflows), R11 (the line from 0.2.0, TestPyPI only
until 1.0), R12 (the mechanism extended; `gcloud-with` renamed
`families-with`), R13 (the SDK bumps; the contract left alone), R14
(Spec Kit and the installable rule copied from the Google Cloud
family's repository), R15 (the Okta plugin's stub copy replaced in a
follow-up there).

**YOUR DECISION** (the operator's, each with its default). The five of
2026-11-21 are answered (below, "Operator decisions of 2026-11-21");
the revision of 2026-12-05 adds three, all actions only the operator
can take:

- **The trusted publishers** (research R11). Default: before the AWS
  family's first tag is pushed, the operator adds
  `infrastructurebuilder/cs-image-system-aws`, its `publish.yml` and its
  `testpypi` environment as a trusted publisher of each of the three
  existing TestPyPI projects; after phase 3's release, this
  repository's publisher on them is left in place (it publishes nothing
  of them any more) unless the operator removes it.
- **The default branch** (research R4). Default: the operator sets
  `develop` as the AWS family's repository's default branch before
  phase 2's first push, as answered on 2026-11-21.
- **The AWS family's constitution** (research R14; task T033).
  Default: the operator ratifies it as 1.0.0, derived from this
  repository's 1.4.0 as the Google Cloud family's was, and the
  ratification is recorded with the operator's words in its Sync
  Impact Report.

## Spec statements to amend

Three statements of [spec.md](spec.md) were no longer true or were
contradicted by a decision the operator made after the spec was written.
The operator amended them on 2026-11-21 (Clarifications, last question);
the spec carries the amendments.

- **FR-008** says a behaviour docker cannot show is carried to the AWS
  family's repository or stated as no longer proven here. The operator's
  R6 (a) proves it here, on the test kit's double. Proposed: "...MUST be
  named, and proven here on the test kit's double runtime or storage
  (research R6)".
- **Edge case, the live jobs**: it says the starters' check validates
  with an AWS identity. It needs none (spec 005's T077: its clouds are
  stubbed); only `fixture-live` takes the AWS identity, and after phase
  3 no step does. Proposed: "...once the AWS family's declarations
  leave, no step here takes the AWS identity, and it is removed".
- **Why, "No destination exists yet"**: the operator created it on
  2026-11-19 (research R4). Proposed: a dated note, nothing rewritten.

The revision of 2026-12-05 finds one more statement no longer true, the
operator's to amend:

- **Input, Why and Key Entities** name
  `cs-image-system-tf-ebs-instance-plugin` and
  `cs-image-system-tf-s3-state-plugin`, which spec 016 renamed before
  this move (the move itself renames nothing, so FR-001 and the
  assumption on names stay true). Proposed: a dated note under Why
  naming the current packages, as this plan's note of 2026-12-04 does,
  nothing rewritten. *Amended 2026-12-05 on the operator's word (task
  T077).*

## Operator decisions of 2026-11-21

Asked one at a time after planning; each supersedes the default above where they differ.

- Spec 008 lands wholly before phase 1; then spec 003; then this specification.
- The AWS identity moves as spec 005's did: set for `cs-image-system-aws` before its first live dispatch; this repository's removed after phase 3's release reaches `main`.
- The new repository's default branch becomes `develop`.
- No live AWS cycle.
- The spec is amended as this plan wrote it (FR-008, the live-jobs edge case, the destination line).
