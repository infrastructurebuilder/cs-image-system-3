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

---

## Phase 1: Setup

- [ ] T001 Read the shared tree first (`git reflog -5 --date=iso`, `git status --short` in the main checkout). Back up `cs-image-system-3.code-workspace` to the scratchpad's `ws/`. Start the branch in a linked worktree: `git worktree add -b feature/020-identity-refusal-without-secret .claude/worktrees/020 develop`. In the worktree, `unset VIRTUAL_ENV`, strip the main checkout's `.venv` from `PATH`, and run `just init`. Record the start commit
- [ ] T002 In the worktree, run `just test` to a log before any change. Record the pytest line (at `556600d9`: 2,776 passed), the type check (0 errors) and each isolated run's line. Measure the budget again at the start commit (research R10's commands: `wc -l` over the tracked `.py` files of `packages/*/src` and `src`, and of `tests` and `packages/*/tests`); if any figure differs from `specs/020-identity-refusal-without-secret/plan.md`'s "Today" column, write the start commit's figures there

---

## Phase 2: Foundational (the test helpers, and the forms worded once)

**Purpose**: what both stories' tests and refusals share (research R8,
contracts/identity-reader.md).

- [ ] T003 In `tests/test_encrypted_values.py`, after specification 019's no-warning section, start a section headed `# ---- a refused identity never repeats the key (specification 020)` with four helpers:
  - `_secret_runs(key: str) -> set[str]`: every run of 8 characters of `key[len("AGE-SECRET-KEY-1"):]`, lower-cased;
  - `_holds_part_of(key: str, text: str) -> bool`: whether any of those runs is in `text.lower()`;
  - `_cli(args: list[str], identity_value: str, stdin: str | None = None) -> subprocess.CompletedProcess[str]`: runs `[sys.executable, "-c", "from cs_image_system.system.cli import app; app()", *args]` with `os.environ` plus `CSIS_CONFIG_IDENTITY` set to `identity_value`, capturing stdout and stderr as text, `timeout=300` (as `_under_warnings_as_errors` does, without `-W error`);
  - `_wrong_values(key: str) -> list[str]`: the ten recognised mistakes, so T005 and T006 share one list: `f'"{key}"'`; `f"'{key}'"`; `f'" {key} "'`; `f"export CSIS_CONFIG_IDENTITY={key}"`; `f'export CSIS_CONFIG_IDENTITY="{key}"'`; `f"CSIS_CONFIG_IDENTITY={key}"`; `f"CSIS_CONFIG_IDENTITY='{key}'"`; `key.lower()`; `key[:20].lower() + key[20:]`; `f"mine: {key}"`.

  Add one case proving the helper: `_holds_part_of(k, str(k))` and `_holds_part_of(k, str(k).lower())` are true, and `_holds_part_of(k, "AGE-SECRET-KEY-1")` is false
- [ ] T004 In `packages/base/src/cs_image_system/base/encryption.py`, word the four forms once (research R8): a module constant `_FORMS` holding "the AGE-SECRET-KEY-1 string, an identity file, an identity file's content, or a directory of *.age-identity files". The not-set refusal in `identities_from_env` (line 155) uses it. Its class (`MissingIdentityError`) and the rest of its words stay

---

## Phase 3: User Story 1 - A wrong identity value is refused without the key in the message (Priority: P1) 🎯 MVP

**Goal**: no refusal repeats any part of a key (FR-001, FR-002, FR-003,
FR-005, FR-006, FR-007); the command line's tracebacks show no local
variables (D2).

**Independent Test**: quickstart steps 1, 2, 3 and 5; the tests of T005
and T006.

