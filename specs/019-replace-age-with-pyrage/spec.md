# Feature Specification: Encrypted values are opened and written by a maintained library, and print no warning

**Feature Directory**: `specs/019-replace-age-with-pyrage`

**Feature Branch**: `feature/019-replace-age-with-pyrage` (to be created from `develop` when implementation starts)

**Created**: 2026-12-07

**Status**: Complete, 2026-12-07 ([tasks](tasks.md), 35 of 35 tasks,
the definition of done met at T029): released in 0.1.20.dev1 (the kit
0.2.9) and taken by the reference, `config-drift` exit 0; the published
release, installed as an operator installs it, encrypts and decrypts
with no warning (T030); the AWS family, the Google Cloud family and the
Okta plugin pass their `just test` on the kit 0.2.9 with no change of
theirs beyond the AWS family's and the Okta plugin's one `dev` line
(T028, T031); merged to `develop` (`4fdbd1e9`), the branch kept; `just
test` and `just full-test` pass; `develop`'s CI and CI from scratch
pass; the quickstart walked; converged once, the six tasks it appended
all done. Tasks ready the same day (29 tasks); planned the same day
([plan](plan.md)), its seven decisions taken at their defaults and
SC-005 reworded on the operator's word the same day; drafted the same
day, with its one question answered (Clarifications)

**Input**: User description: "specify replacing age with pyrage" (the
operator, 2026-12-07), after asking "Should we change anything about how
we use the "age" library to eliminate the DSA warnings?" and reading the
answer: the warning is the notice of a coming break, and replacing the
library was the recommendation.

**Users served**: operators, who encrypt, decrypt and rotate
configuration values, load configurations that hold them, and run
generated roots that decrypt them at plan time; an adopting team, whose
fresh install of a release must keep opening the values its
configuration holds; a plugin author, whose plugin's suite runs on the
kit and prints the warning today.

