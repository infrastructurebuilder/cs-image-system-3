# Tasks: The guide's sentence on a gitignored tree is true, and the skip it describes is tested

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/commit-ignored-trees.md](contracts/commit-ignored-trees.md),
[quickstart.md](quickstart.md)

**Tests**: requested (FR-005, Clarification Q1). Cases 1 to 3 pass on
the code as it was, because the behaviour exists; case 4 failed on it
and needed T020 (Clarification Q4). Cases 1 and 2 are seen to fail with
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
- The commit's behaviour does not change (FR-004) but in one place:
  it names to `git commit` only the trees git knows (those with staged changes or files it tracks)
  (T020, refined by T021; Clarification Q4). In `meta_state.py` the comment above the skip
  changes too; the check and the warning's text stay.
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
| Q4 (answered) | 2026-12-08, the operator, asked when T004's case 4 failed: "Fix it in 022 (Recommended)". The commit names to `git commit` only the trees with staged changes; case 4 passes as written. Added T020. The spec (Clarifications, an edge case, FR-004, FR-006, SC-003), the plan (Summary, Technical Context, budget, D4, statements, delivery order), research (R3's correction, R7, a new R10), the data model's rules and the contract ("What changes") now say so |
| T001 | 2026-12-08. `develop` tracks this file (the operator: "commit the 022 tasks", `e1db7547`). The shared tree read first: `develop` at `e1db7547`, clean, no outside activity in its reflog; the workspace file backed up to the scratchpad's `ws/` (`cmp` equal). The branch started in `.claude/worktrees/022` from `develop` at `e1db7547`, the start commit. `just init` exit 0 |
| T002 | Before any change, at `e1db7547`: `just test` exit 0 in 759 s; 2,825 passed in 506.16 s, 0 skipped; lint clean (REUSE compliant); the type check 0 errors, 0 warnings; the eight isolated runs passed (core 526, the kit alone 2, the roots high 8, the collectors high 42, the roots low 8, docker high 75, docker high copied 75, docker low 42). The budget measured again: source 49,597 lines, tests 53,038, workspace packages 16 (the root's and 15 under `packages/`), as the plan's "Today" column holds; no change to it |
| T003 | 2026-12-08, quickstart steps 0 and 1 (box v2) on today's code: the branch `feature/022-ignored-tree-statement`; two claims, `docs/OPERATIONS.md` ("A gitignored tree (this repository ignores the fixture's `generated/`) is skipped with a warning") and `packages/engine/src/cs_image_system/engine/meta_state.py` ("A repo may gitignore a tree (this repo ignores the fixture's generated/)"); `false claims: 2` |
| T004 | 2026-12-08. `tests/test_committed_files.py`: `import logging`; two helpers, `_ignored_tree_repo` (the case's repository, its `.gitignore` committed alone) and `_ignored_tree_commit` (runs the commit under `caplog.at_level(logging.WARNING, logger="cs_image_system.engine.meta_state")` and returns the sha, the paths `HEAD` holds and the trees a WARNING record's message names by path); four cases, `test_an_ignored_tree_is_left_out_of_the_commit_and_a_warning_names_it`, `test_two_ignored_trees_make_no_commit_and_a_warning_names_each`, `test_with_no_ignored_tree_both_are_committed_and_no_warning_names_either`, `test_a_not_ignored_tree_commits_none_of_the_files_ignored_inside_it_and_no_warning_names_it`; the docstring's sentence and `history:` line. On the code before T020: `1 failed, 3 passed`, not the `4 passed` expected: case 4 failed with `subprocess.CalledProcessError` at `git commit` ("pathspec ... did not match any file(s) known to git"), since `generated/` held nothing git knows. Stopped and asked the operator (Q4). After T020: `4 passed`, exit 0 |
| T020 | 2026-12-08. A probe of the commit itself in six scratch repositories (research R10): it failed with `generated/*` ignored and nothing tracked under `generated/`, with `*.tf` ignored over a tree of `.tf` files only, and with an empty `meta-state/`; it committed when the tree held a lock file beside the `.tf` file or a file tracked from before. In `_commit_staged`, the check of the whole index became one per tree: `changed` holds the trees whose `git diff --cached --quiet -- <tree>` exits non-zero; none, and the commit logs "nothing changed" and returns `None`; `git commit` is given `*changed` and the never-staged pathspecs; a three-line comment says why. T004's cases: `4 passed`. The commit's other tests unchanged and passing: `tests/test_committed_files.py`, `tests/test_public_safe.py`, `tests/test_emit_by_reference.py` 65 passed; `tests/test_bootstrap.py`, `tests/test_committing_run_holds_to_pin.py`, `tests/test_recorded_ids.py`, `tests/test_meta_state.py` 109 passed |
| T005 | 2026-12-08, quickstart step 3 (box v2) after T020, before T008: without the skip `2 failed, 2 passed`, exit 1, the failures cases 1 and 2, each `subprocess.CalledProcessError` from `git add -A --dry-run` (research R4); case 4 passed. `meta_state.py put back`, `cmp` equal; then `4 passed`, exit 0. `git diff --stat -- packages/engine` afterwards: `meta_state.py` 8 insertions, 4 deletions, T020's change alone |
| T006 | 2026-12-08, after T004 and T020: `just typecheck` 0 errors, 0 warnings, 0 informations; `just lint` exit 0 ("All checks passed!", REUSE compliant) |
| T007 | 2026-12-08. `docs/OPERATIONS.md`, the `--commit` section: the sentence with "(this repository ignores the fixture's `generated/`)" became a paragraph of eight lines: a configuration repository whose ignore rules cover `meta-state/` or the run's `generated/` tree (a `.gitignore` line `generated/`, say) has that tree left out of the commit, with a warning that names it; when both are covered, nothing is committed, and that is not an error; the starters commit both trees, so this arises only where a repository chose to ignore one; files the repository ignores inside a tree it does not ignore (a line `generated/*`, say) are never staged, and no warning names them; a root outside a git repository skips the commit. No repository or fixture named (D2) |
| T008 | 2026-12-08, after T005. The comment above the skip in `meta_state.py`, now four lines (+1): a configuration repository may ignore one of the trees (a `.gitignore` line `generated/`, say); naming an ignored folder to git fails the staging, so the tree is skipped with a warning; found live at the first successful bake's meta-state commit. The check and the warning unchanged |
| T009 | 2026-12-08. Quickstart step 1's box (v2) again: `false claims: 0` (SC-001). The guide's paragraph read (quickstart step 4): it holds each part T007 names. SC-002: the paragraph names no repository and no fixture, and `git check-ignore --no-index docs/examples/_skeleton/meta-state/x docs/examples/_skeleton/generated/x` printed nothing and exited 1, so the starters commit both trees. `git diff --stat develop -- packages/engine/README.md docs/INCIDENTS.md`: 0 lines (D3; the dated records unchanged) |
| T010 | 2026-12-08: the documentation tests (`tests/test_docs_contract.py`, `tests/test_docs_examples.py`, `tests/test_docs_parity.py`, `tests/test_package_metadata.py`) 120 passed; `just test-one tests/test_committed_files.py -q` 12 passed; `just lint` exit 0 (REUSE compliant); `just typecheck` 0 errors, 0 warnings |
| T011 (first run, stopped) | 2026-12-08, on the code after T010: `just test` exit 0 in 524 s; 2,829 passed in 335.03 s; the type check 0 errors. `just full-test` was started in the `.envrc` subshell and stopped by me during its own pytest run, before any leg, when the converge reading (T013) found a behaviour regression (T021): the code was to change, so T011 runs again below. No process of it was left running |
| T013 | 2026-12-08, `/speckit-converge 022`: a fresh read-only reviewer, given the artifacts, the code and the decided items but not my conclusions, found 8 (1 medium, 7 low by its grading); every one checked against the files and confirmed, F2 by a probe (on the first version of T020 the three run-local files an older tree tracked stayed tracked; on `develop`'s code none did). Appended as Phase 6, T021 to T028, all done. They changed source, a test and documents, so T011 and T012 run again on the final code |
| T021 | 2026-12-08. `_commit_staged`: `changed` (the trees with staged changes) still decides whether there is a commit; `named`, the trees given to `git commit`, holds each tree in `changed` or holding a file git tracks (`git ls-files --error-unmatch -- <tree>`), with the never-staged pathspecs. The comment says why. New case `test_a_run_commit_drops_tracked_run_local_files_when_only_the_records_changed`: passes; on the first version of T020 (a working copy, put back, `cmp` equal) it failed, the three run-local files still tracked. The six probes of research R10 all commit; the F2 probe leaves none tracked. The commit's tests and the docs tests: 295 passed |
| T022 | 2026-12-08. `packages/system/README.md`: the `--commit` versus `--no-commit` item says a root outside git is skipped with `meta_state_commit` `null`, a gitignored tree is left out with a warning and the other committed, and `null` comes only when both are ignored or nothing changed; the silent-behaviour paragraph says that over a gitignored `generated/` the run warns and commits `meta-state/` alone. Both listed in the plan's Principle X section; the options table's row (line 120) stays true |
| T023 | 2026-12-08. "never staged" became "never staged unless git already tracks them" in the guide's paragraph, the spec (FR-001, the edge case), the plan's Summary, research R6, the data model's first rule, the contract's case 4, quickstart step 4 and the test module's docstring |
| T024 | 2026-12-08. The spec's "Advances" line: the commit changes in one place only, no longer failing on a tree holding nothing git knows (Clarification Q4) |
| T025 | 2026-12-08. The data model's opening: the specification changes what the commit does in one place only (its Rules) |
| T026 | 2026-12-08. This file's **Tests** note: cases 1 to 3 pass on the code as it was, case 4 failed and needed T020 |
| T027 | 2026-12-08. The plan's Principle VII row: the source grows by the comment's line and D4's lines, the test module by five cases; its tree lists research R1 to R10 |
| T028 | 2026-12-08. `_ignored_tree_commit`'s docstring: "the paths the HEAD commit changed" |
| T011 (run again) | 2026-12-08, on the final code after T021 to T028, a clean checkout (no ignored file in the frozen fixture or the core fixture): `just test` exit 0 in 524 s; 2,830 passed in 315.22 s, 0 skipped; lint clean (REUSE compliant); the type check 0 errors, 0 warnings; the eight isolated runs passed (core 526, the kit alone 2, the roots high 8, the collectors high 42, the roots low 8, docker high 75, docker high copied 75, docker low 42). Then `just full-test`, the main checkout's `.envrc` sourced from the main checkout's directory in a subshell with `AWS_PROFILE=noaa` and `CSIS_CONFIG_ROOT` set to the reference (on its `feature/001-reset` at `05cb342`, clean): exit 0 in 1,601 s, `full-test: passed (12 legs ran)`, its own pytest 2,830 passed, every isolated run passed. `git diff --stat develop -- '*golden*'` empty; `git diff --name-only develop` lists no `pyproject.toml`, `uv.lock` or `.bumpversion*` file; `git diff develop -- packages/engine/src` holds three hunks, the comment above the skip and `_commit_staged`'s last steps (16 insertions, 7 deletions). The budget measured and the plan's "Actual" column added: source 49,606 (+9, one above the range: the reason is in the table), test lines 53,127 (+89), tests 2,830 (+5), packages 16. Afterwards no ignored file in either fixture; the reference clean at `05cb342` |
| T012 | 2026-12-08, the quickstart on the final code. Step 0: the branch `feature/022-ignored-tree-statement`. Step 1 (box v2): `false claims: 0`. Step 2 (box v2): `4 passed`, exit 0. Step 3 (box v2): without the skip `2 failed, 2 passed`, exit 1, the failures cases 1 and 2; `meta_state.py put back`, `cmp` equal; then `4 passed`, exit 0. Step 4: the guide's paragraph read: an ignore line as the example, a warning naming the left-out tree, nothing committed when both are covered and that not an error, the starters committing both trees, files ignored inside a tree that is not ignored never staged unless git already tracks them and named by no warning, a root outside git skipping the commit. Step 5: T011's run again above. Step 1's count on the code before the change is T003's record |
| T014 | 2026-12-08. `spec.md`'s status line: in progress, 23 of 28 tasks, implemented, proven and converged on the branch; the commit, push, merge and definition of done wait for the operator's word. Row 022 of `specs/README.md`: State in progress (23 of 28 tasks) with what was proven, Branch `feature/022-ignored-tree-statement` (not yet pushed), Tasks 28, Converged ❌ (the one run appended tasks; all of them are done), Last converge check 2026-12-08 |
| T015 | 2026-12-08, the operator: "commit and push 022": the branch committed with the noreply address, this record with it, and pushed to `origin` (the branch's first push) |
| T016 | 2026-12-08. `3eca903b` on the branch, pushed: CI run 48173715393 (push) success in about 6 minutes, every job success with no step skipped: verify (2,830 passed; the eight isolated runs passed), core-alone, terraform-alone, docker-alone, quickstart, live (the starters 10 passed; the fixture's live proof passed, 2 mod tests, 0 failed) |
| T017 | 2026-12-08, the operator: "merge 022". The workspace file backed up to the scratchpad's `ws/` first (`cmp` equal); the main checkout on `develop` at `e1db7547`, clean, no outside activity in its reflog. T016's record committed on the branch first (`fae970a0`, pushed). `git flow feature finish 022-ignored-tree-statement --squash --keep --keep-worktree --push` (git-flow-next 2.1.0) from the worktree: one squash commit, `be2325ae` on `develop`, with the noreply address, its message the outcome, then `---`, then `plan.md` as it ended, then the trailer; `develop` pushed (0 ahead, 0 behind `origin/develop`), carrying the spec's four commits that were not yet pushed (`c953c9dd`, `6f223b3c`, `fe858683`, `e1db7547`). The branch kept, local and on `origin`, at `fae970a0`; the worktree still on it. `git diff develop feature/022-ignored-tree-statement` empty; the main checkout on `develop`, as before, clean; the workspace file equal to its backup |
| T018 | 2026-12-08, on `be2325ae`, the merge commit (both runs `push` on `develop` at `be2325ae`; `develop` and `origin/develop` both there): `develop`'s CI run 48175253829 success in about 5 minutes (verify, core-alone, terraform-alone, docker-alone, quickstart, live; no step skipped) and CI from scratch run 48175254081 success in about 27 minutes (verify, live; no step skipped), both watched to the end. The branch's own run on `3eca903b` (48173715393) success too (T016) |
| T019 | 2026-12-08, the definition of done (constitution 1.4.0), each condition by its record. 1: all 28 tasks checked, each with a record (T001 to T028). 2: the one `/speckit-converge` run appended eight tasks, T021 to T028, every one done (T013). 3: the quickstart walked step by step on the final code, each result recorded (T012), with `just test` and `just full-test` (12 legs) on the final code (T011, run again). 4: squash-merged into `develop` as `be2325ae`, the branch kept (T017); `develop`'s CI and CI from scratch passed on it (T018). 5: the plan names no release, and none is cut for this specification: the operator chose it to be done at the merge with no release of its own (Clarification "A"); it changes the engine's `meta_state.py` (the comment above the skip and the commit's last steps, the fix of Clarification Q4 made at T020 and refined at T021), and the next system release, whenever it comes, carries it to the AWS family, the Google Cloud family and the Okta plugin; the five new cases are in `tests/`, which no package ships. 6: `spec.md`'s status line and row 022 of `specs/README.md` say complete, 2026-12-08. These closing records are on the kept branch; they reach `develop` on the operator's word |

---

## Phase 1: Setup

- [X] T001 Check that `develop` tracks this file (`git ls-files --error-unmatch specs/022-ignored-tree-statement/tasks.md` in the main checkout, on `develop`); if it does not, stop and ask the operator for "commit the 022 tasks", since a worktree started without it has no tasks to tick. Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/022-ignored-tree-statement .claude/worktrees/022 develop`. In the worktree, `unset VIRTUAL_ENV`, strip the main checkout's `.venv` from `PATH`, and run `just init`. Record the start commit
- [X] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (2,825 expected: specification 021's last `just test`, on the code `develop` holds; research R8), the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (research R8: `wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`); if any figure differs from `specs/022-ignored-tree-statement/plan.md`'s "Today" column, write the start commit's figures there

---

## Phase 2: Foundational (the false statements counted)

**Purpose**: SC-001's baseline, on today's code before anything
changes.

- [X] T003 In the worktree, walk quickstart steps 0 and 1 on today's code. Expected: the branch `feature/022-ignored-tree-statement`; two lines, one for `docs/OPERATIONS.md` and one for `packages/engine/src/cs_image_system/engine/meta_state.py`, then `false claims: 2`. Record both lines and the count

---

## Phase 3: User Story 2 - The skip the guide promises is proven (Priority: P2)

This story is built before User Story 1, as the plan's delivery order
says (steps 2 and 3): the guide's new sentences are then written
against cases that already pass, and quickstart step 3 is walked before
the source comment changes.

**Goal**: a test proves the four cases of the
[data model](data-model.md) (FR-005, SC-003).

**Independent Test**: quickstart steps 2 and 3.

- [X] T004 [US2] In `tests/test_committed_files.py` (D1), add four cases and a small helper that makes each case's repository. The helper, given `tmp_path` and the case's ignore lines: makes `tmp_path / "cfg"`, runs `git init -q` there and sets the identity the module's other test uses (`user.email t@example.org`, `user.name t`); writes `meta-state/runs.yaml` (`runs: []`) and `generated/identity/ws/main.tf` (`locals { v = 1 }`); writes the ignore lines to the root's `.gitignore` and commits that file alone (`git add .gitignore`, then a commit), so `HEAD` exists before the meta-state commit; and returns the repository. Each case calls `commit_meta_state(repo, repo / "generated", "run1", ["identity"], dry_run=True)` with pytest's `caplog`, and reads the commit with `git show --name-only --format= HEAD`. "A WARNING record names a tree" means a record whose `name` is `cs_image_system.engine.meta_state`, whose `levelno` is `logging.WARNING`, and whose `getMessage()` holds `str(repo / "meta-state")` or `str(repo / "generated")`; no case asserts any other part of a message (Constitution IX). The cases, each one row of the data model's table ("Case | `meta-state/` | `generated/` | The commit | Warnings that name a tree"):
  - **Case 1**, the line `generated/` ("not ignored | folder ignored | made; holds `meta-state/` only | one, the `generated/` path"): a commit is made; it lists `meta-state/runs.yaml` and no path under `generated/`; a WARNING record names `generated/`, and none names `meta-state/` (US2 scenario 1).
  - **Case 2**, the lines `meta-state/` and `generated/` ("folder ignored | folder ignored | none | two, one per tree"): `commit_meta_state` returns `None`; `HEAD` is still the commit of `.gitignore`; a WARNING record names each tree (US2 scenario 2).
  - **Case 3**, no ignore line, the `.gitignore` empty ("not ignored | not ignored | made; holds both | none"): a commit is made; it lists `meta-state/runs.yaml` and `generated/identity/ws/main.tf`; no WARNING record names either tree (US2 scenario 3).
  - **Case 4**, the line `generated/*` ("not ignored | files inside ignored (`generated/*`) | made; holds `meta-state/` only | none"): a commit is made; it lists `meta-state/runs.yaml` and no path under `generated/`; no WARNING record names `generated/` (US2 scenario 4).

  Each case's function name holds `ignored_tree` (four functions, or one parametrised over the four). The module docstring gains one sentence on what the cases prove: a tree the repository ignores is left out of the run's commit with a warning naming it, both ignored commit nothing, neither ignored commits both, and files ignored inside a tree that is not itself ignored are never staged and named by no warning; its `history:` line gains specification 022. Then run `just test-one tests/test_committed_files.py -k ignored_tree -q`: `4 passed`, exit 0, on today's code. Record the four names and the result
- [X] T020 [US2] (added 2026-12-08 on the operator's answer Q4, after T004's case 4 failed) In `packages/engine/src/cs_image_system/engine/meta_state.py`, `_commit_staged`: after staging, name to `git commit` only the trees with staged changes (`git diff --cached --quiet -- <tree>` for each), and make no commit when none has, in place of the check of the whole index; a comment says why. Then T004's cases pass, and the commit's other tests (`tests/test_public_safe.py`, `tests/test_emit_by_reference.py`, and the run-level `tests/test_bootstrap.py`, `tests/test_committing_run_holds_to_pin.py`, `tests/test_recorded_ids.py`, `tests/test_meta_state.py`) pass unchanged (FR-004, research R10)
- [X] T005 [US2] Walk quickstart step 3 (its box v2): keep a copy of `packages/engine/src/cs_image_system/engine/meta_state.py` aside (`mktemp -d`, `cp -p`), replace its one line `if ignored:` (indented eight spaces; the box asserts it occurs once) with `if False:  # quickstart 022 step 3` at the same indent, and run `just test-one tests/test_committed_files.py -k ignored_tree -q`. Expected: `2 failed, 2 passed`, exit 1, the failures cases 1 and 2, each on `subprocess.CalledProcessError` from `git add -A --dry-run` (research R4). Put the file back with `cp -p` from the kept copy and prove it with `cmp`; then the same command: `4 passed`, exit 0. Record which cases failed and how, the `cmp` result, and that `git diff --stat -- packages/engine` afterwards shows T020's change alone (SC-003)
- [X] T006 [US2] Checkpoint: `just typecheck` 0 errors, 0 warnings; `just lint` exit 0 (no new file, so the licence check needs no `git add -N`)

---

## Phase 4: User Story 1 - The guide says what a gitignored tree is, truly (Priority: P1)

**Goal**: the guide's `--commit` section and the comment above the skip
describe the case truly, naming no repository or fixture (FR-001,
FR-002), and the search of FR-003 finds 0 (SC-001).

**Independent Test**: quickstart step 1's box (`false claims: 0`) and
step 4's reading.

- [X] T007 [P] [US1] In `docs/OPERATIONS.md`, the `--commit` section, replace the sentence at line 1481 ("A gitignored tree (this repository ignores the fixture's `generated/`) is skipped with a warning; a root outside a git repository skips the commit.") with the account FR-001 asks for, its example an ignore line (D2): a configuration repository whose `.gitignore` covers `meta-state/` or the run's `generated/` tree (a line `generated/`, say) has that tree left out of the run's commit, with a warning naming it; when both are covered, nothing is committed, which is not an error; the starters commit both trees, so this arises only where a repository chose to ignore one; files the repository ignores inside a tree it does not ignore (a line `generated/*`, say) are never staged, and no warning names them. Keep the clause on a root outside a git repository, and the sentences that follow. Name no repository and no fixture. Wrap at the paragraph's width
- [X] T008 [P] [US1] In `packages/engine/src/cs_image_system/engine/meta_state.py`, rewrite the comment above the skip (lines 712 to 714, "A repo may gitignore a tree (this repo ignores the fixture's generated/); ...") so it says that a configuration repository may ignore one of the trees, that naming an ignored folder to git makes the staging fail, so the tree is skipped with a warning, and keeps that this was found live at the first successful bake's meta-state commit (FR-002). It names no repository's fixture. The check and the warning below it (lines 715 to 719) do not change; the comment stays within -1 to +2 lines of its three (the plan's budget). Run after T005, so quickstart step 3 was first walked on today's comment
- [X] T009 [US1] Run quickstart step 1's box again: `false claims: 0` (SC-001, FR-003). Then read the guide's paragraph as quickstart step 4 says, and record that it holds each part T007 names. Record SC-002: the paragraph names no repository and no fixture, and its one claim about real trees, that the starters commit both, holds (`git check-ignore --no-index docs/examples/_skeleton/meta-state/x docs/examples/_skeleton/generated/x` prints nothing and exits 1). Record that `git diff --stat develop -- packages/engine/README.md docs/INCIDENTS.md` is empty (D3: the engine README unchanged; the dated records unchanged, US1 scenario 3)
- [X] T010 [US1] Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass; `just test-one tests/test_committed_files.py -q` passes (the module's 8 tests and the 4 new cases)

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T011 Run quickstart step 5 on a clean checkout of the branch, about 36 minutes: `just test` to a log, recording the pytest line (2,829 expected: 2,825 and the 4 cases; no `skipped`), the type check at 0 errors and every isolated run; then `just full-test` to a log, in the subshell the box gives (the main checkout's `.envrc` sourced from the main checkout's directory, `AWS_PROFILE=noaa`, `CSIS_CONFIG_ROOT` set to the reference), recording its result and its legs (SC-004). Record that `git diff --stat develop -- '*golden*'` is empty and that `git diff --name-only develop` lists no `pyproject.toml`, `uv.lock` or `.bumpversion*` file (FR-004, FR-006), and that `git diff develop -- packages/engine/src` changes only the comment above the skip and T020's lines in `_commit_staged` (FR-004). Measure the budget again and add an "Actual" column to the plan's budget table, with a reason for any figure outside its range
- [X] T012 Walk the quickstart on the final code and record each result: step 0; step 1 (`false claims: 0`); step 2 (`4 passed`, exit 0); step 3 again (`2 failed, 2 passed`, the file put back, `cmp` equal, then `4 passed`); step 4 (the guide's paragraph read); step 5 (T011's runs). Step 1's count on today's code is T003's record
- [X] T013 Run `/speckit-converge 022` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found. If any appended task changes code, tests or documents, run T011 and T012 again on the final code and record both runs again (the definition of done, condition 3: the acceptance is run at the end)
- [X] T014 Bring the specification's files up to date: the status line of `specs/022-ignored-tree-statement/spec.md`, and row 022 of `specs/README.md` (its State, Branch, Tasks, Converged and Last converge check), with the date
- [X] T015 **The operator's word**: commit and push the branch
- [X] T016 The branch's CI passes on every job
- [X] T017 **The operator's word**: back up the workspace file, then squash-merge `feature/022-ignored-tree-statement` into `develop`, keeping the branch (`git flow feature finish ... --squash --keep --push`, or the manual fallback), the message the outcome, then `---`, then the plan as it ended, then the trailer. `git diff develop feature/022-ignored-tree-statement` is empty; the workspace file compares equal to its backup
- [X] T018 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [X] T019 The definition of done (constitution 1.4.0): every task checked and recorded (condition 1); the converge condition met (T013, condition 2); the quickstart walked (T012, condition 3); squash-merged (T017, condition 4); condition 5 recorded: the plan names no release, the operator chose none of its own (Clarification "A"), and the next system release, whenever it comes, carries it, the fix of Clarification Q4 (T020) with it; the test is in `tests/`, which no package ships. Then `spec.md`'s status line and row 022 of `specs/README.md` say **complete**, with the date (condition 6)

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (T003 needs today's code: it runs
  before T007 and T008).
- **US2** (Phase 3) before **US1** (Phase 4), as the plan's delivery
  order says: T004, then T020 (added: case 4 needs it), then T005 (it
  needs the cases), then T006.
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

## Phase 6: Convergence

- [X] T021 Name to `git commit` each tree git knows (staged changes or files it tracks) in `_commit_staged` of `packages/engine/src/cs_image_system/engine/meta_state.py`, not only the trees with staged changes, so the run-local files an older tree tracked still leave the index when nothing else under `generated/` changed; prove it with a case in `tests/test_committed_files.py`, per FR-004 (contradicts)
- [X] T022 Correct `packages/system/README.md:1029-1031` and `:1347-1348`, which say a gitignored path or `generated/` leaves `meta_state_commit` `null`: with one tree ignored the other is committed; list both in the plan's Principle X section, per US1 scenario 3, Constitution X (partial)
- [X] T023 Qualify "never staged" for files ignored inside a tree that is not ignored with "unless git already tracks them", in `docs/OPERATIONS.md` and wherever the specification's documents and the test module's docstring repeat it, per FR-001, SC-002 (partial)
- [X] T024 Make `specs/022-ignored-tree-statement/spec.md`'s "Advances" line say the commit changes in one place (Clarification Q4) instead of "The commit itself does not change", per Clarification Q4 (contradicts)
- [X] T025 Make `specs/022-ignored-tree-statement/data-model.md`'s opening agree with its Rules on what the commit now does, per Clarification Q4 (contradicts)
- [X] T026 Make this file's **Tests** note say that case 4 failed on the code as it was and needed T020, per T004's record (contradicts)
- [X] T027 Update `specs/022-ignored-tree-statement/plan.md`'s Principle VII row to the source's growth from D4 and its tree to research R1 to R10, per Constitution VII (contradicts)
- [X] T028 Make `_ignored_tree_commit`'s docstring in `tests/test_committed_files.py` say it returns the paths the HEAD commit changed, not the paths HEAD holds, per Constitution X (contradicts)
