# Implementation Plan: The docker plugin registers storage, images and instances apart, and image work has a kind of its own

**Branch**: `feature/018-docker-plugin-by-concern` | **Date**: 2026-12-09 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/018-docker-plugin-by-concern/spec.md`

## Summary

The contract gains an image-provider kind: a plugin class, bound to one
runtime, that answers that runtime's image work. It is declared beside
the runtime's own image hooks, which all stay (FR-007). The kit gives it
a base, `ImageProviderBase`, holding today's default image answers,
moved there from the runtime base. The runtime base forwards each image
question to the provider registered for its type, so no caller changes
(clarification Q3). The order for every image question is: the runtime
class's own answer, else its provider's, else the kit's default. The AWS
and Google Cloud runtimes answer their image work themselves and are
unchanged (research R11).

The docker plugin becomes one package of four parts, each registered
under its own namespace and entry point:

- the runtime, the daemon alone (`docker-runtime`);
- the images, the image provider for `docker` (`docker-images`);
- the instances, the root `tofu-docker` and the container answers,
  among them a bake's build container (`docker-instances`);
- the storage, the root `tf-docker-volume` (`docker-storage`).

The parts share only the docker naming rules. A wiring module composes
the registered runtime class from the runtime part's daemon and the
instances part's container answers (D1). The configuration words and the
emission do not move, except that the two words qualified by the former
`tf-docker` are refused by the rule that already refuses a former
namespace (research R4). Two providers for one runtime type are refused
at discovery, and a configuration using that runtime at load (D7). The
test double serves its images through a provider of its own (FR-009).

The contract moves 0.5.7 -> 0.5.8 and the kit 0.2.10 -> 0.2.11; the
Terraform line does not move (D9). (Note, 2026-12-09: it moved 0.2.7 ->
0.2.8 on the operator's word, see D9.) The proof is in three places:

- `just test` and `just test-docker-alone`;
- the quickstart, walked once before the merge, which also holds the
  parts' import rule (clarification Q2);
- after the release, the reference's take and the families' own
  acceptance tests against it (FR-012, SC-005).

## Technical Context

**Language/Version**: Python 3.13 (the workspace's `requires-python`)

**Primary Dependencies**: none added. The contract, the kit, the engine,
the system's test kit and the docker plugin change; the Terraform line,
the Packer and Ansible plugins do not.

**Storage**: none; the configuration and the emission are unchanged

**Testing**: pytest through `just test`, and `just test-docker-alone`
(the docker plugin alone, at both ends of its SDK ranges):

- the contract: `protocol_for` names the new protocol; a provider short
  of it is refused at discovery naming the member;
- the kit: a runtime with a provider answers through it, asked of the
  runtime or of the provider; a runtime without one answers as before;
  a runtime's own answer comes first; refusals name the runtime;
- the engine: a provider is found in the runtime group; it may ship its
  runtime's image-source blocks; two providers for one runtime type are
  refused, and so is a configuration using it, in one line;
- the docker plugin: its four registrations; its image answers through
  the provider; the goldens; the former words refused
  (`tests/test_unknown_prefix.py`, its cases moved to the new
  namespaces).

**Target Platform**: wherever the system is installed; nothing here is
platform-specific

**Project Type**: the contract and the kit (libraries of the SDK), the
engine, a provider plugin, the documents

**Performance Goals**: none; one provider per runtime, built once a run

**Constraints**:

- the goldens byte for byte (FR-006);
- additive only: no member removed or altered in the contract or the
  kit (FR-007, FR-010), and no version moves but its third number;
- no repository other than this one changes for the proof (FR-012);
- every configuration word but the two former qualified ones loads as
  before (FR-005).

**Scale/Scope**:

- the contract: one classification, one protocol module;
- the kit: one base module, the runtime base's image members, its
  surface record;
- the engine: the loader's discovery rules, the image-source and
  vendor-key readers;
- the system's test kit: the container double;
- the docker plugin: all of its source moved into one package of four
  parts, its `pyproject.toml`, README, tests' import paths;
- about 45 test files' import paths (research R10);
- the documents in "Statements" below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves a plugin author (each concern found in one place, and a kind the next runtime can use) and operators and an adopting team (their words and emission unchanged). Advances "Be entirely plugin-based" (GOALS.md), as the spec says; `docs/DESIGN.md` §1 records it (Statements below) | Pass |
| II. Acceptance is executable | Each a command that passes or fails: `just test`; `just test-docker-alone`; the quickstart's seven steps; after the release, the reference's take with `config-drift` exit 0 and the families' `just test` in throwaway clones | Pass |
| III. Nothing irreversible by default | No run, plan or apply changes. A refused word stops the load before anything is generated (FR-005). Nothing is destroyed | Pass |
| IV. The emission is the contract with the past | The goldens do not move (FR-006, SC-003); `tests/test_golden.py` and the docker plugin's golden test hold them, read file by file if one did | Pass |
| V. Public by construction | Nothing read or written changes; no secret is touched | Pass |
| VI. Layers and no interference | The kit finds a provider through the run's registry, as its bases already register images, never through the engine (research R5). The docker plugin imports no other provider. A provider is usable only from the distribution that registers its runtime type; one from another distribution is refused at discovery (D7), so installing a plugin changes no other plugin's runtime (the families, SC-005). The contract and the kit grow additively and move by their last number | Pass |
| VII. Budget, subtraction | Below. The kit's default image answers move, not copied | Pass, with growth reasoned |
| VIII. One source per fact | The image members are listed once, in the contract's protocol; the namespaces once, in the docker plugin's registration records and its README; the documents link to them and state no count | Pass |
| IX. Tests guard behaviour | Tests assert answers, refusals at their point and registrations by key. No repository-property test is added: the parts' import rule is checked once at the merge (Q2, D1); the existing import-closure test loses its docker pair, a ceiling that only falls | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes. D1's alternative would make the
existing `tests/test_import_closure.py` hold the import rule for good;
that test already guards Principle VI, so it would not be a new
repository-property test, but it would go past Q2's answer (D1).

### Budget (Principle VII)

Measured 2026-12-09 on `3a7047f8`, whose code is `develop`'s
(`5ebbe9b4`). Lines are counted by `wc -l` over the tracked `.py` files.
The "Actual" column is filled by the task that measures the branch at
its end.

The operator, 2026-12-09: "018 is likely to expand the budget a bit.
That's OK." Growth past a range below is accepted; its reason is still
written in the "Actual" cell, as Principle VII asks of all growth.

| Measure | Today | Expected | Actual | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 49,606 | +300 to +550 | 50,350 (+744), past the range, accepted by the operator (2026-12-09): the provider base and the forwarding came out larger than planned (the defaults moved with their docstrings, and `image_class_for` with its table of class-level questions); the engine also refuses a plugin that registers two providers by itself, and `load_failures` keeps a provider's words from owning a runtime's word; the docker plugin's growth, below | the kind the spec asks for: the contract's protocol module (FR-007); the kit's provider base, the forwarding and the class-level function (FR-008, FR-010), the default answers moved rather than copied; the engine's group, block and two-provider rules (FR-008); the double's provider (FR-009); in the docker plugin, four registration records, the package files of four parts and the composed runtime class, its code otherwise moved |
| of which the docker plugin | 2,349 | +40 to +150 | 2,576 (+227), past the range: the parts type the daemon through a protocol in `names` (`DockerDaemonCall`, `DockerDaemonModel`), the daemon gained `docker_session` so that one module runs `subprocess`, and each part lists its own for the inventory (`images_of`, `containers_of`, `volumes_of`, `owners_listed`), with four package files and four records | as above |
| Test lines (`tests`, `packages/*/tests`) | 53,191 | +250 to +500 | 53,968 (+777), past the range: the two-provider refusal over six discovery orders and its corner cases, the doubles' image work, the four registrations, the former words of both roots and the qualified words that load | the forwarding's two paths and its order, the two-provider refusal at discovery and at load, the provider's blocks, the four registrations; the import paths change in place |
| Tests (`just test`'s count) | 2,830 | +15 to +30 | 2,895 (+65), past the range, for the same cases | as above |
| Workspace packages | 15 | 15 | 15 | none |
| Contract protocol members | `RuntimeBuilderProtocol` and every other protocol: unchanged | `ImageProviderProtocol` +20; every other: 0 | `ImageProviderProtocol` 20; every other unchanged (`just surface-record`'s diff for the kit only added lines) | the kind (FR-007); the runtime keeps its hooks, additively |
| Dependencies | the docker plugin: kit `>=0.2.4`, contract `>=0.5`; the kit and the engine: contract `>=0.5` | the docker plugin: kit `>=0.2.11`, contract `>=0.5.8`; the kit and the engine: contract `>=0.5.8` | the docker plugin: kit `>=0.2.11,<0.3`, contract `>=0.5,<0.6`; the kit and the engine: contract `>=0.5,<0.6`; the root pins the contract `==0.5.8`, the kit `==0.2.11`. **Two deviations from D9:** the contract floors stay at the series, the repository's pin rule (tasks.md, T006); and the Terraform line moved 0.2.7 -> 0.2.8 (`just sdk-bump terraform last`), on the operator's word of 2026-12-09, because T036's correction of `packages/hashicorp-utils/README.md`, the package's long description, changed its wheel, which the isolated runs refuse under a published version | each uses the kind; upper bounds unchanged (D9) |

### Statements this change makes false (Principle X)

In this repository, corrected in the change:

- `packages/docker-plugin/README.md`: the "one package with two halves"
  and its module paths (lines 9-30, 66-76, 137, 180, 325, 470, 599,
  661); the namespaces `docker-runtime` and `tf-docker` (14-22); the
  runtime's image work (211-251). Rewritten for four parts, with where
  each concern lives and the image provider.
- `packages/docker-plugin/pyproject.toml`: the description (line 8),
  the comment on the SDK range (16-22), whose floors move, and the
  comments on the entry points (52-63, 73-76).
- `Justfile` (~355-358): the comment above `test-docker-alone` names the
  kit range `>=0.2.4,<0.3`; it becomes `>=0.2.11,<0.3`.
- `docs/PLUGINS.md` (~92, 140-145): the docker plugin's row ("runtime;
  instance and storage builders") and "names its two namespaces itself
  (`docker-runtime` ..., `tf-docker` ...)", and the list of registered
  namespaces.
- `docs/WRITING_A_PROVIDER.md` (~24-37, 67-72, 190): the module paths
  (`tfmodules/`, `testing.py`) and "Docker's two halves each name their
  own (`docker-runtime` and `tf-docker`)". It gains how a runtime gives
  its image work to an image provider (US3's plugin author).
- `docs/CONFIGURATION.md` (~1032, 1493, 1570): links to
  `docker_runtime/data/image-sources.yml` and
  `tf_docker_plugin/tf_docker_models.py`.
- `docs/DESCRIPTION.md` (~111): "instance and storage builders for
  docker (`tf-docker`)".
- `docs/DESIGN.md`: §1's "Entirely plugin-based" row gains image work as
  a kind of its own (Constitution I, the progress record); §3's list of
  the contract's modules (~1066-1070) gains `image_provider`.
- `docs/OPERATIONS.md` (~3339): what `[docker]` installs gains its image
  provider (FR-013 names this list).
- `README.md` (~122-124): the docker plugin's line gains its images.
- `packages/contract/README.md`: the module table (~24-27) and the
  protocol table (~69) gain the kind; the version table gains 0.5.8.
- `packages/base/README.md`: the bases table (~465-468) gains
  `ImageProviderBase` and the forwarding; "the docker runtime sets the
  repository its floating tag is read from" (~941-944) becomes the docker
  image provider.
- `packages/hashicorp-utils/README.md` (~29-31): "the runtime plugin in
  `docker-plugin`, which imports the formatter options for its packer
  sources" becomes the docker plugin's images part.
- `tests/fixtures/config/cfg/runtime-builders.yml` (~9), a comment: "the
  tf-docker roots" becomes "the docker roots".
- The spec (D6, decided 2026-12-09): US1 scenario 2 and Key Entities
  name the inventory among the image provider's work. A dated note in
  each, written with the decisions: the inventory stays the runtime's,
  joined from the three parts' lists, the images' list the images
  part's.

Outside this repository, not corrected here:

- The AWS family's `tests/pipeline/test_neutral_tofu_root_aws.py`
  (line 26) forbids its root to import `cs_image_system.docker_runtime`
  and `cs_image_system.tf_docker_plugin`; with D1's default those names
  are gone, and the guard sees nothing. The proof needs the families
  unchanged (FR-012, SC-005), so it is corrected in the AWS repository
  after the release, on the operator's word.

Not changed, because they stay true:

- Every description of an image hook as the runtime's
  (`packages/packer-plugin/README.md` 5-8, 99-102, 207, 521, 774, 923;
  `docs/OPERATIONS.md` ~1340; `packages/default-os-plugin/README.md`
  140, 358; `packages/base/README.md` 733, 1791-1794;
  `packages/engine/README.md` 1381): the runtime is still asked, and the
  docker runtime forwards (D4).
- `docs/DAILY_DRIVER.md` (~217): the modules' stamps name the
  distribution's namespace, which does not change (research R9).
- `docs/DESIGN.md` (~806-815, 1212): a container runtime's bake, and the
  docker roots being the last in this repository.
- Every mention of `docker-runtime/docker`, `tofu-docker`,
  `tf-docker-volume` and `docker`; the goldens; the specifications
  already written.

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

**Decided 2026-12-09**, asked one at a time ("ask me the 018 decisions
one at a time"): the operator took the defaults of D1 to D5 and D7 to
D10. For D6 the operator chose the third option offered, not the
default: each part lists its own, and the runtime joins them.

- **D1. The layout** (research R1, R8). **Default: one package,
  `cs_image_system.docker`, with a subpackage per part**: `runtime`,
  `images`, `instances` and `storage`; the shared `names` module (the
  naming rules, the runtime type word `DOCKER_RUNTIME` by which the
  images part names its provider, `bake_container_name`, and the
  daemon's call as a protocol the parts type against); and the wiring, `plugin.py` (the four
  registration records and the registered runtime class
  `DockerContainerBuilder`, composed of the runtime part's daemon and the
  instances part's container answers) and `testing.py`. A part imports
  nothing of another part but `names`; the wiring imports them all. The
  packages `docker_runtime` and `tf_docker_plugin` go. The existing
  import-closure test sees one family, so the parts' rule is held only by
  the one-time check, as clarification Q2 chose.
  Alternative: four top-level packages (`docker_runtime`,
  `docker_images`, `docker_instances`, `docker_storage`, beside
  `docker_names` and a wiring package). The existing
  `tests/test_import_closure.py` then counts every import between them,
  and its table holds the rule for good. **This would go past Q2's
  answer**, given without knowing that an existing test counts imports
  between packages.
- **D2. Entry points and groups** (research R2, R3, R9). **Default: four
  entry points, one per part**: `runtime: docker`, `runtime:
  docker-images`, `instance: docker-instances`, `storage: docker-storage`
  (the storage group's first user). An image provider is found in the
  runtime group, which admits the new classification. No group is added,
  because the contract's `PLUGIN_TYPES` is also the list of
  configuration keys. The two terraform modules move with their parts,
  byte for byte, each declared by its own modules entry point. The
  bootstrap entry point keeps its name and points into the runtime part.
  Alternative: two entry points returning two records each
  (runtime + images, instances + storage); a broken provider would then
  skip its runtime with it.
- **D3. The contract's kind** (contracts/image-provider.md).
  **Default: `VCT.IMAGE_PROVIDER` with no model classification, and
  `ImageProviderProtocol` in a new module, `contract/image_provider.py`**:
  `runtime` and the 19 image members with `RuntimeBuilderProtocol`'s
  signatures. `protocol_for` names it. Alternative: the protocol in the
  `runtime` module, beside `RuntimeBuilderProtocol`.
- **D4. The forwarding** (research R5, R6, R11). **Default: the kit's
  `RuntimeBuilderBase.image_provider()`** finds the provider registered
  for its type in the run's registry, built once and bound to this
  runtime. When none is registered, it gives an `ImageProviderBase` bound
  to this runtime, holding today's defaults, moved from the runtime base.
  Each image member of the runtime base asks it. The order for every
  member: the runtime class's own answer, else its provider's, else the
  kit's default. The defaults ask the runtime for any other image answer
  they need, and their refusals name the runtime's class, so the
  families see no difference. A runtime made outside a run has no
  registry and gets the defaults; a unit test of docker image work asks
  the provider. Alternative: the provider's answer before a runtime's own;
  that needs every caller to ask through a helper, which Q3 rejected.
- **D5. The answers asked of a class** (research R7). **Default: the
  provider answers `image_source_entries()` and `vendor_image_keys()` and
  carries `image_source_package`.** The core's three readers (discovery's
  image-source blocks, the image-source catalog, the vendor keys of
  `config-drift` and `runtime-unchanged`) ask the kit's
  `image_class_for(runtime_cls, provider_cls, member)`, by the same order
  as D4, for each answer separately (added 2026-12-09, from the
  analysis, U1, the operator's choice (a)): for the catalog the runtime
  class answers when it defines `image_source_entries` or sets
  `image_source_package`, for the vendor keys when it defines
  `vendor_image_keys`; else the provider class; else the runtime class.
  A candidate may ship blocks for the runtime types it registers and
  those its providers serve. Alternative: these three stay on the docker
  runtime class, and SC-001 notes them as exceptions.
- **D6. The inventory and the label rule** (research R1). **Decided:
  each part lists its own, and the runtime joins them** (the operator's
  choice, 2026-12-09). The inventory stays a runtime question, because
  it answers for the whole daemon. The images part lists the labelled
  images, the instances part the containers and the storage part the
  volumes, each with the configuration that owns it. The registered
  runtime class (the wiring) joins the three into today's answer, the
  same keys and order. The label rule stays the runtime part's: images,
  containers and volumes share it. The spec's US1 scenario 2 and Key
  Entities carry a dated note saying so (the option chosen said they
  would). Not taken:
  - the runtime part listing everything, its images asked of the
    provider (the default offered);
  - the provider answering the whole inventory, containers and volumes
    too.
- **D7. Two providers for one runtime type** (research R2).
  **Default: refused at discovery, as every collision is**: both skipped
  in one line naming both. The plugin that registers that runtime type is
  skipped too, its cause naming both providers, so a configuration that
  uses it is refused at load in the existing one line (US3 scenario 3).
  A provider for a runtime type nothing registers loads and is never
  asked. Alternative: skip the two providers alone; the configuration
  would then load and its runtime fall back to the kit's defaults
  without a word.
  **Added 2026-12-09, from the analysis (C1, the operator's choice
  (a))**: a provider is usable only from the distribution that registers
  its runtime type (Constitution VI). A provider whose runtime type a
  candidate of another distribution registers is refused at discovery,
  alone, in one line naming the runtime type and that distribution; the
  runtime is untouched. The two-provider rule above therefore holds for
  providers from the runtime's own distribution, or for a runtime type
  nothing registers. Not taken: skipping both the foreign provider and
  the runtime's plugin, as the image-source block rule does.
  **Note, 2026-12-10 (the second converge run, F1, accepted by the
  operator)**: the rule refuses a provider whenever another
  distribution registers its runtime word, even when its own
  distribution registers that word too. So a second distribution that
  registers a `docker` runtime under a namespace of its own leaves the
  docker plugin's provider refused and its runtime on the kit's
  defaults. Lifting the refusal alone is no fix: the kit finds a
  provider by the bare word (`image_provider_class_for`), so the other
  runtime would get docker's answers. The fix pairs a provider with its
  runtime by distribution, in discovery and in the kit's lookup (kit
  0.2.12), with a test of "own distribution plus a foreign runtime of
  the same word". No installation the system ships holds such a pair;
  it is left until a family ships an image provider or a renamed
  family carries one, and REMINDERS.md holds it ("Before the next image
  provider").
- **D8. The test doubles** (research R13, FR-009). **Default: the
  container double (`test-double`) gets `DoubleImageProvider`**, holding
  its image answers; `default_bake_user` stays the runtime's. The cloud
  double (`test-cloud`) keeps answering its image work itself, so the
  core's tests hold both paths.
- **D9. Versions and the release** (research R12). The contract moves
  0.5.7 -> 0.5.8: its own bump, as every change to it has. 0.5.7 is not
  yet released; it is published only if a release comes before this
  merge. The kit moves 0.2.10 -> 0.2.11 (`just sdk-bump kit last`, then
  `just surface-record`). The Terraform line does not move: nothing of
  image work is in it; FR-010's "(the kit and the Terraform line)" is
  read as naming the SDK, not as both moving. *Note, 2026-12-09, the operator's
  word ("move the terraform line"):* the Terraform line moved 0.2.7 ->
  0.2.8 (`just sdk-bump terraform last`), its surface unchanged, because
  T036's correction of `packages/hashicorp-utils/README.md`, the
  package's long description, changed its wheel, which the isolated runs
  refuse under a published version; the release carries
  `cs-image-system-hashicorp-utils` and `cs-image-system-tofu-roots`
  0.2.8. The floors move to what
  each uses: the docker plugin to kit `>=0.2.11` and contract
  `>=0.5.8`, and the kit and the engine to contract `>=0.5.8`. Their
  upper bounds stay. The release that carries it is the system's next
  development release, on the operator's word. **Default: `--full`.** A
  full proof is probably needed:
  - the kit's runtime base changes for every runtime;
  - the docker runtime's code moves;
  - only `just full-test` drives a real daemon (the docker live tests).

  Say "the lighter gate" to release without it.
- **D10. The Packer and Ansible plugins.** **Default: unchanged.** They
  ask the runtime, and the runtime forwards (Q3). Asking the provider
  directly is the Packer repository's own later change; nothing of it is
  owed here.

## Project Structure

### Documentation (this feature)

```text
specs/018-docker-plugin-by-concern/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R13
├── data-model.md        # the image provider, the runtime, the roots, the namespaces, the parts
├── quickstart.md        # the proof
├── contracts/
│   ├── image-provider.md        # the kind: contract, kit, discovery
│   └── docker-registrations.md  # four registrations, the words, the extra
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
packages/contract/src/cs_image_system/contract/constants.py     # VCT.IMAGE_PROVIDER
packages/contract/src/cs_image_system/contract/image_provider.py  # new: ImageProviderProtocol
packages/contract/src/cs_image_system/contract/testing.py       # protocol_for
packages/contract/pyproject.toml, README.md                     # 0.5.8; the kind
packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py  # new: ImageProviderBase, image_class_for
packages/base/src/cs_image_system/base/basic/builder_base_runtime.py         # image_provider(); the image members forward; defaults moved out
packages/base/src/cs_image_system/base/image_sources.py         # the catalog reads image_class_for
packages/base/pyproject.toml, README.md, surface-baseline.txt   # 0.2.11; contract >=0.5.8; the surface
packages/engine/src/cs_image_system/engine/loader.py            # the runtime group; blocks; two providers
packages/engine/src/cs_image_system/engine/commands/emission.py # vendor keys through image_class_for
packages/engine/pyproject.toml                                  # contract >=0.5.8
packages/system/src/cs_image_system/system/testing/double.py    # DoubleImageProvider
packages/docker-plugin/src/cs_image_system/docker/
├── names.py             # from docker_runtime/docker_names.py, + DOCKER_RUNTIME, bake_container_name, the daemon protocol
├── runtime/             # the daemon: model, local_target, bootstrap, version checker, label rule
├── images/              # the provider, packer_source, provider_specific_image, data/image-sources.yml, the images' list
├── instances/           # the instance root, its model, the container answers, the containers' list, tfmodules/docker_container
├── storage/             # the volume root, its model, the volumes' list, tfmodules/docker_volume
├── plugin.py            # the four records, DockerContainerBuilder composed, inventory() joining the three lists (D6)
└── testing.py           # the test kit: stub() on the provider, stub_daemon()
packages/docker-plugin/src/cs_image_system/docker_runtime/, tf_docker_plugin/  # removed (moved above)
packages/docker-plugin/pyproject.toml                           # entry points; floors
packages/docker-plugin/tests/**                                 # import paths; image work asked of the provider
src/cs_image_system/extras.py                                   # "docker": the four namespaces
tests/**                                                        # import paths; test_registration_namespaces, test_unknown_prefix, test_import_closure (the docker pair removed), test_neutral_tofu_root, harness
pyproject.toml, uv.lock                                         # the contract and kit pins
docs/*.md, README.md, packages/*/README.md                      # Statements above
```

**Structure Decision**: one new contract module and one new kit module,
for the kind. The docker plugin's source moves whole into one package of
four parts (D1); its distribution, words and emission stay. `git mv`
moves each file before it is edited, so its history follows it.

## Delivery order

1. On `feature/018-docker-plugin-by-concern`, tests first, seen to fail
   where they can: `protocol_for(VCT.IMAGE_PROVIDER)`; a runtime with a
   provider answering through it, asked of the runtime or the provider;
   the order (own, provider, default); two providers refused at
   discovery and at load; a provider's blocks allowed.
2. The contract: the classification, the protocol module, `protocol_for`;
   0.5.8 and the pins. Then the kit: the provider base, the forwarding,
   `image_class_for`; `just sdk-bump kit last`, `just surface-record`.
3. The engine: the runtime group, the block rule, the two-provider rule,
   the readers.
4. The container double's provider (FR-009).
5. The docker plugin: the files moved, then split (the runtime builder
   into daemon, image provider and container answers; the inventory into
   three lists the runtime joins, its answer unchanged; the roots' models
   in two), the four records, the entry points, the floors; the tests'
   import paths; `stub()` on the provider; the extras table.
6. The documents (Principle X).
7. `just test` and `just test-docker-alone`; the budget measured. The
   quickstart walked, each result recorded. Then `/speckit-converge`,
   then the merge, on the operator's word.
8. On the operator's word: the release (D9), its take by the reference,
   and the families' check (FR-012, SC-005, quickstart step 7).

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| A contract module and a kit base for a new kind | FR-007 and FR-010 ask for the kind and its base | Keeping image work on the runtime is what the spec removes |
| The docker runtime class composed in a wiring module | The container answers are the instances part's (Q1), yet they answer for the runtime | The runtime part importing the instances part, or the reverse, breaks SC-002's import rule |
| A discovery rule for two providers of one runtime type | FR-008 and US3 scenario 3; the existing key collision needs one namespace (research R2) | Resolving the provider by its bare word at run time would raise the "write one of ..." advice, which names a word no configuration writes |
| A discovery rule for a provider from another distribution than its runtime's (D7, added 2026-12-09) | Constitution VI: without it, installing a provider for another plugin's runtime type would change that runtime's image answers | Skipping both sides, as the image-source block rule does, would make another plugin's runtime unusable because a foreign provider is installed |

## Definition of done (constitution 1.4.1)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded (steps
   1 to 6 before the merge, step 7 after the release).
3. The squash-merge of `feature/018-docker-plugin-by-concern` into
   `develop`, the branch kept.
4. The release that carries it published, every run it started passing,
   the reference's take with `config-drift` exit 0, and the families'
   acceptance tests passing against it (D9, FR-012).
5. `spec.md`'s status line and row 018 of `specs/README.md` say
   **complete**, with the date.