**Advances (GOALS.md)**: none: it keeps a capability the system already
has from breaking. Encrypted values are how a configuration repository
holds its rosters and secrets as text in a public repository (they serve
"Operate entirely on text configuration" and "Have the capacity to
manage users and groups"); that capability stays as it is, and no
requirement moves.

## Clarifications

### Session 2026-12-07

- Q: What happens to the three helper scripts in `bin/`, which use the
  same library: carry all three to the new library; retire
  `crypt_age.sh` and `rotate_age.sh` (the command line's `encrypt`,
  `decrypt` and `reencrypt` do the same) and carry `gen_age.sh`; or
  retire all three (`age-keygen` makes keys)? → A: B: retire
  `crypt_age.sh` and `rotate_age.sh`, and carry `gen_age.sh` to the new
  library (FR-012).
- Q: SC-005 says no environment this repository builds holds the `age`
  library, but the low-end runs of `just test` install the oldest published
  kit, which depends on it: what does SC-005 cover? → A: the environments
  that install the kit this change makes (the operator, "SC-005: reword",
  at planning).
- Q: In the AWS family and the Okta plugin, `charset-normalizer` came
  only through the old library (by way of `requests`), and their
  `reuse lint` needs it on a machine without `libmagic`: install
  `libmagic` where the families are tested, run their tests in a
  container that has it, or change the families? → A: change the
  families: each declares `reuse[charset-normalizer]` in its `dev`
  group, a change to what they develop with, not to what they publish,
  so no release follows (the operator, "pick #3", at implementation,
  T031). FR-010 and SC-006 name this one exception.

## Why

The system encrypts and decrypts configuration values with the `age`
Python library: pure Python, version 0.5.1, released 2023-05-06, its
repository last changed 2023-11-13. The library names the `cryptography`
package's DSA private-key class in code that runs when its file module is
imported (`age/openssh_keys.py`, lines 20 and 83), although the system
never uses an SSH or DSA key. `cryptography` 51 deprecated DSA, so every
import prints two `CryptographyDeprecationWarning`s: on every `encrypt`,
`decrypt` and `reencrypt`, on every load of a configuration that holds
an encrypted value, on every generated root's decryption at plan time,
on every `materialize`, and 24 times in this repository's acceptance
tests (2026-12-07, after the lock was rebuilt).

The warning says DSA "will be removed in a future release". When it is,
the class no longer exists and importing the library fails: no encrypted
value can be opened or written, and every configuration that holds one
fails to load. This repository's lock holds `cryptography` back until
the next time the lock is rebuilt. An install of a release does not use
that lock: an operator's install, the reference's take and a
configuration repository's CI each resolve `cryptography` afresh, and
each would fail on the day that version is published, with no change on
our side. The three helper scripts in `bin/` declare `age` with no lock
at all, so they would fail the same day.

The system uses a small part of age: X25519 identities
(`AGE-SECRET-KEY-1…`), `age1…` recipients, encrypting to them and
decrypting with them. It uses no SSH keys, no passphrases and no armored
files.

`pyrage` is a set of Python bindings to `rage`, the Rust implementation
of age (MIT licence; version 1.4.0, released 2026-08-23; its repository
active in November 2026). It implements the same file format,
age-encryption.org/v1, and has no Python dependencies, so it does not
depend on `cryptography` at all. Version 1.4.0 publishes one prebuilt
package for every CPython from 3.10 on, for each of: macOS (Intel and
Apple silicon), Linux with glibc 2.17 or later on x86_64 and on aarch64,
and Windows on x86_64. It also publishes its source, which needs a Rust
toolchain to build. It publishes nothing prebuilt for Linux with musl
(Alpine), for PyPy, or for free-threaded Python builds.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Encrypting and decrypting print only their result, and keep working (Priority: P1)

An operator encrypts a value, decrypts one, rotates a configuration to
its recipients, loads a configuration that holds encrypted values, or
runs a generated root that decrypts at plan time. Each does its work and
prints only its own output, and none of it depends on `cryptography`
keeping DSA.

**Why this priority**: this is the defect: noise on every use today,
and a break that will come with no change on our side.

**Independent Test**: in a fresh environment that installs the system
from this repository with the newest `cryptography`, encrypt a value to
a recipient, decrypt it, load the frozen fixture with its identity, and
run `reencrypt --dry-run` over a copy; each exits 0 with no warning on
stderr. Then use the system's encryption with Python's warnings turned
into errors; nothing is raised.

**Acceptance Scenarios**:

1. **Given** an identity and its recipient, **When** an operator runs
   `cs-image-system encrypt <value>` and then `cs-image-system decrypt`
   on the marker it printed, **Then** the value comes back and stderr
   holds no warning.
2. **Given** a configuration that holds encrypted values, and its
   identity, **When** it is loaded (`validate`, a dry run), **Then** it
   loads as before and prints no warning.
3. **Given** Python's warnings filter set to turn every warning into an
   error, **When** the system encrypts and decrypts, **Then** nothing is
   raised.
4. **Given** the system installed, **When** its installed packages are
   listed, **Then** the `age` library is not among them.

---

### User Story 2 - Every value already written still opens, and every value written now opens anywhere (Priority: P1)

Configurations hold values encrypted by the system's earlier releases,
by the helper scripts and by the `age` command-line tool; operators and
CI hold their identities in the three forms the system accepts. After
the change each of those values opens as before. A value the system
writes after the change opens with the `age` command-line tool and with
the release before this one, so one operator can rotate a configuration
on the new release while CI, pinned to an older one, still reads it.

**Why this priority**: a value that stops opening is a configuration
that stops loading. The format is the contract with everything already
committed.

**Independent Test**: decrypt every marker committed in the frozen
fixture and the examples with their identities; encrypt with the new
code and decrypt with the `age` command-line tool and with the release
before this one; generate the frozen fixture's emission and compare it
with the goldens.

**Acceptance Scenarios**:

1. **Given** every `ENC[age:…]` marker committed in the frozen fixture,
   the examples and the reference configuration, **When** each is
   decrypted with its identity, **Then** each opens to the plaintext the
   release before this one gives.
2. **Given** `CSIS_CONFIG_IDENTITY` set to the key itself, to an identity
   file in the age-keygen layout (comment lines, then the key), or to a
   directory of `*.age-identity` files, **When** a value is decrypted,
   **Then** each form opens it, and in a directory each identity is
   tried until one opens it, as before.
3. **Given** a value the new code encrypts to two recipients, **When** it
   is decrypted with either identity by the `age` command-line tool, and
   by the release before this one, **Then** it opens.
4. **Given** a value encrypted to other recipients, no identity, an empty
   recipient list, a marker used as a mapping key, or a marker inside a
   longer string, **When** the system meets it, **Then** it refuses as
   before, at the same point, naming the same thing.
5. **Given** the frozen fixture, **When** its emission is generated,
   **Then** the shared golden and the core golden are unchanged byte for
   byte (Constitution IV).
6. **Given** a key pair made by `bin/gen_age.sh`, **When** the system
   encrypts a value to its recipient, **Then** the system and the `age`
   command-line tool each open it with its identity, and the script
   wrote the files it writes today, with the same modes.

---

### User Story 3 - An install needs no compiler where the system runs (Priority: P2)

An adopting team or an operator installs a release, and CI builds its
environment, on the platforms the system runs on today. The new library
arrives prebuilt; nobody needs a Rust toolchain.

**Why this priority**: the library's published packages cover every
platform in use today, so this is a check to make and keep rather than
work to do; the places they do not cover must be said.

**Independent Test**: install the system on each named platform and read
in the installer's output that the library came prebuilt.

**Acceptance Scenarios**:

1. **Given** the CI runner (Ubuntu 24.04, x86_64), the CI runner image
   (AlmaLinux 10, x86_64), and macOS on Intel and on Apple silicon, each
   with a Python the system supports, **When** the system is installed
   from the index, **Then** the library is installed from a prebuilt
   package and nothing is compiled.
2. **Given** a platform for which the library publishes nothing prebuilt,
   **When** an operator reads the installation documents, **Then** they
   learn that an install there builds the library from source and needs
   a Rust toolchain.

---

### Edge Cases

- An identity file with comment lines or blank lines before the key, as
  `age-keygen` writes it: the key line is found, as today.
- A directory where one identity opens a value and another does not:
  each is tried until one opens it; a value none opens is refused, naming
  the variable and how many identities were tried, as today.
- A marker whose ciphertext was made by the `age` command-line tool in
  its armored (text) form: it opens if the release before this one opens
  it, and is refused if that release refuses it. This specification adds
  no form and removes none.
- A recipient that is not an `age1…` key (an SSH public key): refused,
  as today; the system never accepted one.
- A plugin that passes identities of its own to the run context's
  decryption: the contract types them as any value. No plugin in the
  system's repositories does this. The identities the kit reads from the
  environment become the new library's objects; this is not on the
  kit's declared surface.
- An environment upgraded in place that still holds the `age` library
  beside the new one: nothing imports it, and it does no harm.
- An install where the library publishes nothing prebuilt: it builds
  from source if a Rust toolchain is present, and fails naming the
  missing toolchain if not (US3, scenario 2).
- A configuration pinned to the release before this one keeps the old
  library, and keeps printing the warning until it takes a release that
  carries this change.

## Requirements *(mandatory)*

### Functional Requirements

**The library**

- **FR-001**: The kit (`cs-image-system-base`) MUST encrypt and decrypt
  configuration values with `pyrage` and MUST NOT depend on the `age`
  library. Nothing in this repository's packages, tests or scripts may
  import `age`.
- **FR-002**: Encrypting, decrypting, rotating, loading a configuration
  that holds encrypted values, and a generated root's decryption at plan
  time MUST print no warning from the encryption library or from
  anything it depends on, under the newest `cryptography` that the lock
  and a fresh install resolve.

**The format and its forms**

- **FR-003**: The marker MUST stay `ENC[age:<base64 of a standard
  age-encryption.org/v1 file>]`, encrypted to the X25519 recipients of
  `encryption.recipients`. The forms of `CSIS_CONFIG_IDENTITY` (the key
  itself, an identity file in the age-keygen layout, a directory of
  `*.age-identity` files, each tried until one opens the value) MUST stay
  as they are. Everything around the library (how markers are found,
  substituted, written back as ciphertext and hidden in a log) is
  unchanged.
- **FR-004**: Every marker that the release before this one opens with
  a given identity MUST open with it after the change, to the same
  plaintext. This MUST be proven over every marker committed in the
  frozen fixture and the examples, and over the reference
  configuration's markers when the reference takes the release.
- **FR-005**: Every marker written after the change MUST open with the
  `age` command-line tool and with the release before this one.
- **FR-006**: The refusals MUST stay as they are: no identity set, an
  identity value that names nothing usable, no identity that can open
  the value, no recipients declared, a marker used as a mapping key, and
  a marker inside a longer string. Each is refused at the point where it
  is refused today and names what it names today.
- **FR-007**: The emission MUST NOT change: the shared golden and the
  core golden stay byte for byte as they are (Constitution IV).

**Platforms**

- **FR-008**: On every platform the system is installed on today (the CI
  runner, Ubuntu 24.04 on x86_64; the CI runner image, AlmaLinux 10 on
  x86_64; macOS on Intel and on Apple silicon), for each Python the
  system supports (3.13 and later), an install MUST take the library
  prebuilt and compile nothing. The plan MUST check this against the
  published packages of every version the declared range admits, and
  the acceptance tests or CI MUST show it on the platforms CI runs on.
- **FR-009**: The installation documents MUST say that the encryption
  library is a compiled package, and that an install where it publishes
  nothing prebuilt builds it from source and needs a Rust toolchain. They
  MUST NOT restate the library's own list of platforms (Constitution
  VIII).

