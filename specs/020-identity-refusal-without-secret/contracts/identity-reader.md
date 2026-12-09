# Contract: the identity reader and the commands that print its refusals

The kit's reader is internal to the kit (not on its surface baseline),
but its behaviour is what every command shows. This contract is what
the tests and the quickstart check.

## The reader

`identities_from_env(env=None) -> tuple` in
`packages/base/src/cs_image_system/base/encryption.py`, through
`_identities_for(value)`.

- **Accepts** (returns the identities): the key (row 3 of the
  [data model](../data-model.md)); an identity file's content (row 2,
  new); a directory (row 5); a file (row 6). Every value accepted today
  is accepted, with the same identities.
- **Refuses** with `MissingIdentityError`: rows 1, 2 without a key
  line, 4, 5 without identity files, 7; and a file with no key line.
- **Refuses** with `ValueError` that is not a `MissingIdentityError`: a
  key line the library cannot read, in the value, in its content or in
  a file. The library's error is chained (`__cause__`).
- **Never**: a refusal's message, or a chained error's message, that
  holds any run of 8 characters of the secret part of a key given in
  the value (what follows `AGE-SECRET-KEY-1`), in any letter case. The
  prefix itself is the same in every key, and a refusal may name it.

## The commands

Each prints the reader's refusal as it does today. Only the refusal's
words change; no exit code changes.

| Route | Prints | Exit |
| --- | --- | --- |
| `cs-image-system decrypt <marker>` | `decrypt: <refusal>` on stderr | 1 |
| `cs-image-system decrypt --json` (a generated root's plan) | `decrypt: <refusal>` on stderr | 1 |
| a load (`validate`, a run) | `the configuration cannot load: <source>: <path>: <refusal>` and its remedy: the `.envrc` remedy when the variable is unset or blank, otherwise that its value is to be corrected as the refusal says (convergence, T028) | 2 |
| a load with `--verbose` | the same, then the traceback: messages only, no local variables (research R4) | 1 |
| a load meeting a key line the library cannot read (in the value, an identity file's content or a file) | `Error reading config file : <refusal>`, then the traceback (no local variables) | 1 |
| `reencrypt` (loads nothing; reads the identity first) | `reencrypt: NOTHING written -- <refusal>` on stderr | 1 |
| `mask` (loads nothing; opens each file's markers) | `mask: <file>: <refusal>` for each file, then `mask: FAILED -- ...` | 1 |
| `materialize` (loads nothing) | `materialize: <refusal>` on stderr | 1 |

Corrected at convergence (T033): `reencrypt`, `mask` and `materialize`
were listed as loads; none of them loads the configuration.

## What the documents say

The four forms are stated in the configuration document's encryption
section (`docs/CONFIGURATION.md`, "The identity"), and listed where
they are listed today (the plan's Principle X list). The refusals the
package READMEs quote are quoted without a value.
