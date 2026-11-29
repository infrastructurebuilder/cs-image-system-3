# Tasks: A provider narrows its own fields with no type-check exception

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/narrowed-field-form.md](contracts/narrowed-field-form.md),
[quickstart.md](quickstart.md)

**Tests**: requested. The refusal of unknown keys, the defaults and the
surface record's two rules get behaviour tests, written first and seen
to fail (plan, Constitution IX; quickstart step 3).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2, US4; US3 is deferred)
- Every path is relative to the repository root.

## Working rules

- `HERE` is `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3`;
  `GCLOUD` is `/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-google-cloud`
  (read, never changed: FR-008).
- The work is on `feature/012-narrowed-fields-without-ignores`, from
  `develop`.
- **Nothing is applied** and **nothing is published** by a task here. A
  task marked **RELEASE** is the operator's and stops. Nothing is
  committed or pushed unless the operator asks.
- The OS builder entry's `description` keeps its exception and comment
  (decision D1, deferred). `os_builder_runtime_config.py` is not
  touched.
- Versions move only their third number.
- After a change to a package's version or ranges, run `just init`.
- No test asserts a sentence (Constitution IX): assert refusal
  locations, the default's class and the recorded entries.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test`. Do not edit the tree while they
  run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |

---

## Phase 1: Setup

**Purpose**: the before-state, and the probe re-run on today's tree.

- [ ] T001 Confirm the checkout is on `feature/012-narrowed-fields-without-ignores` with no change but this task list; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [ ] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's four measures by its method (plan.md, Budget) and write them as the "Today" column of record, replacing the figures of `770ef2d8`
- [ ] T003 Record the six exceptions as they stand (`GIT_PAGER=cat git grep -n "reportIncompatibleVariableOverride" -- '*.py'`): the docker volume's, the AWS runtime's and the EBS, EFS and S3 storage's `variables`/`credentials`, and the OS builder entry's `description`
- [ ] T004 Re-run the plan's probe on today's tree (plan, Summary; research R2): in a scratch worktree of the branch under the session scratchpad, apply the form of `contracts/narrowed-field-form.md` to the kit, the Terraform library and the three plugins, and run `uv run pyright` there; record the file count and the error count, and remove the worktree. If it does not report 0 errors, stop and report before any further task

---

## Phase 2: Foundational (the kit's and the library's form)

**Purpose**: the two type parameters and the surface record's rules.
Every story needs them.

### Tests first (each fails before T008 to T011)

