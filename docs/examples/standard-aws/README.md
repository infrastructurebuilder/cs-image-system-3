# standard-aws: the smallest AWS configuration

Its template repository is
[`infrastructurebuilder/cs-image-system-starter-standard-aws`](https://github.com/infrastructurebuilder/cs-image-system-starter-standard-aws):
"Use this template" there makes a repository of your own from this tree,
generated from it with each final release.

*Walked from nothing against 0.1.1.dev14 to 0.1.1.dev23
([the walk's entry in the stage index](https://github.com/infrastructurebuilder/cs-image-system-3/blob/develop/docs/CHANGES.md#s65)):
bootstrapped, baked, launched, logged into by a person and by CI, given
a second cloud, and torn down.*

The smallest tree a team writes to get going on the AWS plugin set, in the
shape of a real configuration repository. Copy it, replace every
`REPLACE-ME` value, and it is a configuration:
`just init`, then `just validate`.

What it declares (one of everything):

| Piece | File | Plugin (`type:`) |
| --- | --- | --- |
| the runtime | [`cfg/runtime-builders.yml`](cfg/runtime-builders.yml) | `aws` |
| the state backend | [`cfg/state-backends.yml`](cfg/state-backends.yml) | `s3` |
| the base image (OS builder) | [`cfg/os-builders.yml`](cfg/os-builders.yml) | `rhel` (the family `alma-linux`, which the catalog says IS rhel) |
| the image sources | [`cfg/image-sources.yml`](cfg/image-sources.yml) | the tree's layer of the vendor-image catalog, empty: the release's catalog answers for `alma-linux` (CONFIGURATION 5a) |
| the image builder | [`cfg/image-builders.yml`](cfg/image-builders.yml) | `packer` |
| the modification builders | [`cfg/mod-builders.yml`](cfg/mod-builders.yml) | `ansible`, `bash-remote` |
| the instance builder | [`cfg/instance-builders.yml`](cfg/instance-builders.yml) | `tofu` |
| the storage builder | [`cfg/storage-builders.yml`](cfg/storage-builders.yml) | `tf-aws-ebs` |
| the group and user builders | [`cfg/group-builders.yml`](cfg/group-builders.yml) | `okta-tf`, `okta-tf-ro` |
| the tools | [`cfg/executables.yml`](cfg/executables.yml) | |
| the global settings | [`cfg/_config.yml`](cfg/_config.yml) | |
| one group, two users | [`groups/groups.yaml`](groups/groups.yaml), [`groups/users.yaml`](groups/users.yaml) | |
| one storage | [`storages/storages.yaml`](storages/storages.yaml) | |
| one instance image | [`images/images.yaml`](images/images.yaml) | |
| one instance | [`instances/instances.yaml`](instances/instances.yaml) | |
| its playbook and script | [`playbooks/setup-node.yml`](playbooks/setup-node.yml), [`scripts/post-install.sh`](scripts/post-install.sh) | |
| one overlay | [`overlays/launch.yaml`](overlays/launch.yaml) | |

Every file opens with a comment saying what it declares and where
[CONFIGURATION.md](../../CONFIGURATION.md) documents it. Inside the files,
a `REPLACE-ME` value is a placeholder the team must replace (an account, a
VPC, a subnet, a bucket, a profile, an org); every other line that could
have been written differently carries a `DECISION` comment saying what was
decided and what the alternatives are.

## What is synthetic

- The two users are the frozen fixture's personas (`avery.alpha`,
  `casey.charlie`), encrypted entry by entry as `ENC[age:...]` values to the
  TEST identity committed beside this tree (`.age-identity`, public key
  `.age-recipient`). Export it to load the tree as it stands:
  `CSIS_CONFIG_IDENTITY=<copy>/.age-identity`. Encrypting to a committed
  key protects nothing; replace the recipient in `cfg/_config.yml`, run
  `cs-image-system reencrypt`, and drop the `path:.age-identity` allowance.
- The vendor-image owner (`764336703387`, the AlmaLinux OS Foundation's
  public publishing account) is a public fact, not a team value.

## What travels with the tree

This tree is a whole configuration REPOSITORY, not only the YAML. The
release carries it: `cs-image-system init-config <dir> --from standard-aws`
writes it out, and every part a team needs is then there:

| Part | What it is |
| --- | --- |
| `Justfile` | the single entry point: the five contract targets (`init`, `build`, `test`, `full-test`, `release`) and every daily and cycle recipe, each wrapping the released `cs-image-system` command against this tree |
| `CI_SETUP.md` | setting CI up from scratch: the repository settings, the AWS and GCP federation, the OPA workload objects, CI's age identity, every secret the workflow reads, the proofs in order, and what each first-setup failure means; GitHub in full, GitLab not yet written |
| `.github/workflows/ci.yml` | the repository's own CI: `verify` (no secrets), `live` (read-only against the clouds), `perform` (on `main`, under the write role, records pushed back); every `REPLACE-ME` in it is a team value |
| `.githooks/pre-commit` | the public-safe gate on every commit; `just init` installs it |
| `tfmodules/` | the terraform modules the emitted roots call, at `module_source_base: tfmodules`; the installed plugins' modules, byte for byte, each copy stamped with `.csis-module` (`cs-image-system init-config` writes them, and after an upgrade refreshes every copy you did not edit; one you edited is kept and named, and `module_sources` sources a module elsewhere) |
| `scripts/` | the tree's own modification scripts; the recipes need no helper (one tofu process at a time, the CI login token and the emission normaliser are commands of the CLI) |
| `.gitignore` | the shell's exports, every credential file, the private mirror, tool residue; `generated/` and `meta-state/` ARE committed |
| `.csis-version` | the release that wrote the tree, which CI installs; `init-config` writes it (absent in this source copy) |

Before CI can run, most of what the guide's GitHub section describes can be
generated: `just bootstrap` interviews you (or takes every default with
`--quiet`), writes `bootstrap.yaml` at the root of this tree and
`generated/bootstrap/` from it -- terraform you apply once, a tfvars with
the answers, a script that sets the secrets from files. Every run
regenerates that directory from the answers; CI_SETUP.md section 3.0 says
what it makes and what is still yours.

The system itself is installed from a release, never cloned beside the
tree: the first box of "Before the first run" below installs it with this
tree's providers (the [quickstart](../../QUICKSTART.md) names the tools it
needs first), or a `pyproject.toml` here that depends on it and
`export CSIS="uv run cs-image-system"`. [DAILY_DRIVER.md](../../DAILY_DRIVER.md) is the
narrative, from the first command on.

## Before the first run

```sh
uv tool install --upgrade --python 3.13 --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match 'cs-image-system[aws,okta,packer]==0.1.22.dev1'
cs-image-system init-config my-config --from standard-aws
```

The release with this tree's providers (until 1.0 the system's releases are
on TestPyPI and only its own packages come from there), then the tree
written into `my-config`; inside it, `just init` (the hook, the plugin
cache, a check that the command runs).

- An AWS profile, for a real run and `validate --online` (a load reads the
  account's facts offline, from `meta-state/runtime-facts.yaml`):
  `cfg/runtime-builders.yml` `credentials.profile_name`.
- The OPA API pair in the environment as `TF_VAR_<team>_key` and
  `TF_VAR_<team>_secret` (`<team>` with non-alphanumerics replaced by `_`):
  the group builder asserts they exist when it loads, not only at apply.
- `CSIS_CONFIG_IDENTITY` pointing at an identity that opens the tree's
  `ENC[age:...]` values (`.age-identity` as it stands; your own after
  `reencrypt`).
- `tests/test_docs_examples.py` in the cs-image-system repository loads and
  validates this tree with every cloud and tool stubbed, and holds its
  `Justfile`, workflows, hook, scripts and modules to the release's, so it
  stays a working starter as the code moves.

The GCE twin is [`../standard-gce/`](../standard-gce/README.md), the twin
with no Okta [`../standard-aws-posix/`](../standard-aws-posix/README.md); every
field and variation is in [`../complete/`](../complete/README.md).
