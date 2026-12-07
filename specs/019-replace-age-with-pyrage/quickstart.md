# Quickstart: proving specification 019

Walked on `feature/019-replace-age-with-pyrage` once the implementation is
done, from the repository's root, before the merge. Steps 1 to 6 need no
cloud and no credentials. They need the `age` tool on `PATH` (the
operator's machine and the runner image carry it), and the network for
the index (steps 4 and 5). Step 7 follows the release, on the operator's
word. Record each result in `tasks.md`'s records.

What each step proves is in [the contract](contracts/encryption.md) and
[the data model](data-model.md); this page holds only the commands and
what they must show.

## 1. The library arrives prebuilt, and `age` is gone (FR-001, FR-008, SC-005)

```sh
just init && echo "init: ok"
grep -n 'no-build-package' pyproject.toml
uv pip list 2>/dev/null | grep -i -E '^(age|pyrage|pyrage-stubs|cryptography) '
```

Expected:

- `init: ok`. With `no-build-package`, a platform with no wheel fails
  here rather than compiling (research R6). CI's `just init` shows the
  same for Ubuntu 24.04 and the AlmaLinux 10 runner image: read the
  branch's CI run, every job green.
- The guard's line.
- `pyrage` and `pyrage-stubs` listed, and no line for `age`.

## 2. Encrypting and decrypting raise no warning (FR-002, US1, SC-001)

```sh
export CSIS_CONFIG_IDENTITY="${PWD}/tests/fixtures/config/.age-identity"
err=$(mktemp)
m=$(PYTHONWARNINGS=error uv run --no-sync cs-image-system --root-dir tests/fixtures/config encrypt 'quickstart 019' 2>"${err}"); echo "encrypt exit $?"
grep -c -i 'warning' "${err}"
PYTHONWARNINGS=error uv run --no-sync cs-image-system decrypt "${m}" 2>"${err}"; echo " | decrypt exit $?"
grep -c -i 'warning' "${err}"
```

Expected: `encrypt exit 0`, `0`, `quickstart 019 | decrypt exit 0`, `0`.
The marker `${m}` is used in steps 3 and 4.

## 3. The `age` tool opens a value written now (FR-005, SC-003)

```sh
echo "${m}" | sed -E 's/^ENC\[age:(.*)\]$/\1/' | base64 -d | age -d -i tests/fixtures/config/.age-identity; echo
```

Expected: `quickstart 019`.

## 4. The release before this one opens it too (FR-005, US2 scenario 3)

`prev` is the newest release published when the walk starts; step 5
uses it too.

```sh
prev=$(curl -s https://test.pypi.org/pypi/cs-image-system/json | jq -r '.releases | keys[]' | sort -V | tail -1); echo "prev: ${prev}"
uvx --python 3.13 --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match \
  --from "cs-image-system==${prev}" cs-image-system decrypt "${m}"; echo
```

Expected: `quickstart 019`. Its stderr carries the old library's two DSA
warnings and one `Ignoring unknown recipient type '…-grease'` line
(research R3). They come from the release before this one, and they are
expected.

## 5. Two recipients, and the key maker (FR-012, US2 scenarios 3 and 6, SC-008)

```sh
d=$(mktemp -d)
bin/gen_age.sh one --dir "${d}/k"; bin/gen_age.sh two --dir "${d}/k"; bin/gen_age.sh one --dir "${d}/k"; echo "again: exit $?"
stat -f '%Lp %N' "${d}/k" "${d}"/k/*
wc -l < "${d}/k/recipients.txt"
m2=$(uv run --no-sync python -c 'import sys; from cs_image_system.base.encryption import encrypt_value; print(encrypt_value("two of two", sys.argv[1:]))' "$(cat "${d}/k/one.age-recipient")" "$(cat "${d}/k/two.age-recipient")")
CSIS_CONFIG_IDENTITY="${d}/k/one.age-identity" uv run --no-sync cs-image-system decrypt "${m2}"; echo
for who in one two; do
  echo "${m2}" | sed -E 's/^ENC\[age:(.*)\]$/\1/' | base64 -d | age -d -i "${d}/k/${who}.age-identity"; echo " | age, ${who}"
  CSIS_CONFIG_IDENTITY="${d}/k/${who}.age-identity" uvx --python 3.13 --index-url https://test.pypi.org/simple/ \
    --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match \
    --from "cs-image-system==${prev}" cs-image-system decrypt "${m2}" 2>/dev/null; echo " | ${prev}, ${who}"
done
ls bin/
```

Expected:

- Two `age1…` lines, one per new holder.
- `again: exit 1`: an identity is never overwritten without `--force`.
- The modes: `700` for the directory; `600` for each `*.age-identity`;
  `644` for each `*.age-recipient`. Then `2`: `recipients.txt` gained
  one line per holder, and none from the refused third run.
- `two of two` five times: the system with the first identity, then
  the `age` tool and the release before this one, each with either
  identity (SC-003).
- `bin/` holds `gen_age.sh` alone.

## 6. The committed markers, the goldens and the acceptance tests (FR-004, FR-006, FR-007, SC-002, SC-004, SC-005)

```sh
just test-one tests/test_encrypted_values.py tests/test_gen_age.py tests/test_docs_examples.py tests/test_golden.py -q
log=$(mktemp); just test 2>&1 | tee "${log}" | tail -3
grep -c 'CryptographyDeprecationWarning' "${log}"
git diff --stat develop -- tests/fixtures/golden | tail -1
```

Expected:

- The four files pass: the committed markers open (research R4), the
  refusals hold, and the goldens are byte for byte.
- `just test` passes: lint clean, 0 type errors, every isolated run
  passed.
- `0` lines naming the warning, against 2 on 2026-12-07 (the 24
  warnings' summary).
- No golden file in the diff.

## 7. After the release, on the operator's word (FR-010, FR-011, SC-006, SC-007)

- The release (plan D7), and the reference's take of it with
  `config-drift` exit 0: the release walk in
  [OPERATIONS.md](../../docs/OPERATIONS.md#releasing-until-10). Every
  marker of the reference opens under the new release, or the take's
  load fails.
- The families, each in a throwaway clone so that nothing of theirs
  changes here. The AWS family and the Okta plugin already carry the
  one change FR-010 allows, `reuse[charset-normalizer]` in their `dev`
  group (T031), merged to their `develop` before this step:

  Each clone upgrades every `cs-image-system-*` package its lock
  holds, not the kit alone: the system's packages pin the kit exactly,
  so the kit 0.2.9 arrives only with the system release that pins it.

  ```sh
  t=$(mktemp -d)
  for r in cs-image-system-aws cs-image-system-google-cloud cs-image-system-okta; do
    git clone -q "../${r}" "${t}/${r}" && (cd "${t}/${r}" && unset VIRTUAL_ENV \
      && uv lock -q $(sed -n -E 's/^name = "(cs-image-system-[^"]*)"$/--upgrade-package \1/p' uv.lock) \
      && just init >/dev/null && just test >"${t}/${r}.log" 2>&1; echo "${r}: exit $?"; \
      l=$(uv pip list 2>/dev/null); echo "${l}" | grep -i -E '^(age|pyrage|cs-image-system-base|cs-image-system) '; \
      if echo "${l}" | grep -q -E '^cs-image-system-base +0\.2\.9$' && echo "${l}" | grep -q '^pyrage ' \
        && ! echo "${l}" | grep -q '^age '; then echo "${r}: the kit 0.2.9 and pyrage, no age"; \
      else echo "${r}: FAILED, not the kit 0.2.9 with pyrage and without age"; fi)
  done
  ```

  Expected: each `exit 0`, then `cs-image-system-base 0.2.9` and
  `pyrage` listed with no `age`, the system release that pins the kit,
  and `<family>: the kit 0.2.9 and pyrage, no age`. The clones are
  thrown away; the families' own repositories are untouched.
