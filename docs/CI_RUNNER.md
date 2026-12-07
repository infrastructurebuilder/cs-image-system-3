# What a CI runner needs

*Written for no CI system in particular: a GitHub runner, a GitLab
runner, an Azure DevOps agent or a machine of your own is a
cs-image-system CI runner when it meets this page. The image under
[ci/runner-image/](../ci/runner-image/) is one implementation of it, and
[.github/workflows/ci-from-scratch.yml](../.github/workflows/ci-from-scratch.yml)
is another; both are tested against this page.*

## 1. What the jobs do

A configuration repository's CI is three jobs, and every step of them is
a `just` target of the tree, so a runner that can run `just` in the
checkout runs the same thing a person does
([DAILY_DRIVER.md](DAILY_DRIVER.md), 1.8). In the order the starter
workflow calls them:

| Job | Targets, in order | Needs |
| --- | --- | --- |
| `verify` | `just --list`, `just public-safe` | the release installed; no secret |
| `live` | `just validate`, `just config-drift`, `just state-query --strict`, `just test-mods --strict`, `just mirror-clean` | the read-only cloud identities, the OPA key pair (a tree that declares Okta groups), the age identity, a docker daemon (the docker starter: the age identity, and the docker host's ssh key when it is to be reached) |
| `perform` | `just record`, `just dry`, `just cloud-perform <runtime>`, `just ci-login-proof --runtime <runtime>`, `just record` again, `just state-query --strict`, `just mirror-clean` | the write identity for the performing step and the login proof, and push access to the repository |

The release itself is installed by the job from the index
(`uv tool install 'cs-image-system[<extras>]==<the content of .csis-version>'`,
the extras being what `just extras` reads from the tree's `type:`
words); every release comes from TestPyPI until 1.0, with PyPI as the
extra index. A tree that declares Okta groups gets the Okta identity plugin
through its `okta` extra, from the plugin's own repository's releases;
the runner needs nothing more for it. How that install works is stated
once, in
[OPERATIONS.md, "Installing a release"](OPERATIONS.md#installing-a-release).

## 2. The machine

- **An OS the tools run on.** The image is AlmaLinux 10 (RHEL-family,
  binary-compatible with RHEL 10, supported to 2035), the family the
  system bakes; any Linux the tools below install on will do, and the
  from-scratch workflow proves Ubuntu 24.04. `bash` 5 is required;
  macOS's 3.2 is refused by `validate`.
- **A docker daemon the runner can reach.** The modification tests run
  every modification twice in a throwaway container (`test-mods`). The
  image carries the docker *client* alone and reaches the host's daemon
  through the mounted socket (`-v /var/run/docker.sock:/var/run/docker.sock`);
  a GitLab runner gives the same with the docker socket binding or a
  docker-in-docker service.
  A tree on a docker runtime (the `standard-docker` starter) may also reach
  a durable host's daemon, over ssh: the image carries `ssh` (its
  `openssh-clients`) and the docker client, and the workflow's "Reach the
  docker host" step writes the key and the host's `known_hosts` line to the
  job's `~/.ssh` and exports `DOCKER_HOST=ssh://<host>`
  ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.4a). Nothing more is
  needed in the image; whoever reaches that daemon is root on its host. The
  modification tests stay on the runner's own socket.
- **Federation by OIDC.** The read-only and write cloud identities are
  assumed from the job's OIDC token, never from a stored key: on GitHub
  the job holds `id-token: write`; GitLab's `id_tokens` and Azure
  DevOps's workload identity federation are the same mechanism. The
  OPA workload connection is proved the same way (`workload probe`).
- **The secrets the gate reads**, as the workflow names them
  ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.7): the Okta API
  key and the OPA key pair (for a tree that declares Okta groups), the
  age identity, the role ARNs or service account names. In a starter's
  workflow a job with none configured is skipped and says so in its
  summary (its green conclusion is then no proof that anything ran); one
  with some missing fails by name. This system's own repository's `live`
  job reads no such secret: its frozen fixture declares no cloud runtime
  since the AWS family left for its own repository, so the job has no
  gate, fails unless its steps ran, and does not run at all in a fork.
