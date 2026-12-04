# Tasks: Each provider's OpenTofu and state packages carry its provider's name

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/renamed-names.md](contracts/renamed-names.md),
[quickstart.md](quickstart.md)

**Tests**: requested. The two rules (the old prefix, the shared bare
words) are each tested first and seen to fail (plan, Constitution II and
IX); the renames are proven by both repositories' acceptance tests with
their goldens unmoved.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Paths are relative to the repository named in the task: **HERE** is
  this repository; **GCLOUD** is `../cs-image-system-google-cloud`;
  **OKTA** is `../cs-image-system-okta`; **REF** is
  `../cs-image-system-testconfig`.

## Working rules

- HERE's work is on `feature/016-rename-package-consistently` (plan
  `9d8251a3`). GCLOUD's is on a feature branch of the same name from its
  `develop` (at `51fd5e3`). OKTA's follow-up is on a feature branch of
  its own from its `develop`.
- **Nothing is published, pushed, merged, released or applied** by a
  task here except those marked **RELEASE** or **MERGE**, each the
  operator's word. Nothing is committed unless the operator asks.
- **REF is read-only** but for T038, and only with the operator's word.
- Moves use `git mv`, so history follows the files.
- No golden moves (SC-002): after every rename, `git status` shows
  nothing under HERE's `tests/fixtures/golden/` or GCLOUD's
  `tests/golden/`.
- No test asserts a sentence (Constitution IX): assert what is refused
  and the names a line carries.
- The bare type words do not change (FR-006); the modules inside the
  renamed import packages keep their file names (plan D3).
- Versions (plan D1): GCLOUD's three at 0.2.3; HERE's AWS two at the
  workspace version; the contract at 0.5.5; nothing else moves.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test` in each repository. In GCLOUD,
  clean the PATH of HERE's virtual environment first
  (`export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v 'cs-image-system-3/.venv' | paste -sd: -)"; unset VIRTUAL_ENV`).

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |

---

## Phase 1: Setup

- [ ] T001 Confirm HERE is on `feature/016-rename-package-consistently` at `9d8251a3` with no change, and GCLOUD on `develop` at `51fd5e3` with no change; read the shared tree first (the agents' list, `git reflog -5` in each); record the start
- [ ] T002 Run `just test` in HERE and in GCLOUD to logs before any change; record each pytest line and type check, and that the Budget's "Today" column in `specs/016-rename-package-consistently/plan.md` stands (HERE 51,580 source and 49,716 test lines at `6472abf3`; GCLOUD 3,161 and 4,723 at `51fd5e3`)

---

## Phase 2: Foundational

**Purpose**: GCLOUD's feature branch, which every later GCLOUD task uses.

- [ ] T003 In GCLOUD: `git flow feature start 016-rename-package-consistently` (or `git checkout -b feature/016-rename-package-consistently` from `develop`); record the start

---

## Phase 3: User Story 1 - The providers install under their new names (Priority: P1) 🎯 MVP

**Goal**: the four packages renamed with their imports, directories,
entry points and namespaces; the extras install the new names; a
configuration written with bare words emits exactly as before.

**Independent Test**: quickstart steps 1 and 2: both repositories' `just
test` passing with no golden moved and no old name left outside dated
notes.

### The Google Cloud family (GCLOUD)

- [ ] T004 [US1] In GCLOUD: `git mv packages/tf-gcp-plugin packages/gcloud-tofu-plugin` and `git mv packages/gcloud-tofu-plugin/src/cs_image_system/tf_gcp_plugin packages/gcloud-tofu-plugin/src/cs_image_system/gcloud_tofu_plugin`; in its `pyproject.toml`: `name = "cs-image-system-gcloud-tofu-plugin"`, `version = "0.2.3"`, the entry point `gcloud-tofu-plugin = "cs_image_system.gcloud_tofu_plugin.main:initialize"`, the README URL; every import of `cs_image_system.tf_gcp_plugin` in its `src/` and `tests/` (its `test_keeps_to_the_surface.py` `OWN` too)
- [ ] T005 [US1] In GCLOUD: `git mv packages/gcs-state-plugin packages/gcloud-state-plugin` and its import package `gcs_state_plugin` to `gcloud_state_plugin`; its `pyproject.toml`: `name = "cs-image-system-gcloud-state-plugin"`, `version = "0.2.3"`, the entry point `gcloud_state_plugin = "cs_image_system.gcloud_state_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/`
- [ ] T006 [US1] In GCLOUD: `packages/gcloud-runtime-plugin/pyproject.toml` to `version = "0.2.3"` (the family releases under one number, D1) and any range it holds on the other two; the root `pyproject.toml` (the test extras ~28-29, the workspace sources ~63-64, the version-bump file list ~118, the test paths ~145-146, the type-check paths ~161-162); the `Justfile`'s `packages` (~11); `scripts/release`'s `NAMES` (~51); `scripts/full-test-legs`'s `PACKAGES` (~25); then `uv lock` (only the three names move in the lock)
- [ ] T007 [US1] In GCLOUD's tests: `tests/pipeline/test_golden.py` (the module set ~29: `gcloud_tofu_plugin`, `gcloud_state_plugin`), `tests/pipeline/test_gce_cycle.py`, `tests/pipeline/test_os_types_gce.py`, `tests/pipeline/test_registration_namespaces_gce.py` (the namespace `gcloud-tofu`, its docstring's list), `tests/pipeline/test_bootstrap_coverage_gce.py` (only if it names a package; a test named for the `gcs` state bucket stays), `tests/tooling/test_release_refuses_a_held_version.py` (the project names)
- [ ] T008 [US1] Checkpoint in GCLOUD: `just test` passes, none skipped; `git status --short tests/golden tests/fixture` prints nothing; record

