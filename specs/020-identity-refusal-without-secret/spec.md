# Feature Specification: A refused identity never repeats the key it was given

**Feature Directory**: `specs/020-identity-refusal-without-secret`

**Feature Branch**: `feature/020-identity-refusal-without-secret`
(created from `develop` at `230aa0b4` when implementation started)

**Created**: 2026-12-07

**Status**: Complete, 2026-12-09 ([tasks](tasks.md), 35 of 35
tasks, the definition of done met at T027): squash-merged into `develop` as `b73fbc68` (2026-12-07), the
branch kept; `develop`'s CI and CI from scratch passed on it. Released
in 0.1.21.dev1 (2026-12-08, with `--full`), the kit 0.2.10, and taken
by the reference the same day with `config-drift` exit 0; every run
`release-watch` reads passed. `just test` (2,823 passed) and
`just full-test` (12 legs) passed on the final code. One converge run
with an independent reader appended eight tasks (T028 to T035), all
done, so the converge condition is met. The families' walk (T026)
was accepted as CI runs it: each family passes its `just test` on the
kit 0.2.10 with no change of its own. Before that:
tasks ready on 2026-12-07 (27 tasks). Planned the same day ([plan](plan.md)), its five decisions taken at
their defaults; SC-001's measure made exact at planning (a run of eight
characters of the key's secret part, since every key and some
refusals hold `AGE-SECRET-KEY-1`). Drafted the same day, its one
question answered (Clarifications): an identity file's content given
as the value is accepted as a fourth form (FR-004)

**Input**: User description: "specify the identity refusal fix" (the
operator, 2026-12-07): specification 019's open-review item (d), a
refusal of `CSIS_CONFIG_IDENTITY` that repeats the value it was given,
secret key included. 019 left it as it was, because its FR-006 kept
every refusal unchanged.

**Users served**: operators, who set `CSIS_CONFIG_IDENTITY` at a
terminal and paste what the system prints into an issue, a chat or a
pull request; an adopting team, whose CI prints any refusal into job
logs that anyone can read when the repository is public.

**Advances (GOALS.md)**: none: it closes a leak in a capability the
system already has. No requirement in GOALS.md is about secrets; the
leak breaks the constitution's Principle V (Public by construction),
which says that what the system writes must be safe for the open
internet and that a secret stays ciphertext.

## Clarifications

### Session 2026-12-07

- Q: The content of an identity file given as the value (blank lines
  and `#` comment lines, then one `AGE-SECRET-KEY-1` line), as
  `export CSIS_CONFIG_IDENTITY="$(cat key.txt)"` gives: accept it as a
  fourth form, read exactly as the same text is read from a file; or
  refuse it, naming the mistake? → A: accept it as a fourth form,
  documented with the other three (the operator, "Q1:A"; FR-004).

## Why

The system reads its age identity, the private key that opens
`ENC[age:…]` values, from `CSIS_CONFIG_IDENTITY`. The variable takes
three forms: the `AGE-SECRET-KEY-1…` string itself, the path of an
identity file in the age-keygen layout, or a directory of
`*.age-identity` files. When the value is none of the three, the kit
refuses it with a message that repeats the whole value:
`CSIS_CONFIG_IDENTITY='<the value>': not an AGE-SECRET-KEY-1 string, an
identity file or a directory`.

That is fine for a mistyped path, and harmful for anything that holds a
key. Measured on 2026-12-07 on `develop` (`556600d9`) with a freshly
made key:

| Value given | Refused as | The key in the message? |
| --- | --- | --- |
| an age-keygen identity file's content (its two comment lines, then the key), as `export CSIS_CONFIG_IDENTITY="$(cat key.txt)"` gives | `MissingIdentityError` | yes |
| the key in quotes | `MissingIdentityError` | yes |
| the key in lower case | `MissingIdentityError` | yes |
| a whole `export CSIS_CONFIG_IDENTITY=…` line, pasted as the value | `MissingIdentityError` | yes |
| a damaged key | `ValueError`, from the library | no |
| a path that does not exist | `MissingIdentityError` | no (the path is named) |

The message reaches places other people read:

