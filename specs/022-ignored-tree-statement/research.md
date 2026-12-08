# Research: The guide's sentence on a gitignored tree is true, and the skip it describes is tested

All findings were made on `develop` at `6f223b3c`, 2026-12-08. They
come from reading the code, from the commands named, and from probes
of git 2.50.1 in throwaway repositories under the session's scratchpad.
No question was left open.

## R1. The false statement, and where it came from

- **Finding**: `docs/OPERATIONS.md:1481`, in the `--commit` section,
  says: "A gitignored tree (this repository ignores the fixture's
  `generated/`) is skipped with a warning". The comment above the check
  in `packages/engine/src/cs_image_system/engine/meta_state.py:712-714`
  says the same: "A repo may gitignore a tree (this repo ignores the
  fixture's generated/)".
- **Finding**: neither claim is true, nor was it at any point in the
  public history:
  - `git log -S generated -- .gitignore` finds no commit. The history
    begins at `74e8fd7c`, 2026-09-16.
  - `git check-ignore --no-index` reports a file under `generated/` as
    not ignored in the frozen fixture (`tests/fixtures/config`), the
    core fixture (`packages/system/tests/fixture`) and the complete
    example (`docs/examples/complete`).
  - The starters' `.gitignore` (`docs/examples/_skeleton/.gitignore`,
    lines 26 and 27) says `generated/` itself is committed.
  - The reference configuration, the AWS family, the Google Cloud
    family and the Okta plugin ignore no `generated/` tree. They track
    74, 71, 44 and 87 files under one.
- **Finding**: the skip was added after the first successful bake's
  commit failed on 2026-09-02 (`docs/INCIDENTS.md`, "Three small gaps
  of the first live runs"). That was before the public history began,
  when the fixture was still the live configuration tree. The
  parenthetical describes that tree, not any tree of today.
- **Decision**: correct both statements (FR-001, FR-002). Keep the
  history in the comment, because it says why the check exists.
- **Alternatives considered**: deleting the guide's sentence (it
  describes real behaviour an operator can meet, so it stays, corrected);
  adding a `generated/` ignore rule to make the example true (it would
  change what this repository's tests and runs show, for the sake of a
  sentence).

## R2. Every statement about an ignored tree

- **Finding**: a search of the tracked documents, READMEs, Python
  files, YAML, TOML and the Justfile, outside `ATTIC/` and `specs/`,
  with line wraps undone, for "ignores the fixture", "gitignored tree",
  "ignored tree", "is gitignored" and "this repo(sitory) ignores" finds
  seven passages:

  | Where | What it says | Verdict |
  | --- | --- | --- |
  | `docs/OPERATIONS.md:1481` | this repository ignores the fixture's `generated/` | **false**, FR-001 |
  | `meta_state.py:712-713` (comment) | this repo ignores the fixture's generated/ | **false**, FR-002 |
  | `meta_state.py:718` (the warning) | `Meta-state commit: <path> is gitignored here; not committing it` | true, unchanged |
  | `packages/engine/README.md:735` | a gitignored tree is skipped with a warning | true, unchanged |
  | `packages/engine/README.md:1500` | lists that warning | true, unchanged |
  | `docs/INCIDENTS.md:2709` and `:2716` | the incident of 2026-09-02 and its fix | a dated record, unchanged |

- **Finding**: `git grep` for the same phrases finds 0 in the
  reference configuration, the AWS family, the Google Cloud family and
  the Okta plugin.
- **Decision**: the two false statements are the whole correction.
  SC-001's search (quickstart step 1) is this search, and it must find
  0 of the false kind afterwards.

## R3. What the commit does, case by case

`commit_meta_state` (`meta_state.py:692`) takes `meta-state/` and the
run's `generated/` tree. It skips each tree that does not exist or that
`git check-ignore` reports ignored, warning for the second. It returns
`None` when no tree is left. Otherwise `_commit_staged`
(`meta_state.py:730`) lists what `git add -A --dry-run` would add, scans
it, stages it by pathspec and commits those paths only. It returns
`None` with an info line ("nothing changed") when nothing was staged.

