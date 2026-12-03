# Feature Specification: A retired Debian version installs from Debian's archive

**Feature Directory**: `specs/014-debian-archive`

**Feature Branch**: `feature/014-debian-archive` (to be created from `develop` when implementation starts)

**Created**: 2026-12-02

**Status**: Complete, 2026-12-02 ([tasks.md](tasks.md), 33 of 33 tasks): merged (`8e0c9f6a`), released in 0.1.15.dev1, whose full proof passed every modification test, Debian 11's among them (SC-001); four converge runs, every task they appended done (the first appended its four tasks; the second, on 2026-12-03, T032; the third, on 2026-12-03, T033), the fourth, on 2026-12-03, appending nothing: converged; Debian 8 left out of the record (the operator, 2026-12-02)

**Input**: User description: "For any retired family version in debian, the system needs to point to the archive.debian.org repo. For anything not retired, which in this case is anything after family version 11, the regular repos are still the correct answer." (the operator, 2026-12-02, after the release of 0.1.15.dev1 was refused at its gate; "specify 014 for the Debian archive")

**Users served**: the operator who releases (whose full proof cannot
pass while a modification test on Debian 11 cannot prepare its
container); an operator who keeps an image on a retired Debian version
(whose bake and modification tests must still install packages); a
configuration author (who declares a Debian version and should not have
to know where Debian keeps it this year).

## Why

On 2026-12-01 the release of 0.1.15.dev1 ran its full proof, and the
modification test `imgfile-data-science/data-science-setup` failed
before its playbook ran: readying the Debian 11 stand-in container for
ansible (`apt-get update`, then `apt-get install -y python3`) ended in
`404 Not Found`. The release refused, as specification 003 built it to:
a check that did not pass is not a pass, and a release excludes
nothing.

The cause is Debian's, not the system's. When Debian retires a release,
its packages move from the regular repositories (`deb.debian.org`, and
its security repository) to `archive.debian.org`. Read on 2026-12-02:

- Debian 10 is gone from `deb.debian.org` (its suite answers 404) and
  is whole on `archive.debian.org`.
- Debian 11 is part way: `deb.debian.org` still serves its package
  indexes, which `apt-get update` reads without complaint, but its
  security repository's files are gone
  (`pool/updates/main/p/python3.9/` answers 404, as does `libexpat1`'s
  `deb11u7`); `archive.debian.org` holds Debian 11's main and security
  suites whole.
- Debian 12 and later are on the regular repositories, which remain the
  right answer for them.

So a Debian 11 image fails wherever the system installs a package on
it: the modification tests' stand-in container, a docker bake, a cloud
bake whose base image ships sources that name `deb.debian.org`. It will
not mend itself. The reference configuration's `my-deb-11` is such an
image, which is why the release is blocked.

An archived release receives no further fixes; that is Debian's
decision and the configuration's to weigh. What this feature does is
make the system install from where the packages are: the archive for a
retired version, the regular repositories for one that is not.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The full proof passes on a retired Debian version (Priority: P1)

The operator releases with `--full`. A modification on a Debian 11
image is tested in its stand-in container, which installs from the
archive; the test runs its playbook twice and reports as it would on a
current version.

**Why this priority**: the release of 0.1.15.dev1 (specification 003's
T046) waits for it; nothing else here unblocks it.

**Independent Test**: `just test-mods --strict --force` from this
repository's root, against the reference configuration, passes
`imgfile-data-science/data-science-setup` on Debian 11.

**Acceptance Scenarios**:

1. **Given** an image whose OS builder declares Debian 11, **When** its
   modification is tested, **Then** the stand-in container installs
   python for ansible from `archive.debian.org` and the test reaches
   its playbook.
2. **Given** an image on Debian 12, **When** its modification is
   tested, **Then** the stand-in installs from the regular repositories,
   as today.
3. **Given** the full proof on the reference configuration, **When** it
   runs, **Then** `test-mods` passes with every modification run, and
   the release can proceed.

---

### User Story 2 - A bake on a retired Debian version installs its packages (Priority: P2)

An operator bakes a base or instance image on Debian 11, on docker or a
cloud. Every package the bake installs or updates comes from the
archive; the bake completes.

**Why this priority**: the modification tests are the proof; the bakes
are where the image is made. A bake that fails on the same 404 is the
same failure one step later.

**Independent Test**: the lines a bake runs on a Debian 11 target name
the archive before their first package update, and a Debian 12
target's do not; a docker bake of a Debian 11 base image completes.
*Note, added 2026-12-03:* under the plan's decision D2 no docker bake
of a Debian 11 base image is run. The `debian:11` container case in
`tests/containers/test_bake_steps_containers.py`, which runs a retired
version's prepared lines in a `debian:11` container and installs
`python3` from the archive, run by the `test-bake-steps` leg under the
strict session, stands for the whole bake; D2's alternative, a Debian
11 base image in `test-docker-bake`, was not taken.

**Acceptance Scenarios**:

1. **Given** a Debian 11 base image on docker, **When** it is baked,
   **Then** its package sources are the archive's before the first
   update, and the bake completes.
   *Note, added 2026-12-03:* proved by the `debian:11` container case
   (decision D2), not by a bake; see the note on the Independent Test
   above.
2. **Given** a Debian 11 base image on a cloud runtime, **When** its
   bake's lines are emitted, **Then** they point the image's package
   sources at the archive before the first update.
3. **Given** a Debian 12 image, **When** it is baked anywhere, **Then**
   its bake's lines are what they are today.

---

### User Story 3 - Retiring a version is a change to data (Priority: P3)

When Debian retires Debian 12, a maintainer records it in one place,
and every target on Debian 12 installs from the archive from then on,
with no change to code.

