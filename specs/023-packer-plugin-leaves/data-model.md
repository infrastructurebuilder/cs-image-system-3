# Data model: the Packer image builder as an extra

Nothing here is stored at run time; these are the facts the change
moves, where each lives, and the rule that keeps each copy equal.

## The `packer` extra

| Field | Value | Where |
| --- | --- | --- |
| extra name | `packer` | `pyproject.toml`, `[project.optional-dependencies]` |
| requirement | `cs-image-system-packer-plugin>=0.2,<0.3` | the `packer` extra and `all` |
| at a release's tag | `cs-image-system-packer-plugin==<newest 0.2.x on TestPyPI>` | the same two places, put back after the tag (R4) |
| index | TestPyPI | `[tool.uv.sources]`, `{ index = "testpypi" }` |
| in a default install | no | removed from `[project] dependencies` |
| in this repository's environment | yes | `just init`'s sync leaves out only `gcloud`, `okta`, `aws`, `all` |
| namespaces it installs | `("packer",)` | `cs_image_system.extras.EXTRAS` |
| place in the order | last: `aws,gcloud,docker,okta,packer` | `EXTRAS`'s order (`EXTRA_ORDER`), plan D1 |

**Rule**: the requirement is a series range, never `==` the workspace's
version, so `bump-my-version` never moves it.

## The table's rows

`cs_image_system.extras.WORDS` gains, mapped to `packer`:

| classification | words |
| --- | --- |
| `image_builder` | `packer`, `packer-docker`, `packer-ebs`, `packer-gce` |
| `image_builder_model` | the same four |

The version checker `packer` is not a row (the table's rule).

**Copies, and what holds each equal**:

| Copy | Held by |
| --- | --- |
| the registry of the installed plugin | `tests/test_extras.py`, regenerating the table (packer is installed here, so not in `ELSEWHERE`) |
| the starters' `extras` recipe, `docs/examples/_skeleton/Justfile` | `test_the_starters_justfile_maps_the_same_words_to_the_same_extras` |
| the reference configuration's `extras` recipe | its drift check after the take (no test here; FR-010) |

## The names released elsewhere

`scripts/with-released-families` reads two lists of the root's extras:

| List | Extras | Overlay (`--with`, `--print`) | Probes (`--pinned`, `--check`, `--newest`) |
| --- | --- | --- | --- |
| `RELEASED_ELSEWHERE` | `gcloud`, `okta`, `aws` | yes: absent from the environment | yes |
| the new list (plan D2) | `packer` | no: synced into the environment | yes |

## A distribution an isolated run installs

| Kind | Installed from | Index options |
| --- | --- | --- |
| a workspace distribution | its built wheel, by file | none needed |
| a system distribution the workspace does not build (`cs-image-system-*`, the plugin) | the index | the one install form's (R5) |
| a third-party distribution | PyPI | none, unless an SDK pin or a system distribution the workspace does not build, from the index, is in the same install |

## R7's cases

Each of the eleven rows is in one of three states after the change
([research R7](research.md#r7-what-this-repositorys-suite-keeps-of-the-plugins-eleven-proofs)):

- **leaves**: rows 1, 4, 5, 6, 7, 8 and 9;
- **split**: rows 2, 3 and 11, the plugin's part leaving and the rest
  staying;
- **stays**: row 10, reading two constants from the installed plugin.

No case here imports `cs_image_system.packer_plugin` from a source path
in this repository; a case that stays reaches it as installed.
