# Implementation Plan: A test's copy of a fixture leaves a run's private output behind

**Branch**: `feature/021-fixture-copy-leaves-private-out` (started from
`develop` when implementation starts) | **Date**: 2026-12-08 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from
`specs/021-fixture-copy-leaves-private-out/spec.md`

## Summary

The system's test kit copies a fixture with `copy_fixture`
(`packages/system/src/cs_image_system/system/testing/run.py:71`), which
leaves out `generated`, `meta-state`, `.git` and `.DS_Store` and copies
everything else, a run's output included. The fix widens that list, in
the one call that makes every test's copy ([data model](data-model.md)):

- `_private` (a verbose load's dump, `materialize`'s mirror, a
  `state rm`'s backup; FR-001);
- `.tofu-plugin-cache`, `*.tfstate` and `*.tfstate.*`, the other output
  the system writes inside a configuration root that no repository
  commits (FR-002, research R2).

The first five names come from the engine's own list for its dry-run
copy, `LEFT_OUT_OF_THE_COPY`, so the two copies agree on them by
construction (R4, D1). A new test makes a fixture in its own temporary
directory with each of the four names this specification adds at its
top and in a subdirectory (and the two it already left out, at its
top), and asserts that the copy holds exactly the fixture's other files
(FR-004, D2). The copy's descriptions and the provider guide's table
say what it leaves out (FR-005, D3). No version moves and nothing is
released (Clarification "A"); the families receive it with the next
system release.

## Technical Context

**Language/Version**: Python 3.13 (the workspace's
`requires-python = ">=3.13"`)

**Primary Dependencies**: none added. `shutil` (standard library)
copies; the test kit already depends on the engine.

**Storage**: none

**Testing**: pytest through `just test`. One new file,
`packages/system/tests/test_fixture_copy.py`, in the root's
`testpaths` and in `test-core`'s isolated run. The quickstart
reproduces the failure of 2026-12-08 with `just test-one`.

**Target Platform**: wherever the tests run: a developer's machine, an
agent's worktree, CI, a release's full proof, and the families' own
suites

**Project Type**: the system package's test kit (one function), one
comment in the engine, one test file, two docstrings, one document

**Performance Goals**: none; the copy skips more, so it can only be
faster

**Constraints**:

- every copy of a committed fixture is the same, file for file
  (FR-003, research R3);
- the goldens byte for byte (FR-003, SC-003);
- `copy_fixture`'s call, its arguments and what it returns unchanged
  ([contract](contracts/fixture-copy.md));
- no version moves; no repository other than this one changes
  (FR-006).

**Scale/Scope**:

- one function and its docstring in the test kit;
- one comment at the engine's constant;
- one new test file;
- `copy_config`'s docstring and one row of the provider guide.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves developers, agents and the operator who run the acceptance tests, and provider authors (the spec names them). "Advances (GOALS.md)": none, with the reason: it hardens the tests | Pass |
| II. Acceptance is executable | `just test` carries the new test; the quickstart's steps each end in an exit code or a count; `just full-test` passes on the branch | Pass |
| III. Nothing irreversible by default | Nothing is run against a cloud, planned, applied or destroyed. The quickstart removes the one file it wrote, by name | Pass |
| IV. The emission is the contract with the past | The emission is untouched; the goldens cannot move (SC-003) | Pass |
| V. Public by construction | Nothing new is written to a configuration repository; a test copy stops carrying `_private/`'s plaintexts, if a run ever left any | Pass |
| VI. Layers and no interference | The system's test kit imports an engine constant; the system already depends on the engine, so no direction changes. A stray in one fixture no longer changes another test's result | Pass |
| VII. Budget, subtraction | Below: the source grows by a few lines; one test file | Pass |
| VIII. One source per fact | The five names both copies leave out come from one constant (D1); the documents say what the copy leaves out without listing the names (D3) | Pass |
| IX. Tests guard behaviour | The test asserts which files a copy holds, the copy's behaviour; it asserts no wording | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `596ce301`, 2026-12-08 (research R8). Lines
are counted by `wc -l` over the tracked `.py` files. The first
implementation task measures them again at the start commit.

| Measure | Today | Expected | Actual | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 49,586 | +3 to +10 | 49,597 (+11) | the list built from the engine's constant with three names added, an import, the docstring's sentence, the constant's comment. Actual one line above the range: converge's T020 gave each kind in the constant's comment its own reason, one line longer |
| Test lines (`tests`, `packages/*/tests`) | 52,962 | +30 to +60 | 53,038 (+76) | one test file: a small fixture made in `tmp_path`, each of the four names this specification adds at two depths, one assertion over the copy's files. Actual above the range: the file is 75 lines, because it holds a second case (a clean fixture copied file for file, added by the first analysis, U1), the module's docstring and the SPDX header; `copy_config`'s docstring gained 1 line |
| Tests (`just test`'s count) | 2,823 | +1 to +3 | 2,825 (+2) | the copy's test, perhaps parametrised over the two depths. Actual: two cases, not parametrised |
| Workspace packages | 16 | 16 | 16 | none |
| Contract protocol members | unchanged | 0 | 0 | none |
| Dependencies | unchanged | unchanged | unchanged | none |

Actual measured 2026-12-08 in the worktree after converge's tasks
(T020 to T025), by the same method, counting the new, not yet
committed test file (T011, run again under T013).

### Statements this change makes false (Principle X)

- `packages/system/src/cs_image_system/system/testing/run.py`:
  `copy_fixture`'s docstring ("without any generated output or
  meta-state") and the comment above its `copytree` (the ignore list
  "keeps a copy so" of generated output and meta-state only). Both say
  the copy holds none of a run's output.
- `tests/harness.py:141`: `copy_config`'s docstring, "(without any
  generated output)".
