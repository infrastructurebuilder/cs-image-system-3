# Implementation Plan: Encrypted values are opened and written by a maintained library, and print no warning

**Branch**: `feature/019-replace-age-with-pyrage` (started from `develop`
when implementation starts) | **Date**: 2026-12-07 | **Spec**:
[spec.md](spec.md)

**Input**: Feature specification from `specs/019-replace-age-with-pyrage/spec.md`

## Summary

The kit's encryption module stops using the pure-Python `age` library and
calls `pyrage`, bindings to the Rust implementation of the same format.
Four functions change their insides and nothing else:

- `_parse_identity_text`;
- `_identities_for`, through the first;
- `decrypt_marker`;
- `encrypt_value`.

Everything around them stays as it is: the marker, the forms of
`CSIS_CONFIG_IDENTITY`, the refusals, the emission and the commands.
`pyrage`'s own errors are not `ValueError`s, so the kit turns a bad
identity or recipient into the `ValueError` it raises today (research
R2). An armored ciphertext is refused as today (R5).

The workspace refuses to compile `pyrage`, so every `just init` (the
operator's, and every CI job's on Ubuntu 24.04 and on the AlmaLinux 10
runner image) proves the prebuilt package was used (R6). The type
checker reads `pyrage-stubs`, a dev dependency (R7).

`bin/crypt_age.sh` and `bin/rotate_age.sh` go; `bin/gen_age.sh` moves to
`pyrage` and gains a test (R10). The kit moves from 0.2.8 to 0.2.9; the
contract does not move, and the families change nothing (R9). The proof
is in three places:

- `just test`, for the committed markers, the refusals, the absence of
  warnings and the key maker;
- the quickstart, against the `age` tool and the release before this
  one;
- the reference's take of the release that carries it.

## Technical Context

**Language/Version**: Python 3.13 (the workspace's
`requires-python = ">=3.13"`); `bin/gen_age.sh` is a `uv run --script` Python script
(`>=3.11`)

**Primary Dependencies**: `pyrage>=1.4,<2` replaces `age>=0.5` in the
kit; `pyrage-stubs` joins the workspace's `dev` group

**Storage**: none; markers stay in the configuration's YAML

**Testing**: pytest through `just test`:

- `tests/test_encrypted_values.py`, its key pairs made by `pyrage`, with
  new cases: no warning under warnings-as-errors, armored refused, a bad
  identity and a bad recipient refused as `ValueError`;
- a new `tests/test_gen_age.py`;
- `tests/test_docs_examples.py` and the golden tests, unchanged, over
  the committed markers.

**Target Platform**: wherever the system is installed:

- the operator's machine (macOS);
- CI's jobs: `ubuntu:24.04`, and the AlmaLinux 10 runner image, both on
  x86_64;
- an adopting team's CI;
- the reference's take.

**Project Type**: the kit (a library of the SDK), a helper script, the
documents

**Performance Goals**: none; a value is a few hundred bytes

**Constraints**:

- the format and every refusal unchanged (FR-003 to FR-006);
- the goldens byte for byte (FR-007);
- the kit's surface unchanged;
- no repository other than this one changes (FR-010).

**Scale/Scope**:

- one module of the kit, and its `pyproject.toml` and README;
- the workspace's `pyproject.toml` and lock;
- `bin/`: three scripts, two of them removed;
- one test file changed and one new;
- two documents.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves operators, an adopting team and a plugin author (the spec names them). "Advances (GOALS.md)": none, with the reason: it keeps the encrypted-values capability from breaking | Pass |
| II. Acceptance is executable | The following pass or fail, each a command: `just test` (the committed markers, the refusals, no warning, the key maker); `just init` under the no-build guard; the quickstart's cross-checks; the reference's take with `config-drift` exit 0 | Pass |
| III. Nothing irreversible by default | No run, plan or apply changes; nothing is destroyed. `gen_age.sh` still never overwrites an identity without `--force` | Pass |
| IV. The emission is the contract with the past | The emission writes the ciphertext it read, never a new one, so the goldens cannot move (FR-007, SC-004); `just test` proves it | Pass |
| V. Public by construction | Values stay ciphertext. Identities are never committed. `gen_age.sh` keeps the identity's mode 0600 from creation | Pass |
| VI. Layers and no interference | The kit depends on one third-party library instead of another; no layer's direction changes. The kit's surface is unchanged, and its own version moves by its last number | Pass |
| VII. Budget, subtraction | Below: `bin/` loses 340 lines; the source grows by a few lines, for the refusals | Pass |
| VIII. One source per fact | The range is stated once, in the kit's `pyproject.toml`. The compiled-package note is stated once, in the kit's README; the installation section links to it. The platform list is the library's own, never copied (FR-009) | Pass |
| IX. Tests guard behaviour | The tests assert behaviour: values open, refusals are raised by class and at their point, no warning is raised, files and modes. No test greps the repository for `import age`: the lock no longer holds `age`, so any import of it fails every test that reaches it | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `e4726828`, 2026-12-07, and again at the
start commit `d1f2c531` (T002), after spec 007's merges moved
`develop`: the "Today" column holds the start commit's figures (at
`e4726828` the test lines were 52,674 and the tests 2,774; spec 007's
T110 removed cases defined twice). Lines are counted by `wc -l` over
the tracked `.py` files (`bin/`: every tracked file). The "Actual"
column was measured on the branch at T018, 2026-12-07.

