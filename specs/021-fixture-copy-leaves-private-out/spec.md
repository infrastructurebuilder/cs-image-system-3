# Feature Specification: A test's copy of a fixture leaves a run's private output behind

**Feature Directory**: `specs/021-fixture-copy-leaves-private-out`

**Feature Branch**: `feature/021-fixture-copy-leaves-private-out`
(to be created from `develop` when implementation starts)

**Created**: 2026-12-08

**Status**: Complete, 2026-12-08 ([tasks](tasks.md), 25 of 25 tasks, the definition of done met at T019): squash-merged into `develop` as `0083b77d`, the branch kept; no release of its own (Clarification "A"): the next system release carries it to the families.
Planned the same day ([plan](plan.md)): the copy builds its list from
the engine's dry-run list and adds `meta-state` and the state files;
its three decisions (D1 to D3) taken at their defaults by the
operator, each asked on its own.
Clarified the same day, its two questions answered
(Clarifications): it is done at the merge, with no release of its own;
the copy leaves out `_private/` and any other output the system writes
inside a configuration root that no repository commits, as the plan
finds them. Drafted the same day

**Input**: User description: "spec the copy_config fix" (the operator,
2026-12-08): make the tests' copy of a fixture leave out the fixture's
`_private/` directory, so that a run's output left there cannot fail
`test_a_verbose_load_dumps_the_rendered_document_under_the_roots_private_directory`,
as it did twice on 2026-12-07 and 2026-12-08.

**Users served**: developers and agents who run `just test` in this
repository; the operator who releases, whose full proof runs the same
tests; provider authors whose tests copy a fixture with the system's
test kit (the docker and Ansible plugins here, the AWS family, the
Google Cloud family and the Okta plugin in their own repositories).

**Advances (GOALS.md)**: none: it hardens the tests. A test that fails
on a file `git status` does not show cannot be trusted either way, and
the acceptance tests are how every specification here ends
(Constitution, Principle II).

## Clarifications

### Session 2026-12-08

- Q: When does spec 021 count as done: when it is merged and proven in
  this repository, or only when a system release carries it and the
  three families pass on it? → A: done at the merge, once `just test`,
  `just full-test` and the check of the families' fixtures pass. It
  goes out with whatever system release comes next, and 021 does not
  track that release (the operator, "A"; FR-006, SC-004).
- Q: Should the test copy leave out only `_private/`, or also other
  output the system writes inside a configuration root that git never
  commits, such as the provider plugin cache `.tofu-plugin-cache`? → A:
  `_private/` and every other such output the plan finds, each left out
  unless the plan says why it is kept (the operator, "B"; FR-002).

## Why

Every test that needs a configuration works on a private copy of a
fixture, made by the system's test kit (`copy_fixture`, in
`cs_image_system.system.testing`). This repository's tests reach it
through `copy_config`, for the frozen fixture; the system package's own
tests, the docker and Ansible plugins' tests and the three families'
test harnesses call it directly. Its description promises a copy
"without any generated output or meta-state", and it leaves out
`generated`, `meta-state`, `.git` and `.DS_Store`.

It does not leave out `_private/`. That is where the system writes a
configuration root's run-local output: the rendered document a load
under `--verbose` dumps (`_private/YAML_DUMP.yaml`), the plaintexts
`materialize` writes, the backup a `state rm` keeps. The repository's
ignore rules hide `_private/` wherever it lies, so it is never committed
and `git status` never shows it. The engine's own copy of a
configuration for a dry run already leaves `_private/` out; the test
kit's copy does not.

So one run against a fixture in place, for example a load under
`--verbose` from the fixture's own directory, leaves a file that every
later copy carries. The test that proves a verbose load writes its dump
under the root's `_private/` starts by asserting the copy has no
`_private/`, and fails. Nothing in `git status` points at the cause.

It happened twice:

