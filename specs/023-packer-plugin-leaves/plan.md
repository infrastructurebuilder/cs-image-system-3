# Implementation Plan: The Packer image builder is installed from its own releases, and this repository holds no copy of it

**Branch**: `feature/023-packer-plugin-leaves` (made from `develop` at
`cb776580`, 2026-12-10; not pushed) | **Date**: 2026-12-10 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from
`specs/023-packer-plugin-leaves/spec.md`

## Summary

The Packer image builder now lives, is tested and is released in its
own repository (0.2.0 on TestPyPI). This repository still holds a copy
in `packages/packer-plugin` and publishes it with every system
release, on the system's 0.1.x line. The change removes the copy and
installs the plugin from its own releases:

- **An extra.** The umbrella gains `cs-image-system[packer]`, also in
  `all`, naming the plugin by `>=0.2,<0.3`, taken from TestPyPI
  (Clarification Q1; research R1, R2). A default install no longer
  carries it. The table of words and extras maps the plugin's four
  words to `packer`, so `validate` names the extra when it is missing.
  The starters' copy of the table, the quickstart and the operations
  guide say the same (FR-001a; R3).
- **The suite keeps baking through Packer.** `just init` syncs the
  extra into this repository's environment, from TestPyPI, so the
  golden, the docker bake legs and the modification tests run as
  before (Clarification Q2; R4). Two isolated runs that reach the
  plugin install it with the one install form's index options (R5).
- **The plugin's own proofs leave.** Of the eleven cases the plugin's
  repository carried (its research R7), seven leave whole, three keep
  the part that is not the plugin's, and one stays (D3; R7).
- **The release.** The package is no longer a workspace member, so the
  release neither builds nor publishes it. The release pins the
  plugin's range exactly at its tag and puts it back after, as for the
  families, through a second list in `scripts/with-released-families`
  (D2; R4).
- **The reference configuration** gets the Packer words in its own
  copy of the table, on its `develop`, before it takes the release
  (FR-010, D6). The release is `0.1.23.dev1`, with the full proof
  (D5).

## Technical Context

**Language/Version**: Python 3.13 (the workspace's
`requires-python = ">=3.13"`)

**Primary Dependencies**: `cs-image-system-packer-plugin>=0.2,<0.3`
from TestPyPI, in place of the workspace member. Nothing else is
added.

**Storage**: none

**Testing**:

- pytest through `just test`, under the existing strict session (a run
  that skips anything fails);
- the isolated runs of `just test` (`test-core`, the docker legs);
- `just full-test` for the docker bake legs and the release's proof;
- the quickstart's boxes, each ending in its check.

**Target Platform**: wherever the acceptance tests run (a developer's
machine, an agent's worktree, CI, the release's proof), and an
operator's `uv tool install`

**Project Type**: a workspace member's removal; one module of the
umbrella (`src/cs_image_system/extras.py`); two scripts
(`scripts/with-released-families`, `scripts/isolated-run`,
`scripts/dev-pin-resolves`); the
manifests, the Justfile, the starters' Justfile, tests and documents

**Performance Goals**: none

**Constraints**:

- the emission unchanged: the golden does not move, or each moved file
  is read (Principle IV, FR-006);
- the words, the older keys and their notes unchanged;
- nothing skipped for the plugin's absence (SC-002);
- the families, the Okta plugin and the starter tree untouched; the
  reference configuration touched only by D6 and the take (spec,
  Assumptions);
- no cloud bake (spec, Assumptions);
- TestPyPI only; patch-only versions.