| The repository's ignore rules | What the commit holds | Warning |
| --- | --- | --- |
| neither tree ignored | both trees' changes | none |
| `generated/` ignored (the folder) | `meta-state/` only | one, naming the `generated/` path |
| both folders ignored | no commit (`None`) | one per tree |
| files inside `generated/` ignored, the folder not (`generated/*`, or a pattern such as `*.tf`) | `meta-state/` only; none of the ignored files | **none** |

- **Finding (probe)**: `git check-ignore -q generated` with the line
  `generated/*` reports the folder *not* ignored. `git add -A --dry-run
  -- meta-state generated` then exits 0 and lists only the
  `meta-state/` file. The same holds with the line `*.tf`. With the
  `meta-state/` tree absent, the `generated/` pathspec alone also exits
  0 and lists nothing.
- **Decision**: the guide says so in one sentence (Clarifications,
  FR-001), and the test proves it (FR-005, case 4). Making the run warn
  about ignored files inside a tree would be a new behaviour, which the
  specification does not ask for.
- **Correction (2026-12-08, during implementation)**: this probe ran
  only `git add --dry-run`. The whole commit, run by case 4, failed
  where the tree held nothing git knows: R10.

## R4. What fails without the skip

- **Finding (probe)**: with the line `generated/` in the repository's
  `.gitignore`, `git add -A --dry-run -- meta-state generated` prints
  "The following paths are ignored by one of your .gitignore files:
  generated" and exits 1. `_commit_staged` runs that command with
  `check=True`, so without the skip the commit raises
  `subprocess.CalledProcessError`. That is the failure of 2026-09-02.
- **Decision**: the test's cases 1 and 2 (one folder ignored, both
  ignored) fail without the skip. Taking the skip out is a one-time
  check during implementation (quickstart step 3). It is made on a copy
  of the file kept aside, the file is put back from that copy, and
  `cmp` proves it is back. It is not a test that edits the code under
  test.

## R5. Where the test goes, and how it reads the warning

- **Finding**: `tests/test_committed_files.py` is the module for "what
  a configuration tree commits and what it keeps out of git". It
  already makes a git repository in `tmp_path`, with an identity of its
  own (`t@example.org`), and calls `commit_meta_state(repo, generated,
  run_id, lifecycles, dry_run=True)` directly (line 99). It has 181
  lines and 8 tests and runs in `just test`'s main run (the root
  `testpaths`).
- **Finding**: the module's logger is `logging.getLogger(__name__)`
  (`meta_state.py:73`), and `tests/test_emit_by_reference.py:195`
  already reads the commit's warnings through `caplog`. A test can
  assert that a WARNING record from `cs_image_system.engine.meta_state`
  holds the left-out tree's path, and that no WARNING record names the
  tree in case 4, without asserting the message's words
  (Constitution, Principle IX).
- **Decision (D1)**: the four cases go into
  `tests/test_committed_files.py`, and its module docstring gains what
  they prove.
- **Alternatives considered**: a new module (another file for four
  cases of what the existing module is about);
  `packages/engine/tests` (the engine's own tests hold no git
  repository today, and every other commit test is in `tests/`).

## R6. What the guide says, and in how many places

- **Finding**: the operator reads the guide (`docs/OPERATIONS.md`,
  `--commit`). The engine README's line 735 lists the commit's uses of
  git, and line 1500 lists its warnings. Both are true, and neither
  holds the false example.
- **Decision (D2)**: the guide describes the case itself and gives as
  its example the ignore line, not a repository: "a configuration
  repository whose `.gitignore` covers `meta-state/` or `generated/`
  (a line `generated/`, say)". An ignore line is true by construction,
  and the guide names no repository or fixture. The guide then says
  that the starters commit both trees, so the case arises only where a
  repository chose to ignore one. It also says that nothing is
  committed when both are ignored, and that files ignored inside a tree
  that is not itself ignored are never staged unless git already tracks
  them, with no warning.
