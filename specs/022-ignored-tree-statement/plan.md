# Implementation Plan: The guide's sentence on a gitignored tree is true, and the skip it describes is tested

**Branch**: `feature/022-ignored-tree-statement` (started from
`develop` when implementation starts) | **Date**: 2026-12-08 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from
`specs/022-ignored-tree-statement/spec.md`

## Summary

The operations guide's `--commit` section (`docs/OPERATIONS.md:1481`)
explains how a run treats a tree the configuration repository ignores.
Its example is false: "this repository ignores the fixture's
`generated/`". The comment above the check in
`packages/engine/src/cs_image_system/engine/meta_state.py:712-713`
repeats it. Neither this repository nor any fixture ignores a
`generated/` tree, nor did either in the public history (research R1).

The fix corrects the two statements:

- The guide describes the case itself, with an ignore line as its
  example (D2). It says the starters commit both trees, that nothing is
  committed when both are ignored, and that files ignored inside a tree
  that is not itself ignored are never staged unless git already
  tracks them, with no warning (FR-001, Clarifications).
- The comment says the same and keeps why the check exists (FR-002).

Four new cases in `tests/test_committed_files.py` (D1) prove what the
guide states. They cover one folder ignored, both ignored, neither,
and files inside ignored ([data model](data-model.md)). Each runs in a
git repository made in `tmp_path`. The first two are seen to fail
without the skip (research R4).

The fourth case failed on the code as it was: a tree holding nothing git
knows made the commit fail at `git commit` (research R10). On the
operator's answer (Clarification Q4) the commit now names only the trees
git knows (those with staged changes or files it tracks). Nothing else
in its behaviour changes (FR-004). No version moves, and nothing is
released (Clarifications).

## Technical Context

**Language/Version**: Python 3.13 (the workspace's
`requires-python = ">=3.13"`)

**Primary Dependencies**: none added. The test drives git through
`subprocess`, as the module's other tests do.

**Storage**: none

**Testing**:

