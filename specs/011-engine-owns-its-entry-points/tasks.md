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

---

## Phase 1: Setup

**Purpose**: the before-state, recorded.

- [ ] T001 Confirm the checkout is on `feature/011-engine-owns-its-entry-points` and holds nothing but this specification's files as changes (`git status --short`); read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [ ] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's four measures by its method (plan.md, Budget) and record them beside its "Today" column
- [ ] T003 Record the evidence research R3 rests on, read-only: `content_hash` of `packages/base/src/cs_image_system/base/tfmodules/bootstrap_github` (`uv run --no-sync python -B -c` with `cs_image_system.engine.modules`), and the three lines of `REF/tfmodules/bootstrap_github/.csis-module`

---

## Phase 2: Foundational (the expectations turned)

**Purpose**: the tests that pin today's state name the state to come.
Each fails until Phase 3; record each failure.

- [ ] T004 Turn the two pinned tests: in `tests/test_registration_namespaces.py` make `test_every_installed_plugin_carries_the_namespace_of_its_distribution` expect `derived["base_plugin"] == "engine"` and add `("cs-image-system-engine", "engine")` to the cases of `test_the_namespace_is_derived_from_the_distribution_name`; in `tests/test_module_sources.py` change `EXPECTED`'s key `"base"` to `"engine"` for `{"bootstrap_github"}`. Run both files with `just test-one`: record that they fail
- [ ] T005 [P] Create `packages/base/tests/test_the_kit_declares_only_itself.py` (SPDX header as the directory's other tests): for `importlib.metadata.distribution("cs-image-system-base")`, no entry point is in the group `cs_image_system.plugins.base` or `cs_image_system.modules`; every entry point it declares loads (`ep.load()`); and each value names a module under `cs_image_system.base`. Run it: record that it fails on the two groups
- [ ] T006 [P] Add two tests of "found once" (FR-007): in `tests/test_registration_namespaces.py`, exactly one entry point named `base_plugin` is in the group `cs_image_system.plugins.base` and its distribution is `cs-image-system-engine`; in `tests/test_module_sources.py`, `m.installed_modules()["bootstrap_github"]` has `distribution == "cs-image-system-engine"` and `namespace == "engine"`. Run them: record that they fail

---

## Phase 3: User Story 1 - The kit names nothing outside itself (Priority: P1) 🎯 MVP

**Goal**: the kit declares only what it ships; the engine declares the
base plugin and the module directory, and ships the module.

**Independent Test**: `just test-kit-alone` passes with no skip: the kit
installed with only what it declares, every entry point it declares
loaded. With the engine installed, the base plugin and `bootstrap_github`
are each found once, from the engine.

- [ ] T007 [US1] Move the module directory, content untouched: `git mv packages/base/src/cs_image_system/base/tfmodules packages/engine/src/cs_image_system/engine/tfmodules`; `git diff -M --cached --stat` shows three renames at 100%
- [ ] T008 [US1] Move the declarations: in `packages/base/pyproject.toml` delete the tables `[project.entry-points."cs_image_system.plugins.base"]` and `[project.entry-points."cs_image_system.modules"]` with the comment above the second, leaving `cs_image_system.sdk`; in `packages/engine/pyproject.toml` add both tables after `[project.urls]`, the first with `base_plugin = "cs_image_system.engine.init:initialize"`, the second with the same comment and `modules = "cs_image_system.engine:tfmodules"`
- [ ] T009 [US1] Move the kit's version by its third number: `just sdk-bump kit last` (it moves the kit's version, every exact pin on it, the engine's among them, and the lock); then `just init`. Record the new version and that `packages/engine/pyproject.toml` pins it
- [ ] T010 [US1] Add the recipe `test-kit-alone` to the `Justfile`, after `test-core` and in its form, with a comment saying what it proves: `@uv run --no-sync python scripts/isolated-run --subject "the kit alone" --require "cs-image-system-base" --root packages/base --tests tests/test_the_kit_declares_only_itself.py`; add `test-kit-alone` to the prerequisites of `test` after `test-core`, and name it wherever the `Justfile`'s comments list the isolated runs `test` holds
- [ ] T011 [US1] In `.github/workflows/ci.yml`, job `core-alone`, add a step after "The core alone": `name: The kit alone`, `run: just test-kit-alone`; say so in the job's comment
- [ ] T012 [US1] Checkpoint: `just test-kit-alone` (record its last line: passed, 0 skipped); `just test-one tests/test_registration_namespaces.py tests/test_module_sources.py packages/base/tests/test_the_kit_declares_only_itself.py tests/test_bootstrap.py tests/test_golden.py tests/test_ci_workflow.py tests/test_justfile_contract.py -q` passes; `just typecheck` 0 errors; `just lint` clean. A test that fails for the move and is not named in Phase 2 is recorded with its reason before it is changed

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

- [ ] T013 [P] [US2] In `tests/test_module_sources.py`, beside `test_an_unmodified_copy_of_an_older_release_is_refreshed`: a materialised copy whose stamp is rewritten to name another plugin (`Stamp(plugin="somewhere-else", release=..., hash=<unchanged>)`) gets `m.module_verdict(copy, release_hash, "docker") == m.REFRESH`; the same call with the stamp's own plugin, and the call with no plugin given, are `m.CURRENT`; with the copy also edited it is `m.EDITED`
- [ ] T014 [US2] In `tests/test_module_sources.py`, after T013: `m.materialise_modules(dest)` over such a copy reports it under `refreshed`, leaves its files byte for byte and writes a stamp naming the module's own namespace and the installed release; the report's lines for it carry both plugin names; an edited copy stamped with another plugin is `refused` with or without `force`; one named in `overrides` is `skipped` and its stamp untouched
- [ ] T015 [P] [US2] In `tests/test_changes_since.py`, beside `test_a_module_another_release_wrote_and_nobody_edited_is_one_refresh_entry`: a module copy with the release's content and a stamp naming another plugin is one `refresh <base>/<module>/` entry in the porcelain form, exit 0; the same copy edited is `edited`, exit 1
- [ ] T016 [P] [US2] In `tests/test_take_recipe.py`, with the `world` fixture as `test_a_release_whose_changes_are_all_safe_is_refreshed_committed_and_recorded_in_one_run` uses it: a listing whose one entry is a module directory (`refresh tfmodules/<module>/`) ends in a commit that holds that directory's stamp, prints `take: refresh tfmodules/<module>/`, and puts back a file the listing did not name

### Implementation for User Story 2

- [ ] T017 [US2] In `packages/engine/src/cs_image_system/engine/modules.py`: give `module_verdict` a third parameter `plugin: str | None = None`; for a stamped, unedited copy whose content is the release's, answer `REFRESH` when `plugin` is given and the stamp names another, else `CURRENT` (an edited copy is decided first, as today). In `materialise_modules` pass `module.namespace`, and for a copy refreshed for that reason record a note that names the plugin that ships the module now and the one its stamp named, in place of the line saying the copy "was another release's". Update the docstrings of both functions and the module's
- [ ] T018 [US2] In `packages/system/src/cs_image_system/system/starters.py`, `_judge_modules`: pass `module.namespace` to `module_verdict`; say in its docstring that a copy whose module moved to another plugin is `refresh`. Leave `--changes-since`'s classes and exit codes as they are
- [ ] T019 [US2] Checkpoint: `just test-one tests/test_module_sources.py tests/test_changes_since.py tests/test_take_recipe.py tests/test_starter_skeleton.py tests/test_starter_recipes.py -q` passes; `just typecheck` 0 errors. Then, in `REF` and read-only (the listing writes nothing), with this checkout's command and its own starters root as the previous one, so that only a module can differ: `uv run --no-sync --project HERE cs-image-system init-config . --changes-since <that root> --porcelain` lists `refresh tfmodules/bootstrap_github/` and no other module; record the lines, and that `git -C REF status --short` is empty afterwards

**Checkpoint**: Stories 1 and 2 hold.

---

## Phase 5: User Story 3 - Nothing a tree writes changes meaning (Priority: P2)

**Goal**: bare words load and emit as before; the old qualified form is
refused with the new form named.

**Independent Test**: an executable written `type: base/executable`
fails validation, its line carrying `engine/executable` and
`executable`; the goldens are unmoved.

- [ ] T020 [US3] In `tests/test_version_checks.py`, with its `plugins` fixture: an executable whose `type` is `engine/executable` gets the generic checker from `version_checker_for`; one whose `type` is `base/executable` gets one error from `check_single_version`, whose text carries `engine/executable` and the bare `executable`; one with the default type is checked as today. Run it: record that the second case fails (no error is returned)
- [ ] T021 [US3] In `packages/engine/src/cs_image_system/engine/commands/validate.py`, `check_single_version`: when no checker answers and the executable's type holds `registry.NAMESPACE_SEPARATOR`, return one error for that executable instead of the "version unchecked" line. Find the form to name with the registry's own `get_model(VCT.VERSION_CHECKER, <bare name>)` and `namespace_of_class`; when the bare name is registered nowhere, say that. A bare type nobody registers keeps today's behaviour. No alias and no table of moved names
- [ ] T022 [US3] Checkpoint: `just test-one tests/test_version_checks.py tests/test_golden.py packages/system/tests/test_core_golden.py -q` passes; `just test-docker-alone` passes with no skip (the docker family's golden); record each. A golden that moved is read file by file and recorded, never accepted whole

**Checkpoint**: all three stories hold.

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the move makes false (plan.md), the records and the
proof.

- [ ] T023 [P] Correct `packages/base/README.md`: the passage that says the base plugin's declaration "stays here so that the registrations carry the namespace `base`" and that the modules entry point names the modules this package ships (near line 61); any row of its file table that lists `tfmodules`. The kit declares its surface and nothing else
- [ ] T024 [P] Correct `packages/engine/README.md`: the passage that says both entry points "are declared by the kit's distribution" and that a stamp "names `base`" (near line 113), and the link to the module (near line 560), which becomes `src/cs_image_system/engine/tfmodules/bootstrap_github`
- [ ] T025 [P] Correct `docs/DESIGN.md` near line 1177: the base plugin and the modules entry point are the engine's; a materialised module's stamp names `engine`
- [ ] T026 [P] Correct three comments: on `CORE_NAMESPACE` in `packages/base/src/cs_image_system/base/registry.py` (it is the namespace of the kit's own models that no plugin registers; the constant itself does not change); the docstring of `namespace_of_distribution` in `packages/engine/src/cs_image_system/engine/loader.py` ("the core's own distribution becomes `base`"); the comment on `ModuleSource.namespace` in `packages/engine/src/cs_image_system/engine/modules.py`
- [ ] T027 Correct the docstring in `packages/contract/src/cs_image_system/contract/modules.py` that says the core's modules are `base`'s, and move the contract's version by its third number for it: `version` in `packages/contract/pyproject.toml` and the umbrella's exact pin `cs-image-system-contract==` in the root `pyproject.toml`; `uv lock`; `just init`; `just test-one tests/test_contract.py tests/test_package_metadata.py -q` passes
- [ ] T028 Write the release's note for trees (plan D2) in `docs/DAILY_DRIVER.md`, section 1.1, where taking a release is described: from the release that carries this change, a tree's take refreshes its copy of `bootstrap_github` once, the files the same and the stamp naming `engine`; the take says so and commits it; an edited copy stops the take by name, as any does. Name no version number
- [ ] T029 Close the reminder (FR-009): move "Base's two entry points move to the engine" out of `REMINDERS.md` into `ATTIC/PAST_REMINDERS.md`, as it stood, under the heading it had there, newest first, with a first line saying it was closed by specification 011 and the date
- [ ] T030 Run the documentation tests: `just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`, and `just lint`; then search the tree, with line wraps undone, for what T023 to T029 corrected (`base:tfmodules`, "declared by the kit", a stamp that "names `base`") and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says it
- [ ] T031 Measure the budget again by the plan's method and write the figures in an "Actual" column of the table in `specs/011-engine-owns-its-entry-points/plan.md`, with a reason for any figure outside its range
- [ ] T032 Walk [quickstart.md](quickstart.md) steps 1 to 6 and record each result; step 6 is `just test`, to a log: lint, the type check's error count, the tests passed and skipped, and each isolated run's line, `the kit alone` among them
- [ ] T033 Run `/speckit-converge 011`; complete any task it appends, and record what it found
- [ ] T034 Bring the specification's own files up to date: the status line of `specs/011-engine-owns-its-entry-points/spec.md` and the row for 011 in `specs/README.md`, with the date
- [ ] T035 **RELEASE** (the operator's): the first release cut after this merges carries it. It changes the SDK and what a take does, so say to the operator that it should be proven in full (`just release ... --full`). Record the version, the kit's version it carries, and its runs
- [ ] T036 In `REF` (the operator's), quickstart step 7: take T035's release; the take prints `take: refresh tfmodules/bootstrap_github/`, the stamp reads `plugin: engine`, and `just config-drift` exits 0. Record the three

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