- **Decision (D3)**: the engine README stays as it is. Its account is
  true, and the further sentence on files inside a tree is the guide's
  alone (Constitution, Principle VIII: one source per fact; the guide is
  where an operator reads what a run commits).
- **Alternatives considered**: no example at all (D2; the ignore line
  makes the case concrete at no risk); the same sentence in the README
  (D3; a second place to keep true).

## R7. Versions and the release

- **Finding**: the engine ships with the system's own version. The
  change to it is a comment and the fix of R10. The test is in
  `tests/`, which no package ships.
- **Decision**: no version moves, and there is no release of its own
  (Clarifications). `git diff --name-only develop` at the end lists no
  `pyproject.toml`, `uv.lock` or `.bumpversion*` file.

## R8. The budget's baseline

Measured at `6f223b3c` with `git ls-files` and `wc -l`:

- source lines (`packages/*/src`, `src`): 49,597;
- test lines (`tests`, `packages/*/tests`): 53,038;
- tests: 2,825, the full suite's count in specification 021's last
  `just test`, on the code `develop` now holds;
- workspace packages: 16.

## R9. Running the full test from a worktree

- **Finding**: specification 021's quickstart was corrected (its T025)
  after its full test was found to need the operator's cloud sessions.
  The `preflight` gate reads the reference's runtime sessions
  (`Justfile`, lines 540 to 544), and the reference loads with the
  operator's identity.
- **Decision**: quickstart step 5 runs `just full-test` in a subshell.
  The subshell sources the main checkout's `.envrc` from the main
  checkout's directory, with `AWS_PROFILE=noaa` and `CSIS_CONFIG_ROOT`
  set to the reference. Every other step needs no cloud and no
  credential.

## R10. A tree holding nothing git knows (found during implementation)

- **Finding**: case 4 failed on the code as it was, at `git commit`
  ("pathspec ... did not match any file(s) known to git"), not at
  `git add`. `_commit_staged` named both trees to `git commit`, and git
  refuses a pathspec that matches no file in the index or `HEAD`.
- **Finding (probe, 2026-12-08, the commit itself, git 2.50.1)**: the
  commit failed when one tree had staged changes and the other existed
  but held nothing git knows:
  - `generated/*` ignored, nothing under `generated/` tracked: failed;
  - `*.tf` ignored, `generated/` holding only `.tf` files: failed;
  - no ignore line, `meta-state/` an empty folder: failed;
  - `*.tf` ignored with a lock file beside the `.tf` file, or
    `generated/*` ignored with one file under it tracked from before:
    committed.
- **Decision (D4, the operator: Clarification Q4)**: after staging,
  the commit names to `git commit` only the trees with staged changes
  (`git diff --cached --quiet -- <tree>`), and makes no commit when
  none has. That replaces the check of the whole index, so files an
  operator staged by hand elsewhere no longer carry a run with no
  changes of its own on to `git commit`. Case 4 passes as written.
- **Refinement (convergence, finding F2)**: naming only the trees with
  staged changes broke one case. A partial commit records the
  working-tree state of the paths it names, and the run-local files an
  older tree tracked leave the index only because the commit names
  `generated/` while they are set aside; with nothing else staged there,
  `generated/` was no longer named and they stayed tracked (probe: all
  three still tracked; on `develop`'s code, none). The commit now names
  the trees git knows (those with staged changes or files it tracks)
  (`git ls-files --error-unmatch -- <tree>`), which drops only a tree
  git knows nothing of. A test proves the run-local case
  (`test_a_run_commit_drops_tracked_run_local_files_when_only_the_records_changed`);
  the six probes above all commit.
- **Alternatives considered**: a specification of its own for the
  failure, with 022 kept to its words; dropping the guide's sentence and
  case 4 until then.
