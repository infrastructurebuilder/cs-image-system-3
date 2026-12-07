# Tasks: Encrypted values are opened and written by a maintained library, and print no warning

**Input**: [spec.md](spec.md), [plan.md](plan.md),
[research.md](research.md), [data-model.md](data-model.md),
[contracts/encryption.md](contracts/encryption.md),
[quickstart.md](quickstart.md)

**Tests**: requested. Each story ends in a test the quickstart names (plan,
Constitution II and IX). The refusals are pinned on today's library
before it is replaced, so "as today" is shown rather than claimed.

## Format: `[ID] [P?] [Story] Description`

- **[P]**: can run in parallel (different files, nothing unfinished it
  depends on)
- **[Story]**: the user story it serves (US1 to US3)
- Every path is relative to the repository root.

## Working rules

- The work is on `feature/019-replace-age-with-pyrage`, started from
  `develop` at the commit that holds this file, in a linked worktree
  (`.claude/worktrees/019`). The shared checkout keeps the operator's
  own uncommitted files and stays on `develop`.
- The plan's decisions D1 to D7 are taken at their defaults (the
  operator, 2026-12-07).
- **Nothing is pushed, merged, released or taken** by a task here
  except those marked as the operator's word. Nothing is committed
  unless the operator asks.
- No test asserts a sentence (Constitution IX). A refusal is asserted by
  its class, the point where it is raised, and the names its message
  carries.
- No test needs the `age` tool or the index. Those checks are the
  quickstart's (D6).
- No test greps the repository for `import age`. The lock no longer
  holds the library, so any import of it fails (plan, Principle IX).
- Versions: the kit moves 0.2.8 -> 0.2.9 (`just sdk-bump kit last`).
  The contract does not move. The system's release follows on the
  operator's word (D7).
- Run Python as `uv run --no-sync python`. Iterate with `just test-one`.
  The acceptance tests are `just test`, which takes 7.5 to 10 minutes.

## Records

Filled in as tasks complete.

