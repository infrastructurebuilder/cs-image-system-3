# Feature Specification: A release's walk waits until what it published can be installed

**Feature Directory**: `specs/015-testpypi-race`

**Feature Branch**: `feature/015-testpypi-race` (from `develop` at `39996c1a`)

**Created**: 2026-12-02

**Status**: Complete, 2026-12-02 ([tasks.md](tasks.md), 33 of 33 tasks): merged (`24e7dc14`), `develop`'s CI and CI from scratch passed; two converge runs, their seven tasks done; released in 0.1.16.dev1, whose walk needed no step by hand: the take at its first try after the installable wait saw the race and waited it out, every run passed at its first attempt (SC-001; 003's SC-008)

**Input**: User description: "specify 015 for the TestPyPI race" (the operator, 2026-12-02, after the release of 0.1.15.dev1). After a release's tag push, Publish uploads every package to TestPyPI, but the release-take waits only for the umbrella to be listed, then the reference's take installs and fails while the other packages are not yet installable; and CI on the tag and on `main` (the isolated run that installs the SDK libraries from TestPyPI, "copy outside the workspace") starts at the same moment as Publish and fails when it asks before TestPyPI has caught up. On 0.1.15.dev1 the take failed twice and one job each of the tag's and `main`'s CI failed, all retried by hand, so specification 003's SC-008 was not met. Whatever asks TestPyPI for what a release just published waits until every package that release published (and pins) is installable, within a bound, and says what it waited for; a release's walk then needs no step by hand.

**Users served**: the operator who releases (who should run one command
and watch, with no retry by hand); the reference configuration and any
adopter who takes a release right after it is cut; CI on a release's own
pushes (whose red should mean a fault, not a race).

## Why

A release is one tag, but what it publishes is many projects on TestPyPI:
the umbrella, the engine, the kit, the contract, the Terraform libraries
and every plugin, each its own project with its own pages. The tag's push
starts Publish, which uploads them; TestPyPI then takes a while, from
seconds to minutes, before each project's new version can be installed
everywhere it is asked.

Three things ask too early today (read in the release of 2026-12-02):

