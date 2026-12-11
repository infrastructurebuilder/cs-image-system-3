# cs-image-system

[![CI](https://github.com/infrastructurebuilder/cs-image-system-3/actions/workflows/ci.yml/badge.svg?branch=develop)](https://github.com/infrastructurebuilder/cs-image-system-3/actions/workflows/ci.yml)

A plugin-based, configuration-driven system that turns one YAML tree into
infrastructure-as-code for identities, storages, base images and instance
images, and applies it through gates, on AWS, on GCE and on a docker host.
AWS and GCE are each reached through a family of plugins released from
its own repository: the AWS family from
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws),
installed with the `[aws]` extra, and the Google Cloud family from
[cs-image-system-gcp-plugin](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin),
installed for now by its packages' own names ("Layout", below, says
why). The docker host's plugins are in this repository.
Its purpose is scientific compute: machine images that are correct for a
given HPC model, formally released, whose users log in through Okta
Privileged Access.

## Where to start

- [docs/DESCRIPTION.md](docs/DESCRIPTION.md) — what the system is and how it works, in one read.
- [docs/QUICKSTART.md](docs/QUICKSTART.md) — a first dry run on your own machine, in about fifteen minutes: no cloud account, no login, nothing to fill in.
- [docs/DAILY_DRIVER.md](docs/DAILY_DRIVER.md) — how a person actually uses the system: what must exist first, the first run, making and changing things, what proves what, and what a failure means.
- [GOALS.md](GOALS.md) — what it is for and the properties it keeps.
- [docs/OPERATIONS.md](docs/OPERATIONS.md) — the operating manual: runs, the developer workflow, CI, the operator's cycles, the rules.
- [docs/CONFIGURATION.md](docs/CONFIGURATION.md) — the configuration reference: every file, every type, every field, one example each.
- [docs/DESIGN.md](docs/DESIGN.md) — the design and its rationale.
- [docs/GLOSSARY.md](docs/GLOSSARY.md) — the house words (the bar, the walk, the take, the record, the gate, …), one paragraph each, every term linked to the page that owns it.
- [docs/PLUGINS.md](docs/PLUGINS.md) — the packages, each with its own README ending in the same four sections: prerequisites, configuration, what it tests, when it fails.
- [GOLDEN.md](GOLDEN.md) — the pinned emission every change is judged against.
- [docs/PARITY.md](docs/PARITY.md) — how the system and its documentation can diverge, and how to check.
- [REMINDERS.md](REMINDERS.md) — what the operator checks at intervals: the monthly general items and the GCP account's cost housekeeping.
- [specs/](specs/README.md) — the work in flight: one specification per change, each for a named user, under the [constitution](.specify/memory/constitution.md).
- [ATTIC/](ATTIC/README.md) — retired: the former work list, the frozen history and past reviews. Nothing there describes the present, and nothing current takes a fact from it.

## The Justfile contract

The `Justfile` is the single entry point for the build lifecycle. Five
names are reserved, in lifecycle order:

| Target      | Does                                                                                   |
|-------------|----------------------------------------------------------------------------------------|
| `init`      | Toolchain and every workspace package (`uv sync`), the pre-commit hook; idempotent     |
| `build`     | Every workspace member as sdist + wheel under `dist/`; no tests                        |
| `test`      | The acceptance tests, all blocking: ruff, pyright, the unit tests (the golden included), then the core, the kit, the terraform libraries and the docker family each alone |
| `full-test` | `test`, then the slow legs (`just full-test-legs list` prints them): the quickstart page's run, the docker-backed tests and the modification tests, and a headless dry `run --all` with `state query --strict` over a copy of the reference configuration; a missing prerequisite fails the legs that need it unless excluded by name (`without=<leg or prerequisite>`, and the last line then says `passed WITH EXCLUSIONS`); no leg is skipped |
| `release`   | `just release <part\|version> [--full]`: probe TestPyPI and the container daemon, say when a full proof is probably needed, then the lighter check (`test` and the [quickstart page](docs/QUICKSTART.md)'s own commands, `test-quickstart`) or, with `--full`, `full-test` with nothing excluded, bump every version line and pin, lock, commit, tag `v<version>` (its message names the gate) and push; the tag's push publishes to TestPyPI, the one index until 1.0; a push after the tag that fails is finished by `just release-finish <version>` ([docs/OPERATIONS.md](docs/OPERATIONS.md#releasing-until-10)) |

`just` alone lists every recipe, the contract first. Nothing is
uploaded from your local machine: a pushed `v*` tag runs the publish
workflow, which uploads every public project to TestPyPI by trusted
publishing, with no token ("Releasing until 1.0" in
[docs/OPERATIONS.md](docs/OPERATIONS.md#releasing-until-10) says why
TestPyPI alone, and how to install a release). `just cli …` runs
the CLI against the reference configuration for the system's own live
proofs; `just fixture-live` is the live proof over the frozen fixture (an
online validation, a dry run of every lifecycle and its modification
tests under docker; the fixture declares docker alone, so it reaches no
cloud account); `just public-safe` is the gate that keeps secrets and people
out of anything published. The cloud change cycle (`cloud-*`,
`ci-login-proof`, `sft-install`) is a configuration repository's own
business: its `Justfile` comes from the release (`cs-image-system
init-config`), and a team runs those recipes from its own repository.
`cs-image-system bootstrap` is the one-time initialisation of such a
repository as terraform from an interview: the answers to
`bootstrap.yaml`, the root to `generated/bootstrap/`, regenerated by every
run and applied by the operator. The manual describes each.

## Layout

`packages/` holds the uv workspace: the core packages and the plugins,
each with its own README ([docs/PLUGINS.md](docs/PLUGINS.md)
describes them together). `uv tool install
cs-image-system` installs the core and the plugins marked **bare**, each
provider's plugins come with the extra marked beside them (`[aws]`,
`[docker]`, `[okta]`), the Packer image builder comes with the
`[packer]` extra (`[all]` is every one of them), and the two marked
**never published** are workspace-only. A bare install carries no image
builder: a tree that bakes images adds `packer` to its extras
(`cs-image-system[docker,packer]`, `cs-image-system[aws,okta,packer]`),
the `[docker]` extra does not bring it, and `validate` refuses a tree
that names a Packer word without it, in one line naming
`cs-image-system[packer]`. The AWS family's three plugins, the Google
Cloud family's three, the Okta identity plugin and the Packer image
builder are listed below too, but they are not in `packages/`: the AWS
family lives in
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws),
the Google Cloud family in
[cs-image-system-gcp-plugin](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin),
the Okta plugin in
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta)
and the Packer image builder in
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin).
Each is released there on a version line of its own, and the `[aws]`,
`[okta]` and `[packer]` extras name theirs by that line's range
("Installing a release" in
[docs/OPERATIONS.md](docs/OPERATIONS.md#installing-a-release) says how an
operator installs them). This workspace's venv holds none of them but
one: the Packer image builder, which `just init` syncs into it from
TestPyPI, at a release inside the `[packer]` extra's range, because this
repository's own tests still bake through Packer. The `[gcloud]` extra, and `[all]` with it,
still names the Google Cloud family's former packages
(`cs-image-system-gcloud-*`), which take no further release: nothing the
Google Cloud family releases under the `gcp` names below reaches an
installation made through either extra, until a later change here
renames the extra. Until then its packages are installed by their own
names ("Installing" in the Google Cloud family's
[README](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin/blob/develop/README.md#installing)
says how). The core (all **bare**):

- [contract](packages/contract/README.md) — the plugin contract: the
  protocols a plugin satisfies.
- [base](packages/base/README.md) — the kit: the base classes, the
  models, the registry and the run context. With the two terraform
  libraries below it is the SDK a plugin is written against: each
  declares what a plugin may use and keeps a version of its own
  ([docs/WRITING_A_PROVIDER.md](docs/WRITING_A_PROVIDER.md)).
- [engine](packages/engine/README.md) — the engine: the plugin loader,
  the configuration reader, the resolver, the lifecycle runner and its
  commands, meta-state, state and the records. No plugin imports it.
- [system](packages/system/README.md) — the `cs-image-system` CLI.
- [hashicorp-utils](packages/hashicorp-utils/README.md) — the terraform
  library (a library, not a plugin): HCL rendering and the per-run
  collectors. It depends on the contract and nothing else of the system.
- [tofu-roots](packages/tofu-roots/README.md) — the provider-neutral
  terraform roots every OpenTofu root plugin subclasses (a library, not a
  plugin).

The plugins, discovered through Python entry points, one package each:

- [aws-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md) — the `aws`
  runtime: profiles, regions, VPCs and subnets. `[aws]`, in the AWS family's own repository
- [gcp-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin/blob/develop/packages/gcp-runtime-plugin/README.md) — the
  `gcp` runtime: projects, zones and networks. Installed by name, in the Google Cloud family's own repository
- [docker-plugin](packages/docker-plugin/README.md) — the
  `docker` runtime (a host's container daemon); the image provider that
  answers its image work (the images in the daemon's store, their tags
  and release, and the Packer source a bake on it uses); and containers
  and named volumes on it through OpenTofu's docker provider. Each part
  is registered apart, under a namespace of its own. `[docker]`
- [default-os-plugin](packages/default-os-plugin/README.md) — the OS
  families a base image is built from. **bare**
- [packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md) — the one `packer`
  image builder, which bakes on whichever runtime it is bound to.
  `[packer]`, in the Packer image builder's own repository
- [ansible-plugin](packages/ansible-plugin/README.md) — modifications as
  ansible playbooks. **bare**
- [bash-mod-plugin](packages/bash-mod-plugin/README.md) — modifications as
  shell scripts and `ensure` items. **bare**
- [okta-opa-plugin](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md) — Okta users and
  OPA groups. `[okta]`, in the Okta identity plugin's own repository
- [posix-identity-plugin](packages/posix-identity-plugin/README.md) —
  POSIX groups and users on the machines, with declared ids. **bare**
- [aws-tofu-ebs-instance-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md) —
  the OpenTofu instance and storage builders for AWS. `[aws]`, in the AWS family's own repository
- [gcp-tofu-plugin](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin/blob/develop/packages/gcp-tofu-plugin/README.md) — the OpenTofu
  instance and storage builders for Google Cloud. Installed by name, in the Google Cloud family's own repository
- [aws-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md) — the `s3`
  state backend. `[aws]`, in the AWS family's own repository
- [gcp-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-gcp-plugin/blob/develop/packages/gcp-state-plugin/README.md) — the `gcs`
  state backend. Installed by name, in the Google Cloud family's own repository
- [local-state-plugin](packages/local-state-plugin/README.md) — the
  `local` state backend: a state file on disk. **bare**
- [contract-example-plugin](packages/contract-example-plugin/README.md) —
  the `inmem` state backend: the proof that a plugin can be written
  against the contract and nothing else, never a backend for a real tree. **never
  published**: installed with the workspace through the root's `dev`
  group, classified `Private :: Do Not Upload`.
- [dummy-plugin](packages/dummy-plugin/README.md) — the extension
  template and test double. **never published**, the same way.

A tree's `Justfile` reads the extras it needs from its own `type:`
words (`just extras`), and `validate` names the extra to install when a
declared word's plugin is absent ("Installing a release" in
[docs/OPERATIONS.md](docs/OPERATIONS.md)).

The terraform modules the builders emit calls to ship inside their
plugin's package (`packages/<plugin>/src/cs_image_system/<pkg>/tfmodules/`,
declared through the `cs_image_system.modules` entry point);
`cs-image-system modules` lists them and `cs-image-system modules --write
<dir>` writes them into a tree.
`tests/` is the suite, with the frozen fixture configuration under
`tests/fixtures/config/` and the golden emission under
`tests/fixtures/golden/`; both declare docker alone (its runtime, its
container and volume builders, and bakes in containers), and their
groups and users are POSIX ones with literal gids, so the golden holds no
Okta identity root. The AWS family's fixture and golden are in its own
repository, as are the Google Cloud family's, and the Okta plugin's
instance suite, with its own fixture and golden, is in the Okta plugin's.
`docs/examples/` holds the five starter
configuration repositories the release ships and `init-config` writes
out: `complete`, `standard-aws`, `standard-aws-posix`, `standard-docker`
and `standard-gce`. Three of them, `standard-aws`, `standard-aws-posix`
and `complete`, declare the AWS family; two, `standard-gce` and
`complete`, declare the Google Cloud family; and `standard-aws`,
`standard-gce` and `complete` declare Okta groups. Only `standard-docker`
is tested with this workspace alone. The tests of the other four are
under `tests/cloud_starters/`, which `just test-cloud-starters` runs with
the AWS family, the Google Cloud family and the Okta plugin layered in
from the package index for that run alone: a `full-test` leg and a step
of CI's `live` job, never part of `just test`, whose runs hold no package
of a family released elsewhere. The same run holds the umbrella's table
of `type:` words equal to what those three register. The reference configuration is its own
repository, `cs-image-system-testconfig`, which stands alone with its own
`Justfile` and CI; it is checked out beside this one (`CSIS_CONFIG_ROOT`
overrides) for the system's own live proofs only, and the tests never
read it.

## Licence

Apache-2.0 ([LICENSE](LICENSE)); every package carries the licence file and
declares it in its project metadata.