### This repository (HERE)

- [ ] T009 [P] [US1] In HERE: `git mv packages/tf-ebs-instance-plugin packages/aws-tofu-ebs-instance-plugin` and its import package `tf_ebs_instance_plugin` to `aws_tofu_ebs_instance_plugin`; its `pyproject.toml`: `name = "cs-image-system-aws-tofu-ebs-instance-plugin"`, the entry point `aws-tofu-ebs-instance-plugin = "cs_image_system.aws_tofu_ebs_instance_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/`
- [ ] T010 [P] [US1] In HERE: `git mv packages/tf-s3-state-plugin packages/aws-state-plugin` and its import package `tf_s3_state_plugin` to `aws_state_plugin`; its `pyproject.toml`: `name = "cs-image-system-aws-state-plugin"`, the entry point `aws_state_plugin = "cs_image_system.aws_state_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/` (and `packages/aws-tofu-ebs-instance-plugin/tests/test_instance_module_calls.py`, which borrows the S3 kind)
- [ ] T011 [US1] In HERE's root `pyproject.toml`: the `aws`, `gcloud` and `all` extras name `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` (`==` the workspace version) and `cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin` (`>=0.2,<0.3`); the dev group (~52-53); `[tool.uv.sources]` (the two workspace entries; the two TestPyPI entries for the family's new names); the test paths (~229, ~241) and the type-check paths (~256-263, ~360-361); `.vscode/settings.json` (~21-22)
- [ ] T012 [US1] In HERE's `src/cs_image_system/extras.py`: `EXTRAS["aws"]` and `EXTRAS["gcloud"]` name `aws-tofu-ebs-instance`, `aws-state`, `gcloud-tofu`, `gcloud-state`; `WORDS` unchanged (the bare words, FR-006)
- [ ] T013 [US1] In HERE's tests, each old import, distribution name and qualified word to the new: `tests/test_availability_zones.py`, `test_configuration_ownership.py`, `test_contract.py`, `test_credentials.py`, `test_declaration_checks.py`, `test_docs_examples.py`, `test_import_closure.py`, `test_instance_roots.py`, `test_neutral_tofu_root.py`, `test_package_metadata.py`, `test_qualified_builder_words.py`, `test_registration_namespaces.py`, `test_release_whole.py`, `test_roots_with_a_state_backend.py`, `test_state_backends.py`, `test_state_locations.py`, `test_storage_semantics.py`, `test_storage_state_machine.py`, `test_terraform_collector.py`; the fixture's comment in `tests/fixtures/config/cfg/executables.yml` (~30)
- [ ] T014 [US1] **MERGE (the operator's word)**, after T004-T008, T020 and T025: GCLOUD's branch squash-merged into its `develop` with the branch kept (`git flow feature finish 016-rename-package-consistently --squash --keep --push`), once its CI passes; `git diff develop feature/016-rename-package-consistently` empty there; its CI on `develop` passes. This precedes T015's release
- [ ] T015 [US1] **RELEASE (the operator's)**: on TestPyPI, register the two pending trusted publishers for `cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin` (GCLOUD's repository, its publish workflow and environment, as for its existing projects); then, after T008 and the operator's word to merge GCLOUD's branch (T014), GCLOUD's release 0.2.3 (`just release patch test`, with `TEST_PYPI_TOKEN` unset in the session) and its GitHub release note (FR-008: the two renames, from what to what, and that an environment upgraded in place is reinstalled or has the old names uninstalled); record the versions TestPyPI lists
- [ ] T016 [US1] In HERE, after T015: `uv lock` (the family's new names resolve from TestPyPI at 0.2.3; the AWS two from the workspace); then `uv sync`; record which names left and arrived in the lock
- [ ] T017 [US1] Checkpoint in HERE: `just test-one tests/test_extras.py tests/test_package_metadata.py tests/test_registration_namespaces.py tests/test_qualified_builder_words.py -q` passes; `git status --short tests/fixtures/golden` prints nothing

---

## Phase 4: User Story 2 - A qualified word says the new namespace, and an old one is refused by name (Priority: P2)

**Goal**: a qualified word under a prefix no installed plugin has, whose
bare word an installed plugin registers, is refused naming the installed
qualified forms (FR-005, research R2).

**Independent Test**: quickstart step 3, and GCLOUD's qualified-words
test.

- [ ] T018 [P] [US2] Create HERE's `tests/test_unknown_prefix.py` (the SPDX header its neighbours carry): through `validate` (or the orchestrator's structuring of a tree) with the workspace's plugins, each old AWS prefix (`tf-ebs-instance/tofu` under instance builders, `tf-s3-state/s3` under state backends) and a mistyped one (`aws-stat/s3`) is refused as one configuration error carrying the word as written, that no installed plugin has the prefix, and the installed qualified form (`aws-tofu-ebs-instance/tofu`, `aws-state/s3`); the new prefixes resolve; a qualified word whose bare word nothing registers (`aws-state/nothing`) keeps today's unknown-type refusal. Run it: record that it fails
- [ ] T019 [US2] In HERE's engine (`packages/engine/src/cs_image_system/engine/orchestrator.py` ~991, where `UnknownTypeError` is raised): when the word is qualified, its namespace is held by no installed plugin, and registrations of its bare name exist under the classification, raise the refusal naming each installed qualified form (and the bare word when one class answers to it), read with the registry's `registration_keys(classifier)`; the refusal is an `UnknownTypeError` (or a subclass of it), so `validate` and every caller that reports an unknown type report it as one configuration error, as today; otherwise today's error. First confirm, by search, that this is the only place a configuration's unknown `type:` word is refused; any other takes the same rule (research R2). No change to the kit or the contract
- [ ] T020 [US2] In GCLOUD's `tests/pipeline/test_qualified_words.py`: the qualified words become `gcloud-tofu/tofu-gce`, `gcloud-tofu/tf-gcp-pd`, `gcloud-state/gcs` and the module checks `cs_image_system.gcloud_tofu_plugin` / `cs_image_system.gcloud_state_plugin` (its docstring's list too); the whole run still emits the bare golden (FR-004). The old prefixes' refusal is proven in HERE (T018) with the AWS two; a GCLOUD case of `tf-gcp/tofu-gce` refused naming `gcloud-tofu/tofu-gce` is added once GCLOUD's floor on the system carries T019 (after HERE's release), recorded under T039
- [ ] T021 [US2] Checkpoint: `just test-one tests/test_unknown_prefix.py -q` in HERE passes; GCLOUD's `just test-one tests/pipeline/test_qualified_words.py -q` passes

---

## Phase 5: User Story 3 - The old names point to the new (Priority: P3)

**Goal**: documents name the new packages; an old package left beside
its new one is warned of before a run (FR-007, FR-010, FR-011).

**Independent Test**: quickstart steps 1, 2 and 4.

- [ ] T022 [P] [US3] Create HERE's `tests/test_shared_bare_words.py`: two stand-in plugins in the test's own environment (the pattern of `tests/test_registration_namespaces.py`) register the same bare words with different classes under two namespaces; a configuration using one word bare is refused naming both qualified forms (today's ambiguity refusal, FR-011); the preflight's readiness lines carry one line naming both namespaces, both distributions, the shared word and the classification; with one class registered under two namespaces (as the `tofu` checker is), no line; with the workspace's own plugins alone, no line (FR-010). Run it: record that it fails
- [ ] T023 [US3] In HERE's `packages/engine/src/cs_image_system/engine/commands/preflight.py`: a function over the installed registry's model table returning, per classification, the bare words two or more different classes from different namespaces register, with each namespace's distribution (read from the installed entry points, as the loader derives namespaces); in `packages/system/src/cs_image_system/system/cli.py`'s `preflight` command, one warning line each (contracts/renamed-names.md), the exit unchanged; the command's help says it
- [ ] T024 [P] [US3] HERE's documents, each old package name, link and qualified word to the new (FR-007): `README.md` (~123-130), `docs/CONFIGURATION.md`, `docs/DAILY_DRIVER.md`, `docs/DESCRIPTION.md`, `docs/DESIGN.md`, `docs/GLOSSARY.md`, `docs/OPERATIONS.md` (where it describes `just preflight`, the new warning; where it describes taking a release, the reinstall advice for an environment upgraded in place, FR-008), `docs/PLUGINS.md`; the READMEs of the two renamed packages, `aws-runtime-plugin`, `base` (~292, ~350, ~1358-1376), `docker-plugin`, `hashicorp-utils`, `local-state-plugin`, `system`, `tofu-roots`; the docstring of `packages/hashicorp-utils/src/cs_image_system/hashicorp_utils/collector.py` (~18). Where a reader may meet an old name (`docs/PLUGINS.md` or `README.md`), one dated note of the rename, from what to what. `docs/INCIDENTS.md` and `specs/` stay (history)
- [ ] T025 [P] [US3] GCLOUD's documents: every README (the two renamed packages' titles, entry points and source links; `gcloud-runtime-plugin`'s; the root `README.md`), each link into HERE's renamed AWS two; one dated note of the rename in the root `README.md`
- [ ] T026 [US3] `specs/007-relocate-aws-provider/plan.md`: a dated note that the AWS two are now `aws-tofu-ebs-instance-plugin` and `aws-state-plugin` (specification 016), to be taken when 007 is next worked
- [ ] T027 [US3] Checkpoint: `just test-one tests/test_shared_bare_words.py tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q` in HERE passes; `just lint` clean in both repositories; quickstart steps 1 and 2's searches print only dated notes

---

## Phase 6: The contract's two statements (FR-009)

- [ ] T028 [P] In HERE's `packages/contract/README.md` (~405, ~417): `PluginConformanceError`'s and `PluginNamespaceError`'s messages as the cause alone and the logged line as `Plugin <name> (<distribution>) is skipped: refused: <cause>`; `packages/contract/src/cs_image_system/contract/session.py` (~30): `renew` is printed when the session is absent, has lapsed, or is too short for the expected run; `packages/contract/pyproject.toml` to `version = "0.5.5"`; the README's version paragraph (~133) no longer states the current number by hand ("`0.5.4` now"): it points to `packages/contract/pyproject.toml` (Constitution VIII; analysis D1); a `0.5.5` row in its history table (~177) naming specification 016 and these two statements; the umbrella's pin `cs-image-system-contract==0.5.5` in HERE's root `pyproject.toml`; `uv lock`
- [ ] T029 Checkpoint: the contract's own tests and HERE's version checks (`just test-one packages/contract/tests tests/test_package_metadata.py -q`) pass; quickstart step 5 prints nothing, then `version = "0.5.5"`

---

## Phase 7: Polish & Cross-Cutting Concerns

- [ ] T030 `just test` in HERE and in GCLOUD to logs: no `skipped`, the type check at 0 errors, no golden moved; `uv build --all-packages` in each repository into a scratch directory lists no old distribution name (FR-001, analysis C2); measure the budget again and write the plan's "Actual" column with a reason for any figure outside its range
- [ ] T031 Walk quickstart steps 1 to 5 and record each result (step 6 is T036)
- [ ] T032 Run `/speckit-converge 016`; complete any task it appends, and record what it found
- [ ] T033 Bring the specification's own files up to date: the status line of `specs/016-rename-package-consistently/spec.md` and row 016 of `specs/README.md`, with the date
- [ ] T034 **MERGE (the operator's word)**: HERE's `feature/016-rename-package-consistently` squash-merged into `develop`, the branch kept, once its CI passes; `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T035 **RELEASE (the operator's)**: on TestPyPI, register the two pending trusted publishers for `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` (HERE's repository, `publish.yml`, its environment); record
- [ ] T036 **RELEASE (the operator's; SC-001)**: the system's next release, light (plan D4): `just release-take patch`, then `GH_PAGER=cat just release-watch <version>`; then a GitHub release on its tag (`gh release create v<version> --notes-file <file>`) naming the four renames, from what to what, and the reinstall advice (FR-008; the `docs/CHANGES.md` row is the release's own `release <version>`); record the take, every run passing, the reference's `config-drift` current and its records unchanged, and that the take installed the new names and no old one (quickstart step 6)
- [ ] T037 OKTA, after T036, on a feature branch from its `develop`: its `pyproject.toml` development dependencies (~56-57) and their TestPyPI sources (~93-94) name `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` with a floor at the version T036 released; `tests/test_aws_only_in_instance.py` (~19-22) the new modules and distributions; its fixture's comment (`tests/instance/fixture/cfg/executables.yml` ~27); `uv lock`; its `just test` passes; merged into its `develop` with the operator's word (its own records)
- [ ] T038 REF, **with the operator's word only**: `cfg/executables.yml` (~33) names `aws-state-plugin`; on REF's `develop` (never `main`); record, or record that the operator left it
- [ ] T039 GCLOUD, after T036: its floor on the system moves to the release T036 cut, and `tests/pipeline/test_qualified_words.py` gains the cases of `tf-gcp/tofu-gce` refused naming `gcloud-tofu/tofu-gce` and `gcs-state/gcs` refused naming `gcloud-state/gcs` (T020; SC-003 for the family's two, analysis C1); its `just test` passes; with the operator's word, merged into its `develop` (no release needed: tests only)
- [ ] T040 Mark specification 016 **complete** in `spec.md`'s status line and row 016 of `specs/README.md` once T032 to T036 hold, with the date

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (GCLOUD's branch).
- **US1**: T004-T008 (GCLOUD) and T009-T013 (HERE) in parallel; T015
  (GCLOUD's release) needs T008 and T014; T016 (HERE's lock) needs T015;
  T017 after T016.
- **US2**: T018 and T019 need T009-T012 (the new namespaces installed);
  T020 needs T004-T005.
- **US3**: T022-T023 need nothing of US1 but HERE's workspace; T024 and
  T025 after the renames they describe.
- **Phase 6** (the contract) is independent of the stories.
- **GCLOUD's merge (T014)** comes early, before T015: it needs only
  GCLOUD's own work (T004-T008, T020, T025) and its `just test`; HERE's
  lock (T016) waits on the release that follows it.
- **Phase 7**: T030-T033 after every story; T034 after T016 and
  T030-T033; T035 before T036; T036 after T034; T037-T039 after T036;
  T040 last.

## Parallel Opportunities

- GCLOUD's renames (T004-T008) beside HERE's (T009-T013).
- T009 beside T010; T018 beside T022; T024 beside T025 and T028.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the four packages under their new names,
  every bare word emitting as before, the family released as 0.2.3 and
  HERE resolving it.
- Then US2 (the old prefix refused by name), US3 (the documents and the
  preflight warning), the contract's statements, the proof, convergence,
  the merges and the system's release; OKTA, REF and GCLOUD's last test
  follow the release.
