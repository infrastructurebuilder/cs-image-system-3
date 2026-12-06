---

description: "Task list for spec 007: the AWS provider family in a repository of its own"
---

# Tasks: The AWS provider family in a repository of its own

**Input**: Design documents from `specs/007-relocate-aws-provider/`

**Prerequisites**: [plan.md](plan.md), [spec.md](spec.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/aws-family-repository.md](contracts/aws-family-repository.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Every story ends in a command that passes or
fails (Constitution II); the moved and re-vehicled tests keep what they
assert, and the test kit's double, the starter selection and the
released-elsewhere mechanism get tests of their own.

**Organization**: tasks are grouped by user story. The plan's phases
(research R1) map onto them: phase 1 (prepare here, then release) is
Phase 2 below; phase 2 (stand alone there, then release) is US1; phase
3 (remove here) is US2 with US3's and US4's proofs; phase 4 (the
reference) and the definition of done are in Polish.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US4)

## Working rules

- Four repositories. `HERE` is
  `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3`, on two branches
  in turn, as spec 005 was: T001 to T026 on
  `feature/007-relocate-aws-provider` (finished by T026 before the
  first release), T052 to T083 on `feature/007-remove-aws-provider`
  (started by T052 from `develop`, finished by T083). Each is squashed
  into `develop` once and kept. `THERE` is
  `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-aws`, on
  `feature/007-relocate-aws-provider` from its `develop`. `GCLOUD` is
  `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-google-cloud` (read
  as the template; changed only by T085). `OKTA` is
  `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-okta` (changed only
  by T034). `REF` is
  `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig`, whose
  `develop` is caught up first (`git fetch && git merge --ff-only
  origin/main`) and never `main`.
- In GCLOUD, OKTA and THERE, clean the PATH of HERE's venv first:
  `export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v 'cs-image-system-3/.venv' | paste -sd: -)"; unset VIRTUAL_ENV`.
- Run Python as `uv run --no-sync python`; iterate with `just test-one
  <paths>`; the acceptance tests are `just test` at every checkpoint, in
  the repository the checkpoint names (HERE's takes about 8 to 12
  minutes).
- **The AWS part of the shared golden is the tripwire until T052.**
  Before T052, the 58 AWS files under `tests/fixtures/golden`
  (`pckr-ebs-ans`, `some-other-builder`, `open-tofu`, `aws-ebs`,
  `aws-efs`, `aws-s3`) must not change; every other golden change
  (the second docker runtime's, the core golden's) is read file by file
  and recorded (Constitution IV).
- **Releases are the operator's.** A task marked **RELEASE** stops: it
  records what the release must carry and waits for the operator's
  word. Every release goes to TestPyPI only (spec 013); `TEST_PYPI_TOKEN`
  is unset in the shell of any family release. Nothing is pushed,
  published or merged without the operator's word.
- **No AWS spending.** No task runs a live cycle (the operator's answer
  of 2026-11-21).
