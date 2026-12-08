# Tasks: A test's copy of a fixture leaves a run's private output behind

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/fixture-copy.md](contracts/fixture-copy.md),
[quickstart.md](quickstart.md)

**Tests**: requested (FR-004). The copy's test is written first and seen
to fail on today's copy, and the failure of 2026-12-08 is reproduced
before the fix (quickstart step 1), so "a stray fails a test today" is
shown rather than claimed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/021-fixture-copy-leaves-private-out`, started
  from `develop` at the commit that holds this file, in a linked
  worktree (`.claude/worktrees/021`). The shared checkout stays on
  `develop` with the operator's own files, and never receives the
  stray file the quickstart writes.
- The plan's decisions D1 to D3 are taken at their defaults (the
  operator, 2026-12-08, each asked on its own), as the tasks below are
  worded.
- **Nothing is pushed or merged** by a task here except those marked as
  the operator's word. Nothing is committed unless the operator asks.
  There is no release (Clarification "A").
- No test asserts wording (Constitution IX). The copy's test asserts
  which files the copy holds.
- No version moves: the change is in the system package's test kit and
  the engine, released with the system's own version (research R7).
- Run Python as `uv run --no-sync python`. Iterate with `just
  test-one`. The acceptance tests are `just test`, about 6 to 10
  minutes; `just full-test` took 27 minutes at specification 020's T016
  and needs `CSIS_CONFIG_ROOT` set to the reference when run from a
  worktree. A delegated test run is wrapped in
  `/usr/local/bin/timeout 1500`.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| Q1 (answered) | 2026-12-08, the operator: "A". The specification is done at the merge, once `just test`, `just full-test` and the check of the families' fixtures pass; no release of its own, and the next system release carries it to the families (FR-006, SC-004) |
| Q2 (answered) | 2026-12-08, the operator: "B". The copy leaves out `_private/` and every other output the system writes inside a configuration root that no repository commits, as the plan finds them (FR-002); research R2 found `.tofu-plugin-cache`, `*.tfstate` and `*.tfstate.*` |
| Analysis fixes | 2026-12-08, the operator: "021 fixes: apply all", after `/speckit-analyze` (0 critical, 0 high, 1 medium, 4 low), all five applied. U1: T004 states the eight names once in the test, and its clean-fixture case expects the fixture's files on disk less those names, so a stray in that fixture cannot fail it. C1: T011 records that no `pyproject.toml`, `uv.lock` or `.bumpversion*` file changed (FR-006). I1: T012 runs quickstart step 5 again on the final code (SC-004 at the merge). A1: research R2 cites `roots.py:138` and `materialize.py:85` for the residue that stays under `generated/` or `_private/`. T1: the spec's Key Entities define the test kit apart from the kit |
| D1-D3 (decided) | 2026-12-08, the operator, each asked on its own: "A", "A", "A". In force: the test kit's copy builds its list from the engine's `LEFT_OUT_OF_THE_COPY` and adds `meta-state`, `*.tfstate` and `*.tfstate.*`, the engine's constant gaining a comment; the test in a new `packages/system/tests/test_fixture_copy.py`; the provider guide's `Run` row gaining "with none of a run's output" |
| Second analysis fixes | 2026-12-08, the operator: "021 fixes: apply all, G1 for the new names only", after the second `/speckit-analyze` (0 critical, 2 medium, 2 low), all four applied. G1: T004's first case puts each of the four names this specification adds at the top and inside `images/`; the names left out before it need no entries (the operator asked whether `.git` should simply be ignored by `.gitignore`: no, the copy reads the disk and not git's index, and git never commits a `.git` anyway; research R5 says why the copy leaves it out). O1: T013 runs T011 and T012 again on the final code if converge's tasks change anything. P1: T001 first checks that `develop` tracks this file. E1: research R1 records the refused proof's `1 failed, 2822 passed`, the one failure the verbose load's test |

---

## Phase 1: Setup

- [ ] T001 Check that `develop` tracks this file (`git ls-files --error-unmatch specs/021-fixture-copy-leaves-private-out/tasks.md` in the main checkout, on `develop`); if it does not, stop and ask the operator for "commit the 021 plan and tasks", since a worktree started without it has no tasks to tick. Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/021-fixture-copy-leaves-private-out .claude/worktrees/021 develop`. In the worktree, `unset VIRTUAL_ENV`, strip the main checkout's `.venv` from `PATH`, and run `just init`. Record the start commit
- [ ] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (at `596ce301`: 2,823 passed), the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (research R8: `wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`); if any figure differs from `specs/021-fixture-copy-leaves-private-out/plan.md`'s "Today" column, write the start commit's figures there

---

## Phase 2: Foundational (the failure reproduced)

**Purpose**: SC-001's baseline, shown on today's code before anything
changes (research R9).

