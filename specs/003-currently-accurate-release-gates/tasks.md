# Tasks: Release gates that cannot report a pass they did not earn

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/](contracts/), [quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names;
each is written first and seen to fail (plan, Constitution II and IX).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US5)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/003-currently-accurate-release-gates`, from
  `develop` at `5c1dc6ef` (the plan redone).
- **Nothing is published, pushed, applied or powered on or off** by a
  task here. A rehearsal is the release family's tests over scratch
  remotes (research R15). A task marked **RELEASE** is the operator's
  and stops. Nothing is committed or pushed unless the operator asks.
- No new release script (FR-016): the leg runner and `finish` are
  subcommands of `scripts/release.py`; the Justfile's recipes wrap them.
- No test asserts a sentence (Constitution IX): assert exit codes, the
  commands run or not run (the stubbed shell's calls), the counts and the
  names a line carries. A test that reads a recipe's or a workflow's text
  for `SKIPPED` is replaced by one that runs it.
- Versions: nothing here is a package's code, so no version moves.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test`. Do not edit the tree while they
  run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |

---

## Phase 1: Setup

- [ ] T001 Confirm the checkout is on `feature/003-currently-accurate-release-gates` with no change but this specification's files; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [ ] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check, the tests passed and skipped (23 today) and each isolated run's line. Re-take the plan's measures (research R17's method: source, test lines and tests; the release tooling's files; the release tooling's tests) and write them as the Budget's "Today" column in `specs/003-currently-accurate-release-gates/plan.md`
- [ ] T003 Reproduce research R1 read-only, by reading and by the stubbed shell where it can (never a real release): `full-test-legs` with `docker info` answering 1 and no `cfg/_config.yml` prints its `SKIPPED` lines and `full-test: passed`, exit 0 (a scratch copy of the recipe's bash under a stubbed `docker` and `just`); record the fifteen items' lines as they stand

---

## Phase 2: Foundational (the leg table and its verdict)

**Purpose**: the legs as one table in `scripts/release.py`, run with
exclusions by name and a three-count verdict (research R2, R3, R5;
contracts/full-test-verdict.md). The release's gate (US1) and the test
run's honesty (US2) both stand on it.

### Tests first (each fails before T007)

- [ ] T004 Create `tests/test_full_test_legs.py` (the SPDX header its neighbours carry): through the release family's stubbed shell (`tests/test_release_script.py`'s `FakeShell` pattern), `release.py legs` with every prerequisite answering runs the twelve legs of `data-model.md`'s table in order and ends `passed (12 legs ran)`, exit 0; `legs list` prints the table (names and needs, no Podman leg). Run it: record that it fails
- [ ] T005 In `tests/test_full_test_legs.py`: `docker info` failing and no exclusion fails the run before any docker leg starts, naming `docker` and the legs it stops, exit 1; `without=docker` runs the others and ends `passed WITH EXCLUSIONS`, naming the excluded legs, exit 0 (D4); a leg that fails gives `FAILED`, naming it, exit 1; an unknown name after `without=` is refused before anything runs, exit 2; nothing in the environment excludes a leg (FR-003)
- [ ] T006 In `tests/test_full_test_legs.py`: the `reference` prerequisite's three failures are told apart and each fails the legs that need it (`test-mods`, `dry-run-all`, `state-query-strict`) unless `without=reference`: no configuration at `config_root`; a configuration that does not load (`just preflight` exit 1); a session absent or expired (`just preflight` exit 2), naming the session (research R5). Run T004 to T006: record what fails

### Implementation

- [ ] T007 In `scripts/release.py`: the leg table (name, needs, command, strict) of `data-model.md` in its run order; a `legs` subcommand that asks each prerequisite once before the first leg, runs the legs through the script's `run` callable, takes `without=<leg or prerequisite>` (repeatable), and prints one line per leg and the last line of `contracts/full-test-verdict.md` (`passed (N legs ran)`, `passed WITH EXCLUSIONS (N ran, E excluded: <names>)`, `FAILED (N ran, F failed: <names>; E excluded)`), exit 0, 0 or 1; `legs list` prints the table. The `test-mods` leg's verdict is available to the gate (US1)
- [ ] T008 In `Justfile`: `full-test-legs *WORDS` and `full-test *WORDS` wrap `release.py legs` (the 57 lines of bash go); `test-podman` (D1) runs the two Podman legs with the same verdict and exclusions, in no gate; the comments say what each does now
- [ ] T009 Checkpoint: T004 to T006 pass; `just typecheck` 0 errors; `just full-test-legs list` prints twelve legs

---

## Phase 3: User Story 1 - A release never passes a check that did not run (Priority: P1) 🎯 MVP

