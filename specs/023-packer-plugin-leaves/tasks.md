# Tasks: The Packer image builder is installed from its own releases, and this repository holds no copy of it

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/install-and-extras.md](contracts/install-and-extras.md),
[contracts/release-and-workspace.md](contracts/release-and-workspace.md),
[quickstart.md](quickstart.md)

**Tests**: the plan names new cases (Principle II): the table's Packer
row and order, the isolated run's index rule, the probes' second list.
Each new case is written first and seen to fail before the code it
proves; the record says so. R7's cases leave or are cut as D3 says.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2, US3)
- Every path is relative to this repository's root unless it names
  another repository.

## Working rules

- The work is on `feature/023-packer-plugin-leaves`, in a linked
  worktree (`.claude/worktrees/023`). The branch exists already: it was
  made from `develop` at `cb776580` when planning started, and the main
  checkout is on it with the plan's files uncommitted (T001 moves them
  onto the branch and the main checkout back to `develop`).
- The plan's decisions D1 to D6 are taken at their defaults (the
  operator, 2026-12-11, each asked on its own), as the tasks below are
  worded: T013 to T015 for D1, T028 and T029 for D2, T018 to T025 for
  D3, T009 to T011 for D4, T046 for D5, T045 for D6.
- **Nothing is committed, pushed, merged or released** by a task here
  except those marked as the operator's word. Commits are made as the
  noreply address the repository is configured with (never
  `-c user.email`), with the trailer
  `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`.
- The emission does not change (FR-006): `git diff --stat develop --
  '*golden*'` stays empty, or each moved file is read before it is
  taken (Principle IV).
- No test asserts wording (Constitution IX). The new cases assert what
  is installed and from where, which extra a refusal names, what the
  probes print and what the table holds. The order of the extras is
  behaviour, not wording: the install line and the starters' recipe
  print it (D1), so T013's order assertions stand (the operator,
  2026-12-11, "A8: keep the order assertions").