- [ ] T005 [P] In `packages/base/tests/test_surface_record.py`: a dataclass field annotated by a `TypeVar` is recorded as the parameter's default, by name for a string annotation and by qualified name for an evaluated one; a declared name that is a `TypeVar` is recorded as `typevar bound <B> default <D> covariant` (data-model.md, "The surface record"). Run it: record that it fails
- [ ] T006 [P] In `tests/test_credentials.py`: a runtime model subclass that names no type argument (`ContainerBuilderModel` and the core's test double) has `credentials` of class `CredentialsBase` when the key is absent, and refuses an unknown key under `credentials` at `('credentials', '<key>')` with type `unexpected_keyword_argument`; and a subclass naming its own class (`CloudBuilderModel[X]` with `credentials: X = field(default_factory=X)`) gets `X` and refuses at the same location. Run it: record which cases fail (the parametrized one, before the form exists)
- [ ] T007 [P] In `packages/tofu-roots/tests/`: a storage model subclass of `TofuStorageBuilderModelBase` that names no argument has `variables` of class `ModuleVariables`; one naming its own class gets it and refuses an unknown key at `('variables', '<key>')`. Run it: record that the parametrized case fails

### Implementation

- [ ] T008 In `packages/base/src/cs_image_system/base/models/runtime.py`: add `CredentialsT = TypeVar("CredentialsT", bound=CredentialsBase, default=CredentialsBase, covariant=True)`; make `RuntimeBuilderModel` `Generic[CredentialsT]` with `credentials: CredentialsT = field(default_factory=cast("Callable[[], CredentialsT]", CredentialsBase))` (research R3); correct the comment on `credentials` ("Each provider narrows this to its own subclass") to the form. In `cloud_builder.py` and `container_builder.py` the classes become `CloudBuilderModel(RuntimeBuilderModel[CredentialsT], CloudBuilderModelProtocol)` and `ContainerBuilderModel(RuntimeBuilderModel[CredentialsT], ContainerBuilderModelProtocol)`
- [ ] T009 In `packages/tofu-roots/src/cs_image_system/tofu_roots/tofu_models.py`: add `VariablesT = TypeVar("VariablesT", bound=ModuleVariables, default=ModuleVariables, covariant=True)`; `TofuStorageBuilderModelBase(StorageBuilderModel, Generic[VariablesT])` with `variables: VariablesT = field(default_factory=cast("Callable[[], VariablesT]", ModuleVariables))`; correct its docstring to the form
- [ ] T010 In `packages/base/src/cs_image_system/base/surface/record.py`: record a field typed by a type parameter as its default (a string annotation as the default's name, an evaluated one as its qualified name), and record a declared `TypeVar` as a `typevar` entry (research R4). Declare `CredentialsT` in the kit's `NAMES` (`packages/base/src/cs_image_system/base/surface/__init__.py`) and `VariablesT` in the Terraform library's (`packages/tofu-roots/src/cs_image_system/tofu_roots/surface.py`)
- [ ] T011 Run `just surface-record`, then `just surface-check`: the two new `typevar` entries are added to `packages/base/surface-baseline.txt` and `packages/tofu-roots/surface-baseline.txt`, and every existing entry reads as before (`CloudBuilderModel#credentials = field CredentialsBase optional`, `TofuStorageBuilderModelBase#variables = field cs_image_system.base.models.module_variables.ModuleVariables optional`); `git diff` of the baselines shows additions only
- [ ] T012 Checkpoint: T005 to T007 pass; `just typecheck` 0 errors (the six exceptions are still in place, so nothing new may error); `just test-one packages/base/tests packages/tofu-roots/tests tests/test_credentials.py -q` passes

**Checkpoint**: the form exists; no provider uses it yet.

---

## Phase 3: User Story 1 - A provider declares its own credentials or variables class with no exception (Priority: P1) 🎯 MVP

**Goal**: the five provider exceptions go; the type check stays at
zero; every unknown key is still refused at the same location.

**Independent Test**: `git grep` finds only the description's exception;
`just typecheck` reports 0 errors; an unknown key under each narrowed
field is refused at `('<field>', '<key>')`.

### Tests first (each holds today, and must still hold after)

- [ ] T013 [P] [US1] In `packages/aws-runtime-plugin/tests/`: an unknown key under the AWS runtime's `credentials` is refused at `('credentials', '<key>')`; an absent `credentials` gives an `AwsCredentials`. Run it: record that it passes before the change, as the exception makes it so today
- [ ] T014 [P] [US1] In `packages/tf-ebs-instance-plugin/tests/`: for each of the EBS, EFS and S3 storage models, an unknown key under `variables` is refused at `('variables', '<key>')` and an absent `variables` gives the model's own class (`EbsVariables`, `EfsVariables`, `S3Variables`). Run it: record that it passes before the change
- [ ] T015 [P] [US1] In `packages/docker-plugin/tests/unit/`: the docker volume's `variables` refuses an unknown key at `('variables', '<key>')` and defaults to `DockerVolumeVariables`; the docker runtime's model keeps `CredentialsBase`. Run it: record that it passes before the change

### Implementation

- [ ] T016 [P] [US1] In `packages/aws-runtime-plugin/src/cs_image_system/aws_runtime/aws_runtime_models.py`: the AWS model subclasses `CloudBuilderModel[AwsCredentials]`; `credentials: AwsCredentials = field(default_factory=AwsCredentials)` with no exception and no "narrowed on purpose" comment
- [ ] T017 [P] [US1] In `packages/tf-ebs-instance-plugin/src/cs_image_system/tf_ebs_instance_plugin/tf_storage_models.py`: the intermediate becomes `TofuStorageBuilderModel(TofuStorageBuilderModelBase[VariablesT])`, passing the parameter on (its docstring says so); the three leaves subclass `TofuStorageBuilderModel[EbsVariables]`, `[EfsVariables]` and `[S3Variables]`, each field with no exception and no "narrowed on purpose" comment (the second level of narrowing, edge case 2)
- [ ] T018 [P] [US1] In `packages/docker-plugin/src/cs_image_system/tf_docker_plugin/tf_docker_models.py`: the volume model subclasses `TofuStorageBuilderModelBase[DockerVolumeVariables]`; its field carries no exception and no "narrowed on purpose" comment
- [ ] T019 [US1] Move the two SDK lines by their third number: `just sdk-bump kit last` (the kit 0.2.3 to 0.2.4) and `just sdk-bump terraform last` (the Terraform line 0.2.2 to 0.2.3), which move every exact pin on them; raise the docker plugin's lower bounds in `packages/docker-plugin/pyproject.toml` to those versions (it now subscripts the base), keeping `<0.3`; `uv lock`; `just init`. Record the versions and the pins moved
- [ ] T020 [US1] Checkpoint (quickstart steps 1 to 5): `git grep -n "reportIncompatibleVariableOverride" -- '*.py'` prints exactly one line, the description's; `just typecheck` 0 errors; T013 to T015 still pass and quickstart step 3's files pass; `just test-one tests/test_golden.py packages/system/tests/test_core_golden.py -q` passes (no golden moved; a moved file is read one by one, never accepted whole); `just surface-check` exits 0

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - A plugin written against the published kit keeps working (Priority: P1)

**Goal**: an unparametrized subclass is unchanged, and a plugin at the
low end of the kit's range still passes.

**Independent Test**: the docker family's isolated runs at both ends of
its ranges pass with 0 skipped; the released Google Cloud family loads
beside the new kit.

- [ ] T021 [US2] `just test-docker-alone`: the high end, the copy outside the workspace and the low end each pass with `0 skipped`; record each run's line, and which SDK versions came from the index and which from this repository's build
- [ ] T022 [US2] `just test-terraform-alone`: the three runs pass with `0 skipped`; record them
- [ ] T023 [US2] The released Google Cloud family beside the new kit: run the reference configuration's dry run through `scripts/with-released-families` as `full-test` does (quickstart step 8 is the whole of it, in Phase 6); here, read-only, `uv run --no-sync python scripts/with-released-families python -c` that imports the family's three storage models and builds each with an empty and an unknown-key `variables`, recording that they load and refuse as before

**Checkpoint**: Stories 1 and 2 hold.

---

## Phase 5: User Story 4 - The families released elsewhere can drop theirs (Priority: P3)

**Goal**: a scratch copy proves the Google Cloud family's three fields
pass in the form; that repository is not changed.

**Independent Test**: quickstart step 6.

- [ ] T024 [US4] Add the recipe `typecheck-path path` to the `Justfile` beside `typecheck` (decision D4), with a comment and a `[doc(...)]`: it type-checks one file outside the workspace's include list against the workspace (`uv run pyright <path>` with the workspace's settings); `just typecheck-path` with no file is refused by `just` itself
- [ ] T025 [US4] Walk quickstart step 6: copy `GCLOUD/packages/tf-gcp-plugin/src/cs_image_system/tf_gcp_plugin/tf_gcp_models.py` into a scratch directory under the session scratchpad, rewrite its three fields in the form, `grep -c reportIncompatibleVariableOverride` gives 0, and `just typecheck-path <the copy>` reports 0 errors; record both, and that `git -C GCLOUD status --short` is empty afterwards

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the change makes false (research R6), the records and
the proof.

- [ ] T026 [P] Correct the `[tool.pyright]` comment in the root `pyproject.toml`: a provider names its class as the base's type argument, and the one exception left is the description's, deferred
- [ ] T027 [P] Correct `packages/base/README.md`, the runtime field table's `credentials` row: by naming the subclass as the type argument (`CloudBuilderModel[AwsCredentials]`), with the covariance note of research R2, stated once here; link the contract's form from it
- [ ] T028 [P] Correct `packages/tofu-roots/README.md`: the models paragraph and step 1 of "Writing a new provider's root" show `TofuStorageBuilderModelBase[YourVariables]`, linking the kit's README for the covariance note
- [ ] T029 Narrow `REMINDERS.md`'s item "The nine variable-override ignores" to the four left: the description's here (deferred with the patch-only rule) and the Google Cloud family's three, which are that family's to remove in its own repository (FR-008); its title says four
- [ ] T030 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for "narrowed on purpose", `variable-override`, "nine" exceptions and "each plugin narrows", and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says what is no longer so
- [ ] T031 Measure the budget again by the plan's method and write an "Actual" column in `specs/012-narrowed-fields-without-ignores/plan.md`, with a reason for any figure outside its range
- [ ] T032 Walk quickstart steps 1 to 7 and record each result; step 7 is `just test`, to a log: lint, the type check's error count, the tests passed and skipped, and each isolated run's line
- [ ] T033 Quickstart step 8: `just full-test` with this repository's `.envrc` loaded and `AWS_PROFILE=noaa`, the session read first (`scripts/session-minutes-left`); record `full-test: passed` and every leg's line. An expired session or an unreachable index is environmental and is reported as that
- [ ] T034 Run `/speckit-converge 012`; complete any task it appends, and record what it found
- [ ] T035 Bring the specification's own files up to date: the status line of `specs/012-narrowed-fields-without-ignores/spec.md` and the row for 012 in `specs/README.md`, with the date
- [ ] T036 **RELEASE** (the operator's; decision D2): the release that carries it, by default the next one after the merge. Record the version, the kit's and the Terraform line's versions it carries, and its runs
- [ ] T037 In the reference configuration (the operator's): take T036's release and run `just config-drift`; record the take and its exit

---

## Dependencies & Execution Order

- **Phase 1** first: T004's probe gates everything after it.
- **Phase 2** (the form) blocks every story.
- **US1** (Phase 3) is the change. **US2** (Phase 4) proves it broke
  nothing, so it follows US1. **US4** (Phase 5) needs only Phase 2 and
  the released form's shape; it can run beside US1 once T024 exists.
- **Phase 6**: T026 to T029 after US1; T032 after everything before it;
  T033 after T032; T034 after T033; T036 needs the merge, T037 needs
  T036.

## Parallel Opportunities

- T005, T006 and T007 (three files).
- T013, T014 and T015; then T016, T017 and T018 (three plugins).
- T026, T027 and T028 (different files).

## Implementation Strategy

- **MVP**: Phases 1 to 3: the five exceptions gone, the type check at
  zero, the refusals unchanged.
- Then US2 (nothing broke), US4 (the families can follow), the
  statements, the proof, convergence, and the release, which is the
  operator's.