- pytest through `just test`. Four cases in
  `tests/test_committed_files.py`, which runs in the main run (the
  root's `testpaths`).
- The quickstart checks them with `just test-one`. It shows them
  failing without the skip on a working copy of `meta_state.py`, put
  back from a copy kept aside.

**Target Platform**: wherever the tests run: a developer's machine, an
agent's worktree, CI, and a release's full proof

**Project Type**: one document, one source comment, a few lines of the
commit's code (D4), and one test module's new cases

**Performance Goals**: none. Each case makes one small repository and
one commit, as the module's other tests do.

**Constraints**:

- the commit's behaviour unchanged, including its warning's text, but
  for the trees it names to `git commit` (Clarification Q4;
  [contract](contracts/commit-ignored-trees.md));
- the goldens byte for byte (FR-004, SC-004);
- the test asserts no wording (Constitution, Principle IX);
- no version moves; no repository other than this one changes
  (FR-006).

**Scale/Scope**:

- one paragraph of the guide;
- one comment of three lines in the engine;
- in the same file, the commit's last steps name only the trees git
  knows (those with staged changes or files it tracks) (Clarification
  Q4);
- four cases and a line of the module docstring in one test file.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves the operator and an adopting team who read the guide, and developers and agents who read the engine (the spec names them). "Advances (GOALS.md)": none, with the reason: it corrects how a capability is described | Pass |
| II. Acceptance is executable | `just test` carries the four cases; the quickstart's steps each end in an exit code or a count; `just full-test` passes on the branch | Pass |
| III. Nothing irreversible by default | Nothing is run against a cloud, planned, applied or destroyed. Step 3 puts `meta_state.py` back from a kept copy and proves it with `cmp` | Pass |
| IV. The emission is the contract with the past | The emission is untouched; the goldens cannot move (SC-004) | Pass |
| V. Public by construction | The commit's scans and refusals are unchanged; the test's repositories hold nothing secret and live in `tmp_path` | Pass |
| VI. Layers and no interference | No import changes; each case's repository is its own | Pass |
| VII. Budget, subtraction | Below: the source grows by the comment's line and the few lines of D4; one test module grows by five cases | Pass |
| VIII. One source per fact | The guide alone gains the sentence on files ignored inside a tree; the engine README's true account stays as it is (D3) | Pass |
| IX. Tests guard behaviour | The cases assert what the commit holds, whether one was made, and which trees a warning names, never the warning's words; two are seen to fail without the skip | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `6f223b3c`, 2026-12-08 (research R8). Lines
are counted by `wc -l` over the tracked `.py` files. The first
implementation task measures them again at the start commit.

| Measure | Today | Expected | Actual | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 49,597 | -1 to +8 | 49,606 (+9) | the comment above the skip, reworded (+1); the commit naming only the trees git knows, with its comment (+8, Clarification Q4 and its refinement at convergence, T021). One line above the range: the refinement added the second list (`named`) and two comment lines the first estimate did not foresee |
| Test lines (`tests`, `packages/*/tests`) | 53,038 | +40 to +90 | 53,127 (+89) | four cases in `tests/test_committed_files.py`, two small helpers, the module docstring's lines, and the run-local case of T021 |
| Tests (`just test`'s count) | 2,825 | +4 | 2,830 (+5) | the four cases, and the run-local case T021 added to guard its refinement |
| Workspace packages | 16 | 16 | 16 | none |
| Contract protocol members | unchanged | 0 | 0 | none |
| Dependencies | unchanged | unchanged | unchanged | none |

### Statements this change makes false (Principle X)

This change makes no true statement false. The fix of D4 makes none
false either: the guide's account of `--commit`, the engine README's
(`packages/engine/README.md:414-420`, "`None` when nothing changed"),
`docs/DESCRIPTION.md:156` and `packages/base/README.md:1773` say the
commit stages and commits the two trees by pathspec, which stays true
(checked 2026-12-08). It corrects four statements that were false
already:

- `docs/OPERATIONS.md:1481`, the `--commit` section: "(this repository
  ignores the fixture's `generated/`)" (FR-001).
- `packages/engine/src/cs_image_system/engine/meta_state.py:712-713`,
  the comment above the skip: "(this repo ignores the fixture's
  generated/)" (FR-002).
- `packages/system/README.md:1029-1031`, `--commit` versus
  `--no-commit`: "a gitignored path is skipped with a warning and
  `meta_state_commit` stays `null`", and `:1347-1348`, the silent
  behaviour: "over a gitignored `generated/` logs a warning and reports
  `meta_state_commit: null`". With one tree ignored, the other is
  committed and the commit's sha reported; `null` comes only when both
  are ignored or nothing changed (found at convergence, US1 scenario 3).

The same README's options table (`packages/system/README.md:120`, "a
gitignored path, is skipped with a warning, never an error") stays true
and is unchanged.

The module docstring of `tests/test_committed_files.py` lists what the
module proves. It gains the ignored-tree cases.

These are not changed, because they stay true or are records
(research R2):

- the warning's own text (`meta_state.py:718`);
- `packages/engine/README.md:735` and `:1500`;
- `docs/INCIDENTS.md:2709` and `:2716`, the dated record of 2026-09-02.

## Decisions in this plan

Each is the operator's to change; the default stands unless said. The
operator took all three defaults on 2026-12-08, each asked on its own
(the records of [tasks.md](tasks.md)).

- **D1. Where the test goes** (research R5). **Default: four cases in
  `tests/test_committed_files.py`.** That module is about what a
  configuration tree commits and what it keeps out of git, and it
  already drives `commit_meta_state` in a repository made in
  `tmp_path`. Its docstring gains what the cases prove. Alternatives: a
  new module of its own; `packages/engine/tests`, whose tests make no
  git repository today.
- **D2. The guide's example** (R6). **Default: an ignore line, not a
  repository** ("a configuration repository whose `.gitignore` covers
  `meta-state/` or `generated/`, a line `generated/`, say"). It is true
  by construction and names no repository or fixture. Alternative: no
  example, only the description.
- **D3. The engine README** (R6). **Default: unchanged.** Its account
  of the skip is true, and the sentence on files ignored inside a tree
  is the guide's alone (Principle VIII). Alternative: the README gains
  the same sentence.

- **D4. The commit's failure on a tree git knows nothing of** (research
  R10), asked when case 4 found it during implementation. **The
  operator: fix it in 022.** After staging, the commit names to
  `git commit` only the trees git knows (those with staged changes or
  files it tracks), and makes no commit when none has staged changes (as
  first built it named only the trees with staged changes; convergence
  refined it, research R10). Alternatives: keep 022 to its words and
  give the failure a specification of its own; drop the guide's sentence
  and case 4 until then.

Fixed by the spec, not a decision:

- the skip gets a test with the four cases (Clarifications);
- the guide covers files ignored inside a tree (Clarifications);
- no version moves, and there is no release of its own
  (Clarifications).

## Project Structure

### Documentation (this feature)

```text
specs/022-ignored-tree-statement/
├── spec.md
├── plan.md                    # this file
├── research.md                # R1-R10
├── data-model.md              # the trees, the ignore states, the four cases
├── quickstart.md              # the proof
├── contracts/
│   └── commit-ignored-trees.md   # what a --commit run commits when a tree is ignored
├── checklists/requirements.md
└── tasks.md                   # /speckit-tasks
```

### Source Code (repository root)

```text
docs/OPERATIONS.md                                     # the --commit section's paragraph (FR-001, D2)
packages/engine/src/cs_image_system/engine/meta_state.py   # the comment above the skip (FR-002); _commit_staged names only changed trees (D4)
tests/test_committed_files.py                          # four cases and the docstring (FR-005, D1)
```

**Structure Decision**: no new module, command or function. The code
the comment sits above does not change; `_commit_staged`'s last steps
do (D4).

## Delivery order

1. On `feature/022-ignored-tree-statement`, in a worktree of its own:
   measure the budget at the start commit, and walk quickstart step 1
   (`false claims: 2`).
2. The four cases. Cases 1 to 3 pass on today's code, because the
   behaviour exists; case 4 failed, and the fix of D4 makes it pass.
   Then quickstart step 3: without the skip, cases 1 and 2 fail, and
   the file is put back.
3. The guide's paragraph (D2) and the comment (Principle X). Then step
   1's box again (`false claims: 0`), the documentation tests and lint.
4. `just test` and `just full-test` on the clean checkout (quickstart
   step 5).
5. `/speckit-converge` with an independent reader. Then the merge, on
   the operator's word.

## Complexity Tracking

No principle is broken, and nothing is added that needs a
justification beyond the budget's reasons.

## Definition of done (constitution 1.4.0)

`/speckit-tasks` ends the task list with these, each with a record
(condition 1: every task checked, each with its record):

1. `/speckit-converge` after the last implementation task, and every
   task it appends done (condition 2).
2. The quickstart walked on the final code, each result recorded
   (condition 3).
3. The squash-merge of `feature/022-ignored-tree-statement` into
   `develop`, the branch kept (condition 4).
4. This plan names no release. Condition 5 then prefers one where
   possible, and asks the records to say why none is cut. The record
   says that the operator chose none of its own (Clarifications), and
   that the next system release, whenever it comes, carries it, the
   fix of D4 with it.
5. `spec.md`'s status line and row 022 of `specs/README.md` say
   **complete**, with the date (condition 6).
