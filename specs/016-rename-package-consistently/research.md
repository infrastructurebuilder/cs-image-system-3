# Research: Each provider's OpenTofu and state packages carry its provider's name

Measured on `feature/016-rename-package-consistently` at `6472abf3`
(this repository) and `develop` at `51fd5e3` (the Google Cloud family's
repository), 2026-12-03.

## R1. What carries the old names today

**This repository** (outside `ATTIC/`, `uv.lock` and `specs/`):

| Where | What |
| --- | --- |
| `packages/tf-ebs-instance-plugin/` | the distribution `cs-image-system-tf-ebs-instance-plugin`, import package `cs_image_system.tf_ebs_instance_plugin`, entry point `tf-ebs-instance-plugin`, its README and tests |
| `packages/tf-s3-state-plugin/` | the distribution `cs-image-system-tf-s3-state-plugin`, import package `cs_image_system.tf_s3_state_plugin`, entry point `tf_s3_state_plugin`, its README and tests |
| `pyproject.toml` | the `aws`, `gcloud` and `all` extras (the AWS two pinned `==` the workspace version, the Google Cloud three by `>=0.2,<0.3`) and the workspace sources |
| `src/cs_image_system/extras.py` | `EXTRAS`: each extra's namespaces (`tf-ebs-instance`, `tf-s3-state`, `tf-gcp`, `gcs-state`) |
| `.vscode/settings.json` | the two source paths |
| tests | 21 files: imports of the two import packages, qualified words (`tf-ebs-instance/…`, `tf-s3-state/…`), distribution names in metadata tests |
| documents | `README.md`, `docs/CONFIGURATION.md`, `docs/DAILY_DRIVER.md`, `docs/DESCRIPTION.md`, `docs/DESIGN.md`, `docs/GLOSSARY.md`, `docs/OPERATIONS.md`, `docs/PLUGINS.md`; the READMEs of `aws-runtime-plugin`, `base`, `docker-plugin`, `hashicorp-utils`, `local-state-plugin`, `system`, `tofu-roots`; a docstring in `hashicorp_utils/collector.py` |
| `tests/fixtures/config/cfg/executables.yml` | one comment naming `tf-s3-state-plugin` |

`docs/INCIDENTS.md` (31 mentions) and `specs/` are history: dated
records of what happened under the old names. They stay (US3 scenario 1:
"in a dated note of the rename and in history").

**The Google Cloud family's repository**: `packages/tf-gcp-plugin/`
(import `cs_image_system.tf_gcp_plugin`, entry point `tf-gcp-plugin`)
and `packages/gcs-state-plugin/` (import
`cs_image_system.gcs_state_plugin`, entry point `gcs_state_plugin`);
the root `pyproject.toml` (the test extras, the workspace sources, the
version-bump file list, the test paths, the type-check paths); the
`Justfile`'s `packages`; `scripts/release` (`NAMES`);
`scripts/full-test-legs` (`PACKAGES`); tests (`tests/pipeline/test_golden.py`'s
module set, `test_qualified_words.py`'s qualified words,
`test_registration_namespaces_gce.py`, `test_gce_cycle.py`,
`test_os_types_gce.py`, `tests/tooling/test_release_refuses_a_held_version.py`,
the packages' own tests); every README.

**The Okta plugin's repository**: its development dependencies on the
AWS two (`pyproject.toml` ~56-57 and their TestPyPI sources ~93-94),
`tests/test_aws_only_in_instance.py` (module and distribution names), a
comment in `tests/instance/fixture/cfg/executables.yml`.

**The reference configuration**: one comment,
`cfg/executables.yml:33`. Its records name type words only, never a
distribution, so SC-001's "records unchanged" holds by construction.

**The starters** (`docs/examples/_skeleton/` and the five template
repositories made from it): nothing. Their `extras` recipe maps bare
type words to extras, and neither changes.

**Not carried**: the Azure repository's `pyproject.toml` lists type-check
paths for package directories that left this repository with
specifications 005 and 008 (`gcloud-runtime-plugin`, `okta-opa-plugin`,
`docker-runtime-plugin`); it is an old copy on `main`, not a current
document of this system, and is left alone.

**Neither golden names a package**: a search of this repository's
`tests/fixtures/golden/` and the family's `tests/golden/` and
`tests/fixture/` for every old name finds nothing. The emission carries
type words; the renames move no golden (SC-002), which the acceptance
tests then prove.

## R2. Where an old prefix is refused, naming the new word (FR-005)

**Today**: a qualified word reads its registration key directly
(`_resolve` in `packages/base/src/cs_image_system/base/registry.py`);
with no such key it answers `None`, and the engine raises
`UnknownTypeError` with the shortest words the installed plugins
register (`orchestrator.py` ~991). With the umbrella installed, that
line is composed by `extras.unknown_type_message`, which reads the
qualified word by its bare name and names the extra that installs it.
For `tf-gcp/tofu-gce` with the family installed, that tells the operator
to install an extra that is already installed.

**Decision**: the engine, where it raises the unknown type, asks the
registry for every registration of the word's bare name under the same
classification. When the word is qualified, its namespace is held by no
installed plugin, and one or more registrations of the bare name exist,
it raises a refusal that names the qualified forms installed
(`gcloud-tofu/tofu-gce`), and the bare word when one class answers to
it. Otherwise today's refusal stands.

**Rationale**: one raising point, in the engine, which moves with the
workspace version. The kit and the contract are untouched (the
clarification: no contract field), so no SDK version moves for it. The
rule keeps no list of old names: it holds for any rename and for a
mistyped prefix.

**Alternatives rejected**: the kit's `UnknownTypeError` composing it (a
kit release, 0.2.6, for a message only the engine raises); the umbrella's
table (it names providers by design, but answers only when the umbrella
is installed, and it would need the old names); a table of retired
namespaces (the clarification refused it).

