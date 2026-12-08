# Implementation Plan: A refused identity never repeats the key it was given

**Branch**: `feature/020-identity-refusal-without-secret` (started from
`develop` when implementation starts) | **Date**: 2026-12-07 |
**Spec**: [spec.md](spec.md)

**Input**: Feature specification from
`specs/020-identity-refusal-without-secret/spec.md`

## Summary

The kit's identity reader (`_identities_for` and `identities_from_env`
in `packages/base/src/cs_image_system/base/encryption.py`) is the one
place a refusal of `CSIS_CONFIG_IDENTITY` repeats its value. Every
command prints what it raises (research R1), so the fix is made there
and in nothing that calls it. The reader reads the value in a fixed
order ([data model](data-model.md)):

- a blank value is not set (FR-007);
- a value of more than one line is an identity file's content, read by
  the function that reads a file (FR-004);
- one line starting with the key is the key, as today;
- one line holding the key's prefix in any letter case, anywhere else,
  is refused, naming each mistake found (quotes, an assignment, the
  letter case, other text) and repeating nothing (FR-002);
- a directory and a file are read as today;
- anything else is refused, naming the value only when it reads as a
  path, and otherwise giving its length (FR-003, D1).

The four forms are worded once in the module and every refusal uses
those words (R8). The command line's app says outright that tracebacks
show no local variables (R4, D2).

Tests in `tests/test_encrypted_values.py` assert that no run of 8
characters of a key's secret part reaches a refusal, in the reader and
through the command line (`decrypt`, `decrypt --json`, a load, a load
under `--verbose`, `reencrypt`), and that each of the kit's own
refusals carries the variable's name and the forms' one constant. They
assert no sentence. The documents that list the forms gain the fourth; the two that quote the refusal drop the
value (Principle X). The kit moves 0.2.9 -> 0.2.10; the contract and
the families do not change.

## Technical Context

**Language/Version**: Python 3.13 (the workspace's
`requires-python = ">=3.13"`)

