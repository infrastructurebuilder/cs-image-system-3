# Data model: Encrypted values are opened and written by a maintained library, and print no warning

Nothing here is new. The entities are the spec's. This page records what
parses each one before and after the change, and what each refusal is.

## Marker

- **Form**: `ENC[age:<base64>]`, matched by the contract's `MARKER_RE`.
  Inside a longer string the module's `INLINE_MARKER_RE` finds it.
- **The base64 decodes to** a binary age-encryption.org/v1 file. It
  starts with the line `age-encryption.org/v1`, then one stanza per
  recipient, then the payload.
- **Written by** `encrypt_value(plaintext, recipients)`.
  - Before: the old library's `Encryptor`.
  - After: `pyrage.encrypt`.
  - In both, a file holds one stanza per recipient. The new library
    also writes one "grease" stanza, as the `age` tool does (research
    R3).
- **Opened by** `decrypt_marker(marker, identities)`, one identity at a
  time until one opens it.
  - Before: the old library's `Decryptor`.
  - After: `pyrage.decrypt`.
- **Refused** (unchanged; each is a `ValueError`):

  | Case | Refusal |
  | --- | --- |
  | not a marker | "not an ENC[age:...] marker" |
  | no identity opens it | "no identity in CSIS_CONFIG_IDENTITY can decrypt this value (N tried; it was encrypted to other recipients)" |
  | armored rather than binary | the same refusal as no identity opening it (research R5, plan D4) |

  As a mapping key, a marker is refused with `EncryptedKeyError`.
  Inside a longer string, it is refused with `InlineMarkerError`.

## Identity

- **Form**: one line `AGE-SECRET-KEY-1…`, an X25519 private key.
- **Given by** `CSIS_CONFIG_IDENTITY`, in one of three forms (unchanged):
  - the line itself;
  - the path of a file in the age-keygen layout (comment lines, then
    the key line);
  - a directory of `*.age-identity` files, sorted by name and each
    tried in turn.
- **Parsed by** `_parse_identity_text(text, source)`, which takes the
  first line starting `AGE-SECRET-KEY-1`.
  - Before: `AgePrivateKey.from_private_string`.
  - After: `pyrage.x25519.Identity.from_str`.
  - In memory it is the library's object. It is cached per value of the
    variable (`_identities_for`), and is never written anywhere.
- **Refused**:
  - `MissingIdentityError` (a `ValueError`), unchanged, for: no
    variable set; a file with no key line; a directory with no
    `*.age-identity` files; a value that names nothing.
  - A key line the library cannot parse: a `ValueError` naming the
    source and the library's reason (plan D5). Before, the old
    library's own `ValueError` named the reason alone.

## Recipient

- **Form**: `age1…`, an X25519 public key, listed under
  `encryption.recipients` in `cfg/_config.yml` and read raw by
  `recipients_from_config`, with no identity needed.
- **Parsed by** `encrypt_value`.
  - Before: `AgePublicKey.from_public_string`.
  - After: `pyrage.x25519.Recipient.from_str`.
- **Refused**:
  - An empty list: "no recipients: declare encryption.recipients in
    cfg/_config.yml", unchanged, raised by the kit before the library
    is called.
  - A recipient the library cannot parse (an SSH key, a damaged
    `age1…`): a `ValueError` naming the recipient and the library's
    reason (plan D5).
  - A secret key given as a recipient (the text holds
    `AGE-SECRET-KEY-`): a `ValueError` naming
    `encryption.recipients`, which never repeats the key. Added by the
    implementation's review, 2026-12-07.
  - An `age1…` key of small order (its X25519 point is one of the five
    of small order, the zero key among them): a `ValueError` naming the
    recipient, raised after the library parses it and before it
    encrypts. The library reads such a key, then panics encrypting to
    it, a `BaseException` past every `except Exception`. Added by the
    implementation's review, 2026-12-07.

## Key pair made by `bin/gen_age.sh`

Unchanged in every byte but the keys, under
`~/.config/cs-image-system/age/` (or `--dir`):

| File | Mode | Content |
| --- | --- | --- |
| the directory | 0700 | created if absent, its mode set every run |
| `<holder>.age-identity` | 0600 from creation | `# created: <UTC ISO time>`, `# holder: <label>`, `# public key: age1…`, then the key line |
| `<holder>.age-recipient` | 0644 | the public key and a newline |
| `recipients.txt` | as created | one line appended: `<public key>  # <label>` |

The script prints the public key alone on stdout. With an identity
already there and no `--force`, it exits 1 and writes nothing. A holder
that is empty, contains a slash or starts with a dot is refused with
exit 2.