- **The release-take** waits until TestPyPI lists the umbrella
  (`cs-image-system 0.1.15.dev1`), then runs the reference's take, whose
  install of the umbrella with its extras needs every package the
  umbrella pins. It failed twice ("could not be installed from the
  index ... or the index did not answer"), and the take hides the
  installer's own reason; the same command, run a few minutes later,
  installed.
- **CI on the tag and on `main`** starts the moment the release pushes,
  beside Publish. Its isolated run outside the workspace installs the
  SDK libraries by their exact versions; TestPyPI's page already listed
  `cs-image-system-tofu-roots 0.2.4` (so the run took the published one)
  but the installer could not yet find it ("there is no version of
  cs-image-system-tofu-roots==0.2.4"). Both runs passed on a rerun of
  the failed job.
- The fix of 0.1.13.dev1 (`d367a1a2`) moved that run from TestPyPI's
  JSON API to its simple page, because the JSON API listed a version
  first. The simple page now listing a version before the installer can
  use it shows that being **listed** is not the same as being
  **installable**.

Specification 003 promised a release walk with no step done by hand
that the walk did not plan for (SC-008). This feature makes that true by
asking the one question that matters, "can this be installed now?",
everywhere a release's walk depends on what it just published.

## Clarifications

### Session 2026-12-02

- Q: Should 015 also cover the Google Cloud and Okta repositories, whose CI installs the system from TestPyPI, or only this repository and the starter skeleton? → A: This repository and the starter skeleton only; the family repositories are out of scope.
- Q: Should `just release-watch`, when it says a release "is there" on TestPyPI, use the same installable test, rather than only checking that the umbrella is listed? → A: Yes; and a reminder is put in place to apply the same rule to every other family's code (REMINDERS.md, "After specification 015").

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The take waits until the whole release installs (Priority: P1)

The operator runs `just release-take patch`. After the tag's push, the
release waits until every package the release published, and every
package the umbrella pins, can be installed, then runs the take, which
installs at the first try.

**Why this priority**: it is the step that failed twice and would fail
for anyone taking a release in its first minutes.

**Independent Test**: a rehearsal under the stubbed shell in which the
umbrella is listed but one pinned package is not yet installable: the
release-take keeps waiting, says which package it waits for, and runs
the take once that package installs; with the bound reached it stops,
naming the package and the installer's reason, and the release itself
stays done.

**Acceptance Scenarios**:

1. **Given** a release just tagged and pushed, **When** TestPyPI lists
   the umbrella but not yet a package it pins, **Then** the release-take
   keeps waiting and says which package it waits for.
2. **Given** every package of the release installable, **When** the
   release-take asks, **Then** it runs the take, and the take's install
   succeeds at its first try.
3. **Given** the bound reached with a package still not installable,
   **When** the release-take stops, **Then** it names that package and
   the installer's own reason, says the release is done, and prints the
   one command that finishes the take.

---

### User Story 2 - CI on a release's own pushes does not fail on the race (Priority: P2)

The tag's, `main`'s and `develop`'s CI runs after a release install what
the release published only once it is installable; until then they wait,
within a bound, or test this checkout's build as they do for a version
not published, and they say which they did.

**Why this priority**: a red run on the tag is the release's record; one
red from a race hides a real fault behind a known flake and needs a
rerun by hand.

**Independent Test**: the isolated run's choice, under a stubbed index
where a version is listed but not installable: it does not take the
listed version as published; with it installable, it does.

**Acceptance Scenarios**:

1. **Given** a version TestPyPI lists but the installer cannot yet
   install, **When** the isolated run decides what to install, **Then**
   it does not treat that version as published.
2. **Given** a release's push, **When** its CI runs while Publish is
   uploading, **Then** CI passes without a rerun, and its log says
   whether it waited for, or built instead of, each package it did not
   find installable.
3. **Given** a package TestPyPI lists but cannot yet install, **When**
   the isolated run chooses, **Then** it tests this checkout's build and
   says so; CI fails only for a real fault, never for the race.
   *(2026-12-02, after analysis: D2 chose the build over a wait, so CI
   has no bound to give up at; the first wording assumed a wait.)*

---

### User Story 3 - The take says why an install failed (Priority: P3)

When the reference's take cannot install a release, it says which
package and the installer's own reason, not only that "the index did not
answer", and waiting is the take's job too when it is run by hand right
after a release.

**Why this priority**: the take hid the cause on 2026-12-02; finding it
took a second command by hand.

**Independent Test**: the take run against a stubbed index that refuses
one package prints that package and the installer's message, and exits
non-zero having changed nothing.

**Acceptance Scenarios**:

1. **Given** a version not installable, **When** the take runs, **Then**
   it waits within its bound, then fails naming the package and the
   installer's reason, nothing changed.
2. **Given** a version installable, **When** the take runs, **Then** it
   behaves as today.

---

### Edge Cases

- **TestPyPI does not answer at all**: the wait counts it as not yet,
  within the same bound, and the final message says the index did not
  answer rather than naming a package.
- **A package the release did not change** (its version already on
  TestPyPI from an earlier release, as the contract 0.5.3 was): already
  installable; it never holds the wait.
- **A package Publish skipped because TestPyPI already holds the same
  build** ("the upload skips it"): the same.
- **A family released from its own repository** (Google Cloud, Okta),
  pinned exactly by the release: installable already; it is in the set
  the take needs, so it is checked like any other.
- **Publish fails**: the wait reaches its bound and names what never
  became installable; `release-watch` already reports the failed
  Publish run.
- **A second take of the same version** later: everything installs at
  once; no wait is visible.
- **The installer's own cache**: a page cached before the upload must
  not make a package look absent; every check asks afresh.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The release-take MUST NOT run the take until every package
  the release published, and every package the umbrella pins at that
  version, is installable from TestPyPI as the take installs it.
- **FR-002**: "Installable" MUST be decided by asking the installer to
  resolve the packages as the take or the run will install them, asked
  afresh (no cached answer), not by a version merely being listed.
- **FR-003**: Every wait MUST have a bound, MUST say once what it waits
  for and then, at intervals, which packages are still not installable,
  and at the bound MUST stop naming each package and the installer's own
  reason.
  *(2026-12-02, at implementation: one resolve names the package its
  resolver stops at, so the wait names that package, and a new line
  names the next one when the reason changes; every package still
  missing is named in turn, not all at once.)*
- **FR-004**: A release whose take did not run because of the bound MUST
  stay done (it never runs again), say so, and print the one command
  that finishes the take.
- **FR-005**: CI's runs that install what a release just published (the
  isolated runs outside the workspace) MUST treat a version as published
  only when it is installable; otherwise they wait within a bound or
  test this checkout's build, as for any unpublished version, and say
  which.
- **FR-006**: The take MUST show the installer's own reason when an
  install fails, and MUST wait within its bound for a version that is
  not yet installable before failing.
- **FR-007**: The rule for "installable" MUST live in one place that the
  release-take, the take and CI's isolated runs all use (Constitution
  VIII), or, where they live in different repositories, MUST be stated
  once and tested in each.