- the operator's terminal: `decrypt`, `reencrypt`, `mask` and
  `materialize` print it on stderr; a load prints it as the
  configuration's one-line environment failure, and under `--verbose`
  with its traceback;
- a generated root's plan, which decrypts through the system's own
  `decrypt` command and shows its error;
- CI job logs.

The system's repositories, the starters and the reference configuration
are public, and an operator who asks for help pastes the error.

The first case is also an inconsistency. The kit already reads exactly
that text from a file, and already accepts a value that starts with the
key and has more lines after it. Only the comment lines in front make it
refuse.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - A wrong identity value is refused without the key in the message (Priority: P1)

An operator sets `CSIS_CONFIG_IDENTITY` the wrong way: quotes around
the key, the whole `export` line, or the key in lower case. Whatever
command they run refuses, says what is wrong
and what to give instead, and repeats no part of the key. The operator
can paste the error anywhere.

**Why this priority**: this is the defect: a private key printed where
others read it.

**Independent Test**: make a fresh key; for each wrong form, set the
variable and run `cs-image-system decrypt` on a marker and a load of
the frozen fixture; search each output for the key and for any run of
eight characters of its secret part (SC-001): none is found. Each output names the variable
and the forms it takes.

**Acceptance Scenarios**:

1. **Given** the key wrapped in double or single quotes, **When** a
   command reads the identity, **Then** it refuses, says the value is in
   quotes and should not be, and the output holds no part of the key.
2. **Given** a whole `export CSIS_CONFIG_IDENTITY=<key>` line (with or
   without `export`, with or without quotes) as the value, **When** a
   command reads it, **Then** it refuses, says the value holds the
   assignment as well as the key, and the output holds no part of the
   key.
3. **Given** the key in lower case, **When** a command reads it,
   **Then** it refuses, says the key's letter case is wrong, and the
   output holds no part of the key.
4. **Given** any value that holds a key and is refused, **When** the
   refusal is printed by `decrypt`, by a load, by a load under
   `--verbose`, or by a generated root's plan, **Then** no part of the
   key is printed.
5. **Given** a path that does not exist, **When** a command reads it,
   **Then** the refusal names that path, as today, so the operator sees
   what they mistyped.

---

### User Story 2 - An identity file's content in the variable opens values (Priority: P2)

An operator writes `export CSIS_CONFIG_IDENTITY="$(cat key.txt)"`, or a
CI secret holds the whole identity file (as the system's own GitHub
bootstrap describes it: "the whole file"), and the variable receives the
file's comment lines and its key. The system reads that text as it
reads the same text from the file, and opens the values.

**Why this priority**: it was the most likely of the four mistakes,
because it is what reading a key file into a variable gives. Accepting
it removes the mistake instead of reporting it (Clarifications).

**Independent Test**: set the variable to an age-keygen file's content
and decrypt a marker encrypted to that key, and load the frozen fixture
with its identity given the same way: each opens, as with the file's
path.

**Acceptance Scenarios**:

1. **Given** the content of an age-keygen identity file (comment lines,
   then the key) as the value, **When** a command decrypts a value
   encrypted to that key, **Then** it opens, as it does with the file's
   path.
2. **Given** the same content with Windows line endings, **When** a
   command reads it, **Then** it opens values as the file's path does.
3. **Given** content of that shape whose key line cannot be used (no
   key line, the key in lower case, a damaged key), **When** a command
   reads it, **Then** it refuses as the same text in a file is refused,
   and no part of the key is printed.

---

### Edge Cases

- A value that is a path to a directory or a file: read as today. A file
  that holds no key line is refused naming the file, as today; nothing
  in that refusal is the key.
- A file whose key line the library cannot read: refused as today, as a
  `ValueError` naming the file and the library's reason. The library's
  reason is proven not to repeat the key (FR-006).
- A key followed on the same line by other text (a trailing comment):
  the library refuses it as a damaged key, as today, and its reason
  holds no part of the key (FR-006).
- A value pasted with Windows line endings: its lines are read as lines,
  and any refusal holds no part of the key.