- [ ] T003 In the worktree, walk quickstart steps 0 and 1: write `tests/fixtures/config/_private/YAML_DUMP.yaml` (a copy of the fixture's `cfg/_config.yml`), check that `git status --short tests/fixtures` shows nothing, and run `just test-one tests/test_config_loading.py -k verbose_load -q`. Expected: `exit 1`, the verbose load's test failing on its assertion that a fresh copy holds no `_private/`. Record the exit code and the failing test's name. Leave the file in place for T006 and T007

---

## Phase 3: User Story 1 - A run's leftover output in a fixture fails no test (Priority: P1) 🎯 MVP

**Goal**: the test kit's copy leaves out every name in the data model's
list, at any depth (FR-001, FR-002), and copies everything else as
today (FR-003).

**Independent Test**: the test of T004; quickstart steps 1 to 3.

- [ ] T004 [US1] Create `packages/system/tests/test_fixture_copy.py` (D2) with the repository's SPDX header (as `packages/system/tests/test_stand_in_command.py` has it) and a module docstring naming specification 021. State the data model's eight names and patterns once, in a module constant of the test (`generated`, `meta-state`, `.git`, `.DS_Store`, `_private`, `.tofu-plugin-cache`, `*.tfstate`, `*.tfstate.*`), written out in the test rather than imported from the code it tests, and use it in both cases. Two cases, each importing `copy_fixture` from `cs_image_system.system.testing`:
  - **A run's output is left out, at any depth** (FR-001, FR-002, FR-004, SC-002): make a fixture under `tmp_path / "fixture"` holding the kept files `cfg/_config.yml` (one line, `id: copy-test`), `images/kept.yml` and `state/README.md`, and one file under or named by each of the four names this specification adds, at the top and inside `images/` (FR-002: "a test guards each name left out"): `_private/YAML_DUMP.yaml`, `images/_private/x`, `.tofu-plugin-cache/x`, `images/.tofu-plugin-cache/x`, `a.tfstate`, `images/b.tfstate`, `a.tfstate.backup`, `images/c.tfstate.backup`, and a local state backend's own layout besides, `state/d.tfstate` and `state/d.tfstate.backup`. The names left out before this specification (`generated`, `meta-state`, `.git`, `.DS_Store`) need no entries of their own here; `meta-state/x.yaml` and `generated/x.tf` stay, at the top only, as a check that today's behaviour holds. Copy it with `copy_fixture(fixture, tmp_path / "out")`. Assert that the set of the copy's files, as paths relative to the copy's root, is exactly `{"cfg/_config.yml", "images/kept.yml", "state/README.md"}`, and that no directory in the copy is named `_private`. The test makes and reads only what is under `tmp_path`; it writes into no committed fixture (FR-004).
  - **A clean fixture is copied file for file** (FR-003, US1 scenario 3): copy `packages/system/tests/fixture` (the package's own committed fixture, which commits none of the names; research R3) and assert that the copy's set of relative file paths equals the fixture's files on disk less every path one of whose parts the module constant matches (`fnmatch`), and that every file other than `cfg/_config.yml` and `cfg/runtime-builders.yml` (which the copy rewrites) has the same bytes. The expectation leaves the names out so that a run's output left in that fixture on a developer's machine, which git ignores, cannot fail this case: the fragility this specification removes.

  Run them before T005 and record which fail today: the first (the copy holds `_private/`, the provider cache and the state files); the second passes, and must keep passing. Add the new file with `git add -N` if `just lint`'s licence check reports it
- [ ] T005 [US1] In `packages/system/src/cs_image_system/system/testing/run.py`, make `copy_fixture` leave out the data model's list (D1): import `LEFT_OUT_OF_THE_COPY` from `cs_image_system.engine.commands.emission`, and copy with `shutil.ignore_patterns(*LEFT_OUT_OF_THE_COPY, "meta-state", "*.tfstate", "*.tfstate.*")`, held in a module constant whose comment gives the reason for the three added names (a dry run needs the records and the state; a test copy starts with neither). Rewrite the docstring's "(without any generated output or meta-state)" and the comment above `copytree` so they say the copy holds none of a run's output: the emission, the records, the private mirror and dumps, the provider cache, the state files (Constitution X). In `packages/engine/src/cs_image_system/engine/commands/emission.py`, above `LEFT_OUT_OF_THE_COPY` (line 90), add one comment line: the test kit's fixture copy leaves these out too, and adds names of its own. Then T004's cases pass
- [ ] T006 [US1] Checkpoint, with T003's stray still in the frozen fixture (quickstart step 2, box 1): `just test-one packages/system/tests/test_fixture_copy.py tests/test_config_loading.py -q` passes, the verbose load's test among them. `just typecheck`: 0 errors; `just lint` clean
- [ ] T007 [US1] Quickstart step 2, box 2: `just test` to a log with the stray still in place; it passes (SC-001: 0 tests fail because of the stray). Record the pytest line. Then quickstart step 3: remove the stray by name (`rm` of the file, `rmdir` of `_private`), and record that `ls -d tests/fixtures/config/_private` finds nothing

---

## Phase 4: User Story 2 - A provider's tests get the same copy (Priority: P2)

**Goal**: the families need no change (FR-006, SC-004).

**Independent Test**: quickstart step 5.

- [ ] T008 [US2] Walk quickstart step 5: in this repository and in the AWS family's, the Google Cloud family's and the Okta plugin's repositories, the tracked files outside `generated/` and `meta-state/` that `_private`, `.tofu-plugin-cache`, `*.tfstate` or `*.tfstate.*` match: 0 in each. Read that each family's harness copies its committed `FIXTURE_CONFIG` with `kit.copy_fixture` and writes nothing into it first (`tests/pipeline/family.py` in the AWS and Google Cloud families, `tests/instance/harness.py` in the Okta plugin; research R3). Record the four counts and that no family changes

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T009 [P] Correct the statements the plan lists (Constitution X): `tests/harness.py` line 141, `copy_config`'s docstring "(without any generated output)", to say the copy holds none of a run's output; `docs/WRITING_A_PROVIDER.md` line 238, the test kit's table row for `Run`, "A private copy of the fixture" gains "with none of a run's output" (D3), naming no names. Record a search of `docs/`, `README.md`, `packages/*/README.md`, `tests/harness.py` and `packages/system/src` for "without any generated output" that finds nothing stale
- [ ] T010 Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass
- [ ] T011 Run `just test` to a log. Record the pytest line (no `skipped`), the type check at 0 errors and every isolated run. Then run `CSIS_CONFIG_ROOT=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig just full-test` to a log and record its result (SC-003). Record that `git diff --stat develop -- '*golden*'` is empty, and that `git diff --name-only develop` lists no `pyproject.toml`, no `uv.lock` and no `.bumpversion*` file (FR-006: no kit, terraform or contract version moves). Measure the budget again and add an "Actual" column to the plan's budget table, with a reason for any figure outside its range
- [ ] T012 Walk the quickstart on the final code and record each result: step 0; step 1 again (the stray written; on the final code its test now passes); step 2 (both boxes pass); step 3 (the stray removed); step 4 (T011's runs); step 5 run again on the final code, its four counts recorded (SC-004 is read at the merge, so T008's earlier counts are not reused). Step 1's failure on today's code is T003's record
- [ ] T013 Run `/speckit-converge 021` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found. If any appended task changes code, tests or documents, run T011 and T012 again on the final code and record both runs again (the definition of done, condition 3: the acceptance is run at the end)
- [ ] T014 Bring the specification's files up to date: the status line of `specs/021-fixture-copy-leaves-private-out/spec.md`, and row 021 of `specs/README.md` (its State, Branch, Tasks, Converged and Last converge check), with the date
- [ ] T015 **The operator's word**: commit and push the branch
- [ ] T016 The branch's CI passes on every job
- [ ] T017 **The operator's word**: back up the workspace file, then squash-merge `feature/021-fixture-copy-leaves-private-out` into `develop`, keeping the branch (`git flow feature finish ... --squash --keep --push`, or the manual fallback), the message the outcome, then `---`, then the plan as it ended, then the trailer. `git diff develop feature/021-fixture-copy-leaves-private-out` is empty; the workspace file compares equal to its backup
- [ ] T018 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T019 The definition of done (constitution 1.4.0): every task checked and recorded (condition 1); the converge condition met (T013, condition 2); the quickstart walked (T012, condition 3); squash-merged (T017, condition 4); condition 5 recorded: the plan names no release, the operator chose none of its own (Clarification "A"), and the next system release, whenever it comes, carries it to the families. Then `spec.md`'s status line and row 021 of `specs/README.md` say **complete**, with the date (condition 6)

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (T003 needs today's code: it runs
  before T005).
- **US1**: T004 is written and seen to fail before T005; T006 and T007
  need T005 and T003's stray; T007 removes the stray.
- **US2**: T008 needs nothing of US1's code (it reads the repositories);
  it can go beside US1.
- **Phase 5**: T009 can go beside either story; T010 after T009; T011
  after T007 and T009; T012 after T011; T013 after T012; then T014 to
  T019 in order, each the operator's word where it says so.

## Parallel Opportunities

- T008 (reads four repositories) beside T004 to T007.
- T009 (`tests/harness.py`, `docs/WRITING_A_PROVIDER.md`) beside T004
  to T007, which touch `run.py`, `emission.py` and the new test file.
- T004 and T005 are not run in parallel: T004 must fail first.

## Implementation Strategy

- **MVP**: Phases 1 to 3. A stray run output in any fixture fails no
  test, and the copy of a clean fixture is unchanged (US1). That alone
  closes the defect of 2026-12-07 and 2026-12-08.
- Then US2's check, the statements, the proof, convergence and the
  merge. No release (Clarification "A").
