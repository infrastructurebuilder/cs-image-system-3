# Implementation Plan: A release's walk waits until what it published can be installed

**Branch**: `feature/015-testpypi-race` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/015-testpypi-race/spec.md`

## Summary

One question, asked one way: "can the installer, asked afresh, install
this now?" `scripts/index-knows` gains that mode (`--installable`), which
asks `uv` to resolve the requirement without installing it, from the
index form every install of a release uses, with no cached page. The
release-take asks it of the umbrella with every extra
(`cs-image-system[all]==<version>`, which pins every package the release
published and every family it pins) until it answers yes twice in a
row, within the sixty minutes it already waits, before it runs the take.
CI's isolated runs count an SDK library's version as published only when
the same mode says so, and otherwise test this checkout's build, as for
any unpublished version, saying which. The take (the skeleton's recipe,
which every starter and the reference configuration carry) retries its
install within a shorter bound and prints the installer's own reason
when it gives up (research R1 to R6).

## Technical Context

**Language/Version**: Python 3.13 (the scripts); bash (the take recipe)
**Primary Dependencies**: none new; `uv` (already every install's tool)
**Storage**: none
**Testing**: pytest through `just test`: the release family's stubbed
shell for the release-take; `tests/test_isolated_run.py` with a stubbed
answer; `tests/test_take_recipe.py`, which runs the skeleton's recipe
under a stand-in `uv`; a test of `index-knows --installable` under a
stand-in `uv`
**Target Platform**: the operator's machine (the release), GitHub's
runners (CI), any machine that takes a release (the take)
**Project Type**: the release tooling and the starters' skeleton
**Performance Goals**: none; an ask is a few seconds, every thirty
**Constraints**: no new release script (003's FR-016 stands); nothing
retries a step that changed something (FR-008); no package's code
changes, so no version moves
**Scale/Scope**: four files of the release tooling and the skeleton's
take; their tests; the documents that advise a rerun by hand

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | 003's SC-008: a release walk with no step by hand | Pass |
| II. Acceptance is executable | The wait, the choice and the retry rehearsed under stand-ins in `just test`; the next release is the whole proof (SC-001) | Pass |
| III. Nothing irreversible by default | Only installs are waited on or retried; a push, a tag, a commit or an upload never is (FR-008) | Pass |
| IV. The emission is the contract with the past | No emission changes | Pass |
| V. Public by construction | No secret; the index addresses are public | Pass |
| VI. Layers and no interference | No package's code changes; the skeleton's recipe stays the starters' own | Pass |
| VII. Budget, subtraction | Below; the umbrella-listed wait is replaced, not added to | Pass |
| VIII. One source per fact | "Installable" is one mode of `index-knows`, used by the release-take and the isolated runs; the take, in another repository, uses the same `uv` form and is tested in the skeleton (FR-007) | Pass, reasoned |
| IX. Tests guard behaviour | The tests assert the commands asked, the order, the exit, the names a message carries | Pass |
| X. What a change makes false | The documents' advice to rerun by hand; listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `39996c1a`, 2026-12-02.

| Measure | Today | Expected | Actual (T017, 2026-12-02) | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 51,546 | 0 | 51,546 (0) | none |
| Release tooling (003's R17 set) | 5,076 (re-measured at `39996c1a`; 5,074 was misread) | +30 to +60 | 5,322 (+246), after convergence | outside the range: `isolated-run` +100 (the listed-but-not-installable choice, a refused end named, and, at convergence, the install's own fallback retried until no pin it names is left, so several libraries published at once do not race), `release.py` +53 (the two-in-a-row wait, a line per new reason, the refusal naming the last real reason, and `wait-installable` shared with the starters' job), `index-knows` +57 (the mode, uv's exits and wordings told apart, `--color never`, the index form read from its one owner), `release-watch` +13 (its own verdict), the Justfile +12 (`wait-installable`, the comments), `publish.yml` +11 (the starters wait) |
| The skeleton's take | (its recipe) | +8 to +15 | +27 | outside the range: the retry, a progress line every interval naming uv's last line, overrides read only as plain numbers, the scratch file removed on an interrupt (review findings) |
| Test lines | 48,697 | +80 to +160 | 49,445 (+748), after convergence | outside the range: the mode under a stand-in uv with uv's real wordings, the wait's sequences and refusals and the shared wait, the watcher's verdicts, the isolated run's choices, refusals and install fallback with two libraries at once, the starters' wait run from the workflow file, the take's retry, progress, bound and interrupt |

### Statements this change makes false (Principle X)

- `docs/OPERATIONS.md` (~2591, ~3951) and `docs/DAILY_DRIVER.md`
  (~1292): a run that fails right after a release is rerun by hand; the
  release walk's description of what the release-take waits for.
- The skeleton's `CI_SETUP.md` or README where the take's failure is
  explained, if it says "the index did not answer" alone.
- `scripts/release.py`'s and `scripts/isolated-run`'s docstrings on what
  counts as published.
- The Justfile's comments and `[doc]` strings for `release-take` and
  `release-watch` (added at implementation: they said the wait and the
  watcher check that TestPyPI lists the umbrella).

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

- **D1. What the release-take asks** (research R2). **Default:
  `cs-image-system[all]==<version>`**, which pins every package the
  release published and every family it pins exactly, asked until it
  resolves **twice in a row**, thirty seconds apart (two answers guard
  against one cache node answering ahead of another), within the sixty
  minutes it already waits. Alternative: the take's own extras, read
  from the reference (`just extras`).
- **D2. What CI does with a version listed but not installable**
  (research R4). **Default: test this checkout's build**, as for any
  unpublished version, and say so; CI stays as fast as today.
  Alternative: wait within a bound (up to ten minutes) for the published
  one.
- **D3. The take's own retry** (research R5). **Default: every thirty
  seconds for ten minutes**, then fail with the installer's last lines.
  The reference and the starters carry it from their next refresh
  (`init-config --force`); until then the release-take's wait (D1) is
  what keeps the take from racing.
- **D4. Versions**: none move (no package's code changes).

## Project Structure

### Documentation (this feature)

```text
specs/015-testpypi-race/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R6
├── data-model.md        # the release's package set, installable, the bounds
├── quickstart.md        # the proof
├── contracts/
│   └── installable.md   # index-knows --installable, and who asks it
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
scripts/index-knows                     # --installable <requirement>...: uv resolves, afresh, no install
scripts/release.py                      # wait_listed -> the installable wait (D1)
scripts/isolated-run                    # published only when installable (D2)
docs/examples/_skeleton/Justfile        # the take: bounded retry, the installer's reason (D3)
tests/test_index_knows.py (new)         # the mode under a stand-in uv
tests/test_release_script.py            # the wait
tests/test_isolated_run.py              # the choice
tests/test_take_recipe.py               # the retry and the reason
docs/OPERATIONS.md, docs/DAILY_DRIVER.md, docs/INCIDENTS.md
```

**Structure Decision**: no new script (003's FR-016): the one rule is a
mode of the script the release family already uses to ask the index.

## Delivery order

1. Tests first: the mode (resolves, does not, the index unanswered); the
   release-take's wait (listed but not installable, then installable
   twice; the bound, naming the package and uv's reason); the isolated
   run's choice (listed, not installable: the build); the take's retry
   and its reason. Seen to fail.
2. `index-knows --installable`; the release-take's wait; the isolated
   run's choice; the skeleton's take.
3. The documents.
4. `just test`; converge; merge.
5. The next release (SC-001): its walk with no step by hand.

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| The release tooling +246 lines and its tests +748, against +30 to +60 and +80 to +160 | Each review and the converge run found a way the race could still need a hand: uv telling a no from an unreachable index from a refusal; an old end of the range that cannot take the build's place; an install meeting a cache node behind the one asked, for several libraries at once; the final release's starters racing their own CI; the index form written three times | Each left out is a rerun by hand on some release, which SC-001 and 003's SC-008 forbid |
| Two answers in a row before the take | One cache node can answer ahead of another (2026-12-02: the page listed a version the installer, a minute later, could not find) | One answer is what failed |

## Definition of done (constitution 1.3.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/015-testpypi-race` into `develop`, the
   branch kept.
4. The next release's walk (`just release-take patch`, then `just
   release-watch`) with no step done by hand (SC-001; 003's SC-008).
5. `spec.md`'s status line and row 015 of `specs/README.md` say
   **complete**, with the date.
