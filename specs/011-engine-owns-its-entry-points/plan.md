# Implementation Plan: The engine declares its own plugin and modules, not the kit

**Branch**: `feature/011-engine-owns-its-entry-points` | **Date**: 2026-11-28 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/011-engine-owns-its-entry-points/spec.md`

**Users served**: a plugin author (primary); operators and an adopting
team.

## Summary

Move two declarations and one directory from the kit to the engine, and
make a tree's take carry the change. The approach, decided in
[research.md](research.md):

1. The base plugin's entry point and the modules entry point leave
   `packages/base/pyproject.toml` for `packages/engine/pyproject.toml`,
   their names unchanged. The module directory
   (`tfmodules/bootstrap_github`, three files) moves with `git mv`, its
   content byte for byte (R1).
2. The kit's version moves by its third number and the engine pins the
   new one (R6).
3. The judgement of a module copy gains one rule: an unedited copy whose
   stamp names another plugin than the one that ships the module now is
   refreshed. Without it a take leaves the stamp as it is, because the
   module's content did not change (R3). This is the one place where the
   plan does more than the specification expected.
4. A qualified version-checker word that nobody registers is refused,
   naming the form that is registered and the bare word (R5, FR-006).
   Today such a word passes validation with its version unchecked.
5. The kit alone is proven by an isolated run of its own (R7, decision
   D1).
6. The statements the move makes false are corrected, and the reminder
   is closed.

## Technical Context

**Language/Version**: Python 3.13 (`requires-python = ">=3.13"`)

**Primary Dependencies**: uv (workspace, build, environments),
hatchling (build backend), pydantic 2, typer, bump-my-version, just.

**Storage**: files only: package metadata, package data (three `.tf`
files), and a tree's module copies with their stamps.

**Testing**: pytest through `just`. `just test` is the acceptance tests
(lint, type check with zero errors, tests, the isolated runs).

**Target Platform**: a developer's local machine (macOS or Linux) and
the CI runner image.

**Project Type**: a command-line tool with a plugin system, built as a
uv workspace of 18 packages and the top-level package.

**Performance Goals**: the new isolated run adds under a minute to
`just test` (estimate).

**Constraints**:

- The shared golden, the core's golden and the docker family's golden do
  not move (FR-005, Constitution IV). No file in any of them names the
  namespace, the stamp or the module (R9).
- The module's files do not change, so its content hash does not.
- No alias is kept for the old qualified form (Clarifications).
- No contract protocol member changes. One docstring in the contract is
  corrected, so the contract's third number moves too.
- No Google Cloud cycle is needed: no Google Cloud code changes.
- Nothing is committed or pushed unless the operator asks. The reference
  configuration's take is the operator's.

**Scale/Scope**: two entry points, three module files, six source
files, six documents, one recipe and one CI step.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | Check | Result |
| --- | --- | --- |
| I. Purpose first | The spec names a plugin author, operators and an adopting team. | Pass |
| II. Acceptance is executable | Each story ends in a recipe or a test that passes or fails ([quickstart.md](quickstart.md)). The kit alone is a run of its own, which fails when its tests did not run. | Pass |
| III. Nothing irreversible by default | No apply is involved. A take changes one stamp file in a tree and commits it there. | Pass |
| IV. The emission is the contract with the past | No golden moves; the acceptance tests prove it at the end. | Pass |
| V. Public by construction | No new fixture data. The public-safety gate runs unchanged. | Pass |
| VI. Layers and no interference | This is the principle's own repair: the kit stops declaring the engine's code. A test holds it. | Pass |
| VII. A budget | Stated below. | Pass |
| VIII. One source per fact | No count is added to a document. The quickstart names no file count. | Pass |
| IX. Tests guard behaviour or architecture | The one repository-level test added holds Principle VI (the kit declares only itself). No test asserts a message's wording. | Pass |
| X. What a change makes false | Listed below. | Pass |

**Re-check after design**: passes. Two statements of the specification
did not match what research found; the operator had them corrected
(decision D3), and Complexity Tracking keeps the reasons.

## Budget

Measured on `develop` (`f54035a2`) on 2026-11-28: lines of tracked
`*.py` under `packages/*/src` and `src`; lines of tracked `*.py` under
`tests` and `packages/*/tests`, fixtures and goldens left out; the tests
are those the day's `just test` collected.

| Measure | Today | Expected | Actual, 2026-11-29 | Reason for any growth |
| --- | --- | --- | --- | --- |
| Workspace packages | 18 | 0 | 18 (0) | none |
| Source lines | 51,076 | +25 to +60 | 51,120 (+44) | The rule for a moved module in the judgement of a copy, and the refusal of a qualified checker word nobody registers |
| Test lines | 38,116 | +70 to +140 | 38,232 (+116) | A test for each new behaviour (below) |
| Tests | 2,552 | +6 to +10 | 2,562 (+10) | The kit declares only itself; the base plugin and the module found once, from the engine; a moved module's copy refreshed, an edited one refused, a named one left; the old qualified word refused |
| Contract protocol members | 0 change | 0 | 0 | none |

Outside the method: the `Justfile` gains one recipe (`test-kit-alone`)
and `.github/workflows/ci.yml` one step in an existing job (D1). The
three module files move; they are not Python.

## What the change makes false

Each is corrected in the same work (Principle X):

- [packages/base/README.md](../../packages/base/README.md): the kit
  declares the base plugin "so that the registrations carry the
  namespace `base`", and its modules entry point names the modules it
  ships.
- [packages/engine/README.md](../../packages/engine/README.md): both
  declarations "are declared by the kit's distribution", a stamp "names
  `base`", and the link to the module under `../base/src/`.
- [docs/DESIGN.md](../../docs/DESIGN.md): the base plugin "stays
  declared in the kit", and so does the modules entry point.
- `packages/base/src/cs_image_system/base/registry.py`: the comment on
  `CORE_NAMESPACE` says it is what `base` registers through its entry
  point. The constant stays (R2); the comment is corrected.
- `packages/contract/src/cs_image_system/contract/modules.py`: its
  docstring says the core's modules are `base`'s.
- `packages/engine/src/cs_image_system/engine/loader.py` and
  `modules.py`: a docstring and a comment that give `base` as the core's
  own namespace.
- The comments beside the two entry points in
  `packages/base/pyproject.toml`, which leave with them.
- [REMINDERS.md](../../REMINDERS.md): "Base's two entry points move to
  the engine" is closed and moved to the past reminders (FR-009).
- Two tests pin the present state and change with it:
  `tests/test_registration_namespaces.py` (the base plugin's derived
  namespace) and `tests/test_module_sources.py` (the modules by
  namespace).
- This specification: two of its statements, corrected under decision
  D3.

## Decisions

Three were the operator's. All three were taken as their defaults on
2026-11-28 ("take the defaults for 011"), and the plan is written to
them.

- **D1. How the kit alone is proven.** Taken: a recipe
  `test-kit-alone`, an isolated run that installs the kit and only what
  it declares and loads every entry point it declares; it joins
  `just test` and CI's `core-alone` job, as the other isolated runs do.
  It is the story's own independent test, run on every change. The
  alternative is a test in the ordinary suite that reads the kit's
  declarations and holds each to the kit's own packages: cheaper, and it
  never installs the kit alone.
- **D2. Where the release's note for trees is written (FR-008).** This
  project has no release-notes file. Taken: one
  paragraph in [docs/DAILY_DRIVER.md](../../docs/DAILY_DRIVER.md), where
  taking a release is described, and the take's own line (`take: refresh
  tfmodules/bootstrap_github/`, with the same in its commit's message),
  which every tree sees.
- **D3. Two statements of the specification that research
  contradicted.** Taken: the specification's words are corrected (its
  Clarifications, session 2026-11-28), with no change of behaviour
  beyond item 3 of the Summary. They were:
  - "Why" and the first assumption say stage 112's take refreshes an
    unedited copy by itself and that the move does not change it. A take
    refreshes only what the release changed, and this module's content
    does not change, so the plan adds the rule of R3.
  - The second edge case says a tree with no copy of `bootstrap_github`
    gains none. A take adds every module an installed plugin ships that
    the tree lacks, and has since stage 112; the move changes nothing
    about that.

Decided by research, not put to the operator: `CORE_NAMESPACE` stays
`base` for the kit's own models that no plugin registers (R2), and the
old qualified word is refused by a general rule, with no table of moved
names (R5).

## Project Structure

### Documentation (this feature)

```text
specs/011-engine-owns-its-entry-points/
├── plan.md              # This file
├── research.md          # Phase 0: R1 to R9
├── data-model.md        # Phase 1: the declarations, a stamp, the judgement of a copy
├── quickstart.md        # Phase 1: the acceptance, step by step
├── contracts/
│   └── declarations-and-take.md
└── tasks.md             # /speckit-tasks, not this command
```

### Source Code (repository root)

```text
packages/base/pyproject.toml                      # two entry points leave; version, third number
packages/base/src/cs_image_system/base/
├── tfmodules/bootstrap_github/                   # leaves (git mv)
└── registry.py                                   # one comment
packages/engine/pyproject.toml                    # two entry points arrive; pins the new kit
packages/engine/src/cs_image_system/engine/
├── tfmodules/bootstrap_github/                   # arrives, byte for byte
├── modules.py                                    # the rule for a moved module; the note names the plugin
├── commands/validate.py                          # a qualified checker word nobody registers is refused
└── loader.py                                     # one docstring
packages/system/src/cs_image_system/system/starters.py   # the listing a take reads passes the owner
packages/contract/src/cs_image_system/contract/modules.py # one docstring; the contract's third number
Justfile                                          # test-kit-alone, joined to test (D1)
.github/workflows/ci.yml                          # one step in core-alone (D1)
packages/base/tests/                              # the kit declares only itself
tests/                                            # the tests named under "What the change makes false", and the new ones
docs/, packages/*/README.md, REMINDERS.md         # the corrections
```

**Structure Decision**: the workspace layout is kept. The module
directory takes the same place in the engine's package that it had in
the kit's (`cs_image_system/engine/tfmodules`), so the engine's entry
point reads `cs_image_system.engine:tfmodules`. The engine's package has
no `__init__.py`, and a directory under it is still found as package
data (checked, R1).

## Order of work

Each phase ends in a command that passes or fails. `/speckit-tasks`
breaks these down.

| Phase | Delivers | Serves | Done when |
| --- | --- | --- | --- |
| A. Before | The measures above re-taken on the branch; the tests that pin the present state named. | Principle VII | The figures are recorded. |
| B. The move | The two entry points and the module directory in the engine; the kit's and the contract's third numbers; the engine's pin; the two pinned tests changed. | Story 1; FR-001 to FR-003, FR-007, FR-008 | The base plugin and `bootstrap_github` are each found once, from the engine; `just test-one tests/test_golden.py` passes. |
| C. The kit alone | The test that the kit declares only itself; `test-kit-alone`; its place in `just test` and in CI (D1). | Story 1; SC-001 | `just test-kit-alone` passes with no skip. |
| D. A tree's take | The rule for a moved module, in the one judgement both the listing and the writing use; the note that names the plugin. | Story 2; FR-004; SC-002 | A fixture tree's copy stamped `plugin: base` is listed as `refresh` and re-stamped; an edited one is refused; a named one is left. |
| E. The old word | The refusal of a qualified checker word nobody registers. | Story 3; FR-006 | An executable written `type: base/executable` fails validation, naming `engine/executable` and `executable`. |
| F. The statements | Every correction listed above; the reminder closed; the release's note (D2). | FR-008, FR-009 | The documentation tests pass. |
| G. Proof | [quickstart.md](quickstart.md), then `just test`. | all | Every step passes; no golden moved. |

The release that carries this changes the SDK and what a take does, so
it should be proven in full (`just release ... --full`). The reference
configuration's take and its drift check (story 2, scenario 4) follow
that release and are the operator's.

## Complexity Tracking

No constitution principle is violated. Two places where the plan
departed from the specification's first words are recorded here. The
operator took decision D3's default, so the specification now says
both; the rows stay as the reasons.

| Item | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| The judgement of a module copy gains a rule, although the specification assumed the take needs no change | A copy whose content is the release's is judged `current`, so the take neither lists nor re-stamps it; the reference's stamp still names release 0.1.9 after four later takes (R3) | Leaving it fails FR-004 and SC-002. Re-stamping every unchanged copy at every take would change a file in every tree at every release |
| A tree with no copy of the module gains one at its take, although an edge case says it gains none | A take adds every module an installed plugin ships that the tree lacks; the module ships with a package every install holds | Withholding one module from trees that lack it needs a rule of its own, for no user's benefit |
