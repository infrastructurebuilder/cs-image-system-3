# Quickstart: proving specification 021

Walked in the branch's own checkout, the worktree of
`feature/021-fixture-copy-leaves-private-out`, never in the main
checkout: step 1 writes a file into the frozen fixture on purpose, as
the stray of 2026-12-08 was written. Step 1 is walked at the start of
the implementation, before the fix; steps 2 to 5 on the final code.
Only step 4's full test needs the operator's cloud sessions and the
reference's identity, from the main checkout's `.envrc`; the other
steps need no cloud and no credential. Record each result in
`tasks.md`'s records.

What each step proves is in [the contract](contracts/fixture-copy.md)
and [the data model](data-model.md); this page holds only the commands
and what they must show.

## 0. Set up

```sh
# 0 -- box 1 of 1 -- v1
W=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3/.claude/worktrees/021
cd "$W" && unset VIRTUAL_ENV
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)"
git branch --show-current
```

Expected: `feature/021-fixture-copy-leaves-private-out`.

## 1. The failure of 2026-12-08, before the fix (SC-001's baseline)

A verbose load's dump is left in the frozen fixture's `_private/`, as
the main checkout held it on 2026-12-08; the test that failed then is
run alone.

```sh
# 1 -- box 1 of 1 -- v1
mkdir "$W/tests/fixtures/config/_private"
cp "$W/tests/fixtures/config/cfg/_config.yml" "$W/tests/fixtures/config/_private/YAML_DUMP.yaml"
git -C "$W" status --short tests/fixtures | wc -l
just test-one tests/test_config_loading.py -k verbose_load -q; echo "exit $?"
```

Expected: `0` (git shows nothing), then the test fails, `exit 1`.
Leave the file where it is for step 2.

## 2. The same, after the fix (FR-001, US1 scenario 2, SC-001)

```sh
# 2 -- box 1 of 2 -- v1
just test-one tests/test_config_loading.py -k verbose_load -q; echo "exit $?"
```

Expected: the test passes, `exit 0`.

Then the whole suite with the stray in place, about 10 minutes:

```sh
# 2 -- box 2 of 2 -- v1 -- about 10 minutes
just test; echo "exit $?"
```

Expected: `exit 0` (SC-001: 0 tests fail because of the stray).

## 3. Remove the stray (by name, no recursive removal)

```sh
# 3 -- box 1 of 1 -- v1
rm "$W/tests/fixtures/config/_private/YAML_DUMP.yaml" && rmdir "$W/tests/fixtures/config/_private"
ls -d "$W/tests/fixtures/config/_private" 2>/dev/null | wc -l
```

Expected: `0`.

## 4. The proof on a clean checkout (FR-003, FR-004, SC-002, SC-003)

The new test (`packages/system/tests/test_fixture_copy.py`) runs in
`just test`. `just full-test` from a worktree needs the reference's
path, and the main checkout's `.envrc` sourced from the main
checkout's directory (the worktree has none) with the noaa profile:
its `preflight` gate reads the reference's runtime sessions, and the
reference loads with the operator's identity. About 27 minutes:

```sh
# 4 -- box 1 of 1 -- v2 -- about 36 minutes
just test; echo "test exit $?"
( cd /Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3 && set -a && source ./.envrc && set +a \
  && export AWS_PROFILE=noaa && cd "$W" \
  && export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)" \
  && CSIS_CONFIG_ROOT=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig just full-test ); echo "full-test exit $?"
git -C "$W" diff --stat develop -- '*golden*' | tail -1 | wc -l
```

Expected: `test exit 0`, `full-test exit 0` (12 legs), and `0` (no
golden file changed).

## 5. The families' fixtures (SC-004, US2)

```sh
# 5 -- box 1 of 1 -- v2
for r in cs-image-system-3 cs-image-system-aws cs-image-system-google-cloud cs-image-system-okta; do
  printf '%s ' "$r"
  git -C "/Volumes/MiniSSD/git/Work/Lynker/$r" ls-files \
    | grep -v -E '(^|/)(generated|meta-state)/' \
    | grep -c -E '(^|/)(_private|\.tofu-plugin-cache)(/|$)|(^|/)[^/]*\.tfstate(\.[^/]*)?(/|$)'
done
```

Expected: four lines, each ending in `0`: no committed fixture holds a
name the copy now leaves out, so every copy the families' tests make
is the same as before, and they need no change.
