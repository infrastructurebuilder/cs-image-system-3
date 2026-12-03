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
| T001 | 2026-11-29: on `feature/012-narrowed-fields-without-ignores`, started at `d1406618` (`develop`), its first commit the tasks (`323c128a`); the tree held only decision D2's record, uncommitted; the other sessions idle |
| T002 | Before any change: `just init` exit 0; `just test` exit 0, lint clean, REUSE compliant, pyright 0 errors, 2,539 passed, 23 skipped; the isolated runs core 379, the kit alone 2, the Terraform libraries 6, 37 and 6, docker 63, 63 and 38, each `0 skipped`. Today's measures: source lines 51,123, test lines 38,239, tests 2,562, workspace packages 18 |
| T003 | Six, as the spec says: `aws_runtime_models.py:121` (`credentials`), `tf_docker_models.py:55`, `tf_storage_models.py:61, 72, 84` (`variables`), `os_builder_runtime_config.py:49` (`description`) |
| T004 | The form (a script in the session scratchpad, `apply_012_form.py`, the same that applied it to the tree) in a scratch worktree of the branch (`scratchpad/wt012`), its venv synced: pyright 0 errors, 0 warnings. There the record wrote `CloudBuilderModel#credentials` and `ContainerBuilderModel#credentials` as `CredentialsBase` and `TofuStorageBuilderModelBase#variables` as `...ModuleVariables`, unchanged, and the two parameters as `typevar` entries; the baseline tests' only complaint was the two additions, not yet recorded. Not removed (it deletes files; the operator's word first) |
| T005 | `test_a_field_typed_by_a_type_parameter_is_recorded_as_its_default_and_the_parameter_as_a_typevar` in `packages/base/tests/test_surface_record.py`: an evaluated annotation gives the default's qualified name, `CloudBuilderModel`'s string annotation gives `CredentialsBase`, and the parameter is `typevar bound ... default ... covariant`. Failed before T010 |
| T006 | Two tests in `tests/test_credentials.py`: an unparametrized `ContainerBuilderModel` keeps `CredentialsBase` and refuses at `('credentials', 'bogus')`, `unexpected_keyword_argument`; `RoleRuntime(ContainerBuilderModel[RoleCredentials])` gets its class and refuses at the same place. The second failed before T008. Its classes sit at module level: declared inside the test, pydantic could not resolve them under postponed annotations |
| T007 | `packages/tofu-roots/tests/test_narrowed_variables.py`, two tests in the same shape over `TofuStorageBuilderModelBase`; the parametrized one failed before T009 |
| T008 | `CredentialsT` in `runtime.py`, `RuntimeBuilderModel(..., Generic[CredentialsT])` with the typed default factory, its comment corrected; `CloudBuilderModel` and `ContainerBuilderModel` pass the parameter on |
| T009 | `VariablesT` in `tofu_models.py`, `TofuStorageBuilderModelBase(StorageBuilderModel, Generic[VariablesT])` with the typed default factory, its docstring corrected |
| T010 | `record.py`: `_field_annotation` writes a type-parameter field as its default (by name for a string annotation, found in the declaring class's module; by qualified name for an evaluated one); `_typevar` records a declared parameter. `CredentialsT` declared in the kit's `NAMES`, `VariablesT` in the Terraform library's |
| T011 | `just surface-record`: `packages/base/surface-baseline.txt` and `packages/tofu-roots/surface-baseline.txt` each gained one `typevar` line and nothing else (hashicorp-utils' rewritten unchanged); `just surface-check` exit 0 |
| T012 | pyright 0 errors once the tests built their models through a loosely typed helper (`_make`): calling a typed constructor with `**` data had given 91 errors, all in the new tests; lint clean after two import blocks were ordered; 280 passed over the phase's files and both goldens |
| T013 | `packages/aws-runtime-plugin/tests/test_narrowed_credentials.py`: an absent `credentials` is an `AwsCredentials`, an unknown key refused at `('credentials', 'bogus')`. Passed before the change |
| T014 | `packages/tf-ebs-instance-plugin/tests/test_narrowed_variables.py`, parametrized over EBS, EFS and S3: each defaults to its own class and refuses at `('variables', 'bogus')`. Passed before the change |
| T015 | `packages/docker-plugin/tests/unit/test_narrowed_variables.py`: the volume defaults to `DockerVolumeVariables` and refuses at `('variables', 'bogus')`; the docker runtime keeps `CredentialsBase`. Passed before the change |
| T016 | `AwsCloudBuilderModel(CloudBuilderModel[AwsCredentials])`, the field with no exception and no comment |
| T017 | `TofuStorageBuilderModel(TofuStorageBuilderModelBase[VariablesT])`, its docstring saying it passes the parameter on; the three leaves `TofuStorageBuilderModel[EbsVariables]`, `[EfsVariables]`, `[S3Variables]`, no exception |
| T018 | `TofuDockerVolumeStorageBuilderModel(TofuStorageBuilderModelBase[DockerVolumeVariables])`, no exception |
| T019 | `just sdk-bump kit last` (0.2.3 → 0.2.4) and `just sdk-bump terraform last` (0.2.2 → 0.2.3), each with `BUMPVERSION_ALLOW_DIRTY=true` (bump-my-version refuses a tree with changes); every exact pin moved (13 on the kit, 2 on the Terraform line). Two lower bounds rose, not one: the docker plugin's on the Terraform line to `>=0.2.3,<0.3` (it subscripts the storage base), and the Terraform library's and the docker plugin's on the kit to `>=0.2.4,<0.3`, because the surface record is the kit's code and the kit's 0.2.0 misread the new base (`test-terraform-alone`'s low end failed on it, `TofuStorageBuilderModelBase#variables changed`). Each comment says why. `tests/test_package_metadata.py`: `raised_inside_its_series` accepts such a bound (inside the series, not above the line's version), and the bump test compares docker's ranges with the same ranges before the bump in place of the literal `>=0.2,<0.3`; 66 passed. `uv lock`, `just init` |
| T020 | Quickstart steps 1 to 5 hold: one exception left, the description's; pyright 0 errors; 276 passed over step 3's files; both goldens pass; `just surface-check` exit 0 |
| T021 | `just test-docker-alone`: high end 65, the copy outside the workspace 65, low end 40, each `0 skipped`; every SDK library from this repository's build (0.2.4, 0.2.3), since both ranges now start at releases not yet published |
| T022 | `just test-terraform-alone`: 8, 37 and 8, each `0 skipped`, after the kit bound of T019 |
| T023 | Through `scripts/with-released-families`, read-only: the released family 0.2.1 beside the kit 0.2.4 and the Terraform line 0.2.3; its three leaves (`TofuPdStorageBuilderModel`, `TofuFilestoreStorageBuilderModel`, `TofuGcsStorageBuilderModel`) default to `GcpVariables` and refuse at `('variables', 'bogus')`, as before. Its intermediate refuses being built as itself (`tf-gcp` is the shared type), its own rule |
| T024 | `typecheck-path path` in the `Justfile`, after `typecheck`, with its comment and `[doc]`; named in `docs/OPERATIONS.md`'s recipe catalogue (a documentation test holds every recipe there); `just typecheck-path` with no file is refused by `just` |
| T025 | Quickstart step 6: the family's `tf_gcp_models.py` copied to `scratchpad/proof012/`, its intermediate passing `VariablesT` on and its three leaves naming `GcpVariables`; 0 exceptions in the copy, `just typecheck-path` 0 errors; `git -C GCLOUD status --short` empty |
| T026 | The `[tool.pyright]` comment: a provider names its class as the base's type argument; the one exception left is the description's, deferred |
| T027 | `packages/base/README.md`'s `credentials` row: the type argument, the field declared again with its default, the covariance note, the link to the contract's form. Also `packages/aws-runtime-plugin/README.md`, which said only "each provider narrows it" |
| T028 | `packages/tofu-roots/README.md`: the models paragraph and step 1 of "Writing a new provider's root" show the form and link the kit's README |
| T029 | `REMINDERS.md`: the item is "The four variable-override ignores left", the description's (deferred) and the Google Cloud family's three (that family's, once it takes the kit 0.2.4 and the Terraform line 0.2.3) |
| T030 | The documentation tests 136 passed; `just lint` clean; the search with line wraps undone finds the old statements only where they stay true: the description's own comment in `os_builder_runtime_config.py`, and the reminder's account of the nine |
| T031 | The plan's budget, an Actual column: source lines 51,152 (+29, against −5 to +25: the record's rule finds a string annotation's parameter in the declaring class's module, which the estimate left out), test lines 38,351 (+112), tests 2,573 (+11), packages 18, contract members unchanged |
| T032 | Quickstart steps 1 to 6 as T020 and T025 record; step 7, `just test`, exit 0: lint clean, REUSE compliant, pyright 0 errors, 2,550 passed, 23 skipped; the isolated runs core 380, the kit alone 2, the Terraform libraries 8, 37 and 8, docker 65, 65 and 40, each `0 skipped` |
| T033 | Quickstart step 8, 2026-11-29. The session lapsed after step 7; a wait that re-read it every 5 minutes for two hours (to 17:16) found it never refreshed, which was reported; after the operator's login it read 52 minutes at 20:29. `just full-test-legs` (the half of `just full-test` after `just test`, which had passed on this tree in T032), with this repository's `.envrc` loaded and `AWS_PROFILE=noaa`, 20:29 to 20:53: `full-test: passed`, every leg run (dev-pin-resolves, the cloud starters with the Google Cloud family from the index, the quickstart page, the docker family's live tests, the modification tests, the posix accounts, the bake steps, the runner image, the docker bake and change cycles, the Podman Desktop cycle, the headless dry run and the strict state query over a copy of the reference configuration), the Podman API cycle SKIPPED as always here (`CSIS_PODMAN_HOST` unset). The released Google Cloud family 0.2.1, unparametrized with its exceptions, loaded beside the kit 0.2.4 and the Terraform line 0.2.3 (SC-004) |
| T034 | 2026-11-29, `/speckit-converge 012` after T033, with one independent read-only review of the uncommitted diff, each finding then checked by hand. Confirmed in memory: the converter refuses an unknown key at the same path for all five narrowed models and through the bases; the record's rule misrecords nothing else (a string naming a non-parameter, a field declared in another module's base); `record.problems()` empty for the three libraries. It appended T038 to T042 (Phase 7): one test gap and four groups of statements, all done the same day. Condition (2) of the definition of done holds, every task it appended being done |
| T035 | 2026-11-29: the status line of `spec.md` and the row for 012 in `specs/README.md` say implemented on the branch, converged after its run's five tasks, with the date |
| T038 | `raised_inside_its_series` returns False for two packages of one SDK version line, so the Terraform roots library naming `hashicorp-utils` by a range fails `follows_its_rule` again (its rule is `==0.2.3`); `test_a_raised_bound_is_accepted_inside_its_series_and_never_between_siblings_of_one_line` holds a raised bound accepted, a sibling's range refused and a bound above the line's version refused. The test and the change were written together |
| T039 | `tests/test_credentials.py`: the core's test double keeps `CredentialsBase`; through the converter, an unknown key under an EBS root's `variables` is refused naming `variables` and the key. `packages/docker-plugin/tests/unit/test_narrowed_variables.py`: the docker runtime refuses `('credentials', 'bogus')`. Written with the change; they hold behaviour that already held |
| T040 | `packages/docker-plugin/README.md` and the `Justfile`'s comment on `test-docker-alone` give the ranges as they are, `>=0.2.4,<0.3` on the kit and `>=0.2.3,<0.3` on the two Terraform libraries |
| T041 | `plan.md`'s scope names two range edits and D2 both bounds; research R7 has a dated note on the Terraform roots library's bound on the kit and why |
| T042 | `contracts/narrowed-field-form.md`, the third promise: declare the field again; the type argument alone tells only the type checker, and without the field declared again validation uses the general class and refuses the narrowed class's own keys. Phase 7's checkpoint: pyright 0 errors, lint clean, 150 passed over the affected tests and the documentation tests; then `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, 2,554 passed, 23 skipped; the isolated runs core 380, the kit alone 2, the Terraform libraries 8, 37 and 8, docker 66, 66 and 41, each `0 skipped` |
| T036 | 2026-12-02: **0.1.15.dev1** (release commit `410aab5b`, tag `v0.1.15.dev1`, the ranges back in `c016c9df`), cut 2026-12-02 with `just release-take patch --full`: the full proof passed (12 legs ran, none excluded; `test-mods` re-ran every modification, 5 tested, 0 skipped, 0 failed); it carried this specification (squash `70796cd8`), the kit at 0.2.5 and the Terraform line at 0.2.4. Publish passed; `just release-watch 0.1.15.dev1`: every run passed, after one job each of the tag's and `main`'s CI was rerun by hand (the TestPyPI race that specification 015 has since cured) |
| T037 | 2026-12-02: the reference took it as `Take 0.1.15.dev1` (`2ecc4ad`; its modification-test evidence `243f665`), `develop` pushed, `main` not, on the third try of its install (the same race); `just config-drift` with the installed release (`CSIS=$HOME/.local/bin/cs-image-system`) exit 0, "the committed emission is current with the configuration"; it took 0.1.16.dev1 after, its drift check current again |
| T043 | 2026-12-03: 012's row in `specs/README.md` names its branch `feature/012-narrowed-fields-without-ignores` and says one exception is left, the description's, deferred; the header lines of `spec.md` and `plan.md` say the branch was created on 2026-11-29 and kept after the squash-merge (`70796cd8`) |
| T044 | 2026-12-03: the statements that called the kit 0.2.4 and the Terraform line's 0.2.3 releases now say those were built and never released, the first releases carrying the form being the kit's 0.2.5 and the Terraform line's 0.2.4, in 0.1.15.dev1: `packages/docker-plugin/pyproject.toml` (comment only, no bound changed), `packages/docker-plugin/README.md`, `REMINDERS.md`, and a dated note in `research.md` R7; historical records true as written left alone; `spec.md`'s Status line and row 012 of `specs/README.md` say 44 of 44 |

---

## Phase 1: Setup

**Purpose**: the before-state, and the probe re-run on today's tree.

- [X] T001 Confirm the checkout is on `feature/012-narrowed-fields-without-ignores` with no change but this task list; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [X] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's four measures by its method (plan.md, Budget) and write them as the "Today" column of record, replacing the figures of `770ef2d8`
- [X] T003 Record the six exceptions as they stand (`GIT_PAGER=cat git grep -n "reportIncompatibleVariableOverride" -- '*.py'`): the docker volume's, the AWS runtime's and the EBS, EFS and S3 storage's `variables`/`credentials`, and the OS builder entry's `description`
- [X] T004 Re-run the plan's probe on today's tree (plan, Summary; research R2): in a scratch worktree of the branch under the session scratchpad, apply the form of `contracts/narrowed-field-form.md` to the kit, the Terraform library and the three plugins, and run `uv run pyright` there; record the file count and the error count, and remove the worktree. If it does not report 0 errors, stop and report before any further task

---

## Phase 2: Foundational (the kit's and the library's form)

**Purpose**: the two type parameters and the surface record's rules.
Every story needs them.

### Tests first (each fails before T008 to T011)

- [X] T005 [P] In `packages/base/tests/test_surface_record.py`: a dataclass field annotated by a `TypeVar` is recorded as the parameter's default, by name for a string annotation and by qualified name for an evaluated one; a declared name that is a `TypeVar` is recorded as `typevar bound <B> default <D> covariant` (data-model.md, "The surface record"). Run it: record that it fails
- [X] T006 [P] In `tests/test_credentials.py`: a runtime model subclass that names no type argument (`ContainerBuilderModel` and the core's test double) has `credentials` of class `CredentialsBase` when the key is absent, and refuses an unknown key under `credentials` at `('credentials', '<key>')` with type `unexpected_keyword_argument`; and a subclass naming its own class (`CloudBuilderModel[X]` with `credentials: X = field(default_factory=X)`) gets `X` and refuses at the same location. Run it: record which cases fail (the parametrized one, before the form exists)
- [X] T007 [P] In `packages/tofu-roots/tests/`: a storage model subclass of `TofuStorageBuilderModelBase` that names no argument has `variables` of class `ModuleVariables`; one naming its own class gets it and refuses an unknown key at `('variables', '<key>')`. Run it: record that the parametrized case fails

### Implementation

- [X] T008 In `packages/base/src/cs_image_system/base/models/runtime.py`: add `CredentialsT = TypeVar("CredentialsT", bound=CredentialsBase, default=CredentialsBase, covariant=True)`; make `RuntimeBuilderModel` `Generic[CredentialsT]` with `credentials: CredentialsT = field(default_factory=cast("Callable[[], CredentialsT]", CredentialsBase))` (research R3); correct the comment on `credentials` ("Each provider narrows this to its own subclass") to the form. In `cloud_builder.py` and `container_builder.py` the classes become `CloudBuilderModel(RuntimeBuilderModel[CredentialsT], CloudBuilderModelProtocol)` and `ContainerBuilderModel(RuntimeBuilderModel[CredentialsT], ContainerBuilderModelProtocol)`
- [X] T009 In `packages/tofu-roots/src/cs_image_system/tofu_roots/tofu_models.py`: add `VariablesT = TypeVar("VariablesT", bound=ModuleVariables, default=ModuleVariables, covariant=True)`; `TofuStorageBuilderModelBase(StorageBuilderModel, Generic[VariablesT])` with `variables: VariablesT = field(default_factory=cast("Callable[[], VariablesT]", ModuleVariables))`; correct its docstring to the form
- [X] T010 In `packages/base/src/cs_image_system/base/surface/record.py`: record a field typed by a type parameter as its default (a string annotation as the default's name, an evaluated one as its qualified name), and record a declared `TypeVar` as a `typevar` entry (research R4). Declare `CredentialsT` in the kit's `NAMES` (`packages/base/src/cs_image_system/base/surface/__init__.py`) and `VariablesT` in the Terraform library's (`packages/tofu-roots/src/cs_image_system/tofu_roots/surface.py`)
- [X] T011 Run `just surface-record`, then `just surface-check`: the two new `typevar` entries are added to `packages/base/surface-baseline.txt` and `packages/tofu-roots/surface-baseline.txt`, and every existing entry reads as before (`CloudBuilderModel#credentials = field CredentialsBase optional`, `TofuStorageBuilderModelBase#variables = field cs_image_system.base.models.module_variables.ModuleVariables optional`); `git diff` of the baselines shows additions only
- [X] T012 Checkpoint: T005 to T007 pass; `just typecheck` 0 errors (the six exceptions are still in place, so nothing new may error); `just test-one packages/base/tests packages/tofu-roots/tests tests/test_credentials.py -q` passes

**Checkpoint**: the form exists; no provider uses it yet.

---

## Phase 3: User Story 1 - A provider declares its own credentials or variables class with no exception (Priority: P1) 🎯 MVP

**Goal**: the five provider exceptions go; the type check stays at
zero; every unknown key is still refused at the same location.

**Independent Test**: `git grep` finds only the description's exception;
`just typecheck` reports 0 errors; an unknown key under each narrowed
field is refused at `('<field>', '<key>')`.

### Tests first (each holds today, and must still hold after)

- [X] T013 [P] [US1] In `packages/aws-runtime-plugin/tests/`: an unknown key under the AWS runtime's `credentials` is refused at `('credentials', '<key>')`; an absent `credentials` gives an `AwsCredentials`. Run it: record that it passes before the change, as the exception makes it so today
- [X] T014 [P] [US1] In `packages/tf-ebs-instance-plugin/tests/`: for each of the EBS, EFS and S3 storage models, an unknown key under `variables` is refused at `('variables', '<key>')` and an absent `variables` gives the model's own class (`EbsVariables`, `EfsVariables`, `S3Variables`). Run it: record that it passes before the change
- [X] T015 [P] [US1] In `packages/docker-plugin/tests/unit/`: the docker volume's `variables` refuses an unknown key at `('variables', '<key>')` and defaults to `DockerVolumeVariables`; the docker runtime's model keeps `CredentialsBase`. Run it: record that it passes before the change

### Implementation

- [X] T016 [P] [US1] In `packages/aws-runtime-plugin/src/cs_image_system/aws_runtime/aws_runtime_models.py`: the AWS model subclasses `CloudBuilderModel[AwsCredentials]`; `credentials: AwsCredentials = field(default_factory=AwsCredentials)` with no exception and no "narrowed on purpose" comment
- [X] T017 [P] [US1] In `packages/tf-ebs-instance-plugin/src/cs_image_system/tf_ebs_instance_plugin/tf_storage_models.py`: the intermediate becomes `TofuStorageBuilderModel(TofuStorageBuilderModelBase[VariablesT])`, passing the parameter on (its docstring says so); the three leaves subclass `TofuStorageBuilderModel[EbsVariables]`, `[EfsVariables]` and `[S3Variables]`, each field with no exception and no "narrowed on purpose" comment (the second level of narrowing, edge case 2)
- [X] T018 [P] [US1] In `packages/docker-plugin/src/cs_image_system/tf_docker_plugin/tf_docker_models.py`: the volume model subclasses `TofuStorageBuilderModelBase[DockerVolumeVariables]`; its field carries no exception and no "narrowed on purpose" comment
- [X] T019 [US1] Move the two SDK lines by their third number: `just sdk-bump kit last` (the kit 0.2.3 to 0.2.4) and `just sdk-bump terraform last` (the Terraform line 0.2.2 to 0.2.3), which move every exact pin on them; raise the docker plugin's lower bounds in `packages/docker-plugin/pyproject.toml` to those versions (it now subscripts the base), keeping `<0.3`; `uv lock`; `just init`. Record the versions and the pins moved
- [X] T020 [US1] Checkpoint (quickstart steps 1 to 5): `git grep -n "reportIncompatibleVariableOverride" -- '*.py'` prints exactly one line, the description's; `just typecheck` 0 errors; T013 to T015 still pass and quickstart step 3's files pass; `just test-one tests/test_golden.py packages/system/tests/test_core_golden.py -q` passes (no golden moved; a moved file is read one by one, never accepted whole); `just surface-check` exits 0

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - A plugin written against the published kit keeps working (Priority: P1)

**Goal**: an unparametrized subclass is unchanged, and a plugin at the
low end of the kit's range still passes.

**Independent Test**: the docker family's isolated runs at both ends of
its ranges pass with 0 skipped; the released Google Cloud family loads
beside the new kit.

- [X] T021 [US2] `just test-docker-alone`: the high end, the copy outside the workspace and the low end each pass with `0 skipped`; record each run's line, and which SDK versions came from the index and which from this repository's build
- [X] T022 [US2] `just test-terraform-alone`: the three runs pass with `0 skipped`; record them
- [X] T023 [US2] The released Google Cloud family beside the new kit: run the reference configuration's dry run through `scripts/with-released-families` as `full-test` does (quickstart step 8 is the whole of it, in Phase 6); here, read-only, `uv run --no-sync python scripts/with-released-families python -c` that imports the family's three storage models and builds each with an empty and an unknown-key `variables`, recording that they load and refuse as before

**Checkpoint**: Stories 1 and 2 hold.

---

## Phase 5: User Story 4 - The families released elsewhere can drop theirs (Priority: P3)

**Goal**: a scratch copy proves the Google Cloud family's three fields
pass in the form; that repository is not changed.

**Independent Test**: quickstart step 6.

- [X] T024 [US4] Add the recipe `typecheck-path path` to the `Justfile` beside `typecheck` (decision D4), with a comment and a `[doc(...)]`: it type-checks one file outside the workspace's include list against the workspace (`uv run pyright <path>` with the workspace's settings); `just typecheck-path` with no file is refused by `just` itself
- [X] T025 [US4] Walk quickstart step 6: copy `GCLOUD/packages/tf-gcp-plugin/src/cs_image_system/tf_gcp_plugin/tf_gcp_models.py` into a scratch directory under the session scratchpad, rewrite its three fields in the form, `grep -c reportIncompatibleVariableOverride` gives 0, and `just typecheck-path <the copy>` reports 0 errors; record both, and that `git -C GCLOUD status --short` is empty afterwards

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the change makes false (research R6), the records and
the proof.

- [X] T026 [P] Correct the `[tool.pyright]` comment in the root `pyproject.toml`: a provider names its class as the base's type argument, and the one exception left is the description's, deferred
- [X] T027 [P] Correct `packages/base/README.md`, the runtime field table's `credentials` row: by naming the subclass as the type argument (`CloudBuilderModel[AwsCredentials]`), with the covariance note of research R2, stated once here; link the contract's form from it
- [X] T028 [P] Correct `packages/tofu-roots/README.md`: the models paragraph and step 1 of "Writing a new provider's root" show `TofuStorageBuilderModelBase[YourVariables]`, linking the kit's README for the covariance note
- [X] T029 Narrow `REMINDERS.md`'s item "The nine variable-override ignores" to the four left: the description's here (deferred with the patch-only rule) and the Google Cloud family's three, which are that family's to remove in its own repository (FR-008); its title says four
- [X] T030 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for "narrowed on purpose", `variable-override`, "nine" exceptions and "each plugin narrows", and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says what is no longer so
- [X] T031 Measure the budget again by the plan's method and write an "Actual" column in `specs/012-narrowed-fields-without-ignores/plan.md`, with a reason for any figure outside its range
- [X] T032 Walk quickstart steps 1 to 7 and record each result; step 7 is `just test`, to a log: lint, the type check's error count, the tests passed and skipped, and each isolated run's line
- [X] T033 Quickstart step 8: `just full-test` with this repository's `.envrc` loaded and `AWS_PROFILE=noaa`, the session read first (`scripts/session-minutes-left`); record `full-test: passed` and every leg's line. An expired session or an unreachable index is environmental and is reported as that
- [X] T034 Run `/speckit-converge 012`; complete any task it appends, and record what it found
- [X] T035 Bring the specification's own files up to date: the status line of `specs/012-narrowed-fields-without-ignores/spec.md` and the row for 012 in `specs/README.md`, with the date
- [X] T036 **RELEASE** (the operator's): the release that carries it, the next one after the merge (decision D2, taken 2026-11-29). Record the version, the kit's and the Terraform line's versions it carries, and its runs
- [X] T037 In the reference configuration (the operator's): take T036's release and run `just config-drift`; record the take and its exit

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

---

## Phase 7: Convergence

- [X] T038 Keep a sibling on the same version line exact: `raised_inside_its_series` in `tests/test_package_metadata.py` does not ask whether the owner and the dependency share an SDK version line, so the Terraform roots library naming `cs-image-system-hashicorp-utils>=0.2,<0.3` passes `follows_its_rule` where its rule is `==0.2.3`; return False for two packages of one line, and hold it with a case per FR-007, Constitution IX (partial)
- [X] T039 Hold the refusal through the loader and the unparametrized defaults the tasks named: a converter-path test (`PydanticConverter` over the installed registry) that an unknown key under a storage root's `variables` is refused naming `variables` and the key; the core's test double (`DoubleRuntimeModel`) keeping `CredentialsBase`; the docker runtime refusing an unknown key under `credentials` per FR-002, FR-004, the edge case on the loader's field path (partial)
- [X] T040 Correct two statements of the docker plugin's ranges, now `>=0.2.4,<0.3` on the kit and `>=0.2.3,<0.3` on the Terraform line: `packages/docker-plugin/README.md` ("each by a range (`>=0.2,<0.3` for the SDK)") and the `Justfile`'s comment on `test-docker-alone` ("each `>=0.2,<0.3`") per Constitution X (contradicts)
- [X] T041 Say in the plan and the research that two bounds rose, not one: `plan.md`'s scope ("one range edit (docker)") and D2 ("The docker plugin's lower bounds rise"), and research R7, leave out the Terraform roots library's bound on the kit (`>=0.2.4`), raised because the surface record is the kit's code per FR-007, Constitution X (contradicts)
- [X] T042 Correct the contract's third promise: `contracts/narrowed-field-form.md` says that without declaring the field again "an absent key gives the general class's instance", but the type argument alone does not change validation either: a subclass that names `KV` and does not redeclare the field validates against `ModuleVariables` and refuses `KV`'s own keys, while the type checker types the field as `KV`; say that the field must be declared again for the narrowing to take effect per FR-001 (contradicts)

---

## Phase 8: Convergence

- [X] T043 Correct the records: 012's row in `specs/README.md` (Branch `feature/012-narrowed-fields-without-ignores`; Ends in: one exception left, the description's, deferred, the type check at zero errors and a plugin built against the published kit passing unchanged), and the header lines of `spec.md` and `plan.md` saying the branch was created on 2026-11-29 and kept per T035, SC-001 as deferred, Constitution X (contradicts)

## Phase 9: Convergence

- [X] T044 Correct the statements that call kit 0.2.4 and the Terraform line's 0.2.3 releases: those are the versions this specification built, never released; the first releases carrying the narrowed-field form are kit 0.2.5 and the Terraform line's 0.2.4, in 0.1.15.dev1. Correct `packages/docker-plugin/pyproject.toml` (~17-18), `packages/docker-plugin/README.md` (~544-546), `REMINDERS.md`, and any other statement found by searching for those versions; bring `spec.md`'s Status line and row 012 of `specs/README.md` ("42 of 42") to the task count after this phase per FR-007, contracts/narrowed-field-form.md promise 6, Constitution X (contradicts)
