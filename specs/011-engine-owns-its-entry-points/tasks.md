# Tasks: The engine declares its own plugin and modules, not the kit

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/declarations-and-take.md](contracts/declarations-and-take.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Every behaviour the move changes gets a behaviour
test, written first and seen to fail (contracts/declarations-and-take.md).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- `HERE` is `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3`; `REF`
  is `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig`.
- The work is on `feature/011-engine-owns-its-entry-points`, from
  `develop`.
- **Nothing is applied** and **nothing is published** by a task here. A
  task marked **RELEASE** or **the operator's** stops and is left open.
  Nothing is committed or pushed unless the operator asks.
- The three files of `bootstrap_github` are never edited: their content
  hash is what every tree's stamp carries (research R1).
- After any change to a package's entry points or version, run
  `just init`: the environment's metadata is what discovery reads.
- Versions move only their third number.
- No test asserts a sentence (Constitution IX): assert the verdict, the
  exit code, what was written, and the names a line must carry.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test`. Do not edit the tree while they
  run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | 2026-11-29: on `feature/011-engine-owns-its-entry-points`, which started at `f54035a2` (`develop`); its first commit is the plan (`cceedea7`, pushed). No release had been cut since: the newest tag was still `v0.1.13.dev1`. The tree held no change; the other sessions were idle |
| T002 | 2026-11-29, before any change: `just init` exit 0; `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, 2,529 passed, 23 skipped; the isolated runs core 377, the Terraform libraries 6, 37 and 6, docker 63, 63 and 38, each `0 skipped`. The measures by the plan's method: source lines 51,076, test lines 38,116, workspace packages 18, tests 2,552 (2,529 passed and 23 skipped) |
| T003 | The shipped module's content hash `sha256:88a02015…9634`; `REF/tfmodules/bootstrap_github/.csis-module` reads `plugin: base`, `release: 0.1.9` and that same hash, so the copy is the release's content, judged `current`, after four later takes. Read-only, every module stamp in `REF` against the plugin that ships the module here: `docker_container` and `docker_volume` are stamped `docker-runtime` and ship under `docker` (since spec 001 made docker one package), so the rule of R3 re-stamps them too (found here; the spec, the plan's documents and SC-003 now say so, decision D3) |
| T004 | `tests/test_registration_namespaces.py`: the base plugin's derived namespace is `engine`, and the derivation table holds `cs-image-system-engine` → `engine`; `tests/test_module_sources.py`: `EXPECTED` holds `engine` → `bootstrap_github`. Both failed before the move |
| T005 | `packages/base/tests/test_the_kit_declares_only_itself.py`, two tests: the kit declares neither group the engine owns, and every entry point it declares loads and names `cs_image_system.base`. Both failed before the move |
| T006 | `test_the_base_plugin_is_declared_once_and_by_the_engine` and `test_the_bootstrap_module_ships_once_and_from_the_engine` (which also holds the module's content hash as trees' stamps carry it). Both failed before the move: with the four of T004 and T005, six failures, recorded |
| T007 | `git mv` of `tfmodules` from the kit's package to the engine's: three renames at 100%, no content change |
| T008 | The two tables leave `packages/base/pyproject.toml` (the kit now declares its surface alone) and arrive in `packages/engine/pyproject.toml`, each with a comment; the modules value is `cs_image_system.engine:tfmodules` |
| T009 | The kit 0.2.2 → 0.2.3 by `just sdk-bump kit last`. bump-my-version refused the first time because the working tree held the move ("Git working directory is not clean"); run again through the same recipe with its own setting `BUMPVERSION_ALLOW_DIRTY=true`, it moved the kit's version and all 13 exact pins on it, the engine's among them, and the lock. `just init` exit 0; installed kit 0.2.3. One more test pinned the old state, not named in Phase 2: `test_the_installed_roots_resolve_the_checker_by_the_bare_word` asserted `base/executable`; it now asserts that `engine/executable` resolves as the bare word does and `base/executable` resolves to nothing |
| T010 | The recipe `test-kit-alone` after `test-core`, with its comment; `test` runs it after `test-core`, and the `test` recipe's comment and description name it. Its first run: `installed from this repository's build (2): cs-image-system-base, cs-image-system-contract`, `passed -- 2 passed, 0 skipped` |
| T011 | `.github/workflows/ci.yml`, job `core-alone`: a step "The kit alone" (`just test-kit-alone`) after "The core alone", and the job's comment says so |
| T012 | Checkpoint: 253 passed over the named files and `tests/test_ci_runner.py`, `tests/test_package_metadata.py`, `tests/test_contract.py`, `tests/test_plugin_group_names_what_it_registers.py`; pyright 0 errors; lint clean |
| T013 | Two tests in `tests/test_module_sources.py`: with the plugin that ships it the copy is `REFRESH`; with its own stamp's plugin or none, `CURRENT`; edited, `EDITED`. Failed before T017 |
| T014 | `test_a_moved_modules_copy_is_restamped_its_files_untouched_and_the_report_names_both_plugins`: refreshed, the files byte for byte, the stamp the module's own, the line carries both plugins; edited and stamped by another plugin, refused with or without force; named in `overrides`, skipped, its stamp untouched. Failed before T017 |
| T015 | `test_a_module_that_moved_to_another_plugin_is_one_refresh_entry_and_edited_when_edited` in `tests/test_changes_since.py`: one `refresh` entry, exit 0; edited, one `edited` entry, exit 1. Failed before T018 |
| T016 | `test_a_module_listed_alone_is_refreshed_committed_and_named_and_nothing_else_changes` in `tests/test_take_recipe.py`. It passed before any code change, as research R3 expected: the take's recipe already keeps, commits and names a listed module; what was missing was the listing |
| T017 | `module_verdict(copy, release_hash, plugin=None)`: an unedited stamped copy whose content is the release's is `REFRESH` when its stamp names another plugin, else `CURRENT`; edits are decided first. `materialise_modules` passes `module.namespace`; `ModulesReport.moved` records the stamp's plugin and the new one, and the copy's line names both in place of "was another release's". Docstrings of both functions and of the module updated |
| T018 | `_judge_modules` in `starters.py` passes `module.namespace`; its docstring says so. `--changes-since`'s classes and exit codes unchanged |
| T019 | Checkpoint: 78 passed over the five files; pyright 0 errors. In `REF`, read-only, with this checkout's command and its own starters root: `refresh tfmodules/bootstrap_github/`, `refresh tfmodules/docker_container/`, `refresh tfmodules/docker_volume/`, exit 0; `REF` clean before and after, HEAD `fb46616`. The task expected one module; the other two are T003's finding |
| T020 | `test_a_qualified_type_no_plugin_registers_a_checker_under_is_refused_naming_the_registered_form` in `tests/test_version_checks.py`: `engine/executable` finds the checker and passes; `base/executable` is one error carrying `base/executable`, `engine/executable`, the tool and `'executable'`; the bare word passes; a qualified word nobody registers at all is one error naming it. Failed before T021 |
| T021 | `check_single_version` in `commands/validate.py`: no checker, and a qualified type, is one error for that executable; `_unregistered_checker` finds the form with the registry's `get_model` and `namespace_of_class`, never a table; a bare type nobody registers keeps the "version unchecked" line |
| T022 | Checkpoint: 42 passed (the version checks, the shared golden, the core's golden, the namespaces); `just test-docker-alone`: docker 63, 63 and 38, each `0 skipped`, the kit's high end now 0.2.3 from this repository's build. No golden moved |
| T023 | `packages/base/README.md`: the kit declares its surface alone, which `just test-kit-alone` holds; the base plugin and the module are the engine's |
| T024 | `packages/engine/README.md`, "Entry points": the engine declares both, the checker's qualified form is `engine/executable`, `base/executable` fails validation; the module's link points inside the engine |
| T025 | `docs/DESIGN.md`: the plugin loaded first and the bootstrap's module are declared by the engine, their namespace `engine` |
| T026 | The comment on `CORE_NAMESPACE` (the kit's own models' namespace; the constant unchanged), the docstring of `namespace_of_distribution`, the comment on `ModuleSource.namespace` |
| T027 | The docstring of the contract's `modules`; the contract 0.5.2 → 0.5.3 (`packages/contract/pyproject.toml`, the umbrella's exact pin, the contract README's version line and a row in its version table); `uv lock`; `just init`; 148 passed over `tests/test_contract.py`, `tests/test_package_metadata.py`, `tests/test_own_version_builds_match_the_index.py`. Also, as Principle X asks: the `test` row of `docs/OPERATIONS.md`'s command table and a row for `test-kit-alone` |
| T028 | `docs/DAILY_DRIVER.md`, section 1.1: a release may move a module between plugins with its files the same; the take refreshes the copy once and says `take: refresh tfmodules/<module>/`; nothing is asked; the standing examples, `bootstrap_github` and the docker family's two modules; an edited copy stops the take by name. No version number |
| T029 | The reminder left `REMINDERS.md` (its section now says nothing is waiting) for `ATTIC/PAST_REMINDERS.md`, under "From 'After the next release cycle' (moved 2026-11-29)", with a first line saying specification 011 closed it, its links re-based |
| T030 | The documentation tests: 136 passed; `just lint` clean. A search with line wraps undone for `base:tfmodules`, a declaration "by the kit" of the plugin or the module, a stamp that names `base`, `base/executable`, and the isolated runs listed without the new one: what is left says what is so (the engine README and `validate.py` name `base/executable` as the old form; `loader.py`'s ``base`` is the entry-point group's name) |
| T031 | The plan's budget, an Actual column: source lines 51,120 (+44), test lines 38,232 (+116), tests 2,562 (+10), packages 18, contract protocol members unchanged; each inside its range |
| T032 | 2026-11-29, the quickstart walked: step 1 `the kit alone` 2 passed, 0 skipped; step 2 46 passed; step 3 59 passed; step 4 13 passed; step 5 1 passed; step 6 `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, 2,539 passed, 23 skipped; the isolated runs core 379, the kit alone 2, the Terraform libraries 6, 37 and 6, docker 63, 63 and 38, each `0 skipped`. Step 7 is the operator's, after the release (T035, T036) |
| T033 | 2026-11-29, `/speckit-converge 011` after T032, with one independent read-only review of the requirements against the uncommitted diff, every finding then checked by hand: the move, the take (an unedited copy stamped `base`, an edited one, one named in `config: module_sources`, an unstamped one, a tree with none), every other caller of `materialise_modules`, mixed versions and the reference's stamps all hold. It appended T037 to T040 (Phase 7): one gap in FR-006 and three groups of statements left false, all done the same day. Condition (2) of the definition of done holds, the tasks it appended being done; the Converged mark is ❌, the last run having appended them |
| T034 | 2026-11-29: the status line of `spec.md` and the row for 011 in `specs/README.md` say merged, with the date and the squash commit; Converged ❌ with the date of T033's run; 40 tasks |
| T037 | `check_single_version` judges a qualified type that no plugin registers a checker under before the executable's name and its binary, so `bash` with a checker of its own and `jq` with no binary are refused, naming `engine/executable`, as `jq` was. The test of T020 gained both cases. The test and the change were written together, so the two new cases were not seen to fail first |
| T038 | `packages/base/README.md`, `docs/GLOSSARY.md` and `docs/PLUGINS.md`: the plugin the engine loads first registers under `engine` |
| T039 | `packages/engine/README.md` (the rules and `module_verdict(copy, release_hash, plugin)`), the comments on `REFRESH` and `CURRENT` in `modules.py`, and `docs/CONFIGURATION.md` name the copy whose stamp names a plugin that no longer ships the module |
| T040 | Story 2 of `spec.md`, the header of `.github/workflows/ci.yml`, the workflows passage of `docs/OPERATIONS.md` and the `test-kit-alone` row of its command table. Phase 7's checkpoint: 196 passed over the affected tests, pyright 0 errors, lint clean; then `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, 2,539 passed, 23 skipped; the isolated runs core 379, the kit alone 2, the Terraform libraries 6, 37 and 6, docker 63, 63 and 38, each `0 skipped` |
| T035 | Release 0.1.14.dev1 carries it, proven in full as the plan asked: cut 2026-11-29 by `just release patch --full`, 08:37 to 09:50: the full proof passed (`full-test: passed`; `just test` 2,539 passed, 23 skipped, every isolated run with 0 skipped, the kit alone among them; the quickstart page 7 commands in 3 boxes; every live and docker leg passed, the Podman API cycle SKIPPED as always here, `CSIS_PODMAN_HOST` unset); the release commit `ff2ca006`, tag `v0.1.14.dev1`, the families pinned at 0.2.1, and `7f030080` putting their ranges back, `main` and `develop` pushed. It carries the kit 0.2.3 (and the contract 0.5.3), on TestPyPI fresh. CI on the tag `v0.1.14.dev1` passed (all six jobs); Publish passed: `build`, then `quickstart` (15:51:09 to 15:52:06 UTC, the page against the tag's built files on a clean machine) before `testpypi` (15:52:12 to 15:53:25), `starters` skipped as for any `.dev` release; CI on `main` passed; on `develop`, "CI from scratch" passed and CI's `verify` failed once at `terraform-alone`: installing the kit 0.2.3 seconds after its upload, TestPyPI listed the version and could not yet serve it (the same leg passed a minute later on the tag's run); the failed job, re-run, passed (37 passed, 0 skipped), so every run the release started is green. TestPyPI holds `cs-image-system` and `cs-image-system-engine` 0.1.14.dev1, `cs-image-system-base` 0.2.3 and `cs-image-system-contract` 0.5.3; PyPI's newest are unchanged (0.1.12, 0.2.1, 0.5.0) |
| T036 | 2026-11-29, in `REF` on `develop` (pinned 0.1.13.dev1, clean, level with origin; the session 59 minutes): `just take 0.1.14.dev1` exit 0, "taken and recorded, and develop is pushed", `main` not pushed. The commit "Take 0.1.14.dev1" (`aaf66e0`) refreshed `Justfile`, `CI_SETUP.md` (spec 002's corrections of the install guidance and of `validate`, now offline) and the stamps of `tfmodules/bootstrap_github/` (`plugin: base` → `engine`), `docker_container/` and `docker_volume/` (`docker-runtime` → `docker`), each stamp's `plugin` and `release` lines alone, no module file changed; the record followed (`9611584f`), and the reference's CI on it passed. `just config-drift` exit 0, the committed emission current (5m41s). Its first run failed in 3 s, environmental: the recipe ran the first `cs-image-system` on PATH, in this session the system repository's development venv, which lacks the Google Cloud family; run again with `CSIS` naming the take's installed tool (0.1.14.dev1, every extra), as the reference's records are made, it passed. Quickstart step 7 walked: both boxes as expected, three `refresh` lines where the step's first version expected one (T003) |
| Done (2026-11-29) | The definition of done read: (1) every task checked and recorded, 40 of 40; (2) `/speckit-converge` ran after the last implementation and every task it appended (T037 to T040) is done; (3) the quickstart walked, steps 1 to 6 (T032) and step 7 (T036); (4) squash-merged into `develop` (`be8720a8`), the branch kept; (5) released in 0.1.14.dev1, every run it started green, taken by the reference with its drift check green; (6) the status line and the index row say complete. **Complete** |

---

## Phase 1: Setup

**Purpose**: the before-state, recorded.

- [X] T001 Confirm the checkout is on `feature/011-engine-owns-its-entry-points` and holds nothing but this specification's files as changes (`git status --short`); read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [X] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's four measures by its method (plan.md, Budget) and record them beside its "Today" column
- [X] T003 Record the evidence research R3 rests on, read-only: `content_hash` of `packages/base/src/cs_image_system/base/tfmodules/bootstrap_github` (`uv run --no-sync python -B -c` with `cs_image_system.engine.modules`), and the three lines of `REF/tfmodules/bootstrap_github/.csis-module`

---

## Phase 2: Foundational (the expectations turned)

**Purpose**: the tests that pin today's state name the state to come.
Each fails until Phase 3; record each failure.

- [X] T004 Turn the two pinned tests: in `tests/test_registration_namespaces.py` make `test_every_installed_plugin_carries_the_namespace_of_its_distribution` expect `derived["base_plugin"] == "engine"` and add `("cs-image-system-engine", "engine")` to the cases of `test_the_namespace_is_derived_from_the_distribution_name`; in `tests/test_module_sources.py` change `EXPECTED`'s key `"base"` to `"engine"` for `{"bootstrap_github"}`. Run both files with `just test-one`: record that they fail
- [X] T005 [P] Create `packages/base/tests/test_the_kit_declares_only_itself.py` (SPDX header as the directory's other tests): for `importlib.metadata.distribution("cs-image-system-base")`, no entry point is in the group `cs_image_system.plugins.base` or `cs_image_system.modules`; every entry point it declares loads (`ep.load()`); and each value names a module under `cs_image_system.base`. Run it: record that it fails on the two groups
- [X] T006 [P] Add two tests of "found once" (FR-007): in `tests/test_registration_namespaces.py`, exactly one entry point named `base_plugin` is in the group `cs_image_system.plugins.base` and its distribution is `cs-image-system-engine`; in `tests/test_module_sources.py`, `m.installed_modules()["bootstrap_github"]` has `distribution == "cs-image-system-engine"` and `namespace == "engine"`. Run them: record that they fail

---

## Phase 3: User Story 1 - The kit names nothing outside itself (Priority: P1) 🎯 MVP

**Goal**: the kit declares only what it ships; the engine declares the
base plugin and the module directory, and ships the module.

**Independent Test**: `just test-kit-alone` passes with no skip: the kit
installed with only what it declares, every entry point it declares
loaded. With the engine installed, the base plugin and `bootstrap_github`
are each found once, from the engine.

- [X] T007 [US1] Move the module directory, content untouched: `git mv packages/base/src/cs_image_system/base/tfmodules packages/engine/src/cs_image_system/engine/tfmodules`; `git diff -M --cached --stat` shows three renames at 100%
- [X] T008 [US1] Move the declarations: in `packages/base/pyproject.toml` delete the tables `[project.entry-points."cs_image_system.plugins.base"]` and `[project.entry-points."cs_image_system.modules"]` with the comment above the second, leaving `cs_image_system.sdk`; in `packages/engine/pyproject.toml` add both tables after `[project.urls]`, the first with `base_plugin = "cs_image_system.engine.init:initialize"`, the second with the same comment and `modules = "cs_image_system.engine:tfmodules"`
- [X] T009 [US1] Move the kit's version by its third number: `just sdk-bump kit last` (it moves the kit's version, every exact pin on it, the engine's among them, and the lock); then `just init`. Record the new version and that `packages/engine/pyproject.toml` pins it
- [X] T010 [US1] Add the recipe `test-kit-alone` to the `Justfile`, after `test-core` and in its form, with a comment saying what it proves: `@uv run --no-sync python scripts/isolated-run --subject "the kit alone" --require "cs-image-system-base" --root packages/base --tests tests/test_the_kit_declares_only_itself.py`; add `test-kit-alone` to the prerequisites of `test` after `test-core`, and name it wherever the `Justfile`'s comments list the isolated runs `test` holds
- [X] T011 [US1] In `.github/workflows/ci.yml`, job `core-alone`, add a step after "The core alone": `name: The kit alone`, `run: just test-kit-alone`; say so in the job's comment
- [X] T012 [US1] Checkpoint: `just test-kit-alone` (record its last line: passed, 0 skipped); `just test-one tests/test_registration_namespaces.py tests/test_module_sources.py packages/base/tests/test_the_kit_declares_only_itself.py tests/test_bootstrap.py tests/test_golden.py tests/test_ci_workflow.py tests/test_justfile_contract.py -q` passes; `just typecheck` 0 errors; `just lint` clean. A test that fails for the move and is not named in Phase 2 is recorded with its reason before it is changed

**Checkpoint**: Story 1 holds. The shared golden did not move.

---

## Phase 4: User Story 2 - A tree takes the release without a hand edit (Priority: P1)

**Goal**: a tree's unedited copy stamped `plugin: base` is refreshed by
its take and stamped `plugin: engine`; an edited copy is refused by
name; a copy named in `config: module_sources` is left alone.

**Independent Test**: over a fixture tree, the listing a take reads
(`init-config . --changes-since`) gives `refresh` for such a copy, the
writing re-stamps it, and the take keeps and commits it.

### Tests for User Story 2 (written first; each fails before T017 and T018)

- [X] T013 [P] [US2] In `tests/test_module_sources.py`, beside `test_an_unmodified_copy_of_an_older_release_is_refreshed`: a materialised copy whose stamp is rewritten to name another plugin (`Stamp(plugin="somewhere-else", release=..., hash=<unchanged>)`) gets `m.module_verdict(copy, release_hash, "docker") == m.REFRESH`; the same call with the stamp's own plugin, and the call with no plugin given, are `m.CURRENT`; with the copy also edited it is `m.EDITED`
- [X] T014 [US2] In `tests/test_module_sources.py`, after T013: `m.materialise_modules(dest)` over such a copy reports it under `refreshed`, leaves its files byte for byte and writes a stamp naming the module's own namespace and the installed release; the report's lines for it carry both plugin names; an edited copy stamped with another plugin is `refused` with or without `force`; one named in `overrides` is `skipped` and its stamp untouched
- [X] T015 [P] [US2] In `tests/test_changes_since.py`, beside `test_a_module_another_release_wrote_and_nobody_edited_is_one_refresh_entry`: a module copy with the release's content and a stamp naming another plugin is one `refresh <base>/<module>/` entry in the porcelain form, exit 0; the same copy edited is `edited`, exit 1
- [X] T016 [P] [US2] In `tests/test_take_recipe.py`, with the `world` fixture as `test_a_release_whose_changes_are_all_safe_is_refreshed_committed_and_recorded_in_one_run` uses it: a listing whose one entry is a module directory (`refresh tfmodules/<module>/`) ends in a commit that holds that directory's stamp, prints `take: refresh tfmodules/<module>/`, and puts back a file the listing did not name

### Implementation for User Story 2

- [X] T017 [US2] In `packages/engine/src/cs_image_system/engine/modules.py`: give `module_verdict` a third parameter `plugin: str | None = None`; for a stamped, unedited copy whose content is the release's, answer `REFRESH` when `plugin` is given and the stamp names another, else `CURRENT` (an edited copy is decided first, as today). In `materialise_modules` pass `module.namespace`, and for a copy refreshed for that reason record a note that names the plugin that ships the module now and the one its stamp named, in place of the line saying the copy "was another release's". Update the docstrings of both functions and the module's
- [X] T018 [US2] In `packages/system/src/cs_image_system/system/starters.py`, `_judge_modules`: pass `module.namespace` to `module_verdict`; say in its docstring that a copy whose module moved to another plugin is `refresh`. Leave `--changes-since`'s classes and exit codes as they are
- [X] T019 [US2] Checkpoint: `just test-one tests/test_module_sources.py tests/test_changes_since.py tests/test_take_recipe.py tests/test_starter_skeleton.py tests/test_starter_recipes.py -q` passes; `just typecheck` 0 errors. Then, in `REF` and read-only (the listing writes nothing), with this checkout's command and its own starters root as the previous one, so that only a module can differ: `uv run --no-sync --project HERE cs-image-system init-config . --changes-since <that root> --porcelain` lists `refresh tfmodules/bootstrap_github/` and no other module; record the lines, and that `git -C REF status --short` is empty afterwards

**Checkpoint**: Stories 1 and 2 hold.

---

## Phase 5: User Story 3 - Nothing a tree writes changes meaning (Priority: P2)

**Goal**: bare words load and emit as before; the old qualified form is
refused with the new form named.

**Independent Test**: an executable written `type: base/executable`
fails validation, its line carrying `engine/executable` and
`executable`; the goldens are unmoved.

- [X] T020 [US3] In `tests/test_version_checks.py`, with its `plugins` fixture: an executable whose `type` is `engine/executable` gets the generic checker from `version_checker_for`; one whose `type` is `base/executable` gets one error from `check_single_version`, whose text carries `engine/executable` and the bare `executable`; one with the default type is checked as today. Run it: record that the second case fails (no error is returned)
- [X] T021 [US3] In `packages/engine/src/cs_image_system/engine/commands/validate.py`, `check_single_version`: when no checker answers and the executable's type holds `registry.NAMESPACE_SEPARATOR`, return one error for that executable instead of the "version unchecked" line. Find the form to name with the registry's own `get_model(VCT.VERSION_CHECKER, <bare name>)` and `namespace_of_class`; when the bare name is registered nowhere, say that. A bare type nobody registers keeps today's behaviour. No alias and no table of moved names
- [X] T022 [US3] Checkpoint: `just test-one tests/test_version_checks.py tests/test_golden.py packages/system/tests/test_core_golden.py -q` passes; `just test-docker-alone` passes with no skip (the docker family's golden); record each. A golden that moved is read file by file and recorded, never accepted whole

**Checkpoint**: all three stories hold.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the move makes false (plan.md), the records and the
proof.

- [X] T023 [P] Correct `packages/base/README.md`: the passage that says the base plugin's declaration "stays here so that the registrations carry the namespace `base`" and that the modules entry point names the modules this package ships (near line 61); any row of its file table that lists `tfmodules`. The kit declares its surface and nothing else
- [X] T024 [P] Correct `packages/engine/README.md`: the passage that says both entry points "are declared by the kit's distribution" and that a stamp "names `base`" (near line 113), and the link to the module (near line 560), which becomes `src/cs_image_system/engine/tfmodules/bootstrap_github`
- [X] T025 [P] Correct `docs/DESIGN.md` near line 1177: the base plugin and the modules entry point are the engine's; a materialised module's stamp names `engine`
- [X] T026 [P] Correct three comments: on `CORE_NAMESPACE` in `packages/base/src/cs_image_system/base/registry.py` (it is the namespace of the kit's own models that no plugin registers; the constant itself does not change); the docstring of `namespace_of_distribution` in `packages/engine/src/cs_image_system/engine/loader.py` ("the core's own distribution becomes `base`"); the comment on `ModuleSource.namespace` in `packages/engine/src/cs_image_system/engine/modules.py`
- [X] T027 Correct the docstring in `packages/contract/src/cs_image_system/contract/modules.py` that says the core's modules are `base`'s, and move the contract's version by its third number for it: `version` in `packages/contract/pyproject.toml` and the umbrella's exact pin `cs-image-system-contract==` in the root `pyproject.toml`; `uv lock`; `just init`; `just test-one tests/test_contract.py tests/test_package_metadata.py -q` passes
- [X] T028 Write the release's note for trees (plan D2) in `docs/DAILY_DRIVER.md`, section 1.1, where taking a release is described: from the release that carries this change, a tree's take refreshes its copy of `bootstrap_github` once, the files the same and the stamp naming `engine`; the take says so and commits it; an edited copy stops the take by name, as any does. Name no version number
- [X] T029 Close the reminder (FR-009): move "Base's two entry points move to the engine" out of `REMINDERS.md` into `ATTIC/PAST_REMINDERS.md`, as it stood, under the heading it had there, newest first, with a first line saying it was closed by specification 011 and the date
- [X] T030 Run the documentation tests: `just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`, and `just lint`; then search the tree, with line wraps undone, for what T023 to T029 corrected (`base:tfmodules`, "declared by the kit", a stamp that "names `base`") and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says it
- [X] T031 Measure the budget again by the plan's method and write the figures in an "Actual" column of the table in `specs/011-engine-owns-its-entry-points/plan.md`, with a reason for any figure outside its range
- [X] T032 Walk [quickstart.md](quickstart.md) steps 1 to 6 and record each result; step 6 is `just test`, to a log: lint, the type check's error count, the tests passed and skipped, and each isolated run's line, `the kit alone` among them
- [X] T033 Run `/speckit-converge 011`; complete any task it appends, and record what it found
- [X] T034 Bring the specification's own files up to date: the status line of `specs/011-engine-owns-its-entry-points/spec.md` and the row for 011 in `specs/README.md`, with the date
- [X] T035 **RELEASE** (the operator's): the first release cut after this merges carries it. It changes the SDK and what a take does, so say to the operator that it should be proven in full (`just release ... --full`). Record the version, the kit's version it carries, and its runs
- [X] T036 In `REF` (the operator's), quickstart step 7: take T035's release; the take prints `take: refresh tfmodules/bootstrap_github/`, the stamp reads `plugin: engine`, and `just config-drift` exits 0. Record the three

---

## Dependencies & Execution Order

- **Phase 2** turns the expectations; nothing in it passes until
  Phase 3.
- **US1** (Phase 3) is the move. **US2** and **US3** both need it: a
  moved module is what US2 refreshes, and the base plugin's new
  namespace is what US3 names.
- **US2** and **US3** touch different files and do not depend on each
  other.
- **Phase 6**: T023 to T026 after the story they describe; T027 after
  T009 (one lock, moved twice otherwise); T032 after everything before
  it; T033 after T032; T035 needs the merge, T036 needs T035.

## Parallel Opportunities

- T005 and T006 beside T004.
- T013, T015 and T016 (three files); T014 follows T013 in the same
  file.
- T023 to T026 (different files).

## Implementation Strategy

- **MVP**: Phases 1 to 3: the kit declares only itself, proven alone.
- Then US2, so that the move reaches trees by their take, and US3, the
  one refusal.
- Then the statements, the proof, convergence, and the release that
  carries it, which is the operator's.

---

## Phase 7: Convergence

- [X] T037 Refuse the old qualified form whatever the executable is called: `check_single_version` in `packages/engine/src/cs_image_system/engine/commands/validate.py` refuses a qualified type only when no checker answers, and `version_checker_for` asks the executable's name first, so `packer`, `tofu`, `bash`, `ansible-playbook` or a cloud CLI written `type: base/executable` finds its own checker and passes; and a missing binary is reported before the refusal, which then never names `engine/executable`. Judge a qualified type that no plugin registers a checker under before the name and the binary, and hold it with a test over a tool that has a checker of its own per FR-006, Story 3/AC2 (partial)
- [X] T038 Correct three statements that the base plugin's registrations carry `base`: `packages/base/README.md` (the namespace paragraph, "the core's own registrations through its `base` entry point ... carry `base`"), `docs/GLOSSARY.md` ("the core's own registrations carry `base`") and `docs/PLUGINS.md` ("and the core's own registrations as `base`"); they carry `engine` per FR-009, Constitution X (contradicts)
- [X] T039 Describe the judgement of a module copy with its new case: `packages/engine/README.md` (the rules, and the signature `module_verdict(copy, release_hash)`), the comments on `REFRESH` and `CURRENT` in `packages/engine/src/cs_image_system/engine/modules.py`, and `docs/CONFIGURATION.md` (a refresh replaces "an older release's" copy) all leave out a copy whose module moved to another plugin per FR-004, Constitution X (contradicts)
- [X] T040 Correct four smaller statements: story 2 of `spec.md` ("nothing else in the tree changes"; the docker family's two stamps change too, as SC-003 says); the header comment of `.github/workflows/ci.yml` and the workflows passage of `docs/OPERATIONS.md`, which describe `core-alone` without its kit-alone step; and the `test-kit-alone` row of `docs/OPERATIONS.md`'s command table, which says it needs nothing where the package index serves its third-party packages per Constitution X (contradicts)