- A value of only spaces or blank lines: today it is read as the current
  directory. If that directory holds identity files, they open values
  (measured: a blank value in the frozen fixture's directory opened a
  value with its `.age-identity`, research R7); if it holds none, the
  refusal names an empty value and "that directory". It is refused as
  not set instead, and never read as the current directory (FR-007).
- A long single-line value with no key prefix and no path separator, for
  example a key's secret part pasted without its `AGE-SECRET-KEY-1`: it
  could be part of a key, so it is withheld; the plan names a refused
  value only when it reads as a path (FR-003, plan D1).
- The starters' CI writes its secret to a file and sets the variable to
  the file's path: unaffected; its refusals name only the path.
- A traceback: the command line's tracebacks print no local variables.
  The locked command-line library defaults to that, and the system's
  app says so outright (plan D2), so no version in the admitted range
  can change it. `--verbose` prints the exception's message, which
  FR-001 covers.
- A key that was printed before this change, in a log or an issue: out
  of scope (Assumptions).

## Requirements *(mandatory)*

### Functional Requirements

**What a refusal may say**

- **FR-001**: No refusal of `CSIS_CONFIG_IDENTITY`'s value may repeat
  the value, or any part of it, when the value holds a key or could
  hold part of one. At the least this covers every value that holds
  `AGE-SECRET-KEY-` in any letter case, and every value of more than one
  line. It holds wherever the refusal is printed: by `decrypt`,
  `reencrypt`, `mask` and `materialize`; by a load, in its one-line form
  and under `--verbose` with its traceback; and by a generated root's
  plan.
- **FR-002**: The kit's own refusals of the value (not set, each
  mistake below, and a value that is nothing usable) MUST still say
  what was wrong. Each names
  `CSIS_CONFIG_IDENTITY` and the forms the variable accepts, and for
  each mistake below it says which one it is and what to give instead,
  without the value:
  - the value is wrapped in quotes;
  - the value holds an assignment (`CSIS_CONFIG_IDENTITY=`, with or
    without `export`) as well as the key;
  - the key's letter case is wrong.

  A value that holds a key and matches none of them is refused as not
  one of the accepted forms, without repeating it. An identity file's
  content, a file and a directory are refused with the words a file or
  a directory gets today (FR-004); those name the variable or the file
  and need not list the forms.
- **FR-003**: A value that reads as a path (one line, with a path
  separator or a leading `~`, holding no `AGE-SECRET-KEY-` in any
  letter case) and names nothing MUST still be named in its refusal, as
  today. Which other single-line values are named is the plan's
  decision, erring toward withholding.
- **FR-004**: The content of an identity file given as the value
  (blank lines and `#` comment lines, then one `AGE-SECRET-KEY-1` line)
  MUST be accepted as a fourth form, read exactly as the same text is
  read from a file today: it opens what the file's path opens, and
  where the file's text would be refused the content is refused at the
  same point, without repeating any part of it (FR-001). It is
  documented with the other three forms (Clarifications).
- **FR-005**: Every refusal that is a `MissingIdentityError` today stays
  one, refused at the point where it is refused today, so a load still
  reports it as the environment's failure, with its remedy and its exit
  code. A key the library refuses stays a `ValueError` that is not a
  `MissingIdentityError`. One exception: a value FR-004 now reads as an
  identity file's content is refused as the same text in a file is, so
  content whose key line the library cannot read becomes that
  `ValueError` (today it is a `MissingIdentityError`, the value read as
  a path), and a load that meets it fails as a load fails today on an
  identity file with a damaged key line.
- **FR-006**: The library's own refusals of a key line it cannot read
  MUST be proven, with the version the lock resolves, not to repeat the
  key.
- **FR-007**: A value of only spaces or blank lines MUST be refused as
  not set, as an empty value is, and never read as the current
  directory.

**What does not change**

- **FR-008**: The three forms accepted today (beside the fourth that
  FR-004 adds), what each opens, and how a directory's identities are tried stay as they
  are. Every other refusal stays as it is: no identity opens the value,
  no recipients, a marker used as a mapping key, a marker inside a
  longer string. The emission does not change: the shared golden and
  the core golden stay byte for byte as they are (Constitution IV).

**Tests and statements**