- Before `just` or `uv` in a worktree: `unset VIRTUAL_ENV` and strip the
  main checkout's `.venv` from `PATH` (quickstart step 0). Run Python as
  `uv run --no-sync python`. Iterate with `just test-one`. `just test`
  takes about 8 minutes (372 to 469 seconds in specification
  018's runs); `just full-test` took 27 to 31 minutes
  for specification 021 and needs quickstart step 5's environment; how
  long it takes on this change is not known. A delegated `just test` run is
  wrapped in `/usr/local/bin/timeout 1500`; `just full-test` runs only
  in quickstart step 5's box, never delegated.
- Until the package directory and its workspace source are both gone
  (T004 to T008), the lock cannot take the plugin from TestPyPI; those
  tasks land together, before any story.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| D1-D6 (decided) | 2026-12-11, the operator ("ask the 023 decisions"), each asked on its own, each the default. D1: `packer` last, `aws,gcloud,docker,okta,packer`. D2: a second list in `scripts/with-released-families`, read by `--pinned`, `--check` and `--newest`, not by the overlay. D3: R7's rows 1, 4 to 9 leave whole; 2, 3 and 11 keep the part that is not the plugin's; row 10 stays. D4: `test-core` installs `cs-image-system[packer]`; `isolated-run` uses the one install form's index options when a run reaches a system distribution the workspace does not build. D5: `just release-take patch --full`, `0.1.23.dev1`. D6: one commit on the reference configuration's `develop`, recorded here |
| Research R5, extended | 2026-12-11, while these tasks were written: `isolated-run`'s stray check (`scripts/isolated-run:505-513`) would refuse the plugin installed from the index as an undeclared distribution of this repository, since `closure` does not record names it does not build. T009 covers it; research R5 and the release contract say so |
| Analysis remedies | 2026-12-11, the operator ("suggest the remedies for 023", then "apply the remedies for 023"), after an independent analysis and a refuter (A1 to A22; A18 refuted). Applied to the tasks as written: T001 (A13), T004 (A2), T007 (A3), T014 (A4), T016 (A2), T019 (A20), T025 (A9), T027 (A10, A16, A19), T028 and T029 (A5, A6), T030 (A12), T031 and T033 (A1), T043 (A1); quickstart steps 1, 5 and 6 (A7, A14, A15, A11, A17); the plan's IX row, D2, statements and delivery order (A8, A6, A1, A21); spec Q2, FR-004 and FR-011 (A9, A1); data-model's distribution table (A22); the release contract (A6). Found while applying them: the workspace holds 15 packages today and 14 after, not 16 and 15 (the first count, `ls -d packages/*/`, took `packages/__pycache__` for a package); the plan's budget, research R11, the release contract, quickstart step 1 and T003, T012, T027 and T034 corrected |
| Second analysis remedies | 2026-12-11, the operator ("apply the remedies for 023"), after a second independent analysis and a refuter (C1 to L9; C1d, C1g, H2, L3 and L6 refuted). Applied: T001 (M5: the table fix its own commit), T004, T014 and T029 (L1: line numbers), T007 (H1), T017 (H3: the three documentation tests move to T034), T028 (M1, M6), T031 (C1a, C1b, C1c), T032 (H5), T033 (C1c, C1e, C1f, L4); quickstart steps 1 and 6 (M4, H4); the plan's statements, budget and Complexity Tracking (C1, L2, H6); research R7 row 11 and R8 (M3, H5, L1); spec FR-003, FR-007, SC-003, SC-005 and US3's first scenario (M2, C1, H4, L5); the working rules' `just test` time (L7). L8 (T028 asserting the second list's value) is kept: `tests/test_with_released_families.py:43` asserts the first list's the same way. L9: User Story 1's fourth scenario is proven here for the bare and qualified words and `packer-docker`, and in the plugin's repository for the older keys (T027's record) |
| Third analysis remedies | 2026-12-11, the operator ("suggest the remedies for 023", then "apply the remedies for 023"), after a third independent analysis and a refuter (X1, T1, M1 to M3, L1 to L7, two new; M4, and X1's `README.md:13-14` and `REMINDERS.md:301` refuted). Applied: T001 (T1: row 24 set aside for the switch and restored), T004 (X1: the providers' docstrings), T012 (L3), T013 (L7), T017 (X1, M1, Q3), T018 and T020 to T023 (L1: the def lines; X1: T023's docstring), T026 (L2), T027 (M3), T028 (M2), T031 to T033 (X1); the working rule for `full-test` (L4); the plan's statements, project type and source tree (X1, L6); spec SC-005, an edge case and Q3's name (M3, M1, L5); the install contract and the checklist note (L5). No task added: 48 |
| A8 (decided) | 2026-12-11, the operator: "A8: keep the order assertions". The order of the extras is behaviour (the install line and the recipe print it, D1); the plan's IX row says so |

## Phase 1: Setup

- [ ] T001 **The operator's word** ("commit the 023 plan"): in the main checkout, on `feature/023-packer-plugin-leaves`, two commits, as noreply. The working `specs/README.md` holds three changes: the table's fix of 2026-12-11 (the State cells of rows 1 to 22 cut to the state and date, their fine print moved into the history entries), row 23 with its history entry, and row 24 with its entry (specification 024, whose directory is not committed here). Stage each commit's `specs/README.md` as a copy written to the scratchpad (`git hash-object -w` it, `git update-index --cacheinfo 100644,<hash>,specs/README.md`), checking `git diff --cached` before each commit. First commit: the table's fix alone (no row 23, no row 24, no entry of either), its message saying it is the index's own fix, not 023's. Second commit: `specs/023-packer-plugin-leaves/` and row 23 with its entry (still no `024`). After the second commit (T1, third analysis): copy the working `specs/README.md` (it holds row 24) to the scratchpad as `README-with-024.md`, then `git restore specs/README.md`. Read the shared tree (`git reflog -5 --date=iso`, `git status --short`): the only entry left must be `?? specs/024-ansible-plugin-leaves/`, which the switch carries unchanged; any other entry: stop and ask. Then `git switch develop` in the main checkout and copy `README-with-024.md` back over `specs/README.md`, so row 24 stays in the working tree. The branch is then free for the worktree. Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/` (re-copied: the scratchpad is pruned). Start the worktree on the existing branch: `git worktree add .claude/worktrees/023 feature/023-packer-plugin-leaves`. In it, quickstart step 0's environment, then `just init`. Record the start commit
- [ ] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (2,895 expected: specification 018's last record; research R11), 0 skipped, the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (`wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`; the workspace's packages); if any figure differs from the plan's "Today" column, write the start commit's figures there
- [ ] T003 Walk quickstart steps 0 and 1 on today's code. Expected: the branch `feature/023-packer-plugin-leaves`; `15`, `13`, and a count above 0 (record it)

---

## Phase 2: Foundational (the plugin from the index, and the copy gone)

**Purpose**: the workspace without the package, the environment with the
plugin's own release, and the isolated runs able to install it. Every
story needs this; nothing else starts before T012.

- [ ] T004 In `pyproject.toml`: remove `"cs-image-system-packer-plugin==0.1.22.dev1",` from `[project] dependencies`; add, after `okta`, the extra `packer = ["cs-image-system-packer-plugin>=0.2,<0.3"]`, and the same requirement as the last line of `all` (data model: "requirement `cs-image-system-packer-plugin>=0.2,<0.3`", "in a default install: no"); in `[tool.uv.sources]`, remove `cs-image-system-packer-plugin = { workspace = true }` and add `cs-image-system-packer-plugin = { index = "testpypi" }` beside the families' lines, the comment above them naming the Packer image builder (released from `cs-image-system-packer-plugin`) with the families; remove `"packages/packer-plugin/tests"` from `testpaths` and both `"packages/packer-plugin/src"` entries of `pythonpath` and pyright's paths; the comment above `[project.optional-dependencies]` says the `packer` extra is the image builder, released from its own repository on its own line and named by a range a bump never moves, pinned at a release's tag like the families. In `tests/test_package_metadata.py` (A2): `EXTRA_DISTRIBUTIONS` gains `"packer": {"cs-image-system-packer-plugin"}`; `RELEASED_ELSEWHERE` is built over `EXTRA_DISTRIBUTIONS["packer"]` too (its comment gains specification 023: the Packer image builder); the extras set at :377 gains `"packer"`; the counts at :385 become `len(_published()) == 12 and len(siblings) == 11 and len(provided) == 9`; the docstrings at :16-17 and :366-367 say the extras are the providers and the Packer image builder, and `[all]` their union (X1)
- [ ] T005 [P] In `packages/docker-plugin/pyproject.toml:41`, the `test` extra's `"cs-image-system-packer-plugin==0.1.22.dev1"` becomes `"cs-image-system-packer-plugin>=0.2,<0.3"` (FR-008)
- [ ] T006 [P] In `.vscode/settings.json:17`, remove `"${workspaceFolder}/packages/packer-plugin/src",`
- [ ] T007 `git rm -r -q packages/packer-plugin` (its sources, tests, README, LICENSE and manifest; the history stays in this repository's history and in the plugin's kept branch). Check first that nothing under it differs from `develop` (`git diff --stat develop -- packages/packer-plugin` empty), since a change made here would have to be carried to the plugin's repository first (spec, Assumptions). In `tests/test_contract_version.py:64` (A3): `assert len(dependents) >= 13`, its comment saying 17 until the AWS family's three left (spec 007) and 14 until the Packer image builder left (spec 023). In `tests/test_docs_parity.py:125` (H1): `assert len(packages) >= 14`, its comment saying 18 until the AWS family's three left (spec 007) and 15 until the Packer image builder left (spec 023)
- [ ] T008 `just init`. Record: `uv.lock` holds `cs-image-system-packer-plugin` from `https://test.pypi.org/simple/` at `0.2.x` and no workspace entry for it; walk quickstart step 2 (expected `0.2.x from the index`); `just test-one tests/test_index_pins.py -q` passes (its rule now covers the plugin, research R2)
- [ ] T009 Write the isolated run's new cases first, in `tests/test_isolated_run.py` (D4; contract "The isolated runs"): (a) a requirement whose wheel declares, under an extra asked for, a `cs-image-system-*` distribution the built wheels do not hold: the install is given the one install form's index options (`cs_image_system.extras.INDEX_OPTIONS`), that distribution in the environment is not a stray, the run passes, and what it said names the distribution as from the index; (b) the same wheel with the extra not asked for: no index options (`test_a_run_from_this_repositorys_build_alone_names_no_index` keeps passing); `test_an_undeclared_distribution_of_this_repository_in_the_environment_fails_the_run` unchanged and passing. Run them and record that (a) fails
- [ ] T010 In `scripts/isolated-run`: `closure` records each `cs-image-system-*` requirement it reaches on a name the workspace does not build (with the extras asked of it); `install_chosen` passes `index_options()` when that set is not empty, as it does for an SDK pin; the stray check counts those names as known; the run says them in a line of their own ("from the index: …"). The module docstring's "nothing of this repository comes from an index" says the rule. T009's cases pass
- [ ] T011 In `Justfile`, `test-core`: `--require "cs-image-system[packer]"`, `packer-plugin/tests` removed from `--tests`; the comment above it and its `[doc(...)]` say the core's suites run with the image builder, installed from the index by the extra, and no provider; "the always-installed plugins" no longer includes it
- [ ] T012 Checkpoint: `just test-core` and `just test-docker-alone` exit 0, each high-end leg with its "from the index" line (the low-end leg installs the docker plugin without `[test]` and never reaches the plugin, `Justfile:371`) naming `cs-image-system-packer-plugin` at `0.2.x` and 0 skipped; `just test-one tests/test_isolated_run.py -q` passes; `just lint` (no new file) and `just typecheck` (0 errors) pass. Record each line

**Checkpoint**: the workspace holds 14 packages and bakes through the
plugin's own release.

---

## Phase 3: User Story 1 - The system installs the Packer image builder from its own releases (Priority: P1) 🎯 MVP

**Goal**: the `packer` extra, the table that names it, and the install
lines that use it.

**Independent Test**: quickstart step 3 (`tests/test_extras.py`, the
Packer row of the `validate` case among the cases passed);
`just test-quickstart` installs `[docker,packer]` from the build and the
plugin from TestPyPI.

- [ ] T013 [US1] Write first, in `tests/test_extras.py`: the order assertion becomes `["aws", "gcloud", "docker", "okta", "packer"]` (D1); `install_line(EXTRA_ORDER)` is `"cs-image-system[aws,gcloud,docker,okta,packer]"`; `words_by_extra()["packer"] == ["packer", "packer-docker", "packer-ebs", "packer-gce"]`; `test_validate_names_the_missing_extra_in_one_line` gains a Packer row: the fixture's copy as it is (it declares Packer image builders already), validated with the plugin's entry point left out of the run's discovery by its distribution name `cs-image-system-packer-plugin` (not by the entry point's value, so that T027's grep stays exact), so that the `packer` namespace registers nothing, as in a bare install (research R3); the row's assertion that the namespace is absent is made true by that, not skipped. The module docstring says the Packer image builder is installed here and regenerated like `docker`. Run the module and record the new assertions failing
- [ ] T014 [US1] In `src/cs_image_system/extras.py`: `EXTRAS["packer"] = ("packer",)`, last (data model: "place in the order: last"); in `WORDS`, `**_words("packer", {"image_builder": ("packer", "packer-docker", "packer-ebs", "packer-gce")})` (the model twins follow from `_words`; the version checker is not a row); the module docstring's list of extras gains `[packer]`, the Packer image builder released from `cs-image-system-packer-plugin`, installed in this workspace's environment by `just init` and so regenerated from the registry as `docker` is; the order comment above `EXTRA_ORDER` reads `aws,gcloud,docker,okta,packer`. In `tests/test_starters_by_declaration.py` (A4), since every starter declares `type: packer`: the installed extras patched at :24 become `{"aws", "docker", "okta", "packer"}`; :39 becomes `== {"docker", "packer"}`; the extras patched for standard-docker's render become `{"docker", "packer"}`. T013's cases and that module pass
- [ ] T015 [US1] In `docs/examples/_skeleton/Justfile`, the `extras` recipe: `packer=` beside the others; the case `packer|packer-docker|packer-ebs|packer-gce) packer=packer ;;`; `for extra in $aws $gcloud $docker $okta $packer`; its comment's order `aws,gcloud,docker,okta,packer` and the Packer words named. `test_the_starters_justfile_maps_the_same_words_to_the_same_extras` passes
- [ ] T016 [P] [US1] The install lines (FR-001a): `docs/QUICKSTART.md:44` installs `'cs-image-system[docker,packer]==0.1.22.dev1'`, and `pyproject.toml`'s bumpversion entry for it searches `cs-image-system[docker,packer]=={current_version}`; each starter README's first box names the extras its tree needs by the table: `docs/examples/complete/README.md:123` `[aws,gcloud,docker,okta,packer]`, `docs/examples/standard-aws/README.md:95` `[aws,okta,packer]`, `docs/examples/standard-aws-posix/README.md:123` `[aws,packer]`, `docs/examples/standard-gce/README.md:90` `[gcloud,okta,packer]`; check each against the starter's own `cfg/` words (`extras.extra_for` over every `type:` word, as T015's recipe reads them) and record the four lists. In `tests/test_package_metadata.py:487-490` (A2), the bump's assertions follow: `'cs-image-system[docker,packer]=={new}'` in the quickstart and `'cs-image-system[aws,okta,packer]=={new}'` in standard-aws's README
- [ ] T017 [US1] The guides' account of the extras: `docs/OPERATIONS.md:3330-3342` gains the `packer` line (`# + the Packer image builder: packer, packer-docker, packer-ebs, packer-gce`), says a tree that bakes images adds it (`[docker,packer]`, `[aws,okta,packer]`) and that the `docker` extra does not bring it (Clarification Q3), and `[all]`'s comment covers the image builder, and that a tree whose `Justfile` copied the skeleton's `extras` recipe copies the new one (or adds `packer` to its install) when it takes this release, else `validate` refuses in one line naming `cs-image-system[packer]` (M1); `docs/DAILY_DRIVER.md:104-160` and `docs/PLUGINS.md:26-40` (the core's dependencies no longer hold every plugin that needs no provider account; the range-named extras gain `[packer]`, X1) say the same where they list the extras. Then the checkpoint: quickstart step 3; `just test-one tests/test_extras.py tests/test_starter_recipes.py tests/test_take_recipe.py tests/test_starters_by_declaration.py tests/test_package_metadata.py -q` (the documentation tests wait for T034: they cannot pass until T026, T031 and T032 are done); `just test-quickstart` (needs the container daemon) exit 0, its check that every system package came from the build passing with the plugin from TestPyPI (research R6). Record each

