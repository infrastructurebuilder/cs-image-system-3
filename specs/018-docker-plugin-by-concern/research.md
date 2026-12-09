# Research: The docker plugin registers storage, images and instances apart, and image work has a kind of its own

Read 2026-12-09 on `feature/018-docker-plugin-by-concern` at `3a7047f8`,
whose code is `develop`'s at `5ebbe9b4` (no file under `packages`, `src`
or `tests` differs). The sibling repositories were read on their
`develop`: the AWS family at `f75de71`, the Google Cloud family at
`902237f`.
Nothing was run against a daemon or a cloud, and nothing was written
outside this specification's directory.

## R1. What the docker runtime builder does today, by concern

- **Decision**: the split in plan D1. Every member of
  `DockerContainerBuilder` has one home.
- **Evidence**: `packages/docker-plugin/src/cs_image_system/docker_runtime/docker_runtime_builders.py`,
  707 lines, one class of 50-odd members and two helpers:
  - **The daemon** (stays the runtime's): `probe_daemon`,
    `daemon_where`, `DockerUnreachable`, `session_status`,
    `credential_environment_prefixes`, `classify_failure`,
    `docker_binary`, `tool_environment`, `docker_call` and `_docker`,
    `local_test_target`, `label_key_problem`, and the version checker
    `DockerCLIVersionChecker`. Beside it: the model
    (`docker_runtime_models.py`), the local stand-in (`local_target.py`)
    and the bootstrap section (`bootstrap.py`).
  - **Image work** (to the images part): `provider_specific_image_class`,
    `prepare_provider_specific_image`, `supported_query_keys`,
    `translate_image_query`, `vendor_image_keys`,
    `image_source_package`, `query_provider_image`,
    `query_provider_image_by_id`, `query_images`, `dispose_image`,
    `retag_image`, `release_commands`, `image_name_as_made`,
    `image_name_problem`, `packer_source_type`, `packer_source_blocks`,
    `packer_post_processor_blocks`, `build_id_from_artifact`, and their
    helpers (`_pull`, `_resolved`, `_inspect`, `_record`, `_our_images`,
    `_labels_with_movable`, `_display_name`, `_move_tags`). Beside it:
    `docker_packer_source.py`, `docker_provider_specific_image.py` and
    `data/image-sources.yml`.
  - **Containers** (to the instances part, answered for the runtime,
    clarification Q1): `launch_delivery`, `instance_tags`,
    `retag_instance`, the boot image, identity and power-state
    questions, `start_instance`, `stop_instance`,
    `run_session_command`, `ssh_proxy_command`, `verify_instance`,
    `_container`, and a bake's build container: `session_mechanism`,
    `default_bake_user`, `bake_ssh_username`, `bake_settle_commands`,
    `bake_ansible_vars`.
  - **Mixed**: `inventory` lists the daemon's containers, labelled images
    and volumes in one answer (plan D6: each part lists its own, the
    runtime joins them).
- The roots half, `tf_docker_plugin/`, holds the instance root
  (`tf_docker_instance_builder.py`), the volume root
  (`tf_docker_storage_builder.py`) and both models in one file
  (`tf_docker_models.py`), registered in one record under `tf-docker`
  (`main.py`).
- Shared: `docker_names.py` (tag, repository and label rules) is imported
  by the image work, the model and the volume root. `bake_container_name`
  (`docker_packer_source.py:46`) is read by the Packer source and by
  `bake_ansible_vars`, so it moves to the shared names.

## R2. How plugins are found and keyed

- **Evidence** (`packages/engine/src/cs_image_system/engine/loader.py`,
  `packages/base/src/cs_image_system/base/registry.py`):
  - One candidate per entry point; `initialize()` returns one record or
    a list, and each record carries its own namespace
    (`namespace_for`, loader.py:55-68).
  - A registration is keyed `(classification, namespace, name)`;
    `_one_key_two_classes` (loader.py:445-463) finds two classes under
    one key, which needs one namespace. Two image providers for one
    runtime type registered under two namespaces are two keys, so no
    existing check refuses them (plan D7 adds one).
  - `check_group` (loader.py:156-174) needs a plugin to register at
    least one class of its group's kind and lets it register others.
    The `storage` group fits a storage root and no plugin uses it today.
  - `_a_block_for_anothers_runtime` (loader.py:465-479) refuses a
    candidate shipping an image-source block for a runtime type another
    candidate registers. With the image provider a candidate of its own,
    the rule must let a provider ship its runtime's blocks (plan D5).
  - A skipped plugin is an `Unusable` (loader.py:259-284). A
    configuration that writes a word only it would have registered is
    refused at load in one line that names the plugin and its cause
    (`unknown_type_lines`, `commands/load_failures.py`).

## R3. Why the image provider needs no entry-point group of its own

- **Decision**: image providers are found in the runtime group
  (`cs_image_system.plugins.runtime`); `GROUP_CLASSIFICATIONS["runtime"]`
  gains the image-provider classification (plan D2).
- **Evidence**: the contract's `PLUGIN_TYPES`
  (`contract/constants.py:164-177`) is two lists in one. Its first word
  names the entry-point groups discovery reads (`loader.py:612-627`).
  Its second word is a configuration key: the configuration loader takes
  each one out of the document as a builder list and structures it
  through `PLUGIN_TYPEMAP`, which must hold a class for every kind
  (`config_loader.py:647-706`). The string stage scopes `this` by each
  key (`template_utils.py:373-378`). A kind added there would make
  `image_providers:` a configuration key and need a model class. An image
  provider has no configuration word (the spec's Assumptions).
- **Alternatives considered**: a group outside `PLUGIN_TYPES`, which
  needs a second list for discovery to read; the `other` group, which
  the loader describes as the place for plugins of no named kind.

## R4. The former qualified words are refused already

- **Decision**: no new code for FR-005.
- **Evidence**: `UnknownPrefixError` (`engine/orchestrator.py:887-923`,
  specification 016) refuses a qualified word whose namespace no
  installed plugin has, when installed plugins register its bare word.
  It names each qualified form and the bare word: `instance type
  'tf-docker/tofu-docker' is refused: no installed plugin has the
  namespace 'tf-docker'; write 'docker-instances/tofu-docker' or
  'tofu-docker'`. Once nothing registers `tf-docker`, both former words
  get that line. `tests/test_unknown_prefix.py` holds the rule and names
  `tf-docker` among its cases.
- No configuration in this repository, the reference configuration or
  the starter tree writes `tf-docker/` (searched 2026-12-09).

## R5. Where the kit can find a runtime's image provider

- **Decision**: through the run's registry, read from the runtime's
  model (plan D4).
- **Evidence**: `BuilderBase._model_registry()`
  (`base/basic/builder_base.py:142-148`) is the run's registry, bound
  when the run structured the model, before the run context exists; once
  bound it is the same object as `_run_context().reg`. A builder made
  outside a run (a unit test's) has none. The kit's bases already reach
  the registry without the engine: `create_provider_specific_image_*`
  register through `self._run_context().reg`
  (`builder_base_runtime.py:465-521`).
- **Consequence**: a runtime made outside a run gets the kit's default
  image answers, so a unit test of docker image work builds the provider
  and asks it.

## R6. Who asks the runtime for image work

- **Evidence**: every caller asks a runtime instance:
  - the engine: resolution, the state queries, `lineage relabel`, the
    runtime facts (`inventory`), dispose, restamp, release and validate;
  - the Packer plugin: `packer_builder.py` and `packer_image_builder.py`
    ask the bound runtime for the source type, the source and
    post-processor blocks, the build id and the retag;
  - the Ansible plugin asks only the bake members, which stay runtime
    questions (clarification Q1).
- **Decision**: the kit's runtime base forwards (clarification Q3), so no
  caller changes, here or in a Packer plugin released from its own
  repository.

## R7. The answers asked of a class, not an instance

- **Evidence**: three readers ask runtime classes, with no run:
  - discovery reads `image_source_entries()` of each candidate's runtime
    classes, before any registry exists (`loader.py:330-349`);
  - the image-source catalog reads each runtime class's part
    (`base/image_sources.py:155-165`);
  - `config-drift` and `runtime-unchanged` read `vendor_image_keys()`
    (`engine/commands/emission.py:360`, `381-395`, `474`).
  A class method cannot reach a run's registry, so forwarding cannot
  serve these.
- **Decision**: the three readers ask a kit function for the class that
  answers a runtime type's class-level image questions (plan D5).

## R8. The import-closure test and the layout

- **Evidence**: `tests/test_import_closure.py` counts imports between
  plugin families, a family being the second dotted component of a
  module (`tests/import_closure.py:145-147`). `CROSS_PLUGIN_MAX` holds one
  pair today, `tf_docker_plugin->docker_runtime: 1`, and a pair absent
  from it fails the test.
- **Consequence**: if the parts are four top-level packages, the test
  counts every import between them and holds the parts' import rule for
  good, whatever the plan says; clarification Q2 chose a one-time check
  and no permanent test. If the parts are subpackages of one package
  (`cs_image_system.docker.*`), the test sees one family and holds
  nothing new, and the one-time check is the only guard (plan D1).

## R9. The terraform modules can move inside the distribution

- **Evidence**: `installed_modules()` (`engine/modules.py:85-130`) reads
  every entry point in `cs_image_system.modules` and keys the modules by
  directory name, so one distribution may declare two entry points. A
  materialised copy's stamp records the distribution's namespace
  (`docker`), its version and the content hash (`modules.py:158-184`),
  none of which a move between packages changes. The goldens call the
  modules by a relative path (`../../../../../tfmodules/docker_container`),
  not by package.
- **Decision**: each module moves with its part, byte for byte (plan D2).

## R10. The tests that name the docker modules

- **Evidence** (`git grep`, 2026-12-09): about 45 files outside the
  plugin's source import `cs_image_system.docker_runtime` or
  `cs_image_system.tf_docker_plugin`. Most import
  `DockerContainerBuilder` from `docker_runtime.docker_runtime_builders`
  (25 imports) or the docker test kit (7). Seventeen monkeypatch sites in
  nine files put an image hook on `DockerContainerBuilder` (the test
  kit's `stub()` among them).
- **Decision**: the imports change their path. A patch on the runtime
  class keeps working: it is the runtime's own answer, which comes first
  (plan D4). The test kit's `stub()` patches the provider, so the
  plugin's own kit shows where image work lives.

## R11. The families' runtimes and their ranges

- **Evidence**: the AWS family's runtime
  (`aws_runtime_builders.py`) overrides 13 image members and sets
  `image_source_package`; the Google Cloud family's
  (`gcp_runtime_builders.py`) overrides 13 and `inventory`. Each relies
  on the kit for the rest, among them `create_provider_specific_image_*`,
  which call the runtime's `provider_specific_image_class()` (each
  family overrides it), and `packer_post_processor_blocks`. Their ranges
  admit the contract 0.5.8 and the kit 0.2.11: the AWS runtime pins
  `>=0.5,<0.6` and `>=0.2.7,<0.3`, the Google Cloud runtime (at
  `902237f`) `>=0.5,<0.7` and `>=0.2,<0.3`.
- **Consequence**: the kit's default answers, moved into the provider
  base, ask the runtime for every other image answer they use, so a
  family's override is still the one heard; and each refusal still names
  the runtime's class, not the provider base's (plan D4). The families'
  acceptance tests, run against the release, prove it (SC-005).
- The AWS family's `tests/pipeline/test_neutral_tofu_root_aws.py`
  (line 26) forbids its root to import `cs_image_system.docker_runtime`
  or `cs_image_system.tf_docker_plugin`. With plan D1's default those
  names no longer exist, so the guard sees nothing (plan, Principle X).

## R12. The SDK's ends in the isolated runs

- **Evidence**: `scripts/isolated-run` picks the lowest or highest version
  of a provider's SDK range "counting both what the index has published
  and what this repository builds" (lines 44-51). A floor the release has
  not yet published is met by this repository's build.
- **Decision**: the docker plugin's floors move to the kit and contract
  that carry the kind (plan D9); `just test-docker-alone` keeps working
  before the release.

## R13. The test doubles

- **Evidence**: `packages/system/src/cs_image_system/system/testing/double.py`
  holds `DoubleRuntimeBuilder` (`test-double`, a container runtime),
  whose image answers are at lines 104-128 beside `default_bake_user`.
  `stub()` adds it to discovery as a plugin of its own, past the
  discovery checks. `cloud_double.py`'s `CloudDouble` (`test-cloud`)
  answers its image work itself (lines 227-261).
- **Decision**: the container double gets an image provider of its own;
  the cloud double keeps the runtime-held path, so the core's tests hold
  both (FR-009, plan D8).
