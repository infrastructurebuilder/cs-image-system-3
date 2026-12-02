# Tasks: A release's walk waits until what it published can be installed

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/installable.md](contracts/installable.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names;
each is written first and seen to fail (plan, Constitution II and IX).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/015-testpypi-race`, from `develop` at
  `39996c1a` (spec `8f7f6e2a`, plan `1d8090e5`).
- **Nothing is published, pushed, released or applied** by a task here
  but T024, which is the next release. Nothing is committed or pushed
  unless the operator asks.
- No new release script (003's FR-016): the one rule is a mode of
  `scripts/index-knows`.
- Tests never reach TestPyPI: `uv` is a stand-in on the PATH, or the
  caller's run is the release family's stubbed shell. Only quickstart
  step 3 asks TestPyPI, by hand.
- No test asserts a sentence (Constitution IX): assert the commands run,
  their order and count, exits, and the names a line carries.
- Nothing retries a push, a tag, a commit or an upload (FR-008).
- Versions: no package's code changes, so none move.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test` (about ten minutes).

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T026 | 2026-12-02, at clarification: `REMINDERS.md` gains "After specification 015", the installable rule for every other family's code, raised once 015 is merged |

---

## Phase 1: Setup

- [ ] T001 Confirm the checkout is on `feature/015-testpypi-race` at `1d8090e5` with no change; read the shared tree first (the agents' list, `git reflog -5`); record the start
- [ ] T002 Run `just test` to a log before any change; record the pytest line (2,743 passed, none skipped), the type check and each isolated run's line; take the Budget's "Today" column in `specs/015-testpypi-race/plan.md` as it stands (measured at `39996c1a`)

---

## Phase 2: Foundational (the one rule)

**Purpose**: `index-knows --installable`, the question every waiter asks
(contracts/installable.md).

- [ ] T003 Create `tests/test_index_knows.py` (the SPDX header its neighbours carry): with a stand-in `uv` on the PATH that records its arguments and answers as told, `scripts/index-knows --installable 'cs-image-system[all]==0.1.1'` asks `uv pip install --dry-run` with `--refresh`, `--no-cache`, a scratch `--target`, and the release's index form (`--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match`), installs nothing, and exits 0 when `uv` resolves; exits 1 and prints the resolver's `cause:` line (or its last lines) when it does not; exits 2 when `uv` reports the index could not be reached; passes `--no-deps` through when given; the existing three-argument form (is it listed?) still answers as today. Run it: record that it fails
- [ ] T004 In `scripts/index-knows`: the `--installable [--no-deps] <requirement>...` mode of research R3 and the contract, the module docstring saying both forms; no new script
- [ ] T005 Checkpoint: T003 passes; `just typecheck` 0 errors; `just lint` clean

---

## Phase 3: User Story 1 - The take waits until the whole release installs (Priority: P1) 🎯 MVP

**Goal**: the release-take runs the take only after
`cs-image-system[all]==<version>` is installable twice in a row, within
its sixty minutes (D1).

**Independent Test**: quickstart step 1, the release-take rehearsed under
the stubbed shell.

- [ ] T006 [US1] In `tests/test_release_script.py`: under the stubbed shell, the release-take's wait asks `index-knows --installable 'cs-image-system[all]==<version>'`; with answers no, yes, no, yes, yes it runs the take only after the last two consecutive yes answers (counted calls, the take's command after them); at the bound with the last answer no it refuses (exit 1), carries the resolver's reason the stub gave, says the release is done, prints the one command that finishes the take, and runs no take; a waiting line names the package the stub's reason gave, and a new line comes only when that reason changes (FR-003); with every answer exit 2 (TestPyPI unreachable), the wait counts them as not yet and the refusal at the bound says TestPyPI did not answer (the Edge Case); replace the tests that asserted the listed-only wait (`NOT_LISTED`, `LISTED`, the umbrella's `index-knows <url> <project> <version>` command) with these. Run it: record that it fails
- [ ] T007 [US1] In `scripts/release.py`: `wait_listed` becomes the installable wait (D1): the command from `knows_command` gains the mode and the `[all]` requirement; two consecutive yes answers, `index_interval` apart, within `index_wait_minutes`; the messages (`WAITING`, `LISTED`, `NOT_LISTED`) say "installable"; a line with the resolver's reason (the package it names) each time that reason changes while waiting (FR-003), and the last reason at the bound; an ask that exits 2 counts as not yet, and at the bound the refusal says TestPyPI did not answer; the module docstring (~87-90) says what the release-take waits for now (Constitution X); the refusal of a version the index already knows (before the bump) keeps the listed form
- [ ] T025 [US1] In `tests/test_release_watch.py` first (seen to fail), then `scripts/release-watch` (~434, ~123-138): the check after Publish asks `index-knows --installable 'cs-image-system[all]==<version>'` instead of the listed form; `ALL_GOOD` ("what it published is there") is said only on yes; listed but not installable is its own verdict line naming the resolver's reason (FR-010)
- [ ] T008 [US1] Checkpoint: `just test-one tests/test_release_script.py tests/test_release_watch.py -q -k "take or wait or listed or installable"` passes, then both files whole

---

## Phase 4: User Story 2 - CI on a release's own pushes does not fail on the race (Priority: P2)

**Goal**: an isolated run installs a listed SDK version from the index
only when it is installable; otherwise this checkout's build, said (D2).

**Independent Test**: quickstart step 1, `tests/test_isolated_run.py`.

- [ ] T009 [P] [US2] In `tests/test_isolated_run.py`: beside the table of `sdk_choices` cases (~209-214), a case where the build's version is listed (published) but the installable ask answers no: the choice is this checkout's build, and the line says it is listed but not yet installable; listed and installable: from the index, as today; the ask is made only for a version the page lists. Run it: record that it fails
- [ ] T010 [US2] In `scripts/isolated-run`: `sdk_choices` (and `run`'s parameters, ~336) take an `installable` callable beside `published`, defaulting to `index-knows --installable --no-deps '<name>==<version>'`; a listed version that is not installable is taken from the build with a line naming why (`FROM_BUILD` plus "listed but not yet installable"); an ask that exits 2 (TestPyPI could not be asked) is taken from the build too, its line saying so; the docstrings at ~93-95 and ~142 say what counts as published now
- [ ] T011 [US2] Checkpoint: `just test-one tests/test_isolated_run.py -q` passes; `just test-docker-alone` passes on the operator's machine

---

## Phase 5: User Story 3 - The take says why an install failed (Priority: P3)

**Goal**: the skeleton's take retries its install every 30 s for 10 min
and shows the installer's reason when it gives up (D3).

**Independent Test**: quickstart step 1, `tests/test_take_recipe.py`.

- [ ] T012 [P] [US3] In `tests/test_take_recipe.py`: with its stand-in `uv` (`UV_STUB`) told to fail `tool install` twice then succeed, the take installs at the third try and goes on as today (the install counted three times); told to fail always (with the waits shortened through an environment variable the recipe reads for its interval and bound), the take refuses, nothing changed, and its output carries the stand-in's own error line. Run it: record that it fails
- [ ] T013 [US3] In `docs/examples/_skeleton/Justfile` `take` (~170-180): the install retried every `TAKE_INSTALL_INTERVAL` seconds (default 30) until `TAKE_INSTALL_MINUTES` (default 10), its output kept in a temporary file; at the bound the refusal adds the installer's last lines; the comment says why (a release's packages become installable at different moments)
- [ ] T014 [US3] Checkpoint: `just test-one tests/test_take_recipe.py tests/test_docs_examples.py -q` passes (the starters' copies of the skeleton agree)

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T015 [P] The documents (FR-009, plan's "Statements this change makes false"): `docs/OPERATIONS.md` (~2591, ~3951: the rerun advice kept for an outage, dropped for a run on a release's own pushes; the release walk's description of what the release-take waits for), `docs/DAILY_DRIVER.md` (~1292), the skeleton's `CI_SETUP.md` or README where the take's failure is explained, and a line in `docs/INCIDENTS.md` for the race met at 0.1.15.dev1 and its cure
- [ ] T016 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`
- [ ] T017 `just test` to a log: no `skipped`, the type check at 0 errors; measure the budget again and write the plan's "Actual" column with a reason for any figure outside its range
- [ ] T018 Walk quickstart steps 1 to 3 and record each result; step 3 asks TestPyPI for real (`index-knows --installable 'cs-image-system[all]==0.1.15.dev1'` exit 0, `cs-image-system-tofu-roots==0.0.0` exit 1 with its reason)
- [ ] T019 Run `/speckit-converge 015`; complete any task it appends, and record what it found
- [ ] T020 Bring the specification's own files up to date: the status line of `specs/015-testpypi-race/spec.md` and the row for 015 in `specs/README.md`, with the date
- [ ] T021 The squash-merge of `feature/015-testpypi-race` into `develop`, the branch kept, once its CI passes (the operator's word)
- [ ] T022 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T023 Record, at the merge, whether the reference configuration and the starters carry the skeleton's new `take` yet (they take it at their next refresh, `cs-image-system init-config . --force` when `.csis-version` moves): "not yet" is a complete record, since the release-take's wait (T007) keeps the reference's take from racing; the refresh itself follows the release and does not hold this task
- [X] T026 Add to `REMINDERS.md` (a section "After specification 015"): apply the installable rule (`index-knows --installable`, or the same `uv` resolve where that script is not reachable) to every other family's code that asks TestPyPI for a just-published release: the Google Cloud and Okta repositories' CI and release recipes; raise it once 015 is merged, and record the outcome there (the operator, 2026-12-02)
- [ ] T024 **RELEASE** (the operator's; SC-001): the next release, `just release-take patch` (`--full` when asked), then `GH_PAGER=cat just release-watch <version>`; record the take at its first try, every run passing with no rerun, and any step done by hand; 003's SC-008 recorded as met or not

---

## Dependencies & Execution Order

- **Phase 1** first; **Phase 2** (the mode) blocks US1 and US2.
- **US1** and **US2** need Phase 2 and touch different files; **US3**
  (the skeleton's take) needs nothing but Phase 1.
- **Phase 6**: T015 and T016 after the stories; T017 and T018 after
  them; T019 after T018; T021 to T024 in order, each the operator's word
  where it says so.

## Parallel Opportunities

- US2's T009 beside US1's T006 (different test files).
- US3 (T012, T013) beside Phase 2 and US1.
- T015 beside T016's preparation.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the mode and the release-take's wait, which is
  what keeps the next release's take from racing (its reference still
  runs the old take recipe then).
- Then US2 (CI), US3 (the take), the documents, the proof, convergence,
  the merge, and the next release.
