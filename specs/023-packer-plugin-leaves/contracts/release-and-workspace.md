# Contract: the workspace and the release without the plugin

What the operator who releases, and developers here, can rely on.

## The workspace

- `packages/` holds 14 packages (14 manifests); none is the Packer image builder.
- No tracked file outside `specs/` links into `packages/packer-plugin`
  or puts its `src` on a path (pytest's, pyright's, the editor's).
- `just init` syncs the plugin from TestPyPI into the environment, by
  the lock, inside the `packer` extra's range.
- Every recipe that bakes through Packer (`just test`'s golden,
  `just test-mods`, the docker legs of `just full-test`) uses that
  installed plugin.

## The isolated runs

- `test-core` installs `cs-image-system[packer]` from the workspace's
  wheels and the plugin from the index, and runs the core's suites; the
  plugin's own suite is not among them.
- A run whose requirement reaches a system distribution the workspace
  does not build installs with the one install form's index options,
  counts that distribution as declared and says it came from the index;
  a run that reaches none installs as before. A system distribution
  that nothing declared still fails the run.
- The verdict is unchanged: nothing collected, anything skipped, or
  anything failed fails the run.

## `scripts/with-released-families`

| Form | Names it covers |
| --- | --- |
| `COMMAND`, `--print` (the overlay) | the `gcloud`, `okta`, `aws` extras' requirements |
| `--pinned` | those and the `packer` extra's |
| `--check test\|pypi` | those and the `packer` extra's |
| `--newest test\|pypi` | those and the `packer` extra's |

Exits are unchanged (0 met, 1 not met, 2 not asked).

Every other reader of the released names outside the overlay reads the
probes' list (the `gcloud`, `okta`, `aws` and `packer` extras'):
`scripts/dev-pin-resolves`' `released_elsewhere()`, so the first leg of
`full-test` holds the plugin to its own line, not the system's version.

## The release

- It builds and publishes the workspace's packages and nothing else;
  the plugin is not among them.
- In its commit and tag, the `packer` extra and `all` name the plugin
  `==<newest 0.2.x on TestPyPI>`; the commit after the tag puts the
  range back, as for the families.
- `cs-image-system[all]==<v>` installs from TestPyPI with the plugin's
  pinned release, which is what `release-take` waits for.
- A tree between releases that pins the plugin exactly is refused by
  the release's probe (`--pinned`), naming it.
