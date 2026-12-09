# Quickstart: proving specification 020

Walked on `feature/020-identity-refusal-without-secret` once the
implementation is done, from the repository's root, before the merge.
Steps 1 to 6 need no cloud and no credentials. Step 7 follows the
release, on the operator's word. Record each result in `tasks.md`'s
records.

Every step uses the frozen fixture's TEST identity,
`tests/fixtures/config/.age-identity`, which is public on purpose. No
real key is typed anywhere. What each step proves is in
[the contract](contracts/identity-reader.md) and
[the data model](data-model.md); this page holds only the commands and
what they must show.

## 0. Set up

```sh
cd /Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3
K="$(grep '^AGE-SECRET-KEY-1' tests/fixtures/config/.age-identity)"
leaks() { uv run --no-project python -c 'import sys; b = sys.argv[1][16:].lower(); t = open(sys.argv[2]).read().lower(); print(sum(b[i:i+8] in t for i in range(len(b) - 7)))' "$K" "$1"; }
out="$(mktemp)"
m="$(uv run --no-sync cs-image-system --root-dir tests/fixtures/config encrypt 'quickstart 020')"
echo "marker: ${m:0:16}…"
```

`leaks <file>` prints how many runs of 8 characters of the key's secret
part (what follows `AGE-SECRET-KEY-1`) the file holds, in any letter
case (SC-001). Expected: `marker: ENC[age:YWdlLWVu…`.

## 1. The recognised mistakes, through `decrypt` (FR-001, FR-002, US1 scenarios 1-3, SC-001, SC-002)

```sh
for v in "\"$K\"" "'$K'" "export CSIS_CONFIG_IDENTITY=$K" "CSIS_CONFIG_IDENTITY=\"$K\"" \
         "$(printf '%s' "$K" | tr 'A-Z' 'a-z')" "mine: $K"; do
  CSIS_CONFIG_IDENTITY="$v" uv run --no-sync cs-image-system decrypt "$m" >"$out" 2>&1
  echo "exit $? leaks $(leaks "$out")"; cat "$out"
done
```

Expected: six times `exit 1 leaks 0`. Read each message: it names
`CSIS_CONFIG_IDENTITY` and the four forms, and says which mistake it
found: quotes (the first two), the assignment (the next two, the
second of them with quotes as well), the letter case (the fifth),
other text around the key (the last).

## 2. A load, and a load under `--verbose` (FR-001, FR-005, US1 scenario 4, SC-001, SC-004)

A load under `--verbose` writes the rendered document under its root's
`_private/`, so these run on a copy: written into the frozen fixture, it
would be carried into every copy the suite makes, and fail
`test_a_verbose_load_dumps_the_rendered_document_under_the_roots_private_directory`.

```sh
root="$(mktemp -d)/config"; cp -R tests/fixtures/config "$root"
export CSIS_CONFIG_IDENTITY="\"$K\""
uv run --no-sync cs-image-system --root-dir "$root" validate >"$out" 2>&1; echo "exit $? leaks $(leaks "$out")"
uv run --no-sync cs-image-system --root-dir "$root" --verbose validate >"$out" 2>&1; echo "exit $? leaks $(leaks "$out")"
unset CSIS_CONFIG_IDENTITY
```

Expected: `exit 2 leaks 0`, then `exit 1 leaks 0` (the traceback's run,
as today). Before the change the same commands showed `leaks` above 0
(research R1).

## 3. A generated root's plan (FR-001, US1 scenario 4)

```sh
printf '{"s": "%s"}' "$m" | CSIS_CONFIG_IDENTITY="export CSIS_CONFIG_IDENTITY=$K" \
  uv run --no-sync cs-image-system decrypt --json >"$out" 2>&1; echo "exit $? leaks $(leaks "$out")"
```

Expected: `exit 1 leaks 0`.

## 4. An identity file's content as the value (FR-004, US2, SC-007)

```sh
CSIS_CONFIG_IDENTITY="$(cat tests/fixtures/config/.age-identity)" uv run --no-sync cs-image-system decrypt "$m"; echo " | exit $?"
CSIS_CONFIG_IDENTITY="$(sed 's/$/\r/' tests/fixtures/config/.age-identity)" uv run --no-sync cs-image-system decrypt "$m"; echo " | exit $?"
CSIS_CONFIG_IDENTITY="$(cat tests/fixtures/config/.age-identity)" uv run --no-sync cs-image-system --root-dir tests/fixtures/config validate >/dev/null 2>&1; echo "validate exit $?"
CSIS_CONFIG_IDENTITY="$(tr 'A-Z' 'a-z' < tests/fixtures/config/.age-identity)" uv run --no-sync cs-image-system decrypt "$m" >"$out" 2>&1
echo "exit $? leaks $(leaks "$out")"
```

Expected: `quickstart 020 | exit 0` twice (the second with Windows line
endings), `validate exit 0`, then `exit 1 leaks 0` (content whose key
line is in lower case has no `AGE-SECRET-KEY-1` line).

## 5. A path is named; a blank value is not set (FR-003, FR-007, SC-003)

```sh
CSIS_CONFIG_IDENTITY="$HOME/.config/cs-image-system/age/nobody.age-identity" uv run --no-sync cs-image-system decrypt "$m"; echo " | exit $?"
(cd tests/fixtures/config && CSIS_CONFIG_IDENTITY=' ' uv run --no-sync cs-image-system decrypt "$m"; echo " | exit $?")
```

Expected: the first refusal names
`…/.config/cs-image-system/age/nobody.age-identity`, exit 1. The second
is the not-set refusal, exit 1. Before the change it printed
`quickstart 020` (research R7).

## 6. The acceptance tests and the goldens (FR-008, FR-009, SC-005)

`just test` takes about 10 minutes.

```sh
just test
just full-test
git diff --stat develop -- tests/fixtures packages/system/tests/golden
```

Expected: both pass; the diff is empty.

## 7. After the release, on the operator's word (FR-011, SC-006)

- The reference configuration takes the release (`just take <version>`
  there) and `config-drift` exits 0.
- The AWS family, the Google Cloud family and the Okta plugin each pass
  their own `just test` on the kit 0.2.10, with no change of theirs.
