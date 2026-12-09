# Contract: the encryption functions, the commands and the key maker

What callers rely on. It is the same before and after this
specification; only the library underneath changes.

## The kit: `cs_image_system.base.encryption`

Not on the kit's declared surface. It is called by the engine, the
system's commands, the system's test helpers (`system.testing.run`),
and the families' and this repository's tests.

| Name | Signature | Returns | Raises |
| --- | --- | --- | --- |
| `identities_from_env` | `(env: dict[str, str] \| None = None) -> tuple` | the identities `CSIS_CONFIG_IDENTITY` names, as the library's objects | `MissingIdentityError`; `ValueError` for a key the library cannot parse |
| `_identities_for` | `(value: str) -> tuple` (cached) | as above, for one value | as above |
| `decrypt_marker` | `(marker: str, identities: Iterable \| None = None) -> str` | the plaintext | `ValueError` (not a marker; no identity opens it; armored); `MissingIdentityError` when `identities` is `None` and the variable is unset |
| `encrypt_value` | `(plaintext: str, recipients: Iterable[str]) -> str` | a marker encrypted to every recipient | `ValueError` (no recipients; a recipient the library cannot parse; a secret key given as a recipient, not repeated; an `age1…` key of small order, refused after the library parses it and before it encrypts) |
| `rotate_text`, `encrypt_fields_in_text`, `decrypt_fields_in_text`, `decrypt_tree`, `substitute_markers` | unchanged | unchanged | what the four above raise, at the same points |

Rules:

- An identity passed in `identities` is whatever `identities_from_env`
  returns. Its type is the library's and is not part of this contract;
  the run context's protocol types it as `Any`.
- No plugin builds identities of its own (the spec's edge cases).
- Every refusal is a `ValueError` or a subclass of it (FR-006). No
  exception class of the library reaches a caller.
- Using these functions raises no warning (FR-002).

## The commands (`cs-image-system`)

Unchanged in their arguments, their output and their exits:

- `encrypt <value>|-`, and `encrypt --file F --field N…`;
- `decrypt <marker>|-`, `decrypt --json` (each generated root's
  `data "external"` at plan time), and `decrypt --file F --field N…`;
- `reencrypt [--dry-run]`;
- `materialize`.

Each now writes nothing on stderr from the library. A command that
caught `ValueError` before catches the same refusals now.

## The key maker: `bin/gen_age.sh`

```text
bin/gen_age.sh <holder> [--label "Full Name <email>"] [--force]
```

- Run as `uv run --script`. Its inline dependency becomes `pyrage`.
- Files, modes, output and exits: as in
  [data-model.md](../data-model.md#key-pair-made-by-bingen_agesh).
- A key pair it makes opens values written to its recipient, by the
  system and by the `age` tool.

## Removed

`bin/crypt_age.sh` and `bin/rotate_age.sh`. What they did is done by the
commands:

| Removed script | Command |
| --- | --- |
| `crypt_age.sh <value>` | `cs-image-system encrypt <value>` |
| `crypt_age.sh 'ENC[age:…]'` | `cs-image-system decrypt <marker>` |
| `rotate_age.sh` | `cs-image-system reencrypt` |

Opening a value where the system is not installed is the `age` tool's
job (`age -d -i <identity file>` on the decoded base64).