- [ ] T005 [US1] In the section T003 started, add the reader's cases, each with a key made for the test (`k, _ = _keypair()`, `key = str(k)`), calling `identities_from_env({IDENTITY_ENV: value})`:
  - **The recognised mistakes** (parametrised over the index into `_wrong_values(key)`, FR-001, FR-002, FR-005, SC-002): each raises `MissingIdentityError`; neither its message nor any chained exception's message holds part of the key (`_holds_part_of`); the message carries `IDENTITY_ENV` and `_FORMS` (imported from the module), the names SC-002 asks for. No sentence is asserted (Constitution IX).
  - **The library's refusals** (FR-006, FR-005): `key + " # mine"`; `key[:-3] + ("Q" if key[-3] != "Q" else "P") + key[-2:]` (a damaged checksum); `key[:-10]` (truncated). Each raises `ValueError` that is not a `MissingIdentityError`, its `__cause__` a `pyrage.IdentityError`; neither message holds part of the key.
  - **A path is named** (FR-003, D1): `str(tmp_path / "nowhere" / "me.age-identity")` and `"~/nowhere-020/me.age-identity"` each raise `MissingIdentityError` whose message holds that value, `IDENTITY_ENV` and `_FORMS`. With `monkeypatch.chdir(tmp_path)`, `".age-identiy"` (relative, starting with `.`) is named too.
  - **Any other value is withheld** (D1): `"key.txt"` (no `/`, does not exist) raises `MissingIdentityError` whose message does not hold `key.txt`, and holds `IDENTITY_ENV` and `_FORMS`.
  - **A blank value is not set** (FR-007): with `monkeypatch.chdir(tmp_path)` and `tmp_path / "me.age-identity"` holding a valid identity, the values `" "`, `"\t"` and `"\n\n"` each raise `MissingIdentityError` whose message holds `IDENTITY_ENV` and `_FORMS` (today each is read as that directory and opens values with its identity, research R7).

  Run them and record which fail today: the ten mistakes (each repeats the key), the withheld name and the blank values; the library's refusals and the named paths pass
