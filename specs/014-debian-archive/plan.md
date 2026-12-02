# Implementation Plan: A retired Debian version installs from Debian's archive

**Branch**: `feature/014-debian-archive` | **Date**: 2026-12-02 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/014-debian-archive/spec.md`

## Summary

The Debian OS type gains one hook, its target's package sources: for a
retired version, the lines that point apt's main, updates and security
suites at `archive.debian.org` and accept their expired release dates;
for any other version, nothing. The retired versions and their suite
names are one data file shipped by the default OS plugin. Two callers
run the hook first, before any package command: the bake's first OS
step on every image whose chain starts at that OS builder (base and
instance alike, so an image baked before this feature is mended at its
next bake), and the modification tests' stand-in container, before the
preparation for ansible. Every other OS type answers nothing, so their
emission, and Debian 12's, does not move (research R1 to R6).

*(2026-12-02, at implementation, research R4's amendment: the bake's
lines run in every bake's settle step (`bake_provisioners.py`), base and
instance alike, from the image's chain root, because the docker
runtime's settle step itself runs apt; `builder_base_os.py` is
unchanged. The record holds 9, 10 and 11: Debian 8's archive does not
verify with its own keys, research R2.)*

## Technical Context

**Language/Version**: Python 3.13 (the workspace's)
**Primary Dependencies**: none new; the data file is YAML, read with the
loader the plugins already use
**Storage**: one packaged data file in the default OS plugin
(`default_os_plugin/data/debian-retired.yml`)
**Testing**: pytest through `just test` (unit and emission);
`tests/containers/` for the real archive on a `debian:11` container
(the `test-bake-steps` leg); the reference's `just test-mods --strict
--force` and the release of D4 for the whole proof
**Target Platform**: the Debian targets the system bakes and tests:
docker containers, cloud build machines
**Project Type**: a compiler of image pipelines (CLI and plugins)
**Performance Goals**: none; one more shell step on a retired target
**Constraints**: the golden emission (Debian 12 in the fixture) MUST NOT
move (Constitution IV, SC-005); the kit and the contract keep their
declared surfaces and versions by the rules (Principle VI); no other
OS type changes (FR-008)
**Scale/Scope**: one hook on the contract's OS model protocol, the kit's
base model and the Debian type; one data file; two call sites; the docs
that name Debian versions

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Unblocks the release (SC-001) and keeps a retired image bakeable | Pass |
| II. Acceptance is executable | Unit and emission tests in `just test`; a container case against the real archive in a full-test leg; the reference's `test-mods --strict --force` | Pass |
| III. Nothing irreversible by default | No live call in the tests; the bake lines change only what a bake installs from | Pass |
| IV. The emission is the contract with the past | The fixture is Debian 12, so the golden does not move; a test asserts a retired builder's lines and a current one's absence | Pass |
| V. Public by construction | The archive's addresses are public; no secret | Pass |
| VI. Layers point one way | The hook is declared on the contract's OS model protocol (contract 0.5.3 → 0.5.4), defaulted in the kit's base model, answered by the Debian type in its plugin; the engine and the packer plugin call it through the protocol; no plugin imports another | Pass |
| VII. Budget, subtraction | Below; nothing removed, the growth is the hook and its data | Pass, reasoned |
| VIII. One source per fact | The retired versions and their suites live in one data file | Pass |
| IX. Tests guard behaviour | Tests assert the lines a target runs and that the archive installs a package, not a sentence | Pass |
| X. What a change makes false | CONFIGURATION's `family_version` row and the OS-builder section gain the rule; listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `7c251187`, 2026-12-02 (spec 003's method).

| Measure | Today | Expected | Actual (T023, 2026-12-02) | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 51,432 | +40 to +80 | 51,546 (+114) | outside the range: the Debian type +62 (the record read and checked, a refusal for a row without its codename or security suite, the three lines, the once-only note), the settle step +15 (the lines inside it, a `sudo` function for a bare root container and its removal, found at review: the docker settle itself runs apt), the stand-in +16 (a failing sources line ends the test as a failed preparation), the protocol and the kit's default +13, the chain root's lines handed to every bake's settle step (`packer_image_builder.py`) +8 |
| Data | 0 | +15 lines | 33 | outside the range: the SPDX header and a comment saying why Debian 8 is absent and when a row belongs |
| Test lines | 48,162 (re-measured at `7c251187`; 48,138 was misread) | +80 to +160 | 48,697 (+535) | outside the range: the lines run for real against a scratch `/etc/apt` per version (202, `test_debian_retired.py`), the bake's settle step compared line for line with Debian 12's for amazon-ebs and docker, base and instance, and a whole dry run (275, `test_package_sources.py`), the real archive in a container (+58; the control run without the lines was done by hand, T011-T018's record) |
| Tests | 2,735 | +6 to +12 | 2,767 (+32): `just test` 2,743, the container legs 24 | outside the range: the per-version parametrization (9, 10, 11; 8, 12, 13 answering nothing; Ubuntu) |

### Statements this change makes false (Principle X)

- `docs/CONFIGURATION.md`'s `family_version` row (line ~647) says only
  what a version reads as; it gains: a retired Debian version installs
  from `archive.debian.org`, the record of retired versions named.
- `docs/CONFIGURATION.md`'s OS-builder section, and `docs/OPERATIONS.md`
  where a bake's steps are listed, gain the archive step for a retired
  Debian version.
- `packages/default-os-plugin/README.md`, if it lists what the Debian
  type does.
- `tests/fixtures/config/cfg/os-builders.yml`'s comment "bullseye left
  the mirrors in 2026-09" stays true and is left as history.

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

- **D1. The record's rows** (research R2). *(2026-12-02, at
  implementation: **9, 10 and 11**; 8 left out, its archive's keys
  having expired in its own image, research R2.)* **Default: 8, 9, 10 and 11**,
  each with its suite names (jessie, stretch, buster, bullseye), all on
  `archive.debian.org` today, which makes FR-003's "Debian 11 and every
  earlier version" true for every version a configuration could
  plausibly name. Alternative: 10 and 11 only, as the description first
  said; an older version would then be left as today.
- **D2. The proof that the archive installs** (research R6).
  **Default: a container case** in `tests/containers/` that runs a
  retired version's lines in a `debian:11` container and installs
  `python3`, run by the `test-bake-steps` leg under the strict session
  (seconds). Alternative: add a Debian 11 base image to
  `test-docker-bake` (minutes on every full proof) for SC-004's whole
  bake.
- **D3. Versions** (research R5). **Default: the contract 0.5.3 →
  0.5.4** (it is on TestPyPI, and any change to it moves its own
  version); **the kit stays 0.2.5** (not yet released: the dry run of
  2026-12-01 said it "goes up fresh"), its surface recorded again with
  `just surface-record`. Alternative: move the kit to 0.2.6 as well.
- **D4. The release** waits for this feature's merge, then runs as
  specification 003's T046 planned (`just release-take patch --full`).

## Project Structure

### Documentation (this feature)

```text
specs/014-debian-archive/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R7
├── data-model.md        # the record, the sources, the hook
├── quickstart.md        # the proof, step by step
├── contracts/
│   └── package-sources.md   # the hook and the lines it answers
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
packages/contract/src/cs_image_system/contract/operating_system.py   # OsBuilderModelProtocol.package_sources_commands
packages/contract/pyproject.toml                                     # 0.5.4 (D3)
packages/base/src/cs_image_system/base/models/os_builder_model.py    # the default: no lines
packages/base/src/cs_image_system/base/basic/builder_base_os.py      # planned here; unchanged at implementation (R4)
packages/packer-plugin/src/cs_image_system/packer_plugin/bake_provisioners.py     # the settle step: the lines, base and instance (R4)
packages/base/surface-baseline.txt                                   # `just surface-record`
packages/default-os-plugin/src/cs_image_system/default_os_plugin/
├── debian_type.py                                                   # the Debian type's answer
└── data/debian-retired.yml                                          # the record (D1)
packages/packer-plugin/src/cs_image_system/packer_plugin/packer_image_builder.py  # hands the chain root's lines to every settle step
packages/engine/src/cs_image_system/engine/mod_tests.py              # the stand-in, before the preparation
tests/ and packages/*/tests/                                         # below (quickstart)
tests/containers/test_bake_steps_containers.py                       # D2's container case
docs/CONFIGURATION.md, docs/OPERATIONS.md                            # Principle X
```

**Structure Decision**: one hook through the existing layers (contract
protocol, kit default, plugin answer), no new package; the data file
ships with the plugin that owns the Debian type.

## Delivery order

1. Tests first: the hook per version and the record extended (SC-002,
   SC-003); the bake's first step for a Debian 11 and a Debian 12
   builder, base and instance (SC-005 by the golden); the stand-in's
   order. Seen to fail.
2. The protocol, the kit's default, the Debian type and its data; the
   once-only note (FR-007).
3. The two call sites.
4. D2's container case; the contract's version (D3); the surface
   recorded.
5. The documents (FR-009).
6. `just test`; `just full-test-legs`' container legs on the operator's
   machine; `just test-mods --strict --force` from this repository's
   root against the reference configuration (SC-001's first half).
7. Converge; merge; then the release (D4).

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| A new hook on the contract's protocol (a contract version) | The engine and the packer plugin reach the OS type only through the protocol (Principle VI) | Calling the Debian type by name from the engine would make the core name a plugin's type |

## Definition of done (constitution 1.3.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/014-debian-archive` into `develop`, the
   branch kept.
4. The release of D4 (`--full`) passes its gate with every modification
   test run, every run it starts passed, the reference has taken it
   (SC-001).
5. `spec.md`'s status line and row 014 of `specs/README.md` say
   **complete**, with the date.
