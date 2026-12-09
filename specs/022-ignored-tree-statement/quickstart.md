# Quickstart: proving specification 022

Walk this in the branch's own checkout, the worktree of
`feature/022-ignored-tree-statement`, never in the main checkout.

- Step 1 is walked at the start of the implementation, before any
  change.
- Step 3 is walked once the test exists and before the source comment
  changes; it is walked again on the final code.
- Steps 2, 4 and 5 are walked on the final code.
- Only step 5's full test needs the operator's cloud sessions and the
  reference's identity, from the main checkout's `.envrc`. The other
  steps need no cloud and no credential.

Record each result in `tasks.md`'s records. What each step proves is
in [the contract](contracts/commit-ignored-trees.md) and
[the data model](data-model.md); this page holds only the commands and
what they must show.

## 0. Set up

```sh
# 0 -- box 1 of 1 -- v1
W=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3/.claude/worktrees/022
cd "$W" && unset VIRTUAL_ENV
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)"
git branch --show-current
```

Expected: `feature/022-ignored-tree-statement`.

## 1. The false statements, counted (SC-001)

This search reads every tracked document, Python file, configuration
file, shell script, Terraform file and ignore file, and the Justfile,
except `ATTIC/`, `specs/` and the dated records of
`docs/INCIDENTS.md`. It undoes line wraps and comment prefixes first,
then prints each claim that this repository or a fixture ignores a
`generated/` tree, and the count.

```sh
# 1 -- box 1 of 1 -- v2
git -C "$W" ls-files -- '*.md' '*.py' '*.yml' '*.yaml' '*.toml' '*.sh' '*.tf' '*.hcl' '*.tftpl' '*.gitignore' Justfile \
  | grep -v -E '^(ATTIC|specs)/|^docs/INCIDENTS\.md$' \
  | (cd "$W" && uv run --no-project python -c '
import re, sys
claim = re.compile(r"[^.;|]*(ignores the fixture|this repo(sitory)? (git)?ignores|fixture.s `?generated/?`? (is|are) (git)?ignored)[^.;|]*", re.I)
n = 0
for path in sys.stdin.read().split():
    text = re.sub(r"\n\s*(#:?|\*|>|//)?\s*", " ", open(path, encoding="utf-8", errors="replace").read())
    for m in claim.finditer(text):
        n += 1
        print(f"{path}: {m.group(0).strip()[:200]}")
print("false claims:", n)')
```

Expected before the change: two lines, `docs/OPERATIONS.md` and
`packages/engine/src/cs_image_system/engine/meta_state.py`, then
`false claims: 2`. Expected on the final code: `false claims: 0`.

## 2. The skip, proven (FR-005, User Story 2)

The four cases' test names hold `ignored_tree`. The word `ignored`
alone would also select two of the module's existing tests.

```sh
# 2 -- box 1 of 1 -- v2
just test-one tests/test_committed_files.py -k ignored_tree -q; echo "exit $?"
```

Expected: `4 passed`, `exit 0`.

## 3. The test fails without the skip (SC-003)

This takes the skip out of a working copy of `meta_state.py`, runs the
four cases, and puts the file back from a copy kept aside. It removes
nothing.

```sh
# 3 -- box 1 of 1 -- v2
F="$W/packages/engine/src/cs_image_system/engine/meta_state.py"
K="$(mktemp -d)/meta_state.py.kept" && cp -p "$F" "$K"
uv run --no-project python -c '
import sys; p = sys.argv[1]; t = open(p).read()
assert t.count("        if ignored:\n") == 1
open(p, "w").write(t.replace("        if ignored:\n", "        if False:  # quickstart 022 step 3\n"))' "$F"
just test-one tests/test_committed_files.py -k ignored_tree -q; echo "without the skip: exit $?"
cp -p "$K" "$F" && cmp "$F" "$K" && echo "meta_state.py put back"
just test-one tests/test_committed_files.py -k ignored_tree -q; echo "with the skip: exit $?"
```

Expected:

- without the skip: `2 failed, 2 passed` and `exit 1`. Cases 1 and 2
  fail: git refuses to stage an ignored folder (research R4).
- then `meta_state.py put back`;
- then `4 passed` and `with the skip: exit 0`.

## 4. The statements, corrected (FR-001, FR-002, FR-003)

Run step 1's box again on the final code. Expected: `false claims: 0`.

Then read the guide's `--commit` section (`docs/OPERATIONS.md`, the
paragraph after the list of files never staged). It describes the
ignored-tree case with an ignore line as its example. It says the
starters commit both trees, that nothing is committed when both are
ignored, and that files ignored inside a tree that is not ignored are
never staged unless git already tracks them, with no warning.

## 5. The proof on a clean checkout (FR-004, SC-004)

The full test needs the reference's path, and the main checkout's
`.envrc` sourced from the main checkout's directory (the worktree has
none), with the noaa profile. Its `preflight` gate reads the
reference's runtime sessions, and the reference loads with the
operator's identity. About 36 minutes:

```sh
# 5 -- box 1 of 1 -- v1 -- about 36 minutes
just test; echo "test exit $?"
( cd /Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3 && set -a && source ./.envrc && set +a \
  && export AWS_PROFILE=noaa && cd "$W" \
  && export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)" \
  && CSIS_CONFIG_ROOT=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig just full-test ); echo "full-test exit $?"
git -C "$W" diff --stat develop -- '*golden*' | wc -l
git -C "$W" diff --name-only develop | grep -c -E '(^|/)(pyproject\.toml|uv\.lock|\.bumpversion[^/]*)$'
```

Expected:

- `test exit 0`;
- `full-test exit 0`, with 12 legs;
- `0`: no golden file changed;
- `0`: no version file changed.