| Task | Record |
| --- | --- |
| D1-D7 (decided) | 2026-12-07, the operator: "Take the defaults for all 019 decisions". In force: `pyrage>=1.4,<2`; `no-build-package = ["pyrage"]`; `pyrage-stubs` in `dev`; armored refused as today; a bad key refused as a `ValueError` naming its source; the cross-implementation checks in the quickstart; the kit 0.2.9 and the next development release with the lighter gate |
| SC-005 (reworded) | 2026-12-07, the operator: "SC-005: reword". The spec's SC-005 covers the environments that install the kit this change makes, and names the low-end runs that keep the old kit (research R11); a Clarifications entry records it; the spec's branch line says the branch starts with implementation |
| Analysis fixes | 2026-12-07, the operator: "019 fixes: apply", after `/speckit-analyze 019` (1 critical, 1 high, 2 medium, 9 low). C1: T003 asserts the refusals' classes and the names their messages carry, not their wording (Constitution IX). H1: T018 runs `just full-test` on the branch (SC-005); the release keeps the lighter gate (D7). M1: T009 also proves loading (`decrypt_tree`) and rotating (`rotate_text`) under warnings-as-errors (FR-002, US1). M2: T002 measures the budget again at the start commit; the release before this one and the next are read from the index when they are needed (T019, T026, quickstart steps 4 and 5, plan D7). The nine low findings were not applied |
| T001 | 2026-12-07. The shared tree read first; the workspace file backed up to the scratchpad's `ws/`. The branch started in `.claude/worktrees/019` from `develop` at `d1f2c531`, the start commit. `just init` exit 0 |
| T002 | Before any change, at `d1f2c531`: 2,756 passed and 24 warnings in 447 s; 2 `CryptographyDeprecationWarning` lines in the log (`age/openssh_keys.py`, lines 20 and 83); lint clean; the type check 0 errors; the eight isolated runs passed (core 524, the kit alone 2, the roots high 8, the collectors high 42, the roots low 8, docker high 75, docker high copied 75, docker low 42). The budget measured again; the plan's "Today" column holds the start commit's figures |
| T003-T017, how | Done by an implementer agent in an isolated worktree, then moved onto the branch as one diff, every file checked byte for byte against the agent's. `just init` after the move exit 0 (`pyrage` 1.4.0, the kit 0.2.9). An early `just test` on it: 2,773 passed, no warning, lint clean, 0 type errors, the eight isolated runs passed |
| T003 | On `age` 0.5.1, the six cases: 3 passed (the armored marker refused as a `ValueError` that is no `MissingIdentityError`; the bad key in the variable refused as a `ValueError`; no recipients refused naming `encryption.recipients`). 3 failed, as expected, each because the message did not name its source: the identity file's path (the old message was the library's "invalid Bech32 payload length") and the two recipients. D5 is new |
| T004 | `tests/test_gen_age.py`, 7 cases: 7 passed on `age` 0.5.1, with its two DSA warnings |
| T005 | The kit takes `pyrage>=1.4,<2`; the root's `[tool.uv]` holds `no-build-package = ["pyrage"]` with its reason; `pyrage-stubs>=1.4,<2` joins `dev`. `just init`: nothing built but the workspace's own packages. Left the environment: `age` 0.5.1, `bcrypt`, `certifi`, `cffi`, `charset-normalizer`, `cryptography`, `pycparser`, `pynacl`, `requests`, `setuptools`, `urllib3`; arrived: `pyrage` 1.4.0, `pyrage-stubs` 1.4.0. The lock lost `age`, `bcrypt`, `pynacl` and `setuptools`; it keeps `cryptography` 51.0.1 for the Okta plugin and `google-auth` (R8), which the default environment does not install. A deviation: `reuse lint` then failed with `NoEncodingModuleError`, because `charset-normalizer` had come only through `age`'s `requests` and this machine has no `libmagic`; `dev` now declares `reuse[charset-normalizer]>=6.2.0` |
| T006 | `encryption.py` on `pyrage`, reached as `pyrage.x25519`. A key line the library cannot read is a `ValueError` naming its source, raised from `pyrage.IdentityError`. A marker whose bytes do not start with the binary header is refused as one no identity opens (D4). Each identity is tried alone, so the count stays. Each recipient is parsed alone, a `pyrage.RecipientError` becoming a `ValueError` naming it; no recipients are refused before the library is called. `io` dropped; the docstring names the `age` tool and no script. `pyrage.EncryptError` is not wrapped: the library raises it only for an empty list, which the kit refuses first |
| T007 | `_keypair` makes its pair with `pyrage.x25519.Identity.generate()`; every `private_string()` became `str(k)` |
| T008 | The seven files: 102 passed; the goldens unchanged; the committed markers open. `tests/test_gen_age.py`: 7 failed, as expected (the script still imported `age`). The type check 0 errors and 0 warnings; lint clean once `reuse` had its encoding module (T005) |
| T009 | Four cases under `-W error`: the round trip, `decrypt --json` through the entry point, `decrypt_tree` over the fixture's roster, `rotate_text` over it. 4 passed. The old library fails (a) at import: `import age.file` under `-W error` raised `CryptographyDeprecationWarning` from `age/openssh_keys.py` line 20 (R1) |
| T010 | `just test-one tests/test_encrypted_values.py -q`: 19 passed, no warning in the summary line |
| T011 | `bin/gen_age.sh` on `pyrage>=1.4,<2`; every file, mode, line and exit as it was; its docstring names `pyrage` and the standard format. `tests/test_gen_age.py`: 7 passed. Run as a script, it printed one `age1…` key |
| T012 | `bin/crypt_age.sh` and `bin/rotate_age.sh` removed |
| T013 | `docs/CONFIGURATION.md` and `docs/OPERATIONS.md` corrected. A search for `crypt_age` and `rotate_age` over `docs/`, `README.md`, `packages/*/README.md` and `bin/` finds neither; outside `specs/` the tree holds neither name |
| T014 | The six files: 146 passed. `ls bin/` shows `gen_age.sh` alone |
| T015 | `packages/base/README.md` names `pyrage` among the declared dependencies and says once that it is compiled: prebuilt where the library publishes a package for the platform (its files on PyPI say which), built from source with a Rust toolchain elsewhere. No platform list. `docs/OPERATIONS.md` "Installing a release" links to it |
| T016 | The documentation tests: 120 passed; `just lint` clean |
| T017 | `BUMPVERSION_ALLOW_DIRTY=true just sdk-bump kit last`, because the recipe refuses a tree with uncommitted work: the kit 0.2.8 -> 0.2.9, its ten `==0.2.8` pins moved, the lock followed. The contract stays 0.5.6; the surface check reported nothing |
| Review | 2026-12-07, before T018: a review workflow read the change for the module, the tests, the documents, the packaging and completeness, and a second reader tried to refute each finding. Fixed: (1) a recipient of small order (the zero key, `age1qqqq…5cu47z`) made the library panic, a `BaseException` past `except Exception` with a line on stderr blaming the RNG; it is now refused as a `ValueError` naming it after the library parses it and before it encrypts; (2) a secret key given as a recipient is refused without the message repeating it; (3) the two bad-key tests assert the cause, `pyrage.IdentityError`, that the refusal is no `MissingIdentityError`, and the variable's name; (4) a directory of two identities, the first not opening the value, is tested, and the count when none opens; (5) the key maker's tests run under umask 0 and check the recipient file after `--force`; (6) `docs/QUICKSTART.md` links to the kit README's note, and the plan's Principle X list names it. The affected tests: 213 passed; the type check 0 errors; lint clean |
| T018 | 2026-12-07, after the review's fixes. `just test`: 2,776 passed in 331 s, no `skipped`, no warning; lint clean; the type check 0 errors; the eight isolated runs passed with T002's counts; `grep -c CryptographyDeprecationWarning` on its log gives 0, against 2 at T002 (SC-001). `just full-test`, 10:30 to 10:58, after the cloud session's refresh: passed, 12 legs ran (dev-pin-resolves, test-cloud-starters, test-quickstart, test-docker-live, test-mods, test-posix-accounts, test-bake-steps, runner-image, test-docker-bake, test-docker-cycle, dry-run-all, state-query-strict); nothing applied in a cloud. Its log holds 2 `CryptographyDeprecationWarning` lines, both from `ansible-core`'s own `_ssh_agent.py` (`ansible-playbook --version` in the quickstart leg's tool directory), not from the system. The budget measured and the plan's "Actual" column written |
| T019 | 2026-12-07, after the review's fixes, the `age` tool v1.3.2. Step 1: `init: ok`, nothing built but the workspace's own packages; the guard's line (`pyproject.toml` line 109); `pyrage` 1.4.0 and `pyrage-stubs` 1.4.0 listed, no `age` (and no `cryptography` in the default environment). Step 2: `encrypt exit 0`, `0`, `quickstart 019 / decrypt exit 0`, `0`. Step 3: the `age` tool printed `quickstart 019`. Step 4: `prev` 0.1.19.dev1 printed `quickstart 019`, its stderr the two DSA warnings and `Ignoring unknown recipient type 'm-grease'` (R3). Step 5: two `age1…` lines; `again: exit 1`; the directory 700, each identity 600, each recipient file 644 (`recipients.txt` 644, as created); `2`; `two of two` three times (the system with the first identity, the `age` tool with the second, 0.1.19.dev1 with the second); `bin/` holds `gen_age.sh` alone. Step 6: the four files, 51 passed; `just test` is T018's run; 0 warning lines; no golden file in the diff. The CI half of step 1 is T023's |
| T020 | 2026-12-07, `/speckit-converge 019`: three independent read-only readers (the spec; the plan with its research, data model and contract, and a walk of the release; the tasks with the constitution), each finding checked by a second reader trying to refute it, then by the orchestrator. 13 findings: 11 confirmed, coming to six tasks (Phase 7, T030-T035); 2 refuted as wording inside the plan (the range's second statement, in `bin/gen_age.sh`'s inline metadata, which T011 asks for; the Summary's and Project Structure's wording from before the review). Converged: no, tasks appended. Open points (a) and (c) below became T031 and T030 |
| T021 | 2026-12-07: `spec.md`'s status line and row 019 of `specs/README.md` say in progress, 25 of 35 tasks; the row ❌ (the run appended tasks), 35 tasks, its last converge check 2026-12-07, its branch a local worktree not yet pushed |
| T022 | 2026-12-07, the operator: "commit and push 019": the branch committed, this record with it, and pushed to `origin` |
| T023 | 2026-12-07, CI run 47879863597 on `3f981bd7`: all six jobs passed (verify, core-alone, terraform-alone, docker-alone, quickstart, live). The `quickstart` job, in an `ubuntu:24.04` container: `just init` installed 71 packages, `+ pyrage==1.4.0`, nothing built but the workspace's own packages, no `age`. The `verify` job, in the runner image (AlmaLinux 10): the same, `+ pyrage==1.4.0`, nothing else built, no `age` (FR-008, SC-005). CI from scratch runs on `develop` (T025). The AWS family's CI on its T031 branch passed (run 47879586577); the Okta plugin's CI runs on its `develop` and on pull requests only |
| T024 | 2026-12-07, the operator: "merge 019 then merge the families' change". A deviation: the squash was made by hand (`git merge --squash`, one commit, `git push origin develop`), not by git-flow's finish, because the shared checkout held the operator's uncommitted `GOALS.md`; the result is the same. The pre-commit hook refused the first commit: the shared checkout's environment, synced before the merge, had no `pyrage`, and `public-safe` failed at import (`ModuleNotFoundError`). `just init` there brought it to the merged lock (`pyrage` and `pyrage-stubs` in, `age` and what came only with it out), and the commit passed the hook. `4fdbd1e9` on `develop`: the outcome, `---`, the plan verbatim; the author noreply; `git diff develop feature/019-replace-age-with-pyrage` empty; pushed (`d1f2c531..4fdbd1e9`). The branch kept; it took `develop` (`216cc819`) before this record |
| T025 (in progress) | 2026-12-07, on `4fdbd1e9`: CI run 47886744349 passed all six jobs (verify, core-alone, terraform-alone, docker-alone, quickstart, live). CI from scratch, run 47886744512, was still running when this was recorded |
| T031 (in progress) | 2026-12-07, the operator: "pick #3", change the families. The AWS family and the Okta plugin, each on `feature/019-reuse-encoding-module` from its `develop`: `dev` declares `reuse[charset-normalizer]>=6.2.0` with the reason; `just lock` changed only that (`reuse` gains the extra; `charset-normalizer` stays locked). `uv tree --invert --package charset-normalizer` now names two requirers in each, `requests` (through `age`, which leaves with the kit 0.2.9) and `reuse` by its extra. `just init` and `just test` pass in each, lint first: the AWS family 261 passed, the Okta plugin 235 passed, each with the old kit's two DSA warnings. Recorded as a Clarification, in FR-010 and SC-006 as their one exception, in research R8, T028 and quickstart step 7. Committed and pushed on the operator's word ("commit and push the families' change"): the AWS family `51c8a56`, the Okta plugin `6c8c592`, each on `feature/019-reuse-encoding-module`. Merged on the operator's word ("merge 019 then merge the families' change") with git-flow's finish, `--squash --keep --push`, the message the outcome, `---`, this task verbatim: the AWS family `9d20c11`, the Okta plugin `febd41e`, each on its `develop`, each `git diff` against its kept branch empty. Their `develop` CI passed: the AWS family run 47886866554, the Okta plugin run 47886905598 (its first with the change). Left: a passing `reuse lint` in a throwaway clone of each on the kit 0.2.9, which T028's `just test` gives, lint first |
| T032 | Quickstart step 7 upgrades every `cs-image-system-*` package a clone's lock holds (the AWS family's lock names 16), and a family's line says FAILED unless the kit is 0.2.9 with `pyrage` and without `age`. Walked at T028 |
| T033 | Quickstart step 5 extended and walked as written, `prev` 0.1.19.dev1: `two of two` five times, the system with the first identity, then the `age` tool and 0.1.19.dev1 each with either identity; `again: exit 1`; `2`; `bin/` holds `gen_age.sh` alone |
| T034 | `contracts/encryption.md` (the `encrypt_value` row) and `data-model.md` (Recipient, Refused) name the two refusals the review added |
| T035 | The Review record's item (1) corrected: refused after the library parses it and before it encrypts |
| Review, open | For the operator: (a) the AWS family and the Okta plugin lose `charset-normalizer` too once they take the kit 0.2.9, and on this machine, with no `libmagic`, their `reuse lint` would fail; settled by T031 (each declares the module, merged to its `develop`). (b) The no-build guard covers the lock; the isolated runs and an install resolve `pyrage` afresh (CI's containers have no Rust toolchain, so a missing Linux wheel still fails there). (c) No planned step counts warnings with an install of the published release (SC-001); for T020 and T027. (d) Not this change's: the refusal of an unrecognised `CSIS_CONFIG_IDENTITY` repeats its value, secret key included; FR-006 keeps refusals as today |

---

## Phase 1: Setup

- [X] T001 Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/019-replace-age-with-pyrage .claude/worktrees/019 develop`. Run `just init` there and record the start commit
- [X] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (at `e4726828`: 2,774 passed and 24 warnings, each `CryptographyDeprecationWarning` from `age/openssh_keys.py`), the type check (0 errors) and each isolated run's line. Measure the Budget again at the start commit. If spec 007 or anything else merged into `develop` after `e4726828`, write the new figures and the start commit into the "Today" column of `specs/019-replace-age-with-pyrage/plan.md`

---

## Phase 2: Foundational (today's behaviour pinned, then the library replaced)

**Purpose**: the kit on `pyrage`, with every refusal as it is today
(FR-001, FR-003, FR-006, contracts/encryption.md).

- [X] T003 In `tests/test_encrypted_values.py`, with today's library still installed, add these cases:
  - **An armored marker is refused.** Build one from a marker `encrypt_value` made: wrap its decoded bytes in age's armor (`-----BEGIN AGE ENCRYPTED FILE-----`, standard base64 in 64-column lines, `-----END AGE ENCRYPTED FILE-----`), then base64 that text into `ENC[age:…]`. With the right identity set, `decrypt_marker` raises `ValueError` and not `MissingIdentityError` (the class a value encrypted to someone else gets), its message naming `CSIS_CONFIG_IDENTITY` (plan D4, research R5).
  - **A bad key line is refused.** `CSIS_CONFIG_IDENTITY` set to `AGE-SECRET-KEY-1QQQQ`: `decrypt_marker` raises `ValueError`. With the variable naming an identity file whose key line is `AGE-SECRET-KEY-1QQQQ`: `ValueError`, its message naming that file's path (D5).
  - **A bad recipient is refused.** `encrypt_value("x", [<an ssh-ed25519 public key line>])` and `encrypt_value("x", ["age1qqqq"])` each raise `ValueError` naming the recipient (D5).
  - **No recipients**: `encrypt_value("x", [])` raises `ValueError`, its message naming `encryption.recipients`, as today.

  Run them and record: the classes and the armored refusal hold today; the two messages naming their source fail (D5 is new)
- [X] T004 [P] Create `tests/test_gen_age.py` with the SPDX header its neighbours carry. It runs `bin/gen_age.sh` with the workspace's interpreter (`[sys.executable, "bin/gen_age.sh", …, "--dir", <tmp>/k]`, research R10). The script must do what data-model.md's "Key pair made by `bin/gen_age.sh`" says:
  - holder `one`: exit 0, and stdout is exactly one line, the `age1…` key;
  - `<tmp>/k` has mode 0o700. `one.age-identity` has mode 0o600, its lines `# created: …`, `# holder: one`, `# public key: <the key>`, then one line starting `AGE-SECRET-KEY-1`;
  - `one.age-recipient` has mode 0o644 and holds the key and a newline. `recipients.txt` holds `<the key>  # one`;
  - a second run for `one` exits 1 and changes no file. With `--force` it writes a new key and appends a second line to `recipients.txt`;
  - `--label "Pat Trip <pat.trip@example.org>"` (the script's own help example) is written on the `# holder:` line and as the `recipients.txt` comment;
  - the holders `""`, `a/b` and `.x` each exit 2;
  - the pair opens a value: `encrypt_value("v", [<the key>])`, then `decrypt_marker(<marker>, _identities_for(str(<the identity file>)))` returns `"v"`.

  Run it and record that it passes on today's library
- [X] T005 Replace the library (D1, D2, D3):
  - in `packages/base/pyproject.toml`, `"age>=0.5"` becomes `"pyrage>=1.4,<2"`;
  - in `pyproject.toml`, a `[tool.uv]` table holds `no-build-package = ["pyrage"]`, with a comment saying why: every `just init` then proves the prebuilt package (FR-008, research R6);
  - `"pyrage-stubs>=1.4,<2"` joins `[dependency-groups] dev`.

  Run `just init`. Record that nothing was built and the lock's change: `age` gone; `pyrage` and `pyrage-stubs` added; `cryptography` kept for the Okta plugin and `google-auth` (R8)
- [X] T006 In `packages/base/src/cs_image_system/base/encryption.py` (contracts/encryption.md, data-model.md), add `import pyrage` once at the top, and reach `pyrage.x25519` as an attribute, never `from pyrage import x25519` (R7). Then:
  - **`_parse_identity_text`**: `pyrage.x25519.Identity.from_str(line)`. A `pyrage.IdentityError` becomes a `ValueError` naming `source` and carrying the library's reason, raised `from` it.
  - **`decrypt_marker`**: decode the marker. If the bytes do not start with `b"age-encryption.org/v1\n"`, raise today's "no identity in … can decrypt this value (N tried; it was encrypted to other recipients)" (D4). Otherwise try each identity alone with `pyrage.decrypt(raw, [ident])` under today's `except Exception`, so the count and the refusal stay.
  - **`encrypt_value`**: parse each recipient with `pyrage.x25519.Recipient.from_str`. A `pyrage.RecipientError` becomes a `ValueError` naming the recipient and the reason. An empty list is refused with today's message before the library is called. Then `pyrage.encrypt(plaintext.encode("utf-8"), keys)`, base64'd into the marker.
  - Drop `io` if nothing else uses it.
  - Correct the module docstring (lines 24-26): the marker is what the `age` tool reads and writes (`age -d -i <identity file>` on the decoded base64), and no `bin/` script is named (Constitution X).
- [X] T007 In `tests/test_encrypted_values.py`, `_keypair` makes its pair with `pyrage.x25519.Identity.generate()` and returns `(identity, str(identity.to_public()))`. Every `k.private_string()` in the file becomes `str(k)`
- [X] T008 Checkpoint:
  - `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_emit_by_reference.py tests/test_fixture_personas.py tests/test_load_failures.py tests/test_docs_examples.py tests/test_golden.py -q` passes. The goldens are unchanged (FR-007), and the committed markers open (FR-004, R4).
  - `tests/test_gen_age.py` fails here, because the script still imports `age`. Record it; T011 fixes it.
  - `just typecheck`: 0 errors and 0 warnings. `just lint` is clean.

---

## Phase 3: User Story 1 - Encrypting and decrypting print only their result, and keep working (Priority: P1) 🎯 MVP

**Goal**: no warning from any encryption path (FR-002).

**Independent Test**: quickstart step 2; the test of T009.

- [X] T009 [US1] In `tests/test_encrypted_values.py`, add a case running a subprocess under Python's `-W error`, with `CSIS_CONFIG_IDENTITY` set to the fixture's committed `.age-identity`. Its recipient is read from the fixture's `cfg/_config.yml` with `recipients_from_config(FIXTURE_CONFIG)`.
  - **(a)** `encrypt_value` then `decrypt_marker` round-trip a value: exit 0, stderr empty.
  - **(b)** The command line, through its entry point (`[sys.executable, "-W", "error", "-c", "from cs_image_system.system.cli import app; app()", "decrypt", "--json"]`, as each generated root runs at plan time): a JSON object of one marker and one plain value on stdin. Exit 0; stdout is the JSON with the plaintext; stderr names no warning.
  - **(c)** `decrypt_tree` over the fixture's encrypted roster (`tests/fixtures/config/groups/users.yaml`), which is what loading a configuration and `materialize` do: exit 0, stderr empty.
  - **(d)** `rotate_text` over that roster's text, to the fixture's recipient, which is what `reencrypt` does: exit 0, stderr empty.
  - Record the result. The old library fails (a) at import (research R1).
- [X] T010 [US1] Checkpoint: `just test-one tests/test_encrypted_values.py -q` passes, and its summary line names no warning

---

## Phase 4: User Story 2 - Every value already written still opens, and every value written now opens anywhere (Priority: P1)

**Goal**: the format and its forms unchanged (FR-003 to FR-007); the key
maker carried and the other two scripts retired (FR-012).

**Independent Test**: quickstart steps 3 to 6; T003's and T004's tests;
the goldens and the examples' test.

- [X] T011 [US2] In `bin/gen_age.sh`:
  - the inline dependency `age` becomes `pyrage>=1.4,<2`;
  - `AgePrivateKey.generate()` becomes `pyrage.x25519.Identity.generate()`, the public key `str(key.to_public())`, and the key line `str(key)`;
  - every file, mode, line and exit stays as it is;
  - the docstring's "Uses the pure-Python `age` library" (lines 27-29) says the library is `pyrage` and the format is the standard one, so the `age` and `age-keygen` tools interoperate.

  Then `just test-one tests/test_gen_age.py -q` passes
- [X] T012 [P] [US2] Remove `bin/crypt_age.sh` and `bin/rotate_age.sh` (FR-012; contracts/encryption.md, "Removed")
- [X] T013 [US2] Correct the documents that send a reader to the removed scripts (FR-012, Constitution X):
  - `docs/CONFIGURATION.md` (~2666-2667): `bin/gen_age.sh` makes a key pair, and the commands above do what the two scripts did;
  - `docs/OPERATIONS.md` (~4402-4404): the same, linking `bin/gen_age.sh` alone and naming `age -d -i <identity file>` for opening a value where the system is not installed.

  Record a search of `docs/`, `README.md`, `packages/*/README.md` and `bin/` that finds neither script's name
- [X] T014 [US2] Checkpoint: `just test-one tests/test_encrypted_values.py tests/test_gen_age.py tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q` passes. `ls bin/` shows `gen_age.sh` alone (SC-008)

---

## Phase 5: User Story 3 - An install needs no compiler where the system runs (Priority: P2)

**Goal**: the library arrives prebuilt everywhere the system runs, proven
by every `just init`; the documents say what happens elsewhere (FR-008,
FR-009).

**Independent Test**: quickstart step 1; the branch's CI, every job's
`just init` (T023).

- [X] T015 [US3] In `packages/base/README.md` (lines 48-52), the declared dependencies name `pyrage` in place of `age` (Constitution X), and the same place states once (FR-009):
  - `pyrage` is a compiled package;
  - an install takes it prebuilt where the library publishes a package for the platform;
  - elsewhere it builds from source, which needs a Rust toolchain;
  - no platform list is copied (Constitution VIII).

  `docs/OPERATIONS.md` "Installing a release" (~3312) gains one sentence linking to that note
- [X] T016 [US3] Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass

---

## Phase 6: Polish & Cross-Cutting Concerns

- [X] T017 `just sdk-bump kit last`: the kit becomes 0.2.9, its ten `cs-image-system-base==0.2.8` pins move, and the lock follows (D7, research R9). Record the new version and that the contract's version did not move
- [X] T018 Run `just test` to a log. Record:
  - the pytest line, with no `skipped`, and the type check at 0 errors;
  - every isolated run passed;
  - `grep -c CryptographyDeprecationWarning <log>` gives 0, against 2 lines (24 warnings) at T002 (SC-001).

  Then run `just full-test` to a log (25 to 29 minutes) and record its result (SC-005). This is the branch's proof; the release keeps the lighter gate (D7). Measure the budget again and write the plan's "Actual" column, with a reason for any figure outside its range
- [X] T019 Walk quickstart steps 1 to 6 on the final code and record each result. Steps 3 to 5 use the `age` tool and the release before this one from the index (D6): the newest release published when the walk starts, which quickstart step 4 reads as `prev`
- [X] T020 Run `/speckit-converge 019` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found
- [X] T021 Bring the specification's files up to date: the status line of `specs/019-replace-age-with-pyrage/spec.md`, and row 019 of `specs/README.md` (its State, Tasks, Converged and Last converge check), with the date
- [X] T022 **The operator's word**: commit and push the branch
- [X] T023 The branch's CI passes on every job. Record the `just init` line of the `quickstart` job (`ubuntu:24.04`) and of one job in the runner image (AlmaLinux 10): each installed `pyrage` with nothing built (FR-008, SC-005)
- [X] T024 **The operator's word**: squash-merge `feature/019-replace-age-with-pyrage` into `develop` with git-flow, keeping the branch: `--squash --keep --push`, the message the outcome, then `---`, then the plan verbatim. `git diff develop feature/019-replace-age-with-pyrage` is empty
- [ ] T025 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T026 **RELEASE**, the operator's word (D7; FR-011): the next development release after the newest one published, `just release patch`, with the lighter gate unless the operator says `--full`. Then `GH_PAGER=cat just release-watch <version>`: every run it started passes
- [ ] T027 **The operator's word**: the reference configuration takes the release, and `config-drift` exits 0 with every encrypted value opening under it (FR-011, SC-007). Record the take and the drift check
- [ ] T028 Walk quickstart step 7 for the families (SC-006, FR-010): the AWS family, the Google Cloud family and the Okta plugin, each in a throwaway clone with `cs-image-system-base` upgraded in its lock. Each `just test` passes, with the kit 0.2.9, `pyrage` and no `age`. Nothing of theirs changes beyond T031's one line in the AWS family's and the Okta plugin's `dev` group
- [ ] T029 The definition of done (constitution 1.4.0): every task checked and recorded; the converge condition met (T020); the quickstart walked (T019, T028); squash-merged (T024); released and taken (T026, T027). Then `spec.md`'s status line and row 019 of `specs/README.md` say **complete**, with the date

---

## Dependencies & Execution Order

- **Phase 1**, then **Phase 2**. T003 and T004 are written before T005,
  so today's library shows what "as today" means. T005 to T007 then
  replace the library.
- **US1** (T009, T010) needs Phase 2.
- **US2** needs Phase 2. T011 makes T004's test pass again; T012 and
  T013 can go beside T011.
- **US3** (T015, T016) needs only T005.
- **Phase 6**: T017 after the stories; T018 and T019 after T017; T020
  after T019; then T021 to T029 in order, each the operator's word
  where it says so.

## Parallel Opportunities

- T004 beside T003 (different test files).
- T012 and T013 beside T011; US3's T015 beside US1 and US2.

## Implementation Strategy

- **MVP**: Phases 1 to 3. The kit on `pyrage`, every refusal as today,
  and no warning. That alone removes the coming break (US1).
- Then US2 (the key maker and the two scripts), US3 (the documents),
  the version, the proof, convergence, the merge, the release and its
  take.

---

## Phase 7: Convergence

From `/speckit-converge 019` (T020), 2026-12-07: three independent
read-only readers (the spec, the plan with its research, data model and
contract, the tasks with the constitution), each finding then checked
by a second reader trying to refute it, and by the orchestrator. Eleven
of thirteen findings were confirmed; they come to the six tasks below.
Two were refuted as wording inside the plan.

- [ ] T030 After T026, install the published release the way an operator does (`uvx --python 3.13 --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match --from 'cs-image-system[all]==<version>'`), run its `encrypt` on a value to the frozen fixture's recipient and its `decrypt` on the marker with the fixture's committed identity, and record each exit code and the count of stderr lines naming a warning, 0 expected, per SC-001 and FR-002 (missing)
- [ ] T031 Before T028, settle how the AWS family's and the Okta plugin's `reuse lint` find an encoding module once their locks take the kit 0.2.9 and lose `requests` and `charset-normalizer`, without changing those repositories. **YOUR DECISION** (the operator's word): walk T028 where `libmagic` is present (installed on this machine), or run each throwaway clone's `just test` on a CI runner, or record an exception to FR-010. Record the choice and a passing `reuse lint` in a throwaway clone of each, per FR-010 and SC-006 (missing)
- [X] T032 Change quickstart step 7 (walked by T028) so each family clone upgrades every `cs-image-system-*` package its lock holds, not the kit alone (the system's packages pin the kit exactly, so the kit 0.2.9 arrives only with the system release that pins it), and so a family's line fails unless its `uv pip list` shows `cs-image-system-base 0.2.9` and `pyrage`, and no `age`, per SC-006, FR-010 and plan: Delivery order (partial)
- [X] T033 Extend quickstart step 5 so the `age` tool and the release before this one each also open the two-recipient value `${m2}` with the first identity, walk it, and record the four results (the tool and the previous release, each with each identity), per SC-003 and US2/AC3 (partial)
- [X] T034 Add the review's two recipient refusals to `contracts/encryption.md` (the `encrypt_value` row's Raises) and to `data-model.md` (Recipient, Refused): a secret key given as a recipient, a `ValueError` that does not repeat the key; an `age1…` key of small order, a `ValueError` naming the recipient, raised after the library parses it and before it encrypts, per contract: The kit (partial)
- [X] T035 Correct item (1) of the Review record in this file: the recipient of small order is refused after the library parses it and before it encrypts, not before the library is called, per tasks.md Records (contradicts)
