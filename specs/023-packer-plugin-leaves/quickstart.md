# Quickstart: proving specification 023

Walk this in the branch's own checkout, the worktree of
`feature/023-packer-plugin-leaves`, never in the main checkout.

- Step 1 is walked at the start of the implementation, before any
  change, and again on the final code.
- Steps 2 to 5 are walked on the final code.
- Step 6 is walked after the reference configuration's change (plan D6)
  and the release (plan D5), from the main checkout.
- Only step 5's full test and step 6 need the operator's cloud sessions
  and the reference's identity, from the main checkout's `.envrc`.

Record each result in `tasks.md`'s records. What each step proves is in
[the install contract](contracts/install-and-extras.md),
[the release contract](contracts/release-and-workspace.md) and
[the data model](data-model.md); this page holds only the commands and
what they must show.

## 0. Set up

```sh
# 0 -- box 1 of 1 -- v1
W=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3/.claude/worktrees/023
cd "$W" && unset VIRTUAL_ENV
export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)"
git branch --show-current
```

Expected: `feature/023-packer-plugin-leaves`.

## 1. No copy of the plugin here (SC-001, FR-002, FR-007)

Counts the workspace's packages (by their manifests, so a folder left
holding only ignored caches is not counted), the tracked files under the
package's directory, and the lines outside `specs/` and the history that
still point into this repository's copy (a link to the plugin's own
repository, whose files live under `packages/packer-plugin/` there too,
is not counted).

```sh
# 1 -- box 1 of 1 -- v3
ls "$W"/packages/*/pyproject.toml | wc -l
git -C "$W" ls-files -- packages/packer-plugin | wc -l
git -C "$W" grep -n -E 'packages/packer-plugin|\.\./packer-plugin|packer-plugin/(src|tests|README)' -- ':!specs' ':!ATTIC' \
  | grep -v -F 'github.com/infrastructurebuilder/cs-image-system-packer-plugin/' | wc -l
```

Expected before the change: `15`, `13`, and a count above 0. Expected on
the final code: `14`, `0`, `0`.

## 2. The environment's plugin is the index's (FR-004)

```sh
# 2 -- box 1 of 1 -- v1
cd "$W" && uv run --no-sync python -c '
import importlib.metadata as m, json
d = m.distribution("cs-image-system-packer-plugin")
url = json.loads(d.read_text("direct_url.json") or "{}").get("url", "")
print(d.version, "from the index" if not url else url)'
```

Expected: a version `0.2.x` and `from the index`.

## 3. The table, the install line and the refusal (FR-001, FR-001a)

```sh
# 3 -- box 1 of 1 -- v1
cd "$W" && just test-one tests/test_extras.py -q
```

Expected: exit 0, every case passed, none skipped; among them the Packer
row of `test_validate_names_the_missing_extra_in_one_line`.

## 4. The release builds only what is its own (FR-005)

```sh
# 4 -- box 1 of 1 -- v1
cd "$W" && uv run --no-sync python -c '
import sys; from pathlib import Path; sys.path.insert(0, "scripts"); import release
print(sum("packer-plugin" in str(p) for p in release.published_members(Path("."))))'
uv run --no-sync python scripts/with-released-families --newest test | grep -c '^cs-image-system-packer-plugin==0\.2\.'
```

Expected: `0`, then `1`.

## 5. The acceptance tests (SC-002)

`just test` takes about 8 minutes (specification 018's runs: 372 to 469
seconds); `just full-test` took 27 to 31 minutes for specification 021,
and how long it takes on this change is not known. It needs the main
checkout's `.envrc`, sourced from the main checkout's directory (the
worktree has none), the noaa profile and the reference's path, as box 2
sets them.

```sh
# 5 -- box 1 of 2 -- v1
cd "$W" && just test
```

Expected: exit 0, 0 skipped, the type check 0 errors, every isolated
run passed with 0 skipped (`test-core` among them, installing
`cs-image-system[packer]`).

```sh
# 5 -- box 2 of 2 -- v2 -- about 30 minutes
( cd /Volumes/MiniSSD/git/Work/Lynker/cs-image-system-3 && set -a && source ./.envrc && set +a \
  && export AWS_PROFILE=noaa && cd "$W" \
  && export PATH="$(echo "$PATH" | tr ':' '\n' | grep -v -F '/cs-image-system-3/.venv' | paste -sd: -)" \
  && CSIS_CONFIG_ROOT=/Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig just full-test ); echo "full-test exit $?"
```

Expected: the last line `full-test exit 0`; every leg passed, the docker
bake legs among them.

## 6. The release, installed and taken (SC-003, SC-004, FR-009)

After the release's Publish run passed. `<v>` is the release's
version.

Walk box 1 once before the release and once after it.

```sh
# 6 -- box 1 of 3 -- v1
curl -s https://test.pypi.org/pypi/cs-image-system-packer-plugin/json | uv run --no-project python -c '
import json, sys
v = json.load(sys.stdin)["releases"]
print("0.1.x releases:", sum(x.startswith("0.1.") for x in v))'
```

Expected: the same count before and after the release (it adds no
`0.1.x` of the plugin).

```sh
# 6 -- box 2 of 3 -- v3 -- about 2 minutes
T=$(mktemp -d) && export UV_TOOL_DIR="$T/tools" UV_TOOL_BIN_DIR="$T/bin"
uv tool install --python 3.13 --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-first-match 'cs-image-system[docker]==<v>' >/dev/null 2>&1 && echo installed
ls "$T/tools/cs-image-system/lib/"python*/site-packages | grep -c '^cs_image_system_packer_plugin-'
"$T/bin/cs-image-system" init-config "$T/q" --from standard-docker >/dev/null
"$T/bin/cs-image-system" --root-dir "$T/q" validate; echo "validate exit $?"
uv tool install --force --python 3.13 --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-first-match 'cs-image-system[docker,packer]==<v>' >/dev/null 2>&1 && echo installed
ls "$T/tools/cs-image-system/lib/"python*/site-packages | grep '^cs_image_system_packer_plugin-'
```

Expected: `installed`; `0` (the `docker` extra brings no image builder,
Clarification Q3, and so neither does a bare install); `validate` of the
standard-docker starter refusing in one line that names the `packer`
extra (the only word of the tree that install lacks), then
`validate exit` and a non-zero number; `installed`; then one line
`cs_image_system_packer_plugin-0.2.<n>.dist-info`.

The reference configuration's take (`just release-take` runs it)
reports its drift check; its last line is the check.

```sh
# 6 -- box 3 of 3 -- v1
cd /Volumes/MiniSSD/git/Work/Lynker/cs-image-system-testconfig && just extras
```

Expected: a list that ends in `packer`, and the take's drift check
reported exit 0 (recorded from the take's own output).
