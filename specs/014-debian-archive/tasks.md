# Tasks: A retired Debian version installs from Debian's archive

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/package-sources.md](contracts/package-sources.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names;
each is written first and seen to fail (plan, Constitution II and IX).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/014-debian-archive`, from `develop` at
  `7c251187` (spec `dd44700f`, plan `47133fbf`).
- **Nothing is published, pushed, applied or released** by a task here
  but T027, which is the release of D4. Nothing is committed or pushed
  unless the operator asks.
- No test asserts a sentence (Constitution IX): assert the lines a
  target runs, their order, the record's rows, an exit code, a package
  installed.
- The golden emission (the fixture is Debian 12) MUST NOT move
  (Constitution IV); if it does, stop and say why.
- Versions (D3): the contract 0.5.3 → 0.5.4; the kit stays 0.2.5, its
  surface recorded with `just surface-record`; the default OS plugin
  moves with the workspace.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test` (about ten minutes). Do not edit
  the tree while they run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | 2026-12-02: on `feature/014-debian-archive` at `ead8289a`, clean; three peer sessions idle; the reflog shows only this session's commits |
| T002 | 2026-12-02, before any change: `just test` exit 0: pyright 0 errors; 2,712 passed, none skipped (6 min 36 s); every isolated run `0 skipped` (core 408). The Budget's "Today" stands as measured at `7c251187` (no code changed since) |
| T003-T010 | 2026-12-02: `test_debian_retired.py` written first, 16 failed (no hook); then the hook on the contract (0.5.3 → 0.5.4, as `be8720a8` moved it: the root pin, the README's table), the kit's default, the Debian type's answer, the record `data/debian-retired.yml` (in the wheel, `just build`), PyYAML declared by the plugin (it reads its record); `just surface-record`: one line added. A review showed Debian 8's archive cannot be verified with a Debian 8 image's own keys (`KEYEXPIRED`, install exit 100; Debian 9 exit 0): **the record holds 9, 10 and 11**, a test holds it so, and FR-003, D1, R2, the data model and the contract say why (signature checking is not turned off) |
| T011-T018 | 2026-12-02: the stand-in runs the lines after the sudo shim, a failing line ends the test as a failed preparation; the bakes, **changed at review**: the docker settle step itself installs `sudo` and `python3` with apt, so the lines run inside the settle step of every bake (base and instance, from the chain root), after the first-boot wait, through a `sudo` function for a bare root container; `generate_items_for_os_update` unchanged, no separate instance step (R4 and the contract amended). Proven by hand in a bare `debian:11` (exit 0; without the lines, 404 and `sudo: not found`). `test_package_sources.py` 8 then 11 cases; the golden unmoved |
| T019-T020 | 2026-12-02: the note at INFO once per version per run, nothing for 12, no refusal; a whole dry run at Debian 11 ends as at Debian 12 (moved at the lead's run to `tests/test_package_sources.py`: it used the repository's harness, which a package's isolated run does not have) |
| T021-T022 | 2026-12-02: CONFIGURATION (the `family_version` row, 5.6), OPERATIONS, INCIDENTS (the refused release of 2026-12-01 and its cure), the default-OS and packer plugins' READMEs; documentation tests 137 passed, lint clean |
| T023 | 2026-12-02: `just test` exit 0 after one fix (the core's isolated run had failed on the harness import above): pyright 0 errors; **2,743 passed, none skipped**; every isolated run `0 skipped` (core 430). Budget re-measured: the "Actual" column, every figure over its range with its reason |
| T024 | 2026-12-02, quickstart: step 1 39 passed; step 2 is T023; step 3 `just test-bake-steps` 7 passed (the real archive); step 4 this repository's `just test-mods --strict --force` on the reference: **5 tested, 0 skipped, 0 failed**, `imgfile-data-science/data-science-setup` among them on Debian 11, the note said once; the reference's `meta-state/mod-tests.yaml` left for the release to commit |
| T025 | 2026-12-02, first converge run: two independent read-only assessors (the code; the documents and records), each finding put to a refuter: 17 found, 9 held (2 MEDIUM, 7 LOW, all documents and records; the code held), 8 refuted; folded into T028-T031 (Phase 7), tasks.md's checksum unchanged before the append |
| T028-T031 | 2026-12-02: the record's rows no longer copied into CONFIGURATION (the table), the default-OS README, OPERATIONS (twice) or INCIDENTS: each describes the rule and links `data/debian-retired.yml`; the contract README's `OsBuilderModelProtocol` row names `package_sources_commands` and keeps no count; OPERATIONS says a failing sources line ends the modification test as a failed preparation; the spec's files at the built design (quickstart step 4 and US1 name the command run from this repository; the plan's summary, tree and budget; the assumptions on Debian 8; T016 and T017 marked superseded). Documentation tests 137 passed; lint clean |
| T026 | 2026-12-02: after the convergence tasks, `just test` exit 0: pyright 0 errors; 2,743 passed, none skipped (8 min 29 s); every isolated run `0 skipped`. `spec.md`'s status line and 014's row in `specs/README.md` (❌, the run appended tasks; last check 2026-12-02; 31 tasks) brought up to date |
| T027 | 2026-12-02: 0.1.15.dev1 (`410aab5b`, tag `v0.1.15.dev1`), cut 2026-12-02 with `just release-take patch --full`: the tag's `gate:` line "the full proof: just test, full-test (12 legs ran, none excluded ...)" and "fully proven: full-test"; `test-mods` re-ran every modification, 5 tested, 0 skipped, 0 failed, the Debian 11 one among them; the reference took it (evidence `243f665`, `Take 0.1.15.dev1` `2ecc4ad`), `config-drift` current; `just release-watch 0.1.15.dev1`: every run passed (the tag's CI and Publish, main's CI, develop's CI and CI from scratch, the reference's CI). **By hand, unplanned**: the take's install failed twice and passed on the third try, and the tag's and main's CI each failed one job (the isolated run installing from TestPyPI, 25 s after Publish ended) and passed on a rerun of the failed job: TestPyPI listed the umbrella before every package it pins was visible. SC-001 met: the full proof passed with every modification test run |
| T032 | 2026-12-03: SC-004 and User Story 2 carry dated notes: under decision D2 the `debian:11` container case stands for the whole docker bake of a Debian 11 base image, and none is run; `quickstart.md`'s table follows |
| T033 | 2026-12-03: `spec.md`'s Status line says 33 of 33 tasks and three converge runs, every task they appended done, keeping the completion date, matching row 014 of `specs/README.md` |

---

## Phase 1: Setup

- [X] T001 Confirm the checkout is on `feature/014-debian-archive` at `47133fbf` with no change; read the shared tree first (the agents' list, `git reflog -5`); record the start
- [X] T002 Run `just test` to a log before any change; record lint, the type check, the tests passed (2,712, none skipped) and each isolated run's line; re-take the plan's Budget "Today" column in `specs/014-debian-archive/plan.md` by spec 003's method

---

## Phase 2: Foundational (the hook and the record)

**Purpose**: the hook every caller asks (contracts/package-sources.md)
and the one record it reads (data-model.md). Every story stands on it.

### Tests first

- [X] T003 [P] Create `packages/default-os-plugin/tests/test_debian_retired.py` (the SPDX header its neighbours carry): a Debian OS builder model at `family_version` 8, 9, 10 and 11 answers `package_sources_commands()` with lines that write `/etc/apt/sources.list` naming `http://archive.debian.org/debian <codename>` and `http://archive.debian.org/debian-security <security suite>` for its row (`jessie/updates`, `stretch/updates`, `buster/updates`, `bullseye-security`), the updates suite only where the row has one (10, 11), that set `Acquire::Check-Valid-Until "false"`, and that set aside a `sources.list.d` file naming a regular host; at 12 and 13 it answers `[]`; an Ubuntu model at any version answers `[]`; each line is safe to repeat (a line that renames aside skips a file already renamed). Run it: record that it fails
- [X] T004 [P] In `packages/default-os-plugin/tests/test_debian_retired.py`: with the record patched to add a row for 12 (`bookworm`, `bookworm-updates`, `bookworm-security`), a Debian 12 model answers the archive's lines and Debian 13 still `[]`; no other change is needed (SC-003). Run it: record that it fails

### Implementation

- [X] T005 In `packages/contract/src/cs_image_system/contract/operating_system.py`: `OsBuilderModelProtocol.package_sources_commands(self) -> list[str]`, with the docstring of contracts/package-sources.md (the lines that make a target fetch from where its version's packages are, `[]` when its own sources are right; run before any package command; safe to repeat)
- [X] T006 In `packages/base/src/cs_image_system/base/models/os_builder_model.py`: the kit's default, `[]`, beside the other package hooks
- [X] T007 Create `packages/default-os-plugin/src/cs_image_system/default_os_plugin/data/debian-retired.yml` (D1): keys `"8"`, `"9"`, `"10"`, `"11"`, each with `codename` (required), `updates` (optional; `buster-updates`, `bullseye-updates`; none for 8 and 9) and `security` (required; `jessie/updates`, `stretch/updates`, `buster/updates`, `bullseye-security`), per research R2; with the SPDX form the plugin's other data uses (or a `REUSE.toml` entry), and confirm the wheel carries it (`just build`, list the wheel)
- [X] T008 In `packages/default-os-plugin/src/cs_image_system/default_os_plugin/debian_type.py`: `DebianOsBuilderModel.package_sources_commands()` reads the record once (package data), and for a version in it answers research R3's three lines with `sudo`; otherwise `[]`. The first answer for a version in a run logs at INFO "Debian <version> (<codename>) is retired: its packages come from archive.debian.org and receive no further security fixes" (FR-007, research R7); not a warning, never a refusal
- [X] T009 Contract 0.5.3 → 0.5.4 (D3) in `packages/contract/pyproject.toml` and every exact pin on it, as the last contract bump did (read `git log -S'version = "0.5.3"' -- packages/contract/pyproject.toml`); the lock moved; `just surface-record` for the kit's new entry, its diff read (one addition)
- [X] T010 Checkpoint: T003 and T004 pass; `just typecheck` 0 errors; `just lint` clean

---

## Phase 3: User Story 1 - The full proof passes on a retired Debian version (Priority: P1) 🎯 MVP

**Goal**: the modification tests' stand-in container installs from the
archive for a retired version, so `test-mods` passes on Debian 11.

**Independent Test**: quickstart step 4, the reference's `just
test-mods --strict --force` passing `imgfile-data-science/
data-science-setup`.

- [X] T011 [US1] Create `tests/test_package_sources.py` (SPDX header): `mod_tests.test_mod` on an image whose chain root is a Debian 11 OS builder runs, on a recording stand-in target, the sudo shim, then the OS type's `package_sources_commands()` lines, then the preparation for ansible, in that order; on Debian 12 the sources lines are absent and the order is today's. Run it: record that it fails
- [X] T012 [US1] In `packages/engine/src/cs_image_system/engine/mod_tests.py` `test_mod`: after `SUDO_SHIM`, run the image's chain-root OS builder model's `package_sources_commands()` (through the protocol), each line through `target.exec`; a line that fails ends the test as "target preparation failed" with its output, as the ansible preparation does
- [X] T013 [P] [US1] In `tests/containers/test_bake_steps_containers.py` (D2; run by `just test-bake-steps` under the strict session): in a `debian:11` container, the Debian 11 model's lines then `apt-get update && apt-get install -y python3` exit 0, and running the lines a second time changes nothing (`/etc/apt/sources.list` byte-identical); record the run
- [X] T014 [US1] Checkpoint: `just test-one tests/test_package_sources.py packages/default-os-plugin/tests -q` passes; `just test-bake-steps -q` passes on the operator's machine

---

## Phase 4: User Story 2 - A bake on a retired Debian version installs its packages (Priority: P2)

**Goal**: a base or instance image whose chain starts at a retired
Debian builder runs the archive's lines first, on docker and on a
cloud.

**Independent Test**: the emitted lines for a Debian 11 and a Debian 12
builder (quickstart step 1); the golden unmoved (step 2).

- [X] T015 [P] [US2] In `tests/test_package_sources.py`: emitting a base image on a Debian 11 OS builder puts its archive lines in the OS step's shell provisioner before any update-policy line, even when the update policy is a no-op; on Debian 12 with a no-op policy no OS step is emitted (as today); emitting an instance image whose chain root is Debian 11 puts the archive lines after the settle step and before the first modification's items; whose root is Debian 12, none. Run it: record that it fails
- [X] T016 [US2] *(Superseded at implementation by research R4's amendment: the lines run in every bake's settle step; see T011-T018's record.)* In `packages/base/src/cs_image_system/base/basic/builder_base_os.py` `generate_items_for_os_update`: the model's `package_sources_commands()` first, then the policy's commands; the step is emitted when either is non-empty (the HCL quoting unchanged)
- [X] T017 [US2] *(Superseded at implementation by research R4's amendment: the lines run in every bake's settle step; see T011-T018's record.)* In `packages/packer-plugin/src/cs_image_system/packer_plugin/packer_image_builder.py`: for an instance image, after the settle step and before its modifications, a shell provisioner of its chain root's `package_sources_commands()`, through the same provisioner helper the other steps use, emitted only when non-empty
- [X] T018 [US2] Checkpoint: `just test-one tests/test_package_sources.py -q` passes; the golden emission passes unchanged (`just test-one tests/test_golden.py -q`); `just typecheck` 0 errors

---

## Phase 5: User Story 3 - Retiring a version is a change to data (Priority: P3)

**Goal**: a further retirement is one row; a retired version is said,
not refused.

**Independent Test**: T004 (the record extended), and the note.

- [X] T019 [P] [US3] In `packages/default-os-plugin/tests/test_debian_retired.py`: two Debian 11 models asked in one run log the retirement once (caplog, INFO, naming the version), and a Debian 12 model logs nothing; a run with a retired version exits as it would otherwise (no refusal) (FR-007)
- [X] T020 [US3] Checkpoint: T004 and T019 pass

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T021 [P] The documents (FR-009, plan's "Statements this change makes false"): `docs/CONFIGURATION.md`'s `family_version` row and its OS-builder section (a retired Debian version, the record's path and rows, what the bake and the modification tests do, that an image baked before 014 is mended at its next bake, that a retired version receives no further security fixes); `docs/OPERATIONS.md` where a bake's steps or the modification tests' preparation are listed; `packages/default-os-plugin/README.md` if it lists what the Debian type does; a line in `docs/INCIDENTS.md` for the release refused on 2026-12-01 and its cure
- [X] T022 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`
- [X] T023 `just test` to a log: no `skipped`, the type check at 0 errors, the golden unmoved; measure the budget again and write the plan's "Actual" column with a reason for any figure outside its range
- [X] T024 Walk quickstart steps 1 to 4 on the final code and record each result; step 4 is the reference's `just test-mods --strict --force` (with this repository's `.envrc` and `AWS_PROFILE=noaa`), its `meta-state/mod-tests.yaml` left for the release to commit
- [X] T025 Run `/speckit-converge 014`; complete any task it appends, and record what it found
- [X] T026 Bring the specification's own files up to date: the status line of `specs/014-debian-archive/spec.md` and the row for 014 in `specs/README.md`, with the date
- [X] T027 **RELEASE** (D4, after the squash-merge of `feature/014-debian-archive`): `just release-take patch --full`, then `GH_PAGER=cat just release-watch <version>`; record the version, the gate's `test-mods` leg passing with every modification run, every run, and specification 003's T046 with it (SC-001)

---

## Dependencies & Execution Order

- **Phase 1** first; **Phase 2** (the hook and the record) blocks every
  story.
- **US1** (Phase 3) needs Phase 2; **US2** (Phase 4) needs Phase 2 and
  shares `tests/test_package_sources.py` with US1 (run after it);
  **US3** (Phase 5) needs Phase 2 only.
- **Phase 6**: T021 and T022 after the stories; T023 and T024 after
  them; T025 after T024; T027 needs the merge.

## Parallel Opportunities

- T003 and T004 (one file, written together before the code).
- T013 beside T011 and T012 (a different file).
- T015 beside US3's T019.
- T021 beside T019.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the hook, the record and the stand-in, which
  is what the release needs.
- Then US2 (the bakes), US3 (the note), the documents, the proof,
  convergence, the merge, and the release of D4.

---

## Phase 7: Convergence

- [X] T028 Remove the hand-kept copies of the retired record's rows from `docs/CONFIGURATION.md` (~890-897, the Key/Codename/Updates/Security table), `packages/default-os-plugin/README.md` (~209), `docs/OPERATIONS.md` (~544, ~3409): describe the rule and link to `data/debian-retired.yml`, so retiring a version is a change to the record alone per FR-003, SC-003, Constitution VIII (contradicts)
- [X] T029 Correct `packages/contract/README.md`'s `OsBuilderModelProtocol` row (~69): it names 22 members and not `package_sources_commands`; name the new hook and drop or correct the hand-kept count per Constitution VIII, X, D3 (contradicts)
- [X] T030 Correct `docs/OPERATIONS.md`'s test-mods preparation paragraph (~3406): a failing package-sources line, as well as a failing ansible preparation, ends the modification test per FR-009, Constitution X (contradicts)
- [X] T031 Bring the spec's own files to the built design: quickstart step 4 and spec US1's Independent Test name the command actually run (`just test-mods --strict --force` from this repository's root, with its `.envrc`), as does plan's Delivery order 6; plan's Summary and Source Code tree name the settle step (`bake_provisioners.py`) and `builder_base_os.py` unchanged; the Budget's test-lines row (Today 48,162 by T002's method, the control run done by hand) and its source row's "instance step" relabelled; spec's Assumptions and Key Entity note the record holds a version only when its archive verifies with the image's own keys (Debian 8 out); T016 and T017 marked superseded by research R4's amendment per Constitution X (contradicts)

---

## Phase 8: Convergence

- [X] T032 Add a dated note to SC-004 and User Story 2's Independent Test and first scenario: under decision D2 the `debian:11` container case in `tests/containers/test_bake_steps_containers.py` stands for the whole docker bake of a Debian 11 base image (no bake of one is run); correct `quickstart.md`'s step table (~14) to match per SC-004, US2, plan D2 (partial)

## Phase 9: Convergence

- [X] T033 Bring `spec.md`'s Status line up to date: the task count as it stands after this phase, and three converge runs (the first appended its four tasks, the second on 2026-12-03 appended T032, the third on 2026-12-03 appended T033), all done, keeping the completion date, matching `tasks.md` and row 014 of `specs/README.md` per plan: definition of done item 5, Constitution X (partial)
