# Feature Specification: The Packer image builder is installed from its own releases, and this repository holds no copy of it

**Feature Directory**: `specs/023-packer-plugin-leaves`

**Feature Branch**: `feature/023-packer-plugin-leaves` (made from
`develop` at `cb776580` when planning started, 2026-12-10)

**Created**: 2026-12-10

**Status**: In progress, 2026-12-11: 40 of 50 tasks done (T001-T038,
and T049-T050, which `/speckit-converge` appended and which are done);
T039 onward (the commit and push, the merge, the reference
configuration and the release) wait on the operator's word. Tasks
ready 2026-12-11 ([tasks](tasks.md)). Planned 2026-12-10 ([plan](plan.md)); clarified the same day (its three questions answered: Clarifications); drafted the same day

**Input**: User description: "the packer plugin leaving
cs-image-system-3" (the operator, 2026-12-10). The other half of the
Packer image builder's move: its own repository's specification 001
([infrastructurebuilder/cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin),
`specs/001-relocate-packer-plugin`, complete 2026-12-10) carried the
plugin there with its history and released 0.2.0 from there; that
specification left to this repository the removal of its own copy and
the two questions only this repository can answer: how the system
installs the plugin once it is released from its own repository, and
what this repository's own tests bake through.

**Users served**:

- operators and an adopting team, who install the system and bake
  their images through the Packer image builder: after the move they
  install it by naming the `packer` extra (and are told so when they
  do not), and every command behaves and emits as before;
- a plugin author, the owner of the Packer image builder, who changes
  it in one place, its own repository, and nowhere else;
- the operator who releases, whose system release stops building and
  publishing a second copy of the plugin under the same name;
- developers and agents who change the core here, who change the kit,
  the engine or the other plugins without the plugin's sources in the
  workspace.

**Advances (GOALS.md)**: "Be entirely plugin-based": the image builder
every bake goes through becomes a plugin the system resolves and loads
from its own release, the system acting as the plugin manager, and no
longer a package of the system's own workspace. It changes nothing a
bake does.

## Why

Until now the Packer image builder (`cs-image-system-packer-plugin`,
`cs_image_system.packer_plugin`) lived in this repository's workspace
(`packages/packer-plugin`), released with every system release on the
system's version line. Its own repository now builds, tests and
releases it on a line of its own (0.2.0 published 2026-12-10), so there
are two copies of one plugin under one name, released from two places
on two version lines. A change made to one copy is not in the other;
this repository's release would go on publishing 0.1.x builds of a
plugin whose owner releases 0.2.x.

The plugin is not optional: Packer is the only means the system has of
building images (`docs/DESIGN.md`, Q6), so the default install has
always carried it, and this repository's shared fixture and golden, and
its end-to-end bakes on the local docker daemon, bake through it.

## Clarifications

### Session 2026-12-10

- Q1: How does the system install the Packer image builder once it is
  released from its own repository: a default dependency of
  `cs-image-system`, or an extra an operator names? → A: **an extra**,
  `cs-image-system[packer]`, and in `all` (the operator: "1:b"). A bare
  install no longer carries an image builder, as it carries no runtime
  today; a tree whose `type:` words name the Packer builder needs the
  extra, and the system's table of words and extras says so when it is
  missing, as it does for the providers.
