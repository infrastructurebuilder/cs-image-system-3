# Implementation Plan: Each provider's OpenTofu and state packages carry its provider's name

**Branch**: `feature/016-rename-package-consistently` | **Date**: 2026-12-03 | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/016-rename-package-consistently/spec.md`

## Summary

Four distributions are renamed with their import packages, package
directories and namespaces: the Google Cloud family's `tf-gcp` and
`gcs-state` become `gcloud-tofu` and `gcloud-state` (in its own
repository, released as 0.2.3 with `gcloud-runtime`), and this
repository's `tf-ebs-instance` and `tf-s3-state` become
`aws-tofu-ebs-instance` and `aws-state` (released with the workspace).
The umbrella's extras and its table of namespaces name the new ones; the
bare type words do not change, so no golden moves. Two general rules,
keeping no list of old names, serve the person who still writes or
installs an old name: the engine refuses a qualified word whose prefix
no installed plugin has, naming the qualified forms installed for its
bare word; and `just preflight` warns when two installed plugins
register the same bare words with different classes. The contract
package takes 0.5.5 for its two stale statements (research R1 to R7).

## Technical Context

**Language/Version**: Python 3.13
**Primary Dependencies**: none new
**Storage**: none; the records name type words only (R1)
**Testing**: pytest through `just test` (this repository and the Google
Cloud family's); a new test of the prefix rule; a new test of the shared
bare words with two stand-in plugins; the existing tests renamed
**Target Platform**: wherever the system is installed; TestPyPI for the
new projects
**Project Type**: a rename across three repositories, two small engine
rules, and the documents
**Performance Goals**: none
**Constraints**: patch-only versions; TestPyPI until 1.0; the type words
and the goldens do not move; nothing is published under an old name
again; the reference changes only with the operator's word
**Scale/Scope**: four packages; 19 test files and 15 documents
here, about 10 files in the family's repository, three in the Okta
plugin's, one comment in the reference

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | A plugin author, an adopting team, operators (the spec's users served) | Pass |
| II. Acceptance is executable | Both repositories' `just test` with unmoved goldens; the two new tests; the release and the reference's take (quickstart) | Pass |
| III. Nothing irreversible by default | No run, no apply; the old projects stay on TestPyPI untouched; nothing removes a package by itself | Pass |
| IV. The emission is the contract with the past | No golden moves (SC-002); neither golden names a package (R1) | Pass |
| V. Public by construction | Names only; no secret | Pass |
| VI. Layers and no interference | The two rules are the engine's and read the registry the kit provides; the kit and the contract gain no member; no plugin imports another (the AWS root's test borrowing the S3 kind is a test, as today) | Pass |
| VII. Budget, subtraction | Below | Pass |
| VIII. One source per fact | The namespace stays derived from the distribution; the extras' namespaces are regenerated and held by `tests/test_extras.py`; versions come from the manifests | Pass |
| IX. Tests guard behaviour | The new tests assert what is refused and the names a line carries, not its sentence | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured at `6472abf3` (this repository) and `51fd5e3` (the family's),
2026-12-03.

| Measure | Today | Expected | Reason for any growth |
| --- | --- | --- | --- |
| Source lines here (`packages/*/src`, `src`) | 51,580 | +30 to +70 | the prefix rule (R2) and the preflight check (R3); the renames themselves are 0. **Over, 2026-12-04: +105** (`orchestrator.py` +40, `preflight.py` +44, `loader.py` +9, `cli.py` +8, `load_failures.py` +4), after a review's trim (the preflight no longer loads every plugin a second time; discovery keeps each plugin's distribution). Why: the refusal is a class of its own carrying the word, the prefix and the forms (the tests read them, Constitution IX); the warning needs each namespace's distribution, which discovery did not keep; an unusable plugin registering the bare word must not hide the installed form (one more branch) |
| Source lines, the family's (`packages/*/src`) | 3,161 | 0 | renames only |
| Workspace packages here | 18 | 18 | renamed, not added |
| Contract protocol members | unchanged | 0 | FR-009 changes two statements, no member |
| Test lines here | 49,716 | +120 to +220 | the prefix rule's test (each old prefix, a mistyped one, an unknown bare word) and the shared-words test (two stand-in plugins, refusal and warning, a clean workspace). **Over, 2026-12-04: 362** (`tests/test_unknown_prefix.py` 158, `tests/test_shared_bare_words.py` 204), after a review's trim. Why: the two stand-in plugins are built and discovered from entry points of the test's own (about 60 lines), and the review asked for two cases the plan did not list (an unusable plugin registering the bare word; two classes, so the bare word is not offered) |
| Test lines, the family's | 4,723 | 0 to +10 | renames; the qualified-words test writes the new prefixes |

**Actual (T030, 2026-12-04):** source here 51,689 (+109: the two rules +105, the contract's `renew` docstring +4); the Google Cloud family's source 3,161 (0); workspace packages 18 (18); contract protocol members 0; test lines here 50,078 (+362, the two new test files; the renamed tests net 0); the family's tests 4,723 (0). Over its range: the two rules and their tests, with the reasons in their rows.

### Statements this change makes false (Principle X)

This repository:

- `README.md` (~123-130), `docs/CONFIGURATION.md`, `docs/DAILY_DRIVER.md`,
  `docs/DESCRIPTION.md`, `docs/DESIGN.md`, `docs/GLOSSARY.md`,
  `docs/OPERATIONS.md`, `docs/PLUGINS.md`: the package names, their
  links (into the family's repository too) and the qualified words.
- The READMEs of the two renamed packages (their titles, entry points,
  source links), and of `aws-runtime-plugin`, `base` (its namespace
  examples ~292, ~350, and its list ~1358-1376), `docker-plugin`,
  `hashicorp-utils`, `local-state-plugin`, `system`, `tofu-roots`.
- `packages/hashicorp-utils/src/cs_image_system/hashicorp_utils/collector.py`
  ~18 (a docstring); `.vscode/settings.json`; the fixture's
  `cfg/executables.yml` comment.
- `packages/contract/README.md` (~405, ~417) and
  `packages/contract/src/cs_image_system/contract/session.py` ~30
  (FR-009).
- `specs/007-relocate-aws-provider/plan.md`: a dated note that the AWS
  two were renamed (the spec: brought to the new names when next
  worked). `docs/INCIDENTS.md` and the other specifications are history
  and stay.

The Google Cloud family's repository: every README; the root
`pyproject.toml`, `Justfile`, `scripts/release`, `scripts/full-test-legs`;
the tests named in R1.

The Okta plugin's repository: its `pyproject.toml` development
dependencies and sources, `tests/test_aws_only_in_instance.py`, its
fixture's comment.

The reference configuration: `cfg/executables.yml:33` (a comment; with
the operator's word).

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

- **D1. Versions** (R4). **Default**: the family's three at 0.2.3; the
  AWS two at the next workspace version; the contract at 0.5.5; the
  kit, `hashicorp-utils` and `tofu-roots` unchanged.
  *Changed 2026-12-04 (the operator, "A")*: correcting the AWS names in
  the kit's, `hashicorp-utils`' and `tofu-roots`' READMEs (and one
  docstring of `hashicorp-utils`) changes what those libraries publish,
  which the isolated runs refuse under a published version; so the kit
  moves to **0.2.6** and the Terraform line to **0.2.5** (`just sdk-bump
  kit last`, `just sdk-bump terraform last`), published with the
  system's release.
- **D2. Where the prefix rule lives** (R2). **Default: the engine**,
  where it raises the unknown type; no kit release. Alternative: the
  kit's `UnknownTypeError` (kit 0.2.6).
- **D3. The import packages and directories** (data model). **Default**:
  renamed with the distributions; the modules inside keep their names.
- **D4. The release gate** (R7). **Default: light**
  (`just release-take patch`): the emission is proven unchanged by the
  acceptance tests and the install by the take; no live cycle.
- **D5. The Okta plugin's repository and the reference** (R5). The
  Okta plugin's development dependencies follow after the system's
  release, on its `develop`; the reference's one comment changes only
  with the operator's word.

## Project Structure

### Documentation (this feature)

```text
specs/016-rename-package-consistently/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R7
├── data-model.md        # the names, namespaces, resolution, contract 0.5.5
├── quickstart.md        # the proof
├── contracts/
│   └── renamed-names.md # the extras, the refusal, the warning, the notes
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code

