# Quickstart: proving the renames

Each step is a command whose output is checked; the last line of each
box is the check. Run from this repository's root unless the box says
otherwise.

## 1. The Google Cloud family, renamed, passes unchanged (US1, US2, SC-002)

```sh
# 1 -- box 1 of 6 -- v1 -- about 5 minutes
cd ../cs-image-system-google-cloud
git grep -n -e tf-gcp-plugin -e tf_gcp_plugin -e gcs-state-plugin -e gcs_state_plugin -e 'tf-gcp/' -e 'gcs-state/' -- . ':!uv.lock'   # only dated notes
just test
```

Expected: the search prints only dated notes of the rename; `just test`
passes, its golden unchanged, the qualified-words test writing
`gcloud-tofu/…` and `gcloud-state/…`.

## 2. This repository, renamed, passes unchanged (US1, SC-002)

```sh
# 2 -- box 2 of 6 -- v2 -- about 10 minutes
git grep -n -e tf-ebs-instance -e tf_ebs_instance_plugin -e tf-s3-state -e tf_s3_state_plugin -e tf-gcp-plugin -e 'tf-gcp/' -e tf_gcp_plugin -e gcs-state-plugin -e 'gcs-state/' -e gcs_state_plugin -- . ':!ATTIC' ':!uv.lock' ':!specs' ':!docs/INCIDENTS.md'   # only dated notes
just test
```

Expected: only dated notes of the rename; `just test` passes, no golden
moved, none skipped. (v2, 2026-12-04: the search names the import
packages, not their kept module files such as `tf_s3_state_models.py`,
and the state packages, not the `gcs` backend's heading anchor.)

## 3. An old prefix is refused, naming the new word (US2, FR-005, SC-003)

```sh
# 3 -- box 3 of 6 -- v1
just test-one tests/test_unknown_prefix.py -q
```

Expected: passes; it writes each old prefix and a mistyped one, and
checks the refusal names the qualified form installed.

## 4. An old package beside its new one is refused at use and warned of (FR-010, FR-011)

```sh
# 4 -- box 4 of 6 -- v1
just test-one tests/test_shared_bare_words.py -q
```

Expected: passes; with two stand-in plugins sharing bare words, the
word is refused naming both forms, and the preflight lines name both
distributions; with the workspace alone, no such line.

## 5. The contract's two statements (FR-009, SC-005)

```sh
# 5 -- box 5 of 6 -- v1
grep -n "is refused:" packages/contract/README.md          # nothing
grep -n "^version" packages/contract/pyproject.toml         # 0.5.5
```

Expected: the first prints nothing; the second prints `version = "0.5.5"`.

## 6. The release and the reference's take (US1, US3, SC-001)

After the Google Cloud family's 0.2.3 and the system's release carrying
the new names (the release walk: `just release-take patch`, then
`GH_PAGER=cat just release-watch <version>`), in the reference
configuration:

```sh
# 6 -- box 6 of 6 -- v1 -- about 3 minutes
cd ../cs-image-system-testconfig
CSIS="$HOME/.local/bin/cs-image-system"
"$CSIS" config-drift
```

Expected: the drift check is current, and the take installed the new
names (its install line lists them) with no old name.