- **FR-008**: Nothing in this feature MAY retry a step that changed
  something (a push, a tag, a commit, an upload): it waits only before
  an install, which changes nothing until it succeeds.
- **FR-009**: The documents that describe the release walk, the take and
  what to do when a run fails right after a release MUST say what this
  feature makes true; the advice to rerun by hand MUST go (Constitution
  X).
- **FR-010**: `just release-watch` MUST say what a release published "is
  there" only when the release's package set is installable (the same
  rule as FR-002); a release listed but not yet installable is said so.
  *(Clarified 2026-12-02.)*

### Key Entities

- **The release's package set**: every project a release published at
  its version, and every project the umbrella pins at that version (the
  families released elsewhere among them).
- **Installable**: the installer, asked afresh, resolves the package at
  its version from the index the take and CI use.
- **The bound**: how long a wait lasts before it stops and says why.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The next release after this feature completes its walk,
  `just release-take patch` then `just release-watch`, with no step done
  by hand: the take succeeds at its first try and every CI run on the
  release's pushes passes without a rerun (specification 003's SC-008
  met).
- **SC-002**: In a rehearsal where one pinned package becomes
  installable only after the umbrella is listed, the take runs only
  after that package installs, and with the bound reached it stops
  naming that package, in 100% of runs.
- **SC-003**: The isolated run's choice between the published version
  and this checkout's build agrees with what the installer can install,
  shown by a test with a version listed but not installable.
- **SC-004**: A failed take prints the package that could not be
  installed and the installer's reason, every time.

## Assumptions

- TestPyPI catches up within minutes of Publish ending; a bound of the
  order the release-take already uses for the umbrella (sixty minutes)
  is ample, and the plan sets it.
- The take lives in the reference configuration's own repository (and
  in every starter, which carries the same recipe from the skeleton);
  its change reaches the reference by the starters' publication and the
  reference's next refresh, as recipe changes do today.
- Asking the installer to resolve without installing is cheap enough to
  repeat every half minute.
- PyPI itself, after 1.0, behaves the same way; nothing here is
  TestPyPI's alone, and the rule needs no change then.
- **Out of scope** (clarified 2026-12-02): the Google Cloud and Okta
  families' repositories. Their CI runs on their own pushes and nightly,
  not in the minutes after a system release; if one meets the race, the
  same rule (`index-knows --installable`) is taken up there under that
  family's own specification. A reminder to apply the rule to every
  other family's code stands in `REMINDERS.md` ("After specification
  015").

## Depends on, and waits on it

- Nothing must be done first.
- Specification 003's SC-008, recorded as not met at 0.1.15.dev1, is met
  by the first release after this feature.