```text
# the Google Cloud family's repository (cs-image-system-google-cloud)
packages/tf-gcp-plugin/      -> packages/gcloud-tofu-plugin/   (cs_image_system.gcloud_tofu_plugin)
packages/gcs-state-plugin/   -> packages/gcloud-state-plugin/  (cs_image_system.gcloud_state_plugin)
pyproject.toml, Justfile, scripts/release, scripts/full-test-legs, tests/, READMEs

# this repository
packages/tf-ebs-instance-plugin/ -> packages/aws-tofu-ebs-instance-plugin/ (cs_image_system.aws_tofu_ebs_instance_plugin)
packages/tf-s3-state-plugin/     -> packages/aws-state-plugin/             (cs_image_system.aws_state_plugin)
pyproject.toml                   # extras, sources, test and type-check paths
src/cs_image_system/extras.py    # EXTRAS namespaces
packages/engine/src/cs_image_system/engine/orchestrator.py        # the prefix rule (R2)
packages/engine/src/cs_image_system/engine/commands/preflight.py  # shared bare words (R3)
packages/system/src/cs_image_system/system/cli.py                 # preflight prints them
packages/contract/README.md, packages/contract/src/cs_image_system/contract/session.py, packages/contract/pyproject.toml (0.5.5)
tests/test_unknown_prefix.py (new), tests/test_shared_bare_words.py (new), the tests renamed
docs/, README.md, package READMEs

# the Okta plugin's repository
pyproject.toml, tests/test_aws_only_in_instance.py, tests/instance/fixture/cfg/executables.yml
```

