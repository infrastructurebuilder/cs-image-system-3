# Feature Specification: Each provider's OpenTofu and state packages carry its provider's name

**Feature Directory**: `specs/016-rename-package-consistently`

**Feature Branch**: `feature/016-rename-package-consistently` (from `develop` at `640fdbd1`)

**Created**: 2026-12-03

**Status**: Drafted, 2026-12-03 (widened the same day to the AWS family's two packages, and to the contract package's two stale statements); clarified the same day (four questions); planned the same day ([plan.md](plan.md)); tasks ready the same day; **merged and released, 2026-12-04** ([tasks.md](tasks.md), 36 of 40 tasks): converged (a run appending nothing), squash-merged into `develop` (`ed7a1e2e`), the Google Cloud half merged in its repository (`66c573e`) and released as its 0.2.3, the system released as 0.1.17.dev1 and taken by the reference with its drift check current (SC-001); the follow-ups in the Okta, reference and Google Cloud repositories done (T037-T039). **Complete, 2026-12-04**, under the constitution's definition of done ([tasks.md](tasks.md), 40 of 40)

**Input**: User description: "specify 016 to rename tf-gcp and gcs-state to gcloud-terraform and gcloud-state" (the operator, 2026-12-03, after asking how much effort a rename would be and hearing two sizes: the packages alone, or also the type words that configurations write and records keep); then "Also in 016, I would like to rename tf-ebs-instance-plugin and tf-s3-state-plugin to aws-terraform-ebs-instance and aws-s3-state" (the operator, the same day). The S3 state package's new name became `aws-state` ("instead of aws-s3-state just call it aws-state", the operator, the same day). Then `aws-terraform-ebs-instance` became `aws-tofu-ebs-instance` ("This will serve as separation for how opentofu and terraform are diverging", the operator, the same day): the package emits OpenTofu roots, and OpenTofu and Terraform are diverging. And `gcloud-terraform` became `gcloud-tofu` ("gcloud-terraform should be gcloud-tofu", the operator, the same day), for the same reason: it emits OpenTofu roots too (`tofu-gce`). Then "Add the contract wording to 016" (the operator, the same day): the two statements of the contract package that the convergence of 2026-12-03 found stale and left alone, because any change to that package needs a version of its own.

**Users served**: a plugin author and an adopting team (who read a
provider's packages by their names and should see at once whose they
are, beside `gcloud-runtime` and `aws-runtime`); operators (who install
the providers through the system's extras and write their words in
configurations).

## Why

Two provider families each publish a runtime package that says whose it
is, and two more packages that do not:

| Family | Says whose | Does not |
| --- | --- | --- |
| Google Cloud (its own repository) | `cs-image-system-gcloud-runtime-plugin` | `cs-image-system-tf-gcp-plugin`, `cs-image-system-gcs-state-plugin` |
| AWS (this repository) | `cs-image-system-aws-runtime-plugin` | `cs-image-system-tf-ebs-instance-plugin`, `cs-image-system-tf-s3-state-plugin` |

`tf-gcp` and `tf-ebs-instance` read as Terraform tools (they emit OpenTofu roots, and OpenTofu and Terraform are diverging, so the new names say `tofu`), `gcs-state` and
`tf-s3-state` as storage products; a reader of the system's extras, its
documents or an installed environment has to know the history to group
them by provider.

This feature renames the four:

| Now | After |
| --- | --- |
| `cs-image-system-tf-gcp-plugin` | `cs-image-system-gcloud-tofu-plugin` |
| `cs-image-system-gcs-state-plugin` | `cs-image-system-gcloud-state-plugin` |
| `cs-image-system-tf-ebs-instance-plugin` | `cs-image-system-aws-tofu-ebs-instance-plugin` |
| `cs-image-system-tf-s3-state-plugin` | `cs-image-system-aws-state-plugin` |

so the families read as `gcloud-runtime`, `gcloud-tofu`,
`gcloud-state` and `aws-runtime`, `aws-tofu-ebs-instance`,
`aws-state`.

