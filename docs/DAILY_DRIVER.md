# The daily driver

*This page was proved by a walk: two configuration repositories made,
bootstrapped, baked, launched, logged into and torn down by an operator
typing from this page alone, and what the walk found is in this page's
words. The walk itself is a frozen record,
[ATTIC/history/WALK-2026-10.md](../ATTIC/history/WALK-2026-10.md); nothing here
depends on it.*

*How a team actually uses cs-image-system: what must exist before the
first command, the first run, making groups, storages, images and
instances, changing them, what each declaration promises and what proves
it, and what to do when a run fails. Written in the order you meet things,
for the person who USES a release of the system in their own configuration
repository. Where the reference manuals already say it, this page links
rather than repeats: [docs/CONFIGURATION.md](CONFIGURATION.md) is
every file and field, [docs/OPERATIONS.md](OPERATIONS.md) is every
run, rule and procedure, [docs/PLUGINS.md](PLUGINS.md) is every
package, and each package's README ends with the same four sections in the
same place: prerequisites, configuration, what it tests, when it fails. The
standard this page is held to: no one should be surprised by the system's
behaviour after reading it. Where it could say a little less, it says a
little more; skip what you already know.*

*New to the system? [The quickstart](QUICKSTART.md) takes you from
nothing to a dry run on your own machine in about fifteen minutes,
with no cloud account; come back here for everything after.*

## 0. What you are driving

Two things, and it matters which is which.

**The system** is `cs-image-system`, a released Python package: a command
and its plugins. You install it; you never clone this repository to use it
(this repository is where the system is developed; section 9 is for that).
The command turns one YAML tree into infrastructure-as-code and applies it
through gates.

**Your configuration repository** is a git repository you own, and it is
where everything you do happens. It holds:

### What You Provide

- the declarations: **groups** (who may log in where), **storages**
  (volumes, filesystems, buckets), **base images** and **instance images**
  (what is baked), and **instances** (what runs), under `cfg/`, `groups/`,
  `storages/`, `images/`, `instances/`
- the provisioning content the images are baked with (playbooks, scripts)

### What the System Provides

- the emission the system writes, under `generated/`: Packer and OpenTofu
  for six lifecycles in a fixed order (identity, storage, base-image,
  instance-image, release, retention), and the runner script of each;
- the system's memory of what exists, under `meta-state/`, written by
  runs and committed
- its own `Justfile`, the single entry point for everything below; its
  own CI under `.github/workflows/`; the public-safe hook under
  `.githooks/`; the terraform modules the emitted roots call, under
  `tfmodules/`, written there from the installed plugins by
  `init-config` (each plugin ships the modules it owns) and each copy
  stamped (`.csis-module`) so a later refresh can tell a copy you edited
  from one you did not. The `scripts/` directory is not the system's: a starter
  ships one file there, the script a modification runs inside the image
  (`post-install.sh`, named under `scripts:` by an image's bash-remote
  item; `mod_image.sh` in the complete tree), content-hashed into the
  build and yours to replace.

You do not write these from nothing: a **starter tree** is a
whole repository of exactly this shape, and section 1.9 starts from one.
Three commitments show up everywhere and explain most of what follows:

- **Humans own identity; code owns access.** People and OPA groups are never
  destroyed by the system. Who may log in where is YAML, and a change to
  the YAML is the explicit decision.
- **Nothing irreversible happens by default.** A run is a dry run unless you
  say so; an apply happens only when a flag says so and is re-checked at
  execution; a plan that destroys anything no operation sanctioned is
  refused by the gate before it applies.
- **The records are the truth, and reality is checked against them.** Every
  run starts with a state query; a difference the records do not know
  about is drift, and the cycles refuse to start on drift.

The configuration repository is public by design in the reference
deployment, so nothing secret is ever committed to it: values that must
stay private are committed encrypted, and a hook refuses anything that
looks like a secret.

## 1. Before the first command

Everything in this section exists outside the system. The system finds it
through a configuration field or an environment variable, never creates it,
and refuses to run without it. Do these once per environment; the
per-package detail is each README's "Prerequisites and integration" section
(section 7 links them).

### 1.1 The release, and how it reaches you

The command comes from the index, in one of two ways. Either is fine; the
starter tree's `Justfile` works with both. The bare package carries no
runtime and no image builder: each provider is an extra of it --
`[aws]`, `[gcloud]`, `[docker]`, `[okta]` -- and so is the Packer image
builder, `[packer]` (its words are `packer` and the older
`packer-docker`, `packer-ebs` and `packer-gce`); `[all]` brings every
one of them. A tree needs the extras its `type:` words name, and a tree
that bakes images names a Packer word, so it needs `[packer]` beside its
provider: an AWS tree with Okta groups that bakes is
`cs-image-system[aws,okta,packer]`, and a docker tree that bakes is
`cs-image-system[docker,packer]`, as the quickstart installs. The
`[docker]` extra brings the docker runtime, its image provider and its
roots, not the Packer image builder. Your tree's `Justfile` knows: `just extras`
prints them, and `just take` installs with them. `[aws]` brings the AWS
family (the `aws` runtime, its OpenTofu instance and storage roots and
the `s3` state backend), `[gcloud]` brings the
Google Cloud family (the `gcloud` runtime, its GCE roots and the `gcs`
state backend), `[okta]` the Okta identity plugin (the `okta-tf` and
`okta-tf-ro` group and user builders), and `[packer]` the Packer image
builder (the one `packer` image builder, bound to whichever runtime a
bake runs on); each of these four is released from its own repository
on a version line of its own. You install any of them the same way
as any other extra, and
["Installing a release" in OPERATIONS.md](OPERATIONS.md#installing-a-release)
is the one place that says how, and how their versions are named and
found.

```sh
uv tool install "cs-image-system[$(just extras)]"    # the command on PATH, with this tree's extras
uv tool install 'cs-image-system[all]'               # or every provider and the image builder, no questions asked
cs-image-system --help
```

If a declared `type:` has no plugin installed, `just validate` says so
in one line and gives the whole command, the extra at the release you
have installed, in the install form explained below: `runtime type
'gcloud' is registered by no installed plugin: install the extra: uv
tool install --python 3.13 --index-url https://test.pypi.org/simple/
--extra-index-url https://pypi.org/simple/ --index-strategy
unsafe-first-match 'cs-image-system[gcloud]==<the installed release>'`.
A tree that bakes, installed without `[packer]`, gets the same one line
for its image builder, naming `cs-image-system[packer]`. A tree whose
`Justfile` copied the skeleton's `extras` recipe (the one every starter
carries) before the Packer image builder became an extra
(specification 023) keeps the old recipe, which does not know the
Packer words: when it takes the release that brings the change it
installs without `[packer]`, and `validate` refuses with that line.
Copy the new recipe from the release's starters (or add `packer` to the
install yourself) when you take that release.