- [ ] T006 [US1] In the same section, add the command line's cases with `_cli` (FR-001, FR-005, contracts/identity-reader.md "The commands"). The marker is `encrypt_value("cli 020", FIXTURE_RECIPIENTS)`; the key is the fixture's TEST key, read from `FIXTURE_CONFIG / ".age-identity"` (its `AGE-SECRET-KEY-1` line):
  - `decrypt <marker>`, parametrised over `_wrong_values(key)` (ten values, SC-001): exit 1; stdout and stderr hold no part of the key, and hold `CSIS_CONFIG_IDENTITY`;
  - `decrypt --json`, stdin `{"s": <marker>}`, with `f"export CSIS_CONFIG_IDENTITY={key}"`: exit 1, no part of the key, `CSIS_CONFIG_IDENTITY` held;
  - `--root-dir <FIXTURE_CONFIG> validate` with `f'"{key}"'`: exit 2, no part of the key, `CSIS_CONFIG_IDENTITY` held;
  - `--root-dir <FIXTURE_CONFIG> --verbose validate` with `f'"{key}"'`: exit 1 (the traceback's run, as today), no part of the key in its output, traceback included;
  - `--root-dir <FIXTURE_CONFIG> reencrypt --dry-run` with `f'"{key}"'`: exit 1 (`reencrypt: NOTHING written -- …`, `cli.py:857-859`), no part of the key (FR-001's `reencrypt` route; `mask` and `materialize` load the configuration as `validate` does).

  Run them and record which fail today (every one repeats the key; research R1 measured the load and the `--verbose` load)
- [ ] T007 [US1] In `packages/base/src/cs_image_system/base/encryption.py`, make the reader follow the data model's order (rows 1, 3 to 7; row 2 is T011's):
  - `identities_from_env`: a value that is empty after `.strip()` gets the not-set refusal (FR-007), before `_identities_for` is called.
  - `_identities_for(value)`, on the trimmed value: a value starting with `AGE-SECRET-KEY-1` is read as today (row 3; T011 later puts row 2 before it). Else, a value holding `age-secret-key-` in any letter case is refused with `MissingIdentityError` naming each recognised mistake, quoting data-model.md: quotes when "the value, or what follows an assignment's `=`, starts with `"` or `'`"; an assignment when "the value holds `CSIS_CONFIG_IDENTITY=`, or starts with the word `export` and a space"; the letter case when "the value holds `age-secret-key-1` in some case other than `AGE-SECRET-KEY-1`"; otherwise "the value holds a key with other text". Each says what to give instead, names `CSIS_CONFIG_IDENTITY` and lists `_FORMS`, and never includes the value (row 4). A directory and a file are read as today (rows 5, 6). Anything else (row 7) is refused with `MissingIdentityError` naming `CSIS_CONFIG_IDENTITY` and `_FORMS`, and naming the value only when it "reads as a path" (data-model.md: "one line, holding no `age-secret-key-` in any letter case, and holding a `/` or starting with `~` or `.`"); otherwise it gives the value's length in characters (D1).
  - The docstrings of the module (lines 14-17) and of `_identities_for` (lines 132-134) name the forms as `_FORMS` does (Constitution X).

  Then T005's cases pass
- [ ] T008 [P] [US1] In `packages/system/src/cs_image_system/system/cli.py` (line 141), add `pretty_exceptions_show_locals=False` to `app = typer.Typer(...)`, with a comment: a traceback must never print a local variable, an identity's value among them; the packages admit `typer>=0.26`, whose oldest default was not checked (D2, research R4)
- [ ] T009 [US1] Checkpoint: `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_load_failures.py tests/test_golden.py -q` passes; T005's and T006's cases pass; the goldens are unchanged. `just typecheck`: 0 errors; `just lint` clean

---

## Phase 4: User Story 2 - An identity file's content in the variable opens values (Priority: P2)

**Goal**: the fourth form (FR-004), opening what the file's path opens
(SC-007).

**Independent Test**: quickstart step 4; the tests of T010.

- [ ] T010 [US2] In the section T003 started, add the fourth form's cases (importing `INLINE_MARKER_RE` where the file does not yet):
  - **It opens** (FR-004): with `k, pub = _keypair()` and `content = f"# created: 2026-12-07\n# public key: {pub}\n{k}\n"`, `decrypt_marker(encrypt_value("v", [pub]), identities_from_env({IDENTITY_ENV: content}))` is `"v"`; the same with `content.replace("\n", "\r\n")`.
  - **It opens what the path opens** (SC-007): every marker that `INLINE_MARKER_RE` finds in any file under `tests/fixtures/config` (53 at `556600d9`, in 8 files) gives the same result through `decrypt_marker` whether the identities come from `identities_from_env({IDENTITY_ENV: <the fixture's .age-identity path>})` or from `identities_from_env({IDENTITY_ENV: <that file's content>})`: the same plaintext, or the same class of refusal. Record the count.
  - **Content it cannot use is refused as a file's text is** (US2 scenario 3, FR-009): content whose key line is lower-cased (with `\n` and again with `\r\n` line endings), and content with no key line (comment lines only), each raise `MissingIdentityError`; content whose key line is damaged raises `ValueError` that is not a `MissingIdentityError` (FR-005's one exception). None of their messages, nor a chained one, holds part of the key.

  Run them before T011 and record which fail: the content that should open and the fixture's markers compared both ways (the content refused as a value holding a key with other text), and the damaged key line (refused as a `MissingIdentityError` instead of the library's `ValueError`)
- [ ] T011 [US2] In `_identities_for` (`packages/base/src/cs_image_system/base/encryption.py`), before the single-line rules: a trimmed value of more than one line (`len(value.splitlines()) > 1`) is read with `_parse_identity_text(value, f"{IDENTITY_ENV} (an identity file's content)")` and returned as a one-element tuple, as a file is (data-model.md row 2, research R6). Then T010's cases pass
- [ ] T012 [US2] Checkpoint: `just test-one tests/test_encrypted_values.py tests/test_encrypt_anywhere.py tests/test_gen_age.py tests/test_docs_examples.py -q` passes

---

## Phase 5: Polish & Cross-Cutting Concerns