**Scale/Scope**: one package removed (1,482 source lines, 100 test
lines); about 40 files edited (R8); no new module or command.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1
design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves the operators and an adopting team, the plugin's author, the operator who releases, and developers here (the spec names them). Advances "Be entirely plugin-based" | Pass |
| II. Acceptance is executable | `just test` and `just full-test`; the quickstart's boxes each end in a count or an exit; the release and the reference's drift check (step 6) | Pass |
| III. Nothing irreversible by default | Nothing is planned, applied or destroyed in a cloud. The package's history stays in this repository and in the plugin's kept branch. The release is the operator's word, as always | Pass |
| IV. The emission is the contract with the past | The golden is expected not to move (R1); if it moves, each moved file is read before it is taken | Pass |
| V. Public by construction | Nothing secret is added; the gates are unchanged | Pass |
| VI. Layers and no interference | The core loses a package and imports none of the plugin; the plugin keeps its declared surface and its own version, and is loaded through its entry point as every plugin is | Pass |
| VII. Budget, subtraction | Below: the source shrinks by about 1,470 lines and the workspace by one package | Pass |
| VIII. One source per fact | The builder's fields are documented in the plugin's own `docs/CONFIGURATION.md`; this repository's section 6 links it and keeps only the system's part (FR-007). The table of words has one owner, `extras.py`; its two copies are held to it (the starters' by a test, the reference's by its drift check) | Pass |
| IX. Tests guard behaviour | New cases assert what an install holds, what `validate` refuses and with which extra named, what the probes print, and what an isolated run installs from where; never wording. The order of the extras is asserted as behaviour: the install line and the starters' recipe print it (D1; the operator, 2026-12-11, "A8: keep the order assertions") | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes. The design adds no module or
command; the second list in `with-released-families` (D2) and the
index rule of `isolated-run` (D4) are the only new logic.

### Budget (Principle VII)

Measured on `develop` at `cb776580`, 2026-12-10 (research R11). Lines
are counted by `wc -l` over the tracked `.py` files. The first
implementation task measures them again at the start commit.

