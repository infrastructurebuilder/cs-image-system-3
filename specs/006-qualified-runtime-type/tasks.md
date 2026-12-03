# Tasks: A runtime written by its qualified word works as its bare word does

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/image-source-keys.md](contracts/image-source-keys.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names;
each is written first and seen to fail (plan, Constitution II and IX).

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/006-qualified-runtime-type`, from `develop`.
- **Nothing is applied** and **nothing is published** by a task here. A
  task marked **RELEASE** is the operator's and stops. Nothing is
  committed or pushed unless the operator asks. The Google Cloud
  family's repository is read, never changed, by any task before the
  release (FR-008 is that family's work after it).
- The scope is the runtime's word. The state, storage and OS builder
  class words are specification 009's (decision D1).
- Every golden stays unmoved (FR-007); a moved file is read one by one,
  never accepted whole.
- Versions move only their third number. After a change to a package's
  version, run `just init`.
- No test asserts a sentence (Constitution IX): assert the query a
  block gives, which plugin's part answered, what was emitted, and the
  names a line must carry.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test`. Do not edit the tree while they
  run.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | On `feature/006-qualified-runtime-type`, started 2026-11-29 from `feature/spec-006-wording` at `754d312f` (the plan's commit, itself on `develop` at `70796cd8`; that branch is not yet merged). The shared tree: three peer sessions, all idle; the reflog showed only this session's moves; the workspace file backed up and unchanged after the checkout. |
| T002 | `just init` exit 0; `just test` exit 0 before any change: lint clean, REUSE compliant, the type check 0 errors, 2,554 passed and 23 skipped, every isolated run `0 skipped` (core 380, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41). The Today column re-measured: 18 packages, 51,152 source lines, 45,623 test lines, 2,577 tests, goldens 101 and 32. |
| T003 | Reproduced read-only (a scratch script over two copies of the core fixture with the test kit's double): written `test-double`, 0 validation errors; written `testing/test-double`, 1: `OS builder 'base-10' on runtime here (testing/test-double): no image source: the image-source catalog has no \`testing/test-double\` block for family 'alma-linux' 10 ...`. `ImageSourceCatalog.block` read `entry.block(runtime_type)`, the word as written. |
| T004, T005, T008, T009, T014, T016, T018 | Written first, run on the unchanged code (2026-11-29): 11 failed and 2 errored of the new and extended tests, each for the defect: the qualified word read no block; the two shared-word runtimes collided (the ERROR line said, neither block used); the tree's bare and qualified keys did not answer a qualified word; no `unread_tree_keys`; the core fixture qualified refused its entry; the qualified shared fixture's run refused 3 entries (`basic-rh-10`, `my-deb-12` on `aws-runtime/aws`, `rh10-container` on `docker-runtime/docker`); the bootstrap case found no runtime written `beta-plugin/beta`. |
| T006 | `ImageSourceCatalog._runtime_named` resolves a written word to the one installed runtime it names (`_names_the_same`, and a qualified word's namespace must be the class's own); `block` reads that runtime's own part (`_part`, cached per runtime) under its bare word while it is declared, and the tree's entries under `_keys`; a word naming none keeps the exact lookup. `merge_entries` says no ERROR for two runtimes of one bare word each giving their own block (`_each_owns`). Docstrings of the module, `merge_entries` and `block` rewritten. |
| T007 | The catalog, golden and core-golden tests passed with the change; the type check 0 errors. |
| T010 | `stand_in_types` returns the words the registry lists the stand-ins by; `stand_in_runtime_type` reads a named stand-in by `_names_the_same` and returns the listed word (a name naming two is refused, naming both). `packages/base/tests/test_stand_in_choice.py` and `packages/system/tests/test_stand_in_command.py` pass unchanged. |
| T011 | `bootstrap/facts.py`: `_type_words` (a written word and its name part); `runtimes_of_type` and `first_runtime_name` match through it. The case in `tests/test_bootstrap.py`: `beta-plugin/beta` found by `beta`, not by `beta-plugin`, and preferred by `prefer=("beta",)` over an earlier runtime. |
| T012 | `runtime_type()`'s docstring: the word as written, which the catalog resolves. |
| T013 | Quickstart steps 1, 3, 4 and 5 passed (34, 4, 2, 20). The refusal for an entry with no source at all is unchanged (`check_image_sources` untouched there). |
| T015 | The tree's layer answers under the runtime's bare word, then `<namespace>/<word>` for its namespaces (the listed word's and `namespace_of_class`), landing key by key; another namespace's key is not read. |
| T016 | `check_image_sources` says one WARNING per `unread_tree_keys()` entry, naming the family, the key and the installed runtime words; the test adds `awz` to the shared fixture's `debian` entry: one line, nothing refused. |
| T017 | T014's and T016's tests pass; the type check 0 errors. |
| T018 | `packages/system/tests/test_qualified_runtime_words.py`, 3 cases: `one/rt` and `two/rt` each read their own plugin's block (both orders), validation clean; the bare `rt` refused naming both forms. **Found while implementing**: the first case could not load before the catalog was reached, because `config_loader` found a model's builder by its class's bare word (`get_builder_for_model(csis_name())`), which two plugins sharing it make ambiguous. Mended in `packages/engine/src/cs_image_system/engine/config_loader.py`: on `AmbiguousTypeError` it asks by the class's qualified word (`namespace_of_class`). Research R2 had not listed it, since no test loaded two plugins of one bare word. |
| T019 | 3 passed. |
| T020 | `docs/CONFIGURATION.md` 5a: the merge paragraph (a runtime's blocks from its own part, either form), the `sources` row (the bare key, the qualified key landing on it, the WARNING for a key no runtime reads), the stack's steps 1 and 2. |
| T021 | `packages/base/README.md`, Image sources: the collision sentence (two runtimes of one bare word are no collision) and the stand-in (named by its listed word, bare or qualified; `unread_tree_keys`). |
| T022 | Dated notes in `specs/005-relocate-gcp-provider/plan.md` and T028's record row in its `tasks.md`. |
| T023 | `BUMPVERSION_ALLOW_DIRTY=true just sdk-bump kit last`: the kit 0.2.4 -> 0.2.5, every exact pin with it, `uv.lock`; `just init` exit 0; `just surface-check` exit 0. The kit's ranges in the docker family and the Terraform libraries (`>=0.2.4,<0.3`) need no move. |
| T024 | The documentation tests 137 passed; `just lint` clean. A wrap-aware search of 773 tracked files outside `specs/`, `ATTIC/` and `docs/history/` for a block keyed by the word as written, an exact-key lookup, a silently unread key or a qualified word failing: only true statements left (a plugin's part keys its blocks by its own bare word). The first full run found two of the change's own: provider words (`docker`, `aws`) in two new core docstrings (`test_core_names_no_runtime`), now `rt` and `some-plugin/rt`; and a new private name `_resolved` that the docker and POSIX identity plugins also use for methods of their own, which the surface test read as a reach into the kit (`test_plugins_keep_to_the_surface`), now `_runtime_named`. |
| T025 | Actual column written in `plan.md`: 18 packages; source +125 (over the range: about 50 docstring lines, and the loader's fix of T018), tests lines +354, tests +12, goldens unchanged. *Corrected 2026-11-30 (T042)*: measured before the convergence runs; the plan's Actual column now holds the figures at the branch's end. |
| T026 | Steps 1 to 5: 34, 3, 4, 2 and 20 passed; step 6: `0`; step 7: `just test` exit 0 on 2026-11-30, lint clean, REUSE compliant, the type check 0 errors, 2,566 passed and 23 skipped, every isolated run `0 skipped` (core 384, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `git status --short tests/fixtures` empty. The quickstart's step 8 brought up to date with D2 (TestPyPI, `<version>`, kit 0.2.5). |
| T027 | `/speckit-converge 006` on 2026-11-30, by an independent read-only reviewer, each finding checked in the files: no critical or high gap, no constitution MUST broken; ten smaller ones appended as T032 to T041 (commit `1d406ea1`). All ten done the same day (below). |
| T032 | `packages/base/tests/test_stand_in_choice.py`: a qualified name for a stand-in listed bare gives its listed word; two stand-ins of one bare word (`one/rt`, `two/rt`) each found by their qualified name, with and without the registry's namespaces; the bare `rt` refused naming both. The factory's cases (`stand_in_target_factory`) are in `tests/test_mod_tests.py`, since the kit's tests may import nothing of the engine (`test_the_kits_tests_import_nothing_of_the_engine` refused the first placement). Run against the rule from before spec 006 (`754d312f`), each case fails. |
| T033 | `tests/test_image_sources.py::test_a_qualified_runtime_with_no_source_is_refused_naming_its_word_as_written`: the shared fixture's AWS runtime written `aws-runtime/aws`, an OS builder of a family no layer knows: one refusal, naming the entry, the runtime and `aws-runtime/aws` as written. It passes on the code before too: the behaviour held, the test was missing. |
| T034 | `image_sources.py`: one rule, `_names_runtime`, for the catalog's lookups and the stand-in (Principle VIII), with `registry_namespaces(reg)`; `stand_in_runtime_type` and `stand_in_target_factory` take `namespaces=`, passed by every caller that has a registry (`stand_in_block`, `check_image_sources`, the CLI's `test-mods`, `run_mod_tests`). A `--stand-in` of a namespace that is not the stand-in's (`nobody/docker`, `aws-runtime/docker`) is refused as one that cannot serve, naming the one that can. Tests in `test_stand_in_choice.py` and `tests/test_image_sources.py`; against the old rule they did not raise. |
| T035 | `registry_namespaces` reads every key of the registry's table that holds the class, so a class two plugins carry answers under both qualified forms and neither tree key is reported unread. `tests/test_image_sources.py::test_a_runtime_class_two_plugins_carry_is_read_under_either_qualified_form` (a real `Registry`, one class under `one` and `two`): fails against the old `namespace_of_class` (only the smallest kept). Not done: `set_declared` still reads a word by `_names_the_same` without the namespace check; harmless, since `block` resolves through the stricter rule and the load refuses such a word. |
| T036 | `docs/CONFIGURATION.md` 5a: the merge paragraph now says what is read from where: what a family IS from the merge of the declared runtimes' parts (every installed one's with no tree loaded); a runtime's blocks from its own part while the tree declares it or it is the stand-in; the tree's entries landing on those. The module docstring of `image_sources.py` the same. |
| T037 | Research R13, dated note: two contract docstrings are left on purpose (`FactsProtocol.runtimes_of_type` in `bootstrap.py`, `local_test_target` in `runtime.py`): both stay true and the contract does not change; `docs/PLUGINS.md`'s line on `local_test_target()` stays true for the same reason. |
| T038 | `mod_tests.py`'s module docstring and `packages/docker-plugin/README.md`: the stand-in's block is the stand-in runtime's, named by the word the registry lists it by. |
| T039 | `config_loader.py` added to the plan's source tree; research R2's note says the loader's fallback is reached by every builder kind, tested only for runtimes; a dated note in `specs/009-qualified-builder-words/spec.md` says the same and changes no requirement. |
| T040 | `spec.md`: the branch line names the branch as created (2026-11-29 at `754d312f`); the status line's stale tail is gone; counts brought up to date with this record. |
| T041 | The validate test now asserts exactly one unread-key WARNING over the whole check, naming `awz` and `debian`, none for the fixture's valid `aws` key; a rule that also flagged valid keys fails it (two lines). |
| T032 to T041, the proof | A workflow ran them in two streams (code; documents), each read by an adversarial reviewer and its findings fixed; then by hand: `run_mod_tests` asks the factory once with the registry's namespaces (`tests/test_mod_tests.py`'s stand-ins take `**kw`). `just test` on 2026-11-30: the first run failed one test (the kit's tests imported the engine, above); after the move, exit 0: lint clean, REUSE compliant, the type check 0 errors, 2,586 passed and 23 skipped, every isolated run `0 skipped` (core 394, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `tests/fixtures` unchanged. |
| T042 | Re-measured at the end of the second convergence's work by the plan's method: 18 packages, source 51,361 (+209), test lines 46,261 (+638), tests 2,616 (+39), goldens unchanged. The Actual column rewritten with a reason for each figure past its range; T025's record corrected. |
| T043 | `packages/base/README.md`, Image sources: what a family IS is read from the merge; a runtime's blocks from its own part, the tree's blocks landing on those (CONFIGURATION 5a the reference). `docs/PLUGINS.md`, `image_source_entries()`: the core reads what a family IS from the merge, and a runtime's own blocks from its own part. |
| T044 | `tests/test_image_sources.py`: the qualified refusal (T033) now on the shared fixture's docker runtime written `docker-runtime/docker`, an OS builder of a family no layer knows; the unread-key warning test on a tree entry with `docker`, `docker-runtime/docker` and the typo `dockr`, exactly one line, naming `dockr` and an installed word. Neither needs the AWS family. Each fails against a reverted rule (a scratch pytest plugin, the repository untouched). |
| T045 | One test per caller that passes the registry's namespaces: `tests/test_mod_tests.py` through `run_mod_tests` (`nobody/docker` refused, `docker-runtime/docker` served), `packages/system/tests/test_stand_in_command.py` through the CLI's `test-mods` on the core fixture (`nobody/test-double` exits 1 before any test), `tests/test_image_sources.py` through `check_image_sources` with the catalog's named stand-in. Each fails when `namespaces=` is dropped at its own call site. Beside it, by hand: `validate` now logs a named stand-in's own refusal (`stand-in: <name> cannot serve; ...`) instead of 'more than one installed runtime can serve'. |
| T046 | `bootstrap/facts.py` `_type_words` reads the name part with the kit's `bare_name` (a pure function; the module still loads no registry). A case in `tests/test_bootstrap.py`: `one/two/beta` is not a runtime of type `beta`; it failed before the change. |
| T047 | `registry_namespaces` counts only keys of the runtime classifications, declared once as `RUNTIME_CLASSIFICATIONS` in `packages/base/src/cs_image_system/base/registry.py` and read by `runtime_builder_classes()`, the catalog and the engine's loader (the reviewer found the set written three times). Test on a real `Registry`, one class as a container runtime in `one` and as an instance builder in `other`: `other/rt` reads no block, is an unread tree key, and is refused as a stand-in; it failed before. `just surface-check` exit 0. |
| T048 | The plan's Principle X list names the docker README, `mod_tests.py`'s docstring and PLUGINS.md; its source tree names `engine/mod_tests.py`, `system/cli.py`, `registry.py`, `loader.py` and the tests the branch changed. |
| T042 to T048, the proof | A workflow ran T043 to T048 in two streams (code; documents), each read by an adversarial reviewer and its findings fixed. `just test` on 2026-11-30, exit 0: lint clean, REUSE compliant, the type check 0 errors, 2,593 passed and 23 skipped, every isolated run `0 skipped` (core 396, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `tests/fixtures` unchanged. |
| T049 | `registry.py` `_names_under` reads several classifications as one table; `runtime_builder_classes()` lists through it, so a bare word runtimes of two runtime classifications share is listed by each qualified word (before, the second overwrote the first); every other listing unchanged, the signature unchanged, off the kit's surface. Tests: `packages/base/tests/test_registry.py` (the listing, each word resolving to its class) and `tests/test_image_sources.py` (a cloud `one/rt` and a container `two/rt`: each qualified word reads its own release and tree block, neither tree key unread, each a stand-in, the bare `rt` refused naming both); both failed before. Left, and said in `_names_under`'s docstring: two different classes ONE namespace holds under one name in two runtime classifications still share one qualified form (no plugin does this); and a reader by a bare word (`tf-s3-state`'s `runtime_classes.get(...)`) gets nothing for a shared word, as within one classification already. |
| T050 | The plan's source tree names `registry.py`, `loader.py` and `packages/base/tests/test_registry.py`; the spec 012 line is annotated as changed by the tasks' commit `754d312f`, before the branch. |
| T051 | The prose anchors are gone from the named tests (`installed:`, `mod-test stand-in: OS builder`, `(docker)`, `stand-in: test-double`, `docker:`): they assert the words a line carries (`_words` in `tests/test_image_sources.py`), and each should-fail case first asserts its lines are there. Shown both ways with scratch pytest plugins: reworded messages pass; broken behaviour fails. |
| T052 | CONFIGURATION 5a step 2: the tree's generic entry, then the entry naming the version; within one entry the bare key, then the qualified keys, one per namespace; each landing key by key. |
| T053 | `block`'s docstring: the runtime's own part is read when the tree declares it, and when nothing is declared; a word naming no installed runtime, or more than one, is looked up as written. |
| T054 | `data-model.md` and `contracts/image-source-keys.md` corrected in place with dated notes: a runtime's namespaces are every one the registry holds its class under as a runtime (`registry_namespaces`, `RUNTIME_CLASSIFICATIONS`); the stand-in's name read by `_names_runtime`; `stand_in_runtime_type(classes, named=None, *, namespaces=None)`; functions named instead of line numbers. |
| T055 | The plan's Technical Context says 18 packages. |
| T049 to T055, the proof | A workflow ran them in two streams, each read by an adversarial reviewer and its findings fixed (all wording or records). `just test` on 2026-11-30, exit 0: lint clean, REUSE compliant, the type check 0 errors, `just surface-check` exit 0, 2,595 passed and 23 skipped, every isolated run `0 skipped` (core 397, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `tests/fixtures` unchanged. The plan's Actual column brought to the end: source 51,376 (+224), test lines 46,350 (+727), tests 2,618 (+41). |
| T056 | `_each_owns` requires two different parts, so one runtime's own part that gives a family's block twice, differently, is again the collision `merge_entries` names (it was before this specification); `merge_entries`' docstring says so. `tests/test_image_sources.py::test_one_runtimes_own_part_that_gives_a_familys_block_twice_differently_is_a_collision` (listed bare and qualified): the block unused, the ERROR line carrying the runtime, the family and the word; it failed before (no line). |
| T057 | `_stand_ins` counts each stand-in class once, by the first of its listed words sorted, the one place that word is chosen; `stand_in_types` and `stand_in_runtime_type` read it, and either word of a class names it. `_namespaces_of` returns the namespaces sorted, so a class two plugins carry reads one query from the tree whichever qualified form is written. Tests on a real `Registry` in `tests/test_image_sources.py` and `packages/base/tests/test_stand_in_choice.py` (serves alone with none named; named by either word; beside a second stand-in, two and refused unnamed); each failed before. `data-model.md`, the contract §2 and research R7 say the same. |
| T058 | The contract §4: a runtime whose `type` is the word, or `<namespace>/<word>` with the name part read by `bare_name` (`one/two/beta` is not of type `beta`). Seen beside it, not this specification's: spec 009's contract (`recorded-builder-words.md`) words a state backend's match as `<anything>/kind`, for 009 to settle. |
| T056 to T058, the proof | A workflow ran them in two streams, each read by an adversarial reviewer; its findings outside the streams' files (the data model, the contract §2, R7) done by hand. `just test` on 2026-11-30, exit 0: lint clean, REUSE compliant, the type check 0 errors, 2,603 passed and 23 skipped, every isolated run `0 skipped` (core 402, the kit alone 2, the roots high and low 8 each, the collectors 37, docker high 66, high outside the workspace 66, low 41), `tests/fixtures` unchanged. The plan's Actual column at the end: source 51,396 (+244), test lines 46,464 (+841), tests 2,626 (+49). |
| T028 | 2026-11-30: four convergence runs, each by an independent read-only reviewer, appended 27 tasks (T032 to T058), every one done the same day, which meets the definition of done's convergence condition; the operator chose to merge after the fourth. The status line and row 006 say so; the full proof was not run for the merge (the release can carry it with `--full`). |
| T029 | 2026-12-02: **0.1.15.dev1** (release commit `410aab5b`, tag `v0.1.15.dev1`, the ranges back in `c016c9df`), cut 2026-12-02 with `just release-take patch --full`: the full proof passed (12 legs ran, none excluded; `test-mods` re-ran every modification, 5 tested, 0 skipped, 0 failed); it carried this specification (squash `0d26aee8`) and the kit at 0.2.5. Publish passed; `just release-watch 0.1.15.dev1`: every run passed, after one job each of the tag's and `main`'s CI was rerun by hand (the TestPyPI race that specification 015 has since cured) |
| T030 | 2026-12-02: the reference took it as `Take 0.1.15.dev1` (`2ecc4ad`; its modification-test evidence `243f665`), `develop` pushed, `main` not, on the third try of its install (the same race); `just config-drift` with the installed release (`CSIS=$HOME/.local/bin/cs-image-system`) exit 0, "the committed emission is current with the configuration"; it took 0.1.16.dev1 after, its drift check current again |
| T031 | 2026-12-03, in the Google Cloud family's repository: `tests/pipeline/test_qualified_words.py` gained `test_a_whole_run_with_qualified_words_emits_the_bare_golden`, a whole stubbed run of the family's fixture with the runtime and instance words (`gcloud-runtime/gcloud`, `tf-gcp/tofu-gce`) written qualified, asserting the family's bare golden file for file; written first, it failed on the system the lock then held (0.1.12, validation refusing the qualified tree); its docstring says the words run whole, not only load. To run on the fix, the workspace's pins on the system moved to `>=0.1.15.dev1` (with `just lock-upgrade` new), and the family's golden took three lines the newer system writes (two comments saying the group ids are literal, spec 010, and the user-data hash after them), read one by one. Merged as `674d63d` (its CI passed). **Released as the family's 0.2.2** (`release 0.2.2`, `51fd5e3`, tag `v0.2.2`), its full-test passing (172, and 31 at the low end of the SDK ranges), published by the tag's push (trusted publishing, nothing uploaded from the machine): its tag CI, Publish and develop CI passed at their first attempt, and `index-knows --installable` answers yes for all three packages at 0.2.2 (FR-008: the family's next release carries it) |
| T059 | 2026-12-03: the Google Cloud family's tag `v0.2.2` has a GitHub release (https://github.com/infrastructurebuilder/cs-image-system-google-cloud/releases/tag/v0.2.2) saying that the qualified runtime word, and from specification 009 every builder word, now runs whole and emits what the bare words do, and that it needs cs-image-system 0.1.15.dev1 or later; it also states 009's T032 ask |
| T060 | 2026-12-03: `spec.md`'s Status line and row 006 of `specs/README.md` say 60 of 60 tasks and six converge runs, every task they appended done |

---

## Phase 1: Setup

**Purpose**: the before-state, and the defect reproduced on today's tree.

- [X] T001 Confirm the checkout is on `feature/006-qualified-runtime-type` with no change but this specification's files; read the shared tree first (the agents' list, `git reflog -5`); record the commit the branch started at
- [X] T002 Run `just init`, then `just test` to a log, before any change; record lint, the type check's error count, the tests passed and skipped, and each isolated run's line. Re-take the plan's measures by its method and write them as the "Today" column of record, replacing the figures of `35446e3f`
- [X] T003 Reproduce research R1 on today's tree, read-only: the core fixture with its runtime written `testing/test-double` (a copy under the session scratchpad), validated with `uv run --no-sync cs-image-system --root-dir <copy> validate`: record the image-source refusal it gives today, and that the bare word validates. Also confirm by search that `ImageSourceCatalog.block` in `packages/base/src/cs_image_system/base/image_sources.py` still reads `entry.block(runtime_type)` under the written word

---

## Phase 2: Foundational (the catalog's rule)

**Purpose**: the catalog resolves the word it is asked for to the one
installed runtime it names, and reads that runtime's own part (research
R3, R4). Every story needs it.

### Tests first (each fails before T006)

- [X] T004 In `tests/test_image_sources.py`, beside `test_where_two_plugins_share_a_runtime_word_the_qualified_word_reads_its_own_part`: a catalog asked for a block under a runtime's qualified word gives the same query as under its bare word, for each installed runtime type (FR-001; data-model.md); a word that names no installed runtime keeps today's exact lookup (R3). Run it: record that the qualified case fails
- [X] T005 In `tests/test_image_sources.py`: two runtimes that share a bare word, each shipping a block for it, each asked by its qualified word, each answer from their own part and never the other's (FR-003, R4); and the merge says no collision line for that pair, while it still says one for a block a part gives for another runtime's type. Run it: record what fails

### Implementation

- [X] T006 In `packages/base/src/cs_image_system/base/image_sources.py`: `ImageSourceCatalog.block` resolves `runtime_type` to the one installed runtime class it names (`_names_the_same` over the classes the registry lists, the rule `set_declared` uses), and reads that runtime's blocks from its own part under its bare word (`csis_name()`), from no other part; a word naming no installed runtime keeps the exact lookup (R3, R4). What a family is stays the merge of the declared parts. `merge_entries` drops its collision line for two runtimes of one bare word that each own their block. Update the module docstring and those of `merge_entries` and `block`
- [X] T007 Checkpoint: T004 and T005 pass; `just typecheck` 0 errors; `just test-one tests/test_image_sources.py tests/test_golden.py packages/system/tests/test_core_golden.py -q` passes (no golden moved, R4's argument)

---

## Phase 3: User Story 1 - A qualified runtime word validates, bakes and emits as the bare word does (Priority: P1) 🎯 MVP

**Goal**: a tree that writes its runtimes qualified validates, finds its
vendor images and emits what the bare tree emits.

**Independent Test**: quickstart steps 3 and 4, the core fixture and the
shared fixture with their runtimes written qualified, each emitting its
bare golden file for file.

### Tests first (each fails before Phase 2's implementation, and passes after)

- [X] T008 [P] [US1] In `packages/system/tests/test_core_golden.py`, one case: the core fixture with its runtime written `testing/test-double` validates with no image-source refusal and emits the core golden file for file (stories 1 and 2, FR-005, with no provider; R10). Record that it failed on the tree before T006
- [X] T009 [P] [US1] In `tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py`, extend the rewrite to `runtime_builders[].type`, so every runtime of the shared fixture is written qualified too: it validates and emits the golden file for file (SC-001, SC-002, story 1 scenario 3; R10). Record that it failed before T006

### Implementation

- [X] T010 [US1] In `packages/base/src/cs_image_system/base/image_sources.py`: `stand_in_types` returns the words the registry lists the stand-in runtimes by (the keys of the runtime classes it is given), not their `csis_name()`, and `stand_in_runtime_type` reads a named stand-in (`--stand-in`) by the same rule as any word, so `docker` and `docker-runtime/docker` both name the docker family's runtime (R7; the spec's edge case on the stand-in)
- [X] T011 [US1] In `packages/engine/src/cs_image_system/engine/bootstrap/facts.py`: `runtimes_of_type` and `first_runtime_name` (the functions and the `Facts` methods) match a written runtime word that equals the section's word or whose name part does; `declared_classes` and the two state-backend lookups are left as they are (R8; D1). Test it in `tests/test_bootstrap.py`: a runtime written qualified is found by its section's word
- [X] T012 [US1] Correct the docstring of `runtime_type()` in `packages/base/src/cs_image_system/base/models/os_builder_runtime_config.py` (R13)
- [X] T013 [US1] Checkpoint (quickstart steps 1, 3, 4 and 5): `just test-one tests/test_image_sources.py packages/system/tests/test_core_golden.py tests/test_a_qualified_tree_emits_what_the_bare_tree_emits.py tests/test_bootstrap.py -q` passes; `just typecheck` 0 errors; the refusal for a runtime with no image source at all still comes, naming the type as written (FR-006, R9)

**Checkpoint**: Story 1 holds.

---

## Phase 4: User Story 2 - A tree's own image sources answer either form (Priority: P2)

**Goal**: a tree's own block under the bare word, or under a qualified
key of the runtime's own namespace, applies to a runtime written either
way; a key naming no installed runtime is named, not ignored.

**Independent Test**: a tree with its own block for a runtime type, the
runtime written qualified: the tree's block applies.

- [X] T014 [P] [US2] In `tests/test_image_sources.py`: a tree block under the bare word applies to a runtime written qualified; a tree block under a qualified key `<namespace>/<word>` of the runtime's own namespace applies to it written bare, landing on the bare key's block key by key; a qualified key of another namespace does not apply (R5; contracts/image-source-keys.md). Run it: record what fails
- [X] T015 [US2] In `packages/base/src/cs_image_system/base/image_sources.py`: the tree's layer answers, for the runtime a word resolves to, under its bare word and then under a qualified key whose namespace is the runtime's own (the registry's `namespace_of_class`), landing key by key (R5)
- [X] T016 [US2] In `packages/engine/src/cs_image_system/engine/commands/validate.py`, `check_image_sources`: one WARNING line per tree key that names no installed runtime type, carrying the family, the key and the installed runtime words; not a refusal (R6, FR-004). Test it in `tests/test_image_sources.py` or beside the validate tests: the line names the key and the family, and validation still passes
- [X] T017 [US2] Checkpoint: T014 and T016's tests pass; `just typecheck` 0 errors

---

## Phase 5: User Story 3 - Two plugins, one bare runtime word (Priority: P3)

**Goal**: two runtimes of one bare word from two plugins, each written
by its qualified word, each get their own plugin's image sources.

**Independent Test**: quickstart step 2.

- [X] T018 [US3] Create `packages/system/tests/test_qualified_runtime_words.py` (SPDX header as its neighbours): two stand-in runtime plugins in the test (built on the test kit's double runtime, no provider, R10) that both register the bare word `rt` and each ship a block for it; a tree declaring `one/rt` and `two/rt` loads, and each runtime's query comes from its own plugin's block (story 3 scenario 1, SC-003); the same plugins with a tree writing the bare `rt` are refused as ambiguous, the refusal naming both qualified forms (scenario 2). Run it: record that scenario 1 fails before T006 and passes after
- [X] T019 [US3] Checkpoint: `just test-one packages/system/tests/test_qualified_runtime_words.py -q` passes

---

## Phase 6: Polish & Cross-Cutting Concerns

**Purpose**: what the change makes false (research R13), the version,
the records and the proof.

- [X] T020 [P] Correct `docs/CONFIGURATION.md` section 5a: the `sources` row, "The stack" step 1 and the merge paragraph say that a runtime written either way reads its own plugin's blocks, that a tree's key is the bare word or a qualified key of the runtime's own namespace, and that a key naming no installed runtime is a warning (R13)
- [X] T021 [P] Correct `packages/base/README.md`, "Image sources": the collision sentence and the stand-in's block (R13)
- [X] T022 [P] Add a dated note to specification 005's records (`specs/005-relocate-gcp-provider/plan.md` near line 47 and the T028 row of its `tasks.md`) that this specification mends the defect its test found
- [X] T023 Move the kit's version by its third number: `just sdk-bump kit last` (with `BUMPVERSION_ALLOW_DIRTY=true` if the tree holds the work), which moves every exact pin on it; `uv lock`; `just init`; `just surface-check` exits 0 (the catalog is not on the surface, R12)
- [X] T024 Run the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint`; search the tree, with line wraps undone, for statements that the catalog keys only the exact written word or that a tree key naming no runtime is silently ignored, and record that nothing outside `specs/`, `ATTIC/` and `docs/history/` still says so
- [X] T025 Measure the budget again by the plan's method and write an "Actual" column in `specs/006-qualified-runtime-type/plan.md`, with a reason for any figure outside its range
- [X] T026 Walk quickstart steps 1 to 7 and record each result; step 6 confirms no golden moved, step 7 is `just test` to a log
- [X] T027 Run `/speckit-converge 006`; complete any task it appends, and record what it found
- [X] T028 Bring the specification's own files up to date: the status line of `specs/006-qualified-runtime-type/spec.md` and the row for 006 in `specs/README.md`, with the date
- [X] T029 **RELEASE** (the operator's; decision D2, taken 2026-11-29: the next release of this repository after the merge, on TestPyPI): the release that carries the fix. Record the version, the kit's version it carries, and its runs
- [X] T030 In the reference configuration (the operator's): take T029's release and run `just config-drift`; record the take and its exit
- [X] T031 In the Google Cloud family's repository (the operator's, after T029; FR-008, R11, D2): its `tests/pipeline/test_qualified_words.py` gains a whole dry run with the runtime and instance words written qualified, emitting its bare emission file for file, its docstring no longer saying it proves only the load; its next release says so. Record the commit and the release

---

## Dependencies & Execution Order

- **Phase 1** first; T003 shows the defect on today's tree.
- **Phase 2** (the catalog's rule) blocks every story.
- **US1** (Phase 3) then **US2** (Phase 4): both edit
  `image_sources.py`, so they run in order. **US3** (Phase 5) needs
  only Phase 2.
- **Phase 6**: T020 to T022 after the stories; T023 before T026;
  T026 after everything before it; T027 after T026; T029 needs the
  merge, T030 and T031 need T029.

## Parallel Opportunities

- T008 and T009 (two files).
- T018 beside Phase 4 once Phase 2 is done.
- T020, T021 and T022 (different files).

## Implementation Strategy

- **MVP**: Phases 1 to 3: a qualified runtime word validates and emits
  as the bare word does.
- Then US2 (the tree's own layer) and US3 (two plugins, one word), the
  statements, the version, the proof, convergence, and the release and
  the Google Cloud family's follow-up, which are the operator's.

---

## Phase 7: Convergence

Appended by `/speckit-converge 006` on 2026-11-30 (an independent read-only reviewer, each finding verified in the files before it was appended).

- [X] T032 Add tests of the stand-in's new rule in `packages/base/tests/test_stand_in_choice.py`: `stand_in_runtime_type` given a qualified name (`<namespace>/<word>`) for a stand-in the registry lists bare returns the listed word; two stand-ins that share one bare word, listed `one/rt` and `two/rt`, are each found by their qualified name and by `stand_in_target_factory` in `packages/engine/src/cs_image_system/engine/mod_tests.py`, and the bare `rt` is refused naming both; each case fails on the old exact `csis_name()` rule per research R7 and the spec's edge case on the stand-in (partial)
- [X] T033 Add a case to `tests/test_image_sources.py`: a runtime written qualified (`aws-runtime/aws`) whose OS builder entry has no source in any layer is refused by `check_image_sources`, and the refusal carries the qualified word as written (assert the name the line must carry, not the sentence) per FR-006 and the edge cases on messages (partial)
- [X] T034 Give `stand_in_runtime_type` in `packages/base/src/cs_image_system/base/image_sources.py` the namespace check `ImageSourceCatalog._runtime_named` applies, so a `--stand-in` naming a namespace that is not the stand-in's (`nobody/docker`, `aws-runtime/docker`) is refused as one that cannot serve; the function takes the registry's namespaces where its caller has them (the callers in `validate.py`, `mod_tests.py` and the system CLI pass the registry's classes); test it beside T032 per research R7 and the edge case on a namespace that is not the runtime's (contradicts)
- [X] T035 Let `ImageSourceCatalog._namespaces` take every namespace the registry holds a runtime class under (its `registration_keys` whose model is that class), not only the smallest `namespace_of_class` keeps, so a class two plugins carry is read under either qualified form and neither form's tree key is reported unread; test it in `tests/test_image_sources.py` with one class registered under two namespaces per FR-001 and FR-002 (partial)
- [X] T036 Correct `docs/CONFIGURATION.md` section 5a's merge paragraph: the sentence that the release catalog "carries a block for a runtime type exactly when that runtime's plugin is installed, whether or not the tree declares a runtime of that type" (a runtime's blocks are read when the tree declares it, or when it is the stand-in), and "the tree's file extends or overrides the merged catalog" (for blocks, it lands on the runtime's own part); the same in the module docstring of `image_sources.py` ("override the merged catalog") per plan Principle X and Constitution X (partial)
- [X] T037 Record in `specs/006-qualified-runtime-type/research.md` R13 that the contract's `FactsProtocol.runtimes_of_type` docstring (`packages/contract/src/cs_image_system/contract/bootstrap.py`) is left as it is: it stays true (a runtime written `<namespace>/<word>` is one declared with that type word), and the spec's assumption is that the contract does not change per Constitution X (partial)
- [X] T038 Align the stand-in's description in the module docstring of `packages/engine/src/cs_image_system/engine/mod_tests.py` ("the image-source catalog's block keyed by that runtime's type") and in `packages/docker-plugin/README.md` ("keyed by this runtime's type") with the base README's corrected wording (the block of the stand-in runtime, named by the word the registry lists it by) per Constitution X (partial)
- [X] T039 Add `packages/engine/src/cs_image_system/engine/config_loader.py` to the plan's source tree in `specs/006-qualified-runtime-type/plan.md`, and note in research R2 and in `specs/009-qualified-builder-words/spec.md` (a dated note) that the loader's fallback to a class's qualified word when its bare word is ambiguous already serves every builder kind, not only runtimes, and is tested only for runtimes per plan: Project Structure and decision D1 (unrequested)
- [X] T040 Make `spec.md` say one thing about its state: line 5's branch ("to be created from `develop` when implementation starts") names the branch as it is, and the status line loses "nothing is implemented yet", when T028 rewrites it per definition of done 6 (contradicts)
- [X] T041 Tighten `test_validate_names_a_tree_key_no_runtime_reads_and_refuses_nothing_for_it` in `tests/test_image_sources.py`: assert that exactly one unread-key WARNING is said over the shared fixture with `awz` added (no line for its valid `aws` key) on the real registry, so a namespace rule that flagged valid keys would fail it per FR-004 and research R6 (partial)

## Phase 8: Convergence

Appended by the second `/speckit-converge 006` on 2026-11-30 (an independent read-only reviewer at `4e58b696`, each finding verified in the files before it was appended).

- [X] T042 Re-measure the budget at the branch's head by the plan's method (source 51,341, test lines 46,153, tests 2,609 when read) and rewrite the Actual column of `specs/006-qualified-runtime-type/plan.md` with a reason for each figure past its range (Phase 7's `registry_namespaces`, the stand-in's one rule and its callers, about twenty more tests); correct T025's record, which measured before Phase 7 per Constitution VII and plan: Budget (contradicts)
- [X] T043 Correct `packages/base/README.md`, "Image sources" ("The tree's `image_sources:` entries land on the merged result by family and version"): what a family IS lands on the merge, a block lands on the runtime's own part; and say in `docs/PLUGINS.md`'s `image_source_entries()` paragraph that a runtime's blocks are read from its own part (the merge is what a family IS) per Constitution X and research R13 (contradicts)
- [X] T044 Take the AWS family out of the two tests that need it, as research R10 places every test of this specification: in `tests/test_image_sources.py`, `test_a_qualified_runtime_with_no_source_is_refused_naming_its_word_as_written` (T033) on the docker runtime (`docker-runtime/docker`) or the core fixture, and `test_validate_names_a_tree_key_no_runtime_reads_and_refuses_nothing_for_it` asserting an installed word that is not AWS, so both survive spec 007 per research R10 (contradicts)
- [X] T045 Guard the three callers that pass the registry's namespaces to the stand-in (`commands/validate.py` `check_image_sources`, `mod_tests.py` `run_mod_tests`, the system CLI's `test-mods`): a test through `run_mod_tests` or the CLI in which a stand-in named under a namespace that is not its own is refused, which fails if `namespaces=` is dropped at the call per Constitution IX and T034 (partial)
- [X] T046 Read the name part in `packages/engine/src/cs_image_system/engine/bootstrap/facts.py` `_type_words` with the kit's `bare_name` (`cs_image_system.base.registry`), not a second rule (`rpartition`), so the bootstrap interview and the registry agree on every word per Constitution VIII and research R8 (partial)
- [X] T047 Let `registry_namespaces` in `packages/base/src/cs_image_system/base/image_sources.py` count only the keys of the runtime classifications (`RUNTIME_BUILDER`, `CLOUD_BUILDER`, `CONTAINER_BUILDER`), as the registry resolves a runtime's word, so a namespace that holds the class under another classification is not taken as the runtime's; test it in `tests/test_image_sources.py` per FR-002, FR-004 and research R5 (partial)
- [X] T048 Add to `specs/006-qualified-runtime-type/plan.md` what the branch changed and the two lists do not name: `packages/docker-plugin/README.md` and the `mod_tests.py` module docstring under "Statements this change makes false"; `engine/mod_tests.py`, `system/cli.py`, `packages/base/tests/test_stand_in_choice.py`, `tests/test_mod_tests.py` and `packages/system/tests/test_stand_in_command.py` in the source tree per plan: Project Structure and Principle X (partial)

## Phase 9: Convergence

Appended by the third `/speckit-converge 006` on 2026-11-30 (an independent read-only reviewer at `2642cf8e`, each finding verified in the files before it was appended).

- [X] T049 List a bare runtime word that runtimes of two DIFFERENT runtime classifications share (a cloud runtime `one/rt` and a container runtime `two/rt`) by their qualified words in `Registry.runtime_builder_classes()` (`packages/base/src/cs_image_system/base/registry.py`), as `models_under` already does within one classification, so neither overwrites the other; test it with a real `Registry` holding such a pair: each qualified word reads its own block, neither tree key is reported unread, each is found as a stand-in per FR-003, SC-003, story 3 and FR-004 (partial)
- [X] T050 Make the plan's source tree (`specs/006-qualified-runtime-type/plan.md`) name `packages/base/src/cs_image_system/base/registry.py` (`RUNTIME_CLASSIFICATIONS`, `runtime_builder_classes`) and `packages/engine/src/cs_image_system/engine/loader.py` (its `RUNTIME_CLASSIFICATIONS` read from the kit's), as T048's record says it does, and drop or annotate the line naming `specs/012-narrowed-fields-without-ignores/spec.md`, which this branch did not change per T048 and plan: Project Structure (contradicts)
- [X] T051 Take message prose out of the new tests' assertions: in `tests/test_image_sources.py` the unread-key warning test (`partition("installed:")`) and the stand-in test (`startswith("mod-test stand-in: OS builder")`, `"(docker)"`), in `packages/system/tests/test_stand_in_command.py` (`f"stand-in: {double.DOUBLE}"`) and in `tests/test_mod_tests.py` (`detail.startswith("docker:")`): assert the names, keys and words a line must carry, never an anchor of prose, so a reworded message cannot pass a case that should fail per Constitution IX (contradicts)
- [X] T052 Say in `docs/CONFIGURATION.md` 5a, "The stack" step 2, the tree's landing order as the code does it: the tree's entries land generic, then the entry naming the version, and within one entry the bare key, then the qualified key per contracts/image-source-keys.md §1 and Constitution X (contradicts)
- [X] T053 Correct `ImageSourceCatalog.block`'s docstring in `packages/base/src/cs_image_system/base/image_sources.py` ("only while the configuration declares it"): the runtime's own part is also read when nothing is declared (no tree loaded, or one declaring no runtime) per Constitution X (contradicts)
- [X] T054 Bring the spec's design documents up to the rule the convergence runs settled: a dated note (or correction) in `specs/006-qualified-runtime-type/data-model.md` (a runtime's namespaces are every one the registry holds its class under as a runtime, `registry_namespaces`; the stand-in's name read by `_names_runtime`, the namespace checked; `_names_the_same`'s line numbers) and in `contracts/image-source-keys.md` §2 (`stand_in_runtime_type(classes, named=None, *, namespaces=None)`, `registry_namespaces`) per Constitution X (partial)
- [X] T055 Make `plan.md`'s Technical Context say 18 packages, as its Budget does per Constitution X (contradicts)

## Phase 10: Convergence

Appended by the fourth `/speckit-converge 006` on 2026-11-30 (an independent read-only reviewer at `855fe220`, each finding verified in the files before it was appended). No critical, high or medium gap.

- [X] T056 Make `_each_owns` in `packages/base/src/cs_image_system/base/image_sources.py` require two DIFFERENT parts (`first != second`), so one runtime's own part that gives one family's block twice, differently, is still the collision `merge_entries` names in an ERROR line, as it was before this specification; test it in `tests/test_image_sources.py` (one part, two entries of one family, two different blocks: the line names the runtime, the block is not used) per FR-004 and research R4 (unrequested)
- [X] T057 Count each stand-in class once in `stand_in_types` (`image_sources.py`): a class two plugins carry (listed `one/rt` and `three/rt`) is one stand-in, so with no `--stand-in` named it serves alone, not "can both serve"; and make the tree's keys for such a class land in one order whichever form the tree wrote (`_keys`); test both in `tests/test_image_sources.py` or `packages/base/tests/test_stand_in_choice.py` per the spec's edge case on the stand-in and FR-002 (partial)
- [X] T058 Correct `specs/006-qualified-runtime-type/contracts/image-source-keys.md` §4: a runtime whose `type` is `word`, or `<namespace>/word` with the name part read by the kit's `bare_name` (so `one/two/beta` is not of type `beta`), is a runtime of that type per T046 (contradicts)

---

## Phase 11: Convergence

- [X] T059 Give the Google Cloud family's 0.2.2 its release note (FR-008 "the family's next release MUST say so"; research R11): a GitHub release for tag `v0.2.2` in that repository saying that a configuration's qualified runtime word (and, from specification 009, every builder word) now runs whole and emits what the bare words do; record it under T031, and note it under 009's T032 too per FR-008, R11 (partial)

## Phase 12: Convergence

- [X] T060 Bring the records up to date: `spec.md`'s Status line and row 006 of `specs/README.md` (its State cell's "58 of 58") to the task count as it stands after this phase, and six converge runs (the fifth on 2026-12-03 appended T059, the sixth on 2026-12-03 appended T060), all done per plan: definition of done item 5, Constitution X (partial)