- A new file in a new folder needs `git add -N` before `just lint`.
- Never stage a file this feature did not change, in any repository.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | HERE's acceptance tests before any change: `develop` at `a4bd4c83` passed both workflows (CI and CI from scratch, watched 2026-12-05). The branch differs from it only in `specs/` (`git diff --name-only a4bd4c83 HEAD` names nothing else), so that proof stands for the branch's base. |
| T002 | Before-figures on the branch, 2026-12-05, by the plan's method: workspace packages 18; source lines 51,689; test lines 49,730; tests 2,154; shared golden files 101 (58 the AWS family's). The family's own: 21 source files, 3,624 lines; 33 package tests in 739 lines. |
| T003 | The left side of every golden comparison: `tests/fixtures/golden` and `tests/fixtures/config` at `a4bd4c83`, extracted with `git archive` to `/private/tmp/claude-501/-Volumes-MiniSSD-git-Work-Lynker-cs-image-system-3/88455cdf-b140-4f70-944b-d40eb30d95e3/scratchpad/007-before/` (139 files). The scratchpad is pruned, so the tree ids are the durable record: `a4bd4c83:tests/fixtures/golden` is `b8c1bdc86da98b798143e8184e605b90303ba0f7`, `a4bd4c83:tests/fixtures/config` is `94c56713418965f8bb75e95d74d340e70dcf7f26`; `git archive a4bd4c83 tests/fixtures/golden tests/fixtures/config` re-creates the copy. |
| T005 | The three manifests range on the SDK with their floors at the releases they are built against, as the docker family does: `cs-image-system-base>=0.2.6,<0.3`, `cs-image-system-hashicorp-utils>=0.2.5,<0.3`, `cs-image-system-tofu-roots>=0.2.5,<0.3` (not `>=0.2`: the low end of T045 would otherwise test against SDK releases older than spec 016's names); the contract stays `>=0.5,<0.6`, the internal pin exact. `tests/test_package_metadata.py`'s `SDK_BY_RANGE` admits the three (its rule `raised_inside_its_series`); `uv lock` changed nothing; `just init`; `just test-one tests/test_package_metadata.py`: 67 passed. |
| T009, T010 | `tests/test_starters_by_declaration.py::test_a_word_is_read_with_its_classification` failed first (`standard-docker` read as needing `aws`), then passed once `extras_a_starter_needs` read each `type:` word under its list's classification through `extras.extra_for`; the four cases pass. Now: `standard-aws` {aws, okta}, `standard-aws-posix` {aws}, `standard-docker` {docker}, `standard-gce` {gcloud, okta}, `complete` {all four}. |
| T051 (its decision) | 2026-12-05, the operator: "publishers checked. All have 2 trusted publishers at present (old and new)". Each of the three TestPyPI projects (`cs-image-system-aws-runtime-plugin`, `cs-image-system-aws-tofu-ebs-instance-plugin`, `cs-image-system-aws-state-plugin`) names `infrastructurebuilder/cs-image-system-aws`, `publish.yml`, environment `testpypi`, beside this repository's publisher. The release itself is still to come. |
| T004 | Eight readers read the 155 files whole (2026-12-05, workflow `wf_c9c692f1-eac`): by file, unaffected 81, docker 33, split 32, aws-only 4, docker-2 3, double 2; cases named apart: docker 228, unaffected 169, aws-only 47, double 32, docker-2 18, local-2 16; 54 files depend on the fixture's defaults. The table is research.md "Vehicles". |
| T011 | Settled with the operator (two questions, 2026-12-05): the neutral roots of `tofu-roots`, subclassed in the kit's `cloud_double` module; `cs-image-system-system` depends on `cs-image-system-tofu-roots`; declared in the core fixture (research R6, "Settled"). |
| T006, T007, T008 | Built in an isolated worktree (`wt/007-stubs`, workflow `wf_38e692c3-d54`) and reviewed by an independent reader (no defects). `cs_image_system.aws_runtime.testing` (new) holds the AWS stubs the harness held (`stub`, `stub_declared_networks`, `record_runtime_facts`, `network_map`, `no_machines`, `VPCS`, `VENDOR_AMI`; it imports only the contract, PyYAML and its own package); `tests/harness.py` calls it (`record_network_facts` is a wrapper). Each AWS package has a `test` extra, its own pytest settings and a surface self-check (no finding); its own tests import nothing from `tests/` (the s3-only dry run moved to `tests/test_s3_only_tree.py`, every assertion kept). Each package alone: 15, 3 and 28 passed; the harness's users: 92 and 158 passed. |
| T012, T013, T014 | Built in `wt/007-double`, reviewed: `packages/system/tests/test_cloud_double.py` (27 cases, every R6 row, conformance, no entry point) failed first on the missing module; `cloud_double.py` (657 lines, over the plan's 150 to 500: T025 restates the budget) subclasses `tofu-roots`' neutral roots, a disk shaped like EBS and a bucket shaped like S3; `cs-image-system-system` pins `cs-image-system-tofu-roots==0.2.5`. The core fixture declares it (runtime `aloft`, image builder `pckr-aloft`, roots `aloft-roots`, `aloft-disk`, `aloft-bucket`); the six loaders register its stub. Core golden, read file by file (the builder and the reviewer between them): 28 added, all the double's (`generated/base-image/pckr-aloft` 5, `generated/instance-image/aloft-roots` 4, `generated/instance-image/pckr-aloft` 10, `generated/storage/aloft-bucket` 3, `generated/storage/aloft-disk` 3, `generated/storage/run-storage.sh` 1, `meta-state/launch-params.yaml` 1, `meta-state/state-locations.yaml` 1); 3 shared files changed: `generated/base-image/run-base-image.sh` (the pckr-aloft build), `generated/instance-image/run-instance-image.sh` (the aloft-roots state line, build and instance phase), `meta-state/storage.yaml` (the two storages); every file the container double emits is byte-identical. The review's findings fixed when the branch was brought over: storage relabelling now changes the disk's and bucket's own tags, and the relabel case proves the tags and that a second plan is empty; the system README names its new dependency; `double.py`'s docstring (a comment only) no longer says no storage exists without a provider. `just test-core`: 467 passed, 0 skipped. |
| T015 | Built in `wt/007-fixture`, reviewed: every AWS entry of the shared fixture first names its own runtime and builders (the golden unchanged), then `docker-fixture-2`, `local-2` and `overlays/docker-cycle-decommission.yaml` are added with their README lines; `tests/test_qualified_builder_words.py` qualifies `local-2` too and the s3-only tree rewrites every removed backend. The shared golden: 0 files changed (the 58 AWS files included). |
| T023 | The fixture's defaults are docker's (`docker-fixture`, `pckr-docker`, `tofu-docker`, `docker-volume`, `local-dev`); the harness says so and exports `DOCKER`, `DOCKER_2`, `LOCAL_2`. The golden unchanged; every file the Vehicles table marks "Default: yes" ran (six batches); the four `test_state_locations` cases that fell through to the default backend name s3 in their copy (AWS's until T020), the s3-only tree marks its own default, and `test_storages_hold_no_parent` leaves a docker storage untyped. |
| T016 to T022 | Built in eleven worktrees (`wf_c243cb94-520`) on shared helpers (`wt/007-helpers`: an in-process docker daemon in `docker_runtime.testing`, the cloud double's sessions, credentials and catalog part, a share root in `tofu_roots.testing`, harness helpers), each group reviewed independently: no defects in T017, T020, T021c, T022a, T022b; defects in T016, T018, T019, T021a, T021b, T022c, which a fix workflow could not apply (its edits were refused by the permission system) and which were fixed by hand on the branch at the operator's word ("fix them yourself"): a list partly filtered by runtime proven on two cloud doubles; the S3 wipe case restored as AWS-only; the double's archive and restore cases check the snapshot's creation, its guard and its deletion; both login-proof target cases have machines to leave out; the docker effective-query case declares only the version, so the name must come from the catalog; listing a runtime selects both its storage roots; a backend on the runtimes' profile joins their session line (on the double); a runtime's own bake user (the double gains `ssh_username`); a present docker daemon in `preflight`'s output; a GitHub-alone bootstrap on the AWS starter kept as AWS-only; an order-free check of a shared session line. The eight core-suite files named for their tasks are renamed for what they prove, and the naming rule now refuses a task id. The full acceptance tests on the merged groups found the AWS bootstrap cases broken by T022c's new default starter (9 failures), fixed (`f5fd9f6a`). T090 then moved the three vendor cases. |
| T024 | `just test` at `0c0f192a`: lint, types, 2,981 passed, isolated runs core 537, kit 2, Terraform roots 8 and 8, collectors 42, docker 74, 74 and 41, each 0 skipped. The 58 AWS golden files unchanged (`git diff a4bd4c83 -- tests/fixtures/golden` empty). The search names, beside `tests/harness.py`, 32 files: each holds cases T004's table or a T016-T022 mark gives AWS-only (`test_bootstrap_aws.py` and `test_instance_identity_address.py` whole), and `tests/test_import_closure.py`, whose closure table names the AWS family's one internal edge (`aws_tofu_ebs_instance_plugin->aws_runtime`) and must lose it when T054 removes the packages. T016 is ticked with its three vendor-move cases left to T090 (since done). |
| T025 | The Budget restated in plan.md from the branch's figures: packages 18, source 53,172, test lines 55,919, tests 2,302; the expected column after phase 3 and the reasons for growth (the test support the core proofs need) are there. |
| T090 | Built in `wt/007-t090`, reviewed: the contract's runtime protocol gains `vendor_image_keys()` (contract 0.5.5 to 0.5.6 by hand; its README's member count 54 and version row), the kit's runtime base answers None (not declared; kit line 0.2.6 to 0.2.7 by `just sdk-bump kit last`, since the docker family's isolated run installs the published kit), the docker family declares `image` from the constant its source writes, the AWS family `image-id`; the engine reads the union of the installed runtimes' keys in config-drift and the named runtime's in runtime-unchanged, and the four keys it read before only for a runtime that has not declared (`UNDECLARED_VENDOR_IMAGE_KEYS`), so the Google Cloud family keeps its reading until its release declares. The three vendor-move cases run on docker, every assertion kept; new tests of the member's default, the engine's reading and both declarations. The review's one defect (a provider's name in an engine comment, which `tests/test_core_names_no_runtime.py` refuses) and its nits (the harness's unused `VENDOR_AMI`, the stale record rows) fixed when it was brought over. |
| T091 | Built in `wt/007-t091`, reviewed (no defects): docker's inventory names each image by its whole id (`full_id`, the id a bake records), so a released build is no leftover and a stray image is one; proven first-failing on the in-process daemon (the plugin's case, `tests/test_post_bake_tests.py`, `tests/test_runtime_facts.py`); the test that answered docker's inventory itself is gone, and the double's emptiness case keeps only the buckets docker has none of; the docker README says so. |
| T026 | On the operator's word ("Finish phase 1 and release with -- full", 2026-12-05): `feature/007-relocate-aws-provider` squash-merged into `develop` as `4d51f5dc` (the outcome, `---`, the plan, the trailer), the branch kept and pushed. Release 0.1.18.dev1 cut with `--full` (`v0.1.18.dev1` at `0f4c9f1a`; the full proof's 12 legs, none excluded; contract 0.5.6, kit 0.2.7, Terraform line 0.2.6; the families pinned at Google Cloud 0.2.3 and Okta 0.2.1). `just release-watch 0.1.18.dev1`: the tag's CI and Publish passed and TestPyPI installs `cs-image-system[all]==0.1.18.dev1`; `main`'s CI and `develop`'s CI from scratch passed; `develop`'s CI failed once at Docker Hub's anonymous pull limit (`toomanyrequests`) and passed on its rerun. The reference takes the phase 3 release, not this one (T086). |
| T027 | The operator set `develop` as the default branch of `infrastructurebuilder/cs-image-system-aws` (2026-12-05; GitHub's API answers `develop`). |
| T028, T029 | THERE's `feature/007-relocate-aws-provider` from `develop` (`88cdab3`); the local commit email set to the noreply address, as the other repositories have it. A fresh clone of HERE at `v0.1.18.dev1` filtered with `git filter-repo` (through `uvx`) to the three packages, their names before spec 016, the root `tfmodules/aws_*` they grew from, and the three whole AWS-only test files renamed under `tests/pipeline/`; merged into THERE's branch as `462eb9f` (116 commits). |
| T034 | In OKTA, `feature/aws-stubs-from-the-family` (`cf1545d`, from its `develop` at `927e541`, not pushed): `tests/instance/aws_stubs.py` removed, the instance suite on `cs_image_system.aws_runtime.testing` from 0.1.18.dev1 (the runtime plugin's floor `>=0.1.18.dev1,<0.3`), the comments and README say where the AWS family is going, `.claude/worktrees/` ignored; Okta's `just full-test` passed (235 tests at each end, the instance suite 109, the `standard-aws` starter leg), the instance golden unchanged. It merges with T088. |
| T030 to T049 (not T034) | Built in stages in worktrees of THERE (workflow `wf_3ea62f81-95b`) on `wt/007-build`, fast-forwarded into THERE's `feature/007-relocate-aws-provider` (at `977e45a`, not pushed). T030 to T033: GCLOUD's manifests, scripts (the installable rule), Justfile, tooling tests and Spec Kit, names changed; the dev group takes the system by `>=0.1.18.dev1,<0.2` from TestPyPI (83 packages locked); the family's manifests carry 0.2.0, the number its first release cuts; the constitution 1.0.0 of cs-image-system-aws, ratified on the operator's words "Ratify as derived (Recommended)" (2026-12-05), recorded in its Sync Impact Report. T035 to T039: the fixture from HERE's `a4bd4c83` AWS declarations on the core's POSIX identity; THERE's conftest and family helpers on `aws_runtime.testing`; the three carried files on them; the golden generated (75 files) and compared byte for byte with HERE's at `a4bd4c83` in THERE's `docs/GOLDEN-COMPARISON.md` (68 identical; 7 differ only by the docker lines; the 26 docker files absent). T040: 131 AWS-only cases from 47 HERE files carried into `tests/pipeline/*_aws.py`, each listed in THERE's `docs/CARRIED.md`; the reviewer compared every case's assertions with HERE's at `v0.1.18.dev1` (14 drop only a docker line, each said and still proven here). T041 to T043, T046 to T049: GCLOUD's neighbour and process tests, the qualified words (all four), `tests/live` with `just test-live` failing without a session, the READMEs (links into HERE by URL, the install line, the `complete` defect carried), `docs/CONFIGURATION.md` (46 field rows), README and RELEASING, CI on every push and publish by trusted publishing. Independent review: one defect, the low-end leg testing above the SDK floors (the system's test kit pins the newest kit), fixed by raising the floors to what the test kit requires (kit 0.2.7, Terraform line 0.2.6). T044: `just test` 258 passed, 0 skipped, ruff, REUSE 282/282, pyright 0. T045: `just full-test` passed, the low end installing exactly the floors (contract 0.5.0, base 0.2.7, hashicorp-utils and tofu-roots 0.2.6), 47 passed. |
| T050 | On the operator's word ("push the AWS branch", 2026-12-06): THERE's `feature/007-relocate-aws-provider` pushed at `977e45a`; its CI there passed (`verify` success; `live` skipped, dispatch only, no secret yet). Quickstart steps 1 and 2 from a fresh clone of that branch from GitHub (nothing else checked out): `just init` then `just test` 258 passed, 0 skipped; `just full-test` passed, its low end 47 passed. |
| T051 | On the operator's word ("merge and release the AWS family 0.2.0", 2026-12-06): THERE's branch squash-merged into its `develop` as `1590339` (the outcome, `---`, the plan, the trailer), the branch kept at `977e45a` with the family's 116-commit history. The first dry release refused a local `v0.2.0`: 60 stray local tags, never pushed (HERE's rewritten tags from the filtered history, and a `v0.2.0` of a Google Cloud commit an agent had fetched), were listed with their objects in the scratchpad and deleted. `just release 0.2.0` (index `test`, no token in the shell): the floors installable, `just full-test` passed, tagged `v0.2.0` (no commit: the manifests carried 0.2.0); `develop` and the tag pushed. The tag's Publish (build, testpypi) and CI (verify) passed, `develop`'s CI passed; `just published 0.2.0`: the three packages installable from TestPyPI, twice in a row. |
| T011, T013 (changed) | The full acceptance tests (2,868 passed, 1 failed) found the kit's import of `tofu-roots` against `tests/test_contract.py::test_the_core_imports_nothing_of_the_terraform_libraries`; the operator chose "Split it" (research R6, "Changed"). Built in `wt/007-split`, reviewed (no code defects; three stale comments, corrected when it was brought over): the runtime double stays in the kit (`cloud_double.py`, 330 lines); its roots, models, metadata and the storages' account are `tofu_roots/double_roots.py`, reached through `cs_image_system.tofu_roots.testing` (23 surface entries added, recorded with `just surface-record`); tests register both with `cloud_double.with_roots(roots_testing.cloud_roots)`; `cs-image-system-system` no longer depends on `tofu-roots`. The 27 cases keep all 115 assertions; the core golden unchanged; `just test-core` 467 passed, 0 skipped; `just test-terraform-alone` passed at both ends. The rows for T011 and T012 to T014 above describe the build before this change. `tofu-roots`' published contents changed, so `test-docker-alone` refused its own run (it installs the published 0.2.5 and found this tree's differs); the Terraform line moved by its third number at once (`just sdk-bump terraform last`: `hashicorp-utils` and `tofu-roots` 0.2.5 to 0.2.6; T072's later bump starts from 0.2.6). |
| T052 to T076, T079 (how) | Built by workflow `wf_86b8ec11-661` (2026-12-06) in four isolated worktrees, each from this branch at `bf1c2d14`: `wt/007-remove` (T052 to T056, T060) and `wt/007-mechanism` (T057 to T059, T061) side by side, then `wt/007-prove` on their merge (T062 to T068; the merge had no conflict), then `wt/007-docs` (T069 to T076, T079); a fifth agent reviewed the whole (`git diff feature/007-remove-aws-provider...wt/007-docs`, 275 files) in a detached checkout and ran the acceptance tests itself. The 30 commits were fast-forwarded into `feature/007-remove-aws-provider` (to `7e145bbe`), and the review's findings were then fixed on the branch (the rows for T052, T053 and T071, and T092). |
| T052 | `1ae4b9a9`. The branch already stood from `develop`. The fixture loses the AWS declarations: the blocks `aws-east2-runtime`, `aws-east1`, `west1` (runtime builders), `pckr-ebs-ans`, `some-other-builder` (image builders), `open-tofu` (instance builders), `aws-efs`, `aws-ebs`, `aws-s3` (storage builders), `my-deb-12`, `basic-rhel-9`, `basic-rh-10` (OS builders); the files `cfg/state-backends.yml`, `cfg/state-backends-2.yml`, `images/image1.yaml` to `image4.yaml`, `storages/storage0.yaml`, `base_images/base-images1.yaml` and `overlays/aws-cycle-decommission.yaml`; `instances/instances.yaml` loses `test` and `test2`; the README lines that named them are corrected. Decided by the builder: `rh10-container` becomes the default OS builder (the regeneration refuses a fixture with none); `cfg/executables.yml` keeps `aws-cli` (`tests/test_version_checks.py` reads it) and `cfg/image-sources.yml` keeps its `aws` blocks (`tests/test_image_sources.py` reads them; they now draw the "names no installed runtime type" warning). The shared golden, read file by file against `a4bd4c83` by the builder and again by the reviewer: 101 files to 42. **More than this task's wording expected, each AWS content and nothing else:** 59 files gone, not 58: the 58 AWS files and `generated/release/run-release.sh` (the only image that declared a release was the AWS one; `releases.yaml` is unchanged); 8 changed: `generated/base-image/run-base-image.sh` (the `pckr-ebs-ans` build), `generated/instance-image/run-instance-image.sh` (the `open-tofu` state comment, the two AWS builds, the `open-tofu` init, plan and gate), `generated/storage/run-storage.sh` (the three AWS storages), `meta-state/launch-params.yaml` (`test`, `test2`), `meta-state/state-locations.yaml` (`aws-ebs`, `aws-efs`, `aws-s3`, `open-tofu`), `meta-state/storage.yaml` (`default-bucket`, `efs-storage`, `mnt_data`), and the docker instance root: `tofu-docker-instance-generation.tf` (the three remote-state blocks of the AWS storages) and its `...-instance-container_test.tf` (`"ebs" = {}`, `"efs" = {}`); none added. `GOLDEN.md` said "exactly its AWS files" and now names the release script and the docker root's lines (the review's second defect). **What the shared fixture no longer exercises:** a release declaration, base images, and an image whose source is another image; the release lifecycle keeps its tests (`tests/test_release_lifecycle.py`, `tests/test_post_bake_tests.py`) and the core golden its `releases.yaml`, but no golden here pins the release run script now. Left for T081's reader to judge. |
| T053 | `5d23ee84`, `3b872102`. The 131 cases THERE's `docs/CARRIED.md` lists are removed from 47 files; `test_bootstrap_aws.py`, `test_instance_identity_address.py` and `test_s3_only_tree.py` removed whole (T029 carried them whole), and `test_aws_parity.py`, `test_preflight_refresh.py`, `test_availability_zones.py` and `test_preflight_sessions.py` removed once they held no case. Every kept function is byte-identical to `bf1c2d14` except two narrowed parametrizations (`test_docs_image_sources`, `test_image_sources`), `test_docs_examples`' `STANDARD_CLOUD`, `test_release_lifecycle` (no edit of `image1.yaml`), `test_state_locations` (`STATE_3` dropped) and `test_state_encryption.py` (it keeps its one uncarried case); the helpers those cases alone used are gone. `tests/harness.py` loses the `aws_testing` import, `VPCS` and the AWS stub (`record_network_facts` writes `{"runtimes": {}}`, its signature unchanged); `tests/test_core_names_no_runtime.py`'s guard stays. The reviewer checked the removals against CARRIED.md: of 144 removed test functions, 125 are listed there under the same file::case, the three whole files are in THERE's `tests/pipeline`, and the rest were replaced in their own file by broader cases that keep their assertions; **one was carried nowhere** (the review's first defect): T092. |
| T054 | `22cae10d`: the three packages removed with `git rm -r` (9,816 lines), and `tests/test_import_closure.py`'s closure table loses `aws_tofu_ebs_instance_plugin->aws_runtime`. |
| T055, T056 | `5a96885f`: the `aws` and `all` extras name the three by `>=0.2,<0.3`; their sources are `{ index = "testpypi" }`, as the other families'; their `testpaths`, `pythonpath` and pyright `extraPaths` are gone; `uv lock` moved the three from the workspace's 0.1.18.dev1 to 0.2.0 from TestPyPI; `.vscode/settings.json` equals the `extraPaths`. After the sync, the three, `boto3`, `botocore` and what only they needed are out of the venv. |
| T057 | `ec64feaa`: `RELEASED_ELSEWHERE = ("gcloud", "okta", "aws")` and its docstring; `tests/test_with_released_families.py` expects it (the pinned case compares as sets, since `pinned()` answers in the manifest's order): 18 passed. |
| T058 | `7746ba47`, `b3697c52`: `--no-extra aws` in the `Justfile`'s `init` and the comments that state the rule, and in `scripts/release.py`'s `SYNC`, `SYNC_FAILED`, `VENV_WILL_SYNC`, `RELEASED`, module docstring and `released_elsewhere_or_refuse`'s docstring. `tests/test_release_script.py` names the check once (`SYNC_CHECK`): the seven quoted strings, one word longer, had become four new sentence pins (`test_sentence_pins_only_fall`, 30 > 26). `tests/test_release_whole.py`'s set of names released elsewhere gains the three. 111 passed. |
| T059 | `b92c7e65`, `e26dd803`: `gcloud-with` is `families-with` in the `Justfile`, its two callers (`publish-starters`, `test-cloud-starters`) and their comments; `live_cli`'s comment names the AWS family too. |
| T060 | `d41aa36e`: `tests/test_package_metadata.py`'s `RELEASED_ELSEWHERE` holds the AWS family by `>=0.2,<0.3` and the published count is 13 (12 siblings, 8 by the extras); `tests/test_extras.py`'s `ELSEWHERE` names `infrastructurebuilder/cs-image-system-aws`. |
| T061 | `c490c601`: both workflows' `live` jobs lose the `HAVE_AWS_ROLE_ARN` gate and its FAILED line, the `configure-aws-credentials` step, the `[noaa]` shim, `AWS_REGION` and the comments that described them, and `id-token: write` with them (it served that federation alone); the step is "The fixture's live proof"; the job's `if:` stays (this repository, never a pull request). `tests/test_ci_workflow.py`: `test_live_proves_the_fixture_read_only_with_no_cloud_identity` and `test_live_runs_in_this_repository_alone_with_no_gate`. The secret and the role's trust are T087's. |
| T062 | `fe4d4022`, `709a42be`, `2fbb5890`, then `959c9691`, `b7ad3e2d`. After the merge of the two branches the kept tests that still leaned on what left were 52 failures and 4 errors; each is corrected: the links into the family's files point at its repository; the tests that read removed fixture files use `imgfile-container` (in a temporary copy where they change it); the floor counts are lowered with the old value beside each (contract dependents 17 to 14, registered models 30 to 23, packages 18 to 15, models in two runs >50 to >40, nested child commands >20 to >=9, in-memory roots 6 to 2, reserved-name models 22 to 20, installed modules 8 to 3); three expected sets shrank (the `source_image` kind of reference, the `release` script, the bootstrap sections `["github", "docker"]`). **The secret-scan tests use the GitHub-token shape:** `aws-access-key` came from the AWS runtime's `secret_patterns()`, so with the family absent this repository's own scan (its hook, its CI, the meta-state backstop) no longer refuses an AWS access key, as it stopped refusing the Google Cloud shape when that family left; whether the core's own rules should name it again was the operator's decision: "keep the scan as it is" (2026-12-06), so this repository's own scan refuses no provider's key shape, and each family's repository refuses its own. The first `just test` refused at the isolated runs: kit 0.2.7 and the Terraform line 0.2.6 are published (0.1.18.dev1) and their READMEs, which the wheels carry, had changed; `just sdk-bump kit last` (0.2.8) and `just sdk-bump terraform last` (0.2.7), which is T072's bump made early from the numbers as they stood. Quickstart step 3: the import search prints only `searched`; `uv pip list` names none of the three; `just test` at `b7ad3e2d`: lint, types 0 errors, 2,770 passed, isolated runs core 542, kit 2, Terraform roots 8 and 8, collectors 42, docker 75, 75 and 42, each 0 skipped; the reviewer's own run at `7e145bbe`: the same. And on the branch in the main checkout after the fast-forward and the two corrected documents, with the venv synced by the new rule (`just init`): lint, REUSE, types 0 errors, 2,770 passed, the same isolated counts, each 0 skipped (2026-12-06). |
| T063, T064 | `eeb23f0b`, in `tests/test_extras.py`: each of the three names, in `aws` and in `all`, is `>=0.2,<0.3` or an exact pin inside it (that a bump moves no range is `tests/test_package_metadata.py`'s); a copy of the fixture given an `s3` backend with the family absent is told `cs-image-system[aws]` in one line; `init-config --from standard-aws` writes the tree with the family absent and `validate` on it fails in one line naming `cs-image-system[aws]`. |
| T065, T066 | `80bd1e1b`: `tests/cloud_starters/test_complete_starter.py` stubs AWS with the family's own testing module from the index; `standard-aws-posix` validates and dry-runs every lifecycle; `standard-aws` and `complete` take the family from the index. `tests/test_starters_by_declaration.py`: with the family absent this repository renders `standard-docker` and none of `standard-aws`, `standard-aws-posix`, `complete`, each of which is named in `tests/cloud_starters`. `just test-cloud-starters`: 9 passed, the three families from the index by `>=0.2,<0.3` (the builder's run, and the reviewer's). |
| T067, T068 | `e2f6f2a4`: `tests/test_release_whole.py`'s case covers every family released elsewhere and that `just build` builds the workspace members only; `tests/test_release_probes.py`'s refusal case runs for the Okta plugin and each of the three AWS packages, and asserts that TestPyPI alone is asked. |
| T069 | `a7b75f0f`: `README.md`, `GOLDEN.md`, `docs/DESCRIPTION.md`, `docs/DESIGN.md` and `docs/PLUGINS.md` say where the family lives and that the shared fixture and golden hold docker alone; two figures left the prose (Principle VIII). `GOLDEN.md`'s sentence on what the golden lost is corrected after the review (T052's row). |
| T070 | `584a4596`: every quoted sync command in `docs/DAILY_DRIVER.md` and `docs/OPERATIONS.md` has `--no-extra aws`; "Installing a release" covers the AWS family; the `AWS_ROLE_ARN` row and the federated-credentials rows are gone; the `[noaa]` section is "The AWS profile shim" and covers the starter alone. |
| T071 | `125fc739`: `docs/INCIDENTS.md`'s 37 links into the family's packages point at `infrastructurebuilder/cs-image-system-aws` at `v0.2.0`, no link text changed; `docs/CHANGES.md` had none; `docs/CI_RUNNER.md` says the image keeps the AWS CLI and the Session Manager plugin for configuration repositories, and why. **Beyond "no other word"** (the review's third defect; FR-013, Principle X): the entry's paragraph "Since specification 003" said this repository's `live` jobs fail on a missing `AWS_ROLE_ARN`; a dated paragraph "Since specification 007" now says they hold no cloud identity and no gate. |
| T072 | `987f22e4`: the READMEs of `base`, `hashicorp-utils` and `tofu-roots` name the family's repository (a false sentence that their tests borrow the S3 kind from `aws-state-plugin` is replaced). No further bump: the kit is at 0.2.8 and the Terraform line at 0.2.7 since T062, neither released. |
| T073 | `d10b8dba`: the READMEs of `engine`, `system`, `packer-plugin`, `docker-plugin`, `default-os-plugin` and `local-state-plugin`; the contract's namespace example left as it is; `cfg/executables.yml`'s comments were corrected with T052. |
| T074 | `d38b68d8`: the docstrings and comments of `src/cs_image_system/extras.py` and `tests/test_extras.py` say the regenerate-and-compare check covers docker alone and the `aws`, `gcloud` and `okta` words are kept as those families register them; the table unchanged. |
| T075 | `bb849b3b`: `docs/examples/_skeleton/CI_SETUP.md` links each family's `CONFIGURATION.md` and names each family's repository and extra. |
| T076 | `15e170db`: `test-cloud-starters`' comment names the four starters and the three families; `full-test-legs`' messages name no family (`just full-test-legs list`). |
| T078 | Measured at `7e145bbe` by the plan's method (which reproduces phase 1's figures at `0c0f192a`) and written in plan.md's Budget: packages 15 (expected 15); source lines 49,466 (in range); test lines 52,276 and tests 2,129, both below their ranges, because T053 removed 131 cases and seven whole files where the plan had counted about six files; contract members one added (T090); shared golden 42, one under the expected 43 (the release run script); core golden 60. |
| T079 | `7e145bbe`: `docs/CONFIGURATION.md`'s AWS sections (the `aws` runtime, the networking rows, the `tofu` instance builder, the AWS storage builders, the `s3` backend) keep a short description and link THERE's `docs/CONFIGURATION.md`; every example that claimed to quote this fixture quotes what it declares now, the AWS examples beside them linked to THERE's fixture; six dead links to fixture files that left point there. |
| The review of phase 3 | Independent, at `7e145bbe`, 2026-12-06: `just test` exit 0 (2,770 passed, every isolated run 0 skipped) and `just test-cloud-starters` 9 passed, both run by the reviewer. Three defects: the uncarried classifier case (T092), `GOLDEN.md`'s sentence (corrected, T052's row), `docs/INCIDENTS.md`'s paragraph (corrected, T071's row). Two nits left as they are and said here: the fixture still declares `aws-cli` (>=2.32), which nothing in it uses but `just fixture-live` still checks for on PATH; `tests/test_mod_tests.py` no longer asserts that a debian-rooted image gets `debian:12` in one case (its parts stay proven in `tests/test_image_sources.py`). What checked out: nothing imports the family but `tests/cloud_starters/test_complete_starter.py`; the mechanism names `aws` wherever it names `gcloud` and `okta`; each changed golden file lost AWS content alone; versions moved by their third number only; all 42 distinct links into the family's repository name files that exist there. |
| T061, T062 (their CI) | CI on the pushed branch at `803db863` (run 47659676977, 2026-12-06): `verify`, `core-alone`, `docker-alone`, `terraform-alone`, `quickstart` and `live` all passed; in `live`, "The starters that need every provider" and "The fixture's live proof" both ran and passed with no AWS identity and no gate (step conclusions read, not the job's alone). |
| T092 | On the operator's word ("commit, push and merge the carried classifier case", 2026-12-06). The case is in THERE's `tests/pipeline/test_load_failures_aws.py` with every assertion as it stood at `v0.1.18.dev1` (identical there and at `bf1c2d14`); the file's docstring says when and why it was carried; THERE's `docs/CARRIED.md` lists it and names the two files T029 carried whole (`test_instance_identity_address.py`, `test_s3_only_tree.py`). Before the commit: the file's two cases passed, THERE's `just test` passed (lint, REUSE, types 0 errors, 259 passed, 258 before it, none skipped) and `just public-safe` found nothing. Committed on THERE's `feature/007-classifier-case` (`ad295e8`, pushed, kept) and squash-merged into its `develop` as `67ad96e`, pushed; `git diff develop feature/007-classifier-case` empty. THERE's CI passed on both pushes: `verify` success with its acceptance-test and public-safe steps run; `live` skipped, as it is dispatch only. A test and a document only, so the family needs no release for it. |

## Phase 1: Setup

**Purpose**: the before-state the budget, the golden comparison and the
proofs compare with.

- [X] T001 Record HERE's acceptance tests before any change in the Records table of `specs/007-relocate-aws-provider/tasks.md`: take them from the CI proof of `develop` at `a4bd4c83` (both workflows) and, since the branch differs from it only in specification files, record that; if it differs in anything else, run `just test`
- [X] T002 [P] Record the budget's before-figures with the plan's method (workspace packages 18; source lines 51,689; test lines 49,730; tests 2,154; shared golden files 101) and the family's own (21 source files, 3,624 lines; 33 package tests in 739 lines) in the Records table, re-measured on the branch
- [X] T003 [P] Keep the shared suite before the move as the comparison's left side: copy `tests/fixtures/golden` and `tests/fixtures/config` at the branch's base to the scratchpad directory, and record the copy's path and `git rev-parse HEAD:tests/fixtures/golden` in the Records table
- [X] T004 Write the vehicle table of research R5 as a section "Vehicles" of `specs/007-relocate-aws-provider/research.md`: one row per file of the 89 (45 importing `aws_runtime`, `aws_tofu_ebs_instance_plugin` or `aws_state_plugin`; 44 naming the fixture's AWS entries) and per harness-only file whose output depends on the default runtime, each with its new vehicle (docker; the second docker runtime; the second local backend; the double of R6), or **AWS-only** (carried to THERE by T040), with the case names where a file splits

---

## Phase 2: Foundational (phase 1: prepare here, then release)

**Purpose**: the family ready to leave while still in HERE, its stubs
published, and every core proof on a vehicle that stays. Blocks every
story.

### The family, ready to leave

- [X] T005 [P] Turn the family's exact SDK pins into ranges: `packages/aws-runtime-plugin/pyproject.toml` (`cs-image-system-base>=0.2,<0.3`, `cs-image-system-hashicorp-utils>=0.2,<0.3`), `packages/aws-tofu-ebs-instance-plugin/pyproject.toml` (the same, and `cs-image-system-tofu-roots>=0.2,<0.3`; its pin on `cs-image-system-aws-runtime-plugin` stays exact), `packages/aws-state-plugin/pyproject.toml` (`cs-image-system-base>=0.2,<0.3`); the contract stays `>=0.5,<0.6`; `uv lock`; `just init` (data-model "SDK dependencies": "Ranges only")
- [X] T006 Move the AWS stubs out of `tests/harness.py` (`_clouds()`'s AWS part, `_no_network()`, `_NoMachines`, and the AWS half of `record_network_facts`) into `packages/aws-runtime-plugin/src/cs_image_system/aws_runtime/testing.py` (new) as `stub(monkeypatch, retags=None, ...)`, `stub_declared_networks`, `record_runtime_facts`, in the shape of `GCLOUD/packages/gcloud-runtime-plugin/src/cs_image_system/gcloud_runtime/testing.py`; `tests/harness.py` calls it while the family is still here; compare with `OKTA/tests/instance/aws_stubs.py` so that copy can be replaced by it (research R15)
- [X] T007 [P] Give each of the three packages a `[project.optional-dependencies] test` extra and a `[tool.pytest.ini_options]` (its own `testpaths`, `--import-mode=importlib`) in the shape of `GCLOUD/packages/gcloud-runtime-plugin/pyproject.toml`, and a surface self-check test `packages/<package>/tests/test_keeps_to_the_surface.py` in the shape of GCLOUD's, `own` its import package and `family` naming `cs_image_system.aws_runtime` for the other two; any finding is fixed in the package's source
- [X] T008 [P] Make the three packages' own tests (`packages/aws-runtime-plugin/tests/test_aws_provider_specific_image.py`, `test_narrowed_credentials.py`; `packages/aws-tofu-ebs-instance-plugin/tests/test_instance_module_calls.py`, `test_narrowed_variables.py`, `test_storage_module_calls.py`; `packages/aws-state-plugin/tests/test_s3_only_tree.py`) import nothing from HERE's `tests/` (no `harness`), using the test kit and `aws_runtime.testing`, keeping what each asserts

### The starter selection (research R9)

- [X] T009 [P] Add to `tests/test_starters_by_declaration.py` the case that an executable's `type: tofu` (classification `executables`) maps to no extra, so `standard-docker` needs `{docker}` alone and `standard-gce` no `aws`
- [X] T010 Make `extras_a_starter_needs` in `tests/starter_support.py` read each `type:` word with its classification, by the rule `src/cs_image_system/extras.py` applies (`extra_for(classification, word)`), so T009 passes

### The test kit's double (research R6, decided (a))

- [X] T011 Settle how the double's launched subjects are emitted (the neutral root of `tofu-roots`, or a double instance builder in the kit, never an installed entry point) by reading `packages/tofu-roots` and `packages/system/src/cs_image_system/system/testing/double.py`; record the choice and why in research R6
- [X] T012 [P] Write the double's tests in `packages/system/tests/test_cloud_double.py` (new; `git add -N`), run by `just test-core` with no provider installed: for the cloud-shaped runtime, network facts (discovery, `validate --online` against the double, recorded facts), an SSH proxy command and a baked session agent, relabelling an instance in place (`lineage relabel`); for the double storage, archive and restore (`supports_archive`, its transitions), the single-attach cardinality rule and its refusal, a non-POSIX store's wipe before destroy and its lookup, data lifecycle rules, zonal storage and its availability-zone checks, relabelling a storage in place, and base-image prerequisites a storage type declares (the ten rows of research R6)
- [X] T013 Add the cloud-shaped double runtime on the kit's `CloudBuilderBase` and the double storage type to `packages/system/src/cs_image_system/system/testing/` (a new module beside `double.py`, which is unchanged), registered by a test as `double.py`'s is and never as an installed entry point; and T011's chosen instance emission
- [X] T014 Declare the double's runtime, storage and instances in the core fixture `packages/system/tests/fixture/` (beside `test-double`, which is unchanged); regenerate the core golden and read each added file in `packages/system/tests/golden/` file by file, recording them; nothing the container double emitted changes; T012 passes under `just test-core`

### The shared fixture's docker vehicles (research R5)

- [X] T015 Add to `tests/fixtures/config` a second docker runtime (in `cfg/runtime-builders.yml`, beside `docker-fixture`), a second `local` state backend (in `cfg/state-backends-3.yml`), and `overlays/docker-cycle-decommission.yaml` (in place of what `aws-cycle-decommission.yaml` proves), with `overlays/README.md` and the fixture's `README.md` saying so; regenerate the shared golden and read every change file by file against T003's copy: only the new runtime's and backend's files, the 58 AWS files unchanged; record each

### The core's tests move onto docker and the double

- [X] T016 Re-vehicle spec 005's T039 files by T004's table (research R5): `tests/test_convergent_bakes.py`, `test_bake_fingerprints.py`, `test_bake_selection.py`, `test_retention.py`, `test_ci_perform.py`, `test_vendor_images.py` onto `docker-fixture`, the second docker runtime and `pckr-docker`; `test_runtime_facts.py`, `test_post_bake_tests.py`, `test_decommission.py`, `test_detach.py` onto docker's inventory and session; `test_ephemeral.py` onto docker, its baked-session-agent case onto the double; each keeping what it asserts
- [X] T017 Re-vehicle spec 005's T040, T046 and T074 cases: `tests/test_nested_run_in_this_process.py` and `tests/test_two_runs_in_one_process_share_nothing.py` onto `docker-fixture`, `docker-volume` and `overlays/docker-cycle-decommission.yaml`; the overlay case of `tests/test_decommission.py` onto that overlay; `tests/test_instance_roots.py`'s plan-only ephemeral onto `tofu-docker`'s roots; `tests/test_pins_per_runtime.py`'s second runtime onto the second docker runtime
- [X] T018 Move the storage proofs to the double by T004's table: the core cases of `tests/test_storage_semantics.py`, `test_storage_state_machine.py`, `test_availability_zones.py` and the storage rows of the other files T004 marks "double", into `packages/system/tests/` where they need a cloud storage (they run in `test-core`), onto `docker-volume` where docker shows the behaviour; the AWS-shaped cases (S3 wipes, EBS zones as AWS answers them) are marked AWS-only for T040
- [X] T019 Move the runtime proofs docker cannot show to the double by T004's table: the core cases of `tests/test_network_facts.py`, `test_preflight_renew_line.py`, `test_preflight_sessions.py`, `test_power_state.py`, `test_instance_identity_address.py`, `test_login_proof_posix.py`, `test_posix_identity.py`, and the relabel cases, into `packages/system/tests/` where they need a cloud runtime, onto docker where it shows them
- [X] T020 Move the state proofs off `s3` by T004's table: `tests/test_state_backends.py`, `test_state_locations.py`, `test_state_query.py`, `test_state_query_on_run.py`, `test_state_query_verdicts.py`, `test_roots_with_a_state_backend.py`, `test_committing_run_holds_to_pin.py` onto `local-dev` and the second `local` backend; the S3-shaped cases are AWS-only for T040
- [X] T021 Re-vehicle the remaining importing files of T004's table (among them `tests/test_bake_sources.py`, `test_bake_user.py`, `test_config_owned_images.py`, `test_config_resolution_e2e.py`, `test_configuration_ownership.py`, `test_credentials.py`, `test_declaration_checks.py`, `test_docs_examples.py`, `test_docs_image_sources.py`, `test_generations.py`, `test_image_sources.py`, `test_import_closure.py`, `test_neutral_tofu_root.py`, `test_output_image_name.py`, `test_registration_namespaces.py`, `test_run_scoping.py`, `test_terraform_collector.py`) onto their T004 vehicles, keeping every assertion; each file's vehicle recorded
- [X] T022 Re-vehicle the 44 name-only files of T004's table (among them `tests/test_alias_pool.py`, `test_bake_steps.py`, `test_bootstrap.py`, `test_bootstrap_coverage.py`, `test_capabilities.py`, `test_contract.py`, `test_encrypt_anywhere.py`, `test_meta_state.py`, `test_modifications.py`, `test_module_sources.py`, `test_posix_registry.py`, `test_provider_aliases.py`, `test_qualified_builder_words.py`, `test_scoped_runs.py`, `test_update_policy.py`, `test_version_checks.py`) where they name an AWS entry for a core rule, onto docker's entries; names kept where the file tests the AWS family's own words (marked AWS-only for T040); each recorded
- [X] T023 Point `tests/harness.py`'s defaults (the default runtime and builders a `FixtureRun` uses when a test names none) at docker, so the harness-only files of T004's table run on docker; the golden comparison finds any whose output moves, each read and recorded
- [X] T090 (found by T016; the operator's answer of 2026-12-05: "Each runtime declares its line") The core recognises a vendor image's move only on the keys it hard-codes (`VENDOR_IMAGE_LINE` in `packages/engine/src/cs_image_system/engine/commands/emission.py`: AWS's `image-id`, Google Cloud's `source_image`, `source_image_name`, `image_name`), never docker's `image = "<name>@sha256:..."`. Each runtime declares the keys of its packer source that name the vendor's image: a new optional classmethod on the contract's runtime protocol (`packages/contract/src/cs_image_system/contract/runtime.py`; the contract moves by its third number, 0.5.5 to 0.5.6, by hand, as `tests/test_contract_version.py` holds), a default in the kit's runtime base answering "not declared", the docker family declaring `image`, the AWS family `image-id`; the engine reads the keys of the installed (config-drift) or named (runtime-unchanged) runtimes, and the hard-coded keys only for a runtime that has not declared, so the Google Cloud family, released elsewhere, keeps working until its own release declares them. Then `tests/test_vendor_images.py`'s three vendor-move cases (`test_config_drift_passes_on_a_vendor_image_move_alone`, `test_the_guard_passes_the_vendors_image_moving_under_an_unbaked_base`, `test_the_guard_still_fails_a_vendor_move_beside_a_change_of_the_runtimes`) move onto docker, every assertion kept
- [X] T091 (found by T016; the operator's answer of 2026-12-05: "Fix it in spec 007") The docker family's inventory (`DockerContainerBuilder.inventory` in `packages/docker-plugin/src/cs_image_system/docker_runtime/docker_runtime_builders.py`) names images by tag or short id while the core's `empty --runtime` and released-id checks compare full build ids, so a released build reads as a leftover on a real docker runtime: the inventory names each image by the id the core records, a test on the in-process daemon proves a released build is not a leftover, and the workaround in `packages/system/tests/test_cloud_double_runtime_facts_and_storage_types.py` / `tests/test_runtime_facts.py` (the test answering the inventory itself) goes where docker's own inventory can answer
- [X] T024 Checkpoint: `just test` passes in HERE, the isolated runs each with `0 skipped`, `test-core` with the double's cases; the 58 AWS golden files unchanged; `git grep -l "aws_runtime\|aws_tofu_ebs_instance_plugin\|aws_state_plugin" -- tests ':!tests/cloud_starters'` names only the AWS-only files of T004 and `tests/harness.py`'s call into `aws_runtime.testing`; record it
- [X] T025 Measure the budget on the branch with T002's method after T024, and restate the Budget table's expected column in `specs/007-relocate-aws-provider/plan.md` from it
- [X] T026 **RELEASE** (the operator's; research R1, phase 1): with the operator's word, finish `feature/007-relocate-aws-provider` with `git flow feature finish 007-relocate-aws-provider --squash --keep --push` (a squash message carrying the outcome, `---`, the plan and the trailer; `git diff develop feature/007-relocate-aws-provider` empty), then cut HERE's next release to TestPyPI (`just release <version> [--full]`, then `just release-watch <version>`), with the family still inside on the workspace's number, carrying the ranges and `cs_image_system.aws_runtime.testing`; record its version and that the release walk reported it installable (spec 015's wait); stop until it exists

**Checkpoint**: the family ranges on the SDK, its stubs are on TestPyPI,
and every core proof here rides on docker or the double.

---

## Phase 3: User Story 1 - The AWS family builds, tests and releases from its own repository (Priority: P1) 🎯 MVP

**Goal**: a fresh clone of THERE passes its acceptance tests against
published releases, with nothing skipped, and releases the family on its
own.

**Independent Test**: quickstart steps 1 and 2.

### History and layout

- [X] T027 [US1] **YOUR DECISION** (the operator's; research R4): GitHub's default branch of `infrastructurebuilder/cs-image-system-aws` set to `develop` (the answer of 2026-11-21); record when it is done; nothing is pushed to THERE before it
- [X] T028 [US1] In THERE, start `feature/007-relocate-aws-provider` from `develop` (`88cdab3`) with `git flow feature start 007-relocate-aws-provider`
- [X] T029 [US1] In a fresh clone of HERE at T026's release commit, run `git filter-repo` keeping `packages/aws-runtime-plugin`, `packages/aws-tofu-ebs-instance-plugin`, `packages/aws-state-plugin` and the AWS-only test files of T004's table, renaming those under `tests/pipeline/` (FR-005); merge the result into THERE's branch, keeping its `LICENSE`, `README.md`, `.gitignore` and `REUSE.toml` to be rewritten by T030 and T046
- [X] T030 [US1] Write THERE's root `pyproject.toml` from `GCLOUD/pyproject.toml`, names changed: the workspace of `packages/*`, never published; the dev group with `cs-image-system-system[testing]` and the core plugins the fixture declares by `>=<T026's version>,<0.2`; the `index-pins` group; `[tool.uv.sources]` with the three packages as workspace members and every name of the system on `testpypi`, never a path into HERE; the pytest settings with `-p cs_image_system.system.testing.strict`; the pyright settings; and its `REUSE.toml`, `LICENSES/` and `.gitignore` as GCLOUD's (data-model "Index")
- [X] T031 [US1] Copy GCLOUD's `scripts/installable`, `scripts/release` and `scripts/full-test-legs` to THERE's `scripts/`, and its `Justfile`, with the names changed (`gcloud` to `aws`, the three distributions, the family's repository): the five lifecycle targets, `lock`, `lock-upgrade`, `published`, `_wait-for-floors`, `_wait-for-ranges`, `_wait-for-lock`, `golden-regen`, `surface-check`, `test-live`, `public-safe` (contract "Installable rule", "Release")
- [X] T032 [P] [US1] Copy GCLOUD's `tests/tooling/` (`test_index_pins.py`, `test_installable.py`, `test_publish_commands_parse.py`, `test_release_refuses_a_held_version.py`) to THERE, names changed, so they hold THERE's lock, script and release (FR-011)
- [X] T033 [P] [US1] **YOUR DECISION** first (the operator's; default: ratify as derived, as GCLOUD's 1.0.0 was on the operator's word): the ratification of THERE's constitution, recorded with the operator's words in its Sync Impact Report. Then make THERE a Spec Kit repository from GCLOUD's (research R14): `.specify/` (scripts, templates, workflows, integrations), `.claude/skills/speckit-*`, `.specify/memory/constitution.md` as 1.0.0 of `cs-image-system-aws`, derived from HERE's 1.4.0 the way GCLOUD's was (its Sync Impact Report naming the source; its Users and Principle I fitted to the AWS family), and `specs/README.md` with GCLOUD's opening and an empty table

### The family's suite

- [X] T034 [P] [US1] In OKTA, once T026's release is on TestPyPI (research R15): on `feature/aws-stubs-from-the-family` from its `develop`, remove `tests/instance/aws_stubs.py`, import the stubs from `cs_image_system.aws_runtime.testing` in `tests/instance/test_golden.py`, `test_login_proof.py`, `test_posix_identity.py`, `starter/test_standard_aws.py` and `tests/test_aws_only_in_instance.py`, raise the floor of `cs-image-system-aws-runtime-plugin` in `pyproject.toml` to T026's version, correct its comments that name HERE as the family's home; `just lock`, `just test`; record; it merges with T088 (no Okta release)
- [X] T035 [US1] Build THERE's fixture `tests/fixture/` from the AWS declarations of T003's copy: `cfg/state-backends.yml`, `cfg/state-backends-2.yml`, `overlays/aws-cycle-decommission.yaml`, `storages/storage0.yaml`, `base_images/base-images1.yaml`, and the AWS blocks of `cfg/runtime-builders.yml`, `image-builders.yml`, `instance-builders.yml`, `storage-builders.yml`, `os-builders.yml`, `executables.yml`, `images/image1.yaml` to `image4.yaml`, `instances/instances.yaml`; its groups the core's POSIX identity (`posix-identity-plugin`), never Okta (data-model "Test dependencies": "Never another provider family; never the Okta plugin")
- [X] T036 [US1] Write THERE's `tests/pipeline/conftest.py` and `tests/pipeline/family.py` in the shape of GCLOUD's: `FIXTURE`, `GOLDEN`, the stubs (`aws_testing.stub` and the roots' stub), the family's run, stubs and root fixtures, the autouse logging isolation
- [X] T037 [US1] Make the tests T029 carried run on THERE's conftest and the test kit instead of HERE's `tests/harness.py`, keeping every assertion
- [X] T038 [US1] Add `tests/pipeline/test_golden.py` and `tests/regen_golden.py` to THERE in GCLOUD's shape, and generate `tests/golden/` once with `just golden-regen`
- [X] T039 [US1] Compare THERE's golden with T003's copy file by file: each of the 58 files under `generated/base-image/pckr-ebs-ans`, `generated/instance-image/pckr-ebs-ans`, `generated/instance-image/some-other-builder`, `generated/instance-image/open-tofu`, `generated/storage/aws-ebs`, `aws-efs`, `aws-s3` with the file of the same path, and the AWS lines of the shared run scripts and meta-state files; every difference explained and recorded (FR-009; Constitution IV)
- [X] T040 [US1] Carry to THERE's `tests/pipeline/` the AWS-only cases T004 and T016 to T022 marked, one test file per HERE file it came from (named `<file>_aws.py`), each named in the Records table with what it asserts (FR-004)
- [X] T041 [P] [US1] Add `tests/pipeline/test_broken_neighbour.py` and `tests/pipeline/test_leaves_the_process_alone.py` to THERE in GCLOUD's shape
- [X] T042 [P] [US1] Add `tests/pipeline/test_qualified_words.py` to THERE: a configuration that writes `aws-runtime/aws`, `aws-tofu-ebs-instance/tofu`, `aws-tofu-ebs-instance/tf-aws-ebs` and `aws-state/s3` loads and emits as the bare words do (spec story 3, scenario 2)
- [X] T043 [P] [US1] Add `tests/live/test_validate_online.py` to THERE (`validate --online` against the fixture's AWS account, read-only), excluded from `testpaths`, run by `just test-live`, which fails, never skips, without an AWS session; not part of `just test` or `just full-test`

### Its acceptance tests, its documents, its CI

- [X] T044 [US1] Make THERE's `just test` pass: lint, type check at zero errors, each package's self-check, the unit, tooling and pipeline tests and the golden, under the strict session; record the counts
- [X] T045 [US1] Make THERE's `full-test` legs pass, as GCLOUD's `scripts/full-test-legs` runs them: the low end of the SDK ranges (`uv sync --resolution lowest-direct`, the unit tests and self-checks); no starter is rendered there (the AWS starters are checked here by T065, research R9); record each leg (SC-001)
- [X] T046 [P] [US1] Correct THERE's three package READMEs: every relative link into HERE points to THERE's own file or to HERE by URL at `develop`; the install section says `uv tool install 'cs-image-system[aws]'` and links HERE's `docs/OPERATIONS.md` "Installing a release"; the runtime's README names the `complete` dry-run defect on `aws-east1` (spec 005's T078, research R9) as carried, not fixed
- [X] T047 [P] [US1] Move the field tables of the `aws` runtime, the AWS storage types (`tf-aws-ebs`, `tf-aws-efs`, `tf-aws-s3`), the `tofu` instance builder and the `s3` backend from HERE's `docs/CONFIGURATION.md` into THERE's `docs/CONFIGURATION.md`, the one source from now (Constitution VIII); HERE's sections are replaced by T079
- [X] T048 [P] [US1] Write THERE's `README.md` (what the family is, how an operator installs it, how a plugin author builds, tests and releases it, where its documents and specifications are) and `docs/RELEASING.md` from GCLOUD's, names changed
- [X] T049 [US1] Add THERE's `.github/workflows/ci.yml` and `.github/workflows/publish.yml` from GCLOUD's, names changed: CI on every push and every pull request (as GCLOUD's runs; corrected 2026-12-05: T050 needs CI on the feature branch) (fresh runner, `astral-sh/setup-uv`, OpenTofu with `tofu_wrapper: false`, `just init`, `just test`, `just public-safe`), the live test only by `workflow_dispatch` with `AWS_ROLE_ARN`; publish on a `v*` tag's push to TestPyPI by trusted publishing, environment `testpypi`
- [X] T050 [US1] Checkpoint: with the operator's word to push THERE's branch, quickstart steps 1 and 2 pass from a fresh clone of it; THERE's CI on the branch passes; record each leg
- [X] T051 [US1] **RELEASE** (the operator's; research R11): **YOUR DECISION** first: each of the three TestPyPI projects names `infrastructurebuilder/cs-image-system-aws`, `publish.yml`, `testpypi` as a trusted publisher (the operator adds them; record when). Then squash-merge THERE's branch into its `develop` (branch kept), cut `just release 0.2.0` (index `test`), and run `just published 0.2.0`; record the version, the Publish run and that the three install; stop until they do

**Checkpoint**: the family exists on TestPyPI at 0.2.0, released from
its own repository.

---

## Phase 4: User Story 2 - This repository no longer holds the AWS family (Priority: P2)

**Goal**: HERE's acceptance tests pass with no AWS package, tool or
identity, and nothing here imports the family.

**Independent Test**: quickstart step 3.

- [X] T052 [US2] Start `feature/007-remove-aws-provider` from `develop` (`git flow feature start 007-remove-aws-provider`), on which T052 to T083 run; then remove the AWS declarations from `tests/fixtures/config` (the whole files and blocks T035 took, `overlays/aws-cycle-decommission.yaml`, and the fixture's `README.md` and `overlays/README.md` lines that name them); regenerate the shared golden (`just golden-regen shared`) and read every change file by file against T003's copy: exactly the 58 AWS files gone and the AWS lines gone from the shared run scripts and meta-state files, nothing else; record each (FR-009)
- [X] T053 [US2] Remove the AWS-only files and cases T040 carried to THERE from HERE's `tests/`, and `tests/harness.py`'s call into `aws_runtime.testing`; `tests/test_core_names_no_runtime.py`'s guard stays
- [X] T054 [US2] Remove `packages/aws-runtime-plugin`, `packages/aws-tofu-ebs-instance-plugin` and `packages/aws-state-plugin` from HERE (`git rm -r`), and the AWS family's edge from `tests/test_import_closure.py`'s closure table (FR-006)
- [X] T055 [US2] Correct the root `pyproject.toml`: the `aws` and `all` extras name the three by `>=0.2,<0.3` (FR-010); remove their `[tool.uv.sources]` entries, `testpaths`, `pythonpath` and pyright `extraPaths`; `uv lock`; then T058's sync
- [X] T056 [P] [US2] Correct `.vscode/settings.json` to match the pyright `extraPaths` (held equal by `tests/test_editor_paths.py`)
- [X] T057 [US2] Add `aws` to `RELEASED_ELSEWHERE` in `scripts/with-released-families` (`("gcloud", "okta", "aws")`) and its docstring; update `tests/test_with_released_families.py` (research R12)
- [X] T058 [US2] Add `--no-extra aws` to the sync rule everywhere it is stated: the `Justfile`'s `init` and its comments, `scripts/release.py`'s `SYNC`, `SYNC_FAILED`, `VENV_WILL_SYNC`, the message at its line 284 and the module docstring, and `released_elsewhere_or_refuse`'s docstring (which names the families); update `tests/test_release_script.py`; `just init`
- [X] T059 [US2] Rename the private recipe `gcloud-with` to `families-with` in the `Justfile` and its callers (`test-cloud-starters`, the starters' publishing recipe at its line 631), and every test that names it
- [X] T060 [P] [US2] Add the AWS family to `tests/test_package_metadata.py`'s `RELEASED_ELSEWHERE` (by `>=0.2,<0.3`), and change its count of distributions published here from 16 to 13 (`len(_published()) == 13`; the 12 siblings and the 8 the extras provide are unchanged) and to `tests/test_extras.py`'s `ELSEWHERE` (`"aws": "infrastructurebuilder/cs-image-system-aws"`)
- [X] T061 [US2] Remove the AWS identity from both workflows' `live` jobs (research R10): in `.github/workflows/ci.yml` and `.github/workflows/ci-from-scratch.yml`, the `HAVE_AWS_ROLE_ARN` gate and its FAILED/SKIPPED lines, the `configure-aws-credentials` step, the `[noaa]` profile shim, `AWS_REGION`, and the comments that describe them (ci.yml's header line 20 among them); `fixture-live`'s comment in the `Justfile`; update `tests/test_ci_workflow.py`
- [X] T062 [US2] Checkpoint: quickstart step 3 passes (the import search prints only `searched`; `uv pip list` names none of the three; `just test` passes with the isolated runs each `0 skipped`); record it (SC-002, SC-005)
- [X] T092 [US2] (found by the independent review of T053, 2026-12-06) Carry `tests/test_load_failures.py::test_the_classifier_walks_the_cause_chain_and_names_nothing_it_does_not_know` (the AWS codes' case, as it stood at `v0.1.18.dev1`; T062 removed it here because it needs botocore, and T040 had not carried it) into THERE's `tests/pipeline/test_load_failures_aws.py`, every assertion kept, and list it in THERE's `docs/CARRIED.md` with the two files T029 carried whole that it does not name (FR-004, FR-008); THERE's `just test`; committed, pushed and merged into THERE's `develop` only with the operator's word

**Checkpoint**: HERE holds no AWS code and passes without it.

---

## Phase 5: User Story 3 - An operator sees no difference (Priority: P3)

**Goal**: with the family installed from its release, every command
behaves and emits as before.

**Independent Test**: quickstart steps 4 and 6.

- [X] T063 [US3] Test in `tests/test_extras.py` that the `aws` and `all` extras name the three distributions by `>=0.2,<0.3` and that a release bump moves no range; and the missing-extra case for an `s3` backend beside `test_validate_names_the_missing_extra_in_one_line`'s `gcloud` case: a copy of the fixture given an `s3` backend, with the family absent, is told in one line which extra installs it (research R8; spec edge case 1)
- [X] T064 [US3] Test that asking for the `standard-aws` starter with the `aws` extra absent says which extra it needs (spec edge case 2), in the file that holds the starters' absent-extra message today
- [X] T065 [US3] In `tests/cloud_starters/test_complete_starter.py` (or a new `tests/cloud_starters/test_aws_starters.py`): `standard-aws-posix` renders, validates and dry-runs every lifecycle on `cs_image_system.aws_runtime.testing`'s stubs; `standard-aws`'s case takes the family from the index; `just test-cloud-starters` passes with `families-with` layering in all three families (quickstart step 4; spec story 1, scenario 2)
- [X] T066 [US3] Extend `tests/test_starters_by_declaration.py`: with the AWS family absent, the starters this workspace renders exclude `standard-aws`, `standard-aws-posix` and `complete` and include `standard-docker` (T010's rule), and none of the excluded is skipped; each is rendered by T065 instead

---

## Phase 6: User Story 4 - Each repository releases on its own (Priority: P4)

**Goal**: no repository's release builds, tests or publishes another's
packages.

**Independent Test**: quickstart step 5 here; T032's release tests there.

- [X] T067 [US4] Test in `tests/test_release_whole.py` that the distributions `scripts/release.py` publishes hold none of the three, and that `just build` writes no wheel for them (quickstart step 5; SC-004)
- [X] T068 [US4] Test in `tests/test_release_probes.py` that `released_elsewhere_or_refuse` asks TestPyPI for the `aws` extra's range and refuses when nothing there meets it (spec story 4, scenario 1)

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T069 [P] Correct HERE's `README.md`, `docs/PLUGINS.md`, `docs/DESCRIPTION.md`, `docs/DESIGN.md` (where §1 or the text says a package is here, it says where it is) and `GOLDEN.md`: the family lives in THERE, is installed by the `aws` extra, and the shared golden holds docker alone
- [X] T070 [P] Correct `docs/DAILY_DRIVER.md` (its package list and quoted sync command) and `docs/OPERATIONS.md` ("Installing a release" gains the AWS family; its quoted sync command; the rows for `AWS_ROLE_ARN`, the federated-credentials step and the `[noaa]` shim go): installing a family released elsewhere is stated once, there (Constitution VIII)
- [X] T071 [P] Point the links of `docs/CHANGES.md` and `docs/INCIDENTS.md` into the family's files at THERE at its `v0.2.0` tag, changing no other word; `docs/CI_RUNNER.md` keeps the AWS CLI (for configurations) and says why
- [X] T072 [P] Correct the SDK READMEs that name the family (`packages/base/README.md`, `packages/hashicorp-utils/README.md`, `packages/tofu-roots/README.md`), then `just sdk-bump kit last` and `just sdk-bump terraform last` (0.2.6 to 0.2.7, 0.2.5 to 0.2.6; `BUMPVERSION_ALLOW_DIRTY=true` if the tree is dirty) (research R13); the contract's README is left alone
- [X] T073 [P] Correct the other READMEs that name the family: `packages/engine/README.md`, `packages/system/README.md`, `packages/packer-plugin/README.md`, `packages/docker-plugin/README.md`, `packages/default-os-plugin/README.md`, `packages/local-state-plugin/README.md`; and the comments of `tests/fixtures/config/cfg/executables.yml`
- [X] T074 [P] Correct `src/cs_image_system/extras.py`'s words about the `aws` extra (where it comes from) and its test; the words themselves do not change
- [X] T075 [P] Correct `docs/examples/_skeleton/CI_SETUP.md` (from which every starter's is rendered) where it says the AWS family comes from this repository
- [X] T076 [P] Correct the `Justfile`'s `test-cloud-starters` comment and `full-test-legs`' messages (they name the Google Cloud family alone)
- [X] T077 Add a note under Why in `specs/007-relocate-aws-provider/spec.md` naming the current packages, as plan.md's note of 2026-12-04 does, nothing rewritten, only with the operator's word (plan "Spec statements to amend"). *Done 2026-12-05 on the operator's word ("apply all the edits for 007"), with the header's branch line.*
- [X] T078 Measure the budget again with T002's method and write the actual figures beside the expected ones in the Budget table of `specs/007-relocate-aws-provider/plan.md`, with a reason for any figure outside its range
- [X] T079 [P] Correct HERE's `docs/CONFIGURATION.md`: the AWS sections keep a short description and link THERE's tables (T047)
- [ ] T080 Checkpoint: `just test` and `just full-test` pass in HERE; record them
- [ ] T081 `/speckit-converge` on this specification after the last implementation task, by an independent reader; every task it appends done
- [ ] T082 Walk `specs/007-relocate-aws-provider/quickstart.md` steps 1 to 5 on the final code and record each result in the Records table, bumping any box it corrects
- [ ] T083 With the operator's word: squash-merge `feature/007-remove-aws-provider` into HERE's `develop` with `git flow feature finish 007-remove-aws-provider --squash --keep --push` and a squash message carrying the outcome, `---`, the plan and the trailer; `git diff develop feature/007-remove-aws-provider` empty
- [ ] T084 **RELEASE** (the operator's; research R1, phase 3): HERE's release without the family (`just release <version> [--full]`, `just release-watch <version>`); the probe finds 0.2.0 on TestPyPI; every run it started passes; record its version
- [ ] T085 In GCLOUD, after T051, on a feature branch from its `develop`: point the links into HERE's AWS packages (`packages/gcloud-runtime-plugin/README.md`, `packages/gcloud-tofu-plugin/README.md`, `packages/gcloud-state-plugin/README.md`) at THERE; `just test`; then **RELEASE** (the operator's; SC-004): merged with the operator's word (T088), and the family's 0.2.4 cut to TestPyPI (`just release 0.2.4`, `TEST_PYPI_TOKEN` unset, then `just published 0.2.4`), touching neither HERE nor THERE; record the version and its Publish run
- [ ] T086 In REF: take T084's release (`just take <version>`, which waits until it installs), and run `CSIS="$HOME/.local/bin/cs-image-system" just config-drift`; expect exit 0 with no change of the tree's own (quickstart step 6; SC-003; FR-012); record it
- [ ] T087 **YOUR DECISION** (the operator's; answered 2026-11-21): after T084 reaches `main`, the operator removes `AWS_ROLE_ARN` from HERE and the read-only role's trust of HERE, and sets both for THERE before its `live` job is first dispatched; record when
- [ ] T088 With the operator's word: merge T034's branch into OKTA's `develop` (squash, branch kept) and T085's into GCLOUD's
- [ ] T089 Bring the specification's files up to date: the status line of `specs/007-relocate-aws-provider/spec.md`, and the row for 007 in `specs/README.md` (**complete**, the date, the releases)

---

## Dependencies & Execution Order

- **Phase 1** (T001 to T004): no dependencies; T004 before any task
  that cites its table.
- **Phase 2** (T005 to T026): blocks every story. T006 before T016 to
  T023; T009 before T010; T011 before T013; T012 before T013 (tests
  first); T013 before T014, T018, T019; T015 before T016, T017, T020;
  T016 to T023 before T024; T026 last.
- **US1** (T027 to T051): needs T026's release. T027 before T050's
  push; T028 to T031 in order; T035 to T039 in order; T040 after T037;
  T044 after T032 to T043; T051 last. T034 needs only T026.
- **US2** (T052 to T062): needs T051 (0.2.0 on TestPyPI). T052, T053,
  T054 in order; T055 after T054; T057 to T061 after T055; T062 last.
- **US3** (T063 to T066) and **US4** (T067, T068): after T062.
- **Polish**: T069 to T079 after T062; T080 after them; then T081,
  T082, T083, T084, T086 in order; T089 last, after T085's release, T087
  and T088; T085 any time after T051;
  T087 after T084; T088 after T083; T085's release after its branch is merged in T088.

### Parallel opportunities

- Phase 1: T002, T003 together.
- Phase 2: T005, T007, T008, T009 together; T012 beside T015.
- US1: T032, T033, T034 together; T041, T042, T043 together; T046,
  T047, T048 together.
- US2: T056 and T060 beside T057.
- Polish: T069 to T076 and T079 together (different files).

### Parallel example: Phase 2

```text
T005 the SDK ranges (three manifests)
T007 the test extras and self-checks (three packages)
T009 the starter-selection case (tests/test_starters_by_declaration.py)
```

### Parallel example: Polish

```text
T069 README, PLUGINS, DESCRIPTION, DESIGN, GOLDEN
T070 DAILY_DRIVER, OPERATIONS
T072 the SDK READMEs and their bumps
T073 the other READMEs
```

## Implementation Strategy

### MVP first

Phase 1, Phase 2 (phase 1 of the plan, ending in its release), then US1:
the family stands alone in THERE and is on TestPyPI at 0.2.0. Stop and
validate with quickstart steps 1 and 2.

### Incremental delivery

1. Phase 2 → HERE's release with the stubs published; OKTA's copy can go.
2. US1 → THERE's 0.2.0.
3. US2 → HERE without the family; then US3's and US4's proofs.
4. Polish → documents, convergence, the walk, the merge, HERE's release,
   the reference's take, the status lines.

### Notes

- Every RELEASE and YOUR DECISION task stops for the operator.
- A re-vehicled test keeps its assertions; a case that cannot stay is
  carried to THERE by T040, never dropped.
- Commit after each task or logical group, on the branch named in the
  working rules.
