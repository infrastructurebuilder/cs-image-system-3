# Data model: the identity value and its refusal

No stored data changes. Two things are modelled: the text of
`CSIS_CONFIG_IDENTITY` and what the system says when it cannot use it.

## The identity value

The text of `CSIS_CONFIG_IDENTITY`, trimmed of spaces and line breaks
at both ends. It is read in this order; the first rule that matches
decides, except that rows 5 and 6 are tried before row 4 (convergence,
T029): a value naming an existing directory or file is read as on
`develop`, even when its name holds `age-secret-key-1`.

| # | The value, trimmed | Read as | Outcome |
| --- | --- | --- | --- |
| 1 | absent, empty, or nothing but spaces and line breaks | not set | refused: the not-set refusal (FR-007 adds the blank case) |
| 2 | more than one line | **an identity file's content** (new, FR-004) | the first `AGE-SECRET-KEY-1` line opens values, as in a file; no such line, or one the library cannot read, is refused as a file's text is |
| 3 | one line starting with `AGE-SECRET-KEY-1` | the key | the library reads it; a line it cannot read is refused with the library's reason (a `ValueError`, not a `MissingIdentityError`) |
| 4 | one line holding `age-secret-key-` in any letter case, anywhere else, naming no existing directory or file | a key with something wrong around it | refused, naming each recognised mistake (below) (new) |
| 5 | one line naming an existing directory | a directory of `*.age-identity` files | each file is read and tried, as today; none there is refused naming the directory |
| 6 | one line naming an existing file | an identity file | read, as today; its refusals name the file |
| 7 | anything else | nothing usable | refused; the value is named when it reads as a path, withheld otherwise (research R5) |

Rows 1 (its blank case), 2 and 4 are new. Rows 3, 5 and 6 are today's.
Row 7 is today's refusal without the value, except for a path.

**Reads as a path**: one line, holding no `age-secret-key-` in any
letter case, and holding a `/` or starting with `~` or `.`.

**Recognised mistakes** (row 4), each found on the trimmed value. Any
that apply are named together:

| Mistake | Found when | The refusal says |
| --- | --- | --- |
| quotes | the value, or what follows an assignment's `=`, starts with `"` or `'` | the value is in quotes; give it without them |
| an assignment | the value holds `CSIS_CONFIG_IDENTITY=`, or starts with the word `export` and a space | the value holds the assignment too; give only what follows `=` |
| letter case | the value holds `age-secret-key-1` in some case other than `AGE-SECRET-KEY-1` | the key must be in capitals, as `age-keygen` writes it |
| a kind not read | the value holds `age-secret-key-` but no `age-secret-key-1` in any case (a post-quantum `AGE-SECRET-KEY-PQ-1` key from `age-keygen -pq`; convergence, T030) | the key is of a kind the kit does not read; it reads X25519 keys |
| none of these | the prefix is there with other text around it | the value holds a key with other text; give the key alone |

A key whose prefix is in capitals but whose secret part is in lower or
mixed case starts with `AGE-SECRET-KEY-1`, so it is row 3: the library
refuses it with its own reason (`invalid Bech32 encoding`, research
R2), as today, and it is not named as a letter-case mistake. Nothing of
it is repeated.

## The identity refusal

What the system says when the value cannot be used.

| Part | Always | Never |
| --- | --- | --- |
| the variable | `CSIS_CONFIG_IDENTITY` is named | |
| what was wrong | not set; one of the recognised mistakes; no key line; a key line the library cannot read (with its reason); a directory with no identity files; nothing usable | |
| the forms | the four forms, in the same words wherever they are listed (research R8) | |
| the value | named only when it reads as a path or is an existing directory; otherwise its length in characters | any part of a value that is withheld; any run of 8 characters of a key's secret part (what follows `AGE-SECRET-KEY-1`) |
| the class | `MissingIdentityError` where it is one today, and for the new refusals of rows 1, 2 (no key line) and 4; `ValueError` (not `MissingIdentityError`) for a key line the library cannot read | a change of class for any refusal that exists today, except FR-005's one (content with a damaged key line, a `MissingIdentityError` today as a path, a `ValueError` now as a file's text) |

A load wraps the refusal with the file and the field
(`<source>: <path>: <refusal>`), and the command line prints it as the
environment's failure with its remedy. Neither adds the value.
