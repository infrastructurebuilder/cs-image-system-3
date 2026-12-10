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
| T001 | 2026-12-09. The main checkout: clean, on `develop` at `5ebbe9b4`. The workspace file backed up to the scratchpad's `ws/`. In the worktree, `git fetch origin`; `git diff --stat HEAD origin/develop -- packages src tests` is empty. `just init` ran clean. The start commit is `0f7054db`, the same as `origin/feature/018-docker-plugin-by-concern` |
| T002 | 2026-12-09, `just test` at `0f7054db`, exit 0. Lint clean; type check 0 errors, 0 warnings; pytest 2830 passed in 481.38s. The isolated runs: core 526 passed; the kit alone 2; the terraform roots, high end, 8; the collectors, high end, 42; the roots, low end, 8; docker, high end, 75; docker, high end, copied outside the workspace, 75; docker, low end, 42; none skipped. The budget: 49,606 source lines, 2,349 in the docker plugin, 53,191 test lines, the plan's "Today" figures, so the plan is unchanged |
| T003 | 2026-12-09. The three cases added; `test_every_module_imports_and_declares_protocols` reads the new module through the classifier loop. First run: 4 failed, 2 passed (the three new cases and the module test: no `image_provider` module yet) |
| T004 | 2026-12-09. `packages/base/tests/test_image_provider_forwarding.py`, cases (a) to (h). First run: an error at collection, `No module named 'cs_image_system.base.basic.builder_base_image_provider'` |
| T005 | 2026-12-09. Cases (a), (b), (c) and (e) in `test_unusable_plugins.py`; (d) in `test_vendor_image_keys.py`. First run: 4 failed, 25 passed in the first file; the second an error at collection (`image_class_for` did not exist) |
| T006 | 2026-12-09. `VCT.IMAGE_PROVIDER`, `contract/image_provider.py`, `protocol_for`; the contract 0.5.8 and the root's pin `==0.5.8`. **Deviation from D9, kept to the repository's rule:** the kit and the engine still pin the contract `>=0.5,<0.6`, not `>=0.5.8,<0.6`. `tests/test_contract_version.py` and `tests/test_package_metadata.py` hold every dependent to the contract's compatible series, and `raised_inside_its_series` excludes the contract by name; the first pytest of T011 failed three of their cases on `>=0.5.8`. Every install of this release takes the contract from the root's exact pin, and the isolated runs install it from this repository's build. `tests/test_contract.py`'s module table gains `image_provider` (it may import `core`, `image`, `runtime`), and `testing` may import it. `just init` clean; T003 6 passed |
| T007 | 2026-12-09. `builder_base_image_provider.py`: `ImageProviderBase`, the defaults cut from the runtime base. **Two deviations, both to keep the module free of a cycle:** `image_class_for` is defined in `base/image_sources.py` (its readers are there and in the engine) and re-exported from the provider module, which the surface records; and "no body copied" is met by a shared function, `image_source_entries_of(cls)`, which both bases' `image_source_entries` answer with. The provider keeps its runtime as `_bound_runtime`: `_runtime`, its first name, is a name the docker plugin uses for its own, and the surface check refused that (T011) |
| T008 | 2026-12-09. `image_provider()` and the 17 forwarders plus `prepare_provider_specific_image`; `image_source_package`, `image_source_entries` and `vendor_image_keys` stay on the runtime base, the last two as explicit class methods (pyright reads a borrowed one as the protocol's abstract member). `just sdk-bump kit last`: the kit 0.2.10 -> 0.2.11 with its exact pins. `just surface-record`: `surface-baseline.txt` +28 -0. `test_provider_specific_image.py`'s stand-in runtime gains `image_provider()`, the way a runtime of the kit now answers. T004 passes |
| T009 | 2026-12-09. The runtime group takes `IMAGE_PROVIDER`; the blocks are read through `image_class_for`; served types count as a candidate's own when its distribution registers them or nothing does; a provider for another distribution's runtime type is skipped alone, `REFUSED`, before the collision checks. T005 (a) to (c) and (e) pass |
| T010 | 2026-12-09. The catalog answers each runtime type through `image_class_for` with the registry's provider; `vendor_image_keys(classes, reg)` in `config-drift` and `runtime-unchanged`. T004 (h) and T005 (d) pass |
| T011 | 2026-12-09. `just test-one packages/contract/tests packages/base/tests packages/engine/tests -q`: 379 passed. `just typecheck` 0 errors, 0 warnings; `just lint` clean. The first `just pytest`: 6 failed, 2857 passed. Three were the contract floors (T006), one the contract's module table (T006), two the surface check's `_runtime` (T007). After those fixes, `just pytest`: 2863 passed in 433.13s |
| T012 | 2026-12-09. Nine cases: each initializer's namespace and keys, each record building its own models, no key declared by two parts. They read the classes each record declares, not a `Registry`: `cs_image_system.base.registry` is not on the kit's surface, which the docker plugin's tests may import alone. The expected runtime key is `runtime_builder` (the docker runtime's classifier). First run: an error at collection, `No module named 'cs_image_system.docker'`. The installed-modules case is held by the existing `tests/test_module_sources.py::test_every_plugin_ships_its_modules_under_its_namespace` (it needs the engine, so it stays there; namespace `docker`, unchanged) |
| T013 | 2026-12-09. The image cases ask `DockerImageProvider`; `test_the_image_provider_answers_the_image_hooks_that_need_no_daemon` is new. The inventory case compares as sets and mappings. The provider case binds the runtime's model to a stand-in run whose `get_model` gives `DockerImageProvider` for `(image_provider, docker)` (the `Registry` is off the surface); with none, `query_images` raises the kit's `NotImplementedError` naming `DockerContainerBuilder`. First run: the same collection error as T012 |
| T014 | 2026-12-09. Laid out with `git mv`. The four terraform files of each module and `image-sources.yml` are 100% renames; `bootstrap.py`, `local_target.py` and the `__init__.py` files too. `runtime/daemon.py` and `plugin.py` show as new files, since most of their lines moved elsewhere. The stale `__pycache__` folders of the old packages were moved to the scratchpad's `018-old-pycache/`, not deleted |
| T015-T020 | 2026-12-09. As the tasks state, with these **deviations**: `names.py` also holds `owners_listed` (the daemon's listing of names and owners, shared by the containers' and the volumes' lists) and `DockerDaemonModel`; `DockerDaemonCall` also declares `get_name`, `_get_context`, `docker_binary` and `docker_session`. `docker_session(*args, script, timeout)` is new on the daemon, so that only `runtime/daemon.py` runs `subprocess` (the container answers' `run_session_command` asks it). The parts' lists are `images_of`, `containers_of` and `volumes_of`; the runtime's `inventory()` joins them |
| T021 | 2026-12-09. The entry points, modules and bootstrap of contracts/docker-registrations.md; the kit `>=0.2.11,<0.3`. **Deviation from D9, as T006:** the contract stays `>=0.5,<0.6`, the repository's rule. The description, the SDK-range comment, the entry points' comments and the `Justfile`'s comment rewritten. `just init` clean. `cs-image-system modules`: `docker_container` and `docker_volume`, both from `docker 0.1.21.dev1`, as before |
| T022-T023 | 2026-12-09. Imports rewritten by a script over 38 files, then these by hand: `test_preflight_renew_line.py` (`DockerDaemon.session_status`); `test_docs_image_sources.py` and `test_image_sources.py` read the class-level answers from `DockerImageProvider` or through `image_class_for` (two catalog cases map their classes with `image_class_for`, as the catalog does); `test_import_closure.py` `CROSS_PLUGIN_MAX` is empty; `test_neutral_tofu_root.py` forbids `cs_image_system.docker` and reads both roots' records; `test_registration_namespaces.py` moves its cases to `docker-instances`; `test_container_runtime.py` asks both roots' initializers. `test_module_sources.py`'s count of shipped modules is replaced by the set of shipped module folders equalling the expected ones (Constitution VIII) |
| T024 | 2026-12-09. The listed tests and `tests/test_module_sources.py`: 194 passed in 57.23s. `just typecheck` 0 errors, 0 warnings; `just lint` clean. Quickstart step 1: four namespaces, `docker-runtime` (`runtime_builder docker`, its model as `container_builder_model` and `runtime_builder_model`, `version_checker docker`), `docker-images` (`image_provider docker`), `docker-instances` (`tofu-docker` and its model, `version_checker tofu`), `docker-storage` (`tf-docker-volume` and its model); `unusable: []`. Step 2: `19 image members; the runtime's own: none`. Step 3: `the parts import nothing of each other but names`. The budget so far: 50,262 source lines, 2,576 in the docker plugin, 53,739 test lines |
| T025 | 2026-12-09. `tests/test_unknown_prefix.py`: `unheld-instance-prefix` writes `tf-docker-instance/tofu-docker` and expects `docker-instances/tofu-docker`; new cases `former-instance-prefix` (`tf-docker/tofu-docker` names `docker-instances/tofu-docker` and `tofu-docker`) and `former-storage-prefix` (a `STORAGE` place on `storage-builders.yml`: `tf-docker/tf-docker-volume` names `docker-storage/tf-docker-volume` and `tf-docker-volume`), each through both existing tests; new `test_an_installed_qualified_form_validates` (`docker-instances/tofu-docker`, `docker-storage/tf-docker-volume`, `docker-runtime/docker`, exit 0). `_write` keeps the indentation of the line it replaces (the runtime file indents by 6). Asserted by the names the line carries and the exit code. The docstring's former examples rewritten (Principle X). **Deviation:** written after T021, so its cases were never seen failing; first run 18 passed. Done in an isolated lane of the ultracode workflow of 2026-12-09, reviewed by an independent reader (two minor findings: the docstring's history clause, dropped; this deviation, recorded) |
| T026 | 2026-12-09. `src/cs_image_system/extras.py`: `"docker"` names the four namespaces; `WORDS` unchanged. Before the edit, `just test-one tests/test_extras.py tests/test_starters_by_declaration.py tests/test_runtime_facts.py -q`: 3 failed, 20 passed (the static table, the extras' namespaces, and no starter rendered without the docker extra). After it, the 18 files that read the extras (directly or through `starter_support`): 400 passed, nothing skipped |
| T027 | 2026-12-09. The fixture comment says "the docker roots"; nothing else in the fixture changed |
| T028 | 2026-12-09. `just test-one tests/test_golden.py packages/docker-plugin/tests/pipeline/test_golden.py tests/test_unknown_prefix.py -q`: 22 passed. `git diff --stat develop -- tests/fixtures/golden packages/docker-plugin/tests/golden packages/system/tests/golden` is empty. Quickstart step 4: 4 passed and an empty line. Step 5: the two former words each refused in the line expected (`write 'docker-instances/tofu-docker' or 'tofu-docker'`; `write 'docker-storage/tf-docker-volume' or 'tf-docker-volume'`), `Validation failed with 1 error(s).`, `exit 1`; `qualified runtime: exit 0` |
| T029 | 2026-12-09. In `test_unusable_plugins.py`: (a) two providers for `x`, over six discovery orders (entry-point names before, after and on either side of the runtime's, each swapped), both `COLLIDES` with `'x'`, one line naming both, the runtime's plugin skipped in a line of its own naming both, the bystander loads; (b) one class from two plugins, no collision; (c) a provider for a type nothing registers loads and no runtime is given it, and two of different classes for that type are both skipped; (d) through `unknown_type_lines`, one line naming the runtime's plugin and both providers. Asserted by names. First run (with T030): 9 failed, 32 passed. Beyond the list: a plugin registering two providers for one type by itself (see T032) |
| T030 | 2026-12-09. `packages/system/tests/test_the_doubles_image_work.py`, in a stubbed run over the core fixture: (a) on `here`, `image_provider()` is a `DoubleImageProvider` bound to the runtime, the same answers asked of either, and with the provider's members patched the runtime gives the provider's marks; (b) `default_bake_user` is the runtime's; (c) `aloft` has the kit's `ImageProviderBase` and answers its image work itself. First run: (a) failed (`no attribute 'DoubleImageProvider'`), (b) and (c) passed |
| T031 | 2026-12-09. `double.py`: `DoubleImageProvider(ImageProviderBase)` holds the seven members the task lists, cut from the runtime; `default_bake_user` stays; `DoubleMetadata` registers the provider in its one record; `cloud_double.py` unchanged. T030 passes. **Deviation, a file the task does not name:** `packages/system/tests/test_qualified_runtime_words.py` subclasses the double's runtime for type `rt`; both its records now register one shared `WordImages(DoubleImageProvider)`, since a run finds a provider by the bare runtime word |
| T032 | 2026-12-09. `loader.py`: `_disputed_providers`, `_two_providers_for_one_runtime` (a collision pair, claim `the image provider for runtime 'x'`) and `skip_the_runtimes_of_disputed_providers` (each runtime candidate of that type `REFUSED`, its cause naming the providers), run after T009's refusal of another distribution's provider. **Two deviations:** `commands/load_failures.py`'s `unknown_type_lines` no longer counts an unusable plugin's `image_provider:` words as owners of a configuration word, or the load gave three lines, not one; and a single plugin registering two different providers for one type by itself is refused, or the runtime's cause would name a provider not skipped. T029 passes. Reviewed by me on 2026-12-09 (the independent reviewers' reads were refused): no order dependence found in the outcome; the tests assert names |
| T033 | 2026-12-09. `docs/WRITING_A_PROVIDER.md`: the module paths are the parts'; the docker parts and their namespaces; a section `Giving a runtime's image work to an image provider` (the kind and `ImageProviderBase`, its own record in the runtime group, the order, the class-level answers through `image_class_for`, what discovery refuses), linking the contract's and the kit's READMEs and listing no member. The independent review found two minor points, fixed: "every image question is still asked of the runtime" now speaks of questions asked of a runtime, and two hand counts ("Two image answers", "the two commands") are gone |
| T034 | 2026-12-09, with every lane applied: `just test-one packages/engine/tests packages/system/tests -q` 279 passed; `just test-core` 572 passed, 0 skipped; `just typecheck` 0 errors; `just lint` clean; the documentation tests 123 passed |
| T035 | 2026-12-09. `packages/docker-plugin/README.md` rewritten for the four parts (a parts table with namespace and entry point; `names`, `plugin.py`, `testing.py`; the import rule as quickstart step 3's; the words a configuration writes and the former ones refused, with the line; a section per part; the forwarding; the inventory joined from the parts' lists; the ranges by what each floor carries, numbers left to `pyproject.toml`). **Deviation:** statements outside the listed lines that were false of the code are corrected (the neutral-root test syncs the docker plugin alone; hashicorp-utils' role; the settle step's packages), and the wording rules applied in kept paragraphs. Reviewed by me (the reviewers' reads were refused): "Two answers are asked of a class" made count-free, and a sentence added on the refusal of two providers for one runtime type (T032), linking the guide |
| T036 | 2026-12-09. The contract README: the module and protocol tables gain the kind with no count of its members, the version table gains 0.5.8 (0.5.7 was never published: no tag contains `e9b7ff69`); the kit README: the bases table gains `image_provider()` and `ImageProviderBase`, a paragraph on `image_class_for`, the floating tag set by the docker image provider; hashicorp-utils: the importer is the images part. **Deviation (Principle X):** the group rules, the VCT table, the image-sources paragraph and the Tests sections, made false or incomplete by the change, corrected in the same files. Reviewed by me. **Deviation from D9, the operator's word of 2026-12-09 ("move the terraform line"):** that README is hashicorp-utils' long description, so its wheel changed and T039's first `just test` stopped at the Terraform libraries' isolated run (`0.2.7 on the index is not this tree's build`); `just sdk-bump terraform last` moved the Terraform line 0.2.7 -> 0.2.8, with its exact pins |
| T037 | 2026-12-09. `docs/PLUGINS.md` (the docker row, the namespaces, a provider in the `runtime` group), `docs/DESCRIPTION.md`, `docs/CONFIGURATION.md` (the three links resolve), `docs/OPERATIONS.md`, `README.md`, `docs/DESIGN.md` (§1's row records image work as a kind of its own, and that the AWS and Google Cloud runtimes still answer their own; §3P's modules gain `image_provider`). The plan's "Not changed" statements untouched. PLUGINS.md names `tf-docker` on purpose, as the refused former namespace. Reviewed by me |
| T038 | 2026-12-09. The search finds, outside `specs/`: T025's former-word cases and the prefix test's docstring that names them; `docs/PLUGINS.md` (150-151) and `packages/docker-plugin/README.md` (62-69, 1068-1071), which name `tf-docker` on purpose as the refused former namespace, as T035 and T037 ask; and test function names that speak of "the docker runtime" (`test_the_docker_runtime_...`, `_docker_runtimes_with_aliases`), which the pattern matches but which name no former module. The one stale name, the alias `docker_runtime_builders` in `tests/test_justfile_contract.py:223`, is now `docker_daemon` (33 passed). The documentation tests: 167 passed with the prefix and neutral-root tests |
| T039 | 2026-12-09. The first `just test` stopped at the Terraform libraries' isolated run (see T036); after the Terraform line moved, `just test` exit 0: lint clean; type check 0 errors, 0 warnings; pytest 2895 passed in 348.39s, none skipped; the isolated runs: core 572 passed; the kit alone 2; the terraform roots, high end, 8; the collectors, high end, 42; the roots, low end, 8; docker, high end, 87; docker, high end, copied outside the workspace, 87; docker, low end, 54, installing `cs-image-system-base`, `cs-image-system-contract` and the docker plugin from this repository's build (research R12); none skipped. `just full-test` (the main checkout's `.envrc`, `AWS_PROFILE=noaa`, `CSIS_CONFIG_ROOT` the sibling reference): `full-test: passed (12 legs ran)`. The budget and the dependencies are in the plan's "Actual" column: 50,350 source lines (+744), 2,576 in the docker plugin (+227), 53,968 test lines (+777), 2,895 tests (+65), all past their ranges, as the operator accepted; `ImageProviderProtocol` 20 members |
| T040 | 2026-12-09, on the final code. Step 1: four namespaces, `docker-runtime` (`runtime_builder docker`, its model as `container_builder_model` and `runtime_builder_model`, `version_checker docker`), `docker-images` (`image_provider docker`), `docker-instances` (`tofu-docker` and its model, `version_checker tofu`), `docker-storage` (`tf-docker-volume` and its model); `unusable: []`. Step 2: `19 image members; the runtime's own: none`. Step 3, the one record of the parts' import rule: `the parts import nothing of each other but names`. Step 4: 4 passed; the goldens' diff against `develop` an empty line. Step 5: ` - instance type 'tf-docker/tofu-docker' is refused: no installed plugin has the namespace 'tf-docker'; write 'docker-instances/tofu-docker' or 'tofu-docker'`, `Validation failed with 1 error(s).`, `exit 1`; the same for `tf-docker/tf-docker-volume`, naming `docker-storage/tf-docker-volume`; `qualified runtime: exit 0`. Step 6: T039's `just test`, `test-docker-alone` among its isolated runs |
| T041 | 2026-12-09, `/speckit-converge 018` read by me, on the operator's word ("converge it yourself"; the independent reviewers' reads had been refused that day). Checked: FR-001 to FR-013, SC-001 to SC-005, the user stories' scenarios, D1 to D10, the constitution's principles. One finding, appended as T052 (partial, Constitution X): the spec's FR-010 note and the plan's summary and D9 still said the Terraform line does not move. Not appended: FR-012 and SC-005 wait on the release (T047 to T049); the deviations already recorded (T006, T007, T015-T020, T031, T032, T035 to T037) are justified in their records; `src/cs_image_system/extras.py`'s comment that a namespace is derived from the distribution's name was untrue of the docker extra before this change and is not a statement it made false |
| T052 | 2026-12-09. The dated notes added to the spec's FR-010 and to the plan's summary and D9. T047's record is to name hashicorp-utils and tofu-roots 0.2.8 on TestPyPI |
| T047 | 2026-12-10, on the operator's word ("release 018"). `just release patch --full`: `just full-test` passed, 12 legs; release 0.1.22.dev1 committed (`d3e539f1`), tagged `v0.1.22.dev1` and pushed; `develop` fast-forwarded and back on its ranges (`98e69ecb`). `GH_PAGER=cat just release-watch 0.1.22.dev1`: the five runs the release started passed (the tag's CI 48536193296 and Publish 48536193272, `main`'s CI 48536192954, `develop`'s CI 48536204829 and CI from scratch 48536204695), and TestPyPI installs `cs-image-system[all]==0.1.22.dev1`. Its sixth verdict, the reference's `Take 0.1.22.dev1`, is T048's and not yet run, so the command exited 1. TestPyPI holds the contract 0.5.8, the kit 0.2.11, `cs-image-system-hashicorp-utils` 0.2.8 and `cs-image-system-tofu-roots` 0.2.8 (T052), and the docker plugin 0.1.22.dev1 (each version's JSON page answered 200). The contract 0.5.7 was never published |
| T048 | 2026-12-10, on the operator's word ("take 0.1.22.dev1 on the reference"). The reference's checkout moved from `feature/001-reset` to `develop` (clean; `origin/main` inside `develop`), as for the two takes before. `just take 0.1.22.dev1`: `Take 0.1.22.dev1` (`360e75b`) changed `.csis-version` alone, so the release refreshed nothing in the tree (no docker module's stamp moved; research R9 allowed at most those); its record `2dccf48` (a dry run, `run --all --commit`); `develop` pushed, `main` not. `config-drift` exit 0 ("the committed emission is current with the configuration", 3m57s). `just release-watch 0.1.22.dev1` again: exit 0, all six verdicts good, the reference's `develop` CI 48542954244 among them. The release's modification-test evidence (`8c609c4`) stands on the reference's `feature/001-reset`, unpushed, as 0.1.21.dev1's did |
| T050 | 2026-12-10, on the operator's words ("fix the AWS guard", then "merge the AWS guard"). In the AWS family's repository, on `feature/018-docker-guard` from its `develop` (`f75de71`): `tests/pipeline/test_neutral_tofu_root_aws.py`'s forbidden set is now `{"cs_image_system.docker"}` (its prefix check covers the four parts), the two names that no longer exist are gone, and the docstring says the set follows this specification. Its `just test` passed (263); committed `6bb302c`, pushed, the branch's CI 48545072296 passed (`verify`; `live` is skipped off `main`, as always); squash-merged with git-flow-next into its `develop` as `9338200`, the branch kept and pushed, `git diff develop feature/018-docker-guard` empty; the AWS family's `develop` CI on `9338200` (48545452781) passed |
| T049 | 2026-12-10, quickstart step 7 in throwaway clones of each family's local `develop`, every `cs-image-system-*` package of its lock upgraded (each installed the kit 0.2.11, the contract 0.5.8 and `cs-image-system-system` 0.1.22.dev1). The Google Cloud family (`902237f`): `just test` exit 0, 221 passed. The AWS family (`f75de71`, before T050's merge): `just test` exit 1, 262 passed and 1 failed: `tests/pipeline/test_output_image_name_aws.py::test_the_runtime_rules_themselves` calls the runtime's image-name answers unbound, with `None` for `self` (`AwsCloudBuilder.image_name_as_made(None, ...)`, `RuntimeBuilderBase.image_name_problem(None, ...)`, `RuntimeBuilderBase.image_name_as_made(None, ...)`), and the kit 0.2.11's `RuntimeBuilderBase` now forwards those to `self.image_provider()` (`builder_base_runtime.py`, lines 379 and 382), so the call raises `AttributeError`. The defaults themselves moved to `ImageProviderBase` (`builder_base_image_provider.py`, lines 131 and 138). A configuration's load is not affected: `validate` asks a runtime instance (`validate.py`, lines 770 and 772), and the file's other cases, which go through it, pass. SC-005 (the families pass with no change of their own) is not met; the task stays open on the operator's decision. The operator's decision, 2026-12-10: "fix the AWS test". On the AWS family's `feature/018-image-name-defaults` from its `develop` (`9338200`), the case asks the defaults of `_image_name_defaults()` (the kit's `ImageProviderBase` from 0.2.11 on, `RuntimeBuilderBase` before), and AWS's own `image_name_as_made` if it ever has one; what it asserts is unchanged, and the module docstring says why. Its `just test` passed at both ends of the family's kit range: 263 on its own lock (the kit 0.2.7), and 263 in the throwaway clone at `9338200` with every `cs-image-system-*` package upgraded (the kit 0.2.11, the contract 0.5.8, the system 0.1.22.dev1). On the operator's word ("merge the AWS test fix"): committed `8f4b852`, pushed, the branch's CI 48547739959 passed (`verify`; `live` skipped off `main`); squash-merged with git-flow-next into the AWS family's `develop` as `3638072`, the branch kept and pushed, `git diff develop feature/018-image-name-defaults` empty; `develop`'s CI 48548099745 passed. The spec's FR-012 and SC-005 carry a dated note |
| T051 | 2026-12-10, the definition of done (constitution 1.4.1) read word for word, on the operator's word ("show the definition of done for 018"). (1) Every task checked and recorded: 52 tasks, T001 to T050 and T052 checked before this one, each with its row here (a script over this file: no task without a record). (2) The converge condition: the one run (T041, after the last implementation, T040) appended T052, done; nothing of this repository was implemented after it (T052 is dated notes; T049's and T050's changes are the AWS family's). (3) The acceptance: the quickstart's steps 1 to 6 walked on the final code (T040), step 7 after the release (T047 to T049), each result recorded; CI and CI from scratch on the merge passed (T046). (4) Squash-merged into `develop` as `38ef1755`, `feature/018-docker-plugin-by-concern` kept on origin (T045). (5) The plan names a release (D9): 0.1.22.dev1 published, every run it started passed and the reference took it with `config-drift` exit 0 (`release-watch` exit 0, six verdicts good; T047, T048). (6) This status: `spec.md`'s status line and row 018 of `specs/README.md` say complete, 2026-12-10 |
| T053 | 2026-12-10, from the second converge run (an independent read-only reader, on the operator's `/speckit-converge 018`; `tasks.md`'s checksum before it `175cc0fc…`). Its one finding, F1 (contradicts, MEDIUM, Constitution VI as applied to D7), verified by me: `loader.py` lines 555-557 refuse a provider whenever another distribution registers its runtime word, even when its own distribution does too, so a second distribution registering a `docker` runtime would leave the docker runtime on the kit's defaults, and the docker README said the runtime keeps this provider's answers. The operator: "accept F1". Done: the README's sentence (the provider section) names the case it does not cover, and D7 in `plan.md` carries a dated note with the fix it waits for; REMINDERS.md holds the fix under "Before the next image provider", on the operator's word. No code changed; the docs tests passed |
| T054 | 2026-12-10, from the third converge run (an independent read-only reader, on the operator's "converge 018 again"), on the operator's "implement T054". Its one finding (partial, LOW, wording only), verified by me: `SOURCE_IMAGE_KEY`'s comment in `packages/docker-plugin/src/cs_image_system/docker/images/packer_source.py` said the runtime declares the key; before 38ef1755 the old runtime class did (`vendor_image_keys` returned `(SOURCE_IMAGE_KEY,)`), since then `DockerImageProvider.vendor_image_keys` does and the runtime class answers the kit's default, `None`. The comment now says "which the image provider declares to the core". A wrap-aware sweep of the packages, the docs and every markdown file found no other statement that the runtime declares the key. `just test` passed: lint, 0 type errors, 2,895 passed, every isolated run passed. 54 of 54 tasks |
| T055 | 2026-12-10, from the fourth converge run (an independent read-only reader, on the operator's "converge 018 again"), on the operator's "implement T055 and T056 with the kit bump". Verified by me: the module docstring of `packages/base/src/cs_image_system/base/image_sources.py` (byte-identical at `38ef1755^`, when the old docker runtime class set `image_source_package`) and `packaged_entries_of`'s said each runtime builder class answers `image_source_entries()`; since 018 docker's part comes from `DockerImageProvider` (`cs_image_system.docker.images`), picked by `image_class_for`. Both now name the class that answers for a runtime type, the runtime builder class or its image provider's. A wrap-aware sweep found one sibling in a file 38ef1755 changed, `tests/test_image_sources.py`'s module docstring, corrected the same way. `just sdk-bump kit last` (with the edits set aside in a tagged stash, since the bump refuses a dirty tree, and applied back): the kit 0.2.11 -> 0.2.12 with its exact pins and the lock; the docker plugin's range floor `>=0.2.11` stays. `just test` passed after both (lint, 0 type errors, 2,895 passed, every isolated run passed, the docker high end on the kit 0.2.12 and its low end on the published 0.2.11), and `just lint` with `tests/test_image_sources.py` again after the last edit |
| T056 | 2026-12-10, from the same run, on the same words. Verified by me: `discover()`'s docstring in `packages/engine/src/cs_image_system/engine/loader.py` and the collision list of `docs/WRITING_A_PROVIDER.md` named a block for a runtime type another plugin registers as a collision, with no exception, while `_a_block_for_anothers_runtime` exempts a block for a type the plugin's image provider serves when the same distribution registers that type or none does (docker's own case). Both now state the exception; the kit's README already did. `just test` passed after both (lint, 0 type errors, 2,895 passed, every isolated run passed, the docker high end on the kit 0.2.12 and its low end on the published 0.2.11), and `just lint` with `tests/test_image_sources.py` again after the last edit. 56 of 56 tasks |
| T057 | 2026-12-10, from the fifth converge run (an independent read-only reader, on the operator's "converge 018 again"; it also found T055 and T056's corrections accurate), on the operator's "implement T057 and T058 with the contract bump". Verified by me: `merge_entries`'s docstring in `packages/base/src/cs_image_system/base/image_sources.py` said discovery skips both plugins when one ships a block for a runtime type the other registers, with no exception; it now states the exception as T056 did. The kit stays at 0.2.12 (unpublished). `just test` passed after both (lint, 0 type errors, 2,895 passed, every isolated run passed). A wrap-aware sweep found no other statement of either kind |
| T058 | 2026-12-10, from the same run, on the same words. Verified by me: the comment on `PACKAGED_CATALOG_FILE` in `packages/contract/src/cs_image_system/contract/image_sources.py` said a runtime builder class names `image_source_package` (true before 38ef1755; since then `DockerImageProvider` names it); it now says a runtime builder class, or the image provider class that answers its image work. The contract 0.5.8 -> 0.5.9 by hand (its `pyproject.toml` and the root's exact pin; the dependents' ranges `>=0.5,<0.6` stay), its README's versions table gains the `0.5.9` row, and `just init` brought the lock along. `just test` passed after both (lint, 0 type errors, 2,895 passed, every isolated run passed). A wrap-aware sweep found no other statement of either kind. 58 of 58 tasks |
| T059 | 2026-12-10, from the sixth converge run (an independent read-only reader, on the operator's "converge 018 again"; it found the code, T057-T058's corrections and the contract's 0.5.9 bump accurate and complete), on the operator's "implement T059 and bring 018's records to develop". Verified by me: no dependent declares a contract floor `>=0.5.8`; every one declares `cs-image-system-contract>=0.5,<0.6`. The T058 record now says "the dependents' ranges `>=0.5,<0.6` stay". Records only: the docs tests passed. 59 of 59 tasks |
| T060 | 2026-12-10, from the seventh converge run (an independent read-only reader, on the operator's "converge 018 again"), on the operator's "implement T060 to T062 and bring 018's records to develop". Verified by me: the comment on `image_source_package` in `packages/base/src/cs_image_system/base/basic/builder_base_runtime.py` called it the package that ships the runtime's part, None for a runtime that ships none; docker's runtime leaves it None while `DockerImageProvider` names `cs_image_system.docker.images`. The comment now says the runtime class names the package when it answers for itself, and that a runtime whose image provider answers its image work leaves it None while the provider's class names it (`image_class_for`); the `image_source_entries` docstring below it says the same. The kit stays at the unpublished 0.2.12. `just test` passed after all three (lint, 0 type errors, 2,895 passed, every isolated run passed) |
| T061 | 2026-12-10, from the eighth converge run (an independent read-only reader, with T060 open), on the operator's "implement T060 to T062 and bring 018's records to develop". Verified by me: the test's body reads `DockerImageProvider.vendor_image_keys()` (before 018, `DockerContainerBuilder`'s). Renamed `test_the_image_provider_declares_the_key_its_base_source_names_the_vendors_image_by` in `packages/docker-plugin/tests/unit/test_docker_runtime.py`; nothing else named it. A test file only: no version moves. `just test` passed after all three (lint, 0 type errors, 2,895 passed, every isolated run passed) |
| T062 | 2026-12-10, from the same run, on the operator's "implement T060 to T062 and bring 018's records to develop". Verified by me: `image_name_problem` and `vendor_image_keys` on `ImageProviderBase` answer None, as they did on `RuntimeBuilderBase` before 018. A dated note added to the `ImageProviderBase` bullet of `specs/018-docker-plugin-by-concern/contracts/image-provider.md` says so. Records only. 62 of 62 tasks |
| T042 | 2026-12-09. `spec.md`'s status line and row 018 of `specs/README.md` (State `in progress (43 of 52 tasks)`, Tasks 52, Converged ❌ since the run appended T052, Last converge check 2026-12-09) with its history entry |
| T043 | 2026-12-09, the operator: "commit and push 018". `b56cb72f` "Split the docker plugin by concern; give image work a kind", 136 files, pushed to `origin/feature/018-docker-plugin-by-concern`; the commit's hooks clean (public-safe: 133 files) |
| T044 | 2026-12-10 (UTC), CI run 48460512223 on `b56cb72f`: success; verify, core-alone, terraform-alone, docker-alone, quickstart and live each success. verify's log: 2895 passed, and every isolated run passed with 0 skipped (core 572, the kit alone 2, the terraform roots 8 and 8, the collectors 42, docker high end 87 and 87, docker low end 54) |
| T045 | 2026-12-09, the operator: "merge 018". The workspace file backed up; `develop` brought into the branch (`68972725`, no conflict; row 018 kept the branch's state); T043 and T044 recorded (`bad33148`) and pushed. Squash-merged by hand in the main checkout (`git merge --squash`, `just init` for the changed lock, then the commit): `38ef1755` "Spec 018: docker by concern, image work a kind of its own", the outcome, `---`, the plan verbatim and the trailer; its hooks clean. `git diff develop feature/018-docker-plugin-by-concern` empty; the workspace file unchanged (`cmp`). `develop` pushed; the feature branch kept and pushed |
| T046 | 2026-12-10 (UTC), on `38ef1755`. CI run 48461457409: success (verify 2895 passed, every isolated run passed; core-alone, terraform-alone, docker-alone, quickstart, live each success). CI from scratch run 48461457386: success (verify 2895 passed in 24:39, docker low end 54 passed; live success) |

---

## Phase 1: Setup

- [X] T001 Read the shared tree first: `git reflog -5 --date=iso` and `git status --short` in the main checkout. Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. In `.claude/worktrees/018`, `git fetch origin`. Record that `git diff --stat HEAD origin/develop -- packages src tests` is empty: `develop`'s commits past the branch (`2fff0412`, `5ebbe9b4`) are records only, so they are brought in at T045, not now. Then run `just init` and record the start commit
- [X] T002 Run `just test` to a log before any change. Record the pytest line (2,830 passed at `develop`'s `5ebbe9b4` code), the type check (0 errors) and each isolated run's line. Measure the budget with the Working rules' commands. If any figure differs from the "Today" column of `specs/018-docker-plugin-by-concern/plan.md` (49,606; 2,349; 53,191), write the start commit's figures there

---

## Phase 2: Foundational (the kind in the contract, the kit and discovery)

**Purpose**: the image-provider kind, its base, and the runtime base's
forwarding, so every story has something to register and to ask
(FR-007, FR-008, FR-010; [contracts/image-provider.md](contracts/image-provider.md)).
No caller changes, and every runtime answers as before.

**⚠️ CRITICAL**: no story starts until T011 passes.

### Tests first (the kind)

- [X] T003 [P] In `packages/contract/tests/test_contract_declares.py`, add these cases:
  - `protocol_for(VCT.IMAGE_PROVIDER)` is `ImageProviderProtocol`, and `VCT.IMAGE_PROVIDER == "image_provider"`;
  - the protocol's own members are `runtime` and the 19 image members in the contract's table (contracts/image-provider.md); `image_source_entries` and `vendor_image_keys` are class methods;
  - each image member's signature equals `RuntimeBuilderProtocol`'s, so a caller may ask either.

  Make sure `test_every_module_imports_and_declares_protocols` reads the new module `contract/image_provider.py`. Run the file and record the failures (the names do not exist yet)
- [X] T004 [P] Create `packages/base/tests/test_image_provider_forwarding.py`, with the SPDX header its neighbours carry. In it, a small runtime class on `ContainerBuilderBase` and a provider class on `ImageProviderBase` for its type, registered in a `Registry` as a run registers them, the runtime's model bound to it with `model.bind_run(reg)` (`packages/base/src/cs_image_system/base/models/builder_model.py:122`; research R5). The cases:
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
- [X] T005 [P] In the style of their neighbours (fake candidates, `caplog`), add these cases:
  - In `packages/engine/tests/test_unusable_plugins.py`:
    - **(a)** a candidate in the `runtime` group that registers only an image provider is usable;
    - **(b)** a provider candidate shipping an image-source block for the runtime type it serves is no collision with the candidate that registers that runtime, when both come from one distribution. A block for a type it neither registers nor serves, which another candidate registers, still skips both;
    - **(c)** a provider class without `retag_image` is refused at discovery. The line names the class, `ImageProviderProtocol` and `retag_image`;
    - **(e)** a provider candidate from one distribution, for a runtime type a candidate of another distribution registers, is skipped alone (plan D7, added 2026-12-09; Constitution VI). Its line names the runtime type and the other distribution. The runtime's candidate stays usable, and its image answers are the same as with the provider not installed. A block that provider ships for that type is refused with it. A provider for a runtime type nothing registers still loads.
  - In `packages/engine/tests/test_vendor_image_keys.py`:
    - **(d)** for a runtime type whose provider declares vendor keys and whose runtime declares none, the keys read are the provider's; a runtime that declares its own keeps them.

  Run them and record the failures

### Implementation (the kind)

- [X] T006 The contract (D3; contracts/image-provider.md, "The contract"):
  - in `packages/contract/src/cs_image_system/contract/constants.py`, add `VCT.IMAGE_PROVIDER = "image_provider"`. Add no model classification, and leave `PLUGIN_TYPES` as it is (research R3);
  - create `packages/contract/src/cs_image_system/contract/image_provider.py`, with the SPDX header its neighbours carry. In it, `ImageProviderProtocol` extends `PluginArtifactProtocol` and declares the 20 members of the contract's table: `runtime` (a property), and each image member with the signature copied from `RuntimeBuilderProtocol` in `contract/runtime.py` (the `PSISourceKind.IMAGE` default too). It is decorated as its neighbours' protocols are;
  - in `packages/contract/src/cs_image_system/contract/testing.py`, `protocol_for` maps `VCT.IMAGE_PROVIDER` to `image_provider.ImageProviderProtocol`.

  Then move the version and the floors:
  - `packages/contract/pyproject.toml` goes 0.5.7 -> 0.5.8, and the root `pyproject.toml` pin becomes `cs-image-system-contract==0.5.8`;
  - `packages/base/pyproject.toml` and `packages/engine/pyproject.toml` take `cs-image-system-contract>=0.5.8,<0.6` (D9).

  Run `just init`; the lock follows. T003 passes
- [X] T007 Create the kit's provider base, `packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py`, with the SPDX header (contracts/image-provider.md, "The kit"):
  - **`ImageProviderBase(runtime)`.** It keeps the runtime as `runtime`, and `csis_classifier()` is `VCT.IMAGE_PROVIDER`.
  - **The defaults move here**, cut from `builder_base_runtime.py`, never copied. Each keeps today's body: `query_provider_image`, `query_provider_image_by_id`, `query_images`, `dispose_image`, `retag_image`, `release_commands`, `image_name_problem`, `image_name_as_made`, `supported_query_keys`, `translate_image_query`, `packer_source_type`, `packer_source_blocks`, `packer_post_processor_blocks`, `build_id_from_artifact`, `provider_specific_image_class`, `prepare_provider_specific_image`, `create_provider_specific_image_resolved`, `create_provider_specific_image_deferred`, `image_source_package` with `image_source_entries`, and `vendor_image_keys`.
  - **Asking the runtime.** Inside the base, a default that needs another image answer asks `self.runtime` for it: `create_*` call `self.runtime.provider_specific_image_class()`, and register in the runtime's run under the runtime's name. Only `create_*` do this, so nothing loops (T004 g).
  - **Refusals** name `type(self.runtime)`, as today's name the runtime class.
  - **`image_class_for(runtime_cls, provider_cls, member)`**, a function of this module, each question settled by itself, as T004 (h) states.
  - **No import cycle.** The module types its runtime against the contract's `RuntimeBuilderProtocol`. It imports nothing of `builder_base_runtime`, not even for typing, and no import of our own modules is function-local. Then `tests/test_import_closure.py` keeps `SCC_TOP_MAX`, `SCC_ALL_MAX` and `LAZY_EDGES_CORE_MAX`
- [X] T008 The forwarding, in `packages/base/src/cs_image_system/base/basic/builder_base_runtime.py` (D4):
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
- [X] T009 Discovery, in `packages/engine/src/cs_image_system/engine/loader.py` (D2, D5, D7):
  - `GROUP_CLASSIFICATIONS["runtime"]` gains `VCT.IMAGE_PROVIDER`;
  - the image-source blocks a candidate ships (~330-349) are read through `image_class_for(..., "image_source_entries")` from its runtime classes and its providers' classes;
  - `_a_block_for_anothers_runtime` lets a candidate ship blocks for the runtime types its providers serve (each provider class's `csis_name()`), when the same distribution registers that type or nothing does;
  - a provider for a runtime type that a candidate of another distribution registers is skipped alone, as `REFUSED`, in one line naming the runtime type and that distribution (the candidates' third member is the distribution's name). This runs before the collision checks, so the runtime's candidate is never skipped for it.

  T005 (a) to (c) and (e) pass
- [X] T010 The readers of class-level answers (D5, research R7):
  - `packages/base/src/cs_image_system/base/image_sources.py` (`_runtime_entries` and the catalog's classes) reads each runtime type's entries from `image_class_for(runtime_cls, provider_cls, "image_source_entries")`, the provider class taken from the registry's `IMAGE_PROVIDER` registrations by runtime type;
  - `packages/engine/src/cs_image_system/engine/commands/emission.py` (`config-drift` at ~360, `runtime-unchanged` at ~474) passes `vendor_image_keys` the classes `image_class_for(runtime_cls, provider_cls, "vendor_image_keys")` gives.

  T004 (h) and T005 (d) pass
- [X] T011 Checkpoint:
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

- [X] T012 [P] [US1] Create `packages/docker-plugin/tests/unit/test_docker_registrations.py`, with the SPDX header. Each of the four initializers in `cs_image_system.docker.plugin` returns one record. Its namespace and registered `(classification, name)` keys are those of contracts/docker-registrations.md:
  - `docker-runtime`: the runtime `docker`, its model, `DockerCLIVersionChecker`;
  - `docker-images`: the image provider `docker`, alone;
  - `docker-instances`: `tofu-docker`, its model, `TofuVersionChecker`;
  - `docker-storage`: `tf-docker-volume` and its model.

  The installed modules (`installed_modules()`, research R9) list `docker_container` and `docker_volume` from this distribution. No case asserts an entry point's name: quickstart step 1 reads the installed entry points once (the analysis of 2026-12-09, I5). Run it and record that it fails (no such module)
- [X] T013 [P] [US1] In `packages/docker-plugin/tests/unit/test_docker_runtime.py` (its imports moved to `cs_image_system.docker.*`), the cases of image work ask `DockerImageProvider(runtime)` and expect today's answers: the queries, the listing, dispose, retag, release, the naming rules, the Packer source and post-processor blocks, the source type and the build id. A runtime made outside a run gets the kit's defaults (D4), so these unit tests ask the provider. Add these cases:
  - for one stubbed daemon, the inventory's answer equals the answer today's code gives (the same instances, images, disks and owners), joined from the three parts' lists (D6). No case asserts an order (Constitution IX);
  - a runtime bound to a registry that holds `DockerImageProvider` (as T004 binds one) gives the provider's answer when it is asked `query_images` (SC-001, by its answers). Which class defines what is quickstart step 2's to read, not a test's (Constitution IX).

  Run it and record that it fails

### Implementation (US1)

- [X] T014 [US1] Lay out `packages/docker-plugin/src/cs_image_system/docker/` with `git mv` (D1; data-model.md, "The parts"):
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
- [X] T015 [US1] The images part (FR-003, FR-004; research R1). Create `docker/images/provider.py` holding `DockerImageProvider(ImageProviderBase)`, whose `csis_name()` is `DOCKER_RUNTIME`.
  - **What moves.** Cut these out of `runtime/daemon.py`, never copied:
    - the image members: `provider_specific_image_class`, `prepare_provider_specific_image`, `supported_query_keys`, `translate_image_query` (the method and the module-level function), `vendor_image_keys`, `query_provider_image`, `query_provider_image_by_id`, `query_images`, `dispose_image`, `retag_image`, `release_commands`, `image_name_as_made`, `image_name_problem`, `packer_source_type`, `packer_source_blocks`, `packer_post_processor_blocks`, `build_id_from_artifact`;
    - their helpers: `_pull`, `_resolved`, `_inspect`, `_record`, `_our_images`, `_labels_with_movable`, `_display_name`, `_move_tags`.
  - **`image_source_package`** is `"cs_image_system.docker.images"`.
  - **The daemon** is reached only through `self.runtime`, typed as `names.DockerDaemonCall`.
  - **The images' list for the inventory.** A function in the part gives each labelled image with the configuration that owns it (D6).
  - **Imports.** The part imports nothing of the plugin but `names`.
- [X] T016 [US1] The instances part (FR-003, clarification Q1).
  - **The container answers.** Create `docker/instances/containers.py` holding `DockerContainerAnswers`, a mixin typed against `names.DockerDaemonCall`. Cut into it from `runtime/daemon.py`:
    - `launch_delivery`, `instance_tags`, `retag_instance`;
    - the boot image, identity and power-state questions, `start_instance`, `stop_instance`;
    - `run_session_command`, `ssh_proxy_command`, `verify_instance`, `_container`;
    - a bake's build container: `session_mechanism`, `default_bake_user`, `bake_ssh_username`, `bake_settle_commands`, `bake_ansible_vars` (reading `names.bake_container_name`).
  - **The containers' list for the inventory.** A function gives each container with its owning configuration (D6).
  - **The root.** `instances/root.py` and `instances/model.py` import their names from `names` and `instances.model`.
  - **Imports.** The part imports nothing of the plugin but `names`.
- [X] T017 [US1] The storage part.
  - `storage/root.py` and `storage/model.py` import their names from `names` and `storage.model`.
  - A function gives the volumes' list for the inventory, each volume with its owning configuration (D6).
  - The part imports nothing of the plugin but `names`.
- [X] T018 [US1] The runtime part. `runtime/daemon.py` keeps the daemon alone (FR-003; research R1):
  - **What stays.** It keeps `probe_daemon`, `daemon_where`, `DockerUnreachable`, `session_status`, `credential_environment_prefixes`, `classify_failure`, `docker_binary`, `tool_environment`, `docker_call` and `_docker`, `local_test_target`, `label_key_problem` and `DockerCLIVersionChecker`.
  - **The daemon class.** It is `DockerDaemon(ContainerBuilderBase[DockerContainerBuilderModel])`.
  - **What it holds no more.** No image member, no container member, no `inventory`.
  - **Imports.** The part imports nothing of the plugin but `names`.
- [X] T019 [US1] The wiring, `docker/plugin.py` (D1, D2, D6):
  - **The runtime class.** `DockerContainerBuilder(DockerContainerAnswers, DockerDaemon, PluginArtifactProtocol)`, whose `csis_name()` is `DOCKER_RUNTIME`. It defines no image member (SC-001). Its `inventory()` joins the three parts' lists into today's answer, with the same keys and order.
  - **The four records.** Four metadata classes and four initializers, `initialize_runtime`, `initialize_images`, `initialize_instances` and `initialize_storage`, each setting its own `_namespace`:
    - `docker-runtime`: `{DOCKER_RUNTIME: [DockerContainerBuilderModel, DockerContainerBuilder, DockerCLIVersionChecker]}`;
    - `docker-images`: `{DOCKER_RUNTIME: [DockerImageProvider]}`;
    - `docker-instances`: `{TOFU_DOCKER: [TofuDockerInstanceBuilderModel, TofuDockerInstanceBuilder, TofuVersionChecker]}`;
    - `docker-storage`: `{TF_DOCKER_VOLUME: [TofuDockerVolumeStorageBuilderModel, TofuDockerVolumeStorageBuilder]}`.

    Each record carries its model-to-builder map, as today's records do.
- [X] T020 [US1] The test kit, `docker/testing.py` (research R10):
  - `stub()` patches `DockerImageProvider` for the image answers (`query_provider_image`, `query_images`, `retag_image`), and the runtime class for `run_session_command`, which is a container answer;
  - `stub_daemon()` patches `subprocess` in the module that now calls it (`runtime/daemon.py`), and each shipped member on the class that now holds it.
- [X] T021 [US1] `packages/docker-plugin/pyproject.toml` (contracts/docker-registrations.md):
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
- [X] T022 [P] [US1] The docker plugin's other tests (`packages/docker-plugin/tests/**`, except T012's and T013's files) import from `cs_image_system.docker.*`. A patch of an image hook on `DockerContainerBuilder` stays: it is the runtime's own answer, which comes first (D4). These change:
  - `tests/pipeline/test_golden.py:32` and `tests/pipeline/test_leaves_the_process_alone.py:38` expect the module family `"docker"`;
  - `tests/unit/test_keeps_to_the_surface.py` sets `OWN = ["cs_image_system.docker"]`;
  - `tests/regen_golden.py` and `tests/live/test_mod_tests_live.py` take the new paths.
- [X] T023 [P] [US1] The repository's tests (`tests/**`) import from `cs_image_system.docker.*`: every file research R10 names, `tests/harness.py` among them. These change:
  - `tests/test_justfile_contract.py:223` patches `probe_daemon` in `cs_image_system.docker.runtime.daemon`;
  - `tests/test_load_failures.py` imports `DockerUnreachable` from there;
  - a test that reads a class-level image answer of the docker runtime reads it from `DockerImageProvider`, or through `image_class_for` (`tests/test_docs_image_sources.py:29,62`; `tests/test_image_sources.py:197,208`, whose pair names `cs_image_system.docker.images.provider`);
  - `tests/test_import_closure.py` removes the pair `tf_docker_plugin->docker_runtime` and adds none;
  - `tests/test_neutral_tofu_root.py` forbids `cs_image_system.docker` (line 64), and line 102 reads the instances record;
  - `tests/test_registration_namespaces.py` (lines 135-177, 211, 291-293) moves its `tf-docker` cases to `docker-instances` and `docker-storage`, and its entry-point name to `docker-instances`.
- [X] T024 [US1] Checkpoint:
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

- [X] T025 [P] [US2] In `tests/test_unknown_prefix.py`, the `REFUSED` cases move to the new namespaces:
  - `unheld-instance-prefix` writes `tf-docker-instance/tofu-docker` and names `docker-instances/tofu-docker`;
  - new case: `tf-docker/tofu-docker` names `docker-instances/tofu-docker` and `tofu-docker`;
  - new case: a `STORAGE` case on `storage-builders.yml`'s `type: tf-docker-volume` writes `tf-docker/tf-docker-volume` and names `docker-storage/tf-docker-volume` and `tf-docker-volume`;
  - new case: `docker-instances/tofu-docker`, `docker-storage/tf-docker-volume` and `docker-runtime/docker` each validate (exit 0).

  Assert by the names the line carries, as the file does. Written before T021, the former words load, so their cases fail: record that
- [X] T026 [US2] In `src/cs_image_system/extras.py` (line 52), `"docker"` names `("docker-runtime", "docker-images", "docker-instances", "docker-storage")`. The bare-word table (~120-123) does not change
- [X] T027 [US2] In `tests/fixtures/config/cfg/runtime-builders.yml` (~line 9), the comment "the tf-docker roots" becomes "the docker roots" (Principle X). Nothing else in the fixture changes
- [X] T028 [US2] Checkpoint (quickstart step 4):
  - `just test-one tests/test_golden.py packages/docker-plugin/tests/pipeline/test_golden.py tests/test_unknown_prefix.py -q` passes;
  - `git diff --stat develop -- tests/fixtures/golden packages/docker-plugin/tests/golden packages/system/tests/golden` is empty.

**Checkpoint**: the words and the emission hold.

---

## Phase 5: User Story 3 - Image work is a kind any runtime can use (Priority: P2)

**Goal**: the container double serves its images through a provider of
its own, the cloud double through itself, and two providers for one
runtime are refused (FR-008, FR-009, SC-004).

**Independent Test**: T029's and T030's tests; `just test-core`.

- [X] T029 [P] [US3] In `packages/engine/tests/test_unusable_plugins.py`, add these cases (D7; contracts/image-provider.md, "Discovery"):
  - **(a) Two providers.** Two candidates, from two namespaces of the distribution that registers runtime type `x`, each register an image provider for `x` with different classes (a provider from another distribution is refused alone first, T005 e). Both are skipped, in one line naming both plugins and `'x'`. The candidate that registers runtime `x` is skipped too, its cause naming both providers. This holds whichever order discovery finds them in.
  - **(b) One class twice.** The same provider class from two candidates is no collision.
  - **(c) Nobody's runtime.** A provider for a runtime type nothing registers loads and is never asked.
  - **(d) At load.** A configuration declaring runtime `x` is refused in one line, through `unknown_type_lines`: the runtime's plugin is installed but could not be used, its cause naming both providers (US3 scenario 3).

  Run them and record the failures
- [X] T030 [P] [US3] Create `packages/system/tests/test_the_doubles_image_work.py`, with the SPDX header, in a stubbed run (FR-009; US3 scenarios 1 and 2):
  - **(a) The container double.** On `test-double`, `query_images`, `packer_source_type` and `packer_source_blocks`, asked of the runtime, give `DoubleImageProvider`'s answers, and the same asked of `runtime.image_provider()`.
  - **(b) Its bake user.** `default_bake_user` is still the runtime's answer.
  - **(c) The cloud double.** `test-cloud` answers its image work as before, with no provider registered for it.

  Run it and record the failures
- [X] T031 [US3] In `packages/system/src/cs_image_system/system/testing/double.py` (D8):
  - `DoubleImageProvider(ImageProviderBase)` for the double's runtime type holds the image answers cut from `DoubleRuntimeBuilder` (lines 104-128: `provider_specific_image_class`, `supported_query_keys`, `translate_image_query`, `query_provider_image`, `query_images`, `packer_source_type`, `packer_source_blocks`);
  - `default_bake_user` stays the runtime's;
  - `DoubleMetadata` registers the provider beside the runtime, so `stub()` brings it in;
  - `cloud_double.py` does not change.

  T030 passes
- [X] T032 [US3] In `packages/engine/src/cs_image_system/engine/loader.py`, beside `_one_key_two_classes`, add a check for two providers of one runtime type, of different classes, from any namespaces of the distribution that registers that type, or for a type nothing registers (D7). Providers T009 refused for coming from another distribution are no longer candidates here:
  - both candidates are skipped as a collision, in one line naming both and the runtime type;
  - each candidate that registers that runtime type is skipped too, its cause naming both providers, so a configuration that uses the runtime is refused at load in the existing line.

  T029 passes
- [X] T033 [US3] `docs/WRITING_A_PROVIDER.md`:
  - **The module paths.** Those at ~24-37, 67-72 and 190 become the new package's: `tfmodules/` under each part, `docker/testing.py`. "Docker's two halves each name their own" becomes its four parts, each with its own namespace.
  - **How a runtime gives its image work to an image provider**, for US3's plugin author:
    - the classification and `ImageProviderBase`;
    - a record of its own in the runtime group, its `csis_name()` the runtime type;
    - the order (own, provider, default);
    - the class-level answers through `image_class_for`;
    - the refusal of two providers.
  - **No lists copied.** It links the contract's and the kit's READMEs for the members, and lists none (Constitution VIII).
- [X] T034 [US3] Checkpoint:
  - `just test-one packages/engine/tests packages/system/tests -q` passes;
  - `just test-core` passes, with no provider installed;
  - `just typecheck` gives 0 errors, and `just lint` is clean.

**Checkpoint**: all three stories hold.

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T035 [P] Rewrite `packages/docker-plugin/README.md` for four parts (plan, "Statements", lines 9-30, 66-76, 137, 180, 211-251, 325, 470, 599, 661):
  - where each concern lives, and its namespace;
  - the image provider, and the runtime's forwarding;
  - the former `tf-docker/...` words refused;
  - links to the new module paths.
- [X] T036 [P] The SDK's documents:
  - `packages/contract/README.md`: the module table (~24-27) and the protocol table (~69) gain the kind, stating no count of its members (the 2026-12-09 remedies removed the members' count there; Constitution VIII), and the version table gains 0.5.8;
  - `packages/base/README.md`: the bases table (~465-468) gains `ImageProviderBase`, the forwarding and `image_class_for`; "the docker runtime sets the repository its floating tag is read from" (~941-944) becomes the docker image provider;
  - `packages/hashicorp-utils/README.md` (~29-31): the importer becomes the docker plugin's images part.
- [X] T037 [P] The system's documents (plan, "Statements"):
  - `docs/PLUGINS.md` (~92, 140-145): the docker plugin's row and its namespaces;
  - `docs/DESCRIPTION.md` (~111);
  - `docs/CONFIGURATION.md` (~1032, 1493, 1570): the links to `images/data/image-sources.yml`, `instances/model.py` and `storage/model.py`;
  - `docs/OPERATIONS.md` (~3339): `[docker]` installs the image provider too;
  - `README.md` (~122-124): the docker plugin's line gains its images;
  - `docs/DESIGN.md`: §1's "Entirely plugin-based" row gains image work as a kind of its own, the progress record; §3's list of the contract's modules (~1066-1070) gains `image_provider`.

  The statements the plan lists under "Not changed" stay as they are
- [X] T038 Search with `git grep -n -E 'docker_runtime|tf_docker_plugin|tf-docker([^-]|$)'` over `docs/`, `README.md`, `packages/*/README.md`, `packages/*/pyproject.toml`, `Justfile`, `src/`, `packages/*/src/` and `tests/`. Record that it finds nothing outside `specs/` but T025's former-word cases. Then run the documentation tests: `just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_docs_image_sources.py tests/test_package_metadata.py -q`
- [X] T039 Run `just test` to a log, and record:
  - the pytest line, with no `skipped`, and the type check at 0 errors;
  - each isolated run's line. `test-docker-alone`'s low end says the kit 0.2.11 and the contract 0.5.8 came from this repository's build (research R12).

  Then run `just full-test` to a log: 25 to 29 minutes at 019. It needs the container daemon and the sessions its legs name (`just full-test-legs list`); power states are the operator's. Record its last line.

  Measure the budget with the Working rules' commands. Fill the plan's "Actual" column, a reason for each figure past its range. Count `ImageProviderProtocol`'s members (20) and the dependencies as they stand
- [X] T040 Walk quickstart steps 1 to 6 on the final code, and record each step's output against what it expects. Step 3 is the one record of the parts' import rule (SC-002, clarification Q2)
- [X] T041 Run `/speckit-converge 018` with an independent read-only reader, and check each finding before it is appended. Complete any task it appends, and record what it found
- [X] T042 Bring the specification's files up to date with the date: the status line of `specs/018-docker-plugin-by-concern/spec.md`, and row 018 of `specs/README.md` (its State, Tasks, Converged and Last converge check) with its history entry
- [X] T043 **The operator's word**: commit and push the branch
- [X] T044 The branch's CI passes every job (verify, core-alone, terraform-alone, docker-alone, quickstart, live). Record the run
- [X] T045 **The operator's word**: squash-merge `feature/018-docker-plugin-by-concern` into `develop`, keeping the branch. Steps:
  1. Back up the workspace file to the scratchpad's `ws/`.
  2. Bring `develop` into the branch first. In `specs/README.md`, keep `develop`'s lines for the other specifications and the branch's row 018 with its history entry.
  3. Squash-merge, by git-flow's finish (`--squash --keep --push`) or by hand. The message is the outcome, `---`, the plan verbatim, then the trailer.
  4. Check `git diff develop feature/018-docker-plugin-by-concern` is empty, and `cmp` the workspace file against its backup.
- [X] T046 After the merge, `develop`'s CI and CI from scratch pass on the merge commit. Record both runs
- [X] T047 **RELEASE**, the operator's word (D9). The next development release after the newest one published: `just release patch --full`, unless the operator says "the lighter gate". Then run `GH_PAGER=cat just release-watch <version>`: every run it started passes. Record that TestPyPI holds the contract 0.5.8 and the kit 0.2.11. The contract 0.5.7 was never published, and this release carries 0.5.8 in its place
- [X] T048 **The operator's word**: the reference configuration takes the release (`just take <version>` there), and `config-drift` exits 0 (FR-012). Record the take, what it refreshed (the docker modules' stamps at most, research R9), and the drift check
- [X] T049 Walk quickstart step 7 for the AWS and Google Cloud families, each in a throwaway clone with every `cs-image-system-*` package its lock holds upgraded (FR-012, SC-005). Each `just test` passes, with the kit 0.2.11, the contract 0.5.8 and the release listed. Nothing of theirs changes. Record each line
- [X] T050 **The operator's word**: the AWS family's `tests/pipeline/test_neutral_tofu_root_aws.py` (line 26) still forbids `cs_image_system.docker_runtime` and `cs_image_system.tf_docker_plugin`, names that no longer exist (plan, "Outside this repository"). Either it is corrected to `cs_image_system.docker` on a branch of that repository, under that repository's own rules, or this record says it waits, in the operator's words
- [X] T051 The definition of done (constitution 1.4.1), its six conditions read word for word:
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

---

## Phase 7: Convergence

- [X] T052 Add dated notes (2026-12-09) where the specification's files still say the Terraform line does not move: the FR-010 note in `specs/018-docker-plugin-by-concern/spec.md`, and the plan's summary (~line 40) and D9 (~line 338) in `specs/018-docker-plugin-by-concern/plan.md`. Each says that the Terraform line moved 0.2.7 -> 0.2.8 on the operator's word, because T036's correction of `packages/hashicorp-utils/README.md` (the package's long description) changed its wheel; and T047's record names `cs-image-system-hashicorp-utils` and `cs-image-system-tofu-roots` 0.2.8 on TestPyPI beside the contract 0.5.8 and the kit 0.2.11 per FR-010, Constitution X (partial)

## Phase 8: Convergence

- [X] T053 Make the docker plugin's README true where a second distribution registers a `docker` runtime (its provider is then refused and the runtime answers with the kit's defaults), and add a dated note to D7 in `specs/018-docker-plugin-by-concern/plan.md` naming the case and the fix it waits for, per Constitution VI and X, F1 accepted by the operator (contradicts)

## Phase 9: Convergence

- [X] T054 Correct the comment on `SOURCE_IMAGE_KEY` in `packages/docker-plugin/src/cs_image_system/docker/images/packer_source.py` (~lines 32-34): it says the key is the one "the runtime declares to the core (``vendor_image_keys``)", but since 018 the image provider declares it (`DockerImageProvider.vendor_image_keys` in `packages/docker-plugin/src/cs_image_system/docker/images/provider.py`, chosen by the kit's `image_class_for`; the runtime class answers the kit's default, `None`); say "which the image provider declares to the core", per Constitution X, FR-013 (partial; wording only, a code comment)

## Phase 10: Convergence

- [X] T055 Correct two docstrings in `packages/base/src/cs_image_system/base/image_sources.py` that still say each runtime builder class answers `image_source_entries()` with its part of the catalog: the module docstring (~lines 9-13) and `packaged_entries_of`'s (~lines 145-147). Since 018 the docker part comes from `DockerImageProvider.image_source_package` (`cs_image_system.docker.images`), picked by `image_class_for`, and the docker runtime class answers `[]`; say that each runtime type's part comes from the class that answers for it, the runtime builder class or its image provider's class (`image_class_for`), as this file's `_runtime_entries` and `packaged_default_entries` already say. The kit (`cs-image-system-base` 0.2.11) is published, so this changes its wheel and the isolated runs refuse it until the kit's line moves (`just sdk-bump kit last`, 0.2.11 -> 0.2.12), on the operator's word, per Constitution X, FR-013 (partial; wording only, docstrings)
- [X] T056 Add the exception to `discover()`'s docstring in `packages/engine/src/cs_image_system/engine/loader.py` (~lines 719-722): a plugin shipping an image-source block for a runtime type another registers collides, unless the block is its image provider's for a runtime type of its own distribution (or of none), as `_a_block_for_anothers_runtime` does and its own docstring says; and say the same in the collision list of `docs/WRITING_A_PROVIDER.md` (~lines 513-516), which line 205-207 of the guide already states, per Constitution X, FR-013, plan D5 and D7 (partial; wording only)

## Phase 11: Convergence

- [X] T057 Add the exception to the parenthesis in `merge_entries`'s docstring in `packages/base/src/cs_image_system/base/image_sources.py` (~lines 186-188), "Discovery already skips both plugins when one ships a block for a runtime type the other registers": unless the block is for a runtime type its image provider serves and that type's runtime comes from the same distribution or from none, worded as T056 worded `discover()`'s and as `packages/base/README.md` already says. The kit's line is at 0.2.12, not yet published, so this needs no further bump, per Constitution X, FR-013, plan D5 and D7 (partial; wording only, a docstring)
- [X] T058 Correct the comment on `PACKAGED_CATALOG_FILE` in `packages/contract/src/cs_image_system/contract/image_sources.py` (~lines 17-20), "A runtime builder class names the package that ships its part (``image_source_package``)": since 018 docker's runtime class names none and `DockerImageProvider` names `cs_image_system.docker.images`, picked by `image_class_for`; say "a runtime builder class, or the image provider class that answers its image work", as the contract's README row for this module already says. The contract 0.5.8 is published, so this needs its own bump (0.5.8 -> 0.5.9, with the exact pins on it) on the operator's word, per Constitution X, FR-013, plan D5 (partial; wording only, a code comment)

## Phase 12: Convergence

- [X] T059 Correct the T058 record in this file's Records table: it says the contract's bump left "the floors `>=0.5.8`" in place, but no dependent declares such a floor; every one declares the series, `cs-image-system-contract>=0.5,<0.6` (e.g. `packages/base/pyproject.toml`, `packages/engine/pyproject.toml`, `packages/docker-plugin/pyproject.toml`), as T006's record, the plan's budget and `packages/contract/README.md` say; write "the dependents' ranges `>=0.5,<0.6` stay", per Constitution X (contradicts; wording only, a record)

## Phase 13: Convergence

- [X] T060 Correct the comment on `image_source_package` in `packages/base/src/cs_image_system/base/basic/builder_base_runtime.py` (~lines 231-233), "The package that ships this runtime's part of the image-source catalog ...; None for a runtime that ships none": since 018 the docker runtime class leaves it None while its part is shipped from `cs_image_system.docker.images`, which `DockerImageProvider.image_source_package` names and `image_class_for` picks. Say that the runtime class names the package when it answers for itself, and that a runtime whose image provider answers its image work leaves it None and the provider's class names it, as T058 said in the contract; word the `image_source_entries` docstring two lines below (~lines 239-240) to match. The kit is at 0.2.12, not yet published, so no further bump, per Constitution X, FR-013, plan D5 (partial; wording only, a comment and a docstring)

## Phase 14: Convergence

- [X] T061 Rename `test_the_runtime_declares_the_key_its_base_source_names_the_vendors_image_by` in `packages/docker-plugin/tests/unit/test_docker_runtime.py` (~line 184) to `test_the_image_provider_declares_the_key_its_base_source_names_the_vendors_image_by`: since 018 its body reads `DockerImageProvider.vendor_image_keys()` (before 018, `DockerContainerBuilder.vendor_image_keys()`), and the docker runtime class answers the kit's default, None; a test file only, no version moves, per Constitution X, FR-013 (contradicts; wording only, a test's name)
- [X] T062 Add a dated note (2026-12-10) to the `ImageProviderBase` bullet of `specs/018-docker-plugin-by-concern/contracts/image-provider.md` (~lines 76-84), whose "a refusal (`NotImplementedError`) for the rest" takes in `image_name_problem` and `vendor_image_keys`: neither refuses, now or before 018; both answer None (`packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py`, "any name is fine" and "not declared"); records only, no code and no version moves, per plan D4, FR-007, FR-010 (contradicts; wording only, a design contract)
