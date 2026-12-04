# Tasks: Each provider's OpenTofu and state packages carry its provider's name

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/renamed-names.md](contracts/renamed-names.md),
[quickstart.md](quickstart.md)

**Tests**: requested. The two rules (the old prefix, the shared bare
words) are each tested first and seen to fail (plan, Constitution II and
IX); the renames are proven by both repositories' acceptance tests with
their goldens unmoved.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Paths are relative to the repository named in the task: **HERE** is
  this repository; **GCLOUD** is `../cs-image-system-google-cloud`;
  **OKTA** is `../cs-image-system-okta`; **REF** is
  `../cs-image-system-testconfig`.

## Working rules

- HERE's work is on `feature/016-rename-package-consistently` (plan
  `9d8251a3`). GCLOUD's is on a feature branch of the same name from its
  `develop` (at `51fd5e3`). OKTA's follow-up is on a feature branch of
  its own from its `develop`.
- **Nothing is published, pushed, merged, released or applied** by a
  task here except those marked **RELEASE** or **MERGE**, each the
  operator's word. Nothing is committed unless the operator asks.
- **REF is read-only** but for T038, and only with the operator's word.
- Moves use `git mv`, so history follows the files.
- No golden moves (SC-002): after every rename, `git status` shows
  nothing under HERE's `tests/fixtures/golden/` or GCLOUD's
  `tests/golden/`.
- No test asserts a sentence (Constitution IX): assert what is refused
  and the names a line carries.
- The bare type words do not change (FR-006); the modules inside the
  renamed import packages keep their file names (plan D3).
- Versions (plan D1): GCLOUD's three at 0.2.3; HERE's AWS two at the
  workspace version; the contract at 0.5.5; nothing else moves.