**Structure Decision**: a rename in place: no package is added or
removed in either repository, and the two rules are added where the
engine already refuses and reports.

## Delivery order

1. **The family's repository**, on a feature branch there: rename,
   tests, `just test` (golden unchanged); the operator registers its two
   pending trusted publishers; the family's release 0.2.3 and its GitHub
   release note (FR-008).
2. **This repository**: tests first for the two rules (seen to fail);
   the two rules; the renames; the extras and pins; the contract at
   0.5.5; `uv lock`; the documents; `just test` (no golden moved).
3. Converge; the squash-merge; the operator registers this
   repository's two pending trusted publishers.
4. **The release** (light, D4) with a GitHub release on its tag naming
   the renames and the reinstall advice (FR-008);
   the reference's take and drift check (SC-001).
5. **The Okta plugin's repository**: its development dependencies and
   tests, on its `develop`; **the reference's comment**, with the
   operator's word.

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| Two engine rules (+30 to +70 lines) and their tests | The clarifications of 2026-12-03: an old prefix refused naming the new word, and an old package left beside its new one warned of before a run | Without them, an old prefix tells the operator to install an extra already installed, and a leftover package shows only when a run refuses a word |
| Four new TestPyPI projects and their publishers | The rename itself (FR-001) | Keeping the old names is the feature not done |

## Definition of done (constitution 1.3.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/016-rename-package-consistently` into
   `develop`, the branch kept; the family's branch merged in its own
   repository likewise.
4. The family's 0.2.3 and the system's next release published, every
   run they started passing, and the reference's take with its drift
   check current (SC-001).
5. `spec.md`'s status line and row 016 of `specs/README.md` say
   **complete**, with the date.