- **FR-009**: Tests MUST guard FR-001 over every mistake FR-002 names
  and their variants (both kinds of quote, the assignment with and
  without `export` and with and without quotes, the key in lower and in
  mixed case, Windows line endings) and over a file's content whose key
  line cannot be used, with a key made for the test, by asserting that
  no part of the key appears in the refusal. They MUST NOT assert the
  refusal's wording (Constitution IX). They MUST also guard FR-004 (a
  file's content opens what its path opens, with either line ending),
  FR-005's kinds of error and FR-007.
- **FR-010**: Every statement the change makes false MUST be corrected
  in the same change (Constitution X). That includes the two package
  READMEs that quote the refusal with the value in it (the system's and
  the engine's), and every document that lists the variable's forms,
  which gains the fourth (the configuration and operations documents
  among them).

**Releases**

- **FR-011**: The change MUST raise the kit's last version number and
  MUST NOT change the contract. The families released from their own
  repositories (the AWS family, the Google Cloud family, the Okta
  plugin) MUST need no change and no release; their tests build the
  refusal themselves and do not read its words. The system's release
  that carries the new kit MUST be published with every run it starts
  passing, and taken by the reference configuration with `config-drift`
  exit 0.

### Key Entities

- **Identity value**: the text of `CSIS_CONFIG_IDENTITY`; a key, a path
  to a file or a directory, or an identity file's content (FR-004). When it holds
  a key it is a secret and is never printed.
- **Identity refusal**: what the system says when the value cannot be
  used: which variable, what was wrong, the forms it accepts, and the
  path when the value was a path. A `MissingIdentityError` except when
  the library refuses a key.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Over every value FR-009 lists, made from a fresh key,
  0 refusals hold the key or any run of eight characters of its secret
  part (what follows the `AGE-SECRET-KEY-1` every key shares, which a
  refusal may name), in any letter case, in what `decrypt`, a load and
  a load under `--verbose` print. On
  2026-12-07 four of those mistakes printed the whole key.
- **SC-002**: Every refusal FR-002 governs carries
  `CSIS_CONFIG_IDENTITY` and the four forms, as the tests assert by the
  names the message carries (not its sentences, Constitution IX). That
  each mistake FR-002 names is named in its refusal is read in the
  quickstart as well (T017); the reading adds to the tests, it does not
  replace them.
- **SC-003**: A path that does not exist is named in its refusal, as
  today.
- **SC-004**: 0 refusals change kind beyond FR-005's one exception:
  every one that was a
  `MissingIdentityError` still is, and a load that meets one exits with
  the code it exits with today.
- **SC-005**: `just test` and `just full-test` pass; the shared golden
  and the core golden: 0 files changed.
- **SC-006**: The reference configuration takes the release with
  `config-drift` exit 0, and the three families pass their acceptance
  tests on the new kit with 0 changes of their own.
- **SC-007**: An age-keygen file's content given as the value opens
  every value its path opens: 0 values that the path opens and the
  content does not, over the frozen fixture's markers.

## Assumptions

- The leak was measured, not inferred: the table under Why was produced
  on 2026-12-07 on `develop` (`556600d9`) with a key made for the
  probe, and no real key.
- The command line's tracebacks show no local variables. The
  command-line library's installed version defaults to not showing them.
  The plan checked this (research R4) and turns them off explicitly
  (D2), because the oldest version the packages admit was not checked.
- GitHub hides a registered secret's exact text in job logs, but not a
  changed form of it (the same key in lower case, or one line of a
  multi-line secret with quotes around it). This change does not rely on
  that hiding.
- Keys already printed before this change (in a terminal's scrollback,
  a log or an issue) are out of scope. A key printed somewhere public
  opens every value ever encrypted to it, including those in a public
  repository's history, so re-encrypting to a new identity (`reencrypt`,
  which the operations document describes) protects only what is
  written afterwards; the secrets themselves have to be changed. This
  change does not alter that guidance.
- The patch-only rule holds: the kit and the system move by their third
  number; the contract does not move. The encryption module is not on
  the kit's declared surface, and the error's class is unchanged.
- The forms of the variable, and the refusals of values that cannot hold
  a key, are otherwise as specification 019 left them.
- Releases, pushes and merges are the operator's, on the operator's
  word.