**Checkpoint**: User Story 1 works on its own: an install with the
extra holds the plugin's own release, and the table names the extra
when it is missing.

---

## Phase 4: User Story 2 - This repository holds no copy of the plugin (Priority: P2)

**Goal**: no case here proves what the plugin's repository proves (D3,
research R7); nothing names the package's directory.

**Independent Test**: `git grep -l 'cs_image_system.packer_plugin' --
tests 'packages/*/tests'` lists `tests/test_package_sources.py` alone;
quickstart step 1 prints `14`, `0`, `0` once Phase 6's documents are
done.

- [ ] T018 [P] [US2] R7 rows 1 and 2, `tests/test_bake_sources.py`: delete `test_an_image_variable_packer_cannot_take_is_refused` (def :194); in `test_a_packer_string_default_is_quoted_and_the_version_variable_says_what_it_emits` (def :228) remove the part that reads the plugin's module source and keep the three assertions on `hashicorp_utils.packer_variable`, the case renamed for what it still proves (for example `test_a_packer_string_default_is_quoted`)
- [ ] T019 [P] [US2] R7 row 3, `tests/test_docker_and_cloud_world_helpers.py`, `test_a_docker_builds_record_and_manifest_read_as_dockers` (the case at :163; the plugin's import at :26, used only by it, leaves with the manifest read): remove the manifest read through the plugin; keep the meta-state's build record; rename for what it proves
- [ ] T020 [P] [US2] R7 row 4, `tests/test_encrypt_anywhere.py` (def :167): delete `test_the_admin_key_provisioner_carries_the_ciphertext` and any import or helper only it used
- [ ] T021 [P] [US2] R7 row 5, `tests/test_output_image_name.py` (def :165): delete `test_an_images_entry_names_its_builds_and_the_deferred_lookup` and any import or helper only it used
- [ ] T022 [P] [US2] R7 row 6, `tests/test_committed_files.py` (def :143): delete `test_packers_manifest_is_run_local`
- [ ] T023 [P] [US2] R7 rows 7 to 9, `tests/test_container_runtime.py`: delete `test_a_packer_manifest_of_a_docker_build_is_read_as_the_image_id` (def :126) and `test_the_packer_plugin_registers_packer_docker` (:260-262), and any import or helper only they used; the module docstring (:21-23) loses "the packer plugin reading a docker build's manifest" (X1)
- [ ] T024 [P] [US2] R7 row 10, `tests/test_package_sources.py:194-197`: the four cases and `_settle_with` stay; its docstring says the two bracket lines come from the installed plugin, released from its own repository
- [ ] T025 [P] [US2] R7 row 11, `tests/test_version_checks.py`: remove only the `packer` entry of `CANNED` (:34), which proves `PackerVersionChecker` itself. The `("packer", "executable")` and `("packer-1.9.4", "packer")` entries of `test_a_checker_is_found_by_name_then_type_then_the_generic_default` (:70-73) stay: they prove the engine's lookup by name and by type, reaching the checker from the installed plugin (research R7, after the table; spec Q2 and FR-004). The fixture's tool list at :116-122 stays (the core's requirements). Record which cases' parameters changed
- [ ] T026 [P] [US2] `tests/test_docs_examples.py`: remove `"packer-plugin": {"packer"}` from `PLUGIN_TYPES` (the workspace's plugin packages); `tests/test_release_script.py:941`: the example path `"packages/packer-plugin/x.py"` is removed (the `elsewhere` tuple keeps `packages/engine/x.py`; `packages/ansible-plugin` leaves in specification 024, L2)
- [ ] T027 [US2] Checkpoint: `git grep -l 'cs_image_system.packer_plugin' -- tests 'packages/*/tests'` lists `tests/test_package_sources.py` alone; SC-005 measured: of R7's eleven rows, 0 are left here that prove the plugin itself, rows 2 and 3 keep the library's `packer_variable` and the meta-state's build record, row 11 the engine's lookup, and row 10 stays because it proves the default-os plugin's archive order through the installed plugin's two constants (research R7, SC-005). `just test-one` over the ten modules of T018 to T026 passes with 0 skipped; record the number of cases each lost. Record which tests here prove User Story 1's scenario 4 after T023 (`tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py`, the shared fixture's `packer-docker` builder, the core fixture's `packer`), and that the older keys' loading as one builder is proven in the plugin's repository (its R7 row 9)

**Checkpoint**: User Story 2's tests hold; its documents follow in
Phase 6.

---

## Phase 5: User Story 3 - The system's release publishes only what is its own (Priority: P3)

**Goal**: the release builds only the workspace's packages and pins the
plugin at its tag (D2; contract "The release").

**Independent Test**: quickstart step 4 (`0`, then `1`).

- [ ] T028 [US3] Write first, in `tests/test_with_released_families.py`: the second list (named, for example, `RELEASED_ELSEWHERE_IN_ENV`) is `("packer",)` and `RELEASED_ELSEWHERE` stays `("gcloud", "okta", "aws")`; `requirements()` (the overlay's) holds no requirement on the plugin; over a manifest whose `packer` extra and `all` name the plugin, `--pinned` names an exact pin of it, `--check` and `--newest` name its newest release inside the range (the manifest fixture gains the extra). In `tests/test_release_probes.py` (A5): `held` at :216 is built from the probes' requirements (both lists), not `requirements(manifest)`, and `tests/harness.py`'s `family_manifest` (:524-536) pins the probes' requirements (both lists) at `state`, not only the overlay's, so the probes are asked about the plugin as a release's tag holds it. In `tests/test_with_released_families.py` (M1), the cases that zip the overlay's requirements against what `check`, `newest` and `pinned` print (:80-118, :161-167) take the probes' function instead, `_held` gives the plugin releases inside its range, and the manifest written at :144-153 gains the `packer` extra; `test_pinned_names_the_requirements_that_are_exact_pins` (:125-138) builds `exact` and `as_released` from the probes' requirements; the three `family_manifest` call sites pass the probes' requirements: `tests/test_with_released_families.py:90` and `:134`, `tests/test_release_probes.py:214` (M2, third analysis). In `tests/test_dev_pin_install.py` (A6): over a manifest whose `packer` extra names the plugin, `dev-pin-resolves`' `released_elsewhere()` holds `cs-image-system-packer-plugin`. Record them failing
- [ ] T029 [US3] In `scripts/with-released-families`: the second list, with its comment (synced into this environment by `just init`, so not layered in); a function for the probes' requirements (both lists, in order) read by `check`, `newest` and `pinned`; the overlay's `requirements()` unchanged; `scripts/dev-pin-resolves`' `released_elsewhere()` (:85-94) reads that function, not `requirements()`, so its own-line set (:152) holds the plugin and the first `full-test` after the release does not report the plugin's `0.2.x` as misplaced (A6), its docstring naming the Packer image builder; the docstring names the Packer image builder among the names a release pins. T028's cases pass
- [ ] T030 [US3] `tests/test_release_script.py` and `scripts/release.py`: confirm that nothing there lists the released names itself (the pin reads `--newest`'s lines and rewrites every requirement on each name in the root's `pyproject.toml`, research R4); where a docstring or a message says "the released families" and now also means the plugin, it says so (for example `pin_released_families`'s docstring). In `tests/test_release_whole.py:652-657` (A12), "elsewhere" is the probes' requirements (both lists), so the plugin is held to it. `just test-one tests/test_release_script.py tests/test_with_released_families.py tests/test_release_probes.py tests/test_release_whole.py tests/test_dev_pin_install.py -q` passes. Walk quickstart step 4 and record `0`, then `1`

**Checkpoint**: all three stories hold on the branch.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T031 [P] What the move makes false, the documents (Principle X, FR-007; plan "Statements this change makes false"; research R8): `README.md:131`; `docs/CONFIGURATION.md:1226`, section 6, links the plugin's own `docs/CONFIGURATION.md` (`https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/docs/CONFIGURATION.md`) as the one source of the builder's fields and keeps only what is the system's; `docs/DAILY_DRIVER.md:1453-1459`; `docs/INCIDENTS.md`'s eight links to the plugin's repository (the records' words kept); `docs/OPERATIONS.md:3135` and `:3660` (`test-core`'s row: the install with the `packer` extra); `docs/PLUGINS.md:98`; `docs/WRITING_A_PROVIDER.md:358` and `:377`; `README.md:72-80` (the extras, and the list of plugins "not in `packages/`" gains the Packer image builder, in its own repository); `docs/QUICKSTART.md:51-53`, `docs/OPERATIONS.md:3446-3449` and `docs/examples/_skeleton/CI_SETUP.md:59-64`, each naming `packer` for a tree that bakes (A1); `docs/DESCRIPTION.md:105-113` (the Packer image builder leaves "the plugins in this repository" and joins those released from their own repositories, C1a); `docs/OPERATIONS.md:2478-2480` (every family released from its own repository: the Packer image builder joins the AWS family, the Google Cloud family and the Okta plugin, C1c); `docs/DESIGN.md:26` (§1, "Entirely plugin-based": its progress gains the Packer image builder, released from its own repository and installed by the `packer` extra, as specifications 007 and 018 recorded theirs, C1b). And (X1, third analysis): `docs/WRITING_A_PROVIDER.md:470-474` (the quickstart's commands install `cs-image-system[docker,packer]`); `docs/DESCRIPTION.md:235-241` (the four exceptions: the AWS family, the Google Cloud family, the Okta plugin and the Packer image builder; `[packer]` among the extras named by a range); `docs/PLUGINS.md:3-19` (the opening's "not in `packages/`" covers the image builder) and `:153-154` (the own-repository list gains it); `README.md:131-132` (the **bare** mark becomes **`[packer]`**); `README.md:83-87` ("holds none of them" gains its exception: the Packer image builder is in the venv, `just init` syncs it from the index). Every relative link into `packages/packer-plugin` becomes a link to the plugin's repository
- [ ] T032 [P] The package READMEs' links and statements (FR-007, research R8): `packages/ansible-plugin/README.md` (131, 184, 600-602), `packages/base/README.md` (1430), `packages/bash-mod-plugin/README.md` (333, 551, 604-606), `packages/docker-plugin/README.md` (881, 943-945: installs `[docker,packer]`, 1100), `packages/hashicorp-utils/README.md` (32, 468)
- [ ] T033 [P] The comments and docstrings that name the released names (plan, Principle X): `tests/test_index_pins.py`'s docstring, `scripts/with-released-families`' (if T029 left any), the `testpypi` sources' comment in `pyproject.toml` (if T004 left any), `.github/workflows/publish.yml:213`'s comment where it names what `cs-image-system[all]==<version>` pins, and `specs/README.md`'s paragraph on the repositories that release their own (:75, "Two families are released from repositories of their own", L4); and (A1) `.github/workflows/ci.yml:66-71` (the core-alone job: the install with the `packer` extra, not "a plain install with no extras"), `pyproject.toml:15-18` (the core's dependencies no longer hold every plugin that needs no provider account: the image builder is an extra), and `scripts/quickstart:31-34`'s docstring (every one of the system's packages from the build but the image builder, from the index by its range); and (C1) `Justfile:167-169` and `docs/OPERATIONS.md:3090`, where they name what a release pins as released elsewhere; `packages/system/tests/test_core_golden.py:5,15-17`'s docstring (the core fixture bakes through Packer: `test-core` installs the `packer` extra, C1e); `packages/ansible-plugin/tests/test_ansible_only_modifications.py:8`'s docstring, the same words (X1); `tests/cloud_starters/test_extras_table.py:9-12`'s docstring (the workspace's registry holds the docker family and the Packer image builder, installed from the index, C1f)
- [ ] T034 Quickstart step 1 again: `14`, `0`, `0` (SC-001). Then the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`), `just lint` and `just typecheck` pass. Record each
- [ ] T035 Quickstart step 5 on a clean checkout of the branch: `just test` to a log (the pytest line, 0 skipped, the type check at 0 errors, every isolated run with its "from the index" line where it reaches the plugin); then `just full-test` to a log in quickstart step 5's environment (the main checkout's `.envrc` sourced from the main checkout, `AWS_PROFILE=noaa`), recording each leg, the docker bake legs among them. Record that `git diff --stat develop -- '*golden*'` is empty (FR-006). Measure the budget again and fill the plan's "Actual" column, with a reason for any figure outside its range
- [ ] T036 Walk the quickstart on the final code, steps 0 to 5, and record each result (step 1's count before the change is T003's record)
- [ ] T037 Run `/speckit-converge 023` with an independent read-only reader and a refuter, each finding checked before it is appended; complete every task it appends and record what it found. If an appended task changes code, tests or documents, run T035 and T036 again and record both
- [ ] T038 Bring the specification's files up to date: `spec.md`'s status line, and row 023 of `specs/README.md` (State with its link, Tasks, Converged, Last converge check) and its history entry, with the date
- [ ] T039 **The operator's word**: commit and push the branch
- [ ] T040 The branch's CI passes on every job (read `ci.yml` and `ci-from-scratch.yml` first: both run `just init`, which now syncs the plugin from TestPyPI)
- [ ] T041 **The operator's word**: back up the workspace file, then squash-merge `feature/023-packer-plugin-leaves` into `develop`, keeping the branch (`git flow feature finish 023-packer-plugin-leaves --squash --keep --push --squash-message ...`, or the manual fallback), the message the outcome, then `---`, then the plan as it ended, then the trailer. `git diff develop feature/023-packer-plugin-leaves` is empty; the workspace file compares equal to its backup
- [ ] T042 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T043 Record the owed items (FR-011), each named with where it is owed and not made: the AWS family's, the Google Cloud family's and the Okta plugin's test ranges on the plugin (`<0.2`, in each repository's dev group); the removal of this repository's trusted publisher from TestPyPI's project `cs-image-system-packer-plugin` (the operator's browser); and, from the edge cases, the kit's declared contract floor (`>=0.5,<0.6` where it needs 0.5.8); and the statements the move makes false in the plugin's repository (A1): its `pyproject.toml:7-11` ("the meta-package names it"), its dev group's comment at :36-38 (the docker plugin's `test` extra no longer pins it exactly), `packages/packer-plugin/README.md:28-31` and `docs/RELEASING.md:166-171`. Name them in the final report to the operator
- [ ] T044 Before the release: quickstart step 6's first box (the count of the plugin's `0.1.x` releases on TestPyPI); record it
- [ ] T045 **The operator's word** (D6, FR-010): in `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig`, on its `develop`: `git fetch` and `git merge --ff-only origin/main` first; make its `Justfile`'s `extras` recipe and comment equal to `docs/examples/_skeleton/Justfile`'s as merged (T015); `just extras` there prints a list ending in `packer`; commit as its noreply identity, then push its `develop` (never its `main`). Record the commit and the output
- [ ] T046 **The operator's word** (D5, FR-009): `just release-take patch --full` from `develop`, `0.1.23.dev1`. It says beforehand how long its parts are known to take, or that it is not known. Record: the plugin pinned `==0.2.x` in the release's commit and tag and the range back in the commit after (contract "The release"); every run the tag started passed; the reference's take installed `[...,packer]` and its drift check exited 0
- [ ] T047 Quickstart step 6 after the release: box 1 (the same count as T044, SC-004), box 2 (`installed`, `0`, the `validate` refusal naming the `packer` extra with a non-zero exit, `installed`, then the plugin's `0.2.x` dist-info line, SC-003), box 3 (the reference's `just extras` ending in `packer`, the take's drift check exit 0). Record each
- [ ] T048 The definition of done (constitution 1.4.1): every task checked and recorded (condition 1); the converge condition met (T037, condition 2); the quickstart walked (T036 and T047, condition 3); squash-merged (T041, condition 4); the release published, every run green, taken with the drift check at 0 (T046, T047, condition 5). Then `spec.md`'s status line and row 023 of `specs/README.md`, with its history entry, say **complete**, with the date (condition 6)

---

## Dependencies & Execution Order

- **Phase 1**: T001, then T002 and T003 (both on today's code).
- **Phase 2**: T004 to T007 together (T005 and T006 in parallel with
  T004), then T008 (`just init` needs all four); T009 before T010; T011
  after T010; T012 last. Every story waits for T012.
- **US1** (Phase 3): T013, then T014, then T015; T016 in parallel with
  T015; T017 after T014 to T016.
- **US2** (Phase 4): T018 to T026 in parallel after T012 (different
  files); T027 after them. Independent of US1.
- **US3** (Phase 5): T028, then T029, then T030. Independent of US1 and
  US2 but for the shared `pyproject.toml` of T004.
- **Phase 6**: T031 to T033 in parallel after the stories; T034, then
  T035 to T038 in order; T039 to T042 in order, each the operator's
  word where it says so; T043 any time after T042; T044 before T046;
  T045 before T046 (the take needs the reference's recipe); T047 after
  T046; T048 last.

## Parallel Opportunities

- T005 and T006 beside T004.
- T018 to T026: ten test modules (T026 touches two).
- T031, T032 and T033: three groups of documents and comments.
- US2's tasks beside US1's (they touch different files), once T012 is
  done.

## Implementation Strategy

- **MVP**: Phases 1 to 3. Phase 2 already removes the copy and installs
  the plugin from its own release; User Story 1 adds the extra's table
  and install lines, without which a bare install would not say what is
  missing.
- Then User Story 2 (the duplicate proofs leave) and User Story 3 (the
  release's pin), each its own increment, then the documents, the
  proof on a clean checkout, convergence, the merge, the reference's
  recipe and the release.