**Releases**

- **FR-010**: The change MUST raise the kit's last version number: a
  dependency changes, and nothing on the kit's declared surface is
  removed or altered. The contract MUST NOT change. The families
  released from their own repositories (the AWS family, the Google Cloud
  family, the Okta plugin) MUST need no change and no release: their
  ranges on the kit admit the new kit, and they take it when they next
  rebuild their locks. One exception, decided at implementation (see
  Clarifications): the AWS family and the Okta plugin each declare
  `reuse[charset-normalizer]` in their `dev` group, which the old library
  had supplied by chance; it changes nothing they publish, so they still
  need no release.
- **FR-011**: The system's release that carries the new kit MUST be
  published with every run it starts passing, and taken by the reference
  configuration with `config-drift` exit 0, every encrypted value of the
  reference opening under it.

**The helper scripts**

- **FR-012**: `bin/crypt_age.sh` (encrypts or decrypts one value) and
  `bin/rotate_age.sh` (re-encrypts a configuration's values to new
  recipients) MUST be removed: the command line's `encrypt`, `decrypt`
  and `reencrypt` do what they do. `bin/gen_age.sh` MUST be carried to
  the new library and keep doing what it does today: under
  `~/.config/cs-image-system/age/` (created with mode 0700 if absent) it
  writes `<holder>.age-identity` in the age-keygen layout with mode
  0600, `<holder>.age-recipient` with mode 0644, and appends one line to
  `recipients.txt`; it prints the public key and nothing else on stdout;
  and it never overwrites an existing identity unless `--force` is
  given. A key pair it makes MUST work with the system and with the
  `age` command-line tool. The documents that send a reader to the two
  removed scripts MUST send them to the commands instead.

