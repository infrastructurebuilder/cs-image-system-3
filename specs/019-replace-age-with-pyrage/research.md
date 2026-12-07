# Research: Encrypted values are opened and written by a maintained library, and print no warning

Measured 2026-12-07 on `develop` at `e4726828`, and in a scratch
environment holding both libraries side by side (`pyrage` 1.4.0, `age`
0.5.1, `cryptography` 51.0.1, CPython 3.13.0, macOS on Intel) with the
`age` command-line tool v1.3.2 and two key pairs made by `age-keygen`.
Nothing here was run in, or written to, this repository.

## R1. The defect, measured

- **Decision**: replace the library (the operator's choice, the spec's
  Assumptions).
- **Evidence**: with Python's warnings turned into errors, importing
  `age.file` raises `CryptographyDeprecationWarning` ("DSA is deprecated
  and support will be removed in a future release") from
  `age/openssh_keys.py` lines 20 and 83. Without the filter, the same
  import prints both warnings. `just test` on 2026-12-07: 2774 passed,
  24 warnings, all of them this one.
- **Alternatives considered**: the three in the spec's Assumptions
  (silencing, capping `cryptography`, keeping `age`).

## R2. The calls the kit needs, and what each raises

- **Decision**: the kit uses five names, all reached as attributes of
  `pyrage` (R7):
  - `pyrage.x25519.Identity.from_str(line)` parses an
    `AGE-SECRET-KEY-1…` line;
  - `pyrage.x25519.Recipient.from_str(text)` parses an `age1…` key;
  - `pyrage.encrypt(data, recipients)` returns a binary
    age-encryption.org/v1 file;
  - `pyrage.decrypt(data, identities)` returns the plaintext;
  - `pyrage.x25519.Identity.generate()`, `.to_public()` and `str()` of
    each, for `bin/gen_age.sh`. `str()` of a parsed identity or
    recipient gives back the text it was parsed from.
- **What each raises**: `pyrage.IdentityError`, `RecipientError`,
  `EncryptError` and `DecryptError`. All four derive from `Exception`,
  **not** from `ValueError`. The old library raised `ValueError` for a
  bad key (`invalid Bech32 payload length`) and its own exception
  classes for a value it could not open.
- **Consequence**: the refusals are caught today as `ValueError`. The
  `decrypt` command catches `ValueError` and prints a message (exit 1),
  and `decrypt_tree` adds the path to a `ValueError`. So the kit turns
  `IdentityError` and `RecipientError` into `ValueError`, naming the
  source and the library's reason (plan D5). `DecryptError` is already
  caught by `decrypt_marker`'s `except Exception`, which raises the
  same `ValueError` as today ("no identity in CSIS_CONFIG_IDENTITY can
  decrypt this value (N tried; …)"). An empty recipient list is refused
  by the kit before the library is called, as today.
- **Alternatives considered**: passing every identity to one
  `pyrage.decrypt` call. It opens the same values, but an empty list
  raises the library's error, not the kit's. The kit keeps its loop,
  one identity per call, so the count in the message stays.

## R3. The format: every direction opens

- **Decision**: FR-004 and FR-005 hold by the format. Each later proof
  repeats this one against the code as built (quickstart).
- **Evidence**: one plaintext with non-ASCII characters, two recipients:
  - a value made by `pyrage` opens with the old library and with the
    `age` tool, with either identity;
  - a value made by the old library opens with `pyrage`, with either
    identity;
  - a value made by the `age` tool (binary) opens with both libraries.
- **A notice on the way back**: `rage` and the `age` tool add a
  "grease" stanza (a recipient of a random unknown type) to every file
  they write. The old library prints `Ignoring unknown recipient type
  '…-grease'` on **stderr** for each such file it opens (`age/file.py`
  line 101) and opens the value. So a release before this one, reading a
  value written after it, prints that line once per value. Its
  `decrypt` stdout is unchanged. It prints the same today for any value
  the `age` tool wrote.

## R4. Every committed marker opens to the same plaintext

- **Decision**: FR-004 is met for everything this repository commits.
  The reference's markers are proven when it takes the release (FR-011).
- **Evidence**: the scratch script decrypted every `ENC[age:…]` in
  `tests/fixtures` (the fixture and the goldens) and `docs/examples`
  with the fixture's test identity, using both libraries:
  - 53 distinct markers, in 17 files: 50 under `tests/fixtures` and 3
    under `docs/examples`;
  - none of them armored;
  - all 53 open with both libraries, to identical plaintexts. A digest
    of every (marker, plaintext) pair is the same for both libraries.

## R5. Armored ciphertext

- **Decision**: refused, as today (plan D4). The kit checks that the
  decoded marker starts with the binary header
  (`age-encryption.org/v1\n`), and refuses anything else with the
  refusal it raises today.
- **Evidence**: a value the `age` tool wrote with `-a` opens with
  `pyrage` and is refused by the old library
  (`ParserError: File signature not found.`). That refusal reached the
  operator as "no identity … can decrypt this value". The spec's edge
  case keeps it so: this specification adds no form.
- **Alternatives considered**: opening armored values. That is a new
  form, which the spec rules out; it would need the spec changed.

## R6. Platforms: prebuilt everywhere the system runs

- **Decision**: declare `pyrage>=1.4,<2` (plan D1). Make every
  environment this repository builds refuse to compile it (plan D2).
- **Evidence** (PyPI, 2026-12-07):
  - 1.4.0 (2026-08-23) publishes four wheels, each `cp310-abi3`, plus
    its source:
    - macOS 10.12 and later on Intel, 11.0 and later on Apple silicon
      (one universal2 file);
    - manylinux 2.17 on x86_64, and on aarch64;
    - Windows on amd64.
  - `Requires-Python: >=3.10`. An abi3 wheel serves every CPython from
    3.10 on, 3.13 and 3.14 included.
  - Nothing is published for musl, PyPy or free-threaded builds.
  - 1.2.4, 1.2.5 and 1.3.0 published the same four wheels: the set has
    not changed in two years.
- **The platforms in use**:
  - CI's runner, `ubuntu-24.04`. Its `quickstart` job runs `just init`
    in an `ubuntu:24.04` container on x86_64.
  - The runner image, AlmaLinux 10 on x86_64. Every other job runs
    `just init` in it, with Python 3.13 from `uv python install`.
  - The operator's machine, macOS on Intel.
  - macOS on Apple silicon (the universal2 wheel).
  - Both Linux systems have glibc well above 2.17.
- **The proof** (FR-008): uv's `no-build-package` setting under
  `[tool.uv]` in the workspace's `pyproject.toml`. With
  `no-build-package = ["pyrage"]`, uv refuses to build `pyrage` from its
  source, so `just init` fails rather than compiles wherever no wheel
  fits. Every `just init` (the operator's, every CI job's) then shows
  that the wheel was used.
- **Alternatives considered**:
  - reading "Built pyrage" in the installer's output, which nothing
    checks;
  - an exact pin, which needs a kit release for every library release
    and buys nothing while the platform set is unchanged.

## R7. Type checking

- **Decision**: add `pyrage-stubs` (the same author's PEP 561 stub
  package, 1.4.0, requiring `pyrage>=1.4.0,<2.0`) to the workspace's
  `dev` group, not to the kit (plan D3). The kit writes
  `import pyrage` and reaches `pyrage.x25519` as an attribute.
- **Evidence**: `pyrage` ships no type information: its `__init__.py`
  is `from .pyrage import *` over a compiled module. With
  `typeCheckingMode` "standard" and the workspace's pyright, 1.1.414,
  a sample using the five calls gives:

  | Sample | pyright result |
  | --- | --- |
  | no stubs | 4 errors: `"x25519" is unknown import symbol` and three "not a known attribute of module" |
  | with stubs, `from pyrage import x25519` | 0 errors, 1 warning (`reportMissingModuleSource`) |
  | with stubs, attribute form | 0 errors, 0 warnings |

- **Alternatives considered**: `# pyright: ignore[...]` on each use (four
  or more ignores, and every name typed as unknown).

## R8. `cryptography` stays in the lock, but not through the kit

- **Evidence**: three packages in `uv.lock` depend on `cryptography`:
  `age`, the Okta plugin and `google-auth`. After the change it is
  still locked for the other two. `just init` installs neither of their
  extras, so the workspace's environment may no longer hold it. No
  other locked package imports DSA. The warning came from `age` alone.
- **Found at implementation** (T005, T031): `age` also brought in
  `requests`, and with it `charset-normalizer`, the one module `reuse`
  could use to detect a file's encoding on a machine without the
  `libmagic` system library. This repository, the AWS family and the
  Okta plugin had no other source of it (the Google Cloud family keeps
  `requests` through `google-api-core`). Each of the three now declares
  `reuse[charset-normalizer]` in its `dev` group.

## R9. Versions

- **Evidence**:
  - The kit's declared surface (`packages/base/surface-baseline.txt`,
    1652 lines) does not list `cs_image_system.base.encryption`. By the
    kit's rule ([WRITING_A_PROVIDER.md](../../docs/WRITING_A_PROVIDER.md))
    the change raises its last number.
  - The kit is at 0.2.8, already on TestPyPI, so it moves to 0.2.9.
    `just sdk-bump kit last` moves the version and the ten
    `cs-image-system-base==0.2.8` pins between this repository's
    packages, then locks.
  - The contract does not move.
  - Every range on the kit admits 0.2.9:
    - the AWS family `>=0.2.7,<0.3`;
    - the Google Cloud family and the Okta plugin `>=0.2,<0.3`;
    - this repository's docker plugin and `tofu-roots` `>=0.2.4,<0.3`.
  - The families' locks hold 0.2.8 and `age` until they next rebuild
    (FR-010).

## R10. The helper scripts

- **Evidence**:
  - `bin/crypt_age.sh` is 144 lines and `bin/rotate_age.sh` is 196.
    Three statements name them: the docstring of `encryption.py`
    (lines 24-26), `docs/CONFIGURATION.md` lines 2666-2667, and
    `docs/OPERATIONS.md` lines 4402-4404. No sibling repository (the
    reference, the starter tree, the AWS and Google Cloud families, the
    Okta plugin) names any of the three.
  - `bin/gen_age.sh` (88 lines) calls `AgePrivateKey.generate()`,
    `public_key().public_string()` and `private_string()`. The
    `pyrage` equivalents are `Identity.generate()`, `str(to_public())`
    and `str()`.
  - No test runs `gen_age.sh` today.
  - The script is `uv run --script` with inline dependencies. It is
    also plain Python, so a test can run it with the workspace's own
    interpreter, which holds `pyrage` through the kit. That needs no
    network and no ephemeral environment.

## R11. Environments that still hold `age` by design

- **Evidence**: the "low end" isolated runs of `just test` install the
  oldest published kit their ranges admit, 0.2.5, from the index, to
  prove the docker plugin and `tofu-roots` still work with it. That kit
  depends on `age`, so those runs' environments hold it and print its
  warnings until the ranges' floors move. SC-005's "no environment this
  repository builds holds the `age` library" cannot hold for them
  without raising those floors, which would end what those runs prove.
  SC-005 was reworded on the operator's word, 2026-12-07 ("SC-005:
  reword"): it covers the environments that install the kit this change
  makes (plan, "A note on SC-005").

## R12. Where the cross-implementation proofs run

- **Decision**: in the quickstart walk, not in `just test` (plan D6).
- **Evidence**:
  - A test that calls the `age` tool would make that tool a
    prerequisite of `just test` for everyone who runs it. Today it is
    not: no test calls it. The rule on skips forbids skipping such a
    test where the tool is absent.
  - A test that installs the release before this one would need the
    index at test time.
  - Both checks are commands with a recorded result (Constitution II),
    walked on the final code before the merge. `just test` keeps the
    proofs that need neither: R4's committed markers through the
    golden and the examples' test, and the refusals and the warning
    check.
