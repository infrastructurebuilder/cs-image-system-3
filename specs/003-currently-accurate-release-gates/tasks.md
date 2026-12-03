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
| T001 | 2026-12-01: on `feature/003-currently-accurate-release-gates` at `49ef5d7a` (from `develop` at `5c1dc6ef`), clean; the reflog shows only this session's moves; two peer sessions idle |
| T002 | 2026-12-01, before any change: `just init` exit 0; `just test` exit 0: lint clean, REUSE clean, pyright 0 errors; pytest 2,630 passed, 23 skipped (20 min); isolated runs core 405, the kit alone 2, terraform roots high 8, collectors high 42, roots low 8, docker high 66, docker high outside the workspace 66, docker low 41, each `0 skipped`. Budget's "Today" column re-measured in `plan.md` (the eighteen release-tooling test files now named) |
| T003 | 2026-12-01: today's `full-test-legs` bash (Justfile 180-234) run in a scratch copy under a `docker` that answers 1, stub `just`/`uv`, and no `cfg/_config.yml`: both `SKIPPED` lines, then `full-test: passed`, exit 0. R1's fifteen items stand at the lines research names (release.py 795-803 and 835-842; Justfile 214, 217, 231, 511, 536, 740; ci.yml 231; ci-from-scratch.yml 90; publish.yml 198) |
| T004-T009 | 2026-12-01: `tests/test_full_test_legs.py` written first, 19 failed (no `legs`); then `scripts/release.py` `LEGS` (twelve), `PODMAN_LEGS` (two, each with its own prerequisite, `podman-service` and `podman-desktop`), `Verdict`, `legs` (`list`, `without=`, `--bar`, `--podman`); the Justfile's `full-test` is one call, `release.py legs --bar` (the words checked, then `just test`, then the legs), `full-test-legs` and `test-podman` wrap it, the 57 lines of bash gone. A review found `check` passing with nothing run (removed) and `test-podman` passing over two skips (prerequisites added); preflight's exit 2 is a session only when preflight named one. Four tests that read the old bash's plan lost those reads (`test_ci_workflow.py`, `test_dev_pin_install.py`, `test_ci_runner.py`, `test_podman_machine_host.py`); the behaviour is held by the leg runner's tests. `just full-test-legs list`: twelve legs |
| T010-T017 | 2026-12-01: written first and failing under the old gate; the `--full` gate runs the legs in-process with `test-mods --strict --force` (a review found a cached pass could count as this gate's evidence), its evidence is what this gate wrote; the minutes probe refuses an answer it cannot read, naming `session-minutes-left`; `--bar`/`--podman` refused by `release`, `release-take` and `probes` by name; the tag's `gate:` line. Checkpoint 116 passed |
| T026-T030 | 2026-12-01: the watcher settles a missing run five minutes after another of the release's runs **in the same repository** started (a review showed "the same commit" misses 0.1.10, whose tag commit carries only the tag's runs; contracts, data model and R11 corrected to match), said once, with its `gh workflow run` line (`-f mode=record` for the configuration's `main`); the newest run, pushed or dispatched, judged; `publish.yml` takes a dispatch, each job guarded to `refs/tags/v*`, the guard run by a test. 42 passed |
| T031-T033 | 2026-12-01: after the gate, origin fetched again; with `--full` or for `release-take` the reference's preflight again; with `--full` the minutes again; a refusal returns the checkout; the dry form's plan names those steps. 102 passed |
| T034-T038 | 2026-12-01: `release.py finish <version>` (`just release-finish`), each step skipped when done, refuses a version with no local tag or any flag; `ENDING_FAILED` names it and says whether the tag is up, or that origin could not be asked; a failed restore after the tag names its steps left, then `release-finish`. `publish-starters`: `done` for a repository holding the tag on this tree with `main` at or past it, `main` moved forward when behind, refused by name before any push on another tree, atomic push, `STARTER_REMOTE_BASE`; `tests/test_starter_publish.py` (4) runs the recipe against scratch bare remotes. The lead's run of every touched file: 267 passed, 1 failed (`test_justfile_contract.py`'s `["just", "full-test"]` needle, stale since the gate runs the legs in-process; removed, 32 passed); `just lint` clean; `just typecheck` 0 errors |
| T018-T025 | 2026-12-01: written first (7 failed under the old gates). `ci.yml` and `ci-from-scratch.yml` `live`: a missing or empty `AWS_ROLE_ARN` fails naming it, no `SKIPPED` branch, the job's `if:` names this repository and leaves out pull requests, `test-cloud-starters` runs before the gate; ci-from-scratch's tool placement fails naming a tool it cannot find; `publish.yml` `starters` fails without `STARTER_PUSH_TOKEN`; the tests run the steps from the files (`continue-on-error` refused too). The five container files moved to `tests/containers/` (`git mv`), their variables gone, run by their legs; the strict session in the default run's `addopts`, counting a skip at collection too (`strict.py`, the system package: a source change the plan did not expect); the 22 tool guards fail through `tool()`, naming the tool and its install line; `test_qualified_builder_words.py`'s skip an assertion; `fixture-live` and the Podman recipes fail without their prerequisite unless `without=`; `test-docker-live` under the strict session (`tests/test_docker_live_strict.py`). Both secrets are configured here (`gh secret list`), so the stricter gates do not turn CI red. Checkpoint: `just test` exit 0, lint and REUSE clean, pyright 0 errors 0 warnings, **2,712 passed, none skipped**; every isolated run `0 skipped` (core 408, the kit alone 2, terraform 8/42/8, docker 66/66/41) |
| T039-T041 | 2026-12-01: R16's statements corrected (README, OPERATIONS incl. `publish-starters`, DAILY_DRIVER, CI_RUNNER, the Justfile's comments, `ci.yml`'s header, the docstrings), plus `packages/docker-plugin/README.md` and a refusal in `release.py` a review found; `docs/INCIDENTS.md` lines under the two incidents; the dated note in spec 001's R17. Documentation tests and `just lint` pass. The search (wraps undone) finds no statement outside `specs/`, `ATTIC/`, `docs/history/` that a leg skips and passes, a gate is green with no secret, or a missing run waits for the timeout, apart from the starters' own gates (D3) and dated history. The lead fixed one more docstring (`tests/test_preflight_refresh.py`) |
| T042 | 2026-12-01: measured as T002 did: source 51,428 (+20), test lines 48,096 (+1,101), tests 2,735 (+82), release tooling 5,072 (+290), its tests 6,231 lines (+1,117), 395 tests (+79); written as `plan.md`'s Actual column. SC-007 as written (no larger) was not met; the operator amended it ("amend SC-007"): growth only by the behaviours added, each named in Complexity Tracking, which now names them |
| T043 | 2026-12-01, quickstart walked: step 1 31 passed; step 2 twelve legs, needs and strictness each, no Podman leg; step 3 is T025's `just test` (no `skipped`); step 4 124 passed; step 5 5 passed; step 6 42 passed; step 7 4 passed; step 8 14 passed |
| T044 | 2026-12-01, first converge run: three independent read-only assessors (the release; the leg runner, test runs and CI with research R1's fifteen items; the watcher, documents and budget), each finding put to a refuter: 20 found, 13 held, 7 refuted; folded into T047-T056 (Phase 9), tasks.md's checksum unchanged before the append |
| T047-T056 | 2026-12-01: T047 the finish refusal is `NOT_TAGGED`, the advisory's `NO_TAG` its own again (test written first, failed on the unfilled `{version}`); T049 `probes()` asks `missing()`, the reference's three causes reach its refusals told apart; T048, T050-T053 the docker and local-state plugins' READMEs, the Justfile's comments, OPERATIONS (what `just test` needs on your local machine; the leg outline cut; its section now "The acceptance tests: `just test`", the GLOSSARY link moved), and the system package's README on `test-mods` (a review found it stale since spec 001); T054 the Budget's Actual re-measured (release tooling 5,074, +292; its tests 6,273 lines, +1,159, 395 cases, +79) and Complexity Tracking per behaviour; T055 the test-kit change named in the plan and R17, `tool()` in `strict.py`'s docstring; T056 the dated line that `release-finish` is back. Targeted runs: 124 and 128 passed; lint and typecheck clean |
| T045 | 2026-12-01: after the convergence tasks, `just test` exit 0: lint, REUSE, pyright 0 errors 0 warnings; 2,712 passed, none skipped (23 min 28 s); every isolated run `0 skipped`. `spec.md`'s status line and 003's row in `specs/README.md` (❌, the run appended tasks; last check 2026-12-01; 56 tasks) brought up to date |
| T046 | 2026-12-02: 0.1.15.dev1 (`410aab5b`, tag `v0.1.15.dev1`), cut 2026-12-02 with `just release-take patch --full`: the tag's `gate:` line "the full proof: just test, full-test (12 legs ran, none excluded ...)" and "fully proven: full-test"; `test-mods` re-ran every modification, 5 tested, 0 skipped, 0 failed, the Debian 11 one among them; the reference took it (evidence `243f665`, `Take 0.1.15.dev1` `2ecc4ad`), `config-drift` current; `just release-watch 0.1.15.dev1`: every run passed (the tag's CI and Publish, main's CI, develop's CI and CI from scratch, the reference's CI). **By hand, unplanned**: the take's install failed twice and passed on the third try, and the tag's and main's CI each failed one job (the isolated run installing from TestPyPI, 25 s after Publish ended) and passed on a rerun of the failed job: TestPyPI listed the umbrella before every package it pins was visible. **SC-008 is not met**: two steps were done by hand that the walk did not plan for; the race is TestPyPI's page lag after Publish, left for a specification of its own |
| T046 (later) | 2026-12-02: SC-008 met at the next release, 0.1.16.dev1 (`93788fac`, tag `v0.1.16.dev1`), cut 2026-12-02 with `just release-take patch --full`: the full proof passed (12 legs ran, none excluded); after the tag the release-take's wait asked `index-knows --installable 'cs-image-system[all]==0.1.16.dev1'` and answered no four times (the umbrella, then `cs-image-system-ansible-plugin==0.1.16.dev1` not yet visible, cache nodes answering differently), then yes twice in a row; the take succeeded at its first try (`take: 0.1.16.dev1 is taken and recorded`); `just release-watch 0.1.16.dev1`: every run passed at its first attempt (the tag's CI and Publish, main's CI, develop's CI and CI from scratch, the reference's CI), "testpypi can install cs-image-system[all]==0.1.16.dev1"; the reference's `config-drift` current. **No step done by hand.** (A first attempt that afternoon stopped at its first probe, the reference's AWS session expired, nothing changed; the session refreshed itself and the second attempt ran.) |
| T057 | 2026-12-03: `SessionInfo.line()` (engine `commands/preflight.py`) names the plugin's renew command when a session is absent, its read expiry has passed (renewing or not), or it is too short for the expected run (a review found the last two cases the first fix missed), so the release's refusal and `state --strict`'s "the session line names the command" hold; `tests/test_preflight_renew_line.py` and a rehearsed release refused naming `aws-main` and `aws sso login --profile noaa`. `just test` exit 0 on the branch `feature/converge-2026-12-03`: pyright 0 errors 0 warnings; 2,809 passed, none skipped; every isolated run `0 skipped` (core 439) |
| T058 | 2026-12-03: `plan.md` (Constitution Check VI, the Structure Decision, a dated note under Budget) and `research.md` R17 name T057's engine change, `SessionInfo.line()` in `packages/engine/src/cs_image_system/engine/commands/preflight.py` (+25 −3) and the `preflight` command's help text in `packages/system/src/cs_image_system/system/cli.py` (+2 −2), and its tests (112 lines, 9 tests), for US1/AC2 and FR-007 |
| T059 | 2026-12-03: `spec.md`'s Status line says 59 of 59 tasks and three converge runs, every task they appended done, matching row 003 of `specs/README.md` |

---

## Phase 1: Setup

- [X] T001 Confirm the checkout is on `feature/003-currently-accurate-release-gates` with no change but this specification's files; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [X] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check, the tests passed and skipped (23 today) and each isolated run's line. Re-take the plan's measures (research R17's method: source, test lines and tests; the release tooling's files; the release tooling's tests) and write them as the Budget's "Today" column in `specs/003-currently-accurate-release-gates/plan.md`
- [X] T003 Reproduce research R1 read-only, by reading and by the stubbed shell where it can (never a real release): `full-test-legs` with `docker info` answering 1 and no `cfg/_config.yml` prints its `SKIPPED` lines and `full-test: passed`, exit 0 (a scratch copy of the recipe's bash under a stubbed `docker` and `just`); record the fifteen items' lines as they stand

---

## Phase 2: Foundational (the leg table and its verdict)

**Purpose**: the legs as one table in `scripts/release.py`, run with
exclusions by name and a three-count verdict (research R2, R3, R5;
contracts/full-test-verdict.md). The release's gate (US1) and the test
run's honesty (US2) both stand on it.

### Tests first (each fails before T007)

- [X] T004 Create `tests/test_full_test_legs.py` (the SPDX header its neighbours carry): through the release family's stubbed shell (`tests/test_release_script.py`'s `FakeShell` pattern), `release.py legs` with every prerequisite answering runs the twelve legs of `data-model.md`'s table in order and ends `passed (12 legs ran)`, exit 0; `legs list` prints the table (names and needs, no Podman leg). Run it: record that it fails
- [X] T005 In `tests/test_full_test_legs.py`: `docker info` failing and no exclusion fails the run before any docker leg starts, naming `docker` and the legs it stops, exit 1; `without=docker` runs the others and ends `passed WITH EXCLUSIONS`, naming the excluded legs, exit 0 (D4); a leg that fails gives `FAILED`, naming it, exit 1; an unknown name after `without=` is refused before anything runs, exit 2; nothing in the environment excludes a leg (FR-003)
- [X] T006 In `tests/test_full_test_legs.py`: the `reference` prerequisite's three failures are told apart and each fails the legs that need it (`test-mods`, `dry-run-all`, `state-query-strict`) unless `without=reference`: no configuration at `config_root`; a configuration that does not load (`just preflight` exit 1); a session absent or expired (`just preflight` exit 2), naming the session (research R5). Run T004 to T006: record what fails

### Implementation

- [X] T007 In `scripts/release.py`: the leg table (name, needs, command, strict) of `data-model.md` in its run order; a `legs` subcommand that asks each prerequisite once before the first leg, runs the legs through the script's `run` callable, takes `without=<leg or prerequisite>` (repeatable), and prints one line per leg and the last line of `contracts/full-test-verdict.md` (`passed (N legs ran)`, `passed WITH EXCLUSIONS (N ran, E excluded: <names>)`, `FAILED (N ran, F failed: <names>; E excluded)`), exit 0, 0 or 1; `legs list` prints the table. The `test-mods` leg's verdict is available to the gate (US1)
- [X] T008 In `Justfile`: `full-test-legs *WORDS` and `full-test *WORDS` wrap `release.py legs` (the 57 lines of bash go); `test-podman` (D1) runs the two Podman legs with the same verdict and exclusions, in no gate; the comments say what each does now
- [X] T009 Checkpoint: T004 to T006 pass; `just typecheck` 0 errors; `just full-test-legs list` prints twelve legs

---

## Phase 3: User Story 1 - A release never passes a check that did not run (Priority: P1) 🎯 MVP

**Goal**: a release's gate (the lighter check or `--full`) stops before
the tag when a check it requires cannot run, accepts no exclusion, and
records the checks that ran.

**Independent Test**: quickstart step 4, the release rehearsed under the
stubbed shell with docker absent, and with the session lapsing during
the gate: refused, nothing tagged or pushed.

### Tests first

- [X] T010 [P] [US1] In `tests/test_release_script.py`: `release patch --full` with the leg runner reporting `docker` missing (the stubbed `docker info`) stops at the gate, names the legs, tags and pushes nothing (`NEVER_UPLOADS` and no `git tag`/`git push` among the calls), and returns the checkout (SC-001 first half; US1 scenario 1)
- [X] T011 [P] [US1] In `tests/test_release_script.py`: under `--full` the gate passes only when the leg runner reports `test-mods` ran in this gate, not when `meta-state/mod-tests.yaml` merely exists in the reference (research R8, R1 item 12)
- [X] T012 [P] [US1] In `tests/test_release_probes.py` and `tests/test_release_script.py`: `release`, `release-take` and `probes` each refuse a word they do not know, `without=docker` among them, exit 2, nothing changed (FR-006; `NOT_A_RELEASE_WORD` and `NOT_A_PROBE_WORD` tested for the first time); under `--full`, `session-minutes-left` failing or printing nothing is a refusal naming the probe, not `SESSIONS_OK` (research R8, R1 item 11)
- [X] T013 [P] [US1] In `tests/test_release_script.py`: the tag's message carries a `gate:` line naming the gate (the lighter check: `test`, `test-quickstart`; the full proof: `full-test`, the legs that ran, none excluded, the modification-test evidence) and, under `--full`, `fully proven: full-test` as before (FR-008, research R9; assert the names the lines carry). Run T010 to T013: record what fails

### Implementation

- [X] T014 [US1] In `scripts/release.py`: the `--full` gate runs `full-test` through the leg runner (no exclusion is possible) and reads `test-mods`' verdict from it for the evidence check; `commit_evidence` commits only evidence this gate made
- [X] T015 [US1] In `scripts/release.py`: the minutes probe refuses, under `--full`, an answer it cannot read, naming `session-minutes-left` (the `except ValueError` branch and a non-zero exit); `SESSIONS_OK` is said only for an answer read
- [X] T016 [US1] In `scripts/release.py` `record_and_tag`: the tag's message lines of `contracts/release.md`; the advisory's reading of `fully proven: full-test` unchanged
- [X] T017 [US1] Checkpoint (quickstart step 4's first half): `just test-one tests/test_release_script.py tests/test_release_probes.py -q` passes; `just typecheck` 0 errors

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - A test run says exactly what it ran (Priority: P2)

**Goal**: no skip passes in `just test`, `full-test`, `fixture-live` or
CI; an exclusion is asked for by name and said in the last line.

**Independent Test**: quickstart steps 1, 3 and 8.

### Tests first

- [X] T018 [P] [US2] In `tests/test_ci_workflow.py`: run the `live` gate steps of `.github/workflows/ci.yml` and `.github/workflows/ci-from-scratch.yml`, and the `starters` token gate of `.github/workflows/publish.yml`, from the workflow files with their environment (as `tests/test_docs_examples.py` runs the starters' gates): a missing or an empty secret exits non-zero naming it; all present exits 0; the jobs' `if:` names this repository so a fork does not run them (FR-005; contracts/ci-gate.md). Replace the text assertion at `test_ci_workflow.py:98`. Record what fails
- [X] T019 [P] [US2] A test (in `tests/test_full_test_legs.py` or beside the recipes' tests) that `just fixture-live` without docker fails unless `without=docker`, and that the Podman recipe without a Podman fails unless excluded; replace the text assertions of `tests/test_justfile_contract.py:99`, `tests/test_podman_machine_host.py:118,123`, `tests/test_ci_runner.py:168` and `tests/test_publish_commands_parse.py:136` that pin today's `SKIPPED` lines with tests that run the recipe or the gate

### Implementation

- [X] T020 [US2] Move the five container files (`tests/test_posix_containers.py`, `tests/test_bake_steps_containers.py`, `tests/test_docker_bake_live.py`, `tests/test_docker_cycle_live.py`, `tests/test_docker_starter_live.py`) to `tests/containers/`, drop their `CSIS_CONTAINER_TESTS`/`CSIS_DOCKER_BAKE`/`CSIS_DOCKER_CYCLE` gates, add `containers` to pytest's `norecursedirs` in `pyproject.toml`, and have their legs run them by path under the strict session (the recipes `test-posix-accounts`, `test-bake-steps`, `test-docker-bake`, `test-docker-cycle` in `Justfile`), so an all-skipped leg fails (research R4, R1 items 5 and 6)
- [X] T021 [US2] Replace the 22 tool guards (`just`, `tofu`, `uv`: research R1 item 7 lists their files and lines) with one shared helper that fails naming the tool and its install line; turn `tests/test_qualified_builder_words.py:138`'s `pytest.skip` into an assertion; add the strict session to the default run's pytest settings in `pyproject.toml`; `just test` reports no `skipped`
- [X] T022 [US2] `.github/workflows/ci.yml` and `.github/workflows/ci-from-scratch.yml` `live`: the gate fails on a missing or empty `AWS_ROLE_ARN`, naming it; the job's `if:` adds this repository's name; `just test-cloud-starters` runs outside the gate; ci-from-scratch's tool placement (142-148) fails on a tool it cannot find, naming it; `.github/workflows/publish.yml` `starters`: a final tag without `STARTER_PUSH_TOKEN` fails (research R13)
- [X] T023 [US2] `Justfile` `fixture-live`: without docker it fails unless `without=docker` (the leg runner's word), saying so in its last line
- [X] T024 [US2] In `tests/test_mod_tests.py`, `test_without_a_daemon_results_are_skipped_not_failed`: keep the behaviour it guards (the modification tests' own `skipped` status for a target whose daemon does not answer is a result, not a test skip) and say so in its docstring; the leg that runs them under `--strict` fails on it (record how)
- [X] T025 [US2] Checkpoint (quickstart steps 1, 3 and 8): `just test-one tests/test_full_test_legs.py tests/test_ci_workflow.py -q` passes; `just test` with no `skipped` in its pytest line

**Checkpoint**: Story 2 holds.

---

## Phase 5: User Story 3 - A missing CI run is reported in minutes (Priority: P3)

**Goal**: the watcher settles a run that never started five minutes after
a sibling started and prints the command that starts it; a run started by
hand counts.

**Independent Test**: quickstart step 6.

- [X] T026 [P] [US3] In `tests/test_release_watch.py` (its stubbed clock and `gh`): with every expected run of a commit present but the tag's CI, the watcher reports that one `NEVER STARTED` within five minutes of the first sibling starting, printing `gh workflow run ci.yml --ref v<version>`; for Publish, `gh workflow run publish.yml --ref v<version>`; with all present it gives one verdict each as today (US3 scenarios 1 and 2; SC-004). Record that it fails
- [X] T027 [P] [US3] In `tests/test_release_watch.py`: a dispatched run on the same commit and ref is judged when it is the newest, also after a failed push run (FR-011); a look `gh` does not answer is still no news (scenario 3, kept)
- [X] T028 [US3] In `scripts/release-watch`: the settling rule and the remedy line (`NEVER` gains the command); the newest run for the commit and ref, push or dispatch, judged; the docstring's "sixty minutes" for a run that never started corrected
- [X] T029 [US3] In `.github/workflows/publish.yml`: `workflow_dispatch`, each job's `if:` requiring a `refs/tags/v*` ref, so a Publish run that never started is started by `gh workflow run publish.yml --ref v<version>` (research R11); a test beside T018's reads the trigger and the guard by running the condition, not the text
- [X] T030 [US3] Checkpoint (quickstart step 6): `just test-one tests/test_release_watch.py -q` passes

---

## Phase 6: User Story 4 - Nothing irreversible happens on stale information (Priority: P4)

**Goal**: after the gate and before the bump, the release asks again
what can change in an hour.

**Independent Test**: quickstart step 4's second half.

- [X] T031 [P] [US4] In `tests/test_release_script.py`: a commit pushed to the scratch origin by the stubbed gate stops the release after the gate and before the bump, saying the remote moved, the checkout returned, nothing tagged (US4 scenario 1; SC-005); with `--full`, the stubbed preflight answering 2 on its second ask stops it the same way, naming the session (scenario 2; SC-001 second half); `release-take` asks the reference's preflight before the bump in the light form too. Record what fails
- [X] T032 [US4] In `scripts/release.py` `before_bump`: after the gate, `fetched_or_refuse` again; with `--full`, `just preflight` and the minutes again; for `release-take`, the reference's preflight; a refusal there runs `go_back` (FR-009)
- [X] T033 [US4] Checkpoint: `just test-one tests/test_release_script.py -q` passes

---

## Phase 7: User Story 5 - Publishing can be finished after a partial failure (Priority: P5)

**Goal**: one command finishes a release after its tag; a second
publication of the starters finishes a partial one.

**Independent Test**: quickstart steps 5 and 7.

- [X] T034 [P] [US5] In `tests/test_release_script.py`: a release whose push of `develop` is refused (a pre-receive hook on the scratch origin) prints `ENDING_FAILED` naming `just release-finish <version>` and saying the tag is up; `release.py finish <version>` then completes the remaining steps, skipping those done, and running it again changes nothing; it refuses a version with no local tag (FR-013; contracts/release.md)
- [X] T035 [P] [US5] Create `tests/test_starter_publish.py` (SPDX header): `just publish-starters` with `STARTER_REMOTE_BASE` at scratch bare remotes, two of which already hold `v<version>` on this release's tree and one on another tree: the two are reported `done`, the third refused by name with nothing pushed; with none on another tree the rest are published; a second run reports all `done` (FR-012; SC-006). Record what fails
- [X] T036 [US5] In `scripts/release.py`: `finish <version>` (push `main` and the tag by name, move and push `develop`, sync; each step skipped when done); `ENDING_FAILED` names `just release-finish <version>` and says whether the tag is up; a failure between the bump and the tag names the commands that return the checkout and runs none; in `Justfile`, `release-finish version` wraps it
- [X] T037 [US5] In `Justfile` `publish-starters`: a repository already holding `v<version>` on this release's tree is `done`; on another tree, refused by name before any push; the remote's base from `STARTER_REMOTE_BASE` (default `https://github.com/`); in `scripts/release-watch`, the template check reads the same base
- [X] T038 [US5] Checkpoint (quickstart steps 5 and 7): `just test-one tests/test_release_script.py tests/test_starter_publish.py -q` passes

---

## Phase 8: Polish & Cross-Cutting Concerns

- [X] T039 [P] Correct the statements research R16 lists: `README.md`'s lifecycle rows; `docs/OPERATIONS.md` (the `full-test` leg list replaced by a link to `just full-test-legs list`; a leg's prerequisite absent; `fixture-live`; "Nothing is left to finish by hand" and the release walk's finish; the CI gates; and the row saying `state query --strict` exits 1 on `unavailable`, which it does not, found in spec 008's T063); `docs/DAILY_DRIVER.md`'s troubleshooting rows and release-walk steps; `docs/CI_RUNNER.md` where it speaks of a job with no secret; the Justfile's comments; `.github/workflows/ci.yml`'s header; the docstrings of `scripts/release.py`, `scripts/release-watch` and `scripts/podman-machine-host`
- [X] T040 [P] Add to `docs/INCIDENTS.md` a line under each incident this feature cures (the tag run found after an hour; `full-test: passed` above `SKIPPED`), keeping what each says; a dated note in `specs/001-standalone-docker-provider/research.md` R17 that this feature took the legs
- [X] T041 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for statements that a leg skips and passes, that a gate is green with no secret, or that a missing run is reported at the timeout, and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says so (the starters' own files excepted, D3)
- [X] T042 Measure the budget again by research R17's method and write an "Actual" column in `specs/003-currently-accurate-release-gates/plan.md`, with a reason for any figure outside its range (SC-007: the release tooling and its tests no larger)
- [X] T043 Walk quickstart steps 1 to 8 and record each result; step 3 is `just test` to a log, with no `skipped`
- [X] T044 Run `/speckit-converge 003`; complete any task it appends, and record what it found
- [X] T045 Bring the specification's own files up to date: the status line of `specs/003-currently-accurate-release-gates/spec.md` and the row for 003 in `specs/README.md`, with the date
- [X] T046 **RELEASE** (the operator's; decision D6, taken 2026-11-30): the next release after the merge, on TestPyPI, with `--full` (quickstart step 9: `just release-take patch --full`, then `just release-watch <version>`); record its version, its tag's `gate:` line, every run, and whether any step was done by hand that the walk did not plan for (SC-008)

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

---

## Phase 9: Convergence

- [X] T047 Give release-finish's refusal its own constant (the second `NO_TAG` at `scripts/release.py` ~267 replaces the advisory's at ~187, so a release with no release tag prints the finish refusal, `{version}` unformatted, as its advisory reason); make the advisory's test assert something the finish refusal does not carry per FR-013, Constitution X (contradicts)
- [X] T048 Correct `packages/docker-plugin/README.md` (~695-698): `test-docker-bake` without docker now fails (the strict session counts its skip) and `just full-test without=docker` excludes it, not "skips loudly" per FR-017, Constitution X (contradicts)
- [X] T049 Have `probes()` in `scripts/release.py` ask `self.missing("docker")` and `self.missing("reference")` instead of its own copies of the two checks, so the reference's causes are told apart in one place (R5) per SC-007 as amended ("nothing that repeats what already exists") (partial)
- [X] T050 Correct the Justfile's comments: `_release-probes` (~167, the minutes probe is refused also when its answer cannot be read) and `release` (~91, the order after the gate: origin fetched again, the reference's preflight with `--full` or for `release-take`, the minutes with `--full`, then TestPyPI) per FR-017, R16 (contradicts)
- [X] T051 Correct `packages/local-state-plugin/README.md` (~372-375, "skipped when `tofu` is not on the PATH": it now fails naming `tofu` and its install line), and search the other package READMEs and documents for the same "skipped when <tool>" wording T021 made false per FR-017, T021 (contradicts)
- [X] T052 Name `just`, `uv`, OpenTofu and `git` as prerequisites of `just test` on your local machine (docs/OPERATIONS.md's section on the acceptance tests, or README's `init`/`test` rows), pointing at the install lines `tests/harness.py`'s `TOOLS` carries per research R4 (partial)
- [X] T053 In `docs/OPERATIONS.md` (~1992-2010), cut the outline that lists every leg after saying the page does not repeat the table, leaving the link to `just full-test-legs list` per Constitution VIII (contradicts)
- [X] T054 In `plan.md`, bring the Budget and Complexity Tracking to the amended SC-007: each behaviour's lines (and cases for the tests) adding up to +290 and +1,117/+79, the starters' resumption and the new recipes included; the third row ("held at no growth") and the Budget's "planned: SC-007 holds the lines" reason corrected; "One cost is recorded" corrected per SC-007 (amended), Constitution VII (partial)
- [X] T055 In `plan.md` (Constitution Check VI, Structure Decision) and `research.md` R17, name the change to the system package's test kit (`strict.py`: a skip at collection counted; `tool()`), and record `tool()` where the test kit's surface is described per Constitution VI, X (contradicts)
- [X] T056 Add a dated line to `spec.md`'s note under User Story 5 that `release-finish` is back, as a subcommand of `scripts/release.py` that finishes the pushes after a tag (R10) per FR-013, Constitution X (contradicts)

---

## Phase 10: Convergence

- [X] T057 Make a lapsed or absent session's preflight line name the command that renews it (`SessionInfo.line()` in `packages/engine/src/cs_image_system/engine/commands/preflight.py` appends the plugin's `renew` when the session is EXPIRED or absent and one is set), so the release's refusal, which relays the `session:` lines, names the session and how to renew it; a test that the release's refusal for a session lapsing during the gate carries the renewal command, and that the minutes refusal's "`just preflight` names the command" then holds per US1/AC2, FR-007 (partial)

## Phase 11: Convergence

- [X] T058 Name T057's engine change in the plan: in `plan.md` (Constitution Check VI, the Structure Decision, and a dated note under Budget or Complexity Tracking) and in `research.md` R17, say that T057 changed the engine package (`SessionInfo.line()` in `packages/engine/src/cs_image_system/engine/commands/preflight.py`, and the system CLI in `packages/system/src/cs_image_system/system/cli.py`), with its cost in source and test lines and its reason (US1/AC2, FR-007), so the plan's "no runtime code changes" no longer stands unqualified per Constitution VI, plan: Structure Decision (partial)
- [X] T059 Bring `spec.md`'s Status line up to date: the task count as it stands after this phase, and three converge runs (the first appended T047-T056, the second on 2026-12-03 appended T057, the third on 2026-12-03 appended T058-T059), all done, matching `tasks.md` and row 003 of `specs/README.md` per plan: definition of done item 5, Constitution X (partial)
