# Tasks: A refused identity never repeats the key it was given

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/identity-reader.md](contracts/identity-reader.md),
[quickstart.md](quickstart.md)

**Tests**: requested (FR-009). Each story's tests are written first and
seen to fail where today's reader fails, so "repeats the key today" is
shown rather than claimed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1, US2)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/020-identity-refusal-without-secret`, started
  from `develop` at the commit that holds this file, in a linked
  worktree (`.claude/worktrees/020`). The shared checkout stays on
  `develop` with the operator's own files.
- The plan's decisions D1 to D5 are taken at their defaults (the
  operator, 2026-12-07).
- **Nothing is pushed, merged, released or taken** by a task here
  except those marked as the operator's word. Nothing is committed
  unless the operator asks.
- No test asserts a sentence (Constitution IX). A refusal is asserted
  by its class, by what it never holds (no run of 8 characters of a
  key's secret part, in any letter case), and, for a path, by the path
  it names (FR-003).
- Every key a test uses is made for it
  (`pyrage.x25519.Identity.generate()`), or is the frozen fixture's
  public TEST identity. No record holds a key or any part of one.
- Versions: the kit moves 0.2.9 -> 0.2.10 (`just sdk-bump kit last`).
  The contract does not move. The system's release follows on the
  operator's word (D5).
- Run Python as `uv run --no-sync python`. Iterate with `just
  test-one`. The acceptance tests are `just test`, about 6 to 10
  minutes; `just full-test` took 28 minutes at specification 019's
  T018. A delegated test run is wrapped in `/usr/local/bin/timeout
  1500`.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| Q1 (answered) | 2026-12-07, the operator: "Q1:A". An identity file's content given as the value is accepted as a fourth form (FR-004) |
| SC-001 (made exact) | 2026-12-07, at planning, by the planner, and reported to the operator before the decisions were taken: SC-001 and US1's independent test count runs of 8 characters of the key's secret part (what follows `AGE-SECRET-KEY-1`), because every key, and a refusal naming the forms, holds the prefix |
| D1-D5 (decided) | 2026-12-07, the operator: "take the defaults for all 020 decisions". In force: a refused value named only when it reads as a path, its length given otherwise; `pretty_exceptions_show_locals=False` on the app; each list of the forms corrected where it stands; the tests in `tests/test_encrypted_values.py`; the kit 0.2.10 and the next development release with the lighter gate |
| Analysis fixes | 2026-12-07, the operator: "020 fixes: apply all", after `/speckit-analyze` (1 critical, 1 high, 4 medium, 6 low), all twelve applied. C1: SC-002 is asserted by the tests through the names each refusal carries (`IDENTITY_ENV`, `_FORMS`; T005, T006); the mistake named stays a quickstart reading besides (T017). K1: FR-005, SC-004 and the data model name the one change of class (content with a damaged key line, a `ValueError` as a file's text). K2: FR-002 governs the kit's own refusals; content, files and directories keep a file's or a directory's words. K3: the spec's traceback edge case and assumption name D2. G1: T006's `decrypt` runs over all ten wrong values (`_wrong_values`, T003). G2: T010 compares all the fixture's markers both ways. G3: T006 adds `reencrypt --dry-run`. G4: T010 adds refused content with `\r\n`. U1: the data model notes a capitalised prefix with a lower-case secret part (the library's refusal). T1: "secret part" throughout. U2, U3: the blank value's edge case says it opened secrets from the fixture's directory; the long-value edge case names D1. Found while applying: research R4 and R5 had their decisions' labels swapped (D3, D2); now D2 and D1 |
| T001 | 2026-12-07. The shared tree read first (`develop` at `230aa0b4`, clean); the workspace file backed up to the scratchpad's `ws/`. The branch started in `.claude/worktrees/020` from `develop` at `230aa0b4`, the start commit. `just init` exit 0 |
| T002 | Before any change, at `230aa0b4`: `just test` exit 0 in 548 s; 2,776 passed in 352.57 s, 0 skipped; lint clean; the type check 0 errors, 0 warnings; the eight isolated runs passed (core 524, the kit alone 2, the roots high 8, the collectors high 42, the roots low 8, docker high 75, docker high copied 75, docker low 42). The budget measured again: source 49,516 lines, tests 52,675, as the plan's "Today" column holds; no change to it |
| T003 | 2026-12-07. The section and the four helpers in `tests/test_encrypted_values.py`, as the task words them, with three additions: `_messages` (a refusal's message and every chained one's, which T005 asks for), `_WRONG_IDS` (the ten cases' names) and a `cwd` parameter on `_cli` (each command runs in a scratch directory, so a blank or relative value cannot reach the worktree's own files). The helper's case passes |
| T004 | 2026-12-07. `_FORMS` in `encryption.py`, worded as the task gives it; the not-set refusal lists it; its class and its other words unchanged |
| T005 | 2026-12-07, before T007 (`just test-one tests/test_encrypted_values.py -k ...`): 15 of the reader's 18 cases fail today. The ten mistakes (each message holds the key); the withheld name (`key.txt` repeated); the three blank values (none refused: each read the current directory and opened its identity). The named paths differ from the forecast: today's message names the path, and fails only because it lists three forms, not `_FORMS`. The library's three refusals pass, as forecast |
| T006 | 2026-12-07, before T007: all 14 command-line cases fail today, each on the leak check with the exit code it expects (the ten `decrypt` runs and `decrypt --json` exit 1, the load exit 2, the `--verbose` load exit 1, `reencrypt --dry-run` exit 1): each output holds the fixture's TEST key |
| T007 | 2026-12-07. The reader in the data model's order: a blank value gets the not-set refusal; a key given the wrong way is refused by `_key_given_the_wrong_way`, naming each mistake with what to give instead, `CSIS_CONFIG_IDENTITY` and `_FORMS`, never the value; row 7 names the value only when `_reads_as_path` holds, its length otherwise. The two docstrings name the four forms. Found while implementing: a value longer than a file name may be (300 characters in one segment) made the path check raise an `OSError` that repeated the value (today as well). The check now catches it, and the value is refused as row 7; a case was added for it and for a key's secret part without its prefix (the spec's long-value edge case), both withheld. T005's cases pass |
| T008 | 2026-12-07. `pretty_exceptions_show_locals=False` on `app` in `cli.py`, with the comment the task asks for |
| T009 | 2026-12-07. `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_load_failures.py tests/test_golden.py -q`: 103 passed; T005's and T006's cases among them; the goldens unchanged. `just typecheck` 0 errors. `just lint` failed once on `INLINE_MARKER_RE` imported for T010 and not yet used; clean once T010 used it |
| T010 | 2026-12-07, before T011: all 5 cases fail, as forecast. The content refused instead of opening (with `\n` and `\r\n`); the fixture's markers compared both ways (the content refused); the damaged key line refused as a `MissingIdentityError` instead of the library's `ValueError` (with `\n` and `\r\n`); the lower-cased and comment-only content were refused already. The count differs from the forecast: 50 markers in 7 tracked files. The eighth file, `_private/YAML_DUMP.yaml`, is a run's output that is never committed, so the case skips `_private` |
| T011 | 2026-12-07. A trimmed value of more than one line is read with `_parse_identity_text(value, f"{IDENTITY_ENV} (an identity file's content)")`, before the single-line rules. T010's cases pass |
| T012 | 2026-12-07. `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_gen_age.py tests/test_docs_examples.py tests/test_load_failures.py tests/test_golden.py -q`: 135 passed. `just typecheck` 0 errors; `just lint` exit 0 |
| T013 | 2026-12-07. The four forms in each list the task names: `docs/CONFIGURATION.md` (the fourth form, and that a refusal names a path that does not exist and never repeats a value that could hold a key, naming each mistake of a key given the wrong way); `docs/OPERATIONS.md` (the table row); `packages/system/README.md` (the credentials list, the variables table, the not-set refusal of the value tools); `packages/engine/README.md` (the credentials, the refusals); `packages/packer-plugin/README.md`. Found beyond the task's list and corrected (Constitution X): `docs/OPERATIONS.md` said "the three forms" (now four); `packages/base/README.md`'s Encryption section had a table of "three forms" (now four rows, and what a refusal holds); `packages/system/README.md` listed the identity's refusals among the load's exit-1 traceback refusals, false before this change too (the load treats a `MissingIdentityError` as the environment's: exit 2, no traceback). They now stand in a paragraph of their own with that exit and the new refusals' shapes. The search for "an identity file, or a directory", "identity file or a directory" and "three forms" over `docs/`, `README.md` and `packages/*/README.md` finds nothing about the identity (its one hit, a bash-remote item's "three forms" in an example, is unrelated) |
| T014 | 2026-12-07. The documentation tests: 120 passed. `just lint` exit 0 |
| T015 | 2026-12-07. `BUMPVERSION_ALLOW_DIRTY=true just sdk-bump kit last`, as specification 019's T017 did, because the recipe refuses a tree with uncommitted work: the kit 0.2.9 -> 0.2.10; its ten `==0.2.9` pins moved; the lock followed (13 files in all). The contract stays 0.5.6 |
| T018 | 2026-12-07, first run. A fresh read-only reader, given the specification's files and the code but not my conclusions, and asked to search wrapped documents by single words. It checked 35 requirements, criteria, scenarios and edge cases, 7 plan items and the 10 principles, and probed every route with a throwaway key: no route leaked. It found 8 gaps: 1 medium, 7 low; 6 contradicts, 2 partial. Each was checked against the code before it was appended, and all 8 held. They are T028 to T035, all done (below) |
| T028 | 2026-12-07. `identity_remedy()` in `load_failures.py`: the `.envrc` remedy when `CSIS_CONFIG_IDENTITY` is unset or blank; `IDENTITY_VALUE_REMEDY` (correct the value as the refusal says) when it is set. The module's docstring and `packages/system/README.md` say so. A case parametrised over unset, blank and set asserts which constant a load prints, by name. The existing classifier case now unsets the variable first, because the suite exports it |
| T029 | 2026-12-07. In `_identities_for` an existing directory or file is read before a value holding `age-secret-key-` is refused, as on `develop`; data-model.md says so. A case: a file `ci-age-secret-key-1.age-identity` and a directory `AGE-SECRET-KEY-store` each open values |
| T030 | 2026-12-07. A value holding no `age-secret-key-1` is refused as a key of a kind the kit does not read (an X25519 key is asked for), never as "other text"; the refusal's lead now reads "holds an age key the kit cannot read as given". data-model.md's mistakes table has the row. A case with the shape of an `age-keygen -pq` key: `MissingIdentityError`, no part of the key, the variable and the forms named |
| T031 | 2026-12-07. `docs/CONFIGURATION.md`, `packages/system/README.md`'s credentials line, `packages/base/README.md` and the module's and `_identities_for`'s docstrings now say what the code does: a file or a directory is named; a key line the library cannot read is refused with its reason; any other value is named only when it reads as a path |
| T032 | 2026-12-07. `packages/engine/README.md`: the identity's refusals exit 2 (the environment's, with a remedy, no traceback); the library's refusal of a key line and "no identity can decrypt" exit 1 with a traceback. `packages/system/README.md`'s exit-1 list names the key line the library cannot read |
| T033 | 2026-12-07. The contract's route table corrected (`reencrypt`, `mask` and `materialize` load nothing; each prints its own prefix, exit 1; the damaged key line's route added) and T006's note. Two command-line cases, `mask` on a copy of the fixture and `materialize` of a generated file, each exit 1 with no part of the key |
| T034 | 2026-12-07. A command-line load with identity-file content whose key line is damaged: exit 1 (`Error reading config file`, the traceback), no part of the key in its output |
| T035 | 2026-12-07. "the forms" in `docs/OPERATIONS.md`, "one of these forms" in `packages/base/README.md` |
| Convergence checkpoint | 2026-12-07. `just test-one` over `test_encrypted_values`, `test_load_failures`, `test_encrypt_anywhere`, `test_golden`, `test_gen_age`, `test_config_loading` and the four documentation tests: 251 passed. `just typecheck` 0 errors; `just lint` exit 0 |
| T016 | 2026-12-07. Before convergence: `just test` failed once (2,814 passed, 1 failed). The cause was my new `--verbose` load case, which ran on the frozen fixture and wrote its rendered document to `tests/fixtures/config/_private/`, carried into every copy the suite makes. The case now runs on a copy (so do the quickstart's step 2 and the `reencrypt` case), and the stray file is removed. Then `just test` exit 0 in 544 s: 2,815 passed, 0 skipped. A first `just full-test` (18:24 to 18:44) ran 9 legs, and 3 failed with "reference missing": run from the worktree, its default reference path is `../cs-image-system-testconfig` inside `.claude/worktrees/`, an environment fault. On the final code, after convergence, with `CSIS_CONFIG_ROOT` set to the reference: `just full-test` exit 0, 18:49 to 19:16 (1,605 s). The bar: 2,823 passed in 298.59 s, 0 skipped; lint clean; 0 errors, 0 warnings; the eight isolated runs passed with T002's counts. All 12 legs ran and passed (dev-pin-resolves, test-cloud-starters, test-quickstart, test-docker-live, test-mods, test-posix-accounts, test-bake-steps, runner-image, test-docker-bake, test-docker-cycle, dry-run-all, state-query-strict). Nothing applied in a cloud; the reference's tree clean after. Its 2 `CryptographyDeprecationWarning` lines are `ansible-core`'s own (`_ssh_agent.py`), as at specification 019. The budget measured and the plan's "Actual" column written: the source +70 and the tests +287 are above their ranges, each with its reason there; the test count +47 is within its range |
| T017 | 2026-12-07, steps 0 to 5 walked in the worktree on the final code (the walk's script ran step 2 on a copy, as the quickstart now says). Step 1: six times `exit 1 leaks 0`; each refusal names `CSIS_CONFIG_IDENTITY` and the forms, and the mistake it found: quotes (the first two), the assignment (the next two, the second with quotes too), the letter case (the fifth), other text (the last). Step 2: `exit 2 leaks 0`, its remedy the corrected one (the variable is set; correct its value); then `exit 1 leaks 0` under `--verbose` (915 lines, with the traceback). Step 3: `exit 1 leaks 0`. Step 4: `quickstart 020` and exit 0, twice (the second with Windows line endings), `validate exit 0`, then `exit 1 leaks 0` (no key line). Step 5: the path named (`~/.config/cs-image-system/age/nobody.age-identity`), exit 1; a blank value refused as not set, exit 1. Step 6: T016's `just test` and `just full-test` passed; `git diff --stat develop -- tests/fixtures packages/system/tests/golden` is empty |
| T019 | 2026-12-07. The specification's status line: in progress, 27 of 35 tasks, the branch named with its start commit. Row 020 of `specs/README.md`: State in progress (27 of 35), Tasks 35, Last converge check 2026-12-07, Converged left at ❌ because the last run appended tasks (the index's rule), although the converge condition of the definition of done is met (every appended task done), the branch local and not yet pushed |
| T020 | 2026-12-07, the operator: "commit and push 020". `a49e3461` on `feature/020-identity-refusal-without-secret` (31 files, 576 insertions, 108 deletions), committed with the noreply address; the commit's public-safe check found nothing in its 31 files. The branch pushed and tracking `origin`, carrying the spec's `230aa0b4` |
| T021 | 2026-12-07. CI run 47961493963 on `a49e3461`, 01:18 to 01:24 UTC: success, all six jobs (verify, core-alone, terraform-alone, docker-alone, quickstart, live), and no step in any of them skipped or failed |
| T022 | 2026-12-07, the operator: "merge 020". The workspace file backed up first and intact after (`cmp`). The main checkout on `develop`, clean. The manual fallback, not git-flow's finish, because the squash moves the lock: `git merge --squash feature/020-identity-refusal-without-secret`, then `just init` (exit 0) so the commit hook imports the bumped kit (specification 019's trap), then the commit. The squash `b73fbc68` on `develop`: the outcome, `---`, the plan as it ended (at `6cc20a46`), the trailer; 31 files. `git diff develop feature/020-identity-refusal-without-secret` empty. `develop` pushed (`556600d9..b73fbc68`, carrying the spec's `230aa0b4`). The branch kept, locally and on `origin` |
| T023 | 2026-12-07, on the squash `b73fbc68`: CI run 47963216203 success, 01:31 to 01:37 UTC, all six jobs; CI from scratch run 47963216177 success, 01:31 to 01:58 UTC, both jobs (verify, live); no step in either skipped or failed. The branch's records commit `6cc20a46` passed CI too (run 47963025450, six jobs) |
| T024 | 2026-12-08, the operator: "release 020 --full" (2026-12-07, 20:41), then "session renewed, release 020 --full" (03:46). The first attempt never started: the AWS session stayed under the 40-minute gate and lapsed, nothing released. `just release patch --full` from the main checkout at 03:46 refused at 03:53 and changed nothing: the full proof's `just test` failed one test (2,822 passed), the frozen fixture copied with a `_private/YAML_DUMP.yaml` an earlier `--verbose` load of mine had left (the cause of specification 021); that ignored file and its empty folder removed, the release run again from 03:53 and exited 0 at 04:26: `just test` and all 12 full-test legs passed, 0.1.21.dev1 tagged `v0.1.21.dev1` (`77ad6397`, carrying this squash `b73fbc68` and the kit 0.2.10), `main`, the tag and `develop` pushed (`f3ca30db`), the checkout back on `develop` and clean, the workspace file equal to its backup. `GH_PAGER=cat just release-watch 0.1.21.dev1`: every run the release started passed: the tag's CI 48039625831, Publish 48039625754 (TestPyPI installs `cs-image-system[all]==0.1.21.dev1`), `main`'s CI 48039625992, `develop`'s CI 48039633658 and CI from scratch 48039633841; its sixth verdict, the reference's `Take 0.1.21.dev1` commit on its `develop`, is T025's and is not yet made (exit 1 for that verdict alone) |
| T025 | 2026-12-08, the operator: "take 0.1.21.dev1 on the reference". The reference's checkout moved from `feature/001-reset` (clean, at `05cb342`) to its `develop` (`092b614`, level with `origin`, `origin/main` inside it), as for 0.1.20.dev1; the AWS session 59 minutes, every session present. `just take 0.1.21.dev1` (the main checkout's `.envrc` sourced in a subshell, `AWS_PROFILE=noaa`): exit 0 in 316 s; the release refreshed nothing, the take changed `.csis-version` alone (`49eae3d`); the record by the installed 0.1.21.dev1 `135c13d` (13 files under `meta-state/` and `generated/`); `develop` pushed (`092b614..135c13d`), `main` not. `config-drift` with the installed 0.1.21.dev1: exit 0 after 4m53s (6 lifecycles, 9 inits), the committed emission current with the configuration, 0 warning lines in its output. The reference's CI run 48207108175 on `135c13d` (push) success: verify and live, no step skipped; perform skipped by its condition (it runs on `main` or a dispatch only). `GH_PAGER=cat just release-watch 0.1.21.dev1` run again: exit 0, every verdict good, the configuration's `develop` CI among them. The checkout back on `feature/001-reset` at `05cb342`, clean, its pin 0.1.17.dev1 as before |
| T026 | 2026-12-08, the operator: "walk the families for 020". Quickstart step 7 as 019's T028 walked it: clones under the scratchpad, each family at its `develop` (the AWS family `9d20c11`, the Google Cloud family `fcc1772`, the Okta plugin `febd41e`), every `cs-image-system-*` package its lock holds upgraded: in each the kit 0.2.10, the system and engine 0.1.21.dev1, the contract 0.5.6, the Terraform libraries 0.2.7; in each clone only `uv.lock` changed; the families' own checkouts clean and unchanged. `just test`: the Google Cloud family exit 0, 221 passed; the Okta plugin exit 0, 235 passed; the AWS family exit 1, 1 failed and 260 passed: `tests/pipeline/test_load_failures_aws.py::test_the_classifier_walks_the_cause_chain_and_names_nothing_it_does_not_know` (line 77) asserts "direnv" in the remedy line for a `MissingIdentityError`, and the engine from this specification (`identity_remedy`) gives the `.envrc` remedy only when `CSIS_CONFIG_IDENTITY` is unset; the walk's shell had it set, and the test neither sets nor clears it. Run again in the same clone with the variable unset (as CI runs it): exit 0, 261 passed. Then the operator: "fix the AWS family's identity test". In the AWS family, on a new branch `feature/020-identity-test` from its `develop` (`9d20c11`), in a worktree of its own, not yet committed: that test now clears `CSIS_CONFIG_IDENTITY` before it asks for the remedy, as the core's own copy of the walk has since this specification's merge (`b73fbc68`); no assertion changed, and the module's docstring says why. Its `just test` at its lock (the engine 0.1.18.dev1): exit 0, 261 passed with the variable set and again with it unset. At the high end (the walk's clone, the engine 0.1.21.dev1, the fixed test copied in): exit 0, 261 passed both ways. Then the operator: "accept T026 as CI runs it". As CI runs it, with the variable unset, each family passes its `just test` on the kit 0.2.10 with no change of its own (the AWS family 261 passed, the Google Cloud family 221, the Okta plugin 235), so FR-011 and SC-006 hold as CI runs them. The AWS family's test fix is outside this task: with it, the walk passes in a shell that exports the variable too. Then, 2026-12-09, the operator: "commit and push the AWS identity-test branch": `c0300d3` on `feature/020-identity-test` there, pushed; its CI run 48279562622 passed (`verify`; `live` runs only when dispatched). Then the operator: "merge the AWS identity-test branch": the branch took the family's `develop` (`e34fe56`, T112 of spec 007), its `just test` passed there with the variable set (261), its CI passed; squashed into the family's `develop` as `a51d13e`, `git diff develop feature/020-identity-test` empty, the branch kept; CI `verify` passed at `a51d13e` |
| T027 | 2026-12-09, the operator: "do T027 for 020". The definition of done (constitution 1.4.0), each condition by its record and a command. 1: all 35 tasks checked, each with a record (T001 to T035); `grep` counts 35 tasks, 35 checked, 35 record rows. 2: the one `/speckit-converge` run (T018, 2026-12-07) appended eight tasks, T028 to T035, every one done. 3: the quickstart walked step by step on the final code, each result recorded: steps 0 to 6 (T017, with T016's `just test`, 2,823 passed, and `just full-test`, 12 legs), step 7 after the release (T025: the reference's take and `config-drift` exit 0; T026: the families, accepted as CI runs it). 4: squash-merged into `develop` as `b73fbc68` (T022; `git merge-base --is-ancestor` finds it on `origin/develop`), the branch kept, on `origin` too; `develop`'s CI and CI from scratch passed on it (T023). 5: the plan names a release (D5, FR-011): 0.1.21.dev1, its tag `v0.1.21.dev1` at `77ad6397` containing the squash; every run it started passed (`release-watch` exit 0, T024 and T025); the reference took it (`49eae3d` "Take 0.1.21.dev1" on its `develop`, whose `.csis-version` reads 0.1.21.dev1) with `config-drift` exit 0 (T025). 6: `spec.md`'s status line and row 020 of `specs/README.md` say complete, 2026-12-09. These closing records are on the kept branch; they reach `develop` on the operator's word |

---

## Phase 1: Setup

- [X] T001 Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/020-identity-refusal-without-secret .claude/worktrees/020 develop`. In the worktree, `unset VIRTUAL_ENV`, strip the main checkout's `.venv` from `PATH`, and run `just init`. Record the start commit
- [X] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (at `556600d9`: 2,776 passed), the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (research R10's commands: `wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`); if any figure differs from `specs/020-identity-refusal-without-secret/plan.md`'s "Today" column, write the start commit's figures there

---

## Phase 2: Foundational (the test helpers, and the forms worded once)

**Purpose**: what both stories' tests and refusals share (research R8,
contracts/identity-reader.md).

- [X] T003 In `tests/test_encrypted_values.py`, after specification 019's no-warning section, start a section headed `# ---- a refused identity never repeats the key (specification 020)` with four helpers:
  - `_secret_runs(key: str) -> set[str]`: every run of 8 characters of `key[len("AGE-SECRET-KEY-1"):]`, lower-cased;
  - `_holds_part_of(key: str, text: str) -> bool`: whether any of those runs is in `text.lower()`;
  - `_cli(args: list[str], identity_value: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]`: runs `[sys.executable, "-c", "from cs_image_system.system.cli import app; app()", *args]` with `os.environ` plus `CSIS_CONFIG_IDENTITY` set to `identity_value`, capturing stdout and stderr as text, `timeout=300` (as `_under_warnings_as_errors` does, without `-W error`);
  - `_wrong_values(key: str) -> list[str]`: the ten recognised mistakes, so T005 and T006 share one list: `f'"{key}"'`; `f"'{key}'"`; `f'" {key} "'`; `f"export CSIS_CONFIG_IDENTITY={key}"`; `f'export CSIS_CONFIG_IDENTITY="{key}"'`; `f"CSIS_CONFIG_IDENTITY={key}"`; `f"CSIS_CONFIG_IDENTITY='{key}'"`; `key.lower()`; `key[:20].lower() + key[20:]`; `f"mine: {key}"`.

  Add one case proving the helper: `_holds_part_of(k, str(k))` and `_holds_part_of(k, str(k).lower())` are true, and `_holds_part_of(k, "AGE-SECRET-KEY-1")` is false
- [X] T004 In `packages/base/src/cs_image_system/base/encryption.py`, word the four forms once (research R8): a module constant `_FORMS` holding "the AGE-SECRET-KEY-1 string, an identity file, an identity file's content, or a directory of *.age-identity files". The not-set refusal in `identities_from_env` (line 155) uses it. Its class (`MissingIdentityError`) and the rest of its words stay

---

## Phase 3: User Story 1 - A wrong identity value is refused without the key in the message (Priority: P1) 🎯 MVP

**Goal**: no refusal repeats any part of a key (FR-001, FR-002, FR-003,
FR-005, FR-006, FR-007); the command line's tracebacks show no local
variables (D2).

**Independent Test**: quickstart steps 1, 2, 3 and 5; the tests of T005
and T006.

- [X] T005 [US1] In the section T003 started, add the reader's cases, each with a key made for the test (`k, _ = _keypair()`, `key = str(k)`), calling `identities_from_env({IDENTITY_ENV: value})`:
  - **The recognised mistakes** (parametrised over the index into `_wrong_values(key)`, FR-001, FR-002, FR-005, SC-002): each raises `MissingIdentityError`; neither its message nor any chained exception's message holds part of the key (`_holds_part_of`); the message carries `IDENTITY_ENV` and `_FORMS` (imported from the module), the names SC-002 asks for. No sentence is asserted (Constitution IX).
  - **The library's refusals** (FR-006, FR-005): `key + " # mine"`; `key[:-3] + ("Q" if key[-3] != "Q" else "P") + key[-2:]` (a damaged checksum); `key[:-10]` (truncated). Each raises `ValueError` that is not a `MissingIdentityError`, its `__cause__` a `pyrage.IdentityError`; neither message holds part of the key.
  - **A path is named** (FR-003, D1): `str(tmp_path / "nowhere" / "me.age-identity")` and `"~/nowhere-020/me.age-identity"` each raise `MissingIdentityError` whose message holds that value, `IDENTITY_ENV` and `_FORMS`. With `monkeypatch.chdir(tmp_path)`, `".age-identiy"` (relative, starting with `.`) is named too.
  - **Any other value is withheld** (D1): `"key.txt"` (no `/`, does not exist) raises `MissingIdentityError` whose message does not hold `key.txt`, and holds `IDENTITY_ENV` and `_FORMS`.
  - **A blank value is not set** (FR-007): with `monkeypatch.chdir(tmp_path)` and `tmp_path / "me.age-identity"` holding a valid identity, the values `" "`, `"\t"` and `"\n\n"` each raise `MissingIdentityError` whose message holds `IDENTITY_ENV` and `_FORMS` (today each is read as that directory and opens values with its identity, research R7).

  Run them and record which fail today: the ten mistakes (each repeats the key), the withheld name and the blank values; the library's refusals and the named paths pass
- [X] T006 [US1] In the same section, add the command line's cases with `_cli` (FR-001, FR-005, contracts/identity-reader.md "The commands"). The marker is `encrypt_value("cli 020", FIXTURE_RECIPIENTS)`; the key is the fixture's TEST key, read from `FIXTURE_CONFIG / ".age-identity"` (its `AGE-SECRET-KEY-1` line):
  - `decrypt <marker>`, parametrised over `_wrong_values(key)` (ten values, SC-001): exit 1; stdout and stderr hold no part of the key, and hold `CSIS_CONFIG_IDENTITY`;
  - `decrypt --json`, stdin `{"s": <marker>}`, with `f"export CSIS_CONFIG_IDENTITY={key}"`: exit 1, no part of the key, `CSIS_CONFIG_IDENTITY` held;
  - `--root-dir <FIXTURE_CONFIG> validate` with `f'"{key}"'`: exit 2, no part of the key, `CSIS_CONFIG_IDENTITY` held;
  - `--root-dir <FIXTURE_CONFIG> --verbose validate` with `f'"{key}"'`: exit 1 (the traceback's run, as today), no part of the key in its output, traceback included;
  - `--root-dir <FIXTURE_CONFIG> reencrypt --dry-run` with `f'"{key}"'`: exit 1 (`reencrypt: NOTHING written -- …`, `cli.py:857-859`), no part of the key (FR-001's `reencrypt` route; `mask` and `materialize` load nothing and print the refusal under their own prefixes, exit 1, covered at convergence by T033).

  Run them and record which fail today (every one repeats the key; research R1 measured the load and the `--verbose` load)
- [X] T007 [US1] In `packages/base/src/cs_image_system/base/encryption.py`, make the reader follow the data model's order (rows 1, 3 to 7; row 2 is T011's):
  - `identities_from_env`: a value that is empty after `.strip()` gets the not-set refusal (FR-007), before `_identities_for` is called.
  - `_identities_for(value)`, on the trimmed value: a value starting with `AGE-SECRET-KEY-1` is read as today (row 3; T011 later puts row 2 before it). Else, a value holding `age-secret-key-` in any letter case is refused with `MissingIdentityError` naming each recognised mistake, quoting data-model.md: quotes when "the value, or what follows an assignment's `=`, starts with `"` or `'`"; an assignment when "the value holds `CSIS_CONFIG_IDENTITY=`, or starts with the word `export` and a space"; the letter case when "the value holds `age-secret-key-1` in some case other than `AGE-SECRET-KEY-1`"; otherwise "the value holds a key with other text". Each says what to give instead, names `CSIS_CONFIG_IDENTITY` and lists `_FORMS`, and never includes the value (row 4). A directory and a file are read as today (rows 5, 6). Anything else (row 7) is refused with `MissingIdentityError` naming `CSIS_CONFIG_IDENTITY` and `_FORMS`, and naming the value only when it "reads as a path" (data-model.md: "one line, holding no `age-secret-key-` in any letter case, and holding a `/` or starting with `~` or `.`"); otherwise it gives the value's length in characters (D1).
  - The docstrings of the module (lines 14-17) and of `_identities_for` (lines 132-134) name the forms as `_FORMS` does (Constitution X).

  Then T005's cases pass
- [X] T008 [P] [US1] In `packages/system/src/cs_image_system/system/cli.py` (line 141), add `pretty_exceptions_show_locals=False` to `app = typer.Typer(...)`, with a comment: a traceback must never print a local variable, an identity's value among them; the packages admit `typer>=0.26`, whose oldest default was not checked (D2, research R4)
- [X] T009 [US1] Checkpoint: `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_load_failures.py tests/test_golden.py -q` passes; T005's and T006's cases pass; the goldens are unchanged. `just typecheck`: 0 errors; `just lint` clean

---

## Phase 4: User Story 2 - An identity file's content in the variable opens values (Priority: P2)

**Goal**: the fourth form (FR-004), opening what the file's path opens
(SC-007).

**Independent Test**: quickstart step 4; the tests of T010.

- [X] T010 [US2] In the section T003 started, add the fourth form's cases (importing `INLINE_MARKER_RE` where the file does not yet):
  - **It opens** (FR-004): with `k, pub = _keypair()` and `content = f"# created: 2026-12-07\n# public key: {pub}\n{k}\n"`, `decrypt_marker(encrypt_value("v", [pub]), identities_from_env({IDENTITY_ENV: content}))` is `"v"`; the same with `content.replace("\n", "\r\n")`.
  - **It opens what the path opens** (SC-007): every marker that `INLINE_MARKER_RE` finds in any file under `tests/fixtures/config` (53 at `556600d9`, in 8 files) gives the same result through `decrypt_marker` whether the identities come from `identities_from_env({IDENTITY_ENV: <the fixture's .age-identity path>})` or from `identities_from_env({IDENTITY_ENV: <that file's content>})`: the same plaintext, or the same class of refusal. Record the count.
  - **Content it cannot use is refused as a file's text is** (US2 scenario 3, FR-009): content whose key line is lower-cased (with `\n` and again with `\r\n` line endings), and content with no key line (comment lines only), each raise `MissingIdentityError`; content whose key line is damaged raises `ValueError` that is not a `MissingIdentityError` (FR-005's one exception). None of their messages, nor a chained one, holds part of the key.

  Run them before T011 and record which fail: the content that should open and the fixture's markers compared both ways (the content refused as a value holding a key with other text), and the damaged key line (refused as a `MissingIdentityError` instead of the library's `ValueError`)
- [X] T011 [US2] In `_identities_for` (`packages/base/src/cs_image_system/base/encryption.py`), before the single-line rules: a trimmed value of more than one line (`len(value.splitlines()) > 1`) is read with `_parse_identity_text(value, f"{IDENTITY_ENV} (an identity file's content)")` and returned as a one-element tuple, as a file is (data-model.md row 2, research R6). Then T010's cases pass
- [X] T012 [US2] Checkpoint: `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_gen_age.py tests/test_docs_examples.py -q` passes

---

## Phase 5: Polish & Cross-Cutting Concerns

- [X] T013 [P] Correct the statements the change makes false (plan, "Statements this change makes false"; Constitution X), each list naming the four forms (D3: where it stands):
  - `docs/CONFIGURATION.md` "The identity" (lines 2644-2648): the fourth form, and one sentence: a refusal names a path that does not exist, and never repeats a value that could hold a key;
  - `docs/OPERATIONS.md` (line 4327);
  - `packages/system/README.md`: lines 875 and 964 (the forms); line 1236 (the refusal, quoted without `<value>`: it names the variable and the forms, and the value only when it is a path); lines 1265-1266 (the not-set refusal's forms);
  - `packages/engine/README.md`: line 756 (the forms); lines 1132-1133 (the refusal, quoted without `<v>`);
  - `packages/packer-plugin/README.md` (line 512).

  Record a search of `docs/`, `README.md` and `packages/*/README.md` for "an identity file, or a directory" and "identity file or a directory" (the old lists and the old refusal) that finds nothing
- [X] T014 Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass
- [X] T015 `just sdk-bump kit last`: the kit becomes 0.2.10, its `cs-image-system-base==0.2.9` pins move, and the lock follows (D5, research R9). Record the new version, the number of pins moved, and that the contract's version did not move
- [X] T016 Run `just test` to a log. Record the pytest line (no `skipped`), the type check at 0 errors and every isolated run. Then run `just full-test` to a log (28 minutes at specification 019) and record its result (SC-005); the release keeps the lighter gate (D5). Measure the budget again and add an "Actual" column to the plan's budget table, with a reason for any figure outside its range
- [X] T017 Walk quickstart steps 0 to 6 on the final code and record each result: every `leaks` count, every exit code, and the words of one refusal of each kind read against SC-002's last sentence (the mistake is named; the variable and the forms are the tests')
- [X] T018 Run `/speckit-converge 020` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found
- [X] T019 Bring the specification's files up to date: the status line of `specs/020-identity-refusal-without-secret/spec.md`, and row 020 of `specs/README.md` (its State, Tasks, Converged and Last converge check), with the date
- [X] T020 **The operator's word**: commit and push the branch
- [X] T021 The branch's CI passes on every job
- [X] T022 **The operator's word**: back up the workspace file, then squash-merge `feature/020-identity-refusal-without-secret` into `develop` with git-flow, keeping the branch: `--squash --keep --push`, the message the outcome, then `---`, then the plan verbatim. Run `just init` between the squash and its commit if the commit's hook fails at import (specification 019's trap: the lock's kit moved). `git diff develop feature/020-identity-refusal-without-secret` is empty; the workspace file compares equal to its backup
- [X] T023 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [X] T024 **RELEASE**, the operator's word (D5; FR-011): the next development release after the newest one published, `just release patch`, with the lighter gate unless the operator says `--full`. Then `GH_PAGER=cat just release-watch <version>`: every run it started passes (it reads the reference's push run only)
- [X] T025 **The operator's word**: the reference configuration takes the release, and `config-drift` exits 0 (FR-011, SC-006). Record the take and the drift check
- [X] T026 Walk quickstart step 7 for the families (SC-006, FR-011): the AWS family, the Google Cloud family and the Okta plugin, each in a throwaway clone with `cs-image-system-base` upgraded to 0.2.10 in its lock. Each `just test` passes, with nothing of theirs changed
- [X] T027 The definition of done (constitution 1.4.0): every task checked and recorded; the converge condition met (T018); the quickstart walked (T017, T026); squash-merged (T022); released and taken (T024, T025). Then `spec.md`'s status line and row 020 of `specs/README.md` say **complete**, with the date

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2** (T003 before any story's tests; T004
  before T007's refusals list the forms).
- **US1**: T005 and T006 are written and seen to fail before T007;
  T008 can go beside T007; T009 closes it.
- **US2** needs Phase 2. Its tests (T010) can be written beside US1's;
  T011 goes after T007, which it places itself before in the reader's
  order; T012 closes it.
- **Phase 5**: T013 can go beside either story; T014 after T013; T015
  after both stories; T016 and T017 after T015; T018 after T017; then
  T019 to T027 in order, each the operator's word where it says so.

## Parallel Opportunities

- T008 (`cli.py`) beside T007 (`encryption.py`).
- T013 (the documents) beside US1 and US2.
- T005, T006 and T010 all write `tests/test_encrypted_values.py`, so
  they are not run in parallel with each other.

## Implementation Strategy

- **MVP**: Phases 1 to 3. Every wrong value that holds a key is refused
  without repeating it, on every route, and a blank value is not read
  as the current directory. That alone closes the leak (US1).
- Then US2 (the fourth form), the documents, the version, the proof,
  convergence, the merge, the release and its take.

---

## Phase 6: Convergence

From T018's first run (2026-12-07, an independent read-only reader, each
finding checked before it was appended). Done before T020.

- [X] T028 Give a load's identity refusal a remedy that is true when `CSIS_CONFIG_IDENTITY` is set, keeping the `.envrc` remedy for an unset or blank value only, in `packages/engine/src/cs_image_system/engine/commands/load_failures.py` (`IDENTITY_REMEDY`, its docstring) and `packages/system/README.md`'s load passage, per FR-002, FR-005 (contradicts, MEDIUM)
- [X] T029 Read an existing file or directory before refusing a single-line value as a key given the wrong way, so a path whose name holds `age-secret-key-1` is read as on `develop`, in `_identities_for`; add a case for a file and a directory so named, and correct data-model.md's order, per FR-008 (contradicts)
- [X] T030 Refuse a value that holds `age-secret-key-` but no `age-secret-key-1` (a post-quantum `AGE-SECRET-KEY-PQ-1...` key from `age-keygen -pq`) as a key of a kind the kit does not read, never as "other text", without repeating it; add a case, per FR-002 (contradicts)
- [X] T031 Reword `docs/CONFIGURATION.md` "The identity", `packages/system/README.md`'s credentials line and `_identities_for`'s docstring to match the code: the forms listed by the kit's own refusals, a path named when it has a `/` or a leading `~` or `.`, an existing file or directory named, per FR-010, Constitution X (contradicts)
- [X] T032 Correct `packages/engine/README.md`'s "At load" exit code for the identity refusals (exit 2), and name in `packages/system/README.md` a key line the library cannot read (exit 1, `Error reading config file`, a traceback), per FR-010, Constitution X (contradicts)
- [X] T033 Correct `contracts/identity-reader.md`'s route table (`reencrypt`, `mask` and `materialize` do not load: each prints its own prefix, exit 1) and T006's note; add `mask` and `materialize` command-line cases holding no part of the key, per FR-001 (partial)
- [X] T034 Add a command-line load case with identity-file content whose key line is damaged: exit 1, no part of the key in the output, traceback included, per SC-001, FR-005 (partial)
- [X] T035 Drop the hand-kept count of forms from `docs/OPERATIONS.md` ("the four forms") and `packages/base/README.md` ("one of four forms"), per Constitution VIII (contradicts)