- Q2: Does this repository's suite keep baking through Packer once its
  copy is gone? → A: **yes**, with the plugin taken from the index by
  its range (the operator: "2:a"): the shared fixture's Packer builder,
  the golden's Packer files, the docker bake legs, the modification
  tests and the `packer` version checks stay (the fixture's `packer`
  requirement, version-checked in a whole run, and the engine's lookup
  that reaches the checker by name and by type); only the cases that
  prove the plugin itself leave (among them the checker's own reading
  of `packer`'s output).
- Q3: When an operator installs the system with the `docker` extra,
  should that also install the Packer image builder? → A: **No** (the
  operator: "A"): the `docker` extra brings only the docker runtime and
  its roots; a docker tree that bakes installs `[docker,packer]`, and
  the quickstart and the operations guide say so.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The system installs the Packer image builder from its own releases (Priority: P1)

An operator installs the system with the `packer` extra (Clarification
Q1) and gets the Packer image builder from its own repository's
releases, by a range on its line, and every configuration that bakes
through it validates, generates and bakes as before. An operator who
installs without the extra is told which extra their tree needs.

**Why this priority**: this is what an operator meets; nothing they
run may change.

**Independent Test**: install a system release made after the move in
an empty environment with the `packer` extra, the way the operations
guide says; the Packer image builder installed is the plugin's own
release, inside the declared range, and a configuration with Packer
image builders validates and generates as before. Without the extra,
`validate` on that configuration names the `packer` extra in its one
line.

**Acceptance Scenarios**:

1. **Given** an empty environment, **When** the operator installs the
   first system release after the move with the `packer` extra, as the
   guide says, **Then** the Packer image builder installed is one of the
   plugin's own releases (0.2.0 or later, below the next series), and no
   release of the system's own line of the plugin is installed.
2. **Given** the same release installed without the extra, **When**
   `validate` runs on a tree whose image builders use a Packer word,
   **Then** it refuses in one line that names the `packer` extra, as it
   names a missing provider's extra today.
3. **Given** the reference configuration (cs-image-system-testconfig),
   **When** it takes that release, installed with the extras its own
   `type:` words need (the `packer` extra among them), **Then** its drift
   check exits 0.
4. **Given** a configuration whose image builders use the bare word,
   the qualified word or an older key, **When** it loads, **Then** each
   loads as the one Packer builder, as before.

---

### User Story 2 - This repository holds no copy of the plugin (Priority: P2)

A developer changes the kit, the engine or another plugin here, and the
workspace holds no Packer image builder of its own: the plugin's
sources, tests, README and release entry are gone, and nothing here
imports the plugin unless it takes it from the index.

**Why this priority**: the other half of the move (Constitution VI and
VIII: one source per fact, one place per plugin).

**Independent Test**: this repository's acceptance tests pass with the
workspace's package list holding no Packer image builder, a search
finding no source of it here, and nothing skipped for its absence.

**Acceptance Scenarios**:

1. **Given** this repository after the move, **When** its acceptance
   tests run, **Then** they pass, skip nothing, and the workspace holds
   one package fewer.
2. **Given** this repository's tests, **When** the move is done,
   **Then** no case here proves what the plugin's own repository
   proves of the plugin (its research R7's eleven rows), and every case
   that proves the engine, the kit or another plugin through a Packer
   emission still passes.
3. **Given** this repository's suite, **When** it needs a Packer
   emission to prove anything, **Then** it takes the plugin from the index
   by its range (Clarification Q2), never from a source path in this
   repository.

---

### User Story 3 - The system's release publishes only what is its own (Priority: P3)

The operator who releases cuts the next system release, and it neither
builds nor publishes the Packer image builder; the plugin's releases
come only from its own repository.

**Why this priority**: two publishers of one name on two lines is the
confusion the move ends; once the system names the plugin's own line,
a 0.1.x build from here would never be installed, only published.

**Independent Test**: a dry run of the system's release lists what it
would build and publish, and the Packer image builder is not among
them; after the release, the index's newest 0.1.x of the plugin is the
one published before the move.

**Acceptance Scenarios**:

1. **Given** the release's list of the packages it builds and
   publishes (`published_members`), **When** it is read, **Then** the
   Packer image builder is not among them.
2. **Given** the release that follows the move, **When** it is
   published, **Then** every run it started passes, no new release of
   `cs-image-system-packer-plugin` appears on the index from this
   repository, and the release names the plugin by a range on its own
   line.

---

### Edge Cases

- **The plugin's line and the system's line.** The plugin's own
  releases are 0.2.x; the system's are 0.1.x. The system's range on the
  plugin is on the plugin's line, and the release pins it exactly in its
  commit and tag as it does the families' (the newest release inside
  the range, the range put back after), so a release is reproducible.
- **The families and the Okta plugin.** Their test groups name the
  plugin `>=0.1.1x.dev1,<0.2`, taking this repository's 0.1.x builds;
  after the move no new 0.1.x appears, so they stay on the last one
  published from here until each widens its range, which is that
  repository's own change. They install the system's test kit, not the
  whole system, so the system's new range on the plugin does not
  conflict with theirs. Their ranges are recorded as owed, not changed.
- **A tree that pins an old system.** A configuration repository that
  installs a system released before the move gets the plugin's copy
  released with it (0.1.x); nothing in this specification changes such
  an install.
- **The shared golden.** The Packer files of this repository's golden
  are the plugin's output. If the plugin from its own release emits
  them byte for byte (its own repository proved its golden's 24
  `pckr-docker` files identical to this repository's at 0.1.22.dev1),
  the golden does not move; if it moves, each moved file is read (IV).
- **The test kit's declared contract floor.** The plugin's repository
  found, while proving the low end of its ranges, that the kit declares
  the contract `>=0.5,<0.6` while it needs 0.5.8. That defect is not
  this specification's and blocks no named user (the plugin's
  repository raised its own floor); it waits for a change that touches
  the kit (Development Workflow).
- **This repository's trusted publisher.** The index's project
  `cs-image-system-packer-plugin` trusts both this repository's
  workflow and the plugin's own. Removing this repository's trust is a
  setting only the operator's browser makes; until it is made, the
  release's refusal to build the plugin is what keeps a 0.1.x from
  being published.
- **The modification tests and other recipes** that bake through the
  local daemon (`just test-mods`, the docker bake legs of
  `full-test`) bake through Packer: they keep doing so with the plugin
  from the index (Clarification Q2).
- **A bare install bakes nothing.** With the plugin an extra
  (Clarification Q1), `uv tool install cs-image-system` carries no image
  builder; a tree with Packer words is refused at `validate` in one line
  naming the `packer` extra. The `all` extra includes it.
- **The docker extra.** The docker plugin's runtime bakes its images
  through Packer, but the `docker` extra does not bring the Packer image
  builder (Clarification Q3): each extra stays one
  concern, as the table maps each word to one extra. A docker tree that
  bakes installs `[docker,packer]`; one that installs `[docker]` alone
  and names a Packer word is refused at `validate` in one line naming
  the `packer` extra.
- **The reference configuration's and the starters' copies of the
  table.** The starters' `Justfile` here carries the words-to-extras
  table, held equal to the system's by a test, and gains the Packer
  words with it. The reference configuration's `Justfile` carries its
  own copy of the table, which it uses to install the release it takes:
  without the Packer words there, it would install no image builder and
  its drift check would fail. That copy gains the Packer words on the
  reference configuration's own `develop` before it takes the release
  (never its `main` directly).
- **An adopting tree's copy of the recipe.** A tree whose `Justfile`
  copied the skeleton's `extras` recipe keeps the old one. When it
  takes this release it installs without `packer`, and `validate`
  refuses in one line naming `cs-image-system[packer]`; the operations
  guide tells it to copy the new recipe or add `packer` to its
  install.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The system MUST install the Packer image builder through
  an extra, `cs-image-system[packer]`, and through `all`, from the
  plugin's own releases, by a range on its own line that admits 0.2.0
  and excludes the next series (Clarification Q1). A default install
  MUST NOT carry it.
- **FR-001a**: The system's table of `type:` words and extras MUST map
  every word the Packer image builder registers (the bare `packer`, its
  qualified form, and the older keys `packer-ebs`, `packer-gce`,
  `packer-docker`) to the `packer` extra, so that `validate` on a tree
  that names one without the plugin installed refuses in one line
  naming the extra; the starters' copy of the table MUST say the same,
  held equal by the test that holds it today; the operations guide's
  and the quickstart's install lines MUST name the extra where a tree
  bakes images (the quickstart's local docker bake installs
  `[docker,packer]`). The `docker` extra MUST NOT bring the Packer image
  builder.
- **FR-002**: The workspace MUST no longer hold the plugin: its
  package, its sources, its tests and its README leave
  `packages/packer-plugin`, with every workspace entry, type-check path,
  test path, editor setting and pin that names it as a workspace member.
  Its history stays in this repository's history and, carried, in its
  own repository's kept branch.
- **FR-003**: This repository's tests MUST NOT prove what the plugin's
  own repository proves of the plugin: of the cases of the plugin's
  research R7 (its eleven rows, carried and passing there), the part
  that proves the plugin itself leaves this repository's suite. Every
  case, or part of one, that proves the engine, the kit, a runtime or
  another plugin through a Packer emission stays and passes (the
  engine's lookup of the `packer` checker; the default-os plugin's
  archive order; research R7, plan D3).
- **FR-004**: Where this repository's suite still needs the Packer
  image builder (the shared fixture's Packer builder, the golden, the
  docker bake legs, the modification tests, the fixture's `packer`
  requirement version-checked in a whole run and the engine's lookup
  of the `packer` checker), it MUST take the plugin from the index by its range
  (Clarification Q2), and nothing in this repository may import the
  plugin from a source path of its own. These keep baking through
  Packer as before.
- **FR-005**: The system's release MUST NOT build or publish the Packer
  image builder, and MUST name it by its range as it names the families
  (pinned exactly in the release's commit and tag, at the newest release
  inside the range, the range put back after). The release's own tests
  MUST hold that it builds and publishes only the workspace's packages.
- **FR-006**: With the plugin installed from its own release, every
  command MUST behave and emit as before: the golden does not move, or
  each moved file is read file by file; the reference configuration's
  drift check exits 0 on the first release after the move.
- **FR-007**: Every statement the move makes false MUST be corrected
  (Constitution X): this repository's README, `docs/CONFIGURATION.md`
  (section 6 links the plugin's own `docs/CONFIGURATION.md` as the one
  source of the builder's fields and keeps only what is the system's),
  `docs/OPERATIONS.md`, `docs/DAILY_DRIVER.md`, `docs/INCIDENTS.md`,
  `docs/PLUGINS.md`, `docs/WRITING_A_PROVIDER.md`, `docs/DESCRIPTION.md`,
  `docs/DESIGN.md` §1's progress record, the READMEs of the packages
  that link the plugin's README by a relative path, comments and
  docstrings, and `specs/README.md`'s paragraph on the repositories
  that release their own; a relative
  link into `packages/packer-plugin` becomes a link to the plugin's own
  repository.
- **FR-008**: The workspace's other packages that name the plugin (the
  docker plugin's `test` extra) MUST name it by a range on its own line.
- **FR-009**: The release that follows the move MUST be published with
  every run it started passing, and taken by the reference
  configuration with its drift check green (the definition of done,
  condition 5).
- **FR-010**: The reference configuration's copy of the words-to-extras
  table MUST gain the Packer words on its own `develop` before it takes
  the release, so its install carries the `packer` extra (FR-009).
- **FR-011**: What the move leaves owed elsewhere MUST be recorded, not
  made: the families' and the Okta plugin's test ranges on the plugin;
  the removal of this repository's trusted publisher on the index's
  project (the operator's own setting); and the statements the move
  makes false in the plugin's own repository (its manifest's and dev
  group's comments, its package README and its release guide, which
  say this repository pins the plugin exactly).

### Key Entities

- **The Packer image builder**: the distribution
  `cs-image-system-packer-plugin` (import `cs_image_system.packer_plugin`,
  registered word `packer`, older keys `packer-ebs`, `packer-gce`,
  `packer-docker`), released from
  `infrastructurebuilder/cs-image-system-packer-plugin` on the 0.2.x
  line.
- **This repository's copy**: `packages/packer-plugin`, last released
  from here as 0.1.22.dev1; and what names it here (26 files outside
  the package at `cb776580`, listed in the plugin's own plan).
- **The system's release**: the `cs-image-system` distribution and its
  extras, which name every plugin a default install or an extra brings.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: A search of this repository's tracked files outside
  `specs/` and the history finds 0 sources of the Packer image builder
  and 0 relative links into `packages/packer-plugin`; the workspace
  holds one package fewer.
- **SC-002**: This repository's acceptance tests pass with 0 cases
  skipped; its full proof passes on every leg it has after the move.
- **SC-003**: An install of the first system release after the move
  with the `packer` extra, done as the operations guide says in an empty
  environment, holds the plugin at 0.2.0 or later from its own releases;
  a configuration with Packer image builders validates and generates in
  it. An install without the `packer` extra holds no release of the
  plugin, and `validate` on a configuration whose other words it does
  install (the standard-docker starter under `[docker]`) exits non-zero
  with one line naming the `packer` extra.
- **SC-004**: That release adds 0 releases of
  `cs-image-system-packer-plugin` to the index; every run it started
  passes; the reference configuration's drift check exits 0 with it.
- **SC-005**: 0 cases, or parts of cases, in this repository's suite
  prove the plugin itself; of the eleven proofs the plugin's own
  repository carries, only the parts that prove the library's
  `packer_variable` (row 2), the meta-state's build record (row 3),
  the default-os plugin's archive order (row 10) and the engine's
  lookup (row 11) stay here, as research R7 says.

## Assumptions

- The plugin's repository is the plugin's one source from now on: its
  0.2.0 is published, installable, and emits the same Packer files as
  this repository's copy at 0.1.22.dev1 (its specification 001, T015,
  T030 and T051).
- The plugin's name, import package, registered word, older keys and
  entry point do not change.
- Since the cut (0.1.22.dev1), this repository changed the plugin once,
  by a pin on the kit (`2fd66f49`); nothing that would need carrying
  there. Any change made to `packages/packer-plugin` here before this
  specification lands is carried to the plugin's repository first.
- The families, the Okta plugin and the starter tree are not changed by
  this specification (their own repositories): the families and Okta
  install the plugin by a test range of their own, not through the
  system's extras, and the starter tree carries no copy of the table.
  The reference configuration is changed only by FR-010, on its own
  `develop`, and by taking the release as every release is taken.
- No live bake on a cloud runtime is part of this specification: the
  plugin's behaviour does not change, and the local docker bakes are
  the end-to-end proof here (Additional Constraints).
- The release after the move is an interim release (Constitution,
  Additional Constraints); whether it needs the full proof is said when
  the plan names it.