| When | Where | What left the file | What failed |
| --- | --- | --- | --- |
| 2026-12-07 | specification 020's worktree | 020's own new test, which first ran a verbose load on the frozen fixture in place (moved onto a copy before it was committed) | `just test`, one test |
| 2026-12-08 | the main checkout | a research run for 020 on 2026-12-07, a verbose load on the frozen fixture | the full proof of `just release patch --full` for 0.1.21.dev1, which refused before changing anything; the file was removed by hand, and the release run again went out as 0.1.21.dev1 |

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A run's leftover output in a fixture fails no test (Priority: P1)

A developer, an agent or the operator runs a command against a
fixture in place, and the command writes into the fixture's
`_private/`. Later, `just test` runs, alone or as the first step of a
release's full proof. Every test passes exactly as it does on a clean
checkout.

**Why this priority**: this is the defect. It failed the acceptance
tests twice in two days and once stopped a release, and the cause is
hidden from `git status`.

**Independent Test**: make a small fixture in a test's own temporary
directory, put a `_private/` holding a file at its top and another in a
subdirectory, copy it with the test kit, and find no `_private/` in the
copy. Then, by hand (quickstart), leave a verbose load's dump in the
frozen fixture's `_private/` as on 2026-12-08, run the test that failed,
see it pass, and remove the dump.

**Acceptance Scenarios**:

1. **Given** a fixture whose `_private/` holds a verbose load's dump,
   **When** a test copies the fixture with the test kit, **Then** the
   copy holds no `_private/`.
2. **Given** the frozen fixture with a dump in its `_private/`, as the
   main checkout held on 2026-12-08, **When** `just test` runs,
   **Then** the verbose load's test passes, and so does every other
   test that passes on a clean checkout.
3. **Given** a fixture with no `_private/`, **When** a test copies it,
   **Then** the copy is what it is today, file for file.

---

### User Story 2 - A provider's tests get the same copy (Priority: P2)

A provider author's harness copies the provider's own fixture with the
test kit. Once a system release carries this change, the copy leaves
the fixture's `_private/` behind too, and the author changes nothing.

**Why this priority**: the families' fixtures can hold a stray
`_private/` in the same way, and their harnesses all go through the
same copy. The fix reaches them through the system release they
already take; it is not separate work, and that release is not one of
this specification's steps (Clarifications).

**Independent Test**: each family's committed fixture holds no
`_private/` path, so leaving it out removes nothing from any copy a
family's tests make today: what they copy, and so what they test, is
the same file for file.

**Acceptance Scenarios**:

1. **Given** a family whose committed fixture holds no `_private/`,
   **When** its harness copies the fixture with the changed test kit,
   **Then** the copy holds the same files as today's, and its tests
   need no change.

---

### Edge Cases

- A `_private/` deeper in a fixture than its top: left out as well,
  wherever it lies, as `generated` and `meta-state` are today. No
  repository commits a `_private/` path at any depth (0 in this
  repository and in each of the three families' repositories, checked
  2026-12-08), so leaving it out loses nothing a test reads today.
- A test that needs a `_private/` in its copy (to prove what
  `materialize` or a `state rm` does when the directory already
  exists): it makes the directory in the copy itself, as a test that
  wants an `apply_*` flag or an ephemeral runtime sets it itself today.
- The stray file itself: this change does not remove it from the
  fixture's directory. Once the copy leaves it out it is harmless to
  the tests; removing it stays the person's who made it.
- A test that runs a command on a committed fixture in place: still
  writes into it. The tests that exist run on copies; this change makes
  what such a run leaves behind harmless, it does not forbid the run.
- Other output the system writes inside a configuration root and the
  repository never commits (the dry run's copy also leaves out the
  provider plugin cache, `.tofu-plugin-cache`): FR-002.

## Requirements *(mandatory)*

### Functional Requirements

**The copy**

- **FR-001**: The test kit's copy of a fixture MUST leave out
  `_private/` wherever it lies in the fixture, as it leaves out
  `generated` and `meta-state`, so that nothing a run wrote there
  reaches a test.