- [ ] T013 [P] Correct the statements the change makes false (plan, "Statements this change makes false"; Constitution X), each list naming the four forms (D3: where it stands):
  - `docs/CONFIGURATION.md` "The identity" (lines 2644-2648): the fourth form, and one sentence: a refusal names a path that does not exist, and never repeats a value that could hold a key;
  - `docs/OPERATIONS.md` (line 4327);
  - `packages/system/README.md`: lines 875 and 964 (the forms); line 1236 (the refusal, quoted without `<value>`: it names the variable and the forms, and the value only when it is a path); lines 1265-1266 (the not-set refusal's forms);
  - `packages/engine/README.md`: line 756 (the forms); lines 1132-1133 (the refusal, quoted without `<v>`);
  - `packages/packer-plugin/README.md` (line 512).

  Record a search of `docs/`, `README.md` and `packages/*/README.md` for "an identity file, or a directory" and "identity file or a directory" (the old lists and the old refusal) that finds nothing
- [ ] T014 Checkpoint: the documentation tests (`just test-one tests/test_docs_contract.py tests/test_docs_examples.py tests/test_docs_parity.py tests/test_package_metadata.py -q`) and `just lint` pass
- [ ] T015 `just sdk-bump kit last`: the kit becomes 0.2.10, its `cs-image-system-base==0.2.9` pins move, and the lock follows (D5, research R9). Record the new version, the number of pins moved, and that the contract's version did not move
- [ ] T016 Run `just test` to a log. Record the pytest line (no `skipped`), the type check at 0 errors and every isolated run. Then run `just full-test` to a log (28 minutes at specification 019) and record its result (SC-005); the release keeps the lighter gate (D5). Measure the budget again and add an "Actual" column to the plan's budget table, with a reason for any figure outside its range
- [ ] T017 Walk quickstart steps 0 to 6 on the final code and record each result: every `leaks` count, every exit code, and the words of one refusal of each kind read against SC-002's last sentence (the mistake is named; the variable and the forms are the tests')
- [ ] T018 Run `/speckit-converge 020` with an independent read-only reader, each finding checked before it is appended; complete any task it appends, and record what it found
- [ ] T019 Bring the specification's files up to date: the status line of `specs/020-identity-refusal-without-secret/spec.md`, and row 020 of `specs/README.md` (its State, Tasks, Converged and Last converge check), with the date
- [ ] T020 **The operator's word**: commit and push the branch
- [ ] T021 The branch's CI passes on every job
- [ ] T022 **The operator's word**: back up the workspace file, then squash-merge `feature/020-identity-refusal-without-secret` into `develop` with git-flow, keeping the branch: `--squash --keep --push`, the message the outcome, then `---`, then the plan verbatim. Run `just init` between the squash and its commit if the commit's hook fails at import (specification 019's trap: the lock's kit moved). `git diff develop feature/020-identity-refusal-without-secret` is empty; the workspace file compares equal to its backup
- [ ] T023 After the merge, `develop`'s CI and CI from scratch pass on the merge commit
- [ ] T024 **RELEASE**, the operator's word (D5; FR-011): the next development release after the newest one published, `just release patch`, with the lighter gate unless the operator says `--full`. Then `GH_PAGER=cat just release-watch <version>`: every run it started passes (it reads the reference's push run only)
- [ ] T025 **The operator's word**: the reference configuration takes the release, and `config-drift` exits 0 (FR-011, SC-006). Record the take and the drift check
- [ ] T026 Walk quickstart step 7 for the families (SC-006, FR-011): the AWS family, the Google Cloud family and the Okta plugin, each in a throwaway clone with `cs-image-system-base` upgraded to 0.2.10 in its lock. Each `just test` passes, with nothing of theirs changed
- [ ] T027 The definition of done (constitution 1.4.0): every task checked and recorded; the converge condition met (T018); the quickstart walked (T017, T026); squash-merged (T022); released and taken (T024, T025). Then `spec.md`'s status line and row 020 of `specs/README.md` say **complete**, with the date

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