**Goal**: a release's gate (the lighter check or `--full`) stops before
the tag when a check it requires cannot run, accepts no exclusion, and
records the checks that ran.

**Independent Test**: quickstart step 4, the release rehearsed under the
stubbed shell with docker absent, and with the session lapsing during
the gate: refused, nothing tagged or pushed.

### Tests first

- [ ] T010 [P] [US1] In `tests/test_release_script.py`: `release patch --full` with the leg runner reporting `docker` missing (the stubbed `docker info`) stops at the gate, names the legs, tags and pushes nothing (`NEVER_UPLOADS` and no `git tag`/`git push` among the calls), and returns the checkout (SC-001 first half; US1 scenario 1)
- [ ] T011 [P] [US1] In `tests/test_release_script.py`: under `--full` the gate passes only when the leg runner reports `test-mods` ran in this gate, not when `meta-state/mod-tests.yaml` merely exists in the reference (research R8, R1 item 12)
- [ ] T012 [P] [US1] In `tests/test_release_probes.py` and `tests/test_release_script.py`: `release`, `release-take` and `probes` each refuse a word they do not know, `without=docker` among them, exit 2, nothing changed (FR-006; `NOT_A_RELEASE_WORD` and `NOT_A_PROBE_WORD` tested for the first time); under `--full`, `session-minutes-left` failing or printing nothing is a refusal naming the probe, not `SESSIONS_OK` (research R8, R1 item 11)
- [ ] T013 [P] [US1] In `tests/test_release_script.py`: the tag's message carries a `gate:` line naming the gate (the lighter check: `test`, `test-quickstart`; the full proof: `full-test`, the legs that ran, none excluded, the modification-test evidence) and, under `--full`, `fully proven: full-test` as before (FR-008, research R9; assert the names the lines carry). Run T010 to T013: record what fails

### Implementation