- **FR-002**: Any other directory or file that the system itself
  writes inside a configuration root, and that no repository commits,
  MUST be left out of the copy as well, or the plan MUST say why it is
  kept. The dry run's copy of a configuration, which already leaves out
  `.git`, `generated/`, `_private/` and the provider plugin cache, is
  where the plan starts; the plan lists every name it finds and what it
  decided for each (Clarifications). A test guards each name left out,
  as FR-004 guards `_private/`.
- **FR-003**: Everything else the copy does stays as it is: what it
  copies, where the copy goes and the root it returns, and the
  `apply_*` flags and the runtimes' `ephemeral` setting turned off in
  the copy. Every test that passes on a clean checkout passes with no
  change. The shared golden and the core golden: 0 files changed
  (Constitution IV).

**Tests and statements**

- **FR-004**: A test MUST guard FR-001 with a fixture it makes in its
  own temporary directory, holding a `_private/` with a file in it at
  the fixture's top and in a subdirectory: the test kit's copy of it
  holds no `_private/`. The test MUST NOT write into any committed
  fixture, and MUST assert what the copy holds, not any wording
  (Constitution IX).
- **FR-005**: Every statement the change makes false MUST be corrected
  in the same change (Constitution X): among them the descriptions of
  the copy in the test kit and in this repository's test harness, and
  the provider guide's table of what the test kit offers, wherever they
  say what the copy leaves out.

**Releases**

- **FR-006**: The change is to the system package's test kit, which is
  released with the system's own version. It MUST NOT change the
  kit's (`cs-image-system-base`), the terraform libraries' or the
  contract's version. The families MUST need no change: they receive
  the change with the first system release in the range they already
  admit. The specification is done at the merge, once SC-001 to SC-004
  hold; it has no release of its own, and the system release that next
  carries it, whenever it comes, is not one of its tasks
  (Clarifications).

### Key Entities

- **Test kit**: the system's support for tests,
  `cs_image_system.system.testing`, part of the system package
  (`cs-image-system-system[testing]`) and released with the system's
  own version. It is not the kit (`cs-image-system-base`), the SDK a
  plugin is written against (Constitution VI). Its `copy_fixture` makes
  every fixture copy.
- **Fixture**: a configuration tree committed for tests (this
  repository's frozen fixture, a plugin's or a family's own). Tests
  work on a copy of it.
- **Fixture copy**: the private copy a test works on, made by the test
  kit. It holds the fixture's committed content and none of a run's
  output.
- **Private output**: what a run writes under a configuration root's
  `_private/` (a verbose load's dump, `materialize`'s plaintexts, a
  `state rm`'s backup). Never committed, never shown by `git status`,
  never in a copy.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: With a verbose load's dump left in the frozen fixture's
  `_private/`, as the main checkout held on 2026-12-08, `just test`
  passes: 0 tests fail because of it. On 2026-12-08 one failed, and the
  release's full proof refused.
- **SC-002**: The test kit's copy of a fixture that holds `_private/`
  at its top and in a subdirectory holds 0 `_private/` directories, and
  0 of any other name the plan leaves out (FR-002).
- **SC-003**: `just test` and `just full-test` pass on a clean
  checkout; the shared golden and the core golden: 0 files changed.
- **SC-004**: At the merge, the three families' committed fixtures
  hold 0 `_private/` paths, so every copy their tests make is the same,
  file for file, with the change as without it, and they need 0
  changes of their own.

## Assumptions

- The two failures were measured, not inferred: on 2026-12-07 in
  specification 020's worktree, and on 2026-12-08 in the main
  checkout, where the dump dated from a research run of 2026-12-07 at
  15:22.
- No repository commits a `_private/` path (checked 2026-12-08: this
  repository and the AWS family, the Google Cloud family and the Okta
  plugin's repositories each hold 0), so the copy loses nothing a test
  reads today.
- It needs no release of its own (Clarifications). In this repository
  the tests use the workspace's packages, so the fix holds as soon as
  it is merged; the families receive it with the next system release,
  whenever that is, and no run of theirs is part of this specification.
- The patch-only rule holds; only the system's own version moves, and
  only when it is next released.
- Commits, merges and releases are the operator's, on the operator's
  word.