Every release after 0.1.12, development (`0.1.13.devN`) or final, is
on TestPyPI and not on PyPI until 1.0
([OPERATIONS.md, "Releasing until 1.0"](OPERATIONS.md#releasing-until-10)
says why and is the one place that explains the form), and the line
above cannot find it: it installs PyPI's 0.1.12. It needs TestPyPI
named, the version pinned, PyPI as the extra index for the dependencies
that live there, and `--index-strategy unsafe-first-match`: uv asks
PyPI first and, by default, stops at the first index that has a name at
all -- and PyPI has had `cs-image-system` since 0.1.1 -- so without it
the pinned version is never looked for on TestPyPI:

```sh
uv tool install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-first-match "cs-image-system[$(just extras)]==0.1.2.dev2"
```

CI does the same by itself, for every version: each job installs the
release `.csis-version` names in this form (with no `.csis-version` it
takes the latest PyPI holds, 0.1.12 until 1.0, so keep the pin).
Which index a release is on, and which release is current, is the
system repository's business (section 9, and the releases on GitHub).

or, for a team that pins its dependencies in the repository, a
`pyproject.toml` in the configuration repository that depends on
`cs-image-system`, run through `uv run`:

```sh
uv init --bare && uv add "cs-image-system[$(just extras)]"    # with this tree's extras, as above
export CSIS="uv run cs-image-system"     # the Justfile reads CSIS; every recipe then goes through uv
```

CI installs the release the same way, pinned by the content of
`.csis-version` when that file exists (section 1.8). Upgrading the system
is upgrading the package; the configuration repository usually does not
change. The versions on the index, and what each carries, are the system
repository's releases ([OPERATIONS.md](OPERATIONS.md), "Installing a
release").

The pin holds your own recordings too, not only CI's. Every run that
commits (`just record`, `just run ...`, the `cloud-*` recipes that run:
anything that passes `--commit` to `run`) first reads `.csis-version`,
and is refused, before it generates anything, unless the command
running is that release, installed from the index. The reason is the
`live` job of
section 1.8: CI installs the pin and compares what you committed with
what it generates, so a record made by another version fails there as
BEHIND, after the push. The refusal starts `run --commit: REFUSED
unpinned` and names the pinned version, the running one, and both ways
out: record with the pinned release (`just take <version>` installs it,
moves the pin with it and makes the record by it), or say `CSIS_ALLOW_UNPINNED=1 just record`
to go on deliberately. A dry run (`just dry`) and `just validate` commit
nothing and are never held. If the command is the pinned version from
the index (`just take` leaves it so; so does `uv run` beside a
`pyproject.toml` whose lock resolves the pinned version) you will never
see the refusal. You will when the installed command and the pin part
ways, for example after installing another release by hand (`uv tool
upgrade` does not do it: it leaves a pinned install where it is):
the command moved and the pin did not, and `just take <version>`
moves the pin to match. One more command is held the same way, `lineage
restamp --commit` under `--no-dry-run` (its lines begin `lineage restamp
--commit:`): a restamp records the fingerprints the code running
computes, and the pinned release may not agree with what unreleased
code computes. `dispose image --commit` (`just cloud-dispose-images`) is not
held: a disposal records what was removed, which is the same whatever
version removed it.

Some releases do ask something of the tree, and then `validate` refuses
the tree until it is given, so the release and the change land in ONE
commit. The POSIX identity plugin is the standing example (its
release: [CHANGES.md](CHANGES.md#s75)): every group builder of `type:
okta-tf` carries a `posix:` line -- the name of a `type: posix` group
builder, which makes the Okta groups exist on their machines, or `none`,
which keeps them off (section 3.1) -- and a tree from before it takes
the release as one commit: `.csis-version` raised, `init-config --force`
for the release-owned files, a `posix-local` group builder declared, and
`posix: posix-local` on its Okta group builder.

A release may also move a terraform module from one plugin to another
without changing its files. The tree's copy then still names the old
plugin in its stamp (`tfmodules/<module>/.csis-module`), and the take
refreshes that copy once: the files stay as they are, the stamp names
the plugin that ships the module now, and the take says
`take: refresh tfmodules/<module>/` and commits it in its "Take"
commit. Nothing is asked of you. The standing example is
`bootstrap_github`, which the engine ships since specification 011,
and the docker family's two modules, whose stamps named
`docker-runtime` from before the docker packages became one. A copy
you edited stops the take by name, as any edited module does.

### 1.2 Tools and their floors

The configuration pins the tools it expects in `cfg/executables.yml`
([CONFIGURATION.md](CONFIGURATION.md), section 3), and `validate` and
every run check that each exists at its path and meets its floor. The
floors the reference deployment runs today:

| Tool | Floor | Used by |
| --- | --- | --- |
| `just` | 1.56+ | the recipes |
| `git` | |  the commits |
| `uv` | | installing the release (either way above) |
| `tofu` (OpenTofu) | `>1,<2` | every terraform root, may also swap out for `terraform` executable |
| `packer` | `>=1.14` | every bake |
| `aws` (AWS CLI v2) | `>=2.32` | sessions, the state bucket, archives |
| `gcloud` | `>=500` (the SDK version, not a component's date) | GCE, IAP sessions, ADC |
| `ansible-playbook` (ansible-core) | `>=2.16` | ansible modifications and the launch playbook |
| `bash` | `>=5` | never macOS's 3.2 |
| `docker` | `>=24` | the modification tests; every bake and every container on a docker runtime |
| `yq`, `jq` | `>=4.5`, `>=1.7` | recipes |
| `sft` (the Okta Privileged Access client) | 1.114 in use | logging into machines; `just sft-install` on an apt system |
| the Session Manager plugin | | SSM sessions to AWS instances (verify, aliases, unmount) |

Where they come from: `just`, `uv`, `yq`, `jq`, `age` and `git` from
your package manager (`dnf`, `apt`, Homebrew) or each project's releases
page; `tofu` and `packer` from their own installers or packages (the
starters' workflow pins each by version, and `cfg/executables.yml`
says the floor your tree expects); the AWS CLI v2, the Session Manager
plugin, the Google Cloud CLI and Okta's `sft` from their vendors'
installers or package repositories, each of which has an rpm and a deb
form (`just sft-install` does Okta's on an apt system; on an rpm system
add Okta's yum repository and `dnf install scaleft-client-tools`);
`ansible-core` with `uv tool install ansible-core` (what CI does);
`bash` 5 with every current Linux, and on macOS, which ships 3.2, from
Homebrew, kept ahead of `/bin/bash` on your `PATH`;
`docker` as Docker Engine, Docker Desktop or any daemon the `docker`
command reaches. Every one of them installs on a Fedora 43 container
from those sources and nothing else. That list is for your
local machine; CI does not install them: every job runs inside the
system's own runner image, AlmaLinux 10 with each of these tools at a
pinned version ([docs/CI_RUNNER.md](CI_RUNNER.md)), and
the image's probe asks every tool its version before the image is
published.

A version below the floor fails validation by name; a tool that is absent
is a validation failure too. Version checks are real: a CI failure naming a
tool's version means the floor moved, not that the tool broke.

### 1.3 AWS, if you use the AWS runtime

The AWS runtime, its OpenTofu instance and storage roots and the `s3`
state backend are the AWS family's plugins, released from its own
repository and installed with the `[aws]` extra (section 1.1;
"Installing a release" in [OPERATIONS.md](OPERATIONS.md)). Each of its
packages' READMEs (section 7 links them) gives the per-package detail,
and its fields are in the
[AWS family's own configuration reference](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md).
What AWS needs is below.

| What | Why the system needs it | Where it is named |
| --- | --- | --- |
| An account and a way to log in: an SSO portal and a profile (an `sso-session` profile lets the CLI token renew itself while the portal session lives). A team working from temporary keys pasted into the shell or a credentials file can: the system reads no expiry for keys, so `preflight` calls them `NOT JUDGED`, a lapse shows as `RequestExpired` at the first cloud call, and the remedy is fresh keys, not `aws sso login` | every `aws` runtime, and every root whose state backend is `s3`. The system defers to what the tree declares: a GCE-only repository keeps its state in `gcs` (as the GCE starter does) and needs no AWS account at all; the reference deployment keeps its GCE roots' state in S3 beside its AWS roots by its own decision | `credentials.profile_name` on the runtime; `AWS_PROFILE` and `AWS_REGION` in your shell |
| An S3 bucket for terraform state, encrypted, with lock files | every root's state | `cfg/state-backends.yml` |
| A VPC with private subnets and no internet gateway; a default subnet per runtime | instances launch there with no public IP | `networking:` on the runtime |
| The security group SSH ingress comes from (the OPA gateway's) and any group every instance must wear (the gateway relay requires its group on the target) | access to the machines | `ssh_ingress_security_group_ids`, `addl_security_groups` |
| An instance profile with SSM | bakes and sessions over Session Manager, since nothing has a public IP | operator wiring; the emitted packer sources use `ssh_interface = session_manager` |
| For CI: two OIDC roles, one read-only (the `live` job) and one write role that trusts `main` alone (the `perform` job) | CI never holds a static key | repository secrets `AWS_ROLE_ARN`, `AWS_APPLY_ROLE_ARN` |

The network rules are absolute and are yours to keep, not the system's to
enforce: never modify existing security groups, subnets or routes; never
open ingress to the shared address space; new security groups are fine.
The system generates no IAM. Read [OPERATIONS.md](OPERATIONS.md),
"Network" and "Instance access and sizing".

### 1.4 GCP, if you use the GCE runtime

The GCE runtime, its roots and the `gcs` state backend are the Google
Cloud family's plugins, released from its own repository and installed
with the `[gcloud]` extra (section 1.1; "Installing a release" in
[OPERATIONS.md](OPERATIONS.md)). Each of its packages' READMEs (section
7 links them) gives the per-package detail, and its fields are in the
[Google Cloud family's own configuration reference](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/docs/CONFIGURATION.md).

Nothing in the system needs AWS for a GCE runtime: the runtime, its
storages and its state backend are the declarations, and the GCE starter
declares a `gcs` backend. What GCE needs is below.

A project, a network and subnet, Application Default Credentials that
impersonate the runner service account
(`gcloud auth application-default login --impersonate-service-account=<runner>@<project>.iam.gserviceaccount.com`,
which needs the Token Creator role on it), the IAP tunnel role on your own
Google identity for sessions, and an SSH key your agent holds without a
passphrase (a session hook cannot prompt). Every GCE cycle ends with
`just cloud-empty <runtime>`, so nothing billable is left standing beyond
the declared storages; another configuration's things in the same
project are counted and left alone, since everything the system makes
carries `csis_config`. Read [OPERATIONS.md](OPERATIONS.md),
"GCE cost discipline".

A service account two configurations share (the reference tree and a
scratch tree in one project, say) is read by the bootstrap and granted
nothing by default: a grant held in one root's state leaves with that
root's destroy, and the other tree loses it too. Name roles at the
interview only when this tree is the one to hold them; the generated
bootstrap README lists what a destroy would take that the root did not
make ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.0).

### 1.4a A container host, if you use the docker runtime

A docker runtime needs none of the clouds' setup: no account, no profile, no
session, no network to describe, and its terraform state is a `local`
directory. What it needs is a daemon, and that is the one thing the system
never makes. [The quickstart](QUICKSTART.md) is the shortest way to try
it: a dry run of the docker starter against your own daemon.

| What | Why the system needs it | Where it is named |
| --- | --- | --- |
| A host running a daemon that speaks the Docker Engine API: Docker Engine, Docker Desktop, OrbStack, colima, or Podman's API service | images are baked into its store and containers run on it | `host:` or `context:` on the runtime; with neither, the daemon your shell's `DOCKER_HOST` names, else the local socket |
| The `docker` CLI at the floor `cfg/executables.yml` names (`>=24`), reaching that daemon | every call the system makes to it | the `docker` entry of `cfg/executables.yml`; `just preflight` asks `docker version` against the daemon in one line |
| `packer` and `tofu`, as for any runtime | the bakes and the container and volume roots | `cfg/executables.yml` |
| For CI: an ssh key to the host's user who may use the daemon, and the host's `known_hosts` line, as repository secrets, or the runtime named in `GUARD_RUNTIME` so CI never bakes on it | CI performs only against a daemon it can reach | repository secrets `DOCKER_HOST_SSH_KEY`, `DOCKER_HOST_KNOWN_HOSTS` ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.4a) |

**Whoever can reach a docker daemon is root on its host.** Docker's API has
no narrower grant, so the daemon's host is best one that holds nothing else,
and a key that reaches it, CI's included, is as sensitive as root there. The
`host:` may be an `ENC[age:...]` marker when the address is private; TLS
material is a path (`tls_cert_path`), never a value. The system never
installs, patches or configures a daemon and never creates or changes a
network (a network is referenced by name).

What a container is not, so the first cycle is not a surprise: it has no init
system (a keepalive runs under `--init`, and the launch work is delivered by
`exec` once it is up), no sshd (you reach it with `docker exec -it -u
<user> <name> bash`, and there is no ssh login proof), and no systemd
services (an image test for `services_enabled` does not apply on this
runtime). Its power state is yours, as everywhere: `docker stop` is left
alone by the next apply. Read [OPERATIONS.md](OPERATIONS.md), "Container
hosts" under the rules.

Podman's API service serves as the daemon too (proved, with its setup, in
[OPERATIONS.md](OPERATIONS.md), "Podman as the daemon"), on Linux and as
Podman Desktop's machine on macOS beside OrbStack; the macOS leg is `just
test-podman-desktop-cycle`, and `just test-podman` runs both Podman legs
(in no gate; a Podman that is not there fails its leg unless excluded by
name, `without=podman-service` or `without=podman-desktop`).

The smallest tree on this runtime is the `standard-docker` starter
(section 1.9). As it stands it works against the daemon of the machine you
run it on, which is the way to try it before you name a durable host.

### 1.5 Okta and Okta Privileged Access

| What | Why | Where it is named |
| --- | --- | --- |
| An Okta API services app with key-based auth and the read scopes, DPoP off, the `*.manage` scopes ungranted | user lookups by the `okta/okta` provider | `OKTA_API_CLIENT_ID`, `OKTA_API_PRIVATE_KEY`, `OKTA_API_PRIVATE_KEY_ID`, `OKTA_API_SCOPES` |
| An OPA team, and a service user's API key pair | groups, policies, memberships, enrollment tokens, the gid shim, the server registry, the state query | `team:` on the group builder; `TF_VAR_<team>_key` / `TF_VAR_<team>_secret` (the team name with non-alphanumerics as `_`); needed at load, not only at apply |
| A resource group the system's projects live under, and a gateway | the login projects, the relay | `OKTA_RESOURCE_GROUP`; `okta_gateway_selector` |
| For CI: a workload connection and a workload role, made by hand once | CI logs in as a workload, never with a key | `workload_connection`, `workload_role` on the group builder; [CI_SETUP.md, section 3.5](examples/_skeleton/CI_SETUP.md#35-okta-and-okta-privileged-access), which every starter tree carries, is the checklist, step by step |
| For people: the `sft` client, enrolled in the team (`sft enroll`), with a live session (`sft login`) | `sft ssh <machine>` | your machine |

Enrollment tokens are the system's: one per project, created and rotated
through terraform, never typed. Users are looked up, not created: a person
makes them in the Okta admin console and declares them in `groups/`.

### 1.6 The age identities

Any value in the tree may be committed encrypted (`ENC[age:...]`), and the
reference deployment keeps its roster's personal names and its e-mail
domain that way (not the usernames, which every record carries in clear;
section 3.1). Each
holder keeps an age identity under `~/.config/cs-image-system/age/`, never
committed; every identity's public key is a recipient in
`cfg/_config.yml`'s `encryption.recipients`; CI's identity is a repository
secret. Whatever loads the configuration needs `CSIS_CONFIG_IDENTITY` in
its environment, and a load that meets a marker no identity can open
refuses with the field's path. A removed recipient is followed by `just
cli reencrypt`. The starter trees carry a TEST identity so they load as
they stand; replacing it is the first thing a team does (section 1.9).
Read [CONFIGURATION.md](CONFIGURATION.md), section 13, and
[OPERATIONS.md](OPERATIONS.md), "Encrypted values".

### 1.7 The shell

The configuration repository has a gitignored `.envrc` you write by hand:
the Okta and `TF_VAR_<team>_*` names, `CSIS_CONFIG_IDENTITY`, and `CSIS`
if you run the release through `uv`. The recipes assume nothing about
how the variables got there, so there are two ways. Without direnv,
every session starts:

```sh
cd <your configuration repository>
source .envrc
export AWS_PROFILE=<profile> AWS_REGION=<region>
aws sso login --profile <profile>     # when preflight says the session is absent or expired
just preflight                        # every session the runtimes need, read from the caches (the tree loads; no cloud call)
```

With direnv, the same `.envrc` of `export` lines is loaded whenever you
enter the directory and unloaded when you leave it (so a shell that has
not entered it has nothing: see section 6, the `CSIS_CONFIG_IDENTITY
is not set` row); direnv refuses a file that changed until you run
`direnv allow` in that directory, after every edit of `.envrc`. `source
.envrc` still
works in a shell that has no direnv.

`just validate` is the first thing to run after any edit, and it needs no
session: loading the configuration asks no cloud anything. The one
check that does -- whether each runtime's `networking` (its network, its
subnets, on AWS its security groups) is what the account has -- runs
online in `cs-image-system validate --online` and in every real run, and
its answer is recorded in `meta-state/runtime-facts.yaml` for every
offline load to adopt. A fresh tree, or one whose networking changed,
says so at `validate` (`run cs-image-system validate --online`); run it
once with the sessions present and commit the record with the rest of
`meta-state/`. An `sso-session`
profile whose one-hour token is still good reports "refreshes itself (no
fixed expiry readable)": that is normal. Once the token has lapsed,
`preflight` asks the CLI once whether the refresh still works and says
EXPIRED, with the login command, if it does not. The variable table is
[CONFIGURATION.md](CONFIGURATION.md), section 14; the credentials
contract is [OPERATIONS.md](OPERATIONS.md), "Credentials contract".

### 1.8 CI

The configuration repository's own workflow, `.github/workflows/ci.yml`
from the starter tree, has three jobs. Each runs inside the system's
runner image on GitHub's machine (`container: image:
ghcr.io/infrastructurebuilder/csis-ci:alma10-<date>`, with the host's
docker socket mounted so the modification tests can run containers;
section 1.2 and [docs/CI_RUNNER.md](CI_RUNNER.md)) and installs the
release the way section 1.1 does (pinned by `.csis-version` when
present):

- **`verify`** needs no secret: the tree must be public-safe and the
  `Justfile` must parse. Every push and pull request.
- **`live`** is read-only against the clouds and OPA: `just validate`, a
  dry run, the strict state query, then the private mirror removed.
  Pushes and the nightly schedule, never pull requests (forks carry no
  secrets).
- **`perform`** runs on `main` alone. First the record: a dry run of
  every lifecycle, committed and pushed (`just record`), so a record
  exists whatever happens next; then the guard (`just runtime-unchanged`
  on the runtime `GUARD_RUNTIME` names, a runtime CI must never bake on,
  such as one that is your own money; the vendor publishing a newer
  image under a base with no build yet there is not a change, and the
  guard names the move and passes); then, under the write identity
  alone, the performing run of the runtime the workflow names (`just
  cloud-perform`); the login proof as a workload (`just ci-login-proof`);
  the closing record, pushed even when the performing step failed, so
  nothing baked goes unrecorded; the strict state query last.

Each job is gated on the repository secrets it needs, named in the
workflow: none configured is SKIPPED and said so in the job summary, some
configured and some missing is a failure that names them. A green job is
not proof its steps ran, so read the summary. Every `REPLACE-ME` in the
workflow is a team value: the runtime it performs on, the region, the
`TF_VAR_<team>` names.

How to make those secrets exist, from nothing, is the guide every starter
tree carries: [CI_SETUP.md](examples/_skeleton/CI_SETUP.md)
(the repository's settings, the AWS OIDC provider and its two roles with
their trust and permission documents, the GCP workload identity pool and
service accounts, the OPA workload connection and role, CI's age
identity, the secrets one by one, the proofs in order, and a table of the
failures a first setup meets). It is written for GitHub; the GitLab
sections are placeholders.

Most of its GitHub section can be generated rather than clicked: `just
bootstrap` interviews you -- or takes every default with
`--quiet`, refusing by name any it cannot derive -- writes the answers to
`bootstrap.yaml` at the root of the tree, and generates
`generated/bootstrap/`: terraform you apply once (`tofu init && tofu
apply` there; no run ever applies it), `bootstrap.auto.tfvars` with the
answers, `set-secrets.sh` that sets each secret from a file named after
it, and a README listing what remains by hand. Both the answers and the
tfvars are committed (names and ids, never a value); every run
regenerates the directory from the answers, so a stale root is drift and
a clone needs no interview. The GitHub section does the branches, the
ruleset that still lets `perform` push, Actions permissions and variables
and the secrets script; the AWS section does the OIDC provider, the two
roles with the guide's documents, and the state bucket and instance
profile when the account lacks them -- asking the account what already
exists when you have a session, adopting roles that stand, and refusing
under `--quiet` anything it cannot find out. Fill the starter's
`REPLACE-ME` values first: a placeholder is not a default. The GCP
section does the workload identity pool and provider, the read-only and
(when CI performs on GCE) write service accounts and their bindings; what
already exists there is read and never rewritten, since a provider's
condition may serve other repositories too. The Okta and OPA section
creates nothing: it checks the OPA workload connection and role and the
Okta API services app, and turns each check that fails into its step of
the guide, so a team sees exactly what its admins still have to do.

### 1.9 The configuration repository, from scratch

```sh
cs-image-system init-config my-config                          # standard-aws, the default
cs-image-system init-config my-config --from standard-gce
cs-image-system init-config my-config --from complete
cs-image-system init-config my-config --from standard-aws-posix   # AWS, people as POSIX accounts, no Okta
cs-image-system init-config my-config --from standard-docker      # a docker host, people as POSIX accounts, no cloud
```

Start from a starter tree; do not write from nothing. There are five
starters, and three ways to get one, each giving the same tree (the box
above is the second way):

1. **On GitHub, "Use this template"** on the starter's template
   repository. Each is generated from its starter with every final
   release, takes no pull requests, and says so in its
   README's first lines; its `.csis-version` names the release:
   [cs-image-system-starter-standard-aws](https://github.com/infrastructurebuilder/cs-image-system-starter-standard-aws)
   (the default),
   [cs-image-system-starter-standard-gce](https://github.com/infrastructurebuilder/cs-image-system-starter-standard-gce),
   [cs-image-system-starter-complete](https://github.com/infrastructurebuilder/cs-image-system-starter-complete)
   [cs-image-system-starter-standard-aws-posix](https://github.com/infrastructurebuilder/cs-image-system-starter-standard-aws-posix)
   and
   [cs-image-system-starter-standard-docker](https://github.com/infrastructurebuilder/cs-image-system-starter-standard-docker).
   Your copy is a repository of its own from the first minute; clone it
   and go on below.
2. **From the release, `init-config`** (the commands above), which needs
   no GitHub and is always the release you installed.
3. **A copy of `docs/examples/<name>`** from the system repository works
   too, but it carries no `.csis-version` and its links point into that
   repository: prefer the other two.

`init-config` writes into the tree's `tfmodules/` the modules of the
plugins that are installed, so make `standard-aws`, `standard-aws-posix`
or `complete`, which declare the AWS family, from an install that
carries the `[aws]` extra, and `standard-gce` or `complete`, which
declare the Google Cloud family, from an install that carries the
`[gcloud]` extra (section 1.1); the template repositories already carry
those modules.

A destination that is empty, or a fresh clone holding only `.git` (the
usual order: create the repository on GitHub, clone it, write into the
clone), takes the whole starter; a directory that already holds a
configuration takes only the release-owned parts (below); any other
directory is refused by name and nothing is written, so the command
typed in the wrong place cannot replace that place's files.
[docs/examples/standard-aws/](examples/standard-aws/README.md) is the
smallest repository that works on the AWS plugin set, one of everything,
every value you must replace an obvious `REPLACE-ME` and every line that
is a decision commented; [docs/examples/standard-gce/](examples/standard-gce/README.md)
is the same for GCE; [docs/examples/standard-aws-posix/](examples/standard-aws-posix/README.md)
is `standard-aws` with no Okta: its people are POSIX accounts on the machines
(the posix identity plugin), and CI's login proof uses a key;
[docs/examples/standard-docker/](examples/standard-docker/README.md)
is the same identity on the docker runtime: no cloud, no account,
state in a local directory, containers for machines, and no login proof,
because a container runs no sshd;
[docs/examples/complete/](examples/complete/README.md)
has every plugin, every field and every variation, and is where to look
when the reference manual's table needs a living example. Those
directories are the source the release is built from: all five load and
validate in the system's tests, the built wheel is held to them byte for
byte, and their `Justfile`, workflow, hook and modules are the release's,
so a tree written by `init-config` cannot drift from the system that wrote
it. `.csis-version` in the written tree names that release, and the
starter's Markdown links that lead out of it -- into the system
repository's documents, or to another starter -- point at that
release's tag on GitHub, since a relative one would point nowhere in a
repository of its own (a template repository's do the same).

`just take <version>` does the whole procedure of moving a tree onto a
release in one command, on `develop`, in this order:

1. **The guard.** The checkout is on `develop` and the tree is clean,
   and `develop` is fast-forwarded from `origin/main` (refused if it
   cannot be). A take that already finished (`HEAD` pins the version
   and `develop` is level with `origin/develop`) says the version is
   already taken and exits 0 here, having changed nothing, so running
   the same command twice is harmless; with `main`, when `origin/main`
   does not hold it yet, it names the push instead and exits 1.
2. **The before-tag**, for a final version only (no `.dev`): the tag
   `v<version>-before` on `HEAD`, annotated and pushed, so the tree as
   it stood before the release has a name. A tag that already marks
   `HEAD` (a second run after a stop) is said and passed; one that marks
   another commit is refused before anything else happens. A
   development version gets no tag.
3. **The install.** The release is installed as the uv tool (`uv tool
   install --force`, with the extras `just extras` names, in the install
   form of section 1.1 for every version, since every release is on
   TestPyPI until 1.0), and every later step of the take runs by that
   binary, found through `uv tool dir --bin`, whatever `CSIS` names. A
   committing run is held to exactly that release from an index
   (section 1.1), so a `CSIS` that points at a system checkout's venv
   does not stand in the way: `CSIS` stays what the tree's other recipes
   use. A release is many packages on the index, and in the first
   minutes after its upload the index can list one before it serves
   another the release pins, so an install that fails is tried again
   every thirty seconds for up to ten minutes (an install changes
   nothing until it succeeds; `TAKE_INSTALL_INTERVAL`, in seconds, and
   `TAKE_INSTALL_MINUTES` change both), each failed try after the
   first saying the installer's last line, the package it still cannot
   fetch. When it gives up, the take refuses with the installer's last
   lines, its reason, and nothing is changed. This is the recipe of the
   first release after specification 015; a tree runs the take of the
   release it is on, so the take that brings it still runs the one before
   ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)).
4. **The sessions.** `just preflight`, by that binary. A session absent
   or lapsed refuses the take before anything changes, and preflight's
   own line names the command that renews it (the login itself, in a
   browser, stays yours).
5. **What the release changed.** `init-config . --changes-since <the
   previous release's starters> --porcelain` lists one entry per line,
   `<class> <path>`: `refresh` (the release changed it and your copy is
   still the previous release's own; a workflow with only your values
   in it counts), `edited` (the release changed it and you edited it
   too) and `added` (new in the release). A terraform module is ONE
   entry, `tfmodules/<module>/`, judged by its stamp, not by its text:
   a copy nobody edited since it was written is `refresh`, an edited
   copy is `edited`. Anything `edited` **stops the take**, naming those
   entries alone. Otherwise the take runs `init-config . --force`
   itself, keeps exactly what was listed (anything else `--force`
   touched goes back to `HEAD`, so a file the release did not change
   keeps your text), and prints each entry with its class.
6. **The pin, init, validate, the commit.** `.csis-version`, `just
   init` and `just validate` (as the tree runs them, by the installed
   binary), and one commit whose subject is `Take 0.1.8` alone and
   whose body names what was refreshed and added, one line per class
   (`refreshed: Justfile, .gitignore`, `added: CI_SETUP.md`), so a
   release that refreshed eight modules still has a short subject.
7. **The record.** `just record` by the same binary: the emission and
   meta-state of the new pin, committed when they moved, so the push
   arrives with the record CI's drift check looks for.
8. **One push of `develop`**, carrying both commits. `just take
   <version> main` then pushes `develop` to `main` as well
   (`git push origin develop:main`) and says that `main` performs: its
   CI bakes and applies under the write role. Without `main`, `take`
   never pushes `main`.

When the take stops on `edited` entries, read the release's version
beside yours and refresh by hand: `cs-image-system init-config .
--force` keeps your values where the release has `REPLACE-ME`; an
edited module is kept by naming it under `config: module_sources`, or
deleted to take the release's. Read `git diff`, then `just take
<version> patched` (or `patched main`): `patched` skips the listing and
commits what you refreshed. Any other word after the version is
refused before anything changes.

What a failure leaves. Up to the commit, a failure (`init-config
--force`, `just init`, `just validate`: a cloud API that answered 503,
say) puts the tree back as `HEAD` has it, `.csis-version` included,
read from `HEAD` because `--force` has moved the tree's copy; the line
says so, and the same command simply runs again. With `patched` only
the pin goes back, and your refresh stays. A refusal after the
before-tag says the tag is the one thing that changed, and the second
run finds it. A record that fails leaves the "Take" commit on `develop`,
unpushed, with whatever the record wrote uncommitted, and the line says
how to finish: the record by the installed binary
(`CSIS="$(uv tool dir --bin)/cs-image-system" just record`), then `git
push origin develop`.

**The first take onto the release that brings this recipe is still the
old walk.** A tree runs the `take` of the release it is ON, and gets the
new recipe only by refreshing its `Justfile` at that take. So that one
take is the previous recipe's: the tag `v<version>-before` by hand for a
final version; `uv tool install --force "cs-image-system[$(just
extras)]==<version>"` by hand when `CSIS` is set (the old recipe
installs only without it; for a release after 0.1.12 the line needs the
index options of section 1.1, or uv does not find it); the stop on the listing, the refresh by hand
and `just take <version> patched`; then `CSIS="$HOME/.local/bin/cs-image-system"
just record`, `git push origin develop` and, when `main` should perform,
`git push origin develop:main`. Every take after it is the one command
above.

