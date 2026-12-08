# Tasks: The guide's sentence on a gitignored tree is true, and the skip it describes is tested

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/commit-ignored-trees.md](contracts/commit-ignored-trees.md),
[quickstart.md](quickstart.md)

**Tests**: requested (FR-005, Clarification Q1). The four cases pass on
today's code, because the behaviour exists. They are seen to fail with
the skip taken out (quickstart step 3), so the test is shown to guard
the skip rather than claimed to.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/022-ignored-tree-statement`, started from
  `develop` at the commit that holds this file, in a linked worktree
  (`.claude/worktrees/022`). The shared checkout stays on `develop`
  with the operator's own files.
- The plan's decisions D1 to D3 are taken at their defaults (the
  operator, 2026-12-08, each asked on its own), as the tasks below are
  worded: T004 for D1, T007 for D2, T009 for D3.
- **Nothing is pushed or merged** by a task here except those marked as
  the operator's word. Nothing is committed unless the operator asks.
  There is no release (Clarification "A").
- The commit's behaviour does not change (FR-004). In `meta_state.py`
  only the comment above the skip changes; the check and the warning's
  text stay.
- No test asserts wording (Constitution IX). The cases assert what the
  commit holds, whether one was made, and which trees' paths the
  WARNING records of `cs_image_system.engine.meta_state` hold.
- No version moves (FR-006, research R7).
- The four cases' names each hold `ignored_tree`, and every `-k`
  selection here and in the quickstart uses that word. `-k ignored`
  alone also selects two of the module's existing tests,
  `test_the_sanction_list_is_ignored_by_the_emission_and_is_not_drift`
  and `test_the_ide_workspace_file_is_untracked_and_ignored` (checked
  2026-12-08: `2/8 tests collected`).
- Run Python as `uv run --no-sync python`. Iterate with `just
  test-one`. The acceptance tests are `just test`, about 8 to 10
  minutes. `just full-test` took 27 and 31 minutes at specification
  021's T011, and needs the subshell of quickstart step 5. A delegated
  test run is wrapped in `/usr/local/bin/timeout 1500`.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| Q1 (answered) | 2026-12-08, the operator: "A". The skip gets a test: one tree ignored, both ignored and neither, seen to fail once without the skip (User Story 2, FR-005) |
| Q2 (answered) | 2026-12-08, the operator: "A". The guide says in one sentence that files the repository ignores inside a committed tree are never staged, and no warning names them; the test gains a case that proves it (FR-001, FR-005) |
| Q3 (answered) | 2026-12-08, the operator: "A". Done at the merge, once `just test` and `just full-test` pass, with no release of its own; the next system release carries it (FR-006) |
| Analysis fixes | 2026-12-08, the operator: "022 fixes: apply all", after `/speckit-analyze` (0 critical, 1 high, 6 low), all seven applied. Q1: quickstart steps 2 and 3 (boxes v2) select `-k ignored_tree`, since `-k ignored` also selects two existing tests. C1: T009 records SC-002, the starters' claim checked with `git check-ignore`. C2: T011 records that the engine's source changes only in the comment. U1: quickstart step 1 (box v2) also reads shell scripts, Terraform files and ignore files; on `fe858683` it read 1,019 files and still found the 2 claims. I1: T002 gives 2,825 as specification 021's last count. I2: the spec's edge case says the guide says so (FR-001). T1: SC-002 names the AWS family, the Google Cloud family and the Okta plugin |
| D1-D3 (decided) | 2026-12-08, the operator ("Ask the questions"), each asked on its own, each the default. D1: the four cases go into `tests/test_committed_files.py`, whose docstring gains what they prove. D2: the guide's example is an ignore line (a line `generated/`, say), and the sentence on files ignored inside a tree gives `generated/*`; no repository or fixture is named. D3: `packages/engine/README.md` is unchanged; the sentence on files ignored inside a tree is the guide's alone |

---

## Phase 1: Setup

- [ ] T001 Check that `develop` tracks this file (`git ls-files --error-unmatch specs/022-ignored-tree-statement/tasks.md` in the main checkout, on `develop`); if it does not, stop and ask the operator for "commit the 022 tasks", since a worktree started without it has no tasks to tick. Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/022-ignored-tree-statement .claude/worktrees/022 develop`. In the worktree, `unset VIRTUAL_ENV`, strip the main checkout's `.venv` from `PATH`, and run `just init`. Record the start commit
- [ ] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (2,825 expected: specification 021's last `just test`, on the code `develop` holds; research R8), the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (research R8: `wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`); if any figure differs from `specs/022-ignored-tree-statement/plan.md`'s "Today" column, write the start commit's figures there

---

## Phase 2: Foundational (the false statements counted)

**Purpose**: SC-001's baseline, on today's code before anything
changes.

- [ ] T003 In the worktree, walk quickstart steps 0 and 1 on today's code. Expected: the branch `feature/022-ignored-tree-statement`; two lines, one for `docs/OPERATIONS.md` and one for `packages/engine/src/cs_image_system/engine/meta_state.py`, then `false claims: 2`. Record both lines and the count

---

## Phase 3: User Story 2 - The skip the guide promises is proven (Priority: P2)

This story is built before User Story 1, as the plan's delivery order
says (steps 2 and 3): the guide's new sentences are then written
against cases that already pass, and quickstart step 3 is walked before
the source comment changes.

**Goal**: a test proves the four cases of the
[data model](data-model.md) (FR-005, SC-003).

**Independent Test**: quickstart steps 2 and 3.

- [ ] T004 [US2] In `tests/test_committed_files.py` (D1), add four cases and a small helper that makes each case's repository. The helper, given `tmp_path` and the case's ignore lines: makes `tmp_path / "cfg"`, runs `git init -q` there and sets the identity the module's other test uses (`user.email t@example.org`, `user.name t`); writes `meta-state/runs.yaml` (`runs: []`) and `generated/identity/ws/main.tf` (`locals { v = 1 }`); writes the ignore lines to the root's `.gitignore` and commits that file alone (`git add .gitignore`, then a commit), so `HEAD` exists before the meta-state commit; and returns the repository. Each case calls `commit_meta_state(repo, repo / "generated", "run1", ["identity"], dry_run=True)` with pytest's `caplog`, and reads the commit with `git show --name-only --format= HEAD`. "A WARNING record names a tree" means a record whose `name` is `cs_image_system.engine.meta_state`, whose `levelno` is `logging.WARNING`, and whose `getMessage()` holds `str(repo / "meta-state")` or `str(repo / "generated")`; no case asserts any other part of a message (Constitution IX). The cases, each one row of the data model's table ("Case | `meta-state/` | `generated/` | The commit | Warnings that name a tree"):
  - **Case 1**, the line `generated/` ("not ignored | folder ignored | made; holds `meta-state/` only | one, the `generated/` path"): a commit is made; it lists `meta-state/runs.yaml` and no path under `generated/`; a WARNING record names `generated/`, and none names `meta-state/` (US2 scenario 1).
  - **Case 2**, the lines `meta-state/` and `generated/` ("folder ignored | folder ignored | none | two, one per tree"): `commit_meta_state` returns `None`; `HEAD` is still the commit of `.gitignore`; a WARNING record names each tree (US2 scenario 2).
  - **Case 3**, no ignore line, the `.gitignore` empty ("not ignored | not ignored | made; holds both | none"): a commit is made; it lists `meta-state/runs.yaml` and `generated/identity/ws/main.tf`; no WARNING record names either tree (US2 scenario 3).
  - **Case 4**, the line `generated/*` ("not ignored | files inside ignored (`generated/*`) | made; holds `meta-state/` only | none"): a commit is made; it lists `meta-state/runs.yaml` and no path under `generated/`; no WARNING record names `generated/` (US2 scenario 4).

  Each case's function name holds `ignored_tree` (four functions, or one parametrised over the four). The module docstring gains one sentence on what the cases prove: a tree the repository ignores is left out of the run's commit with a warning naming it, both ignored commit nothing, neither ignored commits both, and files ignored inside a tree that is not itself ignored are never staged and named by no warning; its `history:` line gains specification 022. Then run `just test-one tests/test_committed_files.py -k ignored_tree -q`: `4 passed`, exit 0, on today's code. Record the four names and the result
- [ ] T005 [US2] Walk quickstart step 3 (its box v2): keep a copy of `packages/engine/src/cs_image_system/engine/meta_state.py` aside (`mktemp -d`, `cp -p`), replace its one line `if ignored:` (indented eight spaces; the box asserts it occurs once) with `if False:  # quickstart 022 step 3` at the same indent, and run `just test-one tests/test_committed_files.py -k ignored_tree -q`. Expected: `2 failed, 2 passed`, exit 1, the failures cases 1 and 2, each on `subprocess.CalledProcessError` from `git add -A --dry-run` (research R4). Put the file back with `cp -p` from the kept copy and prove it with `cmp`; then the same command: `4 passed`, exit 0. Record which cases failed and how, the `cmp` result, and that `git diff --stat -- packages/engine` is empty afterwards (SC-003)
- [ ] T006 [US2] Checkpoint: `just typecheck` 0 errors, 0 warnings; `just lint` exit 0 (no new file, so the licence check needs no `git add -N`)

---

## Phase 4: User Story 1 - The guide says what a gitignored tree is, truly (Priority: P1)

**Goal**: the guide's `--commit` section and the comment above the skip
describe the case truly, naming no repository or fixture (FR-001,
FR-002), and the search of FR-003 finds 0 (SC-001).

**Independent Test**: quickstart step 1's box (`false claims: 0`) and
step 4's reading.

- [ ] T007 [P] [US1] In `docs/OPERATIONS.md`, the `--commit` section, replace the sentence at line 1481 ("A gitignored tree (this repository ignores the fixture's `generated/`) is skipped with a warning; a root outside a git repository skips the commit.") with the account FR-001 asks for, its example an ignore line (D2): a configuration repository whose `.gitignore` covers `meta-state/` or the run's `generated/` tree (a line `generated/`, say) has that tree left out of the run's commit, with a warning naming it; when both are covered, nothing is committed, which is not an error; the starters commit both trees, so this arises only where a repository chose to ignore one; files the repository ignores inside a tree it does not ignore (a line `generated/*`, say) are never staged, and no warning names them. Keep the clause on a root outside a git repository, and the sentences that follow. Name no repository and no fixture. Wrap at the paragraph's width
- [ ] T008 [P] [US1] In `packages/engine/src/cs_image_system/engine/meta_state.py`, rewrite the comment above the skip (lines 712 to 714, "A repo may gitignore a tree (this repo ignores the fixture's generated/); ...") so it says that a configuration repository may ignore one of the trees, that naming an ignored folder to git makes the staging fail, so the tree is skipped with a warning, and keeps that this was found live at the first successful bake's meta-state commit (FR-002). It names no repository's fixture. The check and the warning below it (lines 715 to 719) do not change; the comment stays within -1 to +2 lines of its three (the plan's budget). Run after T005, so quickstart step 3 was first walked on today's comment
- [ ] T009 [US1] Run quickstart step 1's box again: `false claims: 0` (SC-001, FR-003). Then read the guide's paragraph as quickstart step 4 says, and record that it holds each part T007 names. Record SC-002: the paragraph names no repository and no fixture, and its one claim about real trees, that the starters commit both, holds (`git check-ignore --no-index docs/examples/_skeleton/meta-state/x docs/examples/_skeleton/generated/x` prints nothing and exits 1). Record that `git diff --stat develop -- packages/engine/README.md docs/INCIDENTS.md` is empty (D3: the engine README unchanged; the dated records unchanged, US1 scenario 3)
- [ ] T010 [US1] Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass; `just test-one tests/test_committed_files.py -q` passes (the module's 8 tests and the 4 new cases)

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T011 Run quickstart step 5 on a clean checkout of the branch, about 36 minutes: `just test` to a log, recording the pytest line (2,829 expected: 2,825 and the 4 cases; no `skipped`), the type check at 0 errors and every isolated run; then `just full-test` to a log, in the subshell the box gives (the main checkout's `.envrc` sourced from the main checkout's directory, `AWS_PROFILE=noaa`, `CSIS_CONFIG_ROOT` set to the reference), recording its result and its legs (SC-004). Record that `git diff --stat develop -- '*golden*'` is empty and that `git diff --name-only develop` lists no `pyproject.toml`, `uv.lock` or `.bumpversion*` file (FR-004, FR-006), and that `git diff develop -- packages/engine/src` changes only lines of the comment above the skip (FR-004). Measure the budget again and add an "Actual" column to the plan's budget table, with a reason for any figure outside its range
- [ ] T012 Walk the quickstart on the final code and record each result: step 0; step 1 (`false claims: 0`); step 2 (`4 passed`, exit 0); step 3 again (`2 failed, 2 passed`, the file put back, `cmp` equal, then `4 passed`); step 4 (the guide's paragraph read); step 5 (T011's runs). Step 1's count on today's code is T003's record
- [ ] T013 Run `/speckit-converge 022` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found. If any appended task changes code, tests or documents, run T011 and T012 again on the final code and record both runs again (the definition of done, condition 3: the acceptance is run at the end)
- [ ] T014 Bring the specification's files up to date: the status line of `specs/022-ignored-tree-statement/spec.md`, and row 022 of `specs/README.md` (its State, Branch, Tasks, Converged and Last converge check), with the date
- [ ] T015 **The operator's word**: commit and push the branch
- [ ] T016 The branch's CI passes on every job
- [ ] T017 **The operator's word**: back up the workspace file, then squash-merge `feature/022-ignored-tree-statement` into `develop`, keeping the branch (`git flow feature finish ... --squash --keep --push`, or the manual fallback), the message the outcome, then `---`, then the plan as it ended, then the trailer. `git diff develop feature/022-ignored-tree-statement` is empty; the workspace file compares equal to its backup
- [ ] T018 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T019 The definition of done (constitution 1.4.0): every task checked and recorded (condition 1); the converge condition met (T013, condition 2); the quickstart walked (T012, condition 3); squash-merged (T017, condition 4); condition 5 recorded: the plan names no release, the operator chose none of its own (Clarification "A"), a release would change nothing any user runs (the engine's change is a comment, and the test is in `tests/`, which no package ships), and the next system release, whenever it comes, carries it. Then `spec.md`'s status line and row 022 of `specs/README.md` say **complete**, with the date (condition 6)

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (T003 needs today's code: it runs
  before T007 and T008).
- **US2** (Phase 3) before **US1** (Phase 4), as the plan's delivery
  order says: T004, then T005 (it needs the cases), then T006.
- **US1**: T007 and T008 after T005 (quickstart step 3 is first walked
  before the comment changes); T009 after both; T010 after T009.
- **Phase 5**: T011 after T010; T012 after T011; T013 after T012; then
  T014 to T019 in order, each the operator's word where it says so.

## Parallel Opportunities

- T007 (`docs/OPERATIONS.md`) and T008 (`meta_state.py`) touch
  different files and can go together once T005 is done.
- T004 to T006 are not run beside anything that edits `meta_state.py`:
  T005 edits a working copy of it and puts it back.

## Implementation Strategy

- **MVP**: User Story 1 alone would close the defect: the guide and
  the comment true, the search at 0. This list builds User Story 2's
  proof first (Phase 3), so the guide's sentences describe behaviour a
  test already shows; Phases 1 to 4 are the smallest whole delivery.
- Then the proof on a clean checkout, convergence and the merge. No
  release (Clarification "A").
