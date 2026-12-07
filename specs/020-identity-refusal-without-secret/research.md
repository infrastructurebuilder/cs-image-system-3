# Research: A refused identity never repeats the key it was given

Measured on `develop` at `556600d9`, 2026-12-07. Every key used here
was made for the probe (`pyrage`'s `Identity.generate()` or
`age-keygen`) and discarded, except where the frozen fixture's
committed TEST identity is named; that one is public on purpose.

## R1. Where the value is read, and where it is repeated

**Decision**: change the kit's one reader,
`packages/base/src/cs_image_system/base/encryption.py`
(`_identities_for` and `identities_from_env`), and nothing that calls
it.

**Rationale**: every command reaches the identity through
`identities_from_env`, and every refusal's text starts there:

- `decrypt` (one marker, `--json` for a generated root's plan, `--file`)
  catches `ValueError` and prints `decrypt: <message>` on stderr, exit 1
  (`packages/system/src/cs_image_system/system/cli.py:506`);
- a load walks the tree (`decrypt_tree`), and wraps the refusal with
  the file and the field: `<source>: <path>: <message>`
  (`encryption.py:601-604`). The command line prints it as the
  environment's failure, `the configuration cannot load: <message>`,
  exit 2 (`packages/engine/src/cs_image_system/engine/commands/load_failures.py:140`);
  under `--verbose` it re-raises and prints the traceback, exit 1;
- `reencrypt`, `mask` and `materialize` load, or call the reader, and
  print the same message.

The value is repeated in one place: the last refusal of
`_identities_for` (`encryption.py:146`), `{IDENTITY_ENV}={value!r}`.
The directory refusal (`encryption.py:142`) names a value that is an
existing directory, which cannot be a key. A file's refusals name the
file's path.

Measured through the command line with the fixture's TEST key in
quotes: a load printed the key once (exit 2); the same load under
`--verbose` printed it three times in 914 lines (exit 1), every time
inside an exception's message, never as a local variable.

**Alternatives considered**: filtering what the command line prints.
It would have to know every route out (stderr, the traceback, a
generated root's plan, a plugin that catches and re-raises), and a new
route would leak again.

## R2. What the library says about a key it cannot read

**Decision**: keep the library's reason in the refusal (`from exc`, as
today), and prove that it holds no part of the key (FR-006).

**Rationale**: `pyrage.x25519.Identity.from_str` with a damaged key, a
key followed by a comment, a truncated key, a mixed-case key, a key's
secret part alone and a quoted key: each raises `pyrage.IdentityError` with
the text `invalid Bech32 encoding`. None of the six carries any part of
the key. A test pins this, so a later version of the library that
started repeating its input would fail `just test`.

**Alternatives considered**: dropping the library's reason. It is the
only hint of what is wrong with a key line, and it holds nothing
secret.

## R3. A key in lower case

**Decision**: refuse it, naming the mistake (the spec's FR-002), as
today, before the library sees it.

**Rationale**: the library accepts an all-lower-case key (Bech32 allows
one case or the other), but the `age` tool (v1.3.2) refuses the same
key in an identity file: `unknown identity type`. The kit's identities
stay ones the `age` tool also reads (specification 019's FR-005 relies
on that tool as the independent check). Today the kit refuses it only
because it looks for the upper-case prefix, and repeats it.

**Alternatives considered**: accepting it because the library does.
That would be a new form, which the spec does not ask for, and one the
`age` tool refuses.

## R4. Tracebacks and local variables

**Decision**: set `pretty_exceptions_show_locals=False` on the command
line's `typer.Typer` app (`cli.py:141`) explicitly (D2).

**Rationale**: the command line is a `typer` app with typer's rich
tracebacks on. The locked `typer` 0.29.3 defaults to showing no local
variables, and the probe's 914-line traceback showed none. The
packages declare `typer>=0.26`, and an install may resolve any version
in that range; the default of the oldest one admitted was not checked.
Saying `False` makes the result independent of the default. The
logging handler (`RichHandler(rich_tracebacks=True)`, `cli.py:133`)
keeps `rich`'s own default, which shows no local variables. The module
entry point (`python -m cs_image_system.system`) prints `Error: <e>`,
the same message.

**Alternatives considered**: relying on the default (cheaper by one
argument, and unproven for the floor); raising the floor to a version
checked to default to `False` (a dependency change for a one-word
setting).

## R5. Which values may be named

**Decision** (D1): a refused value is named only when it reads as a
path: one line, holding no `age-secret-key-` in any letter case, and
holding a `/` or starting with `~` or `.`. Any other refused value is
withheld; the refusal gives its length instead.

**Rationale**:

- A key's secret part (what follows `AGE-SECRET-KEY-1`) uses only the
  32 Bech32 characters and is 58 characters long (74 with the prefix).
  It holds no `/`, no `~` and no `.`, so a value that does cannot be a
  key's secret part. A key with its prefix is
  caught by the prefix in any case.
- The documents give paths with a `/` or a `~`
  (`~/.config/cs-image-system/age/<you>.age-identity`), and the daily
  driver gives `.age-identity`, relative and starting with `.`
  (`docs/DAILY_DRIVER.md:724`). Each is still named when it names
  nothing.
- A bare relative name with no `/` (`key.txt`) is withheld. An operator
  who mistyped it sees its length, and can print the variable in their
  own terminal.

**Alternatives considered**: naming every single-line value without
the prefix (today's behaviour for those). It would repeat a key's
secret part pasted without its prefix. Naming a value unless it holds a long run of
Bech32 characters: the alphabet covers most lower-case letters, so the
rule would withhold ordinary paths unpredictably.

## R6. An identity file's content as the value

**Decision**: a value of more than one line (after trimming) is read
with the same function that reads an identity file
(`_parse_identity_text`), its source given as the variable's name, not
its value (FR-004).

**Rationale**:

- It is the operator's answer ("Q1:A").
- The function already finds the first `AGE-SECRET-KEY-1` line and
  ignores every other line. It is what reads an identity file today,
  and what reads a value that starts with the key and has more lines
  (`encryption.py:136-137`), so the fourth form is the third form
  without its order rule.
- Its refusals name the source only: `no AGE-SECRET-KEY-1 line`, or the
  key line is not a usable identity, with the library's reason (R2).
  A content whose key line is in lower case, in quotes or after
  `export` has no `AGE-SECRET-KEY-1` line, and is refused that way,
  repeating nothing.
- `str.splitlines` splits on `\r\n` as on `\n`, so content with Windows
  line endings is read the same.
- No path holds a line break, so no value that names a file today is
  read differently.

**Alternatives considered**: accepting only blank and `#` lines around
the key (stricter than a file is read; the spec says "exactly as the
same text is read from a file").

## R7. A blank value

**Decision**: `identities_from_env` refuses a value that is empty after
trimming with the refusal it gives today when the variable is not set
(FR-007).

**Rationale**: today `" "` and `"\n\n"` are trimmed to `""`, and
`Path("")` is the current directory. Measured: in an empty directory
the refusal reads `CSIS_CONFIG_IDENTITY=: no *.age-identity files in
that directory`. In `tests/fixtures/config`, `CSIS_CONFIG_IDENTITY=' '`
made `decrypt` open a value with the fixture's `.age-identity` (the
glob `*.age-identity` matches the hidden file), exit 0. Nobody sets a
blank identity on purpose, and a value that opens secrets because of
the directory the command runs in is a surprise.

**Alternatives considered**: a separate "is blank" refusal (a third
wording for one case; the not-set refusal already says what to do).

## R8. The forms, stated once in the code

**Decision**: one module constant holds the words for the four forms,
and every refusal that lists them uses it (the not-set refusal, the
new ones).

**Rationale**: the not-set refusal lists three forms today
(`encryption.py:155`), and the new refusals list them too (FR-002).
One constant keeps them alike (Principle VIII applies to documents,
and is followed in the code for the same reason).

## R9. Versions, the families, the release

**Decision**: the kit moves 0.2.9 -> 0.2.10 (`just sdk-bump kit last`).
The contract does not move. The families change nothing.

**Rationale**:

- The kit's surface baseline (`packages/base/surface-baseline.txt`)
  holds no name of the encryption module. `MissingIdentityError` keeps
  its class.
- The AWS family's only use is a test that builds a
  `MissingIdentityError` with its own words and classifies it
  (`cs-image-system-aws/tests/pipeline/test_load_failures_aws.py:66-76`).
  The Google Cloud family and the Okta plugin name none of it.
- The starters' CI writes its secret to a file and names the path
  (`docs/examples/standard-aws-posix/.github/workflows/ci.yml:167-170`).
  It keeps working, and a refusal there names only the path. It is not
  changed to the fourth form: the file form works with every release.

## R10. The test count and lines today

Measured at `556600d9`: source lines (`packages/*/src`, `src`, tracked
`.py`) 49,516; test lines (`tests`, `packages/*/tests`) 52,675;
`just test`'s count 2,776 (specification 019's T018; the test lines
have not changed since). T002 measures them again at the start commit.