A plugin's namespace, the prefix a configuration may write before a
type word (`tf-gcp/tofu-gce`), is derived from its distribution's name.
Renaming the distributions therefore renames the namespaces: the
qualified words become `gcloud-tofu/tofu-gce`, `gcloud-state/gcs`,
`aws-tofu-ebs-instance/<word>` and `aws-state/<word>`. The bare
type words themselves (`tofu-gce`, `tf-gcp-pd`, `tf-gcp-gcs`,
`tf-gcp-filestore`, `gcs`, and the AWS family's instance, storage and
state words) are not renamed here: configurations write them in `type:`,
and the system records them as data (`plugin: tf-gcp-pd` in
`meta-state/storage.yaml`), so renaming them would migrate live records
and move every golden, a larger change of its own.

This feature also carries a small correction to the contract package
(`cs-image-system-contract`), left over from the convergence of the
earlier specifications on 2026-12-03 and kept out of it because any
change to that package needs a version of its own:

- Its README gives two refusals in their old form,
  `Plugin <name> is refused: ...`, for `PluginConformanceError` and
  `PluginNamespaceError`. Since specification 004's convergence the
  message is the cause alone, and the logged line is
  `Plugin <name> (<distribution>) is skipped: refused: <cause>`.
- `SessionStatus.renew` (the contract's class; the engine's `SessionInfo` copies it)'s description says the command is printed "when
  it has lapsed". Since specification 003's convergence `just
  preflight` prints it also when the session is absent or too short for
  the expected run.

The published names cost the most outside the code: each is a project
on TestPyPI (and on PyPI at 1.0) with its own trusted publisher, and the
old projects stay on both indexes at their last versions.

## Clarifications

### Session 2026-12-03

- Q: Should the Google Cloud family's repository also be renamed, from `cs-image-system-google-cloud` to a name matching its new packages? → A: No. The repository keeps its name; 016 renames packages and namespaces only.
- Q: When a configuration writes an old prefix, such as `tf-gcp/tofu-gce`, how does the system know which new word to suggest? → A: By a general rule, with no list of old names anywhere: a qualified word whose prefix no installed plugin has, but whose bare word an installed plugin registers, is refused naming the qualified forms the installed plugins offer for it (`gcloud-tofu/tofu-gce`). The contract gains no field.
- Q: Should each of the four old package names get one last release on TestPyPI saying where the package moved? → A: No. The old projects keep their final versions untouched; the release notes and the documents' dated notes say where they moved.
- Q: If an old package is still installed next to its renamed one, so both offer the same bare words, what should happen? → A: Today's ambiguity refusal stands (using the word is refused, naming both qualified forms), and `just preflight` also warns, before any run, when two installed plugins register the same bare words, naming both distributions; the release notes say to reinstall or uninstall the old names.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - The providers install under their new names (Priority: P1)

An operator installs the system with its `aws`, `gcloud` or `all` extra
and gets the renamed packages; a configuration written with bare words
validates, runs and emits exactly as before.

**Why this priority**: it is the rename itself; nothing else matters if
the providers cannot be installed and run under their new names.

**Independent Test**: the reference configuration, which uses both
families, takes the first release of the system that carries the new
names, and its drift check is current with its records unchanged; the
Google Cloud family's acceptance tests and golden pass unchanged; this
repository's goldens do not move.

**Acceptance Scenarios**:

1. **Given** the system's release after this feature, **When** it is
   installed with the `aws`, `gcloud` or `all` extra, **Then** the
   renamed packages are installed and no old name is.
2. **Given** a configuration that writes the providers' words bare (the
   reference configuration, the starters, the fixtures), **When** it
   validates, runs and emits, **Then** its emission and records are
   identical to the release before.
3. **Given** this repository's acceptance tests and the Google Cloud
   family's, **When** they run, **Then** they pass and no golden moves.

---

### User Story 2 - A qualified word says the new namespace, and an old one is refused by name (Priority: P2)

A configuration that writes a qualified word uses the new namespace. One
that still writes an old one (`tf-gcp/…`, `gcs-state/…`,
`tf-ebs-instance/…`, `tf-s3-state/…`) is refused at validation with a
message that names the word to write instead.

**Why this priority**: the namespace moves with the name; a silent
failure, or a refusal that does not say what to write, would cost the
person who wrote the old word more than the rename saves.

**Independent Test**: a whole run with the new qualified words emits the
bare golden (the Google Cloud family's qualified-words test, and the
same for the AWS family's words here); a configuration with an old
qualified word is refused, and the refusal carries the new word.

**Acceptance Scenarios**:

1. **Given** the new qualified words, **When** a configuration is run,
   **Then** it emits exactly what the bare words do.
2. **Given** a configuration writing an old qualified word, **When** it
   is validated, **Then** it is refused, naming the word to write under
   the new namespace.

---

### User Story 3 - The old names point to the new (Priority: P3)

A person who finds an old package name on TestPyPI, or in an old
document, learns that the package has moved and under what name.

**Why this priority**: the old projects stay on the indexes; a reader
should not install a dead name thinking it current.

**Independent Test**: the documents of this repository, the Google Cloud
family's and the Okta plugin's name the new packages only, apart from a
dated note of the rename; the releases that first carry the new names
say where the old names went.

**Acceptance Scenarios**:

1. **Given** the documents of the three repositories, **When** they are
   searched for the old names, **Then** they appear only in a dated note
   of the rename and in history.
2. **Given** the first releases under the new names, **When** their
   notes are read, **Then** they say which packages were renamed, from
   what to what.

---

### Edge Cases

- **A tree that writes no qualified word** (the reference configuration,
  every starter today): unaffected beyond the extras it installs.
- **An environment holding an old package beside its new one** (an
  upgrade in place), clarified 2026-12-03: using a bare word both
  register is refused, naming both qualified forms (today's ambiguity
  refusal), and `just preflight` warns before any run (FR-010); the
  release notes say to reinstall or to uninstall the old names. Nothing
  removes a package by itself.
- **A mistyped prefix** (`gcloud-tof/tofu-gce`): refused by the same
  rule as an old one, naming the qualified forms that exist for the bare
  word. A qualified word whose bare word no installed plugin registers
  keeps today's refusal (the type is unknown, the installed plugins'
  words listed).
- **The type words that still begin `tf-gcp-`** (`tf-gcp-pd`,
  `tf-gcp-gcs`, `tf-gcp-filestore`) and the AWS family's type words:
  unchanged, by this feature's scope.
- **Specification 007** (the AWS family moved to its own repository,
  planned, not built) names the old AWS package names; its plan is
  brought to the new names when it is next worked.
- **New projects per day**: an index limits how many new projects an
  account creates in a day; this feature creates four, which may take
  more than one day.
- **PyPI** keeps the old names' last versions; at 1.0 the new names are
  created there, as on TestPyPI now.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The four packages MUST be published under their new names
  (the table above), with their import packages renamed to match, and
  MUST NOT be published under the old names again: no last "moved"
  release either (clarified 2026-12-03); the old projects keep their
  final versions untouched, and US3's release notes and dated notes say
  where they went.
- **FR-002**: The system's `aws`, `gcloud` and `all` extras, and every
  pin and check of this repository that names the renamed packages, MUST
  name the new ones.
- **FR-003**: A configuration that writes the providers' words bare MUST
  validate, run, emit and record exactly as before the rename.
- **FR-004**: The plugins' namespaces MUST be `gcloud-tofu`,
  `gcloud-state`, `aws-tofu-ebs-instance` and `aws-state`; a
  qualified word under them MUST work as its bare word does.
- **FR-005**: A qualified word under an old namespace (`tf-gcp/`,
  `gcs-state/`, `tf-ebs-instance/`, `tf-s3-state/`) MUST be refused at
  validation, naming the word to write under the new namespace. The
  rule is general (clarified 2026-12-03): a qualified word whose
  namespace no installed plugin has, but whose bare word an installed
  plugin registers under that classification, is refused naming the
  qualified forms the installed plugins offer for that bare word. No
  list of former namespaces is kept anywhere, and the contract gains no
  field for it.
- **FR-006**: The bare type words MUST NOT change.
- **FR-007**: The documents of this repository, the Google Cloud
  family's, the Okta plugin's and the starters MUST name the new packages
  and namespaces; the old names appear only in a dated note of the
  rename (Constitution X).
- **FR-008**: The Google Cloud family's first release under the new
  names, and the system's first release carrying the new names, MUST say
  which packages were renamed and from what, and that an environment
  upgraded in place should be reinstalled or have the old names
  uninstalled.

- **FR-009**: The contract package's README MUST give the conformance
  and namespace refusals in the form the loader logs them (the cause
  alone, in `Plugin <name> (<distribution>) is skipped: refused:
  <cause>`), and `SessionStatus.renew`'s description MUST say every case
  in which the command is printed (the session absent, lapsed, or too
  short for the expected run). The contract package takes a version of
  its own for it (the next patch, 0.5.5), and nothing else of the
  contract changes.

- **FR-010**: `just preflight` MUST warn when two installed plugins
  register the same bare word under one classification for different
  classes (the case in which using the word bare is refused as
  ambiguous), naming both distributions and the words they share, as a
  line of its report; the warning alone does not stop a run (using such
  a word is refused already). One class registered by several plugins
  is not ambiguous and is not warned of. The check is general: it keeps
  no list of old names, and a normal install (the reference
  configuration's, the fixtures') prints no such warning.
- **FR-011**: A test MUST show that, with an old package and its renamed
  one both installed, a configuration using one of their bare words is
  refused naming both qualified forms, and `just preflight` warns naming
  both distributions.

### Key Entities

- **A provider's package**: a distribution on TestPyPI (and PyPI at
  1.0), with its import package and the plugin it registers.
- **A namespace**: the prefix of a qualified word, derived from the
  distribution's name.
- **A type word**: what a configuration writes in `type:` and the system
  records; unchanged here.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: The reference configuration takes the system's first
  release carrying the new names with its drift check current and its
  records unchanged.
- **SC-002**: No golden, this repository's or the Google Cloud
  family's, moves.
- **SC-003**: A whole run with the new qualified words emits the bare
  golden, and a configuration with an old qualified word is refused,
  naming the new word, in 100% of runs, for each renamed package.
- **SC-004**: No current document in the three repositories names an
  old package or namespace outside a dated note.

- **SC-005**: The contract package's README and `SessionStatus`'s
  description name no refusal form and no case of printing the renew
  command that the system does not produce, and the contract's version
  moves by one patch for it.

## Assumptions

- No one but the operator uses these packages today (the operator,
  2026-11-25: "No one is actively using this project at the moment
  except me"), so the old qualified prefixes are refused with a pointer
  rather than accepted for a transition period.
- The operator registers the four new projects' trusted publishers on
  TestPyPI before the first release under each new name; that step is
  the operator's, on the index's website.
- The Google Cloud family's three packages keep releasing together under
  one number; the AWS family's two release with this repository's
  workspace version, as today.
- The Google Cloud family's repository keeps its name,
  `cs-image-system-google-cloud` (clarified 2026-12-03); its links and
  trusted publishers' repository do not change.
- The other packages and families are unaffected, apart from the
  contract package's two statements (FR-009), whose new patch every
  range in use (`>=0.5,<0.6`, and the Okta plugin's `>=0.5,<0.7`)
  already admits.

## Depends on, and waits on it

- Nothing must be done first.
- The Google Cloud family's repository changes and releases first (its
  two renames), then this repository (its two renames, the extras and
  pins), then a release of the system and the reference's take.
- Specification 007 (the AWS family's own repository) is planned on the
  old AWS names; it takes the new ones when it is next worked.