- Run Python as `uv run --no-sync python`; iterate with `just test-one`;
  the acceptance tests are `just test` in each repository. In GCLOUD,
  clean the PATH of HERE's virtual environment first
  (`export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v 'cs-image-system-3/.venv' | paste -sd: -)"; unset VIRTUAL_ENV`).

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| T001 | 2026-12-04: HERE on `feature/016-rename-package-consistently` at `42f7d5fc`, clean, then `develop` (`f4536ed7`, 008's records) merged in as `598ba263`; GCLOUD on `develop` at `51fd5e3`, clean, level with its origin; three peer sessions idle; each reflog shows only this session's commits |
| T002 | 2026-12-04, before any change: HERE's `just test` on `42f7d5fc` (the same tree but 016's documents; run for 008's T059 that morning): lint clean, pyright 0 errors, 2,810 passed, every isolated run `0 skipped`; GCLOUD's `just test` at `51fd5e3`: lint clean, pyright 0 errors, 172 passed (2 min 32 s); the Budget's Today column stands as measured |
| T003 | 2026-12-04: GCLOUD `git flow feature start 016-rename-package-consistently` (git-flow-next 2.1.0), from `develop` at `51fd5e3` |
| T004-T008 | 2026-12-04, GCLOUD on its branch, by a workflow (one implementer, an adversarial read-only reviewer, its three findings fixed): `packages/gcloud-tofu-plugin` (import `gcloud_tofu_plugin`, entry point `gcloud-tofu-plugin`) and `packages/gcloud-state-plugin` (`gcloud_state_plugin`, entry point `gcloud_state_plugin`) by `git mv`; all three packages, the root `version` and `[tool.bumpversion] current_version` at 0.2.3, the tofu plugin's pin on the runtime `==0.2.3`; the root `pyproject.toml`, `Justfile`, `scripts/release`, `scripts/full-test-legs`, `uv lock` (only the three names moved); the tests; GCLOUD's `just test`: lint clean, REUSE 179/179, pyright 0 errors, surface check passing for the three, **172 passed, 0 skipped**; `tests/golden` and `tests/fixture` unchanged. Since the manifests already carry 0.2.3, T015's release is `just release 0.2.3 test` (the reviewer's finding; T015 says so) |
| T014 | 2026-12-04, the operator's word ("commit and merge the Google Cloud branch"): GCLOUD's work committed on its feature branch as `18cc9b1` and pushed; the branch's CI passed (`verify` success; `live` skipped, as on every push there); squash-merged into GCLOUD's `develop` as `66c573e` with git-flow (`--squash --keep --push`), the message the outcome then the tasks it carries; `git diff develop feature/016-rename-package-consistently` empty; the branch kept locally and on origin; `develop`'s CI passed on `66c573e`. Nothing was published: GCLOUD's Publish runs only on a release tag (T015) |
| T015 (publishers) | 2026-12-04, the operator on TestPyPI: a pending trusted publisher for `cs-image-system-gcloud-tofu-plugin` (owner `infrastructurebuilder`, repository `cs-image-system-google-cloud`, workflow `publish.yml`, environment `testpypi`); the same for `cs-image-system-gcloud-state-plugin` was refused ("A pending trusted publisher matching this configuration has already been registered for a different project name": TestPyPI holds one pending publisher per configuration until its project exists), so it was registered with the environment blank, to be tightened to `testpypi` on the project once the release creates it. T036's two AWS projects meet the same limit |
| T015 | 2026-12-04, the operator's word ("do the Google Cloud release"): GCLOUD `just release 0.2.3 test` (dry form first; `TEST_PYPI_TOKEN` unset): free on both indexes, full-test passed (172 passed; the low end's 31 passed), nothing to commit (the manifests already at 0.2.3), tagged `v0.2.3` on `66c573e`, pushed. The tag's CI passed; its **Publish failed** after uploading `gcloud-runtime`'s wheel: `gcloud-state`'s upload was refused, "400 Non-user identities cannot create new projects". The workflow's one trusted-publishing exchange matched the existing projects' publisher (the same repository, workflow and environment), never the pending ones, and only a pending publisher may create a project: **a workflow that also publishes existing projects cannot create a new one**. With the operator's word ("upload the two new projects with the token"), the two new projects' 0.2.3 wheels and archives were uploaded from the release's own build of `66c573e` with the operator's TestPyPI token (`uv publish --index testpypi --token`), creating them, owner `infrastructurebuilder`; the operator then gave each its trusted publisher (`publish.yml`, `testpypi`) and removed the pending ones. The Publish run's failed job rerun: it skipped the five files already held and uploaded `gcloud-runtime`'s archive, success (attempt 2). All three install from TestPyPI (`index-knows --installable`, exit 0). GitHub release `v0.2.3` with its note (FR-008: the renames, the unchanged bare words, the reinstall advice). **Owed**: GCLOUD's `docs/RELEASING.md` (~86-89, ~187-193) still says a pending publisher creates a new project on the tag's push, which this release disproved (Constitution X), corrected with T039; and T036 (this repository's `publish.yml` also publishes existing projects) creates the AWS two the same way, by a token upload |
| T009-T010 | 2026-12-04, HERE: `packages/aws-tofu-ebs-instance-plugin` (import `aws_tofu_ebs_instance_plugin`, entry point `aws-tofu-ebs-instance-plugin`) and `packages/aws-state-plugin` (`aws_state_plugin`, entry point `aws_state_plugin`) by `git mv`; every import in HERE; the two packages' own tests 28 passed. `tests/test_neutral_tofu_root.py`'s isolation check now looks for `cs_image_system.aws_tofu_ebs` (it would otherwise have matched nothing and passed unchecked) |
| T011-T013 (first half) | 2026-12-04, the AWS half (the Records row "Ordering"): the `aws` and `all` extras' AWS entries, the workspace sources, the test paths, the type-check and editor paths (in package-name order, which `tests/test_editor_paths.py` holds: the first `just test` failed there and the order was corrected), `EXTRAS["aws"]`, the tests naming the AWS two, the fixture's comment, `hashicorp_utils/collector.py`'s docstring, `uv lock` (only the two names moved; `uv sync` in `just init`'s form, all extras). The family's half waits for T016 |
| T018-T021 | 2026-12-04, tests first (`tests/test_unknown_prefix.py` 6 failed before; `tests/test_shared_bare_words.py` 5 failed before): `UnknownPrefixError`, an `UnknownTypeError`, raised in `orchestrator.py` where an unknown `type:` word is refused (the one such place; `validate`'s checker path already names the installed form), naming each installed qualified form read through `registration_keys`, and the bare word when one class answers; `validate` reports it as one configuration error, and `load_failures.unknown_type_lines` passes it through. GCLOUD's `test_qualified_words.py` writes `gcloud-tofu/…` and `gcloud-state/…` and passes. Reviewer findings fixed: a test for several classes under one bare word; the refusal not hidden behind an unusable plugin's line |
| T022-T023 | 2026-12-04: `preflight.shared_bare_words()` over the registry's model table, the distribution behind each namespace read from the loader's discovered plugins (`DiscoveredPlugin` gains a defaulted `distribution` field; the docker plugin's metadata-named namespaces covered); the `preflight` command prints one warning line per classification and set, naming both namespaces with their distributions, the words and the classification, its exit unchanged; one class under several namespaces (the `tofu` checker) is not warned of; the workspace alone prints none. Tests assert sets, not order (a reviewer's finding). Budget: source +105 for the two rules against +30 to +70, tests 362 lines against +120 to +220, both recorded in the plan's Budget with why |
| T025-T026 | 2026-12-04: GCLOUD's READMEs, `docs/CONFIGURATION.md` and `docs/RELEASING.md` (with a paragraph on pending publishers for a never-held project) name the new packages, with one dated note of the rename in its root README (the renames, the unchanged bare words, the reinstall advice); `specs/007-relocate-aws-provider/plan.md` carries the dated note |
| T028-T029 | 2026-12-04: the contract's README gives `PluginConformanceError`'s and `PluginNamespaceError`'s messages as the cause alone and the logged line as `Plugin <name> (<distribution>) is skipped: refused: <cause>`; its version paragraph points to `packages/contract/pyproject.toml` instead of stating the number (Constitution VIII); a `0.5.5` history row; `SessionStatus.renew`'s description names every case it is printed in; the contract at 0.5.5 and the umbrella's pin with it. The contract's tests and the version checks pass; quickstart step 5: no `is refused:` line, `version = "0.5.5"` |
| SDK bump (2026-12-04) | `just test`'s isolated run refused the kit's build under its published 0.2.5: the documents stream had corrected the AWS names in the kit's, `hashicorp-utils`' and `tofu-roots`' READMEs and one docstring, which those libraries publish. The operator chose to bump ("A"): `just sdk-bump kit last` (0.2.6) and `just sdk-bump terraform last` (0.2.5), every exact pin and the lock with them (plan D1, research R4 amended). Then `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, **2,829 passed**, every isolated run `0 skipped` (11 min) |
| T016-T017 | 2026-12-04, after T015: the umbrella's `gcloud` and `all` extras and its TestPyPI sources name `cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin`; `uv lock` moved only the family: `cs-image-system-tf-gcp-plugin` 0.2.1 and `cs-image-system-gcs-state-plugin` 0.2.1 left, `cs-image-system-gcloud-tofu-plugin` 0.2.3 and `cs-image-system-gcloud-state-plugin` 0.2.3 arrived, `cs-image-system-gcloud-runtime-plugin` 0.2.1 -> 0.2.3; synced in `just init`'s form. Checkpoint: 312 passed across the extras, contract, metadata, release, namespace, qualified-word, prefix, shared-word, docs and editor-path tests; golden unchanged |
| T011-T013 (second half) | 2026-12-04, by a workflow (implementer, adversarial reviewer, its two findings fixed): `EXTRAS["gcloud"]` = `gcloud-runtime`, `gcloud-tofu`, `gcloud-state`; `tests/test_contract.py`, `tests/test_package_metadata.py`, `tests/test_release_whole.py` name the family's new packages; `tests/test_package_metadata.py`'s check that a bare install carries no provider matched providers by their old names and, after the four renames, matched nothing (passing unchecked): it now matches each provider by its family prefix. With the first half, T011-T013 are done |
| T024 | 2026-12-04, both halves: every current document names the four new packages, paths and namespaces (README, `docs/` but `INCIDENTS.md`, every package README); links into the Google Cloud repository checked against its `develop`; the dated note in `docs/PLUGINS.md` carries all four renames, the unchanged bare words (the storage word `tf-gcp` stays, the namespace of the same spelling goes) and the reinstall advice; `docs/OPERATIONS.md` describes the preflight warning and the reinstall advice, and (the review's finding, from T015) no longer says a pending publisher creates a project the workflow also publishing existing ones cannot create: the token upload is named instead; `REMINDERS.md`'s one `tf-gcp` meaning the old package reworded |
| T027 | 2026-12-04: the shared-words test, the documentation tests and the metadata tests pass; `just lint` clean in both repositories; quickstart steps 1 and 2's searches print only the dated notes (and, in this repository, `tests/test_unknown_prefix.py`'s deliberate old prefixes, which are its inputs) |
| T030 | 2026-12-04: HERE `just test` exit 0: lint clean, REUSE compliant, pyright 0 errors, **2,829 passed**, every isolated run `0 skipped` (12 min 35 s); golden unchanged. GCLOUD's `just test` passed at the release (`66c573e`: 172 passed; its low end 31 passed). `uv build --all-packages`: HERE 38 files, GCLOUD 6 (the three at 0.2.3), **no old distribution name** in either. Budget Actual written in the plan: source +109 and tests +362, over their ranges with the reasons there |
| T031 | 2026-12-04, quickstart: step 1 the GCLOUD search prints only its README's dated note (lines 37-38), its `just test` T030's; step 2 (v2) the HERE search prints only `docs/PLUGINS.md`'s dated note and `tests/test_unknown_prefix.py`'s deliberate inputs, its `just test` T030's; step 3 `tests/test_unknown_prefix.py` 13 passed; step 4 `tests/test_shared_bare_words.py` 6 passed; step 5 no `is refused:` line in the contract README, `version = "0.5.5"`. Step 6 is T036 |
| T032 | 2026-12-04, `/speckit-converge 016` by an independent read-only assessor, each finding put to a refuter, `tasks.md`'s checksum recorded first: one finding (the status line and row 016 stale), refuted as T033's own open work; **appended nothing: converged**. The assessor checked FR-001 to FR-011, SC-001 to SC-005, D1 to D5 with D1's amendment, every task and record, both repositories' trees and the starter tree, and ran 329 tests (passed) |
| T033 | 2026-12-04: `spec.md`'s status line and row 016 of `specs/README.md` say in progress, 33 of 40 tasks, the Google Cloud half merged and released as 0.2.3, converged (✅, last check 2026-12-04); what remains is the merge, the release, the follow-ups and the completion (T034-T040) |
| T034 | 2026-12-04, the operator's word ("commit, push and merge 016"): committed on `feature/016-rename-package-consistently` as `e9b1e38c` (spec 017's files kept out) and pushed; the branch's CI passed (verify, core-alone, terraform-alone, docker-alone, quickstart, live); squash-merged into `develop` as `ed7a1e2e` with git-flow (`--squash --keep --push`), the message the outcome, `---`, the plan verbatim; `git diff develop feature/016-rename-package-consistently` empty; the branch kept locally and on origin; `develop`'s CI and CI from scratch passed on `ed7a1e2e` |
| T035 | 2026-12-04, with the operator's word ("upload the two AWS projects with the token when Publish stops"): the tag's Publish run stopped at `cs-image-system-aws-state-plugin` ("400 Non-user identities cannot create new projects", as T015 foresaw) after uploading `contract` 0.5.5, `base` 0.2.6 and `ansible-plugin`; the two new projects' files were downloaded from that run's own `dist` artifact (the tag's build) and uploaded with the operator's TestPyPI token, creating `cs-image-system-aws-state-plugin` and `cs-image-system-aws-tofu-ebs-instance-plugin` at 0.1.17.dev1, owner `infrastructurebuilder`; the operator then gave each its trusted publisher (`infrastructurebuilder/cs-image-system-3`, `publish.yml`, `testpypi`). The Publish job's second attempt met TestPyPI's page lag (it did not yet list the token-uploaded wheel, so it tried to upload it: "403 ... OIDC scoped token is not valid for project"); its third skipped every file held and uploaded the remaining projects: success |
| T036 | 2026-12-04, the operator's word ("do the 016 release"): **0.1.17.dev1**, light (plan D4; the release's own advice that a full proof was probably needed was weighed and declined: the goldens prove the emission unchanged and the take proves the install). The records and spec 017 were set aside for the clean tree and put back after. `just release-take patch`: the gate passed (2,829 passed, every isolated run `0 skipped`; the quickstart's 7 commands), committed and tagged `v0.1.17.dev1` on `main` (`758fd090`), pushed, `develop` fast-forwarded; the Publish story is T035's; `cs-image-system[all]==0.1.17.dev1` installable twice in a row; the reference's take committed (`0bc6c5c`, `b12eae1`), `develop` pushed there. `just release-watch 0.1.17.dev1`: every run passed (the tag's CI and Publish, `main`'s CI, `develop`'s CI and CI from scratch, the reference's CI), "what it published is there". The take installed `aws-tofu-ebs-instance` and `aws-state` at 0.1.17.dev1 and the family's three at 0.2.3, no old name; the reference's records changed only run ids, the vendor's newer AlmaLinux 10 image and the AWS provider 6.74.0 -> 6.75.0, none naming a package; its `config-drift` with the installed release exit 0, "the committed emission is current with the configuration" (4 min 48 s). GitHub release `v0.1.17.dev1` (pre-release) with its note (FR-008: the renames, the prefixes, the unchanged bare words, the old prefix refused, the reinstall advice, the versions). **SC-001 met** |
| T038 | 2026-12-04, the operator's word ("change the reference's comment too", then "commit and push the reference's comment"): REF's `cfg/executables.yml` (~33) names `aws-state-plugin`, a comment only (the emission does not change); REF's `develop` caught up with `origin/main` and `origin/develop` first (both already in), committed as `3b975ba` and pushed, `develop` only, `main` untouched; REF's tree clean |
| T037 | 2026-12-04, by a workflow (implementer, adversarial reviewer, its one finding fixed), then the operator's word ("commit and merge the Okta and Google Cloud follow-ups"): OKTA on `feature/016-follow-up` from `develop` (`3ff1f29`): the instance group names `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` (`>=0.1.17.dev1,<0.3`) with their TestPyPI sources; `tests/test_aws_only_in_instance.py` the new modules and distributions; the fixture's comment `aws-state-plugin`; the old names only in one dated note in `pyproject.toml`. `uv lock`: the two old out, the two new in, and the system's line with them (0.1.14.dev1 -> 0.1.17.dev1, the kit 0.2.6, the Terraform line 0.2.5, which the new packages pin); no third-party package moved. `just test`: 193 passed, none skipped, golden unchanged. Committed `834293b`, pushed; CI dispatched on the branch (its CI runs on `develop` and pull requests): passed; squash-merged into OKTA's `develop` as `93d2888` with git-flow, the branch kept; `develop`'s CI passed |
| T039 | 2026-12-04, by a workflow (implementer, adversarial reviewer, its three findings fixed), then the operator's word: GCLOUD on `feature/016-follow-up` from `develop` (`66c573e`): the workspace's eight ranges on the system start at 0.1.17.dev1 (the low end's two floors at 0.1.11, in the state package's test extra and `scripts/full-test-legs`, kept by intent: they feed the lowest-direct leg); `uv lock` takes the system's line at 0.1.17.dev1; `tests/pipeline/test_qualified_words.py` proves `tf-gcp/tofu-gce` refused naming `gcloud-tofu/tofu-gce` and `gcs-state/gcs` naming `gcloud-state/gcs`; `docs/RELEASING.md` no longer says a pending publisher creates a new project (a dated section, "A project new to the index": the token upload, the publisher, the rerun, and the PyPI case at 1.0), the README pointing there. `just test`: 174 passed, none skipped, golden unchanged. Committed `a1509d8`, pushed; the branch's CI passed; squash-merged into GCLOUD's `develop` as `7e3e57e`, the branch kept; `develop`'s CI passed. No release: tests and documents only |
| T040 | 2026-12-04: every task done and recorded; converged (T032, a run appending nothing); the quickstart walked (T031, and step 6 by T036); squash-merged (`ed7a1e2e`); released in 0.1.17.dev1 with the Google Cloud family's 0.2.3, every run passing and the reference's take with its drift check current (SC-001); `spec.md`'s status line and row 016 of `specs/README.md` say **complete**, 2026-12-04 |
| PLAN.md (2026-12-04) | The operator: "I'm deleting @PLAN.md as part of this work." The root `PLAN.md`, a stub saying plans live in `specs/<n>/plan.md`, is removed with this specification's work. Nothing current reads it: `.claude/CLAUDE.md`'s line (plans live in the specs, "not in the root `PLAN.md`") stays true; the comments citing "PLAN.md" decisions (`builder_base_group.py` ~111, `state_query.py` ~446, `tests/test_scoped_runs.py` ~5) name the old plan's history, not this file; `tests/test_public_safe.py` uses the name as a sample path only |
| Ordering (2026-12-04) | HERE cannot lock the family's new names until GCLOUD's 0.2.3 is on TestPyPI (T015), so HERE's renames are done in two halves: before T015, the AWS two, the two rules, the contract and the documents of the AWS side; at T016, every HERE statement of the family's names (the `gcloud` and `all` extras, `extras.EXTRAS["gcloud"]`, the tests and the documents naming them), then the lock. T011-T013 and T024 are ticked when both halves are done |

---

## Phase 1: Setup

- [X] T001 Confirm HERE is on `feature/016-rename-package-consistently` at `9d8251a3` with no change, and GCLOUD on `develop` at `51fd5e3` with no change; read the shared tree first (the agents' list, `git reflog -5` in each); record the start
- [X] T002 Run `just test` in HERE and in GCLOUD to logs before any change; record each pytest line and type check, and that the Budget's "Today" column in `specs/016-rename-package-consistently/plan.md` stands (HERE 51,580 source and 49,716 test lines at `6472abf3`; GCLOUD 3,161 and 4,723 at `51fd5e3`)

---

## Phase 2: Foundational

**Purpose**: GCLOUD's feature branch, which every later GCLOUD task uses.

- [X] T003 In GCLOUD: `git flow feature start 016-rename-package-consistently` (or `git checkout -b feature/016-rename-package-consistently` from `develop`); record the start

---

## Phase 3: User Story 1 - The providers install under their new names (Priority: P1) 🎯 MVP

**Goal**: the four packages renamed with their imports, directories,
entry points and namespaces; the extras install the new names; a
configuration written with bare words emits exactly as before.

**Independent Test**: quickstart steps 1 and 2: both repositories' `just
test` passing with no golden moved and no old name left outside dated
notes.

### The Google Cloud family (GCLOUD)

- [X] T004 [US1] In GCLOUD: `git mv packages/tf-gcp-plugin packages/gcloud-tofu-plugin` and `git mv packages/gcloud-tofu-plugin/src/cs_image_system/tf_gcp_plugin packages/gcloud-tofu-plugin/src/cs_image_system/gcloud_tofu_plugin`; in its `pyproject.toml`: `name = "cs-image-system-gcloud-tofu-plugin"`, `version = "0.2.3"`, the entry point `gcloud-tofu-plugin = "cs_image_system.gcloud_tofu_plugin.main:initialize"`, the README URL; every import of `cs_image_system.tf_gcp_plugin` in its `src/` and `tests/` (its `test_keeps_to_the_surface.py` `OWN` too)
- [X] T005 [US1] In GCLOUD: `git mv packages/gcs-state-plugin packages/gcloud-state-plugin` and its import package `gcs_state_plugin` to `gcloud_state_plugin`; its `pyproject.toml`: `name = "cs-image-system-gcloud-state-plugin"`, `version = "0.2.3"`, the entry point `gcloud_state_plugin = "cs_image_system.gcloud_state_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/`
- [X] T006 [US1] In GCLOUD: `packages/gcloud-runtime-plugin/pyproject.toml` to `version = "0.2.3"` (the family releases under one number, D1) and any range it holds on the other two; the root `pyproject.toml` (the test extras ~28-29, the workspace sources ~63-64, the version-bump file list ~118, the test paths ~145-146, the type-check paths ~161-162); the `Justfile`'s `packages` (~11); `scripts/release`'s `NAMES` (~51); `scripts/full-test-legs`'s `PACKAGES` (~25); then `uv lock` (only the three names move in the lock)
- [X] T007 [US1] In GCLOUD's tests: `tests/pipeline/test_golden.py` (the module set ~29: `gcloud_tofu_plugin`, `gcloud_state_plugin`), `tests/pipeline/test_gce_cycle.py`, `tests/pipeline/test_os_types_gce.py`, `tests/pipeline/test_registration_namespaces_gce.py` (the namespace `gcloud-tofu`, its docstring's list), `tests/pipeline/test_bootstrap_coverage_gce.py` (only if it names a package; a test named for the `gcs` state bucket stays), `tests/tooling/test_release_refuses_a_held_version.py` (the project names)
- [X] T008 [US1] Checkpoint in GCLOUD: `just test` passes, none skipped; `git status --short tests/golden tests/fixture` prints nothing; record

### This repository (HERE)

- [X] T009 [P] [US1] In HERE: `git mv packages/tf-ebs-instance-plugin packages/aws-tofu-ebs-instance-plugin` and its import package `tf_ebs_instance_plugin` to `aws_tofu_ebs_instance_plugin`; its `pyproject.toml`: `name = "cs-image-system-aws-tofu-ebs-instance-plugin"`, the entry point `aws-tofu-ebs-instance-plugin = "cs_image_system.aws_tofu_ebs_instance_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/`
- [X] T010 [P] [US1] In HERE: `git mv packages/tf-s3-state-plugin packages/aws-state-plugin` and its import package `tf_s3_state_plugin` to `aws_state_plugin`; its `pyproject.toml`: `name = "cs-image-system-aws-state-plugin"`, the entry point `aws_state_plugin = "cs_image_system.aws_state_plugin.main:initialize"`, the README URL; every import in its `src/` and `tests/` (and `packages/aws-tofu-ebs-instance-plugin/tests/test_instance_module_calls.py`, which borrows the S3 kind)
- [X] T011 [US1] In HERE's root `pyproject.toml`: the `aws`, `gcloud` and `all` extras name `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` (`==` the workspace version) and `cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin` (`>=0.2,<0.3`); the dev group (~52-53); `[tool.uv.sources]` (the two workspace entries; the two TestPyPI entries for the family's new names); the test paths (~229, ~241) and the type-check paths (~256-263, ~360-361); `.vscode/settings.json` (~21-22)
- [X] T012 [US1] In HERE's `src/cs_image_system/extras.py`: `EXTRAS["aws"]` and `EXTRAS["gcloud"]` name `aws-tofu-ebs-instance`, `aws-state`, `gcloud-tofu`, `gcloud-state`; `WORDS` unchanged (the bare words, FR-006)
- [X] T013 [US1] In HERE's tests, each old import, distribution name and qualified word to the new: `tests/test_availability_zones.py`, `test_configuration_ownership.py`, `test_contract.py`, `test_credentials.py`, `test_declaration_checks.py`, `test_docs_examples.py`, `test_import_closure.py`, `test_instance_roots.py`, `test_neutral_tofu_root.py`, `test_package_metadata.py`, `test_qualified_builder_words.py`, `test_registration_namespaces.py`, `test_release_whole.py`, `test_roots_with_a_state_backend.py`, `test_state_backends.py`, `test_state_locations.py`, `test_storage_semantics.py`, `test_storage_state_machine.py`, `test_terraform_collector.py`; the fixture's comment in `tests/fixtures/config/cfg/executables.yml` (~30)
- [X] T014 [US1] **MERGE (the operator's word)**, after T004-T008, T020 and T025: GCLOUD's branch squash-merged into its `develop` with the branch kept (`git flow feature finish 016-rename-package-consistently --squash --keep --push`), once its CI passes; `git diff develop feature/016-rename-package-consistently` empty there; its CI on `develop` passes. This precedes T015's release
- [X] T015 [US1] **RELEASE (the operator's)**: on TestPyPI, register the two pending trusted publishers for `cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin` (GCLOUD's repository, its publish workflow and environment, as for its existing projects); then, after T008 and the operator's word to merge GCLOUD's branch (T014), GCLOUD's release 0.2.3 (`just release 0.2.3 test`: the manifests already carry 0.2.3 from T004-T006, so `patch` would cut 0.2.4, and a written-out version equal to the current one skips the bump; with `TEST_PYPI_TOKEN` unset in the session) and its GitHub release note (FR-008: the two renames, from what to what, and that an environment upgraded in place is reinstalled or has the old names uninstalled); record the versions TestPyPI lists
- [X] T016 [US1] In HERE, after T015: `uv lock` (the family's new names resolve from TestPyPI at 0.2.3; the AWS two from the workspace); then `uv sync`; record which names left and arrived in the lock
- [X] T017 [US1] Checkpoint in HERE: `just test-one tests/test_extras.py tests/test_package_metadata.py tests/test_registration_namespaces.py tests/test_qualified_builder_words.py -q` passes; `git status --short tests/fixtures/golden` prints nothing

---

## Phase 4: User Story 2 - A qualified word says the new namespace, and an old one is refused by name (Priority: P2)

**Goal**: a qualified word under a prefix no installed plugin has, whose
bare word an installed plugin registers, is refused naming the installed
qualified forms (FR-005, research R2).

**Independent Test**: quickstart step 3, and GCLOUD's qualified-words
test.

- [X] T018 [P] [US2] Create HERE's `tests/test_unknown_prefix.py` (the SPDX header its neighbours carry): through `validate` (or the orchestrator's structuring of a tree) with the workspace's plugins, each old AWS prefix (`tf-ebs-instance/tofu` under instance builders, `tf-s3-state/s3` under state backends) and a mistyped one (`aws-stat/s3`) is refused as one configuration error carrying the word as written, that no installed plugin has the prefix, and the installed qualified form (`aws-tofu-ebs-instance/tofu`, `aws-state/s3`); the new prefixes resolve; a qualified word whose bare word nothing registers (`aws-state/nothing`) keeps today's unknown-type refusal. Run it: record that it fails
- [X] T019 [US2] In HERE's engine (`packages/engine/src/cs_image_system/engine/orchestrator.py` ~991, where `UnknownTypeError` is raised): when the word is qualified, its namespace is held by no installed plugin, and registrations of its bare name exist under the classification, raise the refusal naming each installed qualified form (and the bare word when one class answers to it), read with the registry's `registration_keys(classifier)`; the refusal is an `UnknownTypeError` (or a subclass of it), so `validate` and every caller that reports an unknown type report it as one configuration error, as today; otherwise today's error. First confirm, by search, that this is the only place a configuration's unknown `type:` word is refused; any other takes the same rule (research R2). No change to the kit or the contract
- [X] T020 [US2] In GCLOUD's `tests/pipeline/test_qualified_words.py`: the qualified words become `gcloud-tofu/tofu-gce`, `gcloud-tofu/tf-gcp-pd`, `gcloud-state/gcs` and the module checks `cs_image_system.gcloud_tofu_plugin` / `cs_image_system.gcloud_state_plugin` (its docstring's list too); the whole run still emits the bare golden (FR-004). The old prefixes' refusal is proven in HERE (T018) with the AWS two; a GCLOUD case of `tf-gcp/tofu-gce` refused naming `gcloud-tofu/tofu-gce` is added once GCLOUD's floor on the system carries T019 (after HERE's release), recorded under T039
- [X] T021 [US2] Checkpoint: `just test-one tests/test_unknown_prefix.py -q` in HERE passes; GCLOUD's `just test-one tests/pipeline/test_qualified_words.py -q` passes

---

## Phase 5: User Story 3 - The old names point to the new (Priority: P3)

**Goal**: documents name the new packages; an old package left beside
its new one is warned of before a run (FR-007, FR-010, FR-011).

**Independent Test**: quickstart steps 1, 2 and 4.

- [X] T022 [P] [US3] Create HERE's `tests/test_shared_bare_words.py`: two stand-in plugins in the test's own environment (the pattern of `tests/test_registration_namespaces.py`) register the same bare words with different classes under two namespaces; a configuration using one word bare is refused naming both qualified forms (today's ambiguity refusal, FR-011); the preflight's readiness lines carry one line naming both namespaces, both distributions, the shared word and the classification; with one class registered under two namespaces (as the `tofu` checker is), no line; with the workspace's own plugins alone, no line (FR-010). Run it: record that it fails
- [X] T023 [US3] In HERE's `packages/engine/src/cs_image_system/engine/commands/preflight.py`: a function over the installed registry's model table returning, per classification, the bare words two or more different classes from different namespaces register, with each namespace's distribution (read from the installed entry points, as the loader derives namespaces); in `packages/system/src/cs_image_system/system/cli.py`'s `preflight` command, one warning line each (contracts/renamed-names.md), the exit unchanged; the command's help says it
- [X] T024 [P] [US3] HERE's documents, each old package name, link and qualified word to the new (FR-007): `README.md` (~123-130), `docs/CONFIGURATION.md`, `docs/DAILY_DRIVER.md`, `docs/DESCRIPTION.md`, `docs/DESIGN.md`, `docs/GLOSSARY.md`, `docs/OPERATIONS.md` (where it describes `just preflight`, the new warning; where it describes taking a release, the reinstall advice for an environment upgraded in place, FR-008), `docs/PLUGINS.md`; the READMEs of the two renamed packages, `aws-runtime-plugin`, `base` (~292, ~350, ~1358-1376), `docker-plugin`, `hashicorp-utils`, `local-state-plugin`, `system`, `tofu-roots`; the docstring of `packages/hashicorp-utils/src/cs_image_system/hashicorp_utils/collector.py` (~18). Where a reader may meet an old name (`docs/PLUGINS.md` or `README.md`), one dated note of the rename, from what to what. `docs/INCIDENTS.md` and `specs/` stay (history)
- [X] T025 [P] [US3] GCLOUD's documents: every README (the two renamed packages' titles, entry points and source links; `gcloud-runtime-plugin`'s; the root `README.md`), each link into HERE's renamed AWS two; one dated note of the rename in the root `README.md`
- [X] T026 [US3] `specs/007-relocate-aws-provider/plan.md`: a dated note that the AWS two are now `aws-tofu-ebs-instance-plugin` and `aws-state-plugin` (specification 016), to be taken when 007 is next worked
- [X] T027 [US3] Checkpoint: `just test-one tests/test_shared_bare_words.py tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q` in HERE passes; `just lint` clean in both repositories; quickstart steps 1 and 2's searches print only dated notes

---

## Phase 6: The contract's two statements (FR-009)

- [X] T028 [P] In HERE's `packages/contract/README.md` (~405, ~417): `PluginConformanceError`'s and `PluginNamespaceError`'s messages as the cause alone and the logged line as `Plugin <name> (<distribution>) is skipped: refused: <cause>`; `packages/contract/src/cs_image_system/contract/session.py` (~30): `renew` is printed when the session is absent, has lapsed, or is too short for the expected run; `packages/contract/pyproject.toml` to `version = "0.5.5"`; the README's version paragraph (~133) no longer states the current number by hand ("`0.5.4` now"): it points to `packages/contract/pyproject.toml` (Constitution VIII; analysis D1); a `0.5.5` row in its history table (~177) naming specification 016 and these two statements; the umbrella's pin `cs-image-system-contract==0.5.5` in HERE's root `pyproject.toml`; `uv lock`
- [X] T029 Checkpoint: the contract's own tests and HERE's version checks (`just test-one packages/contract/tests tests/test_package_metadata.py -q`) pass; quickstart step 5 prints nothing, then `version = "0.5.5"`

---

## Phase 7: Polish & Cross-Cutting Concerns

- [X] T030 `just test` in HERE and in GCLOUD to logs: no `skipped`, the type check at 0 errors, no golden moved; `uv build --all-packages` in each repository into a scratch directory lists no old distribution name (FR-001, analysis C2); measure the budget again and write the plan's "Actual" column with a reason for any figure outside its range
- [X] T031 Walk quickstart steps 1 to 5 and record each result (step 6 is T036)
- [X] T032 Run `/speckit-converge 016`; complete any task it appends, and record what it found
- [X] T033 Bring the specification's own files up to date: the status line of `specs/016-rename-package-consistently/spec.md` and row 016 of `specs/README.md`, with the date
- [X] T034 **MERGE (the operator's word)**: HERE's `feature/016-rename-package-consistently` squash-merged into `develop`, the branch kept, once its CI passes; `develop`'s CI and CI from scratch pass on the merge commit
- [X] T035 **RELEASE (the operator's)**: create `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` on TestPyPI. *Amended 2026-12-04 (T015's finding)*: a pending publisher cannot create them, since HERE's `publish.yml` also publishes existing projects and its one exchange matches their publisher; so, with the operator's word, at T036 the release's own build of the two is uploaded with the operator's token before or beside the tag's Publish run (the release's token path, or `uv publish --index testpypi --token`), then the operator gives each its trusted publisher (`infrastructurebuilder/cs-image-system-3`, `publish.yml`, its environment) and the Publish run is rerun if it stopped; record
- [X] T036 **RELEASE (the operator's; SC-001)**: the system's next release, light (plan D4): `just release-take patch`, then `GH_PAGER=cat just release-watch <version>`; then a GitHub release on its tag (`gh release create v<version> --notes-file <file>`) naming the four renames, from what to what, and the reinstall advice (FR-008; the `docs/CHANGES.md` row is the release's own `release <version>`); record the take, every run passing, the reference's `config-drift` current and its records unchanged, and that the take installed the new names and no old one (quickstart step 6)
- [X] T037 OKTA, after T036, on a feature branch from its `develop`: its `pyproject.toml` development dependencies (~56-57) and their TestPyPI sources (~93-94) name `cs-image-system-aws-tofu-ebs-instance-plugin` and `cs-image-system-aws-state-plugin` with a floor at the version T036 released; `tests/test_aws_only_in_instance.py` (~19-22) the new modules and distributions; its fixture's comment (`tests/instance/fixture/cfg/executables.yml` ~27); `uv lock`; its `just test` passes; merged into its `develop` with the operator's word (its own records)
- [X] T038 REF, **with the operator's word only**: `cfg/executables.yml` (~33) names `aws-state-plugin`; on REF's `develop` (never `main`); record, or record that the operator left it
- [X] T039 GCLOUD, after T036: its floor on the system moves to the release T036 cut, and `tests/pipeline/test_qualified_words.py` gains the cases of `tf-gcp/tofu-gce` refused naming `gcloud-tofu/tofu-gce` and `gcs-state/gcs` refused naming `gcloud-state/gcs` (T020; SC-003 for the family's two, analysis C1); its `just test` passes; with the operator's word, merged into its `develop` (no release needed: tests only)
- [X] T040 Mark specification 016 **complete** in `spec.md`'s status line and row 016 of `specs/README.md` once T032 to T036 hold, with the date

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (GCLOUD's branch).
- **US1**: T004-T008 (GCLOUD) and T009-T013 (HERE) in parallel; T015
  (GCLOUD's release) needs T008 and T014; T016 (HERE's lock) needs T015;
  T017 after T016.
- **US2**: T018 and T019 need T009-T012 (the new namespaces installed);
  T020 needs T004-T005.
- **US3**: T022-T023 need nothing of US1 but HERE's workspace; T024 and
  T025 after the renames they describe.
- **Phase 6** (the contract) is independent of the stories.
- **GCLOUD's merge (T014)** comes early, before T015: it needs only
  GCLOUD's own work (T004-T008, T020, T025) and its `just test`; HERE's
  lock (T016) waits on the release that follows it.
- **Phase 7**: T030-T033 after every story; T034 after T016 and
  T030-T033; T035 before T036; T036 after T034; T037-T039 after T036;
  T040 last.

## Parallel Opportunities

- GCLOUD's renames (T004-T008) beside HERE's (T009-T013).
- T009 beside T010; T018 beside T022; T024 beside T025 and T028.

## Implementation Strategy

- **MVP**: Phases 1 to 3: the four packages under their new names,
  every bare word emitting as before, the family released as 0.2.3 and
  HERE resolving it.
- Then US2 (the old prefix refused by name), US3 (the documents and the
  preflight warning), the contract's statements, the proof, convergence,
  the merges and the system's release; OKTA, REF and GCLOUD's last test
  follow the release.