- **The network it must reach:** the package indexes (PyPI and
  TestPyPI), the registries the tools come from (below) and Docker Hub
  for the test images, the clouds' APIs (AWS in the runtime's region,
  Google's, Okta's for a tree that declares Okta groups), and the repository to push the records back.
- **Write access to the repository** for the performing job alone, so
  the records it commits can be pushed.

## 3. The tools, their floors and their sources

The floors are what `cfg/executables.yml` in every starter pins and
`validate` checks ([CONFIGURATION.md](CONFIGURATION.md), section 3);
the versions are what the image carries (its `/etc/csis-ci/tools.txt`
is the same list, and the probe `csis-ci-probe` asks each tool). Where
the starters pin a path (`/usr/local/bin/<tool>`), the tool must answer
there.

The image is the configurations' runner as much as this repository's,
so it keeps every cloud's tools whether or not this repository's own
jobs call them. The AWS CLI and the Session Manager plugin stay although
this repository's frozen fixture declares no AWS runtime since the AWS
family moved to its own repository (spec 007): a configuration
repository that declares the AWS family runs in this image, and its
`live` and `perform` jobs call `aws` for the state bucket, the sessions
and the archives, and the Session Manager plugin for SSM sessions to its
machines. The Google Cloud CLI stays for the same reason, for the
configurations that run the Google Cloud family.