**Primary Dependencies**: none added. `pyrage` (the kit's, unchanged)
reads keys; `typer` (unchanged range `>=0.26`) runs the command line.

**Storage**: none

**Testing**: pytest through `just test`. New cases in
`tests/test_encrypted_values.py`: the reader over every value FR-009
lists, made from a key generated for the test; the fourth form with
both line endings; a missing path named; a blank value not read as the
current directory; the library's reason holding no part of the key; and
the command line, run in subprocesses through the entry point as the
no-warning tests run it.

**Target Platform**: wherever the system runs: the operator's machine,
CI's jobs, an adopting team's CI, a generated root's plan

**Project Type**: the kit (a library of the SDK), the command line (one
argument), the documents

**Performance Goals**: none; the reader runs once per value (cached)

**Constraints**:

- every value accepted today is accepted, with the same identities
  (FR-008);
- every refusal keeps its class and its point, and every command its
  exit code (FR-005);
- the goldens byte for byte (FR-008);
- the kit's surface unchanged; no repository other than this one
  changes (FR-011).

**Scale/Scope**:

- one module of the kit;
- one argument in `packages/system/src/cs_image_system/system/cli.py`;
- one test file;
- nine passages in five documents, and two docstrings.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Principle | How the plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves operators and an adopting team (the spec names them). "Advances (GOALS.md)": none, with the reason: it closes a leak in an existing capability | Pass |
| II. Acceptance is executable | `just test` carries every case; the quickstart's steps each end in an exit code and a `leaks` count; the reference's take ends in `config-drift` exit 0 | Pass |
| III. Nothing irreversible by default | Nothing is run, planned, applied or destroyed. A blank value stops opening secrets from the current directory: a refusal where there was a surprise | Pass |
| IV. The emission is the contract with the past | The emission never reads the identity's text; the goldens cannot move (FR-008, SC-005) | Pass |
| V. Public by construction | The point of the change: no refusal prints a key. The tests use keys made for them and the fixture's public TEST key | Pass |
| VI. Layers and no interference | The change stays in the kit's encryption module and the system's app; no layer's direction changes; the kit's surface is unchanged and its version moves by its last number | Pass |
| VII. Budget, subtraction | Below: the source grows by about 30 lines, for the fourth form and the named mistakes; the tests grow | Pass |
| VIII. One source per fact | The forms are worded once in the code (R8). In the documents the owning statement is the configuration document's; the other lists are corrected where they stand (D3 offers links instead). The change adds no new list | Pass |
| IX. Tests guard behaviour | The tests assert what a refusal never holds (a key's characters, a Principle V invariant), the class of each refusal, what opens, and the names a refusal carries (the variable, the forms' one constant, a missing path), as specification 019's tests do. None asserts a refusal's sentences | Pass |
| X. What a change makes false | Listed below | Pass |

**Re-check after design**: still passes.

### Budget (Principle VII)

Measured on `develop` at `556600d9`, 2026-12-07 (research R10). Lines
are counted by `wc -l` over the tracked `.py` files. T002 measures them
again at the start commit.

| Measure | Today | Expected | Reason for any growth | Actual (T016, after convergence) |
| --- | --- | --- | --- | --- |
| Source lines (`packages/*/src`, `src`) | 49,516 | +20 to +40 | the fourth form (two lines), the blank value (one), the named mistakes and the withheld value (about 20), the forms' words once (a few), one argument on the app | 49,586, +70: above the range. The reader +53 (`encryption.py`): the mistakes in a function of their own with a docstring, `_reads_as_path`, a guard found while implementing (a value too long for a file's name made the path check raise an error repeating it), and docstrings that now say what a refusal never holds. The load's second remedy +14 (`load_failures.py`, convergence T028); the app +3 |
| Test lines (`tests`, `packages/*/tests`) | 52,675 | +120 to +200 | the cases FR-009 names, the fixture's markers compared both ways, and the command line's routes | 52,962, +287: above the range. The helpers `_messages` and `_opened`; two cases found while implementing (a value too long for a file's name; a key's secret part without its prefix); the convergence's cases (paths named for a key, a post-quantum key, `mask`, `materialize`, a damaged key line through a load, the load's two remedies) |
| Tests (`just test`'s count) | 2,776 | +35 to +50 | the reader's cases (about 25, most of them parametrised), the fourth form's (about 6) and the command line's (about 14: `decrypt` over the ten wrong values, `--json`, two loads, `reencrypt`), after the analysis's fixes | 2,823, +47 |
| Workspace packages | 16 | 16 | none | 16 |
| Contract protocol members | unchanged | 0 | none | 0 (the contract 0.5.6, untouched) |
| Dependencies | unchanged | unchanged | none | unchanged (the kit's own version 0.2.10 only) |

### Statements this change makes false (Principle X)

- `packages/base/src/cs_image_system/base/encryption.py`: the module's
  docstring (lines 14-17) and `_identities_for`'s (lines 132-134) name
  three forms; the not-set refusal (line 155) lists three.
- `docs/CONFIGURATION.md` "The identity" (lines 2644-2648), the owning
  statement: three forms. It gains the fourth, and one sentence: a
  refusal names a path that does not exist and never repeats a value
  that could hold a key.
- `docs/OPERATIONS.md` (line 4327): three forms.
- `packages/system/README.md`: three forms (lines 875 and 964); the
  refusal quoted with `<value>` (line 1236); the not-set refusal quoted
  with three forms (lines 1265-1266).
- `packages/engine/README.md`: three forms (line 756); the refusal
  quoted with `<v>` (lines 1132-1133).
- `packages/packer-plugin/README.md` (line 512): three forms.
- Not changed, because they stay true:
  - `packages/base/README.md` (line 1100): the reader's cache is keyed
    by the variable's value;
  - the GitHub bootstrap's secret, "the whole file"
    (`packages/engine/src/cs_image_system/engine/bootstrap/github.py:32`);
  - the starters' CI, which writes the secret to a file and names the
    path (research R9);
  - `docs/DAILY_DRIVER.md` (lines 724-725), which gives paths;
  - the specifications already written.

## Decisions in this plan

Each is the operator's to change; the default is taken unless said.

**Decided 2026-12-07**: the operator took every default ("take the
defaults for all 020 decisions").

- **D1. Which refused values are named** (research R5). **Default: a
  value is named only when it reads as a path** (one line, no
  `age-secret-key-` in any letter case, holding a `/` or starting with
  `~` or `.`); any other refused value is withheld and its length is
  given. A bare relative name (`key.txt`) is then withheld.
  Alternative: name every single-line value without the prefix, as
  today, which would repeat a key's secret part pasted without its
  prefix.
- **D2. Tracebacks** (R4). **Default: `pretty_exceptions_show_locals=False`
  on the app, said outright.** The locked `typer` already defaults to
  it; the oldest version the packages admit was not checked.
  Alternative: rely on the default and leave the app as it is.
- **D3. The documents' lists of the forms** (Principle VIII).
  **Default: correct each list where it stands** (six lists in five
  documents; the owning statement in `docs/CONFIGURATION.md`).
  Alternative: replace the five restatements with a link to the owning
  statement, so the forms are stated once. The package READMEs are read
  on the package index, so their links would be absolute.
- **D4. Where the tests go.** **Default: a section of
  `tests/test_encrypted_values.py`,** beside specification 019's
  refusal tests and its subprocess helper, which the command-line cases
  reuse. Alternative: a new test file.
- **D5. Versions and the release** (R9). The kit moves 0.2.9 -> 0.2.10
  (`just sdk-bump kit last`); the contract does not move. The release
  that carries it is the system's next development release, on the
  operator's word. **Default: the lighter gate.** SC-005's `just
  full-test` runs on the branch, not as the release's gate. A full test
  at the release is probably **not** needed:
  - no provider, runtime or root changes;
  - the reader is the only code that changes, and `just test` proves it
    over every committed marker and every wrong value;
  - the reference's take is the live proof (FR-011).

  Say `--full` to gate on the full proof anyway.

## Project Structure

### Documentation (this feature)

```text
specs/020-identity-refusal-without-secret/
├── spec.md
├── plan.md                    # this file
├── research.md                # R1-R10
├── data-model.md              # the value's reading order; the refusal's parts
├── quickstart.md              # the proof
├── contracts/
│   └── identity-reader.md     # the reader, and the commands that print its refusals
├── checklists/requirements.md
└── tasks.md                   # /speckit-tasks
```

### Source Code (repository root)

```text
packages/base/src/cs_image_system/base/encryption.py   # the reader: blank, content, mistakes, withheld value; the forms' words; docstrings
packages/base/pyproject.toml                           # version 0.2.10 (sdk-bump)
packages/*/pyproject.toml, pyproject.toml, uv.lock     # the ==0.2.9 pins -> ==0.2.10 (sdk-bump)
packages/system/src/cs_image_system/system/cli.py      # pretty_exceptions_show_locals=False (D2)
tests/test_encrypted_values.py                         # the refusals, the fourth form, the blank value, the command line
docs/CONFIGURATION.md, docs/OPERATIONS.md              # the forms
packages/system/README.md, packages/engine/README.md,
packages/packer-plugin/README.md                       # the forms; the quoted refusals
```

**Structure Decision**: no new module, command or file of code. The
change stays inside the reader; the commands print what it raises, as
they do today.

## Delivery order

1. On `feature/020-identity-refusal-without-secret`, tests first, seen
   to fail where they can:
   - the reader over every value FR-009 lists (fails today for the four
     measured mistakes);
   - the fourth form, with both line endings (fails today);
   - a blank value in a directory that holds an identity (fails today);
   - a missing path named, and the library's reason without the key
     (pass today, and must keep passing);
   - the command line's routes (fail today for the load and `decrypt`).
2. The reader; the app's argument. Then `just test`.
3. The documents and the docstrings (Principle X).
4. `just sdk-bump kit last` (0.2.10), then `just test` and `just
   full-test` (SC-005).
5. The quickstart walked, each result recorded. Then
   `/speckit-converge`, then the merge, on the operator's word.
6. On the operator's word: the release (D5), its take by the reference
   (FR-011), and the families' check (SC-006, quickstart step 7).

## Complexity Tracking

No principle is broken, and nothing is added that needs a
justification beyond the budget's reasons.

## Definition of done (constitution 1.4.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/020-identity-refusal-without-secret`
   into `develop`, the branch kept.
4. The release that carries it published, every run it started
   passing, and the reference's take with `config-drift` exit 0
   (FR-011, D5).
5. `spec.md`'s status line and row 020 of `specs/README.md` say
   **complete**, with the date.
