# Contract: installing the system with the Packer image builder

What an operator, an adopting team and the reference configuration can
rely on once the change is released.

## Installs

| Install | Holds the Packer image builder? |
| --- | --- |
| `cs-image-system==<v>` | no |
| `cs-image-system[packer]==<v>` | yes, one release on the plugin's own line, inside the umbrella's range (exactly the one the release pinned) |
| `cs-image-system[docker]==<v>` | no (Clarification Q3) |
| `cs-image-system[docker,packer]==<v>` | yes: what the quickstart installs |
| `cs-image-system[all]==<v>` | yes |

Every install uses the one install form's index options
(`cs_image_system.extras.INSTALL_OPTIONS`); without TestPyPI the
plugin's line cannot be found.

## The extras a tree needs

`just extras` in a tree (the starters' recipe, and the reference
configuration's copy) prints the extras its `type:` words need,
comma-separated, in the order `aws,gcloud,docker,okta,packer`. Any of
`packer`, `packer-docker`, `packer-ebs`, `packer-gce` adds `packer`
(the recipe reads bare words, as it does for every extra; `validate`
reads a qualified word by its name). A starter tree that bakes
prints, for example, `docker,packer` or `aws,okta,packer`.

## `validate` without the extra

On a tree that names a Packer word under `image_builders`, with no
plugin registering it:

- the exit is non-zero;
- the error list holds one line, and it names
  `cs-image-system[packer]` in the exact install command, as it names a
  provider's extra today;
- no traceback.

The tree's `cfg/executables.yml` entry `packer` does not add an error:
the tool's version is read by the kit's generic checker.

## What does not change

- The words, their meaning and the older keys' one-line notes.
- Every emitted file (the golden).
- The plugin's import package and entry point.