To verify at implementation: that `orchestrator.py` ~991 is the only
place a configuration's unknown `type:` word is refused (the runtime
words resolve through the same registry; `validate` prints the
`UnknownTypeError`). If another path refuses an unknown word, it takes
the same rule.

## R3. The preflight warning (FR-010, FR-011)

**Decision**: `just preflight` (the `preflight` command in
`packages/system/src/cs_image_system/system/cli.py`, its readiness in
`packages/engine/src/cs_image_system/engine/commands/preflight.py`)
gains one check over the installed registry's model table: for each
classification, bare names that two or more **different classes**
answer to, from different namespaces. For each, one line:

`plugins: <namespace> (<distribution>) and <namespace> (<distribution>) both register <word>[, <word>...] under <classification>; a bare word is refused as ambiguous -- uninstall one, or reinstall`

coloured as a warning; the command's exit is unchanged. The distribution
behind each namespace is read from the installed entry points (the
loader already derives the namespace from each entry point's
distribution, `namespace_of_distribution`).

**Rationale**: the same notion of "ambiguous" the registry already
refuses at use (`_resolve`: different classes; one class several plugins
register, such as the `tofu` checker, is one). Measured today on this
workspace's installed registry: no bare word is shared by two different
classes, so a normal install prints no such line (FR-010).

**FR-011's test**: two stand-in plugins in the test's own environment
registering the same bare words with different classes under two
namespaces (the pattern `tests/test_registration_namespaces.py` uses);
a configuration using one of the words is refused naming both qualified
forms, and the preflight lines carry both distributions and the word.

## R4. Versions (patch-only)

| Package | Today | After |
| --- | --- | --- |
| The Google Cloud family's three | 0.2.2 (`tf-gcp`, `gcs-state`, `gcloud-runtime`) | **0.2.3**, all three, the two under their new names (they release together under one number) |
| The AWS two | `0.1.16.dev1` (the workspace version) | the next workspace version (`0.1.17.dev1`), under their new names |
| The contract | 0.5.4 | **0.5.5**: its README's two refusal forms and `SessionStatus.renew` (the contract's class; the engine's `SessionInfo` copies it)'s description (FR-009); every range in use (`>=0.5,<0.6`; the Okta plugin's `>=0.5,<0.7`) admits it; the umbrella's `==0.5.4` pin moves |
| The kit, `hashicorp-utils`, `tofu-roots` | 0.2.5, 0.2.4, 0.2.4 | **0.2.6, 0.2.5, 0.2.5** (2026-12-04, the operator): their READMEs (and one docstring) name the AWS two, and what a library publishes cannot change under a published version; the code of none changes (R2) |

The new projects start at these numbers, not at 0.1.0: a reader who
follows the rename sees one number line across the old and new names.

## R5. The order of the work, and the new projects

1. **The Google Cloud family** (its own repository, a feature branch):
   rename the two packages, their imports, entry points and every
   reference (R1); its acceptance tests and golden pass unchanged; its
   qualified-words test writes the new prefixes. The operator registers
   two **pending trusted publishers** on TestPyPI (projects
   `cs-image-system-gcloud-tofu-plugin` and
   `cs-image-system-gcloud-state-plugin`, the family's repository, its
   publish workflow and environment, as for its existing projects);
   then the family's release 0.2.3, and a GitHub release note naming
   the renames and saying to reinstall an environment upgraded in place
   (FR-008).
2. **This repository**: rename the AWS two; the extras and pins name the
   new five (`aws`, `gcloud`, `all`); `extras.EXTRAS`; the prefix rule
   (R2); the preflight warning (R3); the contract's wording at 0.5.5;
   the documents (R1); `uv lock` resolves the family's new names from
   TestPyPI (so step 1 is published first). The operator registers two
   pending trusted publishers (`cs-image-system-aws-tofu-ebs-instance-plugin`,
   `cs-image-system-aws-state-plugin`, this repository's
   `publish.yml` and its environment).
3. **The system's release** carrying the new names, and a GitHub
   release on its tag naming the renames and the reinstall advice
   (FR-008), as the family's (step 1); the reference's take (SC-001).
   The release's `docs/CHANGES.md` row is written by `release.py` itself
   (`release <version>`), so it cannot carry them (analysis I1,
   2026-12-03).
4. **The Okta plugin's repository**: its development dependencies and
   test names follow the AWS two (they resolve only after step 3).
5. **The reference's comment** (`cfg/executables.yml:33`): the reference
   is changed only with the operator's word; one comment on its
   `develop`.

TestPyPI admits a few new projects per account per day; two per release
day fits (the Edge Case of the spec). A publish refused by that limit is
retried the next day; nothing else waits on the same day.

## R6. The tests that change

Each old name in a test becomes the new one: the import packages, the
qualified words (`aws-tofu-ebs-instance/…`, `aws-state/…`,
`gcloud-tofu/…`, `gcloud-state/…`), the distribution names. The tests
of `tests/test_extras.py` regenerate `extras.EXTRAS` from the installed
workspace, so a missed namespace there fails. The fixtures' comments
(`executables.yml`, here and in the Okta plugin's repository) are input
comments, read by no hash the golden holds (R1); a golden that moved
would show it.

## R7. The release gate

**Decision**: the light gate (`just release-take patch`), not `--full`.
**Rationale**: the renames change what is installed and under what
names, not what any provider emits or does against a cloud: the
acceptance tests prove the emission identical (the goldens do not move)
and the take proves the install and the load. A full proof would spend
a live AWS cycle on code that did not change. Said when the release
starts (specification 013): no full proof advised.