- [ ] T014 [US1] In `scripts/release.py`: the `--full` gate runs `full-test` through the leg runner (no exclusion is possible) and reads `test-mods`' verdict from it for the evidence check; `commit_evidence` commits only evidence this gate made
- [ ] T015 [US1] In `scripts/release.py`: the minutes probe refuses, under `--full`, an answer it cannot read, naming `session-minutes-left` (the `except ValueError` branch and a non-zero exit); `SESSIONS_OK` is said only for an answer read
- [ ] T016 [US1] In `scripts/release.py` `record_and_tag`: the tag's message lines of `contracts/release.md`; the advisory's reading of `fully proven: full-test` unchanged
- [ ] T017 [US1] Checkpoint (quickstart step 4's first half): `just test-one tests/test_release_script.py tests/test_release_probes.py -q` passes; `just typecheck` 0 errors

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - A test run says exactly what it ran (Priority: P2)

**Goal**: no skip passes in `just test`, `full-test`, `fixture-live` or
CI; an exclusion is asked for by name and said in the last line.

**Independent Test**: quickstart steps 1, 3 and 8.

### Tests first

- [ ] T018 [P] [US2] In `tests/test_ci_workflow.py`: run the `live` gate steps of `.github/workflows/ci.yml` and `.github/workflows/ci-from-scratch.yml`, and the `starters` token gate of `.github/workflows/publish.yml`, from the workflow files with their environment (as `tests/test_docs_examples.py` runs the starters' gates): a missing or an empty secret exits non-zero naming it; all present exits 0; the jobs' `if:` names this repository so a fork does not run them (FR-005; contracts/ci-gate.md). Replace the text assertion at `test_ci_workflow.py:98`. Record what fails
- [ ] T019 [P] [US2] A test (in `tests/test_full_test_legs.py` or beside the recipes' tests) that `just fixture-live` without docker fails unless `without=docker`, and that the Podman recipe without a Podman fails unless excluded; replace the text assertions of `tests/test_justfile_contract.py:99`, `tests/test_podman_machine_host.py:118,123`, `tests/test_ci_runner.py:168` and `tests/test_publish_commands_parse.py:136` that pin today's `SKIPPED` lines with tests that run the recipe or the gate

### Implementation

- [ ] T020 [US2] Move the five container files (`tests/test_posix_containers.py`, `tests/test_bake_steps_containers.py`, `tests/test_docker_bake_live.py`, `tests/test_docker_cycle_live.py`, `tests/test_docker_starter_live.py`) to `tests/containers/`, drop their `CSIS_CONTAINER_TESTS`/`CSIS_DOCKER_BAKE`/`CSIS_DOCKER_CYCLE` gates, add `containers` to pytest's `norecursedirs` in `pyproject.toml`, and have their legs run them by path under the strict session (the recipes `test-posix-accounts`, `test-bake-steps`, `test-docker-bake`, `test-docker-cycle` in `Justfile`), so an all-skipped leg fails (research R4, R1 items 5 and 6)
- [ ] T021 [US2] Replace the 22 tool guards (`just`, `tofu`, `uv`: research R1 item 7 lists their files and lines) with one shared helper that fails naming the tool and its install line; turn `tests/test_qualified_builder_words.py:138`'s `pytest.skip` into an assertion; add the strict session to the default run's pytest settings in `pyproject.toml`; `just test` reports no `skipped`
- [ ] T022 [US2] `.github/workflows/ci.yml` and `.github/workflows/ci-from-scratch.yml` `live`: the gate fails on a missing or empty `AWS_ROLE_ARN`, naming it; the job's `if:` adds this repository's name; `just test-cloud-starters` runs outside the gate; ci-from-scratch's tool placement (142-148) fails on a tool it cannot find, naming it; `.github/workflows/publish.yml` `starters`: a final tag without `STARTER_PUSH_TOKEN` fails (research R13)
- [ ] T023 [US2] `Justfile` `fixture-live`: without docker it fails unless `without=docker` (the leg runner's word), saying so in its last line
- [ ] T024 [US2] In `tests/test_mod_tests.py`, `test_without_a_daemon_results_are_skipped_not_failed`: keep the behaviour it guards (the modification tests' own `skipped` status for a target whose daemon does not answer is a result, not a test skip) and say so in its docstring; the leg that runs them under `--strict` fails on it (record how)
- [ ] T025 [US2] Checkpoint (quickstart steps 1, 3 and 8): `just test-one tests/test_full_test_legs.py tests/test_ci_workflow.py -q` passes; `just test` with no `skipped` in its pytest line

**Checkpoint**: Story 2 holds.

---

## Phase 5: User Story 3 - A missing CI run is reported in minutes (Priority: P3)

**Goal**: the watcher settles a run that never started five minutes after
a sibling started and prints the command that starts it; a run started by
hand counts.

**Independent Test**: quickstart step 6.

- [ ] T026 [P] [US3] In `tests/test_release_watch.py` (its stubbed clock and `gh`): with every expected run of a commit present but the tag's CI, the watcher reports that one `NEVER STARTED` within five minutes of the first sibling starting, printing `gh workflow run ci.yml --ref v<version>`; for Publish, `gh workflow run publish.yml --ref v<version>`; with all present it gives one verdict each as today (US3 scenarios 1 and 2; SC-004). Record that it fails
- [ ] T027 [P] [US3] In `tests/test_release_watch.py`: a dispatched run on the same commit and ref is judged when it is the newest, also after a failed push run (FR-011); a look `gh` does not answer is still no news (scenario 3, kept)
- [ ] T028 [US3] In `scripts/release-watch`: the settling rule and the remedy line (`NEVER` gains the command); the newest run for the commit and ref, push or dispatch, judged; the docstring's "sixty minutes" for a run that never started corrected
- [ ] T029 [US3] In `.github/workflows/publish.yml`: `workflow_dispatch`, each job's `if:` requiring a `refs/tags/v*` ref, so a Publish run that never started is started by `gh workflow run publish.yml --ref v<version>` (research R11); a test beside T018's reads the trigger and the guard by running the condition, not the text
- [ ] T030 [US3] Checkpoint (quickstart step 6): `just test-one tests/test_release_watch.py -q` passes

---

## Phase 6: User Story 4 - Nothing irreversible happens on stale information (Priority: P4)

**Goal**: after the gate and before the bump, the release asks again
what can change in an hour.

**Independent Test**: quickstart step 4's second half.

- [ ] T031 [P] [US4] In `tests/test_release_script.py`: a commit pushed to the scratch origin by the stubbed gate stops the release after the gate and before the bump, saying the remote moved, the checkout returned, nothing tagged (US4 scenario 1; SC-005); with `--full`, the stubbed preflight answering 2 on its second ask stops it the same way, naming the session (scenario 2; SC-001 second half); `release-take` asks the reference's preflight before the bump in the light form too. Record what fails
- [ ] T032 [US4] In `scripts/release.py` `before_bump`: after the gate, `fetched_or_refuse` again; with `--full`, `just preflight` and the minutes again; for `release-take`, the reference's preflight; a refusal there runs `go_back` (FR-009)
- [ ] T033 [US4] Checkpoint: `just test-one tests/test_release_script.py -q` passes

---

## Phase 7: User Story 5 - Publishing can be finished after a partial failure (Priority: P5)

**Goal**: one command finishes a release after its tag; a second
publication of the starters finishes a partial one.

**Independent Test**: quickstart steps 5 and 7.

- [ ] T034 [P] [US5] In `tests/test_release_script.py`: a release whose push of `develop` is refused (a pre-receive hook on the scratch origin) prints `ENDING_FAILED` naming `just release-finish <version>` and saying the tag is up; `release.py finish <version>` then completes the remaining steps, skipping those done, and running it again changes nothing; it refuses a version with no local tag (FR-013; contracts/release.md)
- [ ] T035 [P] [US5] Create `tests/test_starter_publish.py` (SPDX header): `just publish-starters` with `STARTER_REMOTE_BASE` at scratch bare remotes, two of which already hold `v<version>` on this release's tree and one on another tree: the two are reported `done`, the third refused by name with nothing pushed; with none on another tree the rest are published; a second run reports all `done` (FR-012; SC-006). Record what fails
- [ ] T036 [US5] In `scripts/release.py`: `finish <version>` (push `main` and the tag by name, move and push `develop`, sync; each step skipped when done); `ENDING_FAILED` names `just release-finish <version>` and says whether the tag is up; a failure between the bump and the tag names the commands that return the checkout and runs none; in `Justfile`, `release-finish version` wraps it
- [ ] T037 [US5] In `Justfile` `publish-starters`: a repository already holding `v<version>` on this release's tree is `done`; on another tree, refused by name before any push; the remote's base from `STARTER_REMOTE_BASE` (default `https://github.com/`); in `scripts/release-watch`, the template check reads the same base
- [ ] T038 [US5] Checkpoint (quickstart steps 5 and 7): `just test-one tests/test_release_script.py tests/test_starter_publish.py -q` passes

---

## Phase 8: Polish & Cross-Cutting Concerns

- [ ] T039 [P] Correct the statements research R16 lists: `README.md`'s lifecycle rows; `docs/OPERATIONS.md` (the `full-test` leg list replaced by a link to `just full-test-legs list`; a leg's prerequisite absent; `fixture-live`; "Nothing is left to finish by hand" and the release walk's finish; the CI gates; and the row saying `state query --strict` exits 1 on `unavailable`, which it does not, found in spec 008's T063); `docs/DAILY_DRIVER.md`'s troubleshooting rows and release-walk steps; `docs/CI_RUNNER.md` where it speaks of a job with no secret; the Justfile's comments; `.github/workflows/ci.yml`'s header; the docstrings of `scripts/release.py`, `scripts/release-watch` and `scripts/podman-machine-host`
- [ ] T040 [P] Add to `docs/INCIDENTS.md` a line under each incident this feature cures (the tag run found after an hour; `full-test: passed` above `SKIPPED`), keeping what each says; a dated note in `specs/001-standalone-docker-provider/research.md` R17 that this feature took the legs
- [ ] T041 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for statements that a leg skips and passes, that a gate is green with no secret, or that a missing run is reported at the timeout, and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says so (the starters' own files excepted, D3)
- [ ] T042 Measure the budget again by research R17's method and write an "Actual" column in `specs/003-currently-accurate-release-gates/plan.md`, with a reason for any figure outside its range (SC-007: the release tooling and its tests no larger)
- [ ] T043 Walk quickstart steps 1 to 8 and record each result; step 3 is `just test` to a log, with no `skipped`
- [ ] T044 Run `/speckit-converge 003`; complete any task it appends, and record what it found
- [ ] T045 Bring the specification's own files up to date: the status line of `specs/003-currently-accurate-release-gates/spec.md` and the row for 003 in `specs/README.md`, with the date
- [ ] T046 **RELEASE** (the operator's; decision D6, taken 2026-11-30): the next release after the merge, on TestPyPI, with `--full` (quickstart step 9: `just release-take patch --full`, then `just release-watch <version>`); record its version, its tag's `gate:` line, every run, and whether any step was done by hand that the walk did not plan for (SC-008)

---

## Dependencies & Execution Order

- **Phase 1** first; T003 shows today's behaviour.
- **Phase 2** (the leg runner) blocks US1 and US2.
- **US1** (Phase 3) needs Phase 2; **US2** (Phase 4) needs Phase 2;
  **US3** (Phase 5), **US4** (Phase 6) and **US5** (Phase 7) are
  independent of each other and of US2. US1, US4 and US5 all edit
  `scripts/release.py`: run them in order.
- **Phase 8**: T039 to T041 after the stories; T042 and T043 after all
  of them; T044 after T043; T046 needs the merge.

## Parallel Opportunities

- T010, T011, T012, T013 (tests in two files, written before the code).
- T018 and T019; T026 and T027; T034 and T035.
- T039 and T040.
- US3 (the watcher, `publish.yml`) beside US1 or US2.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the leg runner and the release's gate that
  cannot pass a check that did not run.
- Then US2 (no skip anywhere), US3 (the watcher), US4 (the re-asks),
  US5 (the finish and the starters), the documents, the proof,
  convergence, and the release of D6, which is the operator's.
