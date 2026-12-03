# Tasks: Every builder written by its qualified word works as its bare word does

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/recorded-builder-words.md](contracts/recorded-builder-words.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names;
each is written first and seen to fail (plan, Constitution II and IX).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/009-qualified-builder-words`, from `develop`
  at `6bd3507d` (the plan brought up to date).
- **Nothing is applied** and **nothing is published** by a task here. A
  task marked **RELEASE** is the operator's and stops. Nothing is
  committed or pushed unless the operator asks. The Google Cloud
  family's repository is read, never changed, by any task before the
  release.
- A runtime keeps its written word (decision D1): the rule at the load
  skips the runtime classifications, which specification 006 serves.
- Every golden stays unmoved (Constitution IV); a moved file is read one
  by one, never accepted whole.
- Versions move only their third number. After a change to a package's
  version, run `just init`.
- No test asserts a sentence (Constitution IX): assert emissions,
  records, which plugin's builder is used, and the names a line carries.
- The kit's own tests (`packages/base/tests`) import nothing of the
  engine; the core's sources name no provider word.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test`. Do not edit the tree while they
  run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | On `feature/009-qualified-builder-words`, started 2026-11-30 from `develop` at `6bd3507d` (the plan brought up to date); the tasks committed as `f5b8e309`. The shared tree: peer sessions all idle; the reflog showed only this session's moves. |
| T002 | No separate run before the change: the code was `develop`'s at `0d26aee8` (only specification files differed), whose `just test` passed the same day on the identical code (`3c1d05d9`, 2,603 passed and 23 skipped, every isolated run `0 skipped`, lint clean, the type check 0 errors). The Today column re-measured: 18 packages, 51,396 source lines, 46,464 test lines, 2,626 tests, goldens 101 and 32. |
| T003 | R1 re-measured read-only that morning on `0d26aee8` (a scratch script): twenty builder entries qualified, 17 of 101 files differ (six roots' `.tf` and `.tfbackend.hcl` and `meta-state/state-locations.yaml`; the two Packer builds; `meta-state/storage.yaml`; `meta-state/identity.yaml`). R3 shown by T005's tests on the code before the change: with the twin installed each qualified word loaded (spec 006's fallback found the builder) and its roots carried `backend "local-state/local"` or `backend "twin/local"`. |
| T004, T005, T009, T010, T011, T015, T016, T017 | Written first and run on the code before the change: 20 failed: the eight per-kind cases (the model kept the written word), the mixed tree, the qualified state backend's emission, the real `tofu init` (`Error: Unsupported backend type`, `There is no backend type named "local-state/local"`), the four story 3 cases (the label was the written word), the collector case, the bootstrap case, the qualified shared fixture and the qualified core fixture. Passed already: the bare word refused naming both (both orders) and the fingerprint case (no fingerprint moved, research R4). |
| T006 | `orchestrator.py` `_dispatch`: for every classification but the runtimes', the entry's `type` is set to the first word `models_under` lists the resolved class by; the namespace-keeping rewrite, its dead alias branch and two imports are gone; the comment says the rule and D1's exception. |
| T007 | `config_loader.py`: the builder class is `reg.builders[model class]`, the one the model's plugin pairs with it, found by the class, replacing spec 006's `AmbiguousTypeError` fallback (research R8 chose the class's registration key; the pairing the registry already keeps is exact and needs no word). |
| T008 | The per-kind cases and story 3's load pass; the goldens, the core golden, spec 006's runtime cases and the image-source tests pass (123); the type check 0 errors. |
| T009 | `tests/test_terraform_collector.py`: a `twin/local` registration with the local kind gives the label `local` and a consumer's `backend = "local"`, the backend file and the record keeping `twin/local`; on the local kind, so it survives spec 007. |
| T010 | `tests/test_qualified_builder_words.py`: the qualified state backends' emission equals the bare one file for file; a root made of the emitted local backend block and backend file passes a full `tofu init` offline (it ran; not skipped). |
| T011 | `tests/test_bootstrap.py`: `beta-state/beta` is found by `beta` as the default, `beta` as another, `one/two/beta` by neither. |
| T012 | `collector.py`: `_tool_word(reg)`, the kind's `type` else the registration's, for the backend label and a consumer's remote-state `backend`; the comment and the record keep `reg.type`. |
| T013 | `bootstrap/facts.py`: `default_state_backend` and `other_state_backends` match through `_type_words`. |
| T014 | Quickstart steps 1 and 2: 18 and 47 passed, no skip. |
| T015 | The shared fixture's rewrite now reaches every builder collection's `type` (`CLASS_TYPE` maps each to its classification) and runtimes; the qualified tree emits the bare emission file for file; the reach assertion names all nine collections. |
| T016 | `packages/system/tests/test_core_golden.py`: the core fixture with its runtime and every builder word qualified emits the core golden. |
| T017 | The fingerprint case: every emitted file holding a fingerprint is the bare tree's with every builder word qualified. |
| T018 | Quickstart steps 3 and 4: 5 and 2 passed. |
| T019 | Story 3 through whole dry runs: `local-state/local` and `twin/local`, each in both discovery orders, each with its own builder class; every root's `.tf` identical to the bare tree's (the label `local`), the backend file's comment and the state-location record naming the registered word; the bare `local` refused naming both, in both orders. |
| T020 | 18 passed. |
| T021 | `packages/base/README.md`, the Resolution paragraph: what a run emits and records holds the registered word; a runtime keeps its written word. |
| T022 | `docs/CONFIGURATION.md` 1.2 (the several-names sentence gone; either form one declaration, the root's label OpenTofu's word, a runtime as written), `packages/engine/README.md` (the run's registry, the registered word, the builder found by the class), `packages/hashicorp-utils/README.md` (`type` the registered word; the remote-state `backend` the kind's type), `docs/WRITING_A_PROVIDER.md` (a model's `type_` the registered word; the label the kind's type). Beside them, `tests/test_registration_namespaces.py`: a test named and documented by the old rule (it asserts only how a word splits) renamed. |
| T023 | Spec 006: a dated note in research R2 and on plan D1 (the fix touched no state plugin) and its Complexity Tracking row closed. |
| T024 | `BUMPVERSION_ALLOW_DIRTY=true just sdk-bump terraform last`: hashicorp-utils and tofu-roots 0.2.3 -> 0.2.4, every exact pin with them, `uv.lock`; `just init` exit 0; `just surface-check` exit 0. The kit stays 0.2.5; the docker family's ranges (`>=0.2.3,<0.3`) need no move. |
| T025 | The documentation tests 137 passed; `just lint` clean. A wrap-aware search of the tree outside `specs/`, `ATTIC/` and `docs/history/` for the kept-namespace rule, the canonicalised alias, several names, and a label from the registration found only the renamed test above. |
| T026 | Actual column written: 18 packages; source +9 (one under the range: spec 006's fallback and two imports went), test lines +336 and tests +20 (over: story 3 and the per-kind case parametrized, whole-run comparisons); goldens unchanged. |
| T027 | Steps 1 to 4: 18, 47, 5 and 2 passed; step 5: `0`; step 6: `just surface-check` exit 0 and the Terraform line 0.2.4 with the kit 0.2.5; step 7: `just test` exit 0 on 2026-11-30: lint clean, REUSE compliant, the type check 0 errors, 2,623 passed and 23 skipped, every isolated run `0 skipped` (core 403, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `tests/fixtures` unchanged. |
| T028 | `/speckit-converge 009` on 2026-11-30 by an independent read-only reviewer: no defect in the emission; seven gaps appended as T033 to T039 (commit `1dabbadf`), all done the same day (below). |
| T033 | `packages/local-state-plugin/tests/test_qualified_backend_initialises.py` (the core's isolated run, which fails on any skip): roots built by the collector from a qualified registration of the local kind (`local-state/local`, `twin/local`), a producer and a consumer; a full `tofu init` of each, offline (`-plugin-dir` an empty directory), and `tofu validate` of the consumer's remote-state backend; the record keeps the registered word. Fails against the old label (scratch plugins). The skip-guarded whole-run case in `tests/test_qualified_builder_words.py` stays: it proves the emitted root of a whole run, and the blocking guarantee now comes from the core's run. |
| T034 | `packages/dummy-plugin/README.md`: a model finds its builder through `builders_for_models`, by the model's class; services are still registered by `csis_name()`, so a model and its builder still report one name. |
| T035 | Dated notes in research R8, the plan (Summary item 2, the Decisions R8 line) and the data model (the own-key term, rule step 4, the loader's row): the builder is `reg.builders[model class]`, exact and reading no word; it replaced spec 006's fallback; a plugin pairing a model and builder only through its services would be refused at the load, and none of this repository's plugins does. |
| T036 | The registered-word rule is stated in `packages/base/README.md` (Resolution) and CONFIGURATION 1.2; the engine README, the provider guide and the Terraform library's README link to it. |
| T037 | The provider guide: `type_` goes into records and comments; a word an external tool reads comes from the plugin's own constant or its backend kind, since `type_` is `<namespace>/<word>` where two plugins register different classes under one word. |
| T038 | `packages/tf-s3-state-plugin/README.md` (the opening paragraph, the field table's `type` row, "Adding a backend type" step 2: a kind declares `type`) and `packages/local-state-plugin/README.md` (the `type` row): the label and a consumer's `backend` are the kind's `type`, the entry's word while one plugin registers it. |
| T039 | `packages/hashicorp-utils/tests/test_backend_tool_word.py` (the Terraform library's own suite, contract and library only): a stub kind whose `type` differs gives it as both roots' label and the consumer's `backend`; a kind with none keeps the registration's; the record keeps the registered word. Each branch fails when reverted (scratch plugins). |
| T033 to T039, the proof | A workflow ran them in two streams, each read by an adversarial reviewer and its findings fixed (one false row left in the S3 README, the rule's wording for one class two plugins carry, two test nits). `just test` on 2026-11-30: lint clean, REUSE compliant, the type check 0 errors, 2,630 passed and 23 skipped, the core 405 and the kit alone 2 with 0 skipped; the collectors' isolated run then failed before its tests ran (`urlopen error ... The handshake operation timed out` fetching a package: environmental). Rerun at once, `just test-terraform-alone` and `just test-docker-alone` passed, every run `0 skipped` (the roots high and low 8 each, the collectors 42, docker high 66, high outside the workspace 66, low 41). Budget at the end: source 51,405 (+9), test lines 46,960 (+496), tests 2,653 (+27). |
| T040 | `docs/WRITING_A_PROVIDER.md`, "The namespace": a runtime is the one exception, its `type_` keeping the word the tree wrote; a runtime that needs its bare word takes it from its plugin's own constant; the link to CONFIGURATION 1.2 stays the rule's one statement. |
| T041 | `orchestrator.py`, the mapper's header comment (no code): a dispatch base class (`_dispatch_vct`) picks its concrete class by the item's `type`, an unknown word being `UnknownTypeError`, and sets the type to the word the registry lists the class by; a runtime's left as written. The stale `BASE_VCTS` name went with it. |
| T042 | `packages/engine/README.md`: the converter paragraph and the troubleshooting row say an unknown `type` is an `UnknownTypeError`, printed as one configuration line under `Validation failed`, naming the extra, the unusable plugin, or the words installed; the alias clause gone. The reviewer found three more of the file's statements of the old error (the loader bullet, the "Every model" bullet, the "When it fails" table's traceback row); corrected by hand, the unknown type given a row of its own. |
| T043 | Dated notes in research R6 and the data model: the registered word is the first word, in sort order, that `models_under` lists the class by; for a class several plugins carry beside a different class of one bare word, the smallest whole qualified word, which differs from `<namespace_of_class(cls)>/<word>` only when namespaces are prefix-related (`aa`, `aa-b`); either names the class and neither depends on load order. |
| T040 to T043, the proof | A workflow ran them, read by an adversarial reviewer and its findings fixed. `just test` on 2026-11-30, exit 0: lint clean, REUSE compliant, the type check 0 errors, 2,630 passed and 23 skipped, every isolated run `0 skipped` (core 405, the kit alone 2, the roots high and low 8 each, the collectors 42, docker high 66, high outside the workspace 66, low 41). |
| T029 | 2026-11-30: two convergence runs, each by an independent read-only reviewer, appended 11 tasks (T033 to T043), every one done the same day, which meets the definition of done's convergence condition; the operator chose to merge after the second. The status line and row 009 say merged; the full proof was not run for the merge (the release can carry it with `--full`). |
| T030 | 2026-12-02: **0.1.15.dev1** (release commit `410aab5b`, tag `v0.1.15.dev1`, the ranges back in `c016c9df`), cut 2026-12-02 with `just release-take patch --full`: the full proof passed (12 legs ran, none excluded; `test-mods` re-ran every modification, 5 tested, 0 skipped, 0 failed); it carried this specification (squash `d6d99765`) and the Terraform line at 0.2.4 (`cs-image-system-hashicorp-utils` and `cs-image-system-tofu-roots`). Publish passed; `just release-watch 0.1.15.dev1`: every run passed, after one job each of the tag's and `main`'s CI was rerun by hand (the TestPyPI race that specification 015 has since cured) |
| T031 | 2026-12-02: the reference took it as `Take 0.1.15.dev1` (`2ecc4ad`; its modification-test evidence `243f665`), `develop` pushed, `main` not, on the third try of its install (the same race); `just config-drift` with the installed release (`CSIS=$HOME/.local/bin/cs-image-system`) exit 0, "the committed emission is current with the configuration"; it took 0.1.16.dev1 after, its drift check current again |
| T032 | 2026-12-03, in the Google Cloud family's repository: `tests/pipeline/test_qualified_words.py` gained `test_a_whole_run_with_qualified_words_emits_the_bare_golden`, a whole stubbed run of the family's fixture with all four of its words (`gcloud-runtime/gcloud`, `tf-gcp/tofu-gce`, `tf-gcp/tf-gcp-pd`, `gcs-state/gcs`) written qualified, asserting the family's bare golden file for file; written first, it failed on the system the lock then held (0.1.12, validation refusing the qualified tree); its docstring says the words run whole, not only load. To run on the fix, the workspace's pins on the system moved to `>=0.1.15.dev1` (with `just lock-upgrade` new), and the family's golden took three lines the newer system writes (two comments saying the group ids are literal, spec 010, and the user-data hash after them), read one by one. Merged as `674d63d` (its CI passed). **Released as the family's 0.2.2** (`release 0.2.2`, `51fd5e3`, tag `v0.2.2`), its full-test passing (172, and 31 at the low end of the SDK ranges), published by the tag's push (trusted publishing, nothing uploaded from the machine): its tag CI, Publish and develop CI passed at their first attempt, and `index-knows --installable` answers yes for all three packages at 0.2.2 (FR-008: the family's next release carries it) |

---

## Phase 1: Setup

**Purpose**: the before-state, and the defect shown on today's tree.

- [X] T001 Confirm the checkout is on `feature/009-qualified-builder-words` with no change but this specification's files; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [X] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's measures by its method and write them as the Budget's "Today" column in `specs/009-qualified-builder-words/plan.md`
- [X] T003 Reproduce research R1 and R3 read-only on today's tree (a scratch script under the session scratchpad): the shared fixture with every builder entry's own `type` qualified emits 17 of 101 files differently (record the list); and a test-only twin of the local state plugin beside the real one makes both qualified words fail at the builder lookup or after it (record where, now that spec 006's fallback is in `config_loader.py`)

---

## Phase 2: Foundational (the rule at the load)

**Purpose**: a builder's class word is read once, at the load, as the
word the registry lists its class by, and its builder class is found by
the model class's own key (research R6, R7, R8). Every story needs it.

### Tests first (each fails before T007 and T008)

- [X] T004 Create `tests/test_qualified_builder_words.py` (the SPDX header its neighbours carry): for each builder classification but the runtime ones (state backend, OS, storage, instance, image, group, user, modification), a builder written by its qualified word loads a model whose `get_type()` is the registered word (the bare word while one class answers to it, research R6), and a tree that mixes forms loads as the bare tree (the spec's edge case). Run it: record which kinds fail
- [X] T005 In `tests/test_qualified_builder_words.py`: a test-only twin of the local state plugin (a different model class and builder class, both registering `local`, installed beside the real one the way `packages/system/src/cs_image_system/system/testing/neighbours.py` installs a neighbour, its namespace `twin`); over the shared fixture with `local-dev` written `local-state/local`, then `twin/local`, each load uses its own plugin's builder class (research R3, R8); the bare `local` is refused naming both qualified words; in both discovery orders (SC-005). Run it: record what fails

### Implementation

- [X] T006 Read the registered word from the registry: in `packages/engine/src/cs_image_system/engine/orchestrator.py` `_dispatch`, after the written word resolves, set the entry's `type` to the word `self._reg.models_under(vct)` lists the resolved class by (research R6, R7), for every classification but the runtime ones (`registry.RUNTIME_CLASSIFICATIONS` and the runtime model classification; decision D1); a refusal at load still names the written word (R13). Remove the namespace-keeping rewrite and the alias branch it replaces, and correct `_dispatch`'s comment
- [X] T007 Find a model's builder class by the model class's own registration key in `packages/engine/src/cs_image_system/engine/config_loader.py` (`process_and_register_builders`, where spec 006 put its `AmbiguousTypeError` fallback): one lookup by the key under which the registry holds the model class (its namespace and `csis_name`), never ambiguous, replacing the fallback (research R8, its note of 2026-11-30)
- [X] T008 Checkpoint: T004 and T005 pass; `just typecheck` 0 errors; `just test-one tests/test_golden.py packages/system/tests/test_core_golden.py packages/system/tests/test_qualified_runtime_words.py tests/test_image_sources.py -q` passes (no golden moved; spec 006's runtime cases unchanged)

---

## Phase 3: User Story 1 - A qualified state backend word produces roots that run (Priority: P1) 🎯 MVP

**Goal**: every Terraform root bound to a state backend written by its
qualified word emits the bare form's backend, and OpenTofu initialises
it.

**Independent Test**: quickstart steps 1 and 2: the backend block,
backend file and state-location record identical to the bare form's,
and a real `tofu init` of a local root.

### Tests first

- [X] T009 [P] [US1] In `tests/test_terraform_collector.py`, one case: a backend registration whose `type` is qualified (`twin/local`) and whose kind's `type` is `local` gives the root's `backend "local"` label and a consumer's remote-state `backend = "local"`, while the backend file's comment and the state-location record keep the registration's `type` (research R9, contracts/recorded-builder-words.md). Run it: record that it fails
- [X] T010 [P] [US1] In `tests/test_qualified_builder_words.py`: story 1 through a whole dry run: the shared fixture with its state backends written qualified emits every root's `.tf`, `.tfbackend.hcl` and `meta-state/state-locations.yaml` identical to the bare form's (scenarios 1 and 2); and SC-002: a root made of the emitted backend block and backend file of a local backend passes a full `tofu init` offline (no `-backend=false`), guarded as the suite's other real-OpenTofu test is (`shutil.which("tofu")`; a skip is a failure, Principle II) (scenario 3, research R1's note on `init`)
- [X] T011 [P] [US1] In `tests/test_bootstrap.py`, one case: `default_state_backend` and `other_state_backends` find a state backend written `<namespace>/<kind>`, not one written `one/two/<kind>` (research R11, contracts §4)

### Implementation

- [X] T012 [US1] In `packages/hashicorp-utils/src/cs_image_system/hashicorp_utils/collector.py`: `generate_terraform_block`'s backend label and `generate_remote_state_datasources`' `backend` come from the registration's kind's `type`, else the registration's `type` for a kind that declares none; the backend file's comment and `backend_record` keep the registration's `type`; signatures unchanged (research R9). Correct both generators' docstrings
- [X] T013 [US1] In `packages/engine/src/cs_image_system/engine/bootstrap/facts.py`: `default_state_backend` and `other_state_backends` match through `_type_words` (spec 006's, the kit's `bare_name`), as `runtimes_of_type` does (research R11)
- [X] T014 [US1] Checkpoint (quickstart steps 1 and 2): `just test-one tests/test_qualified_builder_words.py tests/test_terraform_collector.py tests/test_bootstrap.py -q` passes, with no skip; `just typecheck` 0 errors

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - Every other builder kind's qualified word emits as its bare word does (Priority: P2)

**Goal**: every builder collection written qualified emits and records
what the bare tree does; no fingerprint moves.

**Independent Test**: quickstart steps 3 and 4: the core fixture and
the shared fixture, every builder word qualified, emit their goldens
file for file.

- [X] T015 [P] [US2] In `tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py`: extend the rewrite (its `CLASS_TYPE`, today `runtime_builders`) to every builder collection's own `type` (`state_backends`, `os_builders`, `storage_builders`, `instance_builders`, `image_builders`, `group_builders`, `user_builders`, `mod_builders`), each written by its class's qualified word; the qualified tree emits the bare emission file for file (SC-001, scenarios 1 to 3); assert the rewrite reached every collection the fixture declares
- [X] T016 [P] [US2] In `packages/system/tests/test_core_golden.py`, extend spec 006's qualified case (or add one): the core fixture with its OS, image, group, user, modification and state words qualified (and its runtime, as 006's case does) emits the core golden file for file, `meta-state/identity.yaml` and the OS update comment among its files
- [X] T017 [P] [US2] In `tests/test_qualified_builder_words.py`: an image's fingerprint is the same whichever form its builders are written in (scenario 4, FR-005, SC-003, research R4)
- [X] T018 [US2] Checkpoint (quickstart steps 3 and 4): `just test-one tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py packages/system/tests/test_core_golden.py tests/test_qualified_builder_words.py -q` passes; the cases failed before T006 (record which)

**Checkpoint**: Story 2 holds.

---

## Phase 5: User Story 3 - Two plugins that register one bare word are told apart (Priority: P3)

**Goal**: two plugins that register one bare state backend word each
emit their own plugin's output, in every discovery order.

**Independent Test**: T005's and T019's cases in
`tests/test_qualified_builder_words.py`.

- [X] T019 [US3] In `tests/test_qualified_builder_words.py`: story 3 through a whole dry run over the docker family's roots (`local-dev`): each twin's qualified word emits its roots with `backend "local"` (what an external tool reads, each plugin's own output), the backend file's comment and the state-location record naming each registered word (`local-state/local`, `twin/local`; scenario 1, FR-007, research R6's cost); both discovery orders (SC-005)
- [X] T020 [US3] Checkpoint: `just test-one tests/test_qualified_builder_words.py -q` passes

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the change makes false (research R16), the version,
the records and the proof.

- [X] T021 [P] Correct `packages/base/README.md`, "The registry", the Resolution paragraph: the recorded-word rule narrowed to "what a run emits and records holds the class's registered word" (FR-009), with D1's exception (a runtime keeps its written word)
- [X] T022 [P] Correct `docs/CONFIGURATION.md` section 1.2 ("A plugin may register a model under several names; the canonical name is recorded"; "What the entry wrote is what is recorded"), `packages/engine/README.md`'s converter paragraph (the alias canonicalised; `Registry().get_model`), `packages/hashicorp-utils/README.md` (what `BackendRegistration.type` holds; the remote-state `backend` is the kind's type) and `docs/WRITING_A_PROVIDER.md`, "The namespace" (a model's `type_` holds the registered word; a backend's label is its kind's `type`)
- [X] T023 [P] Add dated notes to spec 006's records (`specs/006-qualified-runtime-type/research.md` R2 and `plan.md` D1: the fix touches no state plugin) and close its Complexity Tracking row on the Google Cloud family's storage and state words
- [X] T024 Move the Terraform line by its third number: `just sdk-bump terraform last` (0.2.3 to 0.2.4, with `BUMPVERSION_ALLOW_DIRTY=true` if the tree holds the work); `uv lock`; `just init`; `just surface-check` exits 0
- [X] T025 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for statements that a qualified class word is kept as written in what a run records or emits, or that a backend's label is the registration's word, and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says so
- [X] T026 Measure the budget again by the plan's method and write an "Actual" column in `specs/009-qualified-builder-words/plan.md`, with a reason for any figure outside its range
- [X] T027 Walk quickstart steps 1 to 7 and record each result; step 5 confirms no golden moved, step 7 is `just test` to a log
- [X] T028 Run `/speckit-converge 009`; complete any task it appends, and record what it found
- [X] T029 Bring the specification's own files up to date: the status line of `specs/009-qualified-builder-words/spec.md` and the row for 009 in `specs/README.md`, with the date
- [X] T030 **RELEASE** (the operator's; decision D2, taken 2026-11-30: the next release of this repository after the merge, on TestPyPI): the release that carries the fix. Record the version, the Terraform line's version it carries, and its runs
- [X] T031 In the reference configuration (the operator's): take T030's release and run `just config-drift`; record the take and its exit
- [X] T032 In the Google Cloud family's repository (the operator's, after T030; research R15, R16): its `tests/pipeline/test_qualified_words.py` writes all four of its words qualified (`gcloud-runtime/gcloud`, `tf-gcp/tofu-gce`, `tf-gcp/tf-gcp-pd`, `gcs-state/gcs`) in a whole dry run emitting its bare emission file for file, its docstring saying so; its next release says so. Record the commit and the release

---

## Dependencies & Execution Order

- **Phase 1** first; T003 shows the defect on today's tree.
- **Phase 2** (the rule at the load) blocks every story.
- **US1** (Phase 3) and **US2** (Phase 4) touch different files and may
  run in either order once Phase 2 is done; **US3** (Phase 5) needs
  Phase 2 and T012 (the label from the kind).
- **Phase 6**: T021 to T023 after the stories; T024 before T027; T027
  after everything before it; T028 after T027; T030 needs the merge,
  T031 and T032 need T030.

## Parallel Opportunities

- T009, T010 and T011 (three files).
- T015, T016 and T017 (three files).
- T021, T022 and T023 (different files).

## Implementation Strategy

- **MVP**: Phases 1 to 3: a qualified state backend word produces
  roots that OpenTofu initialises.
- Then US2 (every other builder kind) and US3 (two plugins, one word),
  the statements, the version, the proof, convergence, and the release
  and the Google Cloud family's follow-up, which are the operator's.

## Phase 7: Convergence

Appended by `/speckit-converge 009` on 2026-11-30 (an independent read-only reviewer at `95d90e41`, each finding verified in the files before it was appended). No defect in the emission; the findings are the acceptance gate and documents.

- [X] T033 Make SC-002's real `tofu init` count where `just test` blocks on a skip: add a case to `packages/local-state-plugin/tests/` (run by the core's isolated run, which fails on any skip) that builds a root from the collector with a qualified registration of the local kind and runs a full `tofu init` offline; or make the case in `tests/test_qualified_builder_words.py` fail when `tofu` is missing. The plan's Principle II row says a skip of it is a failure per Constitution II and SC-002 (partial)
- [X] T034 Correct `packages/dummy-plugin/README.md` ("How a model finds its builder: not through `builders_for_models` … read by nothing"): the loader now finds a model's builder in `builders_for_models` by the model class (`reg.builders`, T007); and check its advice that a model and its builder report the same `csis_name()` still holds per Constitution X and FR-009 (contradicts)
- [X] T035 Bring the specification's own documents up to what T007 built: dated notes in `specs/009-qualified-builder-words/research.md` R8, `plan.md` (Summary item 2 and the Decisions R8 line) and `data-model.md` (the "Own key" term, rule step 4, and the table row for the loader's builder class): the builder is found by `reg.builders[model class]`, the plugin's `builders_for_models` pairing, which is exact and reads no word; a plugin that paired a model and builder only through its services would now fail at the load (none does) per Constitution X (contradicts)
- [X] T036 Say the registered-word rule once, as the plan's Principle VIII row says: `packages/base/README.md` and `docs/CONFIGURATION.md` 1.2 state it; `packages/engine/README.md`, `docs/WRITING_A_PROVIDER.md` and `packages/hashicorp-utils/README.md` link to it instead of restating it per Constitution VIII (contradicts)
- [X] T037 Narrow `docs/WRITING_A_PROVIDER.md`'s advice that a model's `type_` may be copied "into output freely": copy it into records and comments; a word an external tool reads comes from the plugin's own constant or kind, since `type_` is `<namespace>/<word>` where two plugins share the word per the spec's edge case on external tools' words and research R9 (contradicts)
- [X] T038 Correct `packages/tf-s3-state-plugin/README.md` ("The same value is the terraform backend type written into the consumers' `backend "s3" {}` block") and `packages/local-state-plugin/README.md` (the `type` row: "is the terraform backend type written into … `backend "local" {}`"): the label is the backend kind's `type`, the same word as the entry's while one plugin registers it per FR-009 (contradicts)
- [X] T039 Add to `packages/hashicorp-utils/tests` (run by the Terraform libraries' isolated runs) a case for `_tool_word`: a registration by hand with a stub kind whose `type` differs from the registration's gives that kind's `type` as the backend label and a consumer's `backend`, and a kind with no `type` keeps the registration's, so the library's own suite covers what 0.2.4 ships per plan: R9 (partial)

## Phase 8: Convergence

Appended by the second `/speckit-converge 009` on 2026-11-30 (an independent read-only reviewer at `4e102592`, each finding verified in the files before it was appended). No defect in what a run emits or records; four statements and one rule's description.

- [X] T040 State the runtime exception in `docs/WRITING_A_PROVIDER.md`, "The namespace": a model's `type_` holds its class's registered word for every builder but a runtime, whose `type_` keeps the word the tree wrote (decision D1, specification 006), so a runtime author does not copy a qualified word into output believing it is the bare one per FR-009 and Constitution X (contradicts)
- [X] T041 Correct the mapper's header comment in `packages/engine/src/cs_image_system/engine/orchestrator.py` ("canonicalising an alias to the target's csis_name first (vct_dispatch did this)"): dispatch picks the concrete class by the item's `type` and sets the type to the registered word, a runtime's left as written per Constitution X (contradicts)
- [X] T042 Drop "(aliases are canonicalised first)" from `packages/engine/README.md`'s troubleshooting row for an unknown `type` (the alias branch is gone), and say the error an unknown word raises as it is now (`UnknownTypeError`, one configuration line under `validate`), there and in the converter paragraph, per Constitution X (contradicts)
- [X] T043 Make research R6 and `data-model.md` describe the registered word as `_dispatch` takes it: the first word, in sort order, that `models_under` lists the class by (for a class two plugins carry beside a different class of the same bare word, that is the smallest whole qualified word, not always `<namespace_of_class(cls)>/<word>`); a dated note, since either word names the class and neither depends on load order per research R6 (contradicts)