- `docs/WRITING_A_PROVIDER.md:238`: the test kit's table says "A
  private copy of the fixture". Not false, but it is where a provider
  author reads what the copy is: it gains "with none of a run's output"
  (D3).
- `packages/engine/src/cs_image_system/engine/commands/emission.py:90`:
  `LEFT_OUT_OF_THE_COPY` gains a comment that the test kit's copy
  builds on it, so narrowing it is seen to change both copies.
- Not changed, because they stay true or are records:
  - the repository's `.gitignore` comment on `_private/`;
  - the families' harness docstrings ("the kit's copy");
  - `docs/OPERATIONS.md:2170` and `packages/system/README.md:338`
    (the dry run's own copy);
  - specification 020's quickstart, step 2, which says a dump in the
    frozen fixture would fail the verbose load's test: true when it was
    walked, and the specifications already written are records.

## Decisions in this plan

Each is the operator's to change; the default stands unless said. The
operator was asked each, one at a time, on 2026-12-08.

**Decided 2026-12-08**: the operator took every default, each asked on
its own: D1 "A", D2 "A", D3 "A".

- **D1. Where the names come from** (research R4). **Default: the
  engine's `LEFT_OUT_OF_THE_COPY` plus the test kit's own three names**
  (`meta-state`, `*.tfstate`, `*.tfstate.*`), each with its reason in a
  comment; the engine's constant gains a comment saying the test copy
  builds on it. Alternative: a list of the test kit's own, naming all
  eight, which must then agree with the engine's on five of them by
  hand.
- **D2. Where the test goes** (R5). **Default: a new file,
  `packages/system/tests/test_fixture_copy.py`,** beside the package
  the copy belongs to. Alternative: a case in
  `tests/test_config_loading.py`, beside the test that failed.
- **D3. The provider guide** (R6). **Default: the test kit's table row
  for `Run` gains "with none of a run's output",** naming no names (the
  list is the code's, Principle VIII). Alternative: leave the guide as
  it is, since nothing in it is false.

Fixed by the spec, not a decision: no version moves, and there is no
release of its own (Clarification "A"); the copy leaves out the
names R2 found (Clarification "B").

## Project Structure

### Documentation (this feature)

```text
specs/021-fixture-copy-leaves-private-out/
├── spec.md
├── plan.md                    # this file
├── research.md                # R1-R9
├── data-model.md              # the leave-out list
├── quickstart.md              # the proof
├── contracts/
│   └── fixture-copy.md        # copy_fixture: call, what the copy holds, who receives it
├── checklists/requirements.md
└── tasks.md                   # /speckit-tasks
```

### Source Code (repository root)

```text
packages/system/src/cs_image_system/system/testing/run.py   # copy_fixture: the list (D1); docstring and comment
packages/engine/src/cs_image_system/engine/commands/emission.py   # a comment at LEFT_OUT_OF_THE_COPY (D1)
packages/system/tests/test_fixture_copy.py                  # new: the copy leaves every listed name out (D2)
tests/harness.py                                            # copy_config's docstring
docs/WRITING_A_PROVIDER.md                                  # the test kit's table, the Run row (D3)
```

**Structure Decision**: no new module, command or function. The
change stays inside the one copy every test makes.

## Delivery order

1. On `feature/021-fixture-copy-leaves-private-out`, in a worktree of
   its own: measure the budget at the start commit; walk quickstart
   step 1 (the failure reproduced, `exit 1`).
2. The new test, seen to fail (the copy holds `_private/`, the provider
   cache and the state files today).
3. The copy's list (D1) and the engine's comment. Then quickstart step
   2 (the failing test passes with the stray in place; `just test`
   passes with it) and step 3 (the stray removed).
4. The docstrings and the guide (Principle X).
5. `just test` and `just full-test` on the clean checkout (quickstart
   step 4), and the families' check (step 5).
6. `/speckit-converge` with an independent reader, then the merge, on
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
3. The squash-merge of `feature/021-fixture-copy-leaves-private-out`
   into `develop`, the branch kept (condition 4).
4. This plan names no release. Condition 5 then prefers one where
   possible and asks the records to say why none is cut: the record
   says the operator chose none of its own (Clarification "A", "done at
   the merge") and names the next system release, whenever it comes,
   as the one that carries it.
5. `spec.md`'s status line and row 021 of `specs/README.md` say
   **complete**, with the date (condition 6).