| Measure | Today | Expected | Actual (T018) | Reason for any growth |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 49,469 | +5 to +20 | 49,516 (+47) | the two refusals turned into `ValueError`, and the armored check (R2, R5). Above the range: the review's refusal of a recipient of small order, before the library panics on it (its five keys and the read of an `age1…` key's bytes), and of a secret key given as a recipient, without repeating it |
| `bin/` | 428 | 88 (-340) | 88 (-340) | none: two scripts removed |
| Test lines (`tests`, `packages/*/tests`) | 52,396 | +60 to +130 | 52,675 (+279) | the key maker's test (FR-012); no warning under warnings-as-errors (FR-002); the armored and the two key refusals (FR-006, the edge case). Above the range: the tasks name 17 cases (T003 six, T004 seven, T009 four), and the review added three (a directory of two identities and the count; the recipient of small order; the secret key as a recipient) |
| Tests (`just test`'s count) | 2,756 | +4 to +8 | 2,776 (+20) | as above |
| Workspace packages | 16 | 16 | 16 | none |
| Contract protocol members | unchanged | 0 | 0 (the contract untouched) | none |
| Dependencies | the kit: `age` | the kit: `pyrage`; `dev`: `+pyrage-stubs` | as expected; `dev`'s `reuse` takes its `charset-normalizer` extra | the stubs make the type check pass without ignores (R7). The extra: `charset-normalizer` came only through `age`'s `requests`, and without it or `libmagic` `reuse lint` has no encoding module |

### Statements this change makes false (Principle X)

- `packages/base/src/cs_image_system/base/encryption.py`, its docstring
  (lines 24-26): the marker "is what `bin/crypt_age.sh`,
  `bin/rotate_age.sh` and the `age` CLI produce".
- `packages/base/README.md` (lines 48-52): `age` among the kit's
  declared dependencies, and "`age` is the library behind every
  `ENC[age:...]` value".
- `bin/gen_age.sh`: its inline dependency `age` (lines 9-11), and "Uses
  the pure-Python `age` library" (lines 27-29).
- `docs/CONFIGURATION.md` (~2666-2667): `bin/gen_age.sh`,
  `bin/crypt_age.sh` and `bin/rotate_age.sh` "produce the same marker".
- `docs/OPERATIONS.md` (~4402-4404): the three scripts "do the same in
  the `age` CLI's format".
- An addition rather than a correction (FR-009):
  `docs/OPERATIONS.md` "Installing a release" (~3312) gains one sentence
  linking to the kit README's note on the compiled library.
- Found by the implementation's review (2026-12-07): `docs/QUICKSTART.md`
  "What you need first" names five tools for "macOS and Linux"; on a
  Linux with no prebuilt package of the library (musl), the install
  would also need a Rust toolchain. The page gains one sentence linking
  to the same note; its five tools and its scope stay as they are.
- Not changed, because they stay true:
  - every description of the format (`age-encryption.org/v1`,
    `ENC[age:…]`);
  - the `age` and `age-keygen` tools in the runner image, in
    `docs/CI_RUNNER.md` and in the reference's instructions for making a
    key;
  - the specifications already written.

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

**Decided 2026-12-07**: the operator took every default ("Take the
defaults for all 019 decisions").

- **D1. The declared range** (research R6). **Default:
  `pyrage>=1.4,<2`.** 1.4.0 is the version proven here. Every 1.x since
  1.2.4 has published the same four wheels, and the no-build guard (D2)
  catches a release that does not. Alternative: an exact pin, moved by a
  kit release for each library release.
- **D2. The proof that nothing compiles** (R6). **Default:
  `no-build-package = ["pyrage"]` under `[tool.uv]` in the workspace's
  `pyproject.toml`.** Every `just init` here then fails rather than
  compiles (the operator's, CI's Ubuntu 24.04 job, and every job in the
  runner image), so a passing `init` is the proof (FR-008, SC-005).
  Alternative: read the installer's output, which nothing checks.
- **D3. Types** (R7). **Default: `pyrage-stubs` in the workspace's `dev`
  group,** and the kit reaches `pyrage.x25519` as an attribute (0
  errors, 0 warnings). Alternative: a `pyright: ignore` on each use.
- **D4. An armored ciphertext** (R5). **Default: refused, as today,**
  with today's refusal; the kit opens only the binary form, as the spec's
  edge case says. Alternative: open it, which is a new form and needs
  the spec changed.
- **D5. A bad identity or recipient** (R2). **Default: refused as a
  `ValueError`, as today,** its message naming where the key came from
  (`CSIS_CONFIG_IDENTITY`, the identity file, or the recipient) and the
  library's own reason. The reason's words are the new library's, not
  the old one's. Alternative: the library's reason alone.
- **D6. Where the cross-implementation proofs run** (R12). **Default:
  the quickstart,** walked on the final code before the merge, each
  result recorded. These are FR-005's `age` tool and the release before
  this one, and US2 scenario 6's `age` tool. Alternative: tests in
  `just test` that need the `age` tool and the index.
- **D7. Versions and the release** (R9). The kit moves 0.2.8 -> 0.2.9
  (`just sdk-bump kit last`); the contract does not move. The release
  that carries it is the system's next development release (`just
  release patch`, after the newest one published), on the operator's
  word. **Default: the lighter gate.** SC-005's `just full-test` runs on
  the branch (T018), not as the release's gate. A full test at the
  release is probably **not** needed:
  - no provider, runtime or root changes;
  - every live decryption goes through the same functions `just test`
    proves over all 53 committed markers;
  - the reference's take is the live proof (FR-011).

  Say `--full` to gate on the full proof anyway.

### A note on SC-005

SC-005 says "no environment this repository builds holds the `age`
library". The "low end" isolated runs of `just test` install the oldest
published kit the docker plugin's and `tofu-roots`' ranges admit, 0.2.5,
which depends on `age` (R11). They keep doing so, and keep printing its
warning, until those floors move. SC-005 covers **the environments that
install the kit this change makes**: the spec says so since 2026-12-07,
on the operator's word ("SC-005: reword").

## Project Structure

### Documentation (this feature)

```text
specs/019-replace-age-with-pyrage/
├── spec.md
├── plan.md              # this file
├── research.md          # R1-R12
├── data-model.md        # the marker, the identity, the recipient, and what parses each
├── quickstart.md        # the proof
├── contracts/
│   └── encryption.md    # the kit's encryption functions, the commands, gen_age.sh: unchanged behaviour
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
packages/base/pyproject.toml                          # age>=0.5 -> pyrage>=1.4,<2; version 0.2.9 (sdk-bump)
packages/base/src/cs_image_system/base/encryption.py  # the four functions; the two refusals; the armored check; the docstring
packages/base/README.md                               # the dependency, the compiled-library note (FR-009)
pyproject.toml                                        # [tool.uv] no-build-package; dev: pyrage-stubs
uv.lock                                               # -age, +pyrage, +pyrage-stubs, the kit 0.2.9
packages/*/pyproject.toml, pyproject.toml              # the ten ==0.2.8 pins -> ==0.2.9 (sdk-bump)
bin/gen_age.sh                                        # pyrage; the same files, modes and output
bin/crypt_age.sh, bin/rotate_age.sh                   # removed
tests/test_encrypted_values.py                        # key pairs by pyrage; no warning; armored; bad keys
tests/test_gen_age.py (new)                           # the key maker: files, modes, stdout, --force, the pair opens a value
docs/CONFIGURATION.md, docs/OPERATIONS.md             # the scripts' lines; the installation section's link
```

**Structure Decision**: no new module and no new command. The change
stays inside the kit's one encryption module; the commands, the
contract and every plugin call the same functions with the same
arguments.

## Delivery order

1. On `feature/019-replace-age-with-pyrage`, tests first, seen to fail
   where they can:
   - `_keypair` made by `pyrage`;
   - encrypting and decrypting in a subprocess under `-W error` (fails
     today, R1);
   - an armored marker refused;
   - a bad identity and a bad recipient refused as `ValueError`;
   - `tests/test_gen_age.py`.
2. The kit: the dependency, the four functions, the docstring. The
   workspace: the no-build guard and the stubs. Then `just init`.
3. `bin/`: the two scripts removed, `gen_age.sh` carried.
4. The documents (Principle X, FR-009).
5. `just sdk-bump kit last` (0.2.9), then `just test` and `just
   full-test` (SC-005).
6. The quickstart walked, each result recorded. Then
   `/speckit-converge`, then the merge, on the operator's word.
7. On the operator's word: the release (D7), its take by the reference
   (FR-011), and the families' check (SC-006, quickstart step 7).

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| A dev dependency, `pyrage-stubs` | The library ships no types; without them the type check reports 4 errors (R7) | A `pyright: ignore` on each use hides every misuse of the library |
| A `[tool.uv]` setting the workspace did not have | It is the one executable proof of FR-008 on every platform CI and the operator run (R6) | Reading the installer's output is a reading, not a check (Principle II) |

## Definition of done (constitution 1.4.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/019-replace-age-with-pyrage` into
   `develop`, the branch kept.
4. The release that carries it published, every run it started passing,
   and the reference's take with `config-drift` exit 0 (FR-011, D7).
5. `spec.md`'s status line and row 019 of `specs/README.md` say
   **complete**, with the date.