| Measure | Today | Expected | Actual | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 50,362 | -1,482 + (5 to 20) | 48,889 (-1,473), inside | the package leaves; `extras.py` gains the extra, its eight rows and its docstring's lines |
| Test lines (`tests`, `packages/*/tests`) | 53,969 | -100, then -150 to -300, then +60 to +120 | 53,911 (-58: 192 added, 250 removed, 100 of them the package's), outside: R7's cases took fewer lines than estimated, and the comments and docstrings T033 rewrote grew | the package's tests and R7's cases leave; the Packer row of the `validate` case, the order assertions, the probes' second list, the isolated run's index rule |
| Tests (`just test`'s count) | 2,895 (spec 018's last record) | about -6, within -20 to 0 | 2,884 (-11), inside | the package's six functions and R7's six whole functions leave (rows 8 and 9 are one function; row 1's has two parameters); about six cases are added (T009 two, T013 one, T028 three or more, the dev-pin case) |
| Workspace packages | 15 | 14 | 14 | the package leaves (corrected 2026-12-11 from 16 and 15: the first count took `packages/__pycache__` for a package) |
| Contract protocol members | unchanged | 0 | 0 | none |
| Dependencies | the umbrella names the plugin `==0.1.22.dev1` by default | the plugin by `>=0.2,<0.3` in the `packer` extra and `all`; the docker plugin's `test` extra by the same range | as expected; and, not planned, the kit (`cs-image-system-base`) 0.2.12 to 0.2.13 and the terraform libraries 0.2.8 to 0.2.9 with every exact pin on them | the move itself; the two SDK bumps because T032 changed the READMEs their wheels carry (the operator, "bump the two SDK lines") |

The scripts (`scripts/with-released-families`, `scripts/isolated-run`)
are outside the measure; each grows by a few lines (D2, D4).

### Statements this change makes false (Principle X)

Each is corrected in the change. Line numbers are at `cb776580`.

- **The default install carries the plugin.** `pyproject.toml`'s
  comment above `[project.optional-dependencies]` (the extras are the
  providers); `src/cs_image_system/extras.py`'s module docstring ("for
  the extras whose plugins are in this workspace (`docker`)", the list
  of extras); `docs/OPERATIONS.md:3330-3342`, the installs and what
  each extra adds; `docs/PLUGINS.md:30`; `docs/DAILY_DRIVER.md:104-160`
  where it lists the extras.
- **"The always-installed plugins" include Packer.** `Justfile:315-325`
  (`test-core`'s comment and its suites), `docs/OPERATIONS.md:3660`
  (`test-core`'s row: "a plain install"),
  `docs/WRITING_A_PROVIDER.md:377`.
- **The order of the extras.** `docs/examples/_skeleton/Justfile:304`
  ("in the order aws,gcloud,docker,okta"), and the same comment in the
  reference configuration's copy (D6).
- **The quickstart's and the starters' installs.**
  `docs/QUICKSTART.md:44` (`[docker]`), the first box of each starter's
  README (`docs/examples/complete/README.md:123`,
  `standard-aws/README.md:95`, `standard-aws-posix/README.md:123`,
  `standard-gce/README.md:90`): each bakes through Packer and gains
  `packer`. The bumpversion search for the quickstart's line moves with
  it (R4).
- **The released-elsewhere names are the families.** The docstrings of
  `scripts/with-released-families`, `tests/test_with_released_families.py`
  and `tests/test_index_pins.py`, and the comment above the
  `testpypi` sources in `pyproject.toml`, name the AWS and Google Cloud
  families and the Okta plugin; they gain the Packer image builder.
- **`isolated-run` installs only SDK pins from the index**
  (`scripts/isolated-run`'s docstring, "nothing of this repository
  comes from an index"): it gains the rule of D4.
- **Relative links into `packages/packer-plugin`** (R8): `README.md:131`,
  `docs/CONFIGURATION.md:1226` (section 6, which links the plugin's
  own `docs/CONFIGURATION.md` and keeps only the system's part),
  `docs/DAILY_DRIVER.md:1453-1459`, `docs/INCIDENTS.md` (eight links,
  the records' words kept), `docs/OPERATIONS.md:3135`,
  `docs/PLUGINS.md:98`, `docs/WRITING_A_PROVIDER.md:358`, and the
  READMEs of `packages/ansible-plugin`, `packages/base`,
  `packages/bash-mod-plugin`, `packages/docker-plugin` and
  `packages/hashicorp-utils` at the lines R8 lists.
- **`specs/README.md`** where it describes the workspace's packages.
- **The core's install and the core-alone job** (analysis A1):
  `.github/workflows/ci.yml:66-71` ("a plain install with no extras":
  `test-core` installs the `packer` extra, D4); `pyproject.toml:15-18`
  (the core's dependencies are "every plugin that needs no provider
  account": the image builder is now an extra);
  `scripts/quickstart:31-34`'s docstring (every one of the system's
  packages from the build: the image builder comes from the index).
- **The plugins not in `packages/`** (A1): `README.md:72-80` lists the
  extras and names the families and Okta as the plugins outside
  `packages/`; the Packer image builder joins them.
- **The installs a tree that bakes needs** (A1): `docs/QUICKSTART.md:51-53`
  ("installs the system with its docker provider"),
  `docs/OPERATIONS.md:3446-3449` (the `aws,okta` example) and
  `docs/examples/_skeleton/CI_SETUP.md:59-64` (the extras and the
  `aws,okta` example) become incomplete for a tree that bakes; each
  names `packer`.
- **What the repository holds and what is released elsewhere** (second
  analysis, C1): `docs/DESCRIPTION.md:105-113` ("the plugins in this
  repository" lists `packer`); `docs/OPERATIONS.md:2478-2480` (every
  family released from its own repository is the AWS family, the Google
  Cloud family and the Okta plugin), with `docs/OPERATIONS.md:3090` and
  `Justfile:167-169` naming what a release pins; the docstrings of
  `packages/system/tests/test_core_golden.py` ("needs nothing beyond a
  plain install") and `tests/cloud_starters/test_extras_table.py` (the
  registry "holds the docker family alone"); `specs/README.md:75`
  ("Two families are released from repositories of their own").
- **The progress record** (Principle I): `docs/DESIGN.md:26`, §1's
  "Entirely plugin-based" row, gains the Packer image builder, as
  specifications 007 and 018 recorded theirs.
- **Found by the third analysis** (X1): `docs/WRITING_A_PROVIDER.md:470-474`
  and `packages/docker-plugin/README.md:943-945` (the quickstart
  installs `[docker]`); `docs/DESCRIPTION.md:235-241` ("the three
  exceptions", the range-named extras); `docs/PLUGINS.md:3-19`, `:26-40`
  and `:153-154`; `README.md:131-132` (the **bare** mark) and `:83-87`
  ("this workspace's venv holds none of them");
  `packages/ansible-plugin/tests/test_ansible_only_modifications.py:8`
  ("nothing beyond a plain install");
  `tests/test_package_metadata.py:16-17` and `:366-367` (the extras are
  the providers); `tests/test_container_runtime.py:21-23` (the packer
  plugin reading a docker build's manifest).
- **In the plugin's repository** (A1; owed, FR-011, not changed from
  here): its `pyproject.toml:7-11` ("the meta-package names it"), its
  dev group's comment at :36-38 (the docker plugin's `test` extra pins
  it exactly), `packages/packer-plugin/README.md:28-31` and
  `docs/RELEASING.md:166-171`.

These stay true and are not changed:

- "a bare install carries no runtime" (the starters' Justfile, every
  starter's workflows): it carries no image builder either now, and
  the sentence is still true;
- `docs/DESIGN.md` Q6 (Packer is the only means of building images);
- `packages/hashicorp-utils/tests/test_agreement_is_scoped.py:57`
  (Packer's own HCL plugins).

## Decisions in this plan

Each is the operator's to change; the default stands unless said. The
operator took all six defaults on 2026-12-11, each asked on its own.

- **D1. Where `packer` stands in the extras' order** (research R3).
  **Default: last, `aws,gcloud,docker,okta,packer`.** Every list a
  tree prints today keeps its prefix, and a test's expected lines only
  gain a suffix. Alternative: first (`packer,aws,...`), because every
  baking tree needs it.
- **D2. How the probes and the overlay treat the plugin** (R4).
  **Default: a second list in `scripts/with-released-families`, the
  extras released elsewhere that this environment syncs
  (`("packer",)`), read by `--pinned`, `--check` and `--newest` and not
  by the overlay.** The release then pins and restores the plugin with
  no change to `release.py`. Every other reader of the released names
  outside the overlay reads the probes' list too: `scripts/dev-pin-resolves`'
  `released_elsewhere()`, the first leg of `full-test`, which would
  otherwise report the plugin's `0.2.x` as misplaced on the first
  `full-test` after the release (analysis A6), and the release tests'
  manifests (`tests/test_release_probes.py`, `tests/harness.py`,
  `tests/test_release_whole.py`). Alternative: `packer` added to
  `RELEASED_ELSEWHERE` (one list, but the overlay installs the plugin a
  second time and the list's meaning becomes false).
- **D3. What this repository keeps of R7's eleven proofs** (R7).
  **Default: rows 1, 4, 5, 6, 7, 8 and 9 leave whole; rows 2, 3 and
  11 keep the part that is the library's, the engine's or the docker
  family's; row 10's four cases stay, reading two constants from the
  installed plugin.** Alternatives: row 10's cases leave too (losing
  the default-os plugin's archive order through a real run); rows 5 to
  7 stay because they run whole runs (each asserts the plugin's own
  output).
- **D4. How the isolated runs reach the plugin** (R5). **Default:
  `test-core` installs `cs-image-system[packer]`, and `isolated-run`
  passes the one install form's index options whenever the
  requirement's closure reaches a system distribution the workspace
  does not build.** Alternatives: index options on every isolated run;
  a plain `test-core` without the golden's suites.
- **D5. The release** (R9). **Default: `just release-take patch
  --full`, `0.1.23.dev1`.** The change is in `FULL_PROOF_PATHS`, the
  release advises the full proof, and it is the first release in which
  the umbrella names its image builder from the index. Alternative: the
  lighter check (the release will say the full proof is probably
  needed).
- **D6. The reference configuration's copy of the table** (R10).
  **Default: one commit on its `develop` (after catching up with its
  `origin/main`), the `extras` recipe made equal to the starters', pushed
  to its `develop` before the take and recorded in this specification's
  tasks; no specification of its own there.** Alternative: a
  specification in that repository for the one recipe.

Fixed by the spec, not a decision:

- the extra, in `all`, not in a default install (Clarification Q1);
- the suite keeps baking through Packer (Clarification Q2);
- the `docker` extra does not bring the plugin (Clarification Q3);
- the families', Okta's and this repository's trusted publisher's owed items are
  recorded, not made (FR-011).

## Project Structure

### Documentation (this feature)

```text
specs/023-packer-plugin-leaves/
├── spec.md
├── plan.md                           # this file
├── research.md                       # R1-R11
├── data-model.md                     # the extra, the table's rows, the two lists, R7's cases
├── quickstart.md                     # the proof, steps 0-6
├── contracts/
│   ├── install-and-extras.md         # what each install holds; validate without the extra
│   └── release-and-workspace.md      # the workspace, the isolated runs, the probes, the release
├── checklists/requirements.md
└── tasks.md                          # /speckit-tasks
```

### Source Code (repository root)

```text
packages/packer-plugin/                       # removed (FR-002)
pyproject.toml                                # the dependency, the extra and all, the source, testpaths, pyright, bumpversion's quickstart search
uv.lock                                       # the plugin from TestPyPI
src/cs_image_system/extras.py                 # EXTRAS, WORDS, the docstring (FR-001a, D1)
scripts/with-released-families                # the second list (D2)
scripts/isolated-run                          # the index rule (D4)
scripts/dev-pin-resolves                      # released_elsewhere() reads the probes' list (A6)
Justfile                                      # test-core (D4)
.vscode/settings.json                         # the plugin's src off the path
packages/docker-plugin/pyproject.toml         # the test extra's range (FR-008)
docs/examples/_skeleton/Justfile              # the extras recipe (FR-001a)
docs/QUICKSTART.md, docs/examples/*/README.md # the installs
docs/*.md, README.md, packages/*/README.md    # FR-007, R8
tests/test_extras.py                          # order, install line, the Packer row
tests/test_with_released_families.py          # the second list
tests/test_isolated_run.py                    # the index rule
tests/test_docs_examples.py                   # PLUGIN_TYPES
tests/test_release_script.py                  # the example path
tests/test_package_metadata.py                # the extras, the counts, the bump assertions
tests/test_contract_version.py                # the dependents' floor
tests/test_docs_parity.py                     # the packages' floor
tests/test_starters_by_declaration.py         # the installs
tests/test_release_probes.py                  # held from the probes' list
tests/harness.py                              # family_manifest's callers
tests/test_release_whole.py                   # the pins
tests/test_dev_pin_install.py                 # released_elsewhere()
tests/<R7's eight modules>                    # D3
```

Outside this repository: the reference configuration's `Justfile`
(D6), on its `develop`.

**Structure Decision**: no new module, command or recipe.

## Delivery order

1. On `feature/023-packer-plugin-leaves`, in a worktree of its own:
   measure the budget at the start commit and walk quickstart step 1
   (`15`, `13`, above 0).
2. **The foundation.** The manifest (the extra, `all`, the source, the
   dependency removed), the docker plugin's `test` extra (FR-008), the
   editor's setting and the package's removal land together (while the
   package is in the workspace the lock takes it from there); then the
   lock, `isolated-run` and its tests and `test-core` (D4).
3. **US1, the extra.** `tests/test_extras.py` (its Packer row first,
   seen to fail before the table has the words), `extras.py`, the
   starters' recipe, the install lines and the guides' account of the
   extras.
4. **US2, the copy's proofs leave.** R7's cases (D3), `PLUGIN_TYPES`,
   the release test's example path. Then quickstart steps 1 to 3.
5. **US3, the release.** `with-released-families`' second list and
   its tests, and its other readers (D2). Quickstart step 4.
6. **The statements** (Principle X, FR-007): every document and
   comment listed above, the quickstart's and starters' installs, the
   bumpversion search.
7. `just test` and `just full-test` (quickstart step 5); quickstart
   step 4.
8. `/speckit-converge` with an independent reader and a refuter, and
   every task it appends done.
9. The squash-merge into `develop`, on the operator's word.
10. **The reference configuration** (D6), on the operator's word: its
   recipe on its `develop`, pushed.
11. **The release** (D5), on the operator's word, then quickstart step
   6. The records name the owed items (FR-011): the families' and
   Okta's test ranges on the plugin, and removing this repository's
   trusted publisher from the index's project (the operator's
   browser).

## Complexity Tracking

No principle is broken. The second list in
`with-released-families` (D2) is the one addition that is not a
removal or an entry in an existing table; its reason is in R4.

**Principle IX and the order of the extras.** IX says a test must not
assert ordering. `tests/test_extras.py` asserts the order of the extras
(:95, `EXTRA_ORDER`; :112, the install line), and T013 extends it with
`packer` last. The operator ruled on 2026-12-11 ("A8: keep the order
assertions") that this order is behaviour, not form: the install line
and the starters' `extras` recipe print it, and an operator copies
what they print (D1). The assertions stand on that ruling.

## Definition of done (constitution 1.4.1)

`/speckit-tasks` ends the task list with these, each with a record
(condition 1: every task checked, each with its record):

1. `/speckit-converge` after the last implementation task, and every
   task it appends done (condition 2).
2. The quickstart walked on the final code and after the release, each
   result recorded (condition 3).
3. The squash-merge of `feature/023-packer-plugin-leaves` into
   `develop`, the branch kept (condition 4).
4. This plan names a release (D5): it is published, every run it
   started passed, and the reference configuration took it with its
   drift check exit 0 (condition 5).
5. `spec.md`'s status line and row 23 of `specs/README.md` say
   **complete**, with the date (condition 6).
