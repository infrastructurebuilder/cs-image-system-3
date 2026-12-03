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
| T001 | 2026-12-02: on `feature/015-testpypi-race` at `4df147c4`, clean; three peer sessions idle; the reflog shows only this session's commits |
| T002 | 2026-12-02, before any change: `just test` exit 0: pyright 0 errors; 2,743 passed, none skipped (6 min 28 s); every isolated run passed |
| T003-T005 | 2026-12-02: `tests/test_index_knows.py` first (6 failed); `index-knows --installable [--no-deps]`: `uv pip install --dry-run --refresh --no-cache --color never --python <this python> --target <scratch>` with the release's index form; exit 0 resolves, 1 a resolver's no (the cause line, or a listed file answering 404: the race), 2 the index unreachable or uv refusing the question (its own wording kept apart); the listed form unchanged. uv's real wordings were read by hand against local endpoints and one read-only TestPyPI ask |
| T006-T008, T025 | 2026-12-02: tests first; the release-take's wait asks `--installable 'cs-image-system[all]==<v>'`, takes after two yes answers in a row, says a new line each time the reason changes, counts exit 2 as not yet, and at the bound refuses with the last real reason (or that TestPyPI did not answer), the release done and the take's command printed; the listed form kept for the refusal before the bump. `release-watch` says "what it published is there" only when installable, with its own verdict for listed but not installable. Review fixes: the Justfile's comments and `[doc]` strings, the `release_take` docstring, the refusal's reason |
| T009-T011 | 2026-12-02: tests first; `isolated-run` asks installable only for a listed version; listed but not installable (or the ask unanswered): this checkout's build when it is that version, said; otherwise (an old end of the range) the run refuses by name rather than silently moving the end (a review finding); `just test-docker-alone` passed |
| T012-T014 | 2026-12-02: tests first; the skeleton's take retries its install every `TAKE_INSTALL_INTERVAL` (30) s for `TAKE_INSTALL_MINUTES` (10), says each retry with uv's last line, refuses at the bound with it, nothing changed; overrides read only as plain numbers; the scratch file removed on an interrupt (review findings) |
| T015-T016 | 2026-12-02: OPERATIONS, DAILY_DRIVER, the skeleton's CI_SETUP, INCIDENTS (the race at 0.1.15.dev1 and its cure); the rerun advice kept for an outage and for a final release's starters (whose CI is not covered), dropped for this repository's release walk; documentation tests and lint pass |
| T017 | 2026-12-02: `just test` exit 0: pyright 0 errors; **2,775 passed, none skipped**; every isolated run passed. Budget's "Actual" written: release tooling +135, the skeleton's take +27, test lines +444, each over its range with its reason |
| T018 | 2026-12-02, quickstart: step 1 230 passed; step 2 is T017; step 3, TestPyPI for real: `--installable 'cs-image-system[all]==0.1.15.dev1'` exit 0; `--no-deps 'cs-image-system-tofu-roots==0.0.0'` exit 1, "not installable: Because there is no version of cs-image-system-tofu-roots==0.0.0 ..." |
| T019 | 2026-12-02, first converge run: two independent read-only assessors (the code; the documents and records), each finding put to a refuter: 13 found, 7 held (all LOW: the isolated run's one-ask window, the final release's starters racing their CI, the index form written three times, the documents disagreeing on reruns, the spec's files behind the code, the quickstart missing the watcher, a budget figure), 6 refuted; folded into T027-T031 (Phase 7), tasks.md's checksum unchanged before the append |
| T027-T031 | 2026-12-02: T027 an install from the index that cannot find a pinned SDK version is treated as listed but not yet installable (the build when it is that version, said; else refused by name), retried while each failure names a new such pin (a review found one retry left a second library racing); T028 the starters job waits through `just wait-installable <version>`, the release-take's own wait shared (`release.py wait-installable`), before `just publish-starters`, run from the workflow file in its test; T029 `index-knows` and `isolated-run` read the index form from `cs_image_system.extras.INDEX_OPTIONS`, and a test holds the release-take's and the watcher's `[all]` requirement equal; T030 OPERATIONS, INCIDENTS, DAILY_DRIVER and the skeleton's CI_SETUP agree with the code (no rerun for the race on a release's own pushes or a final release's starters); T031 the contract, the data model, research R4, the quickstart and the budget brought to the built code. `just test` exit 0: pyright 0 errors, **2,791 passed, none skipped**, every isolated run passed |
| T020 | 2026-12-02: `spec.md`'s status line and 015's row in `specs/README.md` (❌, the run appended tasks; last check 2026-12-02; 31 tasks) brought up to date |
| T021 | 2026-12-02: the branch's CI passed on `af7deaff`; squash-merged into `develop` as `24e7dc14` with git-flow (`--squash --keep --push`), the message the outcome then the plan verbatim; `git diff develop feature/015-testpypi-race` empty; the branch kept locally and on origin |
| T022 | 2026-12-02: on the merge commit `24e7dc14`, `develop`'s CI and CI from scratch both passed |
| T023 | 2026-12-02, at the merge: the reference configuration (at 0.1.15.dev1) and the starters do **not yet** carry the skeleton's new `take` (no retry in the reference's Justfile); they take it at their next refresh (`init-config . --force` when `.csis-version` moves). Complete as recorded: the release-take's wait (T007) keeps the reference's take from racing until then |
| T024 | 2026-12-02: 0.1.16.dev1 (`93788fac`, tag `v0.1.16.dev1`), cut 2026-12-02 with `just release-take patch --full`: the full proof passed (12 legs ran, none excluded); after the tag the release-take's wait asked `index-knows --installable 'cs-image-system[all]==0.1.16.dev1'` and answered no four times (the umbrella, then `cs-image-system-ansible-plugin==0.1.16.dev1` not yet visible, cache nodes answering differently), then yes twice in a row; the take succeeded at its first try (`take: 0.1.16.dev1 is taken and recorded`); `just release-watch 0.1.16.dev1`: every run passed at its first attempt (the tag's CI and Publish, main's CI, develop's CI and CI from scratch, the reference's CI), "testpypi can install cs-image-system[all]==0.1.16.dev1"; the reference's `config-drift` current. **No step done by hand.** (A first attempt that afternoon stopped at its first probe, the reference's AWS session expired, nothing changed; the session refreshed itself and the second attempt ran.) **SC-001 met; 003's SC-008 met.** |
| T032-T033 | 2026-12-02, after the second converge run: OPERATIONS names a third place that can still, seldom, meet the race (the CI on a take's own push, the reference's or an adopter's), and the skeleton's CI_SETUP row covers it (a rerun of the failed job); the contract gains `release-watch`'s row (FR-010) and quickstart step 3 names the watcher and `just wait-installable` among the callers. Documentation tests and lint pass |
| T026 | 2026-12-02, at clarification: `REMINDERS.md` gains "After specification 015", the installable rule for every other family's code, raised once 015 is merged |

---

## Phase 1: Setup

- [X] T001 Confirm the checkout is on `feature/015-testpypi-race` at `1d8090e5` with no change; read the shared tree first (the agents' list, `git reflog -5`); record the start
- [X] T002 Run `just test` to a log before any change; record the pytest line (2,743 passed, none skipped), the type check and each isolated run's line; take the Budget's "Today" column in `specs/015-testpypi-race/plan.md` as it stands (measured at `39996c1a`)

---

## Phase 2: Foundational (the one rule)

**Purpose**: `index-knows --installable`, the question every waiter asks
(contracts/installable.md).

- [X] T003 Create `tests/test_index_knows.py` (the SPDX header its neighbours carry): with a stand-in `uv` on the PATH that records its arguments and answers as told, `scripts/index-knows --installable 'cs-image-system[all]==0.1.1'` asks `uv pip install --dry-run` with `--refresh`, `--no-cache`, a scratch `--target`, and the release's index form (`--index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match`), installs nothing, and exits 0 when `uv` resolves; exits 1 and prints the resolver's `cause:` line (or its last lines) when it does not; exits 2 when `uv` reports the index could not be reached; passes `--no-deps` through when given; the existing three-argument form (is it listed?) still answers as today. Run it: record that it fails
- [X] T004 In `scripts/index-knows`: the `--installable [--no-deps] <requirement>...` mode of research R3 and the contract, the module docstring saying both forms; no new script
- [X] T005 Checkpoint: T003 passes; `just typecheck` 0 errors; `just lint` clean

---

## Phase 3: User Story 1 - The take waits until the whole release installs (Priority: P1) 🎯 MVP

**Goal**: the release-take runs the take only after
`cs-image-system[all]==<version>` is installable twice in a row, within
its sixty minutes (D1).

**Independent Test**: quickstart step 1, the release-take rehearsed under
the stubbed shell.

- [X] T006 [US1] In `tests/test_release_script.py`: under the stubbed shell, the release-take's wait asks `index-knows --installable 'cs-image-system[all]==<version>'`; with answers no, yes, no, yes, yes it runs the take only after the last two consecutive yes answers (counted calls, the take's command after them); at the bound with the last answer no it refuses (exit 1), carries the resolver's reason the stub gave, says the release is done, prints the one command that finishes the take, and runs no take; a waiting line names the package the stub's reason gave, and a new line comes only when that reason changes (FR-003); with every answer exit 2 (TestPyPI unreachable), the wait counts them as not yet and the refusal at the bound says TestPyPI did not answer (the Edge Case); replace the tests that asserted the listed-only wait (`NOT_LISTED`, `LISTED`, the umbrella's `index-knows <url> <project> <version>` command) with these. Run it: record that it fails
- [X] T007 [US1] In `scripts/release.py`: `wait_listed` becomes the installable wait (D1): the command from `knows_command` gains the mode and the `[all]` requirement; two consecutive yes answers, `index_interval` apart, within `index_wait_minutes`; the messages (`WAITING`, `LISTED`, `NOT_LISTED`) say "installable"; a line with the resolver's reason (the package it names) each time that reason changes while waiting (FR-003), and the last reason at the bound; an ask that exits 2 counts as not yet, and at the bound the refusal says TestPyPI did not answer; the module docstring (~87-90) says what the release-take waits for now (Constitution X); the refusal of a version the index already knows (before the bump) keeps the listed form
- [X] T025 [US1] In `tests/test_release_watch.py` first (seen to fail), then `scripts/release-watch` (~434, ~123-138): the check after Publish asks `index-knows --installable 'cs-image-system[all]==<version>'` instead of the listed form; `ALL_GOOD` ("what it published is there") is said only on yes; listed but not installable is its own verdict line naming the resolver's reason (FR-010)
- [X] T008 [US1] Checkpoint: `just test-one tests/test_release_script.py tests/test_release_watch.py -q -k "take or wait or listed or installable"` passes, then both files whole

---

## Phase 4: User Story 2 - CI on a release's own pushes does not fail on the race (Priority: P2)

**Goal**: an isolated run installs a listed SDK version from the index
only when it is installable; otherwise this checkout's build, said (D2).

**Independent Test**: quickstart step 1, `tests/test_isolated_run.py`.

- [X] T009 [P] [US2] In `tests/test_isolated_run.py`: beside the table of `sdk_choices` cases (~209-214), a case where the build's version is listed (published) but the installable ask answers no: the choice is this checkout's build, and the line says it is listed but not yet installable; listed and installable: from the index, as today; the ask is made only for a version the page lists. Run it: record that it fails
- [X] T010 [US2] In `scripts/isolated-run`: `sdk_choices` (and `run`'s parameters, ~336) take an `installable` callable beside `published`, defaulting to `index-knows --installable --no-deps '<name>==<version>'`; a listed version that is not installable is taken from the build with a line naming why (`FROM_BUILD` plus "listed but not yet installable"); an ask that exits 2 (TestPyPI could not be asked) is taken from the build too, its line saying so; the docstrings at ~93-95 and ~142 say what counts as published now
- [X] T011 [US2] Checkpoint: `just test-one tests/test_isolated_run.py -q` passes; `just test-docker-alone` passes on the operator's machine

---

## Phase 5: User Story 3 - The take says why an install failed (Priority: P3)

**Goal**: the skeleton's take retries its install every 30 s for 10 min
and shows the installer's reason when it gives up (D3).

**Independent Test**: quickstart step 1, `tests/test_take_recipe.py`.

- [X] T012 [P] [US3] In `tests/test_take_recipe.py`: with its stand-in `uv` (`UV_STUB`) told to fail `tool install` twice then succeed, the take installs at the third try and goes on as today (the install counted three times); told to fail always (with the waits shortened through an environment variable the recipe reads for its interval and bound), the take refuses, nothing changed, and its output carries the stand-in's own error line. Run it: record that it fails
- [X] T013 [US3] In `docs/examples/_skeleton/Justfile` `take` (~170-180): the install retried every `TAKE_INSTALL_INTERVAL` seconds (default 30) until `TAKE_INSTALL_MINUTES` (default 10), its output kept in a temporary file; at the bound the refusal adds the installer's last lines; the comment says why (a release's packages become installable at different moments)
- [X] T014 [US3] Checkpoint: `just test-one tests/test_take_recipe.py tests/test_docs_examples.py -q` passes (the starters' copies of the skeleton agree)

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T015 [P] The documents (FR-009, plan's "Statements this change makes false"): `docs/OPERATIONS.md` (~2591, ~3951: the rerun advice kept for an outage, dropped for a run on a release's own pushes; the release walk's description of what the release-take waits for), `docs/DAILY_DRIVER.md` (~1292), the skeleton's `CI_SETUP.md` or README where the take's failure is explained, and a line in `docs/INCIDENTS.md` for the race met at 0.1.15.dev1 and its cure
- [X] T016 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`
- [X] T017 `just test` to a log: no `skipped`, the type check at 0 errors; measure the budget again and write the plan's "Actual" column with a reason for any figure outside its range
- [X] T018 Walk quickstart steps 1 to 3 and record each result; step 3 asks TestPyPI for real (`index-knows --installable 'cs-image-system[all]==0.1.15.dev1'` exit 0, `cs-image-system-tofu-roots==0.0.0` exit 1 with its reason)
- [X] T019 Run `/speckit-converge 015`; complete any task it appends, and record what it found
- [X] T020 Bring the specification's own files up to date: the status line of `specs/015-testpypi-race/spec.md` and the row for 015 in `specs/README.md`, with the date
- [X] T021 The squash-merge of `feature/015-testpypi-race` into `develop`, the branch kept, once its CI passes (the operator's word)
- [X] T022 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [X] T023 Record, at the merge, whether the reference configuration and the starters carry the skeleton's new `take` yet (they take it at their next refresh, `cs-image-system init-config . --force` when `.csis-version` moves): "not yet" is a complete record, since the release-take's wait (T007) keeps the reference's take from racing; the refresh itself follows the release and does not hold this task
- [X] T026 Add to `REMINDERS.md` (a section "After specification 015"): apply the installable rule (`index-knows --installable`, or the same `uv` resolve where that script is not reachable) to every other family's code that asks TestPyPI for a just-published release: the Google Cloud and Okta repositories' CI and release recipes; raise it once 015 is merged, and record the outcome there (the operator, 2026-12-02)
- [X] T024 **RELEASE** (the operator's; SC-001): the next release, `just release-take patch` (`--full` when asked), then `GH_PAGER=cat just release-watch <version>`; record the take at its first try, every run passing with no rerun, and any step done by hand; 003's SC-008 recorded as met or not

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

---

## Phase 7: Convergence

- [X] T027 Close the isolated run's remaining window: when the install of an SDK library chosen from the index (one installable yes, then the install) fails because that version cannot be found, the run treats it as listed but not yet installable (this checkout's build when it is that version, said; otherwise the refusal by name), rather than failing the run, so CI on a release's own pushes needs no rerun for the race, in `scripts/isolated-run` with its test in `tests/test_isolated_run.py` per FR-005, US2/AC2-3, SC-001 (partial)
- [X] T028 Guard the final release's starters: `.github/workflows/publish.yml`'s `starters` job runs `just publish-starters` only after `scripts/index-knows --installable 'cs-image-system[all]==<version>'` has answered yes twice in a row (within the release-take's bound), so the template repositories' CI ("Install the released system") does not race the upload; its test beside the others in `tests/test_ci_workflow.py` runs the step under a stand-in per Clarification Q1 (the starter skeleton in scope), FR-001, SC-001 (partial)
- [X] T029 Give the release's index form one owner: `scripts/index-knows` and `scripts/isolated-run` take it from `src/cs_image_system/extras.py`'s `INDEX_OPTIONS` (the owner `tests/test_with_released_families.py` already reads), and the `cs-image-system[all]=={version}` requirement is stated once for `scripts/release.py` and `scripts/release-watch` (or a test holds the two equal) per Constitution VIII (contradicts)
- [X] T030 Make the documents agree on CI and the race after T027 and T028: `docs/OPERATIONS.md` (~2607-2611 and ~4010-4016), `docs/INCIDENTS.md` (~90-93), the skeleton's `CI_SETUP.md` (a row for "Install the released system" failing right after a final release, if any window remains) per FR-009, Constitution X (contradicts)
- [X] T031 Bring the specification's files to the built code: `contracts/installable.md`'s isolated-run row and `data-model.md`'s waits (a listed end that is not this checkout's build and does not install is refused by name; the install fallback of T027); `research.md` R4 a dated note; `quickstart.md` step 1 adds `tests/test_release_watch.py` and its table FR-010; the plan's Budget "Today" for the release tooling re-measured (5,076 at `39996c1a`) and its Actual's difference corrected per Constitution X, FR-010 (contradicts)

---

## Phase 8: Convergence

- [X] T032 Name the third place that can still, seldom, meet the race: the CI on a take's own push (the reference configuration's, or an adopter's after their take), whose "Install the released system" installs once with no retry; in `docs/OPERATIONS.md` (~2615-2621, where "Two places can still meet the race" leaves it out) and `docs/examples/_skeleton/CI_SETUP.md` (~782, whose row covers only a final release's push into a template repository), each saying what to do (a rerun of the failed job, as for an outage) per FR-009, Constitution X (contradicts)
- [X] T033 Bring the specification's files to the watcher: `specs/015-testpypi-race/contracts/installable.md` gains a `scripts/release-watch` row (`cs-image-system[all]==<version>`, asked once; on no, the listed form and its own "listed but not installable" verdict with the installer's reason; on exit 2, that it could not be asked, FR-010); `quickstart.md` step 3 names the watcher and `just wait-installable` among the callers per T031, FR-010, Constitution X (partial)
