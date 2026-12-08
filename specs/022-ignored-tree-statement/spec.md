# Feature Specification: The guide's sentence on a gitignored tree is true, and the skip it describes is tested

**Feature Directory**: `specs/022-ignored-tree-statement`

**Feature Branch**: `feature/022-ignored-tree-statement`
(to be created from `develop` when implementation starts)

**Created**: 2026-12-08

**Status**: In progress, 2026-12-08 ([tasks](tasks.md), 24 of 28
tasks): implemented, proven and converged on the branch
`feature/022-ignored-tree-statement`, committed and pushed. The guide and the source comment
are true, the four cases pass and fail without the skip, and the commit
no longer fails on a tree holding nothing git knows (Clarification Q4).
`just test` and `just full-test` (12 legs) passed on the final code.
The branch's CI, the merge and the definition of done follow, the
merge on the operator's word.

Given its tasks the same day (19, then 20 with T020, then 28 with
convergence's eight): the proof first (User Story 2), then the
corrections (User Story 1), as the plan's delivery order says.

Planned the same day ([plan](plan.md)). The four cases go into the
existing test module for what a tree commits; the guide's example is an
ignore line, not a repository; the engine README stays. These are the
plan's three decisions (D1 to D3); the operator took each default,
asked one at a time, the same day.

Clarified the same day, its three questions answered
(Clarifications):

- the skip gets a test, with four cases;
- the guide also says that files ignored inside a tree are never
  staged, with no warning;
- done at the merge, with no release of its own.

Drafted the same day.

**Input**: User description: "spec the OPERATIONS.md generated/ fix"
(the operator, 2026-12-08). The fix corrects `docs/OPERATIONS.md`,
whose `--commit` section says "this repository ignores the fixture's
`generated/`". The statement was found false during specification
021's converge run.

**Users served**:

- the operator, and an adopting team, who read the operations guide to
  learn what a `--commit` run puts in their configuration repository's
  history and what it leaves out;
- developers and agents who read the engine's source, where the same
  claim stands as a comment.

**Advances (GOALS.md)**: none. It corrects how the guide and one source
comment describe the commit that serves "Meta-workflow" (the generated
IaC committed back to the configuration repository). The commit itself
changes in one place only: it no longer fails on a tree holding nothing
git knows (Clarification Q4). The correction is Constitution, Principle
X.

## Clarifications

### Session 2026-12-08

- Q: Should spec 022 add a test that proves a `--commit` run leaves out
  a tree the repository ignores, or only correct the two false
  statements? → A: add the test. It covers one tree ignored, both
  ignored and neither, and is seen to fail once without the skip (the
  operator, "A"; User Story 2, FR-005).
- Q: When a repository ignores the files inside `generated/` but not
  the folder itself (a `.gitignore` line such as `generated/*`), should
  the guide say what a `--commit` run does with them? → A: yes, in one
  sentence: files the repository ignores inside a committed tree are
  never staged, and no warning names them. The test gains a case that
  proves it (the operator, "A"; FR-001, FR-005).
- Q: Is spec 022 done once it is merged, or must a system release
  carry it first? → A: done at the merge, once `just test` and
  `just full-test` pass, with no release of its own. The next system
  release carries it, and 022 does not track that release (the
  operator, "A"; FR-006).
- Q: The fourth case found that a `--commit` run fails at `git commit`
  ("pathspec ... did not match any file(s) known to git") when one tree
  exists but holds nothing git knows: only files the repository
  ignores (a line `generated/*`, or `*.tf` over a tree of `.tf` files),
  or an empty `meta-state/`. How should 022 handle it? → A: fix it in
  022. The commit names only the trees with staged changes; case 4 then
       passes as written (the operator, during implementation; FR-004).
       Refined at convergence (research R10): the commit names the trees
       git knows (those with staged changes or files it tracks), so a
       tracked tree with nothing staged is still named and the run-local
       files set aside under it still leave the index.

## Why

A run with `--commit` makes one commit in the configuration repository.
It stages `meta-state/` and the run's `generated/` tree. When the
repository's ignore rules cover one of those trees, the run leaves that
tree out and warns, because staging an ignored path would fail. This
was found live on 2026-09-02, at the first successful bake's commit
(`docs/INCIDENTS.md`, "Three small gaps of the first live runs"), when
this repository's fixture was still the live configuration tree.

The guide explains this with an example that is not true:

> A gitignored tree (this repository ignores the fixture's
> `generated/`) is skipped with a warning; a root outside a git
> repository skips the commit.

The same claim stands in the comment above the check in the engine's
source (`packages/engine/src/cs_image_system/engine/meta_state.py`,
lines 712 to 714). Measured on 2026-12-08:

| What was checked | Result |
| --- | --- |
| Every `.gitignore` this repository has ever committed, for `generated` (`git log -S generated -- .gitignore`) | none, back to the first public commit (`74e8fd7c`, 2026-09-16) |
| `git check-ignore --no-index` on a file under the `generated/` of the frozen fixture, the core fixture and the complete example | not ignored, all three |
| The starters' `.gitignore` (`docs/examples/_skeleton/.gitignore`) | says `generated/` itself is committed |
| The reference configuration, the AWS family, the Google Cloud family, the Okta plugin | none ignores a `generated/` tree; each tracks one (74, 71, 44 and 87 files) |
| The engine's README (`packages/engine/README.md`, line 735 and its list of warnings) | describes the skip correctly, with no example |
| A test that runs the commit with an ignored tree | none, under `tests/` or `packages/*/tests` |

A reader who trusts the example expects a run against this repository's
fixture to leave its `generated/` out of `git status` and out of any
commit. Neither happens. Since no test guards the skip, the corrected
sentence could also go false again unseen.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The guide says what a gitignored tree is, truly (Priority: P1)

An operator or an adopting team reads the guide's `--commit` section
to decide whether their configuration repository should ignore
`generated/`, or to understand a warning a run printed. The section
says which trees the commit stages and what happens when the
repository ignores one of them. It cites no example that is false.

**Why this priority**: this is the defect. The guide is what an
operator reads, and the false example points at a repository and a
fixture that behave the other way.

**Independent Test**: read the corrected section and the corrected
source comment, and search the repository's documents, READMEs, source
and tests, with line wraps undone, for any claim that this repository
or a fixture ignores a `generated/` tree: none is found.

**Acceptance Scenarios**:

1. **Given** the guide's `--commit` section, **When** a reader looks
   for what a gitignored tree is, **Then** it is described with a true
   example or with none: a configuration repository whose ignore rules
   cover `meta-state/` or the run's `generated/` tree.
2. **Given** the engine's source, **When** a developer reads the
   comment above the skip, **Then** it gives the same true account and
   keeps the history of why the skip exists.
3. **Given** the whole repository, **When** it is searched as in the
   Independent Test, **Then** the only statements left about an ignored
   tree describe the case truly. The dated records in
   `docs/INCIDENTS.md` stay as written, since they say what was true on
   their date.

---

### User Story 2 - The skip the guide promises is proven (Priority: P2)

A developer changes the commit's code later. If the skip of an ignored
tree breaks, a test fails, before the guide's sentence and the engine
README's account go false.

**Why this priority**: the guide and the engine README both promise
the skip, and no test proves it. A corrected statement that nothing
guards can go false again unseen (Constitution, Principle IX: tests
guard behaviour). The operator chose the test (Clarifications). It is
P2 because the correction in Story 1 stands without it.

**Independent Test**: in a git repository made in the test's own
temporary directory, holding a configuration root with both a
`meta-state/` and a `generated/` tree, ignore one tree and run the
meta-state commit. Then ignore both and run it again.

**Acceptance Scenarios**:

1. **Given** a repository whose ignore rules cover the run's
   `generated/` tree, **When** the meta-state commit runs, **Then** the
   commit holds `meta-state/` and nothing under `generated/`, and a
   warning names the tree it left out.
2. **Given** a repository whose ignore rules cover both trees, **When**
   the meta-state commit runs, **Then** no commit is made, and a
   warning names each tree.
3. **Given** a repository that ignores neither tree, **When** the
   meta-state commit runs, **Then** both trees are committed, as today.
4. **Given** a repository that ignores the files inside `generated/`
   but not the folder itself, **When** the meta-state commit runs,
   **Then** the commit holds none of those files, and no warning names
   the tree.

---

### Edge Cases

- **Both trees ignored.** The run commits nothing. That is not an
  error. The guide says so (FR-001).
- **A root outside a git repository.** The commit is skipped with a
  warning, as today. The guide's account of this stays.
- **Files ignored inside a tree that is not itself ignored** (for
  example a `.gitignore` line `generated/*`). The run's check looks only
  at the folder, so it gives no warning. Git leaves those files out of
  the staging: the folder is not ignored, and staging it stages none of
  its files. When the tree then holds no file git knows, the commit
  itself failed until this specification: it named the tree to
  `git commit`, which refuses such a pathspec (found by case 4,
  2026-12-08). The commit now names only the trees git knows (those with
  staged changes or files it tracks) (Clarification Q4). The guide says
  in one sentence that such files are never staged unless git already
  tracks them, and the test proves it (Clarifications).
- **The incident record of 2026-09-02.** It stays as written: it was
  true of the live tree of that day. The corrected guide does not
  repeat it as a description of today.
- **The families' and the reference's documents.** None repeats the
  claim (checked 2026-12-08: 0 matches in each of the four
  repositories). They need no change.

## Requirements *(mandatory)*

### Functional Requirements

**The statements**

- **FR-001**: The guide's `--commit` section MUST describe a gitignored
  tree without claiming that this repository, or any fixture, ignores a
  `generated/` tree. It describes the case itself: a configuration
  repository whose ignore rules cover `meta-state/` or the run's
  `generated/` tree. It gives a true example or none. It says what the
  run does then: it leaves that tree out of the commit with a warning,
  and commits nothing when both trees are ignored. It also says that
  the starters commit both trees, so the case arises only where a
  repository chose to ignore one. One more sentence covers files the
  repository ignores inside a tree it does not ignore: they are never
  staged unless git already tracks them, and no warning names them
  (Clarifications).
- **FR-002**: The comment above the skip in the engine's source MUST
  make the same correction. It MAY keep the history (the skip was found
  live at the first successful bake's commit). It MUST NOT say that any
  repository ignores a fixture's `generated/`.
- **FR-003**: A search of the repository's documents, READMEs, source,
  tests and the Justfile, with line wraps undone, MUST find no other
  statement that this repository or a fixture ignores a `generated/`
  tree. The specifications under `specs/` and the dated records in
  `docs/INCIDENTS.md` are excluded, as is the retired material, which
  is never read.

**The behaviour**

- **FR-004**: The commit's behaviour MUST stay as it is: which trees it
  stages, the skip of an ignored tree and its warning, the skip of a
  root outside a git repository, the commit's message and its refusals.
  One thing changes (Clarification Q4): the commit names to `git commit`
  only the trees git knows (those with staged changes or files it
  tracks), so a tree holding nothing git knows no longer fails it; with
  no tree changed, nothing is committed. Every test that passes today
  passes with no change. The shared golden and the core golden: 0 files
  changed (Constitution, Principle IV).
- **FR-005**: A test MUST prove the skip (User Story 2). It runs in a
  git repository made in its own temporary directory, never in a
  committed fixture. Its four cases are User Story 2's four scenarios.
  It asserts what the commit holds, whether a commit was made, and
  whether a warning names each left-out tree. It asserts no wording
  (Constitution, Principle IX). The test is seen to fail when
  the skip is taken out, and to pass with it.

**Releases**

- **FR-006**: No kit, terraform library or contract version moves. The
  change to the engine is a comment and the fix of Clarification Q4,
  which ship with the system's own version, and the test is new, so the
  system's next release carries both, whenever it comes, and is not
  one of this specification's tasks. The specification is done at the
  merge, once SC-001 to SC-004 hold, with no release of its own
  (Clarifications). The fix of Clarification Q4 reaches users with that
  next system release.

### Key Entities

- **Meta-state commit**: the one commit a `--commit` run makes in the
  configuration repository. It stages `meta-state/` and the run's
  `generated/` tree, by path.
- **Gitignored tree**: one of those two trees, when the configuration
  repository's ignore rules cover it. The commit leaves it out with a
  warning.
- **The operations guide**: `docs/OPERATIONS.md`, the operator's
  reference for running the system. Its `--commit` section holds the
  false example.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The search of FR-003 finds 0 statements that this
  repository or a fixture ignores a `generated/` tree. Today it finds 2:
  the guide's sentence and the source comment.
- **SC-002**: The guide's `--commit` section describes a gitignored
  tree in a way that is true of every repository checked: this one, the
  reference configuration, the AWS family, the Google Cloud family and
  the Okta plugin, which commit their `generated/`.
- **SC-003**: The new test passes. It is seen to fail at least once
  when the skip is taken out, which proves it guards the skip. Its
  fourth case is seen to fail on the code before the fix of
  Clarification Q4.
- **SC-004**: `just test` and `just full-test` pass on a clean
  checkout. The shared golden and the core golden: 0 files changed.

## Assumptions

- The facts in "Why" were measured on 2026-12-08, on `develop` at
  `593edc4a`, and in the four sibling repositories at that day's
  checkouts.
- The skip gets a test (User Story 2, FR-005): the operator's answer
  (Clarifications).
- The specification is done at the merge, with no release of its own:
  the operator's answer (Clarifications).
- The engine README's account of the skip is true and stays.
- The patch-only rule holds. Only the system's own version moves, and
  only when it is next released.
- Commits, merges and releases are the operator's, on the operator's
  word.
