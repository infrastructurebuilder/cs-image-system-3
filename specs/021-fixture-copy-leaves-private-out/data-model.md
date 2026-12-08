# Data model: the fixture copy's leave-out list

There is no stored data. The one structure is the list of names the
test kit's copy leaves out, matched against every path part at any
depth (as `shutil.ignore_patterns` matches them today).

## The list

| Name or pattern | Source of the name | Why a test copy leaves it out | Today |
| --- | --- | --- | --- |
| `.git` | the engine's `LEFT_OUT_OF_THE_COPY` | a repository's own history, never configuration | left out |
| `generated` | the engine's `LEFT_OUT_OF_THE_COPY` | the emission; a test makes its own and compares it with a golden | left out |
| `.DS_Store` | the engine's `LEFT_OUT_OF_THE_COPY` | the desktop's residue | left out |
| `_private` | the engine's `LEFT_OUT_OF_THE_COPY` | a run's private output: the mirror, a verbose load's dump, a `state rm`'s backup (FR-001) | **copied** |
| `.tofu-plugin-cache` | the engine's `LEFT_OUT_OF_THE_COPY` (`PROVIDER_CACHE`) | OpenTofu's provider cache, when it was kept inside the tree (FR-002) | **copied** |
| `meta-state` | the test kit | records of live resources; a test copy starts with none and a test that wants one writes it | left out |
| `*.tfstate` | the test kit | the local state backend's state, written under the root (FR-002) | **copied** |
| `*.tfstate.*` | the test kit | the same state's backup and lock file (FR-002) | **copied** |

The first five come from the engine's constant unchanged (research R4,
D1), so the dry run's copy and the test copy agree on them by
construction. The test kit adds the last three because a dry run needs
them and a test copy must start without them.

## Rules

- A name is matched against each part of each path, not against the
  whole path: `_private` is left out at the top and in any
  subdirectory.
- Everything not matched is copied as it is today, and the copy's
  `cfg/_config.yml` and `cfg/runtime-builders.yml` are then rewritten
  as today (the `apply_*` flags and `ephemeral` turned off; FR-003).
- No committed fixture holds a matched name outside `generated/`,
  `meta-state/` and `.git` (research R3), so the copy of a clean
  checkout is the same, file for file, before and after the change.
