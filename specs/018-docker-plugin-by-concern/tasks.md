# Tasks: The docker plugin registers storage, images and instances apart, and image work has a kind of its own

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/image-provider.md](contracts/image-provider.md),
[contracts/docker-registrations.md](contracts/docker-registrations.md),
[quickstart.md](quickstart.md)

**Tests**: requested. The plan's delivery order starts with the tests,
seen to fail where they can (plan, Delivery order 1; Constitution II and
IX). Each story ends in a checkpoint the quickstart names.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/018-docker-plugin-by-concern`, in the linked
  worktree `.claude/worktrees/018`. The shared checkout stays on
  `develop`.
- The plan's decisions D1 to D10 were taken on 2026-12-09: the defaults,
  except D6 (each part lists its own for the inventory, and the runtime
  joins them).
- **Nothing is pushed, merged, released or taken** by a task here
  except those marked as the operator's word. Nothing is committed
  unless the operator asks.
- An agent that writes or runs code works in a worktree of its own. Its
  diff is moved onto the branch and checked file by file. An agent's
  test run is wrapped in `/usr/local/bin/timeout 1500`.
- A file that moves is moved with `git mv` before it is edited, so its
  history follows it. The terraform modules and `data/image-sources.yml`
  move byte for byte.
- A new file is `git add -N`'d before `just lint`, or `reuse lint` fails
  on its folder's `__pycache__`.
- No test asserts a sentence (Constitution IX). A refusal is asserted by
  its class, the point where it is raised, and the names its message
  carries.
- No repository-property test is added. The parts' import rule is
  quickstart step 3, run once at the merge (clarification Q2, plan D1).
  The existing import-closure test loses its docker pair and gains none.
- The goldens are never regenerated (`just golden-regen` is not run). A
  golden that differs is a defect to fix in the code (FR-006).
- Versions (plan D9): the contract moves 0.5.7 -> 0.5.8 by hand, because
  it has no bump recipe. The kit moves 0.2.10 -> 0.2.11 with `just
  sdk-bump kit last`, and then `just surface-record`. The Terraform line
  does not move.
- Run Python as `uv run --no-sync python`. Iterate with `just test-one`.
  The acceptance tests are `just test`, about 6 to 10 minutes.
- The budget is counted with these commands (the plan's "Today" figures
  came from them):
  - source lines: `git ls-files -- ':(glob)src/**/*.py' ':(glob)packages/*/src/**/*.py' | xargs cat | wc -l`;
  - the docker plugin: `git ls-files -- ':(glob)packages/docker-plugin/src/**/*.py' | xargs cat | wc -l`;
  - test lines: `git ls-files -- ':(glob)tests/**/*.py' ':(glob)packages/*/tests/**/*.py' | xargs cat | wc -l`.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| D1-D10 (decided) | 2026-12-09, asked one at a time ("ask me the 018 decisions one at a time"). The defaults of D1 to D5 and D7 to D10: one package of four subpackages; four entry points; `contract/image_provider.py`; the order own, provider, default; the provider class answers the class-level questions; two providers refused at discovery and the runtime's plugin skipped; the container double gets a provider and the cloud double keeps its own answers; the release with `--full`; the Packer and Ansible plugins unchanged. D6, the operator's choice: each part lists its own and the runtime joins them; the spec's US1 scenario 2 and Key Entities carry a dated note |
| Budget | 2026-12-09, the operator: "018 is likely to expand the budget a bit. That's OK." Growth past a range is accepted; its reason is still written in the plan's "Actual" column |
| Analysis fixes | 2026-12-09, the operator: "apply 018 remediations: all; 1: a; 4: a; 10: a", after `/speckit-analyze 018` (3 critical, 2 medium, 7 low). C1 (Constitution VI): a provider is usable only from the distribution that registers its runtime type; one from another distribution is refused at discovery, alone (plan D7, the VI row and Complexity Tracking; data-model.md; contracts/image-provider.md; T005 b and e, T009, T029 a, T032). C2 (X): the plan's "Statements" list the docker plugin's SDK-range comment and the `Justfile`'s comment on `test-docker-alone` (T021). C3 (IX): T013 asserts the inventory's answer, not an order. U1: `image_class_for` takes the member and settles each class-level question by itself (plan D5; the contract; T004 h, T007, T009, T010). I1 to I3: dated notes in the spec (FR-010, US1's independent test, FR-003 and the runtime's Key Entity). I4: `DOCKER_RUNTIME` in `names` (plan D1, the data model). U2: the binding named, `bind_run`, and the default kept only once a registry is read (T004, T008). I5: T012 asserts no entry point's name. G1: T038's pattern. G2: T036 states no count |

---

## Phase 1: Setup

- [ ] T001 Read the shared tree first: `git reflog -5 --date=iso` and `git status --short` in the main checkout. Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. In `.claude/worktrees/018`, `git fetch origin`. Record that `git diff --stat HEAD origin/develop -- packages src tests` is empty: `develop`'s commits past the branch (`2fff0412`, `5ebbe9b4`) are records only, so they are brought in at T045, not now. Then run `just init` and record the start commit
- [ ] T002 Run `just test` to a log before any change. Record the pytest line (2,830 passed at `develop`'s `5ebbe9b4` code), the type check (0 errors) and each isolated run's line. Measure the budget with the Working rules' commands. If any figure differs from the "Today" column of `specs/018-docker-plugin-by-concern/plan.md` (49,606; 2,349; 53,191), write the start commit's figures there

---

## Phase 2: Foundational (the kind in the contract, the kit and discovery)

**Purpose**: the image-provider kind, its base, and the runtime base's
forwarding, so every story has something to register and to ask
(FR-007, FR-008, FR-010; [contracts/image-provider.md](contracts/image-provider.md)).
No caller changes, and every runtime answers as before.

**⚠️ CRITICAL**: no story starts until T011 passes.

### Tests first (the kind)

- [ ] T003 [P] In `packages/contract/tests/test_contract_declares.py`, add these cases:
  - `protocol_for(VCT.IMAGE_PROVIDER)` is `ImageProviderProtocol`, and `VCT.IMAGE_PROVIDER == "image_provider"`;
  - the protocol's own members are `runtime` and the 19 image members in the contract's table (contracts/image-provider.md); `image_source_entries` and `vendor_image_keys` are class methods;
  - each image member's signature equals `RuntimeBuilderProtocol`'s, so a caller may ask either.

  Make sure `test_every_module_imports_and_declares_protocols` reads the new module `contract/image_provider.py`. Run the file and record the failures (the names do not exist yet)
- [ ] T004 [P] Create `packages/base/tests/test_image_provider_forwarding.py`, with the SPDX header its neighbours carry. In it, a small runtime class on `ContainerBuilderBase` and a provider class on `ImageProviderBase` for its type, registered in a `Registry` as a run registers them, the runtime's model bound to it with `model.bind_run(reg)` (`packages/base/src/cs_image_system/base/models/builder_model.py:122`; research R5). The cases:
  - **(a) Forwarding.** Asked of the runtime, `query_images`, `retag_image`, `packer_source_type` and `build_id_from_artifact` give the provider's answers. Asked of `runtime.image_provider()`, they give the same.
  - **(b) Order.** A runtime class that defines `query_images` itself answers with its own, and the provider's is not asked.
  - **(c) No provider registered.** The runtime answers as before: `query_provider_image` is `None`; `supported_query_keys` is empty; `packer_source_type` raises `NotImplementedError` naming the runtime's class, not `ImageProviderBase`.
  - **(d) Outside a run.** A runtime whose model is bound to no run gets the kit's defaults, as in (c). Once its model is bound to a registry holding a provider, the runtime answers through that provider.
  - **(e) One provider per runtime.** `runtime.image_provider()` is the same object on two asks, and its `runtime` is that runtime.
  - **(f) The families' path.** The default `create_provider_specific_image_resolved` uses the runtime's own `provider_specific_image_class()` when the runtime class overrides it, and registers the image in the runtime's run under the runtime's name, as today.
  - **(g) No loop.** With neither an override nor a provider, every forwarded member returns its default or raises its refusal; none raises `RecursionError`.
  - **(h) The class-level answers**, each settled by itself (contracts/image-provider.md, "The class-level answers"):
    - `image_class_for(runtime_cls, provider_cls, "image_source_entries")` is the runtime class when it sets `image_source_package` or defines `image_source_entries` below the kit's bases;
    - `image_class_for(runtime_cls, provider_cls, "vendor_image_keys")` is the runtime class when it defines `vendor_image_keys` below the kit's bases;
    - else `provider_cls`; else the runtime class when `provider_cls` is `None`;
    - a mixed case: a runtime class that sets `image_source_package` and a provider that declares vendor keys give the runtime class for the catalog and the provider class for the keys;
    - the image-source catalog of a registry holding the runtime and its provider lists the provider's packaged entries.

  Run the file and record the failures. The existing `packages/base/tests/test_runtime_vendor_image_keys.py` must still pass
- [ ] T005 [P] In the style of their neighbours (fake candidates, `caplog`), add these cases:
  - In `packages/engine/tests/test_unusable_plugins.py`:
    - **(a)** a candidate in the `runtime` group that registers only an image provider is usable;
    - **(b)** a provider candidate shipping an image-source block for the runtime type it serves is no collision with the candidate that registers that runtime, when both come from one distribution. A block for a type it neither registers nor serves, which another candidate registers, still skips both;
    - **(c)** a provider class without `retag_image` is refused at discovery. The line names the class, `ImageProviderProtocol` and `retag_image`;
    - **(e)** a provider candidate from one distribution, for a runtime type a candidate of another distribution registers, is skipped alone (plan D7, added 2026-12-09; Constitution VI). Its line names the runtime type and the other distribution. The runtime's candidate stays usable, and its image answers are the same as with the provider not installed. A block that provider ships for that type is refused with it. A provider for a runtime type nothing registers still loads.
  - In `packages/engine/tests/test_vendor_image_keys.py`:
    - **(d)** for a runtime type whose provider declares vendor keys and whose runtime declares none, the keys read are the provider's; a runtime that declares its own keeps them.

  Run them and record the failures

### Implementation (the kind)

- [ ] T006 The contract (D3; contracts/image-provider.md, "The contract"):
  - in `packages/contract/src/cs_image_system/contract/constants.py`, add `VCT.IMAGE_PROVIDER = "image_provider"`. Add no model classification, and leave `PLUGIN_TYPES` as it is (research R3);
  - create `packages/contract/src/cs_image_system/contract/image_provider.py`, with the SPDX header its neighbours carry. In it, `ImageProviderProtocol` extends `PluginArtifactProtocol` and declares the 20 members of the contract's table: `runtime` (a property), and each image member with the signature copied from `RuntimeBuilderProtocol` in `contract/runtime.py` (the `PSISourceKind.IMAGE` default too). It is decorated as its neighbours' protocols are;
  - in `packages/contract/src/cs_image_system/contract/testing.py`, `protocol_for` maps `VCT.IMAGE_PROVIDER` to `image_provider.ImageProviderProtocol`.

  Then move the version and the floors:
  - `packages/contract/pyproject.toml` goes 0.5.7 -> 0.5.8, and the root `pyproject.toml` pin becomes `cs-image-system-contract==0.5.8`;
  - `packages/base/pyproject.toml` and `packages/engine/pyproject.toml` take `cs-image-system-contract>=0.5.8,<0.6` (D9).

  Run `just init`; the lock follows. T003 passes
- [ ] T007 Create the kit's provider base, `packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py`, with the SPDX header (contracts/image-provider.md, "The kit"):
  - **`ImageProviderBase(runtime)`.** It keeps the runtime as `runtime`, and `csis_classifier()` is `VCT.IMAGE_PROVIDER`.
  - **The defaults move here**, cut from `builder_base_runtime.py`, never copied. Each keeps today's body: `query_provider_image`, `query_provider_image_by_id`, `query_images`, `dispose_image`, `retag_image`, `release_commands`, `image_name_problem`, `image_name_as_made`, `supported_query_keys`, `translate_image_query`, `packer_source_type`, `packer_source_blocks`, `packer_post_processor_blocks`, `build_id_from_artifact`, `provider_specific_image_class`, `prepare_provider_specific_image`, `create_provider_specific_image_resolved`, `create_provider_specific_image_deferred`, `image_source_package` with `image_source_entries`, and `vendor_image_keys`.
  - **Asking the runtime.** Inside the base, a default that needs another image answer asks `self.runtime` for it: `create_*` call `self.runtime.provider_specific_image_class()`, and register in the runtime's run under the runtime's name. Only `create_*` do this, so nothing loops (T004 g).
  - **Refusals** name `type(self.runtime)`, as today's name the runtime class.
  - **`image_class_for(runtime_cls, provider_cls, member)`**, a function of this module, each question settled by itself, as T004 (h) states.
  - **No import cycle.** The module types its runtime against the contract's `RuntimeBuilderProtocol`. It imports nothing of `builder_base_runtime`, not even for typing, and no import of our own modules is function-local. Then `tests/test_import_closure.py` keeps `SCC_TOP_MAX`, `SCC_ALL_MAX` and `LAZY_EDGES_CORE_MAX`
- [ ] T008 The forwarding, in `packages/base/src/cs_image_system/base/basic/builder_base_runtime.py` (D4):
  - **`image_provider()`.** It finds the class registered under `VCT.IMAGE_PROVIDER` for `type(self).csis_name()` in `self._model_registry()` (research R5), builds it once bound to `self`, and keeps it. Before reading the registry it checks that the model is bound to a run: an unbound model's `_reg` raises `RuntimeError` (`packages/base/src/cs_image_system/base/models/builder_model.py:137-145`).
    - With the model bound to no run, it gives an `ImageProviderBase(self)` and keeps nothing, so a registry bound later is still read.
    - With a registry that holds no provider for the type, it gives an `ImageProviderBase(self)` and keeps it.
  - **The instance members.** Each of the 17 instance image members, and `prepare_provider_specific_image`, keeps its signature and answers `self.image_provider().<member>(...)`.
  - **The class-level members.** `image_source_package`, `image_source_entries` and `vendor_image_keys` stay on the runtime base and answer as today, from the code moved in T007, no body copied. A class has no run; the readers use `image_class_for` (T010).
  - **Not image members.** `inventory` and `label_key_problem` do not move (D6).

  Then:
  - run `BUMPVERSION_ALLOW_DIRTY=true just sdk-bump kit last`: the kit goes 0.2.10 -> 0.2.11, its exact pins move, and the lock follows;
  - run `just surface-record`. The diff of `packages/base/surface-baseline.txt` holds only added lines (`ImageProviderBase` and its members, `image_class_for`, `RuntimeBuilderBase.image_provider`). A changed or removed line is a defect (FR-010).

  T004 passes. Record the versions and the surface diff's line counts
- [ ] T009 Discovery, in `packages/engine/src/cs_image_system/engine/loader.py` (D2, D5, D7):
  - `GROUP_CLASSIFICATIONS["runtime"]` gains `VCT.IMAGE_PROVIDER`;
  - the image-source blocks a candidate ships (~330-349) are read through `image_class_for(..., "image_source_entries")` from its runtime classes and its providers' classes;
  - `_a_block_for_anothers_runtime` lets a candidate ship blocks for the runtime types its providers serve (each provider class's `csis_name()`), when the same distribution registers that type or nothing does;
  - a provider for a runtime type that a candidate of another distribution registers is skipped alone, as `REFUSED`, in one line naming the runtime type and that distribution (the candidates' third member is the distribution's name). This runs before the collision checks, so the runtime's candidate is never skipped for it.

  T005 (a) to (c) and (e) pass
- [ ] T010 The readers of class-level answers (D5, research R7):
  - `packages/base/src/cs_image_system/base/image_sources.py` (`_runtime_entries` and the catalog's classes) reads each runtime type's entries from `image_class_for(runtime_cls, provider_cls, "image_source_entries")`, the provider class taken from the registry's `IMAGE_PROVIDER` registrations by runtime type;
  - `packages/engine/src/cs_image_system/engine/commands/emission.py` (`config-drift` at ~360, `runtime-unchanged` at ~474) passes `vendor_image_keys` the classes `image_class_for(runtime_cls, provider_cls, "vendor_image_keys")` gives.

  T004 (h) and T005 (d) pass
- [ ] T011 Checkpoint:
  - `just test-one packages/contract/tests packages/base/tests packages/engine/tests -q` passes;
  - `just typecheck` gives 0 errors, and `just lint` is clean;
  - `just pytest` passes. Every runtime, docker included, still answers through its own members, which come first (D4), so nothing changed for them.

**Checkpoint**: the kind exists and is forwarded to; every story can
start.

---

## Phase 3: User Story 1 - Each concern in its own registered part (Priority: P1) 🎯 MVP

**Goal**: the docker plugin as one package of four parts, each with its
own registration, namespace and entry point; the runtime holds no image
work (FR-001 to FR-004, SC-001, SC-002).

**Independent Test**: quickstart steps 1 to 3; T012's and T013's tests.

### Tests first (US1)

- [ ] T012 [P] [US1] Create `packages/docker-plugin/tests/unit/test_docker_registrations.py`, with the SPDX header. Each of the four initializers in `cs_image_system.docker.plugin` returns one record. Its namespace and registered `(classification, name)` keys are those of contracts/docker-registrations.md:
  - `docker-runtime`: the runtime `docker`, its model, `DockerCLIVersionChecker`;
  - `docker-images`: the image provider `docker`, alone;
  - `docker-instances`: `tofu-docker`, its model, `TofuVersionChecker`;
  - `docker-storage`: `tf-docker-volume` and its model.

  The installed modules (`installed_modules()`, research R9) list `docker_container` and `docker_volume` from this distribution. No case asserts an entry point's name: quickstart step 1 reads the installed entry points once (the analysis of 2026-12-09, I5). Run it and record that it fails (no such module)
- [ ] T013 [P] [US1] In `packages/docker-plugin/tests/unit/test_docker_runtime.py` (its imports moved to `cs_image_system.docker.*`), the cases of image work ask `DockerImageProvider(runtime)` and expect today's answers: the queries, the listing, dispose, retag, release, the naming rules, the Packer source and post-processor blocks, the source type and the build id. A runtime made outside a run gets the kit's defaults (D4), so these unit tests ask the provider. Add these cases:
  - for one stubbed daemon, the inventory's answer equals the answer today's code gives (the same instances, images, disks and owners), joined from the three parts' lists (D6). No case asserts an order (Constitution IX);
  - a runtime bound to a registry that holds `DockerImageProvider` (as T004 binds one) gives the provider's answer when it is asked `query_images` (SC-001, by its answers). Which class defines what is quickstart step 2's to read, not a test's (Constitution IX).

  Run it and record that it fails

### Implementation (US1)

- [ ] T014 [US1] Lay out `packages/docker-plugin/src/cs_image_system/docker/` with `git mv` (D1; data-model.md, "The parts"):
  - **The shared names.** `docker_runtime/docker_names.py` -> `docker/names.py`. It gains `DOCKER_RUNTIME` (from the runtime builders) and `bake_container_name` (from `docker_packer_source.py:46`). It gains `DockerDaemonCall`, a protocol for the daemon's call (`docker_call(*args, timeout=600, check=True)`, `tool_environment()`) that the parts type against.
  - **The runtime part, `docker/runtime/`.** It receives:
    - `docker_runtime_models.py` -> `runtime/model.py`;
    - `local_target.py` -> `runtime/local_target.py`;
    - `bootstrap.py` -> `runtime/bootstrap.py`;
    - `docker_runtime_builders.py` -> `runtime/daemon.py`.
  - **The images part, `docker/images/`.** It receives:
    - `docker_packer_source.py` -> `images/packer_source.py`;
    - `docker_provider_specific_image.py` -> `images/provider_specific_image.py`;
    - `data/image-sources.yml` -> `images/data/image-sources.yml`.
  - **The instances part, `docker/instances/`.** It receives:
    - `tf_docker_plugin/tf_docker_instance_builder.py` -> `instances/root.py`;
    - `tf_docker_plugin/tf_docker_models.py` -> `instances/model.py`, keeping `TOFU_DOCKER` and its model;
    - `tfmodules/docker_container/` -> `instances/tfmodules/docker_container/`.
  - **The storage part, `docker/storage/`.** It receives:
    - `tf_docker_plugin/tf_docker_storage_builder.py` -> `storage/root.py`;
    - `storage/model.py`, new, taking `TF_DOCKER_VOLUME` and its model out of `tf_docker_models.py`;
    - `tfmodules/docker_volume/` -> `storage/tfmodules/docker_volume/`.
  - **The wiring.** `docker_runtime/main.py` -> `docker/plugin.py`; `tf_docker_plugin/main.py` is removed (its record moves in T019). `docker_runtime/testing.py` -> `docker/testing.py`.
  - **Package files.** An `__init__.py` in each new package, with the SPDX header. Those of `docker_runtime/` and `tf_docker_plugin/` go, and so do the two directories.

  `git diff -M --stat --cached` shows the terraform files and `image-sources.yml` as 100% renames. Imports are fixed as each part is made (T015 to T019)
- [ ] T015 [US1] The images part (FR-003, FR-004; research R1). Create `docker/images/provider.py` holding `DockerImageProvider(ImageProviderBase)`, whose `csis_name()` is `DOCKER_RUNTIME`.
  - **What moves.** Cut these out of `runtime/daemon.py`, never copied:
    - the image members: `provider_specific_image_class`, `prepare_provider_specific_image`, `supported_query_keys`, `translate_image_query` (the method and the module-level function), `vendor_image_keys`, `query_provider_image`, `query_provider_image_by_id`, `query_images`, `dispose_image`, `retag_image`, `release_commands`, `image_name_as_made`, `image_name_problem`, `packer_source_type`, `packer_source_blocks`, `packer_post_processor_blocks`, `build_id_from_artifact`;
    - their helpers: `_pull`, `_resolved`, `_inspect`, `_record`, `_our_images`, `_labels_with_movable`, `_display_name`, `_move_tags`.
  - **`image_source_package`** is `"cs_image_system.docker.images"`.
  - **The daemon** is reached only through `self.runtime`, typed as `names.DockerDaemonCall`.
  - **The images' list for the inventory.** A function in the part gives each labelled image with the configuration that owns it (D6).
  - **Imports.** The part imports nothing of the plugin but `names`.
- [ ] T016 [US1] The instances part (FR-003, clarification Q1).
  - **The container answers.** Create `docker/instances/containers.py` holding `DockerContainerAnswers`, a mixin typed against `names.DockerDaemonCall`. Cut into it from `runtime/daemon.py`:
    - `launch_delivery`, `instance_tags`, `retag_instance`;
    - the boot image, identity and power-state questions, `start_instance`, `stop_instance`;
    - `run_session_command`, `ssh_proxy_command`, `verify_instance`, `_container`;
    - a bake's build container: `session_mechanism`, `default_bake_user`, `bake_ssh_username`, `bake_settle_commands`, `bake_ansible_vars` (reading `names.bake_container_name`).
  - **The containers' list for the inventory.** A function gives each container with its owning configuration (D6).
  - **The root.** `instances/root.py` and `instances/model.py` import their names from `names` and `instances.model`.
  - **Imports.** The part imports nothing of the plugin but `names`.
- [ ] T017 [US1] The storage part.
  - `storage/root.py` and `storage/model.py` import their names from `names` and `storage.model`.
  - A function gives the volumes' list for the inventory, each volume with its owning configuration (D6).
  - The part imports nothing of the plugin but `names`.
- [ ] T018 [US1] The runtime part. `runtime/daemon.py` keeps the daemon alone (FR-003; research R1):
  - **What stays.** It keeps `probe_daemon`, `daemon_where`, `DockerUnreachable`, `session_status`, `credential_environment_prefixes`, `classify_failure`, `docker_binary`, `tool_environment`, `docker_call` and `_docker`, `local_test_target`, `label_key_problem` and `DockerCLIVersionChecker`.
  - **The daemon class.** It is `DockerDaemon(ContainerBuilderBase[DockerContainerBuilderModel])`.
  - **What it holds no more.** No image member, no container member, no `inventory`.
  - **Imports.** The part imports nothing of the plugin but `names`.
- [ ] T019 [US1] The wiring, `docker/plugin.py` (D1, D2, D6):
  - **The runtime class.** `DockerContainerBuilder(DockerContainerAnswers, DockerDaemon, PluginArtifactProtocol)`, whose `csis_name()` is `DOCKER_RUNTIME`. It defines no image member (SC-001). Its `inventory()` joins the three parts' lists into today's answer, with the same keys and order.
  - **The four records.** Four metadata classes and four initializers, `initialize_runtime`, `initialize_images`, `initialize_instances` and `initialize_storage`, each setting its own `_namespace`:
    - `docker-runtime`: `{DOCKER_RUNTIME: [DockerContainerBuilderModel, DockerContainerBuilder, DockerCLIVersionChecker]}`;
    - `docker-images`: `{DOCKER_RUNTIME: [DockerImageProvider]}`;
    - `docker-instances`: `{TOFU_DOCKER: [TofuDockerInstanceBuilderModel, TofuDockerInstanceBuilder, TofuVersionChecker]}`;
    - `docker-storage`: `{TF_DOCKER_VOLUME: [TofuDockerVolumeStorageBuilderModel, TofuDockerVolumeStorageBuilder]}`.

    Each record carries its model-to-builder map, as today's records do.
- [ ] T020 [US1] The test kit, `docker/testing.py` (research R10):
  - `stub()` patches `DockerImageProvider` for the image answers (`query_provider_image`, `query_images`, `retag_image`), and the runtime class for `run_session_command`, which is a container answer;
  - `stub_daemon()` patches `subprocess` in the module that now calls it (`runtime/daemon.py`), and each shipped member on the class that now holds it.
- [ ] T021 [US1] `packages/docker-plugin/pyproject.toml` (contracts/docker-registrations.md):
  - **The registrations.** The entry points:
    - `runtime`: `docker = "cs_image_system.docker.plugin:initialize_runtime"` and `docker-images = "cs_image_system.docker.plugin:initialize_images"`;
    - `instance`: `docker-instances = "cs_image_system.docker.plugin:initialize_instances"` (`tf-docker-plugin` goes);
    - `storage`: `docker-storage = "cs_image_system.docker.plugin:initialize_storage"`.
  - **The modules and the bootstrap.**
    - `cs_image_system.modules`: `docker-instances = "cs_image_system.docker.instances:tfmodules"` and `docker-storage = "cs_image_system.docker.storage:tfmodules"`, in place of `modules`;
    - `cs_image_system.bootstrap`: `docker = "cs_image_system.docker.runtime.bootstrap:docker_section"`.
  - **The floors.** The kit `>=0.2.11,<0.3` and the contract `>=0.5.8,<0.6` (D9). The terraform libraries stay `>=0.2.3,<0.3`.
  - **Statements made false** (Principle X; each in the plan's "Statements"):
    - the description (line 8) names the four parts;
    - the comments on the SDK range (lines 16-22) give the floors' reason: the image-provider kind (018);
    - the comments on the entry points (52-63, 73-76) are rewritten;
    - the `Justfile`'s comment above `test-docker-alone` names the kit range `>=0.2.11,<0.3`.

  Run `just init`. Record that `uv run --no-sync cs-image-system modules` lists the same two modules from the same distribution (research R9)
- [ ] T022 [P] [US1] The docker plugin's other tests (`packages/docker-plugin/tests/**`, except T012's and T013's files) import from `cs_image_system.docker.*`. A patch of an image hook on `DockerContainerBuilder` stays: it is the runtime's own answer, which comes first (D4). These change:
  - `tests/pipeline/test_golden.py:32` and `tests/pipeline/test_leaves_the_process_alone.py:38` expect the module family `"docker"`;
  - `tests/unit/test_keeps_to_the_surface.py` sets `OWN = ["cs_image_system.docker"]`;
  - `tests/regen_golden.py` and `tests/live/test_mod_tests_live.py` take the new paths.
- [ ] T023 [P] [US1] The repository's tests (`tests/**`) import from `cs_image_system.docker.*`: every file research R10 names, `tests/harness.py` among them. These change:
  - `tests/test_justfile_contract.py:223` patches `probe_daemon` in `cs_image_system.docker.runtime.daemon`;
  - `tests/test_load_failures.py` imports `DockerUnreachable` from there;
  - a test that reads a class-level image answer of the docker runtime reads it from `DockerImageProvider`, or through `image_class_for` (`tests/test_docs_image_sources.py:29,62`; `tests/test_image_sources.py:197,208`, whose pair names `cs_image_system.docker.images.provider`);
  - `tests/test_import_closure.py` removes the pair `tf_docker_plugin->docker_runtime` and adds none;
  - `tests/test_neutral_tofu_root.py` forbids `cs_image_system.docker` (line 64), and line 102 reads the instances record;
  - `tests/test_registration_namespaces.py` (lines 135-177, 211, 291-293) moves its `tf-docker` cases to `docker-instances` and `docker-storage`, and its entry-point name to `docker-instances`.
- [ ] T024 [US1] Checkpoint:
  - `just test-one packages/docker-plugin/tests/unit packages/docker-plugin/tests/pipeline tests/test_registration_namespaces.py tests/test_import_closure.py tests/test_neutral_tofu_root.py tests/test_image_sources.py tests/test_docs_image_sources.py -q` passes;
  - `just typecheck` gives 0 errors, and `just lint` is clean;
  - quickstart steps 1 to 3 give what they expect. Record the output; the record that stands for step 3 is T040's, on the final code.

**Checkpoint**: four registrations; the runtime holds no image work; the
parts import nothing of each other but the names.

---

## Phase 4: User Story 2 - Configurations keep their words and their emission (Priority: P1)

**Goal**: every word but the two former qualified ones loads as before;
the emission is byte-identical (FR-005, FR-006, SC-003).

**Independent Test**: quickstart steps 4 and 5; T025's test; the goldens.

- [ ] T025 [P] [US2] In `tests/test_unknown_prefix.py`, the `REFUSED` cases move to the new namespaces:
  - `unheld-instance-prefix` writes `tf-docker-instance/tofu-docker` and names `docker-instances/tofu-docker`;
  - new case: `tf-docker/tofu-docker` names `docker-instances/tofu-docker` and `tofu-docker`;
  - new case: a `STORAGE` case on `storage-builders.yml`'s `type: tf-docker-volume` writes `tf-docker/tf-docker-volume` and names `docker-storage/tf-docker-volume` and `tf-docker-volume`;
  - new case: `docker-instances/tofu-docker`, `docker-storage/tf-docker-volume` and `docker-runtime/docker` each validate (exit 0).

  Assert by the names the line carries, as the file does. Written before T021, the former words load, so their cases fail: record that
- [ ] T026 [US2] In `src/cs_image_system/extras.py` (line 52), `"docker"` names `("docker-runtime", "docker-images", "docker-instances", "docker-storage")`. The bare-word table (~120-123) does not change
- [ ] T027 [US2] In `tests/fixtures/config/cfg/runtime-builders.yml` (~line 9), the comment "the tf-docker roots" becomes "the docker roots" (Principle X). Nothing else in the fixture changes
- [ ] T028 [US2] Checkpoint (quickstart step 4):
  - `just test-one tests/test_golden.py packages/docker-plugin/tests/pipeline/test_golden.py tests/test_unknown_prefix.py -q` passes;
  - `git diff --stat develop -- tests/fixtures/golden packages/docker-plugin/tests/golden packages/system/tests/golden` is empty.

**Checkpoint**: the words and the emission hold.

---

## Phase 5: User Story 3 - Image work is a kind any runtime can use (Priority: P2)

**Goal**: the container double serves its images through a provider of
its own, the cloud double through itself, and two providers for one
runtime are refused (FR-008, FR-009, SC-004).

**Independent Test**: T029's and T030's tests; `just test-core`.

- [ ] T029 [P] [US3] In `packages/engine/tests/test_unusable_plugins.py`, add these cases (D7; contracts/image-provider.md, "Discovery"):
  - **(a) Two providers.** Two candidates, from two namespaces of the distribution that registers runtime type `x`, each register an image provider for `x` with different classes (a provider from another distribution is refused alone first, T005 e). Both are skipped, in one line naming both plugins and `'x'`. The candidate that registers runtime `x` is skipped too, its cause naming both providers. This holds whichever order discovery finds them in.
  - **(b) One class twice.** The same provider class from two candidates is no collision.
  - **(c) Nobody's runtime.** A provider for a runtime type nothing registers loads and is never asked.
  - **(d) At load.** A configuration declaring runtime `x` is refused in one line, through `unknown_type_lines`: the runtime's plugin is installed but could not be used, its cause naming both providers (US3 scenario 3).

  Run them and record the failures
- [ ] T030 [P] [US3] Create `packages/system/tests/test_the_doubles_image_work.py`, with the SPDX header, in a stubbed run (FR-009; US3 scenarios 1 and 2):
  - **(a) The container double.** On `test-double`, `query_images`, `packer_source_type` and `packer_source_blocks`, asked of the runtime, give `DoubleImageProvider`'s answers, and the same asked of `runtime.image_provider()`.
  - **(b) Its bake user.** `default_bake_user` is still the runtime's answer.
  - **(c) The cloud double.** `test-cloud` answers its image work as before, with no provider registered for it.

  Run it and record the failures
- [ ] T031 [US3] In `packages/system/src/cs_image_system/system/testing/double.py` (D8):
  - `DoubleImageProvider(ImageProviderBase)` for the double's runtime type holds the image answers cut from `DoubleRuntimeBuilder` (lines 104-128: `provider_specific_image_class`, `supported_query_keys`, `translate_image_query`, `query_provider_image`, `query_images`, `packer_source_type`, `packer_source_blocks`);
  - `default_bake_user` stays the runtime's;
  - `DoubleMetadata` registers the provider beside the runtime, so `stub()` brings it in;
  - `cloud_double.py` does not change.

  T030 passes
- [ ] T032 [US3] In `packages/engine/src/cs_image_system/engine/loader.py`, beside `_one_key_two_classes`, add a check for two providers of one runtime type, of different classes, from any namespaces of the distribution that registers that type, or for a type nothing registers (D7). Providers T009 refused for coming from another distribution are no longer candidates here:
  - both candidates are skipped as a collision, in one line naming both and the runtime type;
  - each candidate that registers that runtime type is skipped too, its cause naming both providers, so a configuration that uses the runtime is refused at load in the existing line.

  T029 passes
- [ ] T033 [US3] `docs/WRITING_A_PROVIDER.md`:
  - **The module paths.** Those at ~24-37, 67-72 and 190 become the new package's: `tfmodules/` under each part, `docker/testing.py`. "Docker's two halves each name their own" becomes its four parts, each with its own namespace.
  - **How a runtime gives its image work to an image provider**, for US3's plugin author:
    - the classification and `ImageProviderBase`;
    - a record of its own in the runtime group, its `csis_name()` the runtime type;
    - the order (own, provider, default);
    - the class-level answers through `image_class_for`;
    - the refusal of two providers.
  - **No lists copied.** It links the contract's and the kit's READMEs for the members, and lists none (Constitution VIII).
- [ ] T034 [US3] Checkpoint:
  - `just test-one packages/engine/tests packages/system/tests -q` passes;
  - `just test-core` passes, with no provider installed;
  - `just typecheck` gives 0 errors, and `just lint` is clean.

**Checkpoint**: all three stories hold.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [ ] T035 [P] Rewrite `packages/docker-plugin/README.md` for four parts (plan, "Statements", lines 9-30, 66-76, 137, 180, 211-251, 325, 470, 599, 661):
  - where each concern lives, and its namespace;
  - the image provider, and the runtime's forwarding;
  - the former `tf-docker/...` words refused;
  - links to the new module paths.
- [ ] T036 [P] The SDK's documents:
  - `packages/contract/README.md`: the module table (~24-27) and the protocol table (~69) gain the kind, stating no count of its members (the 2026-12-09 remedies removed the members' count there; Constitution VIII), and the version table gains 0.5.8;
  - `packages/base/README.md`: the bases table (~465-468) gains `ImageProviderBase`, the forwarding and `image_class_for`; "the docker runtime sets the repository its floating tag is read from" (~941-944) becomes the docker image provider;
  - `packages/hashicorp-utils/README.md` (~29-31): the importer becomes the docker plugin's images part.
- [ ] T037 [P] The system's documents (plan, "Statements"):
  - `docs/PLUGINS.md` (~92, 140-145): the docker plugin's row and its namespaces;
  - `docs/DESCRIPTION.md` (~111);
  - `docs/CONFIGURATION.md` (~1032, 1493, 1570): the links to `images/data/image-sources.yml`, `instances/model.py` and `storage/model.py`;
  - `docs/OPERATIONS.md` (~3339): `[docker]` installs the image provider too;
  - `README.md` (~122-124): the docker plugin's line gains its images;
  - `docs/DESIGN.md`: §1's "Entirely plugin-based" row gains image work as a kind of its own, the progress record; §3's list of the contract's modules (~1066-1070) gains `image_provider`.

  The statements the plan lists under "Not changed" stay as they are
- [ ] T038 Search with `git grep -n -E 'docker_runtime|tf_docker_plugin|tf-docker([^-]|$)'` over `docs/`, `README.md`, `packages/*/README.md`, `packages/*/pyproject.toml`, `Justfile`, `src/`, `packages/*/src/` and `tests/`. Record that it finds nothing outside `specs/` but T025's former-word cases. Then run the documentation tests: `just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_docs_image_sources.py tests/test_package_metadata.py -q`
- [ ] T039 Run `just test` to a log, and record:
  - the pytest line, with no `skipped`, and the type check at 0 errors;
  - each isolated run's line. `test-docker-alone`'s low end says the kit 0.2.11 and the contract 0.5.8 came from this repository's build (research R12).

  Then run `just full-test` to a log: 25 to 29 minutes at 019. It needs the container daemon and the sessions its legs name (`just full-test-legs list`); power states are the operator's. Record its last line.

  Measure the budget with the Working rules' commands. Fill the plan's "Actual" column, a reason for each figure past its range. Count `ImageProviderProtocol`'s members (20) and the dependencies as they stand
- [ ] T040 Walk quickstart steps 1 to 6 on the final code, and record each step's output against what it expects. Step 3 is the one record of the parts' import rule (SC-002, clarification Q2)
- [ ] T041 Run `/speckit-converge 018` with an independent read-only reader, and check each finding before it is appended. Complete any task it appends, and record what it found
- [ ] T042 Bring the specification's files up to date with the date: the status line of `specs/018-docker-plugin-by-concern/spec.md`, and row 018 of `specs/README.md` (its State, Tasks, Converged and Last converge check) with its history entry
- [ ] T043 **The operator's word**: commit and push the branch
- [ ] T044 The branch's CI passes every job (verify, core-alone, terraform-alone, docker-alone, quickstart, live). Record the run
- [ ] T045 **The operator's word**: squash-merge `feature/018-docker-plugin-by-concern` into `develop`, keeping the branch. Steps:
  1. Back up the workspace file to the scratchpad's `ws/`.
  2. Bring `develop` into the branch first. In `specs/README.md`, keep `develop`'s lines for the other specifications and the branch's row 018 with its history entry.
  3. Squash-merge, by git-flow's finish (`--squash --keep --push`) or by hand. The message is the outcome, `---`, the plan verbatim, then the trailer.
  4. Check `git diff develop feature/018-docker-plugin-by-concern` is empty, and `cmp` the workspace file against its backup.
- [ ] T046 After the merge, `develop`'s CI and CI from scratch pass on the merge commit. Record both runs
- [ ] T047 **RELEASE**, the operator's word (D9). The next development release after the newest one published: `just release patch --full`, unless the operator says "the lighter gate". Then run `GH_PAGER=cat just release-watch <version>`: every run it started passes. Record that TestPyPI holds the contract 0.5.8 and the kit 0.2.11. The contract 0.5.7 was never published, and this release carries 0.5.8 in its place
- [ ] T048 **The operator's word**: the reference configuration takes the release (`just take <version>` there), and `config-drift` exits 0 (FR-012). Record the take, what it refreshed (the docker modules' stamps at most, research R9), and the drift check
- [ ] T049 Walk quickstart step 7 for the AWS and Google Cloud families, each in a throwaway clone with every `cs-image-system-*` package its lock holds upgraded (FR-012, SC-005). Each `just test` passes, with the kit 0.2.11, the contract 0.5.8 and the release listed. Nothing of theirs changes. Record each line
- [ ] T050 **The operator's word**: the AWS family's `tests/pipeline/test_neutral_tofu_root_aws.py` (line 26) still forbids `cs_image_system.docker_runtime` and `cs_image_system.tf_docker_plugin`, names that no longer exist (plan, "Outside this repository"). Either it is corrected to `cs_image_system.docker` on a branch of that repository, under that repository's own rules, or this record says it waits, in the operator's words
- [ ] T051 The definition of done (constitution 1.4.1), its six conditions read word for word:
  1. every task checked and recorded;
  2. the converge condition met (T041);
  3. the quickstart walked (T040, T049);
  4. squash-merged (T045);
  5. released and taken (T047, T048);
  6. then `spec.md`'s status line and row 018 of `specs/README.md` say **complete**, with the date.

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2**. In Phase 2, T003 to T005 are written
  first and seen to fail. T006 comes before T007 and T008. T009 and T010
  need T007. T011 closes the phase.
- **US1** (Phase 3) needs Phase 2:
  - T012 and T013 come first;
  - T014 to T019 run in order, because each cuts members out of the
    file T014 moved;
  - T020 and T021 follow T019;
  - T022 and T023 follow T021, side by side;
  - T024 closes the story.
- **US2** (Phase 4) needs US1's T021, for the namespaces. T025 may be
  written before T021, to see its former-word cases fail.
- **US3** (Phase 5) needs Phase 2. Only T033's module paths wait for US1.
- **Phase 6**:
  - T035 to T037 can start once US1 is done;
  - T038 follows them; T039 and T040 follow every story;
  - T041 follows T040;
  - then T042 to T051 in order, each the operator's word where it says so.

## Parallel Opportunities

- T003, T004 and T005 (three packages' tests).
- T012 and T013; then T022 and T023.
- T025 beside US1's implementation.
- T029 and T030; US3 as a whole beside US1, once Phase 2 is done.
- T035, T036 and T037 (different documents).

## Implementation Strategy

- **MVP**: Phases 1 to 3. The kind and its forwarding; the docker
  plugin in four parts, with no image work in its runtime. US2's
  checkpoint (T028) should follow at once: a refactor that moves the
  emission is not one.
- Then US2's words, and US3's double and two-provider refusal. Then the
  documents, the proof, convergence, the merge, the release, its take,
  and the families.