| Tool | Floor | In the image | Source |
| --- | --- | --- | --- |
| `uv` | any current | 0.12.18 | the uv release archive (astral.sh) |
| `just` | 1.56+ | 1.56.0 | the just release archive (casey/just) |
| `tofu` (OpenTofu) | `>1,<2` | 1.12.6 | the OpenTofu release archive |
| `packer` | `>=1.14` | 1.14.3 | HashiCorp's release archive |
| `aws` (AWS CLI v2) | `>=2.32` | 2.37.1 | AWS's versioned installer archive |
| `session-manager-plugin` | any current | 1.2.835.0 | AWS's versioned rpm |
| `gcloud` (Google Cloud CLI) | `>=500` | 589.0.0 | Google's versioned archive, pinned by checksum (EL10 refuses Google's rpm key) |
| `sft` (Okta Privileged Access client) | 1.114 in use | 1.115.0 | Okta's EL10 repository (`scaleft-client-tools`) |
| `docker` (client) | `>=24` | 29.9.1 | Docker's EL10 repository (`docker-ce-cli`) |
| `ansible-playbook` (ansible-core) | `>=2.16` | 2.21.4 | a `uv tool` on the image's Python |
| `community.docker` (the `docker` connection the modification tests use) | any current | 5.4.0 | Ansible Galaxy, into `/usr/share/ansible/collections` (`ANSIBLE_COLLECTIONS_PATH`) |
| `yq` | `>=4.5` | 4.53.6 | the yq release binary (mikefarah/yq) |
| `jq` | `>=1.7` | 1.8.2 | the jq release binary (AlmaLinux's own answers `jq --version` with no number) |
| `age`, `age-keygen` | any current | 1.3.2 | the age release archive |
| `python` (for the release) | 3.13+ | 3.13 | a uv-managed interpreter (AlmaLinux 10 ships 3.12) |
| `node` (for pyright, the bar's type-check) | 20+ | 22 | the distribution (`nodejs`), with `libatomic` for a node that pyright downloads |
| `bash` | `>=5` | 5.2 | the distribution |
| `git` | 2.18+ (the checkout action) | 2.52 | the distribution |

## 4. The implementations, and what moves

**The image**, `ghcr.io/infrastructurebuilder/csis-ci:alma10-<YYYYMMDD>`,
is built from [ci/runner-image/Dockerfile](../ci/runner-image/Dockerfile)
by the [Runner image](../.github/workflows/runner-image.yml) workflow.
A push that changes `ci/runner-image/`, or a dispatch, publishes the
tag the tree pins, the content of `ci/runner-image/TAG`; the monthly
schedule publishes today's date as a candidate, taken by moving `TAG`
and the workflows' lines (a test holds them equal). A published tag is
never rebuilt: a second image on one day is `alma10-<YYYYMMDD>.2`.
Three things the Dockerfile adds are there because an image without
them fails the jobs ([the image took four builds](INCIDENTS.md#the-ci-runner-image-took-four-builds-and-its-first-pull-was-refused)):
git's `safe.directory` for a checkout owned by
another user, the `libatomic` that pyright's node needs, and the
`community.docker` collection whose `docker` connection the
modification tests use (GitHub's Ubuntu image carries it with its full
`ansible`).

**Who may pull the image is two settings, and either one refuses the
pull by itself.** The runner pulls the image with the job's own token
before any step runs. A job that declares a `permissions:` block gets
only what the block names, so a block without `packages: read` pulls
as nobody; every job of every workflow here carries that line, and a
test holds it (without it, a `verify` that declares no block pulls the
image and a `live` that declares one is refused). The package itself
is published under the organisation (`ghcr.io/<owner>/csis-ci`) by the
workflow's token, and who may read it is the package's setting on
GitHub, not the workflow's. The package is public, so that the
template repositories -- and a repository anywhere -- pull it with no
login and no grant; a fresh publish comes out PRIVATE when the
organisation forbids public packages, and the package's own setting is
where that is changed. A private package is still usable by every
repository of the same organisation: on the
package's page, "Package settings", "Manage Actions access", add the
repository with the Read role; the runner then pulls with that
repository's own job token (the `packages: read` line).

**A team's own image.** Every job names the image as
`${{ vars.CSIS_RUNNER_IMAGE || 'ghcr.io/infrastructurebuilder/csis-ci:<tag>' }}`,
with `credentials:` from the variable `CSIS_RUNNER_IMAGE_USERNAME` and
the secret `CSIS_RUNNER_IMAGE_PASSWORD`, each with a default. Unset, the job runs in this
release's image; a team that wants its own build -- a private one, in
its own registry -- sets the variable to its reference, and the two
credentials for a registry other than `ghcr.io`. Unset, they default to
the job's actor and token, the login the runner makes for `ghcr.io` by
itself; they cannot be left empty, because GitHub refuses the workflow
before any job starts when a credential is an empty string ("Unexpected
value ''").
Repository variables and secrets are the team's, so `init-config
--force` and taking a release never touch them, and the starter's
files stay unmodified. The image is built from this document and
`ci/runner-image/` (`just runner-image <tag>` builds and probes it), so
a private copy carries the same tools at the same versions. A job that
fails at "Initialize containers" with `denied` although the image
exists cannot read the image it names: the package's visibility or
grant, or the credentials.

The base is pinned by digest and every tool by version;
the probe runs at build time and `just runner-image` builds and probes
it locally (a leg of `just full-test`). A starter workflow pins one date tag on every
job (`container: image:`); `init-config --force` moves it with the
release's other lines, so a tree's CI changes only when the tree takes
a release. The image and the release move at different paces by
choice: a new image is not a new release, and a release does not need
a new image unless a tool's floor moved.

**The from-scratch path**, kept in this repository alone, is GitHub's
`ubuntu-24.04` image with every tool installed by a step, the way a
job runs with no image at all; it runs on `develop` weekly beside the
image path, so the list above stays true on a machine that holds
nothing.

**The quickstart job**, in this repository's CI and its Publish
workflow, is the one job that leaves the image by design (the Publish
workflow's `testpypi` job runs outside it too, on the bare runner with
uv alone, since all it does is upload): it
runs the [quickstart page](QUICKSTART.md)'s own commands on a stock
`ubuntu:24.04` container holding the page's prerequisites alone, at the
floors the page states (`just quickstart-prepare`), because the image
holds every tool and so could not show that the page's list is enough.

**Another CI system** builds its runner from this page: the table is the
list to install, section 2 is what the machine must be able to do, and
section 1 is the contract the jobs call. The Dockerfile is the shortest
way: a GitLab runner can use the same image as `image:` with the docker
socket bound.