Run `init-config` again, in the repository, after upgrading the release:
into a tree that already holds a configuration it writes only the parts
the release owns (the `Justfile`, the workflow, the hook, `.gitignore`,
`tfmodules/`, `.csis-version`) and never a line of the YAML; a
release-owned file you changed is refused by name until you pass
`--force`. The modules under `tfmodules/` are refreshed by their
stamps: a copy you did not edit takes the new release's, a copy you
edited is kept and named, and `--force` does not overwrite it (name the
module under `config: module_sources` to keep your version for good,
or delete the copy to take the release's); a module named under
`module_sources` is never written.

Then, in the written tree:

1. `git init -b develop` (git's own default branch is `master`, and
   this page and CI_SETUP expect `develop` and `main`; `main` does not
   exist until the first push of it, [CI_SETUP.md](examples/_skeleton/CI_SETUP.md),
   section 3.8), `just init` (the hook, the plugin cache, and a line naming
   the release it found, `init: cs-image-system <version> ready against
   <root>`; a release of 0.1.3 or before has no `--version`, and the line
   gives the bare name), and a first commit of the tree as it stands. From a
   template, the clone already holds `main` with that first commit:
   `git switch -c develop` instead of `git init`, then `just init`.
2. **The identity.** Make your own age key pair:

   ```sh
   age-keygen -o ~/.config/cs-image-system/age/<you>.age-identity   # prints the public key, age1...
   ```

   Put that public key in `cfg/_config.yml` `encryption.recipients` in
   place of the test recipient (one line per holder; CI's own identity is
   a second one, section 1.8), then re-encrypt every value to the new
   recipients with the TEST identity, which is the one that can still
   read them:

   ```sh
   CSIS_CONFIG_IDENTITY=.age-identity just cli reencrypt
   export CSIS_CONFIG_IDENTITY=~/.config/cs-image-system/age/<you>.age-identity   # and into .envrc
   just validate
   ```

   Then take the test identity out: `git rm .age-identity
   .age-recipient`, drop the `path:.age-identity` line from
   `public_safe.allow` in `cfg/_config.yml`, and reword the comments
   there and in `groups/` that call the recipient the TEST one. From here
   the tree opens only to your keys, and the starter's key can never open
   it again.
3. **`cfg/`**, file by file ([CONFIGURATION.md](CONFIGURATION.md),
   section 1, is the load order): `_config.yml` (every `apply_*` flag
   `false` to begin with, `public_safe.allow`, `admin_public_keys`,
   `preflight.expected_run_minutes`, `require_released_builds`,
   `require_image_tests`); `executables.yml` (the tools and floors above);
   `runtime-builders.yml` (one entry per cloud context: profile, region,
   VPC, subnets, security groups; ids are configuration, never code);
   `state-backends.yml` (the bucket and prefix; every root resolves its
   backend own, then its runtime's, then the default, and `validate`
   refuses two roots that would share a location); the builder files,
   each entry marked `is_default` where a collection may omit `type`.
4. **The collections**: `groups/` (users, then groups), `storages/`,
   `images/`, `instances/`. `meta-state/` is the system's and is written
   by runs; the one file a person touches there is `aliases.txt`, and
   only by appending names to it.
5. **The workflow**: replace every `REPLACE-ME` in
   `.github/workflows/ci.yml`, set the repository secrets it names, and
   push. The `verify` job is green on a tree that is public-safe; the
   others report SKIPPED until their secrets exist.

## 2. The first run

```sh
just validate                 # every rule; exit 1 on any failure, nothing generated
just dry                      # a DRY run of every lifecycle: generates, plans nothing against remote state
```

Read what it wrote. `generated/<lifecycle>/run-<lifecycle>.sh` is exactly
what a real run would execute, in order, reviewable line by line;
`generated/run-summary.json` says what was requested, what would apply,
and why each image would or would not bake (`bake_plan`);
`generated/state-report.json` is the state query that ran first. A dry run
never touches remote state and never burns anything: no alias is drawn,
no pin moves, no launch is recorded. Commit `generated/` and `meta-state/`
with the tree: the emission is part of the repository, reviewable in every
pull request.

A real run is `just run <lifecycles>`: it does exactly what the dry run's
scripts showed, gated. Each terraform root plans to a file, the gate
refuses any destroy no operation sanctioned, `apply-check` re-reads the
flag at execution, and only then applies; the run commits its records and
emission, and you push. The terraform commands run in a private mirror of
the emission, `_private/<lifecycle>/<root>/`, where the ciphertext is
opened; the mirror is never committed. The run loads your configuration
once: the deferred script lines that are the system's own commands
(`gate-plan`, `apply-check`, `release --declared`, ...) execute inside the
running process over that one load, while a script you run by hand
executes each such line as a command of its own. Read
[OPERATIONS.md](OPERATIONS.md), "What a run is" and "The apply gate".

## 3. Making things

Each thing is a declaration, a run of its lifecycle with the apply
allowed, and a record afterwards. The rhythm is always the same: declare,
`just validate`, `just dry`, read the script, `just run`, push, `just
state-query --strict`.

Names are yours to choose, with one rule the load enforces: `default`,
`self`, `none`, the empty string and null are reserved, in any case,
because each means "not set" wherever a value is read. Nothing may be
named after one, and no alias may be one; the refusal names the file,
the entry and the word. The same words written as a VALUE are a
different thing: `type: default` asks for the builder marked
`is_default`, while a reference written `none` names nothing and
`validate` says what to write instead. A few fields give `none` a
meaning of their own and say so where they are described
(`update: {policy: none}`, `--only none`).
[CONFIGURATION.md](CONFIGURATION.md) 1.2 is the whole rule.

### 3.1 A group and its access

Declare users and the group in `groups/` ([CONFIGURATION.md](CONFIGURATION.md),
section 11): `members` may log in, `admins` may log in with sudo, and the
root group's admins are merged into every group's. A declared person's
username is committed in clear: it is what OPA, the identity roots and
the records carry, and a marker on it in the roster hides nothing (the
e-mail domain and the personal names are what the markers hide). In a
public configuration repository, declare a person knowing that:
usernames are public by decision ([CONFIGURATION.md](CONFIGURATION.md),
section 13, "What a marker protects"). Run the identity
lifecycle with `apply_identity: true` (a convergent flag, safe to leave
on: it applies only what the YAML says, and the gate refuses destroys):

```sh
just run identity
```

What appears in OPA per group: `<g>_user` and `<g>_admin`, a resource
group delegated to the admins, a login project, two security policies
scoped to servers labelled `sftd.tx.group=<g>`, the project's enrollment
token, and, with the workload objects named, a CI login policy that copies
the user policy with the workload role as its only principal. The record
is `meta-state/identity.yaml`, and the state query then reports members,
admins, the gid, the token's liveness and the CI policy per group. A
membership removed from the YAML is removed from OPA by the next real
identity run: the plan shows the destroy and the gate sees it. A
membership removed in OPA first is pruned from terraform state by the
runner itself, after a backup, so the plan does not trip on it (section
4, "Who may log in").

**The group on its machines.** OPA lets a member in; it does not make
the group exist on the machine. Every `okta-tf` group builder therefore
names, in `posix:`, a group builder of `type: posix` that does
([CONFIGURATION.md](CONFIGURATION.md), 9.2). With one named, each
applying instance run (`just cloud-launch <runtime>`) creates every
group on its running machines with OPA's gid and writes its member list
under `/etc/csis/groups/`, and a PAM hook -- baked into the image and
installed again by that run -- adds each listed member to the group at
every login. The hook is needed because OPA's agent makes an account
only when someone logs in and drops its groups when it deletes it, so a
membership written once would not last. Afterwards `getent group <g>`
answers on the machine, the group's storage subtrees show its name
rather than a bare number, and a member's `id` carries it.
`posix: none` keeps all of that off, and `validate` notes what it
keeps off. A machine that is switched off waits for a run that finds
it running.

**A group without Okta.** A group whose builder is itself `type: posix`
lives on its machines alone ([CONFIGURATION.md](CONFIGURATION.md),
11.5 and 11.6; the starter `standard-aws-posix` is a whole tree of
them). Each member is a user of a `type: posix` user builder with its
`public_keys:`. The group may declare its `gid:` and each user its
`uid:` (at least 1024); one that declares none is given the lowest free
id of its builder's `id_pool` (3000 to 59999 unless the builder says
otherwise), and a user and its private group draw one id between them.
Either way the id is recorded in `meta-state/ids.yaml` by the first
applying run or `just record`, and from then on it is the same on every
machine and never changes, because shared storage is owned by number; a
plain `just dry` shows the ids it would give and records nothing. A
posix name that an Okta user or group also holds takes Okta's id: it is
the same account on the machine. The whole rule, with what happens to a
removed name's id, is in [OPERATIONS.md, "Ids are recorded once"](OPERATIONS.md#ids-are-recorded-once). The group is baked into its
images with its gid, and after each applying instance run the users,
their private groups, their keys and the admins' sudo are made true on
every running machine. One name with two ids, or two names with one id,
is refused at `validate`; a machine where the name already stands with
a different id stops the run there and names both ids. Nothing is ever
deleted on a machine: an account removed from the YAML stays until it
is removed by hand, and a group the system once managed stays in the
YAML, marked `unmanaged: true`, when it is retired (section 4).