**Why this priority**: it keeps the rule true as Debian moves; without
it, each retirement is this incident again.

**Independent Test**: a test that adds a version to the retired list
sees that version's lines name the archive, with no other change.

**Acceptance Scenarios**:

1. **Given** the record of retired versions, **When** a version is
   added to it, **Then** targets on that version install from the
   archive and others are unchanged.
2. **Given** a configuration that declares a retired version, **When** a
   run prepares it, **Then** the run says once that the version is
   retired, installs from the archive, and receives no further security
   fixes; it does not refuse.

---

### Edge Cases

- **A version both retired and still partly served** (Debian 11 today):
  the archive is used; the regular repositories' partial answer is
  never trusted for a retired version.
- **The archive's release files have expired dates**: an archived suite
  is no longer re-signed with a fresh validity date, so a package
  update would refuse it unless told to accept an expired date. Only a
  retired version's sources are told so.
- **A base image whose sources are already the archive's**: preparing
  it again leaves it as it is (the step is safe to repeat).
- **Security suite names differ by release** (Debian 10's security suite
  is named differently from 11's): each retired version's archive
  sources are the ones that version used.
- **Debian's derivatives**: Ubuntu, which shares the package manager,
  is not affected; its own retirement scheme is out of scope.
- **A version not declared at all, or not a number**: unchanged from
  today; the rule applies only to Debian versions the record names.
- **A stand-in container image the configuration names itself**
  (`local_test_image`): the rule still applies to its sources when the
  OS builder declares a retired Debian version.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: For a target whose OS builder declares the Debian family
  at a retired version, the system MUST point the target's package
  sources (the main and the security suites) at `archive.debian.org`
  before its first package update.
- **FR-002**: For a Debian version that is not retired, the system MUST
  leave the target's package sources as they are today.
- **FR-003**: The retired versions MUST be recorded as data in one place
  that belongs to the Debian OS type; today the record holds Debian 11
  and every earlier version whose archive still verifies with the
  image's own keys (9, 10 and 11). Retiring another version MUST be a
  change to that record alone.
  *(2026-12-02, at implementation: Debian 8's archive is signed by keys
  that have expired in a Debian 8 image's keyring, so apt refuses it;
  covering 8 would mean turning signature checking off, which this
  feature does not do. Debian 8 behaves as before.)*
- **FR-004**: The rule MUST apply wherever the system installs or
  updates packages on a Debian target: the modification tests' stand-in
  containers (the preparation for ansible and every later step), docker
  bakes, and cloud bakes.
- **FR-005**: A retired version's archive sources MUST be accepted
  although their release files' validity dates have passed; a current
  version's MUST NOT be.
- **FR-006**: Pointing a target at the archive MUST be safe to repeat: a
  target already pointed there is left as it is.
- **FR-007**: A run that prepares a target on a retired Debian version
  MUST say so once, naming the version and that it receives no further
  security fixes; it MUST NOT refuse or warn as an error.
- **FR-008**: No other OS family and no Debian version that is not
  retired MAY change behaviour.
- **FR-009**: The documents that say where a Debian target installs its
  packages, or which Debian versions are supported, MUST say what this
  feature makes true (Constitution X).

### Key Entities

- **Retired Debian version**: a Debian family version whose packages
  Debian has moved to its archive. Recorded once, as data, by the
  Debian OS type; read wherever the system prepares a Debian target.
  *(2026-12-02, at implementation: a version is recorded only when its
  archive verifies with the image's own keys; Debian 8 does not.)*
- **Package sources**: where a target's package manager fetches
  packages, the main suite and the security suite; for a retired
  version, the archive's.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The reference configuration's full proof passes with every
  modification test run, the Debian 11 one among them, and the release
  of 0.1.15.dev1 (specification 003's T046) proceeds.
- **SC-002**: For each retired version in the record, the lines that
  prepare a target name the archive before the first package update;
  for each current version (12 and later), none do.
- **SC-003**: Retiring a further version takes a change to one record
  and nothing else, shown by a test.
- **SC-004**: A docker bake of a Debian 11 base image completes on the
  operator's machine.
  *Note, added 2026-12-03:* under the plan's decision D2 no such bake is
  run: the `debian:11` container case in
  `tests/containers/test_bake_steps_containers.py` (the `test-bake-steps`
  leg, strict) stands for the whole docker bake of a Debian 11 base
  image.
- **SC-005**: Every other OS family's and Debian 12's prepared lines are
  identical before and after this feature.

## Assumptions

- `archive.debian.org` holds every retired Debian version's main and
  security suites whole (read for 10 and 11 on 2026-12-02).
- A retired Debian image still carries the keys that signed its suites,
  so the archive's packages verify without new keys. *(2026-12-02, at
  implementation: true of 9, 10 and 11; false of 8, whose keys have
  expired in its own image, so 8 is not in the record.)*
- "Retired" means Debian has moved the version to its archive; the
  record is kept by hand when Debian announces a retirement, not
  computed from dates.
- The reference configuration keeps `my-deb-11` on Debian 11 (the
  operator, 2026-12-02); moving it to Debian 12 is no longer needed for
  the release.
- The examples, starters and test fixtures declare no retired Debian
  version (the fixture moved to Debian 12 in stage 68, when Debian 11
  "left the mirrors"); they need no change.
- Ubuntu's retired releases (`old-releases.ubuntu.com`) are a separate
  question, out of scope here.

## Depends on, and waits on it

- Nothing must be done first.
- The release of 0.1.15.dev1 (specification 003's T046, decision D6)
  waits for this feature; its refusal of 2026-12-01 is the reason for
  it.