**Statements**

- **FR-013**: Every statement the change makes false MUST be corrected
  in the same change (Constitution X): the module's and the scripts'
  descriptions that name the pure-Python library, and any document that
  names it. Documents that describe the format keep describing the
  format.

### Key Entities

- **Marker**: `ENC[age:<base64>]`, a configuration value encrypted to
  every recipient the configuration declares; what the configuration,
  the emission and the records carry in place of the plaintext.
- **Identity**: an X25519 private key, `AGE-SECRET-KEY-1…`, that opens a
  marker encrypted to its recipient; given to the system by
  `CSIS_CONFIG_IDENTITY` in one of three forms; never committed.
- **Recipient**: an X25519 public key, `age1…`, listed under
  `encryption.recipients` in `cfg/_config.yml`; every value is encrypted
  to all of them.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Encrypting and decrypting a value with an install of the
  release that carries this change prints 0 warning lines. The
  acceptance tests' warning summary holds 0 deprecation warnings from
  `cryptography`, against 24 on 2026-12-07.
- **SC-002**: Every marker committed in the frozen fixture and the
  examples, and every marker in the reference configuration, opens with
  its identity after the change: 0 that opened before and do not open
  now.
- **SC-003**: A value written after the change opens with the `age`
  command-line tool and with the release before this one, with either
  of two recipients' identities.
- **SC-004**: The shared golden and the core golden: 0 files changed.
- **SC-005**: `just test` and `just full-test` pass; on the CI runner and
  in the runner image the installer's output shows the library installed
  prebuilt; no environment that installs the kit this change makes holds
  the `age` library. (The low-end runs of `just test` install the oldest
  published kit their ranges admit, which brings `age` with it, until
  those floors move: research R11.)
- **SC-006**: The released AWS and Google Cloud families and the Okta
  plugin install with the system release that carries this change, with
  0 changes of their own beyond FR-010's one exception, and their
  acceptance tests pass.
- **SC-007**: The reference configuration takes that release with
  `config-drift` exit 0.
- **SC-008**: `bin/` holds `gen_age.sh` and neither of the two removed
  scripts, and no document sends a reader to either of them.

## Assumptions

- The operator chose `pyrage` on 2026-12-07, over three alternatives:
  - silencing the warning where the library is imported, which hides
    the only notice of the coming break;
  - capping `cryptography` below the version that removes DSA, which
    means guessing that version and holds back security fixes;
  - keeping `age`, which has had no release since 2023.
- The patch-only rule holds: the kit and the system move by their third
  number; the contract does not move.
- The kit's declared surface (its committed baseline) lists its base
  classes, models and their fields; the encryption module is not among
  them, so a change of library raises the kit's last number, by the
  kit's own rule.
- The `age` and `age-keygen` command-line tools stay where they are: in
  the CI runner image, and in the reference's instructions for making a
  key. They are a separate program, not this library, and they are the
  independent check of the format (FR-005).
- The families released from their own repositories import no part of
  the `age` library: the AWS family's tests name one error class of the
  kit's encryption module, and the Okta plugin's tests call its
  encryption helper with recipients written as text. Neither depends on
  the library's objects.
- No platform without a prebuilt package (Linux with musl, PyPy, a
  free-threaded Python) is in use today.
- The two removed scripts ran without the system installed. Encrypting
  and decrypting where values are used needs the system there anyway;
  an operator who wants to open a value without it uses the `age`
  command-line tool, which reads the same format. `gen_age.sh` stays
  because it is the one key maker that needs nothing but `uv`.
- Releases, pushes and merges are the operator's, on the operator's
  word.