**The proof user.** `just ci-login-proof <instance>` proves a posix
group's access by logging in as its proof user: a member declared
`is_service_account: true`, with a uid (declared, or drawn from the
pool) and one public key made for
it alone, whose private half reaches the proof as `CSIS_PROOF_SSH_KEY`
(the key itself, or a path to it; in CI a repository secret,
[CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.7). The
login is real ssh through the runtime's session tunnel -- SSM's
`AWS-StartSSHSession` on AWS, an IAP tunnel on GCE -- so no machine
needs a public address, and the proof passes only when the group is
among the account's groups. The proof holds on a posix-only AlmaLinux
10 machine in a private subnet, which is the shape of the
`standard-aws-posix` starter.

**A person's own login to a posix machine** is the same ssh, with their
own key, which no recipe makes for them:

```sh
id=$(aws ec2 describe-instances --filters "Name=tag:Name,Values=<instance>" "Name=instance-state-name,Values=running" --query 'Reservations[].Instances[].InstanceId' --output text)
ssh -i ~/.ssh/<key> -o ProxyCommand="aws ssm start-session --target $id --document-name AWS-StartSSHSession --parameters portNumber=%p --region <region> --profile <profile>" <username>@$id
```

The instance id is also in `meta-state/instance-state.yaml`. The host
key is the machine's, new on every generation: accept it, or keep a
known-hosts file per machine. On GCE the tunnel is `gcloud compute ssh
<instance> --tunnel-through-iap` with the same key. An Okta group's
people log in with `sft ssh <name>` instead (section 3.5).

### 3.2 A storage

Declare it in `storages/` with its type (EBS, EFS, S3 on AWS; a persistent
disk, GCS or Filestore on GCE), size or tier, the groups allowed, the
share mode, and optionally a data `lifecycle` and builder `variables`.
**A storage exists exactly as long as it is declared.** Run:

```sh
just run storage                # apply_storage: true in cfg/_config.yml
```

An EBS volume is bound to one availability zone and, with
`attachment_cardinality: single`, to one instance at a time; the runtime's
default subnet decides where instances land, and validation refuses a
combination that cannot attach. The records are `meta-state/storage.yaml`
(what was declared) and `meta-state/storage-state.yaml` (every transition,
with tombstones). Read [OPERATIONS.md](OPERATIONS.md), "Storages",
for archive, restore, detach and the tombstone rules.

### 3.3 A base image

An OS builder in `cfg/os-builders.yml` names the vendor image by owner and
filters, its family, whether to update it, the admin user's public keys,
and the identity and storage types it must be prepared for (the OPA agent
and the EFS and S3 tooling ride on those declarations). It bakes when it
has no build, when its inputs' fingerprint changes, when its update
refresh is due, or when forced:

```sh
just cloud-bake <runtime>       # the bakes that are due on that runtime; preflight first
```

The build lands in `meta-state/lineage.yaml` with its fingerprint and
tags, and the cloud image carries the same tags, so the state query can
tell a recorded image from a foreign one. Read
[OPERATIONS.md](OPERATIONS.md), "When an image bakes". A build is
named `<prefix>-<timestamp>`; the prefix is `output_image_name` where the
tree declares it (the OS builder, its runtime entry, or an image's
entry), else `<OS builder>-<runtime>` for a base and `<image>-<image
builder>` for an instance image, and `validate` refuses a prefix another
image's begins ([OPERATIONS.md](OPERATIONS.md), "How an image is
named").

### 3.4 An instance image

Declare it in `images/`: `source_image` (a base image, or another instance
image), `group` (its owner: that group's members get access),
`parent_policy` (`pinned`, or `follow` to re-bake when the parent moves),
`modifications` (ansible playbooks, or bash `script`, `scripts` and
`ensure`), `tests` (in-bake: `packages`, `commands`, `users`),
`tests.post_bake` (the same proof again on a launched machine, plus
`mounts`), and `release: {model: <name>}`. Prove the modifications
offline first, then bake:

```sh
just test-mods --strict         # every modification twice in a container: apply, then idempotence
just cloud-perform <runtime>    # the due bakes, the declared releases and retention, on that runtime
```

The in-bake tests fail the bake; a build is recorded only on success,
and when one bake of a run fails, the bakes that completed before it
are still recorded ([OPERATIONS.md](OPERATIONS.md), "When a bake
fails"). The release lifecycle records the build as the model's
current release only once its post-bake tests have passed on a
launched machine, which for a brand-new image means launching an
instance of it first. Read [OPERATIONS.md](OPERATIONS.md),
"Post-bake tests and releases".

### 3.5 An instance

Declare it in `instances/`: `image`, `machine_type`, `storages` with mount
points, tags, and either nothing (a durable machine that stands) or
`ephemeral: true` (launched, verified and torn down in one run, with
`on_failure` and `teardown_after` policies). Launch it:

```sh
just cloud-launch <runtime>     # instance-image alone, no re-bake, the runtime's roots allowed to apply
```

What a launch does: the machine boots as `<name>-001` (the first
generation of that name; a replacement later is `-002`), sets its
hostname, mounts its storages, records its launch parameters (immutable
from now on) in `meta-state/launch-params.yaml`, opens generation 1 in
`meta-state/instance-state.yaml`, and is registered under its hostname
in its group's server registry. For an Okta group the registry is OPA's:
the machine enrolls there itself, with the project's token. For a posix
group the run registers it in `meta-state/servers.yaml`, one entry per
machine, from the runtime's report of it. Either way one name is one
machine: a later launch of another machine under a registered name is
refused ([OPERATIONS.md](OPERATIONS.md#a-canonical-hostname-is-claimed-once)).
Then it gets its names: the bare declared name and the provider's
`ip-...` label as aliases, and a memorable name from
`meta-state/aliases.txt` if the pool has one (the pool's line is
commented out with what took it and when). On an Okta group's machine
the aliases are written into its agent's configuration; on a posix
group's they are recorded in its registry entry, and nothing runs on the
machine for them. Then:

```sh
just cloud-verify <runtime> <name>       # startup scripts, booted image, mounts, the post-bake tests; recorded
just ci-login-proof <name>               # sft ssh by name through the policy; recorded
```

Those are the system's logins. Yours: `sft ssh <name>` for an Okta
group's machine; for a posix group's, the ssh line in section 3.1 with
your own key.

**A VERIFICATION SWITCHES A STOPPED MACHINE ON.** If you have switched
a machine off, `just cloud-verify` (and a post-bake test) STARTS it,
does its work and stops it again, and says so in its log both times
(`... is STOPPED (switched off; not drift); STARTING it because
verifying instance ...`, then `... stopping it again, which is how it
was found`). You pay for that boot, and every startup script runs
again. Nothing else starts a machine: not the state query, which only
notes that it is off; not a launch run; and not `just ci-login-proof`,
which says `SKIPPED` and proves nothing while the machine is off. If
the system cannot stop the machine again it says `ERROR`, names it,
and the machine is then RUNNING: stop it by hand. A runtime that
cannot start machines skips the verification instead. This is
deliberate ([OPERATIONS.md](OPERATIONS.md), "Starting a machine is
a bounded exception"). It has surprised its own operator, and it is
kept by decision; the decision is reviewed every month until February
2027 (the item under "Monthly General Items" in
[REMINDERS.md](../REMINDERS.md)). If you do not want a machine booted,
do not verify it while it is off.

A durable instance's FIRST launch of a brand-new image is the one case
where `require_released_builds: true` and `release` pull against each
other, since the proof can only run on the machine itself: the release
grace admits the series head while its own proof is under way, so the
sequence is launch, verify, then `just run release`, with the flag left
on. Read [OPERATIONS.md](OPERATIONS.md), "A model image, end to end:
the second release".

### 3.6 A second cloud

A tree made from `standard-aws` or `standard-gce` has one cloud; adding
the other is ten declarations. In load order: the cloud's tool in
`cfg/executables.yml` (`gcloud`, or `aws`); a runtime in
`cfg/runtime-builders.yml` (`type: gcloud` with project and zone, or
`type: aws` with profile and region; its session mechanism); a state
backend in `cfg/state-backends.yml` only if the new cloud's roots keep
their state somewhere else (they may keep it in the first cloud's
bucket, as the reference deployment's do); an image builder (`packer`,
bound to the new runtime), an instance builder (`tofu-gce` or `tofu-aws`) and a
storage builder (`gcp-pd` or `aws-ebs`) in their `cfg/` files, each
bound to the new runtime; on the base, a second source under
`os_builders[].runtimes[]` for the new runtime, and the new storage type
in `storage_types`; on each image that should exist there, a second
`runtimes[]` entry (a bake per runtime); a storage and an instance
declared on the new runtime (`runtime:` and the `type:` of its
builder). Then the extra the new cloud's plugins come with (`just extras`
reads it from the new `type:` words, and `just take` installs it; for GCE
that is `[gcloud]`, the Google Cloud family from its own repository, and
for AWS `[aws]`, the AWS family from its own repository, section 1.1),
the credentials of section 1.3 or 1.4, CI's secrets for
the cloud ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.3 or 3.4,
and the bootstrap's section for it), and, for GCE, the runner service
account's address allowed through `public_safe.allow`
(`".iam.gserviceaccount.com"`), which the hook otherwise reads as an
email. Two things to expect: a storage type added for the new cloud
re-bakes nothing on the old one (a bake takes only the types whose
builder lives on its runtime), while a field every
runtime shares (`admin_user`, the keys, `update`) still re-bakes the base
everywhere; and `validate` names each declaration the new runtime still
lacks, so declare, validate, and read what it says until it is quiet.
`complete` has every one of these declared, both clouds at once, as a
living example.

**A container host is the third kind.** A docker runtime is added to a
tree the same way (a tool, a runtime, an image builder, an instance
builder, a storage builder, a second source on the base, a bake per image,
a storage and an instance on it), with these differences: the tools are
`docker` and `tofu`; the runtime names no region, subnet or account, only
the daemon (section 1.4a), the limits of its `machine_types` and a network
by name; the builders are `packer` (bound to the docker runtime),
`tofu-docker` and `tf-docker-volume`; a base lists the storage type `volume`; the state is a
`local` backend unless you declare another; and an image's group must be a
`posix` one, since OPA's agent needs an init system a container lacks. The
bootstrap's `docker` section reads the runtime and asks whether CI can
reach it ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), 3.4a).
`complete` declares one beside its two clouds.

**Two trees in one project or account.** Everything the system makes
carries the configuration's id, `csis_config`, so a second tree that
shares your project or account is not in your way: the state query and
`cloud-empty` count your things alone and say how many of the other
tree's they left alone, and a lookup by name takes yours, never theirs.
A thing made before the system labelled what it makes carries no id
yet and is listed as `(no csis_config)` until `just cloud-relabel
<runtime> no` gives it one, in place, nothing replaced. Two trees that
declare the same storage name
on one cloud still collide where the cloud's names are unique (a GCE
disk in one zone, a bucket); the query then says `a persistent disk of
that name belongs to configuration '<id>'`, and ours is absent.

### 3.7 An OS from a new vendor

Where a base image's vendor image comes from is a catalog, not a hand-typed
filter (CONFIGURATION 5a). The release ships one entry per family the
plugins serve, per runtime type, written in the system's own query
vocabulary; each runtime translates it. An OS builder names its family and
version and bakes from the catalog's block for its runtime, so the one
decision in `cfg/os-builders.yml` is the family, which says what the image
IS: `family: alma-linux` bakes AlmaLinux, is treated as `rhel` everywhere
(the type, the bake user, the agent, the tests), and is tested locally on
`almalinux:10`.

When the release's catalog has no block for a family on a runtime,
`validate` says so by name and the run stops before anything is asked of
the cloud. Add the block to this tree's `cfg/image-sources.yml`, in the
system's words:

```yaml
image_sources:
  - family: ubuntu
    versions: ["24"]
    sources:
      gcloud:
        publisher: ["ubuntu-os-cloud"]
        family: "ubuntu-2404-lts-amd64"
```

A family of your own (`rhel-from-ops`, `is: rhel`) goes the same way, with
its own query and no `type` on the OS builder. Then:

```sh
just cli validate                      # one line per OS builder and runtime: the query in both vocabularies
just cli --no-dry-run run base-image   # the first bake from it
```

Read the `image source:` lines before the bake: they are exactly what the
runtime will ask, in its own words. A key a runtime cannot translate is
refused there, naming the key and the keys it does translate; a cloud
particular the vocabulary does not name goes under `native:`. To narrow
the release's block for one tree, write only the key you change on the OS
builder or its runtime entry (`query: {name: "..."}`); it lands on the
catalog's value and the rest stays.

## 4. Changing things

Every change is a change to the YAML, then a run. The procedures are in
[OPERATIONS.md](OPERATIONS.md), "Procedures" and the sections named
below; this is the order a person meets them.

| Change | Do | Then |
| --- | --- | --- |
| A modification, a test or a package on an image | edit `images/`, `just test-mods --strict`, commit | the bake is due: `just cloud-perform <runtime>` bakes the new build. A durable instance then takes it in ONE command, `just cloud-upgrade <runtime> <instance>`: pin, gated replace, proof on the new machine, release, names, with `require_released_builds` left true throughout. "A model image, end to end: the second release" |
| The base an image is built from | `parent_policy: follow` re-bakes on its own when the base moves; `pinned` waits for `just cli upgrade image <image>` | then as above |
| The build an instance runs | `just cli upgrade instance <name> [--to <build>]`, or the `cloud-upgrade` recipe above | `just cloud-launch <runtime>`: the plan carries one `-replace`, the gate whitelists it and the volume attachments; the new machine is the next generation with the next number, the old registration is retired, the names come back once it enrolls (an Okta group's machine) or in the same run, in its registry entry (a posix group's) |
| The size of a standing machine | edit `machine_type`; `just validate` passes (the one launch parameter that may change in place) | `just cloud-launch <runtime>`: `0 to add, 1 to change, 0 to destroy`, the provider stops, changes and starts the SAME machine; the ledger records a `resized` event on the open generation. "Resizing a durable instance in place" |
| The machine itself, from nothing, same image | `just cloud-decommission <runtime> <name>` (the gate whitelists exactly that instance), then nothing to edit | `just cloud-launch <runtime>`: the next generation, `<name>-NNN`, a new alias, the pin first-bound to the series head again; every declared storage comes back with its data. "Replacing a durable instance: decommission and redeclare" |
| Which storage an instance mounts | decommission first (a mount move on a launched instance is refused), then change the `name` under `storages`, declare the new storage if it is new, `just run storage` | `just cloud-launch <runtime>`: the new machine mounts exactly what its declaration names; the storage it left keeps its data until its entry is deleted. OPERATIONS "Storages", "Moving a mount is a replacement" |
| A storage's size or type on EBS | declare what exists, or intend a replacement | `volume_type` and `size` force replacement |
| Detach a storage from a launched instance | remove it from the instance's `storages` | the run unmounts on the machine first and refuses the plan without the receipt; adding it back is a replacement |
| Archive, restore, destroy a storage | `state: archived` (EBS and pd only), `active` again, `destroyed`, or delete the entry | each goes through the gate; tombstones stay in `storage-state.yaml` |
| Who may log in | edit `members` or `admins` | `just run identity`. A removal OPA still holds is a destroy the plan shows. A membership already gone from OPA (removed in the console, or a roster conformed to OPA by hand) is pruned from terraform state by the runner's `prune-attachments` step, after a backup to `_private/state-backups/`, so the provider's refresh error never blocks the plan |
| Who is in a group on its machines | edit `members` or `admins`; beside Okta, `just run identity` first, as above | the next applying instance run, `just cloud-launch <runtime>`, rewrites the member list on every running machine (beside Okta) or makes the accounts, keys and sudo true (a posix group). Beside Okta a member added joins at their next login after that run, and one removed is taken out of the group if their account stands then. Never a re-bake, and nothing is deleted: an account dropped from the YAML stays on the machine. Section 3.1; OPERATIONS "Identity" |
| Stop managing a group | `unmanaged: true` | released from state, never destroyed; deleting the entry is a validation failure. The identity run's pre-plan step decides it from what the state holds when it runs, so a dry run or a `just record` made first changes nothing: look, then run (why that order is safe: [INCIDENTS.md](INCIDENTS.md#a-dry-run-spent-a-groups-release)). A retired posix group stays the same way, and needs no members; its gid stays claimed by the name |
| Decommission an instance | delete the entry, or `just cli --undeclare instance:<name> run instance-image --only none --apply-runtime <runtime> --commit` for one run | the gate whitelists exactly its destroy; the launch record and pin are forgotten, and its registration is retired from its group's server registry (OPA's for an Okta group, `meta-state/servers.yaml` for a posix group; a retirement that fails is an ERROR saying how to do it by hand); its users' and groups' ids stay recorded; the pool name it took stays spent |
| Rotate the admin key | add the new key, bake, upgrade every instance, remove the old key, repeat | "Rotate the admin key" |
| Move a root's state | change `state_configuration`, `just cli --no-dry-run run <lifecycle> --migrate-state <root>` | backs up, copies, accepts only a clean plan at the new location, records the move |
| Adopt something made by hand | `just cli state import`; for memberships, `tofu import` then a no-op apply | "Adopt out-of-band group membership". An adopted image counts as current when its tagged fingerprint matches today's inputs, so it is not baked again; it carries no in-bake record, so the release grace does not cover it |
| Upgrade the system | `just take <version>` (guard, before-tag, install, sessions, refresh what is safe, init, validate, commit, record, push `develop`; `main` pushes `main` too); or, by hand, install the new release in the install form of section 1.1 (`uv tool upgrade` does not move a pinned install, and takes PyPI's 0.1.12 for an unpinned one), or bump the pin and `uv lock` beside a pyproject that depends on it, and `.csis-version` for CI | `just validate`, `just dry`, and read the diff of `generated/`: an emission change is what a system upgrade looks like. A release that asks something of the tree is refused by `validate` until it is given: make the change in the same commit (section 1.1) |

Three habits keep changes safe. Dry-run first and read the script: a dry
run regenerates and lists the commands the real run will execute -- it
does NOT plan against the cloud (no state is touched in a dry run), so
what you read is the command list (`--allow-destroy` on the gate line
means a destroy is intended) and the emission and records the dry run
commits; the plan itself appears in the real run's log, where the runner
prints tofu's `Plan:` line, the gate's verdict and the apply summary, and
the gate -- not the dry run -- is what refuses a destroy nothing
whitelisted. Never edit a launched instance's declaration expecting an
in-place change, with two exceptions the system makes for you: removing
a storage (a detach) and changing `machine_type` (a resize of the same
machine); everything else is immutable, and the system will tell you so
and name the way, a replacement or a detach. And after any applying
`cloud-*` run, `just record` before you push: the applying run committed
the script it executed, and a recording run restores the resting
emission with the journal's closing entry (CI's `config-drift` ignores
the apply-only lines, so this is tidiness, not a requirement). Between a
decommission and its relaunch push `develop`
only -- a push to `main` would have the `perform` job launch the new
machine from CI.

### 4.1 Taking a configuration down

This is the order: each thing destroyed by what made it, through the
gate, and a look before every removal. Machines first: `just
cloud-decommission <runtime> <instance>` for each (its dry form `...
yes` first), then
`instances: []` committed. Images: `just cloud-dispose-images <runtime>`
(dry form first; it refuses while a machine is pinned to a build).
Storages: `state: destroyed` on each, `just dry storage` to read the
gate line, `just run storage`. Groups: `unmanaged: true` on each, `just
run identity` (section 4's row; a dry run first is safe). Then `just
record`, `just state-query --strict` with nothing declared, and push
`develop` only: never `main` again from this tree, whose `perform` would
bake what you disposed of. The instance root is still emitted, empty,
once nothing is declared on it, so that last run lets the security group
it had made for its machines go through the gate instead of leaving it
standing in the cloud and in the root's state with no run to plan it.

By hand, in this order: CI disabled (`gh workflow disable ci.yml`), because its
roles are about to go; each bootstrap root destroyed from its own state
(`tofu -chdir=generated/bootstrap plan -destroy -out=<file>`, read it,
`apply <file>`; the GCP part needs your own token as the apply did);
the state bucket last and by hand, because no state manages it and
every root's state is in it, emptied version by version (`aws s3api
list-object-versions`, `delete-objects`, then `delete-bucket`); the
OPA objects in the console, which the system never destroys: the
workload role and connection, the three security policies, the
resource group with its project, token and server records, then the
two groups; this repository taken out of the Google provider's
attribute condition; the repository's secrets deleted and the
repository archived or deleted; the GitHub token. The proof is the
picture before against the picture after: the same reads, empty, and
the reference configuration's own strict state query still clean.

## 5. What specifies, and what tests it

Every declaration that states an intent has a mechanism that proves it and
a place the verdict lands. Nothing is taken on faith.

| The declaration | Where | Proved by | The verdict lands in |
| --- | --- | --- | --- |
| `tests: packages / commands / users` on an image | `images/` | the in-bake tests compiled into the bake; a failure fails the bake | `meta-state/lineage.yaml` (a build is recorded only on success) |
| `tests.post_bake` (the same, plus `mounts`) | `images/` | `just cloud-verify` on the launched machine; `release` requires a passing record | `meta-state/image-tests.yaml`, `meta-state/verifications.yaml` |
| `modifications` (`playbooks`, `script`, `scripts`, `ensure`) | `images/` | `just test-mods --strict`: twice in a container, apply then idempotence; then the bake | `meta-state/mod-tests.yaml`; `/opt/csis/mods` on the image |
| `release: {model}` | `images/` | the release lifecycle, gated on the post-bake record | `meta-state/releases.yaml` |
| `require_released_builds`, `require_image_tests` | `cfg/_config.yml` | `validate` refuses an unreleased pin, except the series head under its own proof (the release grace, which says why it allowed or refused); `release` refuses without the record | a validation error naming what is missing; a refused release |
| `parent_policy`, `image_policy` | `images/`, `instances/` | the bake plan; the state query's `stale` | `run-summary.json` `bake_plan`; `state-report.json` |
| `ephemeral`, `on_failure`, `teardown_after` | `instances/` | launch, `verify instance`, teardown in one run | `meta-state/verifications.yaml`; the launch record forgotten |
| `storages[]` and `mount_point` | `instances/` | verify's "data disks mounted": on GCE each declared mount point's own line from the startup script on the serial console (`csis-mount: <mount point> mounted`, because a count of the kernel's mounts is satisfied by the image's own filesystems), on AWS the count under `/mnt` over SSM; an unmount receipt before a detach | `meta-state/verifications.yaml`; `unmount-receipts/` in the workspace |
| a storage's `state` and `lifecycle` | `storages/` | the storage lifecycle; the state query's `missing` and `stale` | `meta-state/storage-state.yaml`, `storage.yaml` |
| `apply_*` | `cfg/_config.yml` | `apply-check` at execution; the gate before it | `run-summary.json` `apply` |
| `members`, `admins` | `groups/` | the identity apply; the runner's prune step against OPA; the state query's membership diff; the login proof | `meta-state/identity.yaml`; `meta-state/login-proofs.yaml` |
| `workload_connection`, `workload_role` | `cfg/group-builders.yml` | the CI policy reconcile after the identity apply; the state query's `workload` record; the `perform` job's login | `meta-state/identity.yaml`; `meta-state/login-proofs.yaml` |
| the canonical hostname, the aliases, the pool | the system's | `validate` (label rules, claimed names, the pool's free lines); the state query's notes; `sft resolve` | `launch-params.yaml`, `instance-state.yaml`, `aliases.txt`; a posix group's registry entries in `servers.yaml` |
| `gid:`, `uid:`, `id_pool` | `groups/`, `cfg/group-builders.yml` | `validate`: one id per name and one name per id across every identity, the pools apart, a recorded id unchanged; the accounts script on each machine | `meta-state/ids.yaml`, written by an applying run or `just record` |
| the committed emission | `generated/` | `just config-drift`: a dry run against what is committed; minutes, nearly all of it a `tofu init` per root, each said as it happens | exit 1 with the diff |
| the records against reality | `meta-state/` | `just state-query --strict`, both clouds and the OPA API; the `live` job nightly | `generated/state-report.json` |
| that nothing published is secret | everything committed | `just public-safe`, the pre-commit hook, the commit gate, the plaintext scan of the run's own decrypted values; the `verify` job | a refusal naming the file and line |
| the tools and their floors | `cfg/executables.yml` | `validate` and every run | a validation error by name |

Read [OPERATIONS.md](OPERATIONS.md), "The state query", for the drift
classes and which are hard: `missing` when the record claims liveness;
`stale`, `changed` and `foreign` never; `unavailable:` is a provider that
could not answer and is never a claim, though the strict query refuses on
it because it cannot vouch.

## 6. When it fails

Where to look, always: the run's terminal output (keep it), then
`generated/run-summary.json` (`error`, `validation_errors`, `apply`),
`generated/state-report.json`, `meta-state/runs.yaml`, and the runner
script under `generated/<lifecycle>/`. `just cli --verbose ...` prints the
debug lines, including the HTTP status of an OPA call that failed. A
terraform command a run ran can be re-run by hand in the private mirror,
`_private/<lifecycle>/<root>/`, never in `generated/`, which carries
ciphertext. State backups the runner took before a `state rm` are under
`_private/state-backups/`. The exit codes are
[OPERATIONS.md](OPERATIONS.md), "Run outputs and exit codes". In CI,
the job summary says whether a job ran at all.

The failures below all happened in the reference deployment, and each row
says what to do. A row that tells a story links its entry in
[INCIDENTS.md](INCIDENTS.md), which holds the symptom, the cause, the fix
and the date of each. A new failure gets an entry there (newest first).
When it is a defect that blocks someone, it is fixed under a
specification in [specs/](../specs/README.md); otherwise it waits until
its code is next changed.

| Symptom | Meaning | Do |
| --- | --- | --- |
| `run --commit: REFUSED unpinned -- this tree pins cs-image-system <version> (.csis-version) and the system running is not that release installed from an index` (or the same under `lineage restamp --commit:`), exit 2, before anything is generated or, for a restamp, computed | a committing run (`just record`, `just run`, a `cloud-*` recipe that runs) or a committing `lineage restamp` was started by a command that is not the tree's pinned release: another version, or a development checkout (`CSIS` pointing at a system checkout's venv), whatever version the checkout says it is. The tree's CI installs the pin and would judge such a record BEHIND | record with the pinned release: `CSIS="$HOME/.local/bin/cs-image-system" just record`, after `just take <version>` if the tree should move; or go on deliberately with `CSIS_ALLOW_UNPINNED=1 just record` (section 1.1) |
| `init: 'cs-image-system' is not runnable` | the release is not installed, or `CSIS` names a command that does not run | install the tree's release in the install form of section 1.1 (the index options, and `"cs-image-system[$(just extras)]==<version>"` with the version `.csis-version` names: without them uv installs PyPI's 0.1.12), or `export CSIS="uv run cs-image-system"` beside a pyproject that depends on it |
| `runtime type 'gcloud' is registered by no installed plugin: install the extra: uv tool install --python 3.13 --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match 'cs-image-system[gcloud]==<the installed release>'` under `Validation failed with 1 error(s).` | the tree declares a `type:` word whose plugin comes with an extra the install left out (a bare `cs-image-system` carries no runtime and no image builder; `gcloud` is the Google Cloud family's, `aws` and `s3` the AWS family's, and `packer` the Packer image builder's, each released from its own repository and installed by its extra all the same, section 1.1) | the line's own command (it is the install form of section 1.1, at the release you have installed; a bare `uv tool install "cs-image-system[...]"` would install PyPI's 0.1.12); `just take` installs with the extras by itself |
| `preflight: a session is absent or has EXPIRED`; `Token has expired and refresh failed`; `the configuration cannot load: AWS refused the credentials (RequestExpired)` (from a real run's or `validate --online`'s networking check; a plain `validate`, a dry run and `preflight` load without a session) | the AWS portal session behind the profile ended (8h from a browser sign-in; less if the CLI token was minted mid-session); an `sso-session` profile's token lasts an hour and is judged only once it has lapsed, so a lapse mid-run is environmental, not a defect. `RequestExpired` is what temporary keys pasted into the shell or a credentials file say when they lapse, and `preflight` cannot see that coming: it reads no expiry for keys ([static keys](INCIDENTS.md#static-keys-lapsed-under-a-green-session-preflight), [the sso-session hour](INCIDENTS.md#an-sso-session-profile-was-read-as-absent-for-an-hour)) | `aws sso login --profile <profile>` for an SSO profile; FRESH keys for pasted ones (`aws sso login` does nothing for them); then re-run |
| `preflight: N session(s) present; 1 NOT JUDGED (no expiry readable: ...)` in yellow, exit 0, in place of `every session present` | a session preflight can see but not time: static keys in a profile or in the environment. Present is all it can say without a cloud call, which it makes none of by design, and it says so rather than printing a green line over keys that may already have lapsed ([INCIDENTS.md](INCIDENTS.md#static-keys-lapsed-under-a-green-session-preflight)) | nothing, if you know the keys are fresh; if the next command says `RequestExpired`, fresh keys |
| `runtime <gce> could not answer` under `unavailable:` | no Application Default Credentials, or they expired, or Google was unreachable | `gcloud auth application-default login --impersonate-service-account=...`; an `unavailable` line is not drift, but the strict query refuses on it |
| `state query storages/<pd> unavailable: ... oauth2.googleapis.com ... Read timed out` | the network to Google, not the system; `cloud-preflight` then exits 1 and the recipe stops before its first step ([INCIDENTS.md](INCIDENTS.md#the-network-to-google-timed-out-under-the-state-query)) | check `gcloud auth application-default print-access-token`; run the recipe again |
| `Validation failed with N error(s)` | a rule failed before anything was generated; each line names the file and the rule | fix the declaration; `just validate` alone re-checks in seconds |
| `unavailable: groups/<g>: HTTP 401 ...` for every group at once | the OPA API could not be asked: a lapsed key pair, or `.envrc` not sourced; it is reported as `unavailable`, never as `missing`, because an unanswered question is not an absence ([INCIDENTS.md](INCIDENTS.md#a-lapsed-opa-key-read-as-five-missing-groups)) | `source .envrc`; a real absence is one `missing [HARD]` group, from an answered 404 |
| `the configuration cannot load: Okta builder <b> is missing a key value. Expected to find environment variable TF_VAR_<team>_key ...` from `validate` or a run (the gid shim's form is `OPA credentials for team '<t>' not found in the environment`) | the `TF_VAR_<team>_key` / `_secret` pair is needed by `validate` and dry runs too, not only at apply ([the refusal](INCIDENTS.md#refusals-that-surfaced-as-tracebacks); [in CI](INCIDENTS.md#ci-was-red-for-245-runs-on-a-missing-key-pair)) | export them (`.envrc`); in CI, the secrets the workflow names |
| `no users found using search criteria: profile.login eq "x@ENC[age:..."` | a plan ran on the committed emission, where the e-mail domain is ciphertext | the system itself plans in the mirror ([INCIDENTS.md](INCIDENTS.md#the-identity-plan-ran-on-ciphertext)); by hand, run terraform under `_private/`, never `generated/` |
| `user "x" is not present within group "g"` at plan | a membership the YAML dropped and OPA already lacks is still in terraform state; the provider errors on refresh instead of dropping it | the identity runner's `prune-attachments` step removes it after a backup, and the group root's generation-time plan does not refresh ([INCIDENTS.md](INCIDENTS.md#a-stale-attachment-in-state-blocked-every-identity-plan)); if it still appears, the runner did not reach that step: read the run's output above the plan |
| `state backup for workspace '...' REFUSED: ... is not an initialised terraform root` | the backup step was started somewhere other than the root the runner initialised; nothing left state | the runner stops; report it, since the step is the system's and ran where the system put it ([INCIDENTS.md](INCIDENTS.md#a-runner-step-acted-in-the-configuration-root-and-the-backup-kept-nothing)) |
| `DESTROY NOT WHITELISTED: <address>` (gate, exit 3) | the plan destroys something no operation sanctioned | read the plan; if a decommission, detach or replacement was intended, declare it so; never widen the whitelist by hand. Several such lines under `module.group_<name>` for a group you marked `unmanaged: true` are a release from state that was not carried out before the plan: the gate was right, nothing was destroyed; take a current release and run the identity lifecycle again (why an old one plans it: [INCIDENTS.md](INCIDENTS.md#a-dry-run-spent-a-groups-release)). A replacement whitelists the instance AND its volume attachments ([INCIDENTS.md](INCIDENTS.md#the-first-live-replacement-four-traps-in-one-afternoon)) |
| `launch parameters are immutable after launch` | a launched instance's declaration changed in place | revert, or make it a replacement (`upgrade instance`), or a detach (remove the mount) |
| `instance 'x' is pinned to build ... which is not a released build (...; no grace: <reason>)` | `require_released_builds` and an unreleased pin the grace does not cover; the reason says which condition failed (not the series head, no in-bake record, a failed post-bake, or the instance neither stands on it nor is being replaced onto it) | act on the reason: move the pin, fix the build, or verify; never switch the flag off ([INCIDENTS.md](INCIDENTS.md#the-release-flag-had-to-be-switched-off-by-hand-mid-release)) |
| `upgrade: instance 'x' is already pinned to <build>` (exit 1) | the pin is already at the target, usually because `cloud-upgrade` already ran to completion | nothing to do; the recipe stops here by design |
| `release: ... no passing post-bake record` | the build has never been verified on a launched machine | verify first (an ephemeral cycle, or the standing machine after the replace) |
| `changed instance x: booted image ... != pinned build ...` | the pin moved without a replacement, or a replacement is pending (then a `note`, not drift) | `upgrade instance` then `cloud-launch`; or move the pin back |
| `CI login policy '<g>_v1_security_policy_ci' is absent` | the identity apply has not run since the workload objects were named | `just run identity` with `apply_identity` on; never hard drift ([INCIDENTS.md](INCIDENTS.md#the-first-ci-policy-reconcile-was-refused-by-hard-drift)) |
| `resource group '<g>_rg' is not what the identity module makes` (or `user policy` / `admin policy`) | someone changed the object in OPA: a hand edit, or another configuration that holds the same objects in its own tofu state ([INCIDENTS.md](INCIDENTS.md#the-reference-trees-identity-objects-were-rewritten-by-another-configuration)) | if another configuration manages them, it lets go first (`tofu state rm` there, never a destroy); then `just run identity` puts them back; never hard drift |
| `workload role '...' is not known to OPA` | the operator's object is missing; `missing`, never hard drift | [CI_SETUP.md, section 3.5, step 2](examples/_skeleton/CI_SETUP.md#35-okta-and-okta-privileged-access) ([INCIDENTS.md](INCIDENTS.md#the-first-ci-policy-reconcile-was-refused-by-hard-drift)) |
| `sft resolve ...: exit 126` with nothing on stderr | the `sft` client's session lapsed and `--quiet` forbade the browser; the registration half of the proof can already have passed ([INCIDENTS.md](INCIDENTS.md#sft-resolve-exited-126-with-nothing-on-stderr)) | `sft login`, then the proof again; as the workload, the token was missing or refused |
| `'<name>' has 2 registrations: ...` in a login proof | two servers answer to one canonical hostname | retire the stale one (a replacement does this itself); `sft ssh` would reach either ([INCIDENTS.md](INCIDENTS.md#three-registrations-of-one-hostname-in-opa-one-live)) |
| `Instance x: its registration as 'h' was NOT retired (...); a stale registration will answer to that name until you ...` (ERROR) | a decommission, replacement or ephemeral teardown could not retire the machine's entry; the forget itself happened | do what the line ends with: for an Okta group, deregister it by hand in OPA; for a posix group, remove its entry from `meta-state/servers.yaml` and commit ([OPERATIONS.md](OPERATIONS.md#a-canonical-hostname-is-claimed-once)) |
| `group g: recorded with id a, and ... declares b; a recorded id does not change` at `validate` | the YAML gives a name another id than the one recorded for it; ids never move, because storage is owned by number | put the recorded id back (it is in `meta-state/ids.yaml`), or leave the id out ([OPERATIONS.md](OPERATIONS.md#ids-are-recorded-once)) |
| `group g: ... pool 3000-59999 has no free id left; widen the pool or declare an id` at `validate` | every id of the builder's `id_pool` is held, declared or once held | widen `id_pool` (clear of every other identity's pool), or declare the id |
| `Instance x: alias 'y' SKIPPED -- already claimed by <id>` | a stale record holds the name | retire that record; the alias comes back on the next applies-on run |
| `instance <x> verified` for a machine you had switched off, with `STARTING it because verifying instance <x>` above it; `login SKIPPED for <x> (nothing proved)`; `verify <x>: SKIPPED -- the machine is STOPPED` only on a runtime that cannot start machines | someone switched the machine off: a note, not drift. **Verification STARTS it, checks it and stops it again** (section 3.5); the login proof starts nothing and is skipped | nothing, when the log ends `stopping it again`; an `ERROR` there means the machine is now RUNNING and must be stopped by hand. For the login proof, start the machine yourself and run it again ([INCIDENTS.md](INCIDENTS.md#a-stopped-machine-was-reported-as-the-provider-could-not-answer)) |
| `Instance x: not enrolled within 300s of its launch; no alias this run` | the machine booted this run and sftd had not enrolled in time | the next applies-on run gives the names back ([INCIDENTS.md](INCIDENTS.md#the-first-live-replacement-four-traps-in-one-afternoon)) |
| `Instance x: not listed in its group's server registry (group 'g'; it has not enrolled); its provider alias waits for a run that finds it listed` (INFO) | a machine launched by an earlier run is running, but no record in its group's registry carries its instance id: for an Okta group sftd never enrolled it there; for a posix group the run's registration did not happen (an ERROR or INFO line before this one says why). There is no record to judge its names beside, so nothing is written | `state query` (no `registered_as` for it under `reality.instances`); once it is registered, the next applies-on run gives the names back ([OPERATIONS.md](OPERATIONS.md#what-a-machine-answers-to)) |
| `--locked: another tofu-using command holds ...` (exit 75) | one tofu process at a time; another recipe is running | wait; remove the lock directory only if the process is gone ([INCIDENTS.md](INCIDENTS.md#a-fresh-clones-runner-failed-at-its-first-plan)) |
| `full-test: FAILED (... failed: test-mods, dry-run-all, state-query-strict ...)`, after `full-test: reference is missing -- a session of the reference configuration ... is absent or expired ...`; from a checkout before specification 003, `full-test: passed` above `SKIPPED the credential-gated legs` | a session of the reference configuration was absent, so the legs that need it could not run; the older checkout called that a pass | not a pass either way: source the shell, log in (the line names the session), then `just full-test-legs` (the legs alone); `without=reference` runs the rest on purpose and its last line says `passed WITH EXCLUSIONS` ([INCIDENTS.md](INCIDENTS.md#an-sso-session-profile-was-read-as-absent-for-an-hour)) |
| `Meta-state commit: never staging generated/.../instances.auto.tfvars` | the instance root's variable file is where it belongs and is never committed by design | nothing; a stray copy under `generated/release/` or `generated/retention/`, left by a run on an old release, is deleted by hand once ([INCIDENTS.md](INCIDENTS.md#the-release-and-retention-runs-left-a-stray-tfvars-file)) |
| `mod tests: N failed` or `not idempotent` | a modification fails, or changes something on its second run | make it idempotent: `ensure`, `unless`, `changed_when: false`; read `meta-state/mod-tests.yaml` |
| `rpm -q vim` fails on AlmaLinux 10; `dnf install amazon-efs-utils` finds nothing | the package is `vim-enhanced`; efs-utils is not in AlmaLinux's repositories | name the real package; build efs-utils from source as the reference image does ([INCIDENTS.md](INCIDENTS.md#a-false-in-bake-assertion-could-not-stop-the-bake)) |
| Annotations on every CI run naming the runner image or an action as deprecated or migrating; later, jobs never picked up, or a failure in "Set up job" before any step of yours | the workflow's names are old: an image or an action major GitHub is withdrawing | take the newest release (it carries the move); if none does yet, section 9.1, which also says how often to look |
| `verify` (or any job) fails in "Install the released system" with the index unreachable or `503`, on any tree whose `.csis-version` names a release | TestPyPI is down; until 1.0 every release is there alone. Or, after a final release, the run is a template repository's, on the push `just publish-starters` made. The publish workflow makes that push only after the whole release installed from TestPyPI twice in a row (its `starters` job runs `just wait-installable` first), as `just release-take` waits before the reference configuration's take, whose push starts that run there, and the take has installed it itself. This step still installs once, with no retry, so after a final release it fails only seldom: when the runner meets a TestPyPI cache that is still behind, saying `there is no version of <package>==<version>` (or a 404 for its file) | environmental: wait and rerun (`gh run rerun <run> --failed`), after an outage once TestPyPI answers; after a final release, re-running the failed job is the answer, since an install that fails changes nothing. Nothing in the tree is wrong ([INCIDENTS.md](INCIDENTS.md#testpypi-was-down-and-a-release-found-it-only-at-the-upload), [INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)) |
| `isolated-run [<subject>]:   cs-image-system-<library> <version> from this repository's build (development install) -- <version> listed but not yet installable: <the installer's reason>` in this repository's CI (or `listed, but TestPyPI could not be asked whether it installs`, or `listed but not yet installable: the install could not find it`), on a release's own pushes | the release's upload is minutes old: TestPyPI lists the SDK library's version but the installer cannot fetch it yet (asked before the install, or, in the last of those minutes, met by the install itself), so the run tested this checkout's build of the same version instead, as it does for any version not published ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)) | nothing: the run is a proof all the same, and no rerun is needed. A `FAILED -- <library> <version>, the <end> end of <range>, is listed but not yet installable: ...; it is not this repository's build (...)` instead (or, when the install itself could not find it, `FAILED -- <library> <version>, the <end> end, is listed but not yet installable (the install could not find it); it is not this repository's build (<version>), so that end cannot be tested`) names a version that is not this checkout's own, which no release has just published: see whether TestPyPI holds it whole |
| you cannot find the job summary; `gh run watch` and `gh run view` show steps and annotations but no `SKIPPED` line | the summary is on the run's page, not in those commands; a skipped job has no summary at all | `gh run view <run> --web`, or Actions in the browser; the gate's own line (`live: SKIPPED -- ...`) is in the log of the step "Gate on the secrets" |
| an applying identity run's log shows the group root's plan twice, the first saying `1 to destroy` and the second `No changes` | the first is a preview made as the run writes its files, never saved and never applied; the second, after the prune step, is the one the gate reads and the apply uses | read the second; a destroy in the first alone means the prune step took the attachment out of state because OPA no longer held it ([INCIDENTS.md](INCIDENTS.md#a-stale-attachment-in-state-blocked-every-identity-plan)) |
| `the configuration cannot load: <tree>/cfg: ...: an encrypted value is present but CSIS_CONFIG_IDENTITY is not set`, exit 2, before anything is asked of a cloud | the shell never loaded `.envrc` (a new terminal, a directory direnv has not entered or allowed) | `source .envrc`, or `direnv allow`; it is the first thing an unsourced shell meets in any tree that holds an encrypted value ([INCIDENTS.md](INCIDENTS.md#refusals-that-surfaced-as-tracebacks)) |
| ` - <file>: instances[0].name: a name may not be 'none'` under `Validation failed with 1 error(s).`, exit 1, from `validate` or a run | a reserved word was used as a name, exactly as section 3 says it may not be | rename it ([INCIDENTS.md](INCIDENTS.md#refusals-that-surfaced-as-tracebacks)) |
| `Command '... tofu init ...' timed out reaching a registry (exit code 1); retrying it once` (WARNING), then the run goes on, or the same `tofu init` error a second time | `tofu init` (or `terraform init`) could not reach a provider or module registry: its error names a registry and a timeout (`failed to request discovery document`, `Client.Timeout exceeded`, `i/o timeout`). The system runs that one `init` once more, every root's and a state migration's rollback alike; any other failure, or a second timeout, stops the run as before | a WARNING followed by success needs nothing. A second failure is the registry or your network: check that `https://registry.opentofu.org/.well-known/terraform.json` answers from your local machine, wait, and rerun |
| `CANNOT START <image>/<mod>: cannot start a container from almalinux:10: docker pull (after 3 attempts) exited 1: ... context deadline exceeded` from `test-mods` (CI's `live` job), exit 1; the record says `unstarted` | the registry or the daemon did not answer: every `live` run pulls its test image from Docker Hub, without an account, at that moment, and the pull was retried three times over about half a minute. Nothing about the modification was tested, so it is not a failed modification. `perform` waits behind `live`, so a registry outage stops every bake | a pull from your own machine tells the registry from the daemon ([INCIDENTS.md](INCIDENTS.md#docker-hub-did-not-answer-and-the-modification-tests-could-not-start-a-container)); wait and rerun (`gh run rerun <run> --failed`). The run's log says which modification it is on and which image it waits for |
| `Unable to find remote state ... No stored state was found` planning an instance root, after the bakes | the instance root reads its storage root's state, and that root has never applied (`apply_storage: false` from the first commit, the first `perform` before any storage run) | run the storage lifecycle with `apply_storage` first; the strict state query says it beforehand as a note (`mounts storage ... whose root has no state yet`; [INCIDENTS.md](INCIDENTS.md#the-instance-root-planned-before-its-storage-root-had-ever-applied)) |
| `cs-image-system run (FAILED) <id>` in the git log | an applying run failed after a root had applied; its record was committed so what applied is not lost (the after-apply hooks ran first) | read `meta-state/runs.yaml` for the error; a decommission that failed on another cloud's plan leaves the machine gone and the records right ([INCIDENTS.md](INCIDENTS.md#a-failed-applying-run-lost-its-record-and-a-cancelled-one-was-journalled-as-a-success)) |
| `meta-state/runs.yaml` says `ok: false` with `error: interrupted (KeyboardInterrupt) during <lifecycle>` | you cancelled the run with Ctrl-C; nothing after that point ran, and what ran before stands as its own commands left it | read what it was in; a generation can simply be run again, an interrupted apply is read in the root's state first; a cancelled run is never journalled as a success ([INCIDENTS.md](INCIDENTS.md#a-failed-applying-run-lost-its-record-and-a-cancelled-one-was-journalled-as-a-success)) |
| `config-drift: ... the vendor's newest image moved under a base this tree has not baked` (exit 0) | the vendor published a new image and the emission of a base with no build yet names the one of the day it was generated; nothing of yours changed | `just record`, and commit it; the move is named rather than reported as `BEHIND`, because a red scheduled run over it could not be re-run green ([INCIDENTS.md](INCIDENTS.md#the-vendors-newest-image-moved-under-a-base-this-tree-had-not-baked)) |
| `runtime-unchanged: ... unchanged since <ref> (...), but the vendor's newest image moved under a base this tree has not baked` (exit 0), in `perform` | the same move on the guarded runtime: the job's record took it, and there is nothing to apply by hand | nothing; the guard names the move and passes rather than reading it as `CHANGED`, since the record the job pushed already holds it ([INCIDENTS.md](INCIDENTS.md#the-vendors-newest-image-moved-under-a-base-this-tree-had-not-baked)) |
| the log of an apply shows the root's outputs and no `Apply complete!` line | the run keeps the last 40 lines of a command's output, and tofu prints its verdict BEFORE the outputs | every verdict line (`Plan:`, `Apply complete!`, the gate's, a bake's `Build ... finished`) is printed ahead of the tail with its line number; for the whole output, `just cli --verbose` or the DEBUG log ([INCIDENTS.md](INCIDENTS.md#the-applys-verdict-could-not-be-read-in-the-log)) |
| `role <name>: not granted` from the workload probe dispatched on `main`; or `granted` from a branch that is not `main` | the first: the role is not bound to the connection, or its pin names another branch; the second: the pin does not hold. The probe's first line says `accepted` either way, since authenticating to the connection takes the role as a hint only | [CI_SETUP.md, section 3.5](examples/_skeleton/CI_SETUP.md#35-okta-and-okta-privileged-access), steps 2 and 6; `not judged` means no machine of a managed group stands yet |
| `data disks mounted` failed with `missing: /mnt/<x>` on GCE, the kernel's XFS count above it | the startup script did not report that mount point mounted: the device never attached, or `mount` failed and the script went on (`nofail`) | the script's own lines on the serial console (`csis-mount:`), then the storage's attachment in the instance root ([INCIDENTS.md](INCIDENTS.md#the-gce-data-disk-was-attached-but-never-mounted)) |
| a base shown DUE on a cloud you changed nothing for | a field every runtime shares moved (`admin_user`, the admin keys, `update`, the vendor source); a storage type added for one cloud re-bakes only there, never the other cloud's base ([INCIDENTS.md](INCIDENTS.md#a-storage-type-added-for-one-cloud-re-baked-the-other-clouds-base)) | read the run's reason for the bake; a shared field re-bakes everywhere by design |
| `unavailable: storages/<s3>: REFUSED (the identity lacks a permission, ...): An error occurred (AccessDenied) when calling the GetBucketTagging operation: User: ...assumed-role/csis-github-apply/... is not authorized` on a `perform` | the role the step ran as lacks a read the state query makes: the applied role's document lags the release's module: the write role needs the `StorageReality` statement, without which every performing run reads its S3 storage as unavailable and stays green over it ([INCIDENTS.md](INCIDENTS.md#the-ci-apply-role-could-not-read-the-storage-it-had-applied)) | take the release, then apply the bootstrap root again (CI_SETUP.md 3.0, the Apply block; IAM writes are yours); a `REFUSED` line is never a retry |
| `note: storages/<s>: a persistent disk of that name belongs to configuration '<id>' (csis_config); ... ours is absent`; `empty: left alone on <rt>: N disks of configuration '<id>'` | another tree shares the project or account and made a thing of that name; it is theirs, counted and left alone | nothing for theirs; if ours is absent, declare a name the cloud does not hold yet |
| `empty: disks still present on <rt>: old-scratch (no csis_config)` | a thing with no configuration id, made before the system labelled what it makes; it is counted as ours to answer for | if it is ours and declared, `just cloud-relabel <rt> no` gives it the id; if it is nothing of ours, remove it by hand |
| a job fails in "Initialize containers" before any step of yours: `denied`, `unauthorized` or `manifest unknown` pulling `ghcr.io/.../csis-ci:alma10-<date>` | the runner image could not be pulled: the tag does not exist yet (the Runner image workflow has not published the date the workflow pins); or the job's `permissions:` block lacks `packages: read`, so its token pulls as nobody (a job with no block pulls; one with a block that lacks the line is denied); or the package is PRIVATE and this repository was not granted access to it (a package publishes private when the organisation disallows public packages) | a missing tag: the system's maintainers run the Runner image workflow and you rerun; a missing line: take the release that carries it; a private package: on the package's page, "Manage Actions access", add this repository with Read (same organisation), or have the organisation's administrators allow public packages ([docs/CI_RUNNER.md](CI_RUNNER.md), section 4); never a credential in the workflow for it ([INCIDENTS.md](INCIDENTS.md#the-ci-runner-image-took-four-builds-and-its-first-pull-was-refused)) |
| `release: testpypi cannot take an upload now (above) -- nothing was changed; it is the index's condition, not the release's` (exit 75) | the index's upload endpoint or one of the project pages (the umbrella's and each published package's) did not answer, or answered 5xx; the release stopped before the gate, or after it and before the bump, so the tree is clean; the probe exists because an outage found only after the gate wastes the whole gate ([INCIDENTS.md](INCIDENTS.md#testpypi-was-down-and-a-release-found-it-only-at-the-upload)) | `just index-ready test wait`, then the release again; nothing to discard |
| `release: this checkout is on '<branch>'; a release is cut on main alone (from develop it moves there itself) (or a maintenance branch release/<major.minor>)` | the checkout is on neither `develop`, `main` nor a maintenance branch; the rule exists so that a version is never cut, committed and tagged on a branch `main` does not hold ([CHANGES.md](CHANGES.md#s107)) | `git checkout develop`, then the release again |
| `release: main is behind develop -- a release never leaves a stage behind` | run from `main`: a stage landed on `develop` that `main` has not taken | the release from `develop` (it fast-forwards `main` itself), or on `main`: `git merge --ff-only develop`, then the release again |
| `release: main cannot be fast-forwarded to develop: it holds commits develop does not` | run from `develop`: `main` has a commit `develop` lacks (a release whose fast-forward back never ran, say); refused before any checkout | bring `develop` up: `git checkout develop && git merge --ff-only main` (or one merge commit of `main` when that refuses), then the release again |
| `release: origin/<branch> holds <n> commit(s) the local <branch> lacks, so its push after the tag would be refused` | someone pushed `main` or `develop` (a maintenance release: its own branch) since this checkout last fetched; the release fetched first, so it stopped before anything changed | `git checkout <branch> && git merge --ff-only origin/<branch>` (a reconciliation when that cannot fast-forward), then the same command again |
| ``release: <v> is committed and tagged v<v> here, but `<command>` failed (above); the tag is up on origin ... / the tag is not on origin ...; `just release-finish <v>` finishes it`` (or, when it was the step that puts the families released elsewhere back on their ranges, ``... while the released families were put back on their ranges ...; by hand: ...; then `just release-finish <v>` finishes it``) | a step after the tag failed: the lock or the commit that puts the families released elsewhere back on their ranges (`pyproject.toml` then holds the ranges, uncommitted, and nothing is pushed), a push the remote refused, or `develop`'s fast-forward back (a stage landed during the release) | fix its cause; for the ranges, run the commands the line lists, in order; then `just release-finish <v>`, which pushes the branch and the tag, moves and pushes `develop` and syncs the venv, each step skipped when already done, so it is safe to run again. The version is committed and tagged, and the tag's push publishes it ([OPERATIONS.md](OPERATIONS.md#releasing-until-10)), so never the release again. Under `just release-take` a second line names the take, to run once the release is finished and the whole release installs from TestPyPI (`cs-image-system[all]==<v>`) |
| `release: the tree already pins a family released from its own repository exactly (<name>==<version>, ...) ... -- nothing was changed` | a requirement on a family released from its own repository (the AWS family, the Google Cloud family, the Okta plugin or the Packer image builder) in `pyproject.toml` is an exact pin, left by a release whose last steps were finished by hand; a release pins the ranges itself and would leave that pin as it is | put the range back everywhere the name stands (the family's own extra and `all`; `git log -p -- pyproject.toml` shows it), `uv lock`, commit both, then release again |
| `take: cs-image-system[<extras>]==<version> could not be installed from the index (a development release is on TestPyPI, a final one on PyPI) -- nothing was changed`, minutes after the release, with the version on the index (an older recipe's line: only a tree that has not taken 0.1.11 prints it) | uv answered from the index page it cached before the upload, which does not list the new version yet; the take recipe of a tree that has not taken 0.1.11 does not refresh it (the take of 0.1.11 itself still runs that recipe) ([INCIDENTS.md](INCIDENTS.md#the-take-could-not-install-a-version-the-index-listed)) | in the live configuration: `UV_REFRESH=1 just take <version>` (with `main` or `patched` as before); `just release-take` from a checkout of stage 139 on (0.1.11) sets `UV_REFRESH=1` for its take itself, but a `just take` by hand in a tree before 0.1.11 needs it written out. Once a tree has taken 0.1.11 its take refreshes the index itself and the line says `asked afresh (no cached page)`: then the version is not on that index, a package it pins is not served yet, or the index did not answer -- ask the installer for its reason (the command is in [OPERATIONS.md](OPERATIONS.md), "When the walk goes wrong"; every release goes to TestPyPI until 1.0, [OPERATIONS.md](OPERATIONS.md#releasing-until-10)), wait a few minutes, and take again. A tree that has taken the first release after specification 015 waits and says the reason itself (the next row) |
| `take: cs-image-system[<extras>]==<version> could not be installed from the index, asked afresh (no cached page) for 10 minutes: ... -- nothing was changed; the installer's last lines:`, then lines that begin `take: uv:` (above it, `take: ... is not installable yet; trying again every 30 s ...` and `take: still not installable, <n> s left: ...`) | the take tried its install every thirty seconds for ten minutes, and the installer could not install the release: its last lines say why, usually naming the package (`there is no version of <package>==<version>`, `not found`). A release's packages become installable at different moments after its upload, but not ten minutes apart, so a version that never appeared, a Publish run that failed, or TestPyPI down are the likelier causes ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)) | read the `take: uv:` lines; see how the tag's Publish run went (`just release-watch <version>` in the system's checkout); once the installer can install it, the same `just take <version>` (with `main` or `patched` as before), since nothing was changed. `TAKE_INSTALL_MINUTES=<n>` before it waits longer |
| ``release-take: <version> is released and pushed (above), and the release is done (it never runs again), but cs-image-system[all]==<version> was not installable from TestPyPI within 60 minutes (<the installer's reason>) -- the take did not run; ...`` (or ``... but whether cs-image-system[all]==<version> is installable from TestPyPI could not be asked within 60 minutes ...``), exit 1 | the release-take waited an hour for the whole release to install from TestPyPI and it never did; above it, each `release-take: not yet installable: ...` line gave a new reason as it came. The second form: TestPyPI never answered, or uv refused the question ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)) | the release is done and is never run again. `just release-watch <version>` says how the tag's Publish run went (a failed or missing run is the usual cause, and its line names the command that starts it); once the release installs, run the take the line ends with, in the live configuration |
| ``release-watch: ... (Publish): ... BUT testpypi lists cs-image-system <version> and cannot install cs-image-system[all]==<version> yet: <the installer's reason>`` | the publish run passed and TestPyPI lists the umbrella, but the installer cannot yet fetch some package the release published or pins: the minutes after the upload, or a package that was never uploaded. `BUT testpypi does not list ...` is the umbrella missing altogether ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)) | wait a few minutes and run `just release-watch <version>` again; a reason that does not change in a quarter of an hour names the package to look for in the publish run's log |
| `release-watch: system tag v<version> (CI): NEVER STARTED -- no run of CI on v<version> for <sha> within 5 minutes; start it: gh workflow run ci.yml --ref v<version>` (and the same for `publish.yml`), and `gh run list --commit <sha>` shows runs of `main` and `develop` but none for the tag | the release pushed more than three tags at once (its own and local annotated tags origin lacked, carried by `--follow-tags`), and GitHub creates no tag event for such a push: neither CI's tag run nor the publish workflow (TestPyPI, and for a final version the template repositories) ran, so nothing is published ([INCIDENTS.md](INCIDENTS.md#the-tags-ci-run-never-started)) | run the command each line names, from your local machine with `GH_PAGER=cat` before it: `gh workflow run ci.yml --ref v<version>` and `gh workflow run publish.yml --ref v<version>` (Publish takes a manual start on a `v*` tag); then `just release-watch <version>` again, which judges the newest run. A watch from before specification 003 said this only at its sixty-minute timeout, with no command, and Publish then took no manual start: push the tag again on its own there (`git push origin :refs/tags/v<version>`, then `git push origin v<version>`). From stage 139 (0.1.11) the release pushes its branch and its own tag by name, and its probes name the local tags that stay behind |
| ``release-watch: gh could not be asked (above) -- `gh auth status` says why`` (exit 2) halfway through the wait, after a line such as `TLS handshake timeout` | one look `gh` could not make: a network blip, nothing wrong with the runs ([INCIDENTS.md](INCIDENTS.md#the-release-watch-ended-on-one-look-gh-did-not-answer)) | `just release-watch <version>` again: it finds the runs by commit and takes up where it stopped. From stage 139 (0.1.11) the watch counts such a look as no news and looks again at its next interval |
| `public-safe: ... <file>:<line>` from the hook | a committed line looks like a secret, a key, a plan or a state file | never bypass the hook; encrypt the value, or allow it BY DECISION in `cfg/_config.yml` `public_safe.allow` |
| `Build '<image>' errored after 20 minutes ...: Timeout waiting for SSH.` with `ssm error: ... StartSession, context canceled` | the bake machine booted and its SSM agent was Online, but packer's ssh session through SSM never opened: the bake host is a 1 GB machine (a t2.micro), too small for the image it boots; the same parent bakes on a t3.medium | give the bake host 4 GB: `machine_type: t3.medium` on the image's runtime entry, or the runtime's `default_machine_type` (the starters ship t3.medium). The builds that completed before the failure are recorded anyway, and a warning names them ([INCIDENTS.md](INCIDENTS.md#a-1-gb-bake-host-starved-the-package-manager-and-the-ssm-agent)) |
| `foreign image <id>: ... tagged series=<s> run=<r> is not in lineage` | an image the system tagged and lineage does not record: a bake still running in another process (a strict query run by hand can race CI's `perform`), or one baked by a failed run on an old release that recorded nothing of a failed run | if a run is still baking, wait for it to finish and record. Otherwise `just cli state import --no-storages` adopts it ([INCIDENTS.md](INCIDENTS.md#an-image-the-system-tagged-was-not-in-lineage)), then `just record`; the adopted build counts as current, so it is not baked again |
| `identity: group '<g>' was managed by the system but is missing from the YAML; groups never leave the configuration` | a group the system once managed was deleted from the YAML (removing a proof's declarations after the proof, say) | put the entry back with `unmanaged: true`; its members may go. The records stay, and its gid stays claimed by the name ([INCIDENTS.md](INCIDENTS.md#a-group-deleted-from-the-yaml-was-refused)) |
| the `live` or `perform` job of a configuration repository green with `SKIPPED` in its summary | no secret was configured, so nothing ran (the starter's workflow gates so; this system's own repository's `live` job has no gate: since the AWS family left for its own repository its fixture declares no cloud runtime, so the job needs no secret and fails unless its steps ran) | not a pass: set the secrets the workflow names ([INCIDENTS.md](INCIDENTS.md#three-green-ci-jobs-ran-nothing)) |

## 7. Every plugin, in one paragraph each

Each README ends, after its own content, with the same four sections:
**Prerequisites and integration**, **Configuration reference** (every field
and every variation), **What it tests and verifies**, **When it fails**. The
four links after each paragraph go straight to them. The three core
packages come first; a plugin is selected by the `type:` a builder entry
declares. The AWS family's three packages (`aws-runtime-plugin`,
`aws-tofu-ebs-instance-plugin`, `aws-state-plugin`) are released from its
own repository, and so are the Google Cloud family's three
(`gcloud-runtime-plugin`, `gcloud-tofu-plugin`, `gcloud-state-plugin`),
the Okta identity plugin (`okta-opa-plugin`) and the Packer image
builder (`packer-plugin`) from theirs, so their links go to their
READMEs there.

- [contract](../packages/contract/README.md): the plugin contract. The
  protocols a model and a builder satisfy, the constants and
  field helpers a model is declared with, the lifecycle phases, the data
  carriers a hook returns; it depends on nothing of the system, and
  `base` depends on it. A plugin is written against this package alone;
  its README says how.
  [prerequisites](../packages/contract/README.md#prerequisites-and-integration) ·
  [configuration](../packages/contract/README.md#configuration-reference) ·
  [tests](../packages/contract/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/contract/README.md#when-it-fails)
- [base](../packages/base/README.md): the kit. Models and builder bases
  that implement the contract, the plugin registry, lifecycles and
  phases, the run context, encryption, lineage, launch parameters,
  generations, aliases: what a plugin is written against. Its README
  describes the kit; what a run does with it is the engine's README.
  [prerequisites](../packages/base/README.md#prerequisites-and-integration) ·
  [configuration](../packages/base/README.md#configuration-reference) ·
  [tests](../packages/base/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/base/README.md#when-it-fails)
- [engine](../packages/engine/README.md): the engine. The plugin loader,
  the configuration reader and resolver, the lifecycle runner and its
  commands, meta-state, the public-safe gate, releases, retention, the
  state query, the bootstrap. Every rule in the manual's section 5 is
  enforced by the kit and the engine together.
  [prerequisites](../packages/engine/README.md#prerequisites-and-integration) ·
  [configuration](../packages/engine/README.md#configuration-reference) ·
  [tests](../packages/engine/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/engine/README.md#when-it-fails)
- [system](../packages/system/README.md): the `cs-image-system` command and
  every subcommand; the global options that decide dry or real, overlays,
  undeclares; the commands runner scripts call back into.
  [prerequisites](../packages/system/README.md#prerequisites-and-integration) ·
  [configuration](../packages/system/README.md#configuration-reference) ·
  [tests](../packages/system/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/system/README.md#when-it-fails)
- [hashicorp-utils](../packages/hashicorp-utils/README.md): the terraform/tofu
  library, which depends on the contract and nothing else of the system: the HCL builder, the per-run collectors
  (providers and backends by reference), the tool version checks.
  [prerequisites](../packages/hashicorp-utils/README.md#prerequisites-and-integration) ·
  [configuration](../packages/hashicorp-utils/README.md#configuration-reference) ·
  [tests](../packages/hashicorp-utils/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/hashicorp-utils/README.md#when-it-fails)
- [tofu-roots](../packages/tofu-roots/README.md): the provider-neutral
  terraform roots every OpenTofu root plugin subclasses: the root mixin
  (backend file, init arguments, the gated plan and apply), the instance
  and storage root bases, and the hooks that check state locations and
  record them.
  [prerequisites](../packages/tofu-roots/README.md#prerequisites-and-integration) ·
  [configuration](../packages/tofu-roots/README.md#configuration-reference) ·
  [tests](../packages/tofu-roots/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/tofu-roots/README.md#when-it-fails)
- [aws-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md): the AWS
  cloud context: credentials, network discovery, the image query, power
  state and identity hooks, SSM sessions, retention.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md#when-it-fails)
- [gcloud-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md): the
  GCE context: ADC and impersonation, IAP sessions, labels, the cost
  posture.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md#when-it-fails)
- [docker-plugin](../packages/docker-plugin/README.md): a
  durable host's container daemon as a runtime: images in the
  daemon's store, builds named by tags, bakes through `docker exec`.
  The same package holds containers and volumes on that runtime as
  OpenTofu roots: `tofu-docker` and `tf-docker-volume`; a stopped
  container is left stopped, the launch script arrives by
  `docker exec`, labels are fixed at creation.
  [prerequisites](../packages/docker-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/docker-plugin/README.md#configuration-reference) ·
  [tests](../packages/docker-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/docker-plugin/README.md#when-it-fails)
- [default-os-plugin](../packages/default-os-plugin/README.md): the OS
  families: vendor image lookup, updates, the admin user and its keys, the
  prerequisites a base image bakes for its identity and storage types.
  [prerequisites](../packages/default-os-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/default-os-plugin/README.md#configuration-reference) ·
  [tests](../packages/default-os-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/default-os-plugin/README.md#when-it-fails)
- [packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md): bakes: sources, build
  blocks in dependency order, the in-bake tests, the manifest that becomes
  an image id, lineage.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md#when-it-fails)
- [ansible-plugin](../packages/ansible-plugin/README.md): ansible
  modifications: playbooks staged into the on-image bundle, run in the
  bake and twice in the modification tests.
  [prerequisites](../packages/ansible-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/ansible-plugin/README.md#configuration-reference) ·
  [tests](../packages/ansible-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/ansible-plugin/README.md#when-it-fails)
- [bash-mod-plugin](../packages/bash-mod-plugin/README.md): bash
  modifications: `script`, `scripts` and the declarative `ensure` steps,
  and what idempotence means for each.
  [prerequisites](../packages/bash-mod-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/bash-mod-plugin/README.md#configuration-reference) ·
  [tests](../packages/bash-mod-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/bash-mod-plugin/README.md#when-it-fails)
- [okta-opa-plugin](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md): groups and users:
  OPA groups, resource groups, projects, policies, enrollment tokens, the
  gid shim, the server registry and retirements, the CI login policy, the
  prune step for memberships OPA no longer holds.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md#when-it-fails)
- [posix-identity-plugin](../packages/posix-identity-plugin/README.md): groups
  and users as POSIX accounts on the machines, with the ids the
  configuration declares (`gid:`, `uid:`): the owning group baked into an
  instance image, the ids resolved at `validate`, the accounts script
  (users, memberships, keys, sudo) tested on EL10 and Debian.
  [prerequisites](../packages/posix-identity-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/posix-identity-plugin/README.md#configuration-reference) ·
  [tests](../packages/posix-identity-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/posix-identity-plugin/README.md#when-it-fails)
- [aws-tofu-ebs-instance-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md):
  terraform/tofu-backed instances and storages on AWS: the instance root, EBS, EFS and S3,
  attachments, detaches, archives, the gate's whitelist, the release
  grace's evidence.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md#when-it-fails)
- [gcloud-tofu-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md): the GCE instance and
  storage pieces.
  [prerequisites](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md#prerequisites-and-integration) ·
  [configuration](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md#configuration-reference) ·
  [tests](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md#when-it-fails)
- [aws-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md),
  [local-state-plugin](../packages/local-state-plugin/README.md),
  [gcloud-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-state-plugin/README.md): where a root's
  state lives, and how it moves.
  [s3: prerequisites](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md#prerequisites-and-integration) ·
  [s3: configuration](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md#configuration-reference) ·
  [s3: tests](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md#what-it-tests-and-verifies) ·
  [s3: failures](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md#when-it-fails) ·
  [local: configuration](../packages/local-state-plugin/README.md#configuration-reference) ·
  [local: failures](../packages/local-state-plugin/README.md#when-it-fails) ·
  [gcs: configuration](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-state-plugin/README.md#configuration-reference) ·
  [gcs: failures](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-state-plugin/README.md#when-it-fails)
- [contract-example-plugin](../packages/contract-example-plugin/README.md):
  the proof of the contract: OpenTofu's `inmem` state backend
  as a plugin written against nothing but the contract, subclassing nothing of
  the core; never a backend for a real tree.
  [prerequisites](../packages/contract-example-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/contract-example-plugin/README.md#configuration-reference) ·
  [tests](../packages/contract-example-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/contract-example-plugin/README.md#when-it-fails)
- [dummy-plugin](../packages/dummy-plugin/README.md): the extension template
  and the tests' double.
  [prerequisites](../packages/dummy-plugin/README.md#prerequisites-and-integration) ·
  [configuration](../packages/dummy-plugin/README.md#configuration-reference) ·
  [tests](../packages/dummy-plugin/README.md#what-it-tests-and-verifies) ·
  [failures](../packages/dummy-plugin/README.md#when-it-fails)

## 8. The daily habits

1. Start the shell in the configuration repository: `source .envrc` \[or install `direnv` 
   so that the system does it for you\], the profile, `just preflight`.
2. `just validate` after every edit; `just dry` before every real run;
   read the script it wrote.
3. `just cloud-preflight` before any cycle: reality must match the
   records. A provider that cannot answer stops the cycle before it
   starts; that is the point.
4. Real runs commit their records; you push. `main` performs; everything
   else is read-only in CI.
5. `just test` before every commit (the sessions present), `just
   full-test` before a performing run you make by hand.
6. GCP costs are yours: a cycle there ends with `just cloud-empty`, and
   any billable resource left standing is named with its cost.
7. When something fails, the row in section 6 first, then its entry in
   [INCIDENTS.md](INCIDENTS.md); a new failure gets an entry there and,
   when it is a defect that blocks someone, a fix under a specification
   in [specs/](../specs/README.md).
8. Upgrade the system deliberately: a new release, then `just validate`,
   `just dry`, and the diff of `generated/` read before anything runs.

## 9. If you develop the system itself

Development generally requires a tool that can run `docker` commands, like
docker desktop or OrbStack (maybe PodMan).

Everything above is for a release. Developing the system is this
repository, which holds every provider but the AWS family, the Google
Cloud family and the Okta identity plugin, and no longer holds the
Packer image builder: each of the four is developed, tested and released
in its own repository,
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws),
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud),
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta)
and
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin).
This workspace's venv holds none of the three providers ("Installing a
release" in [OPERATIONS.md](OPERATIONS.md#installing-a-release)); the
Packer image builder is the exception, because this repository's own
suite still bakes through Packer: `just init` syncs it into the venv
from TestPyPI, at the release `uv.lock` records inside the range the
`packer` extra names. `just init`, then
`just test` runs the acceptance tests (lint, types, the fast suite over
the frozen fixture and its golden emission, which declare docker alone
and whose groups are POSIX ones, so none of the three is needed);
`just test-cloud-starters` runs the tests of the starters that declare
the AWS family, the Google Cloud family or Okta groups, and holds the
umbrella's table of `type:` words equal to what the three register, with
the two families and the Okta plugin layered in from the package index
for that run;
`just full-test`
adds the slow legs (`just full-test-legs list` prints them, with what
each needs): the docker-backed tests, among them the modification
tests, and a dry run and a strict state query over a private copy of
the reference configuration, which is checked out BESIDE this
repository as `cs-image-system-testconfig` for that purpose alone. No
leg is skipped: docker not answering, or the reference not configured,
not loading or missing a session, fails every leg that needs it, named,
unless you exclude it by name (`just full-test without=reference`, or
`without=<leg>`), and then the last line says `passed WITH EXCLUSIONS`
and names what was left out, never a plain `passed`. `just
full-test-legs` runs the legs alone, after a session renewal, say; `just
test-podman` runs the two Podman legs, which are in no gate;
`just fixture-live` is the live proof over the frozen fixture (what the
system's CI runs in its `live` job): `validate --online`, a dry run of
every lifecycle over a copy, and the modification tests under docker;
the fixture declares docker alone, so it reaches no cloud account;
`just release <part|version> [--full]`
cuts a release (the recipe wraps `scripts/release.py`, which also
records the release as a row of [CHANGES.md](CHANGES.md)), on `main`
alone, and is run from `develop`. Until 1.0 every release goes to
TestPyPI alone and `pypi` is refused; the release takes no index
argument and uploads nothing itself: it commits, tags and pushes, and
the push of its tag runs the publish workflow, which publishes it to
TestPyPI by trusted publishing, with no token anywhere.
[OPERATIONS.md, "Releasing until 1.0"](OPERATIONS.md#releasing-until-10)
is the one place that says why, and what the lighter check, `--full`
and the advisory are; in short, a release is gated by default on the
lighter check (the acceptance tests and the [quickstart](QUICKSTART.md)'s own commands), `--full`
runs the full proof instead, and before anything changes one line says
when a full proof is probably needed and why (it never refuses). From
`develop` the recipe checks out `main`, fast-forwards it to `develop`,
syncs the venv (`uv sync --all-extras --no-extra gcloud --no-extra okta
--no-extra aws --no-extra all`), cuts the release, pushes `main` with its tag, checks
out `develop`, fast-forwards it to `main`, pushes it and syncs the venv
again, so the release walk is the one command, and a login halfway
through a `--full` release. Run from `main` it does the same without
the first move; a maintenance branch `release/<major.minor>`, for an
old version's fix, pushes that branch with its tag and leaves `develop`
alone. A refusal before the bump puts the checkout back on the branch
it started on; a failure after the bump leaves the uncommitted bump on
`main` to discard, with nothing pushed or published; a push that fails
after the tag is named, with whether the tag is up on origin, and `just
release-finish <version>` finishes the release once its cause is fixed
(each step it has left, skipped when already done; nothing is published
until the tag is pushed). So that push is not refused for a
reason known in advance, the release first runs `git fetch origin` and
refuses, before anything changes, when `origin/main` or
`origin/develop` (for a maintenance branch, that branch's own) holds a
commit the local branch lacks, naming the branch and the cure (`git
checkout <branch> && git merge --ff-only origin/<branch>`); a local
branch ahead of origin passes, since the release pushes it. `yes`
prints every move and push it would make and changes nothing. Before
anything changes, and again after the gate, it asks TestPyPI whether it
can take an upload (`just index-ready test` asks the same on its own,
and `just index-ready test wait` waits for it, two hours at most): exit
75 means the index cannot take an upload now, nothing was changed, and
it is the index's condition, not the release's
([OPERATIONS.md, "`just build`, `just release`, `just publish-tree`"](OPERATIONS.md#just-build-just-release-just-publish-tree)).

The reference configuration then takes the release, and that is part of
the same walk: `just release-take <part|version> [--full]` (with
`main` when the reference's `main` should perform, `yes` for the dry
form) runs the release, waits until the whole release can be installed
from TestPyPI (the tag's push publishes it, many packages, and TestPyPI
lists each a little before the installer can fetch it; so it asks the
installer itself, `scripts/index-knows --installable
'cs-image-system[all]==<version>'`, until it answers yes twice in a
row, an hour at most, saying the installer's reason while it waits),
and then runs `just take
<version>` in the reference, the version read back from what the
release cut, with `UV_REFRESH=1` in the take's environment so its
install asks the index afresh; the take installs that release,
refreshes what is safe, commits, makes the record itself by the pinned
release and pushes `develop` once, so the record is no longer a box of
its own. A release that refuses or fails runs no take; a release
TestPyPI cannot install in time (the installer's reason named), or a
take that stops, is said with the command that finishes it there.
`just release <part|version>`, a wait until that same command answers
yes, and then `just take <version>` in the reference are the same walk
by hand ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)). Then `just release-watch <version>` waits on the
runs both pushed and says one verdict each; a run that never started is
said five minutes after another of the release's runs in that
repository started, with the `gh workflow run` command that starts it
(the publish workflow takes such a start on its tag), not at the
watch's sixty-minute timeout. It reads TestPyPI (can it install the
whole release, by the same question? listed but not yet installable is
a verdict of its own) and, for a final version, the template repositories for the tag's Publish run,
and the guard and the bake plan for the reference's `main`; when `main` performed, its
closing line names `develop`'s fast-forward to CI's records. The walk
is those commands, and a login halfway through a `--full` release. The
first take after the release that carries `release-take` is still the
old walk, since a tree runs the `take` of the release it is on (section
1.9): that once, the record by the pinned release and the pushes are
by hand, as that section says.

The recipes here drive that reference
configuration only through `just cli ...`, for the system's own live
proofs, with the families the reference declares (the AWS family, the
Google Cloud family and the Okta plugin) layered in from the package
index for each command, since this workspace holds none of them; its
cycles, like any team's, run from its own `Justfile` (`cd
../cs-image-system-testconfig && just cloud-cycle gcloud-east1`), which
the release shipped and `init-config` wrote. When `CSIS` in that tree's
`.envrc` points at this checkout's command (the arrangement for a
checkout beside the tree: `CSIS="uv run --project <checkout> --no-sync
python <checkout>/scripts/with-released-families cs-image-system"`, since
the checkout's venv holds none of the families the tree declares, and
`<checkout>/.venv/bin/cs-image-system` alone loads none of them), the
command is a development install, and a committing run there (`just record`, a
`cloud-*` recipe that runs), like a committing `lineage restamp`, is
refused before it generates: the tree pins a
release in `.csis-version`, and a checkout is not that release even when
its version string says the same, because it holds commits no release
carries. A record made that way once reached the tree's CI and failed
its drift check as BEHIND. So choose, each time: `CSIS_ALLOW_UNPINNED=1
just record` when the point is to prove the checkout's code (the run
says `ALLOWED unpinned` in one line and goes on), or
`CSIS="$HOME/.local/bin/cs-image-system" just record` for a record
`main` will carry made between releases, by the pinned release your
local machine has from `just take` ([OPERATIONS.md](OPERATIONS.md),
"`--commit`"); the record that follows a release is the take's own. The
same holds for `just cli run ... --commit` from here. The starter trees
under
`docs/examples/` are the source the release is built from: change them
there, and the tests hold the built wheel to them. Read
[OPERATIONS.md](OPERATIONS.md), sections 2 and 3,
[GOLDEN.md](../GOLDEN.md), and [PARITY.md](PARITY.md).

### 9.1 The machine CI runs on, and its actions: a name ages

The workflows, this repository's and every starter's, say which GitHub
runner image they run on (`runs-on: ubuntu-24.04`), which version of
each action they use (`actions/checkout@v5`,
`aws-actions/configure-aws-credentials@v6`,
`google-github-actions/auth@v3`) and which date of the system's own
runner image every job runs inside
(`container: image: ghcr.io/infrastructurebuilder/csis-ci:alma10-<YYYYMMDD>`).
None of the three moves by itself, and that is the point: a tree's CI
does not change at no commit. A floating name such as `ubuntu-latest`
moves when GitHub chooses, and an action at a branch moves when its
author does. A test refuses a floating image, a second image, an action
at a branch, and an action older than the majors above.

The price of a name is a duty. GitHub publishes a runner image for each
Ubuntu LTS, about every two years, and withdraws the oldest; an
action's major version is withdrawn when the Node.js it was built for
is. A withdrawn name does not fail quietly: first every run's
annotations say so, for some months, then jobs wait and are never
picked up, or fail in "Set up job" before any step of yours. (What
this paragraph says of GitHub's schedule is from GitHub's notices as
they stood when it was written; read GitHub's pages when you act on it.)

**When to look.** Twice a year, in the first working week of April and
of October, and at once whenever a run's annotations name an image or
an action as deprecated or migrating; `gh run view <run>` prints them
under ANNOTATIONS. (The interval is a proposal; set your own.)

**The runner image's date is the third name**, and it moves more
often. The Runner image workflow of this repository builds
`ci/runner-image/Dockerfile` monthly and on any change to it, probes
every tool, and publishes `csis-ci:alma10-<YYYYMMDD>`; a tool's new
version is a change to the Dockerfile's `ARG` line and to the table in
[docs/CI_RUNNER.md](CI_RUNNER.md), which a test holds equal. A
release carries the newest date in every workflow it ships, and a tree
takes it with `init-config --force` as it takes the other names; a
tree may also pin a newer date by hand, since nothing but the date
differs. The from-scratch workflow of this repository, GitHub's image
with every tool installed by a step, is kept running weekly so the
list stays true on a machine that holds nothing.

**How to move it forward.** Whoever maintains the system does steps 1
to 4; a tree's holder does only step 5.

1. Read what GitHub offers now: the README of `actions/runner-images`
   lists the image labels and which are being withdrawn; each action's
   releases page, and the `using:` line of its `action.yml`, say which
   major targets which Node.js.
2. On a feature branch of this repository, change the names and
   nothing else, in every workflow: `grep -rn -E 'runs-on:|uses:'
   .github docs/examples` lists every line, and they all carry the same
   image. Move the test's floor of majors with them.
3. `just test`, then `just full-test`.
4. Prove it where it will run before anyone else takes it: cut a
   development release; in the reference configuration raise
   `.csis-version`, run `cs-image-system init-config . --force` (with
   `--from` naming the starter the tree was made from), read the diff
   (it should be the workflow lines you changed), commit, push
   `develop` and see `verify` and `live` green, the new image named in
   the log of "Set up job" (`Image: ubuntu-...`); then `main`, and
   `perform` green: a bake, the modification tests under docker and a
   login proof have then run on the new image. If a job fails for
   something the new image lacks, the fix is a step in the workflow
   that installs it, never a return to a floating name.
5. Every other tree takes it as it takes any release
   ([CI_SETUP.md](examples/_skeleton/CI_SETUP.md), section 3.1).

**What it looks like when it was not done:** annotations on every run
naming the image or an action; later, jobs that wait and are never
picked up, or "Set up job" failing before any step of yours. Nothing in
the tree is wrong; the names are old. Take the newest release, or do
steps 1 to 5.
