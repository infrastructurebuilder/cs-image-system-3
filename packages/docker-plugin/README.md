<!--
SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>

SPDX-License-Identifier: Apache-2.0
-->

# cs-image-system-docker-plugin

The docker provider: one distribution, `cs-image-system-docker-plugin`,
which `cs-image-system[docker]` installs. Its Python package,
`cs_image_system.docker`, is made of parts, one per concern: the daemon,
the images in it, the containers and the volumes. Each part is
registered apart, through an entry point of its own and under a
namespace of its own, so a plugin author who changes how docker handles
one of them finds it in one place
([specification 018](../../specs/018-docker-plugin-by-concern/spec.md)):

| Part | Where it lives | Namespace | Entry point (group: name) | What it holds |
| --- | --- | --- | --- | --- |
| [The runtime](#the-runtime) | [runtime/](src/cs_image_system/docker/runtime) | `docker-runtime` | `cs_image_system.plugins.runtime`: `docker` | The `docker` runtime type, the daemon alone: its model, its reachability, the docker CLI every call runs through, the label rule, the local test target and the bootstrap interview's container-host section. |
| [The images](#the-images) | [images/](src/cs_image_system/docker/images) | `docker-images` | `cs_image_system.plugins.runtime`: `docker-images` | The image provider of the `docker` runtime type: every piece of the runtime's image work, the Packer source a bake uses, and the runtime type's part of the image-source catalog. |
| [The instances](#the-instances) | [instances/](src/cs_image_system/docker/instances) | `docker-instances` | `cs_image_system.plugins.instance`: `docker-instances` | The instance root `tofu-docker` (containers as OpenTofu module calls), the module `docker_container` it calls, and the answers a run asks the runtime about a container, a bake's build container among them. |
| [The storage](#the-storage) | [storage/](src/cs_image_system/docker/storage) | `docker-storage` | `cs_image_system.plugins.storage`: `docker-storage` | The storage root `tf-docker-volume` (named volumes as OpenTofu module calls) and the module `docker_volume` it calls. |

Beside the parts, the package holds modules that belong to no part:

- **The shared names**, [names.py](src/cs_image_system/docker/names.py):
  the spellings a daemon accepts (tags, repository names, label keys,
  the movable tags), the runtime type's word `docker`
  (`DOCKER_RUNTIME`, by which the image provider names the runtime it
  serves), the build container's name, the reading of a daemon's
  labelled listing, and `DockerDaemonCall`, the daemon's call as a
  protocol: the image provider, the container answers and the volumes'
  list are typed against it and reach the daemon through the runtime
  they are bound to, never by importing the runtime part.
- **The wiring**, [plugin.py](src/cs_image_system/docker/plugin.py), the
  one module that imports every part: the parts' registration records,
  and the runtime class a run holds, `DockerContainerBuilder`, composed
  of the runtime part's daemon and the instances part's container
  answers (see [The runtime](#the-runtime)).
- **The test kit**, `cs_image_system.docker.testing`
  ([testing.py](src/cs_image_system/docker/testing.py)): the stubs this
  package ships for its own tests and for any suite that runs it (see
  [What it tests and verifies](#what-it-tests-and-verifies)).

A part imports nothing of another part but the shared names. No test
holds that rule; step 3 of
[specification 018's quickstart](../../specs/018-docker-plugin-by-concern/quickstart.md)
checks it, and was run when the parts were made. Something two parts
both need belongs in `names`, and anything that joins parts belongs in
the wiring.

**The words a configuration writes.** A configuration names the
runtime and the roots by their bare words, `docker`, `tofu-docker` and
`tf-docker-volume`, or by the same words qualified by the namespace of
the part that registers them: `docker-runtime/docker`,
`docker-instances/tofu-docker` and `docker-storage/tf-docker-volume`.
It writes no word for the image provider: the system finds the provider
by the runtime's type.

**The former words are refused.** Before specification 018 the two
roots were registered together, under one namespace, `tf-docker`. No
installed plugin has that namespace now, so `tf-docker/tofu-docker` and
`tf-docker/tf-docker-volume` are refused when the configuration loads,
before anything is generated or applied, in one line that names the
words to write instead:

```text
 - instance type 'tf-docker/tofu-docker' is refused: no installed plugin has the namespace 'tf-docker'; write 'docker-instances/tofu-docker' or 'tofu-docker'
```

It is the line the system gives for any qualified word whose namespace
no installed plugin has, when an installed plugin registers its bare
word. [When it fails](#when-it-fails) gives it for the instance root's
word and for the storage root's.

The package takes the place of the two distributions
`cs-image-system-docker-runtime-plugin` and
`cs-image-system-tf-docker-plugin`. It kept their namespaces when they
became one package, until specification 018 registered the roots apart.

## The runtime

The runtime part ([runtime/](src/cs_image_system/docker/runtime)) is the
`docker` runtime type: a durable host running a daemon that speaks the
Docker Engine API, as a place where images bake and instances run.
Docker Engine, Docker Desktop, OrbStack, colima and Podman's API
service all qualify; the system reaches the daemon through the `docker`
CLI the tree's `cfg/executables.yml` names and the address the runtime
declares (`host`, a `DOCKER_HOST` URL, or `context`, a docker context),
never through a cloud API. containerd with nerdctl has no Docker API and
is not a target.

A container runtime is the third kind of runtime beside the two clouds. It
differs from them in three ways the design records as decisions:

- **No init system.** An image this runtime bakes carries the keepalive
  `sleep infinity` as its command and runs under `--init`; the launch work
  is done by `exec` after the container is created. Services that need
  systemd are not supported on this runtime, and an image test that checks
  an enabled service does not apply here.
- **Images live in the daemon's store.** A build is its image id
  (`sha256:...`), and its names are tags: `<repository>:<final name>` and
  the series' floating `<repository>:<prefix>`, which a child image bakes
  from when its parent is deferred (the daemon has no "newest image matching
  a pattern" query; the tag is that query). The image provider gives
  each image it makes its runtime's repository
  (`prepare_provider_specific_image`), so
  `DockerProviderSpecificImage.floating_tag()` reads the image's own
  `repository` and asks no run for it. A label is fixed when an image
  is built, so what the core stamps afterwards (the parent bound after the
  bake, the fingerprint, a release) is carried by tags that MOVE:
  `<repository>:<short id>--<key>--<value>`, one per key.
- **POSIX accounts only.** Access is through the daemon (`docker exec -u`);
  whoever can reach the daemon is root on the host. An OPA group on a docker
  runtime is refused at validation; enrolling `sftd` in a container is
  not yet supported.

### What it registers

| Class | `csis_name()` | `csis_classifier()` | Role |
|---|---|---|---|
| `DockerContainerBuilderModel` ([runtime/model.py](src/cs_image_system/docker/runtime/model.py)) | `docker` | `VCT.CONTAINER_BUILDER_MODEL` (folded into the runtime namespace by the loader) | The runtime's declaration: `host` or `context`, `repository`, `machine_types`, `networking`, `state_configuration`, `executable`. |
| `DockerContainerBuilder` ([plugin.py](src/cs_image_system/docker/plugin.py)) | `docker` | `VCT.RUNTIME_BUILDER` | The runtime a run holds: the daemon, `DockerDaemon` ([runtime/daemon.py](src/cs_image_system/docker/runtime/daemon.py)), with the instances part's container answers, `DockerContainerAnswers` ([instances/containers.py](src/cs_image_system/docker/instances/containers.py)), first in its bases. It defines no image member: its image work is answered by [the image provider](#the-images). Its inventory joins the parts' lists ([below](#the-inventory)). |
| `DockerCLIVersionChecker` ([runtime/daemon.py](src/cs_image_system/docker/runtime/daemon.py)) | `docker` | `VCT.VERSION_CHECKER` | `docker --version` for the `docker` entry of `cfg/executables.yml`. |

The registered runtime class is composed in the wiring because the
container answers are the instances part's concern, yet a run asks them
of the runtime: composed there, the runtime part and the instances part
import nothing of each other.

Entry points: `cs_image_system.plugins.runtime` → `docker`, and
`cs_image_system.bootstrap` → `docker`, the container-host section of
the bootstrap interview ([runtime/bootstrap.py](src/cs_image_system/docker/runtime/bootstrap.py)):

| Class / function | Role |
|---|---|
| `docker_section()` → `Section` | The interview's "Container host" section. Wanted where the tree declares a docker runtime. It reads the runtime from the raw `cfg/` (never loading it, never printing an address: a `host` may be an `ENC[age:...]` marker) and asks two questions, which runtime and *can CI reach its daemon* (default yes for an `ssh://` host or for none declared, no for a socket, a context, a `tcp://` host or a marker). |

The section has no terraform module, because a daemon is a host somebody runs.
Its render says what remains by hand (the daemon and its host, the network,
CI's ssh key and `known_hosts` line, or, when CI cannot reach the daemon, to
name the runtime in `GUARD_RUNTIME`) and its audit lines are all BY HAND or
READ. The two secrets it concerns, `DOCKER_HOST_SSH_KEY` and
`DOCKER_HOST_KNOWN_HOSTS`, are the section's own (`Section.secrets`); the
GitHub section's script sets them from files with the rest, so the core never
names them.

### Models

#### `DockerContainerBuilderModel`

Extends the core's `ContainerBuilderModel` (`host`, `context`, `networking`,
`machine_types`) and the runtime model every runtime shares
(`default_machine_type`, `default_image_builder`, `credentials`, `ephemeral`,
`retention_keep`, ...). The field table is
[CONFIGURATION section 4.6](../../docs/CONFIGURATION.md#46-docker); what is
particular to this runtime:

- **Where the daemon is** is `host` (a `DOCKER_HOST` URL:
  `unix:///var/run/docker.sock`, `ssh://user@host`, `tcp://host:2376`,
  which may be an `ENC[age:...]` marker when the address itself is
  private) or `context` (a docker context name, `docker context ls`, set
  as `DOCKER_CONTEXT`). Declare one, not both. `tls_cert_path` and
  `tls_verify` are `DOCKER_CERT_PATH` and `DOCKER_TLS_VERIFY` for a
  `tcp://` host: TLS material by PATH, never a value.
- **How it is reached** is `executable`, the `cfg/executables.yml` entry
  whose `binary` every docker call on this runtime runs through;
  `validate` version-checks it.
- **Where builds go** is `repository` (default `csis/<runtime name>`,
  made a valid repository name, lowercase): where this runtime's builds
  are tagged.
- **What a container gets** is `networking.network` (default `bridge`:
  the network the bake container and every instance joins, by name;
  referenced, never created or changed; no subnets, no zones) and
  `machine_types` (a map from a name to `{cpus, memory}`, `--cpus 2`,
  `--memory 4g`; when any are declared, `default_machine_type` must name
  one).
- **Where its roots keep state** is `state_configuration`; a tree with no
  cloud declares `local`.

Nothing in the model is a credential: whoever reaches the daemon is root
on the host.

### The daemon

`DockerDaemon` ([runtime/daemon.py](src/cs_image_system/docker/runtime/daemon.py)),
on the kit's `ContainerBuilderBase`, is the daemon the runtime part
holds and the class the registered runtime is built on:

- **Its reachability** is the runtime's "session": `session_status`
  runs `docker version` against the runtime's `host` or `context`
  (`probe_daemon`), `credential_environment_prefixes` declares
  `DOCKER_*`, and `classify_failure` turns `DockerUnreachable` into the
  one-line load failure ([When it fails](#when-it-fails)).
- **Its call.** `docker_binary()` is the `binary` of the
  `cfg/executables.yml` entry the runtime's `executable` names;
  `tool_environment()` is the runtime's `DOCKER_HOST` or
  `DOCKER_CONTEXT` (and the TLS pair). `docker_call(...)` runs one
  docker command line against this runtime's daemon, and
  `docker_session(...)` one with a script on its standard input. The
  image provider, the container answers and the volume root reach the
  daemon through these, and every tool a bake runs (packer, the docker
  CLI, ansible's docker connection) and every tofu process of the roots
  gets `tool_environment()`, so a bake or an apply on a remote daemon
  reaches that daemon.
- **The label rule** (`label_key_problem`): a label key carries no
  whitespace and no `=`. Images, containers and volumes share it, so it
  stays the runtime's; the rule itself is in the shared names.
- **The local test target** (`local_test_target()`), below.

#### The local test target

The core's local modification tests (`cs-image-system test-mods`; the
harness is [`mod_tests.py`](../engine/src/cs_image_system/engine/mod_tests.py)
in the engine package) run every modification of an instance image twice on
a throwaway container and compare the filesystem diffs. The harness
itself names no runtime: it asks the registered runtime builder classes
which one offers a local test target, and this plugin is the one that
does. `DockerContainerBuilder.local_test_target()` (the daemon's)
returns the factory `make_local_target(image, executables)` from
[`runtime/local_target.py`](src/cs_image_system/docker/runtime/local_target.py),
and everything that is docker's about the test container lives there:

- the CLI: the `binary` of the tree's `docker` entry in
  `cfg/executables.yml` (its `name` when no binary is given), else
  `docker` from the host's PATH;
- the daemon probe: `docker info`. When the daemon does not answer the
  factory returns nothing and the harness records every modification as
  `skipped` with the detail `docker: the daemon is not available`, never
  as failed;
- the pull, retried (three attempts, 5 then 20 seconds apart) so that a
  registry that is down is named as such; a pull that fails every attempt
  or a `docker run` that refuses raises the core's `ContainerStartError`
  with docker's own last line, and the harness records the modifications
  as `unstarted` (the container, not the modification);
- the container itself, `DockerTarget`: `docker run -d --rm <image> sh -c
  'sleep infinity'`, then `exec`, `cp` and `diff` against it, and `rm -f`
  at close. Ansible modifications reach it through ansible's `docker`
  connection plugin (`ansible_connection`), and the target knows which
  `docker diff` lines are noise (`/tmp`, `/var/log`, the package caches,
  ansible's own directories, `/run`) and tells the harness to ignore them.

Which image the container starts from is the catalog's stand-in block:
the block of this runtime type, the stand-in, named by the word the
registry lists it by (`docker`), whether or not the tree declares a
`docker` runtime. The blocks are the images part's
([The image query](#the-image-query)). It is the OS family's own
`docker` block, else the block of the OS family it IS, with the OS
builder's `local_test_image` overriding both. The daemon this runs on is
the host's own (the local `docker` CLI's current context), not the
daemon a `docker` runtime entry in the tree declares: the tests are
local by design.

### The inventory

`inventory()` answers for the whole daemon, so it stays a question of
the runtime, and the registered runtime class
([plugin.py](src/cs_image_system/docker/plugin.py)) answers it by
joining the lists each part keeps of its own: the images part's
labelled images (`images_of`, each named by its whole id, `sha256:...`,
the build id a bake records), the instances part's containers
(`containers_of`) and the storage part's volumes (`volumes_of`), each
with the `csis_config` label it carries. Under `owners` the answer
names the configuration that owns each, so `empty --runtime` counts a
released build as kept and any other image as a leftover; a tag would
not match the build id.

### Example configuration

```yaml
runtime_builders:
  - name: docker-local
    type: docker
    context: orbstack                 # or host: unix:///var/run/docker.sock
    executable: docker
    repository: csis/local
    default_machine_type: small
    default_image_builder: pckr-docker-ans
    machine_types:
      small: { cpus: 1, memory: 1g }
      medium: { cpus: 2, memory: 4g }
    networking:
      network: bridge
    state_configuration: local-state

image_builders:
  - name: pckr-docker-ans
    type: packer-docker
    runtime: docker-local
    executable: packer
    required_plugins:
      - name: docker
        source: github.com/hashicorp/docker
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
```

## The images

The images part ([images/](src/cs_image_system/docker/images)) is the
image provider of the `docker` runtime type, `DockerImageProvider`
([images/provider.py](src/cs_image_system/docker/images/provider.py)),
written on the kit's `ImageProviderBase`. It does every piece of the
runtime's image work: the vendor image found and pinned by digest, the
images of ours in the daemon's store, their disposal, the tags that move
on them and the release tag, the naming rules, the Packer source and
post-processor a bake uses, its source type and the build id taken from
Packer's result, and the runtime type's part of the image-source
catalog. Beside the provider are the Packer source itself
([images/packer_source.py](src/cs_image_system/docker/images/packer_source.py)),
the image as a daemon knows it, `DockerProviderSpecificImage`
([images/provider_specific_image.py](src/cs_image_system/docker/images/provider_specific_image.py)),
and the catalog part, shipped as package data
([images/data/image-sources.yml](src/cs_image_system/docker/images/data/image-sources.yml)).

### What it registers

| Class | `csis_name()` | `csis_classifier()` | Role |
|---|---|---|---|
| `DockerImageProvider` ([images/provider.py](src/cs_image_system/docker/images/provider.py)) | `docker`, the runtime type it serves | `VCT.IMAGE_PROVIDER` | The image work of the `docker` runtime type, for the runtime it is bound to. |

Entry point: `cs_image_system.plugins.runtime` → `docker-images`, the
group the runtimes are declared in; an image provider has no group of
its own. It registers no model, because a configuration declares
nothing for it.

### How the runtime's image work reaches the provider

The system and the other plugins still ask the runtime for image work:
the engine (resolution, the state query, `lineage relabel`, disposal,
release, `validate`) and the Packer builder (the source type, the source
and post-processor blocks, the build id, the retag) ask the runtime they
hold. The kit's runtime base answers each such question by asking its
`image_provider()`: the provider registered for the runtime's type in
the run, here `DockerImageProvider`, built the first time the runtime is
asked, bound to that runtime and kept for the run. So a caller that asks
the runtime needs no change, a Packer plugin released before the image
work moved here included.

The order, for every image question: the runtime class's own answer,
when it defines one; else its provider's; else the kit's default.
`DockerContainerBuilder` defines no image member of its own, so each
question reaches the provider. The provider in turn reaches the daemon
only through the runtime it is bound to (its docker call and binary,
its model's repository and the daemon's environment), typed by
`DockerDaemonCall` from the shared names.

A runtime made in code outside a run (a unit test's) has no run to find
a provider in, and answers with the kit's defaults: `DockerContainerBuilder
cannot query images`, `DockerContainerBuilder declares no packer source
type`. A test of the image work therefore builds `DockerImageProvider`
over the runtime and asks it, as the unit tests
([tests/unit/](tests/unit)) do.

Some answers are asked of a class, which has no run: the runtime type's
part of the image-source catalog (`image_source_entries()`, read from
the package the provider names in `image_source_package`,
`cs_image_system.docker.images`) and the key a base's Packer source
names the vendor's image by (`vendor_image_keys()`, the source's
`image`, which `config-drift` and `runtime-unchanged` read). The core
asks the kit's `image_class_for` which class answers each of them for a
runtime type; for `docker` it is `DockerImageProvider`, because the
runtime class answers neither itself.

Only this distribution's provider answers for `docker`: discovery
refuses, alone, an image provider for the `docker` runtime type from any
other distribution, in one line naming the runtime type and the
distribution that registers it, and the docker runtime keeps this
provider's answers. One case is not covered: when another distribution
also registers a runtime under the bare word `docker` (under a
namespace of its own), discovery refuses this provider too, and the
docker runtime answers its image work with the kit's defaults. No
installation the system ships holds such a pair. Two different providers for one runtime type, even
from one distribution, are refused together, and the runtime's plugin
with them ([what discovery refuses](../../docs/WRITING_A_PROVIDER.md#what-discovery-refuses)).
The kind itself, for a plugin author who writes a
runtime: its members are the contract's `ImageProviderProtocol`
([image_provider.py](../contract/src/cs_image_system/contract/image_provider.py)),
its defaults the kit's `ImageProviderBase`
([builder_base_image_provider.py](../base/src/cs_image_system/base/basic/builder_base_image_provider.py)),
and how a provider is written and registered is in
[WRITING_A_PROVIDER.md](../../docs/WRITING_A_PROVIDER.md).

### The image query

The daemon answers the keys `name` (a repository), `version` (a tag),
`publisher` (a registry namespace; `library` is Docker Hub's and is
dropped), `architecture` (a platform, `x86_64` → `linux/amd64`) and
`native.image` (a reference verbatim). The release catalog's `docker` block
gives every vendor family one (`almalinux:{version}`, `debian:{version}`,
...); those blocks are this part's, shipped as package data in
[`data/image-sources.yml`](src/cs_image_system/docker/images/data/image-sources.yml)
and read through `DockerImageProvider.image_source_entries()`, so the
release catalog a tree sees carries a `docker` block when the tree
declares a docker runtime (and, for the local modification tests alone,
when this plugin is the installed stand-in). The query PULLS the
reference and records its digest reference (`<repository>@sha256:...`)
as the identifier, so a vendor moving a tag shows as a move. An entry's
`image_id` pins a digest reference; a tag is refused there, because a
tag moves.

### Image query translation

What `translate_image_query()` does with each key of the system's
vocabulary (`supported_query_keys()` is the set of rows not marked
refused, the same table the cloud runtime READMEs carry). The answer is
`{"reference": "<repository>:<tag>", "platform": "<os/arch>" | None}`:
what `docker pull` takes. `validate` refuses a query that uses a refused
key before anything runs; a query that names neither `name` nor
`native.image` is refused too, because the daemon needs a reference.

| System key | Daemon's word | Note |
| --- | --- | --- |
| `name` | the repository | `almalinux`, or `<publisher>/<name>` when a publisher is named |
| `family` | refused | a registry has no image families; name the repository |
| `version` | the tag | `<repository>:<version>`; unset, the reference carries no tag and the daemon's default tag applies |
| `architecture` | `--platform` | `x86_64` and `amd64` become `linux/amd64`, `arm64` and `aarch64` become `linux/arm64`; any other word passes no platform |
| `publisher` | the registry namespace | the first value prefixes the repository; `library` (Docker Hub's own) is dropped; it is also recorded as the image's owner, `library` when none is named |
| `state` | refused | a pulled image has no state |
| `virtualization` | refused | an EC2 particular |
| `root_device` | refused | an EC2 particular |
| `tags` | refused | a pull cannot search by label |
| `newest` | refused | a tag names one image; the pull resolves it |
| `native` | `native.image` verbatim | a complete reference, used instead of `name`, `publisher` and `version`; no other `native` member is read |

### Bakes

`packer_source_type()` is `docker`, HashiCorp's docker plugin. The source
block ([images/packer_source.py](src/cs_image_system/docker/images/packer_source.py))
starts the build container from the parent image (`pull = false`: the
query pulled every vendor image, and our own builds are local), named
`csis-bake-<runtime>-<image>` so ansible reaches it by name, under `--init`,
on the runtime's network, with its machine type's limits, with `/run` a
tmpfs so the step runner never lands in the image; it `commit`s the result
with the lineage tags as `LABEL` instructions and `CMD ["sleep",
"infinity"]`. The provider adds a `docker-tag` post-processor to the
build (the final name and the floating tag, in the runtime's
repository), and the manifest records the committed image id as the
build id (`build_id_from_artifact`).

The build container's other questions are not image work: they are the
runtime's, answered by [the container answers](#the-container-answers)
of the instances part. The ansible provisioner connects with
`ansible_connection=docker ansible_host=<container name>`, passed as
`--extra-vars`, the way packer's provisioner documents for its docker
builder (`bake_ansible_vars`). Bakes run as `root`; the settle step
installs `sudo` and `python3` when the vendor image lacks them, because
every later step is written for a cloud image's unprivileged user. No
cloud-init wait, no session agent. Every tool a bake runs gets the
runtime's `tool_environment()` ([The daemon](#the-daemon)).

### Names

A build's final name is written as a tag: `image_name_as_made` replaces what
a tag cannot carry with `-`; `image_name_problem` refuses a name longer than
128 characters once made (the cut would fall where the timestamp is). A
label key is the runtime's rule ([The daemon](#the-daemon)).

### Images in the store

`query_images` lists every image labelled `csis_series`, its lineage facts
read from its labels as built with the movable tags' values on top.
`dispose_image` removes a build and every tag with it, and is REFUSED
while a container was created from it. `retag_image` moves the per-key
tags; `release_commands` moves `<repository>:<series>--<model>`. The
images' list in the runtime's inventory (`images_of`) is this part's
too: every labelled image, by its whole id, with the `csis_config` label
it carries ([The inventory](#the-inventory)).

## The instances

The instances part ([instances/](src/cs_image_system/docker/instances))
holds the containers: the instance root `tofu-docker`
([instances/root.py](src/cs_image_system/docker/instances/root.py)) and
its model ([instances/model.py](src/cs_image_system/docker/instances/model.py)),
the module the root calls
([instances/tfmodules/docker_container](src/cs_image_system/docker/instances/tfmodules/docker_container)),
and the answers a run asks the runtime about a container
([instances/containers.py](src/cs_image_system/docker/instances/containers.py)).

The instance root is the OpenTofu root for a container runtime; the
[storage part](#the-storage)'s volume root is its companion. Each root
emits one terraform root on the `kreuzwerker/docker` provider against a
release-owned module (`tfmodules/docker_container`,
`tfmodules/docker_volume`, each shipped as package data by its part and
written into a tree by `init-config`), exactly as the clouds' tofu
plugins do against theirs. The runtime is the `docker` runtime of
[the runtime part](#the-runtime): a durable host running a daemon that
speaks the Docker Engine API.

Three things are different from a cloud, and each is a recorded decision:

- **The power state is the operator's.** A container is declared with
  `must_run = false`, so the next apply leaves a stopped container stopped
  (proved against the provider), and
  with the restart policy `unless-stopped`, so a daemon restart brings back
  what was running and nothing else.
- **No first boot.** A cloud runs the launch script from user data. A
  container has no user data: the root uploads the same rendered script
  into the container when it is created (`/var/lib/csis/launch.sh`), and
  the system runs it through `docker exec` after the apply, once, the way
  it runs the accounts script. Its last act writes
  `/var/lib/csis/launch-applied`, which the verification reads.
- **Labels are fixed at creation.** A container's and a volume's labels
  cannot change in place; `lineage relabel` reports what a re-create would
  set and re-creates nothing.

### What it registers

The entry point `docker-instances` under
`cs_image_system.plugins.instance`, whose record registers the
container root's `type:` key:

| `type:` | Model | Builder | Classified as |
|---|---|---|---|
| `tofu-docker` | `TofuDockerInstanceBuilderModel` | `TofuDockerInstanceBuilder` | an instance builder |

The record also registers the tofu-roots library's `TofuVersionChecker`
(registered by its own name, `tofu`), so a tree whose only terraform
roots are container roots still has its `tofu` version checked; the
registry takes the one class from several plugins as one registration.
The module `docker_container` is declared through the
`cs_image_system.modules` entry point `docker-instances`
(`cs_image_system.docker.instances:tfmodules`); `cs-image-system modules`
lists it.

Both roots subclass the provider-neutral terraform roots of
[cs-image-system-tofu-roots](../tofu-roots/README.md#the-terraform-roots)
(`TofuInstanceBuilderBase`, `TofuStorageBuilderBase`), not the AWS
plugin's classes: the root's layout, the variables, the state binding and
the remote-state references, the module calls and outputs, the gated
plan, gate and apply sequence, the decommission whitelist, the ephemeral
sequence, the finalization hooks, the storage state machine and the
state query are the base's, and each part answers the base's hooks
with what is the daemon's own: the `docker` provider from
`kreuzwerker/docker` with an empty provider block, the module
directories `docker_container` and `docker_volume`, the resource type
`docker_container` a replacement names, the word `container`, the launch
script `launch-<label>.sh.tftpl` that is uploaded rather than passed as
user data, and the module arguments below.

### Models

#### `TofuDockerInstanceBuilderModel` (`tofu-docker`)

The fields of every tofu instance builder: `runtime` (a `docker` runtime),
`executable` (the `cfg/executables.yml` entry for tofu), `state_configuration`
(the root's state manager; `default` inherits the runtime's, else the
default), `required_plugins` (the terraform providers; with none declared the
root requires `kreuzwerker/docker` unpinned). Nothing docker-specific is
declared on the builder: the daemon's address and the machine types live on
the runtime.

#### What the roots read of the runtime

`host` or `context` (the daemon's address, which rides in the environment of
every tofu process the roots run, never in a `.tf` file), `networking.network`
(the network every container joins, by name), `machine_types` (a name to
`{cpus, memory}`; an instance's `machine_type` picks one, the runtime's
`default_machine_type` otherwise) and `repository` (where the floating tag
of a deferred image lives; the image provider gives it to each image it
makes, so the root reads it from the image).

### The container root

#### `TofuDockerInstanceBuilder` (phase `instance-generation`)

One `module "instance_<label>"` call per instance against
`tfmodules/docker_container`:

- `name` is the instance's declared name (a container's name is unique on a
  daemon, and every instance hook finds the container by it); `hostname` is
  the canonical name `<name>-NNN` the launch parameters decide;
- `image` is the pinned build (an image id, `sha256:...`), else the resolved
  provider-specific image, else the per-instance variable `<label>_image`
  that finalization fills from the packer manifest, with `image_tag` (the
  series' floating tag) as the module's fallback through a `docker_image`
  data source;
- `cpus` and `memory` are the machine type's limits (`cpus` rendered with a
  decimal point, `1.0`, because that is how the provider reads it back;
  memory in MB from docker's own spelling, `4g`);
- `labels` carry the configuration id (`csis_config`), the instance
  (`csis_instance`) and its generation (`csis_generation`); the module adds
  `csis_build` from the image it resolved;
- `volumes` map each attached storage to `{volume_name, container_path}`,
  the name by remote-state reference to the storage root's outputs;
- `launch_script` is `templatefile` over `launch-<label>.sh.tftpl`, the same
  script `launch_params.user_data_template` renders for the clouds, with the
  group's gid by the group builder's expression (a posix group's gid is a
  number of the configuration). On this runtime the script sets no hostname
  (the container was created with it) and, for a volume, formats and mounts
  nothing: the daemon mounted it, and the script makes the group's subtree
  and sets its ownership and mode. That block is the volume builder's
  answer to the storage launch hooks, through the base's platform-mounted
  default: `launch_mount()` puts `platform_mounted: true` in the mount
  record (because `platform_mounts()` is true), `launch_script_lines()` is
  the header and `mkdir`, the mount mark (`csis-mount: <mount point>
  mounted`, which `verify instance` reads back) and the subtree lines,
  `launch_tasks()` is the directory task alone, and `launch_variables()`
  is empty (nothing is read by reference at launch).

The module declares `must_run = false`, `start = true`, `init = true`, the
restart policy `unless-stopped`, and ignores later changes to `image`,
`labels`, `upload` and `memory_swap` (the daemon computes the last from
`memory`). An upgrade is a `-replace` of `module.instance_<label>.docker_container.this`
through the gate, as on the clouds; a decommission destroys the module.

Every tofu process the root runs (`fmt`, `init`, `validate`, `plan`, `apply`)
carries the runtime's `DOCKER_HOST` or `DOCKER_CONTEXT` (and the TLS pair)
in its environment; the runner script renders them as an assignment prefix
on the line, an ENC `host` as a `cs-image-system decrypt` call. The
`provider "docker"` block is empty.

For an instance `docker-test` on builder `tofu-docker-local`, the root
`generated/instance-image/tofu-docker-local/instance-generation/` holds
`instance-generation.tf` (the `terraform` block requiring `kreuzwerker/docker`,
an empty aliased provider, the variables, the remote-state data sources, the
backend file beside it), `instance-docker-test.tf` (the module call) and
`launch-docker_test.sh.tftpl` (the script).

### The container answers

The hooks the core calls about a container after the apply are runtime
questions in the contract, and a run asks them of the runtime. Their
docker answers are this part's: `DockerContainerAnswers`
([instances/containers.py](src/cs_image_system/docker/instances/containers.py)),
which the registered runtime class takes first in its bases
([The runtime](#the-runtime)), and which reaches the daemon only through
the runtime it is mixed into (`DockerDaemonCall`). Each is answered by
the container that bears the instance's name (a container's name is
unique on a daemon): `docker container inspect <name>`, where a
container of that name labelled as another configuration's reads as
absent.

- **Launch delivery** is by session (`launch_delivery`): a container has
  no first boot, so the instance root uploads the launch script at
  creation and the system runs it by exec after the apply.
- **Power state** is `.State.Status` in the system's words: `running` is
  running; `created` and `exited` are stopped (the container exists and
  can be started); `paused` is suspended; `restarting` is starting;
  `removing` is stopping; `dead` is unknown; no such container is absent.
  `start_instance` and `stop_instance` are `docker start` and `docker
  stop`, each confirmed by reading the state back.
- **Identity** is the container id (a re-create is a new id, so a new
  generation, as the ledger expects) and the hostname the container was
  given. The **boot image** is the image id the container was created
  from (`.Image`), which on this runtime is the build id itself.
- **Sessions** (`run_session_command`) are `docker exec -i -u root
  <name> bash -s` with the script on stdin; there is no ssh proxy
  command (`ssh_proxy_command` is `None`), because login is by exec.
- **Verification** (`verify_instance`) runs one exec that reports the
  launch marker (the script's last act, so its presence means every
  launch parameter applied), each declared mount point's own line from
  the container's mount table (`/proc/mounts`), and reads the image the
  container was created from against the expected build; a declared
  mount count with no mount points named fails, because a container's
  mounts are checked by name.
- **Relabel** re-creates nothing: `instance_tags` reads a container's
  labels, and since they are fixed when it is created, `retag_instance`
  refuses, naming the labels the container would carry after a
  re-create (an upgrade, or a decommission and redeclaration), which is
  the way to get them.
- **A bake's build container** is a container too: its session
  mechanism is `exec` (`session_mechanism`), its user `root`
  (`default_bake_user`, `bake_ssh_username`), its settle commands
  install `sudo` and `python3` where the vendor image lacks them
  (`bake_settle_commands`), and ansible reaches it through the daemon by
  its name (`bake_ansible_vars`, the name from the shared names'
  `bake_container_name`), as [Bakes](#bakes) describes.

The containers' list in the runtime's inventory (`containers_of`) is
this part's too: every container on the daemon, by name, with the
`csis_config` label it carries ([The inventory](#the-inventory)).

## The storage

The storage part ([storage/](src/cs_image_system/docker/storage)) holds
the volumes: the storage root `tf-docker-volume`
([storage/root.py](src/cs_image_system/docker/storage/root.py)), its
model and the volume's variables
([storage/model.py](src/cs_image_system/docker/storage/model.py)), the
module the root calls
([storage/tfmodules/docker_volume](src/cs_image_system/docker/storage/tfmodules/docker_volume)),
and the volumes' list in the runtime's inventory (`volumes_of`: every
volume on the daemon, by name, with the `csis_config` label it carries).
The root is the [instance root](#the-instances)'s companion and follows
the same rules: the neutral bases, the empty provider block, the
daemon's address in the environment, labels fixed at creation.

### What it registers

The entry point `docker-storage` under
`cs_image_system.plugins.storage`, whose record registers the volume
root's `type:` key:

| `type:` | Model | Builder | Classified as |
|---|---|---|---|
| `tf-docker-volume` | `TofuDockerVolumeStorageBuilderModel` | `TofuDockerVolumeStorageBuilder` | a storage builder |

The module `docker_volume` is declared through the
`cs_image_system.modules` entry point `docker-storage`
(`cs_image_system.docker.storage:tfmodules`); `cs-image-system modules`
lists it.

### Models

#### `TofuDockerVolumeStorageBuilderModel` (`tf-docker-volume`)

The universal fields of every tofu root's builder, as the container
root's model has them, plus `variables` (a
`DockerVolumeVariables`): `driver` (the volume driver; the daemon's
`local` when unset), `driver_opts` (its options) and `tags`, emitted as
labels under the storage item's own.

### The volume root

#### `TofuDockerVolumeStorageBuilder` (phase `storage-generation`)

One `module "storage_<label>"` call per live storage against
`tfmodules/docker_volume`: the volume's name (the storage's name as the
daemon allows it), the driver and its options when declared, and labels
(`csis_storage`, `csis_config`, one `csis_group_<group>` per allowed group,
the builder's and the item's tags). Capability type `volume`: many
containers may attach one, it is POSIX, it is not zonal (the zone comparison
has nothing to compare), and `platform_mounts` is true. A `destroyed` storage
is removed with its data (N19); the volume is not archivable yet (a volume
has no snapshot; a `tar` from a throwaway container is the obvious later
shape). The state query is `docker volume inspect` through the runtime's
docker call, where a volume of the storage's name labelled as another
configuration's reads as elsewhere.

The storage root `generated/storage/<builder>/storage-generation/`
holds the volume module calls and one `output "storage_<label>"` per
volume for the instance root to read.

### Example configuration

The instance root and the volume root together:

```yaml
# cfg/instance-builders.yml
instance_builders:
  - name: tofu-docker
    type: tofu-docker
    runtime: docker-host
    executable: open-tofu-1
    state_configuration: local-dev
    required_plugins:
      - name: docker
        source: kreuzwerker/docker
        version: ">= 3.0.0"

# cfg/storage-builders.yml
storage_builders:
  - name: docker-volumes
    type: tf-docker-volume
    executable: open-tofu-1
    runtime: docker-host
    state_configuration: local-dev
    variables:
      tags:
        project: example

# storages/volumes.yaml
storages:
  - name: scratch
    type: docker-volumes
    runtime: docker-host
    mount_point: /mnt/scratch
    groups: [pxgroup]

# instances/containers.yaml
instances:
  - name: docker-test
    image: imgfile-docker          # a posix-owned image baked on docker-host
    runtime: docker-host
    type: tofu-docker
    machine_type: small            # one of the runtime's machine_types
    storages:
      - name: scratch
        mount_point: /mnt/scratch
```

The base image the instance image descends from declares `storage_types:
[volume]` (N4: a type must be declared to be attached), and the image's
group is a posix group (an OPA group on a docker runtime is refused at
validation).

## Prerequisites and integration

The package depends on the contract and on the SDK's libraries, each
**by a range**, and on nothing else of this system:

- the kit (`cs-image-system-base`), from the version that carries the
  image-provider kind the images part registers (specification 018);
- `cs-image-system-tofu-roots`, the provider-neutral terraform roots the
  instances and storage parts subclass, with the `tofu` version checker
  the instances part registers, and `cs-image-system-hashicorp-utils`,
  whose formatter options the images part writes the Packer source
  with: both from the terraform line's version that carries the
  narrowed-field form, whose storage base takes its variables class as
  a type argument (specification 012);
- the contract, by the range of its compatible series, the rule
  [tests/test_package_metadata.py](../../tests/test_package_metadata.py)
  holds the packages of this repository to.

Each range, with its reason, is in [pyproject.toml](pyproject.toml);
beside them the package needs `python-hcl2` and `pydantic`. Its `test`
extra adds the command line with its test kit and the core plugins its
fixture declares, and the Packer image builder, which is released from
its own repository and named by the range `>=0.2,<0.3`. What the ranges promise, and how the package is held
to the SDK's declared surface, is in
[WRITING_A_PROVIDER.md](../../docs/WRITING_A_PROVIDER.md), which uses
this package as its example.

It does not depend on the AWS root
(`cs-image-system-aws-tofu-ebs-instance-plugin`) or on
`aws-runtime-plugin`: installing this plugin installs no AWS package and
no `boto3`. The proof is the neutral-root test,
[tests/test_neutral_tofu_root.py](../../tests/test_neutral_tofu_root.py),
which syncs an environment from the lock for this plugin alone and
imports, registers and constructs its roots there.

### The runtime and the images

- A daemon that speaks the Docker Engine API, reachable from the machine
  that runs the system: `docker version` against the runtime's `host` or
  `context` must answer (preflight says so in one line per daemon; the
  probe is this plugin's own `session_status` hook).
- The `docker` CLI, declared in `cfg/executables.yml` (`version: ">=24"`
  is the floor the system runs with); `--init` needs the daemon's
  `docker-init`, which every supported daemon ships.
- `packer` with the `docker` and `ansible` plugins (`required_plugins` of
  the image builder), and `ansible-playbook` on the machine that bakes:
  ansible's docker connection runs the local `docker` CLI against the same
  daemon.
- Podman's API service works as the daemon: Podman 5.8 or later, rootless
  on AlmaLinux 10 through `docker` over ssh is the proved shape, and the
  setup and what differs from Docker are in
  [docs/OPERATIONS.md](../../docs/OPERATIONS.md), "Podman as the daemon".
  A rootless Podman user needs `/etc/subuid` and `/etc/subgid` ranges.
  Podman Desktop's machine on macOS works too, rootful and beside
  OrbStack (`just test-podman-desktop-cycle` runs the cycle on it and
  fails, saying why, when no machine runs; `just test-podman
  without=podman-desktop` excludes it). Podman 6 dropped Intel-based
  macOS hosts, so such a host stays on Podman 5 and the proof there has
  an end date, kept in [REMINDERS.md](../../REMINDERS.md).
- The posix identity plugin for the groups an instance image activates; an
  OPA group is refused on this runtime.
- A tree whose only runtime is docker declares a `local` state manager; a
  tree with clouds may put the docker roots in its default manager, and
  then needs that cloud's session for them.
- The image provider needs nothing of its own: it is installed with the
  runtime, by the same distribution, and found by the runtime's type.

### The instances and the storage

- A `docker` runtime ([the runtime part](#the-runtime)) whose daemon the
  operator's shell can reach, and the `docker` CLI it names in
  `cfg/executables.yml`.
- `tofu` in `cfg/executables.yml`, and the `kreuzwerker/docker` provider,
  which `tofu init` downloads (version 3.0.0 or later; 4.6.0 proved it).
- A state manager for the roots: the runtime's `state_configuration`, often
  `local` for a tree with no cloud.
- The modules `tfmodules/docker_container` and `tfmodules/docker_volume`
  beside the configuration root (`module_source_base`, or one of them where
  `module_sources` names it); `init-config` writes them from this
  package's data, each from its part.
- `bash` on the baked image (the session runs `bash -s`). The settle
  step of a docker bake installs `sudo`, `python3` and `procps` where a
  vendor container lacks them, but not `bash`, which the vendor image
  must bring.

## Configuration reference

### The runtime and the images

See [Models](#models) for every field of the runtime, and the image
builder's reference for `type: packer-docker` in the Packer image
builder's own repository
([docs/CONFIGURATION.md](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/docs/CONFIGURATION.md));
the builder is installed by `cs-image-system[packer]`. The image
provider has no configuration of its own. An OS builder's `runtimes[]` entry on a docker runtime takes the
usual keys; its `query` may use `name`, `version`, `publisher`,
`architecture` and `native.image`, and its `image_id` is a digest
reference. `output_image_name` is the tag prefix.

### The instances and the storage

Builder entries (`cfg/instance-builders.yml`, `cfg/storage-builders.yml`):
`name`, `type` (`tofu-docker` | `tf-docker-volume`, bare or qualified as
`docker-instances/tofu-docker` | `docker-storage/tf-docker-volume`),
`runtime` (a `docker` runtime), `executable`, `state_configuration`,
`required_plugins[]` (`{name, source, version}`), `is_default`,
`description`, `tags`; the volume builder's
`variables: {driver, driver_opts, tags}`.

The instance item (`instances/*.yaml`, `type:` a `tofu-docker` builder):
`name` (the container's name and the hostname label), `image`, `runtime`,
`machine_type` (one of the runtime's `machine_types`; empty = its default),
`storages[]` (`{name, mount_point}`), `image_policy`, `ephemeral`,
`on_failure`, `teardown_after`, `userdata` (lines appended to the launch
script), `tags` (labels, fixed at creation). `availability_zone` is accepted
and compares with nothing (a daemon has no zones).

The storage item (`storages/*.yaml`, `type:` a `tf-docker-volume` builder):
`name`, `runtime`, `mount_point`, `groups[]`, `share_mode`, `public_read`,
`state` (`active` | `destroyed`; `archived` is refused: not supported yet),
`tags`. `lifecycle` is refused (no data lifecycle on a volume).

Execution knobs read through the base: `config.apply_instances` and
`config.apply_storage` (a bool, or the roots that may apply, by builder name
or runtime), `config.use_state_backends`, `config.module_source_base`.

## What it tests and verifies

The package's own suite ([tests/](tests/)) needs nothing else of this
repository: unit tests that run with only the contract, the SDK and the
package; and pipeline tests that drive a whole stubbed run over the
package's own fixture ([tests/fixture/](tests/fixture)) and compare it
with the package's own golden ([tests/golden/](tests/golden)), through
the system's published test kit (`cs_image_system.system.testing`) and
the stubs this package ships, its own test kit
`cs_image_system.docker.testing`
([testing.py](src/cs_image_system/docker/testing.py)):

- `stub(monkeypatch)` is what a test that drives a whole run over a
  fixture declaring a docker runtime hands to the system's test kit. It
  replaces the image provider's pull (a digest no registry holds), its
  image listing (nothing of ours exists) and its retag (journalled),
  and the runtime's session (a post-bake test's assertions answer
  PASS), so no test reaches a daemon and a golden pins the docker
  emission.
- `stub_daemon(monkeypatch)` installs an in-process `Daemon`, whose
  images, containers and volumes a test seeds, in place of the processes
  [runtime/daemon.py](src/cs_image_system/docker/runtime/daemon.py)
  starts, and gives the image provider and the runtime their own
  listing, retag and session back. The plugin's code then runs whole
  against it: the image provider, the container answers, the volume
  root's state query and the inventory.

`just test-docker-alone` runs the suite in an empty environment at both
ends of the SDK ranges, and `just test-quickstart` runs the
[quickstart page](../../docs/QUICKSTART.md)'s own commands, which install
`cs-image-system[docker,packer]` (the docker provider, and the Packer
image builder, which comes from the index by the `packer` extra's
range) and validate and dry-run the starter.
[WRITING_A_PROVIDER.md](../../docs/WRITING_A_PROVIDER.md) explains each
of these.

### The runtime and the images

- `validate` version-checks the `docker` executable and refuses a query key
  the daemon cannot answer, a label key it cannot carry, a build name longer
  than a tag, a `default_machine_type` that names no declared machine type,
  and a runtime that declares both `host` and `context`.
- `preflight` prints whether each docker runtime's daemon answers. The
  probe is this plugin's: the runtime class's `session_status` hook (the
  daemon's) runs `docker version` with the declared executable's binary
  against the runtime's `host` or `context` (`probe_daemon`), and
  answers the core with the engine and API versions or the first line
  of why not; a daemon that answers is present and judged, one that does
  not is absent, with the hint to start it or fix the address. The class
  also declares `DOCKER_*` as its credential prefix (set-but-empty is
  refused) and classifies `DockerUnreachable` into the one-line load
  failure below.
- The unit tests ([tests/unit/](tests/unit)) pin the names module (tags,
  repository names, movable tags), the query translation, the model's
  environment, the packer source and post-processor shapes, and the local
  target's CLI and its retried pull, without a daemon. The image work is
  asked of `DockerImageProvider` bound to a runtime the test makes; one
  case binds the runtime to a run that holds the provider and asks the
  runtime, which answers through it. The inventory is read over the test
  kit's daemon and joined from the parts' lists.
  [tests/unit/test_docker_registrations.py](tests/unit/test_docker_registrations.py)
  reads each part's record: its namespace and the classes it registers,
  by classification and name, with no key declared by two parts.
  [tests/unit/test_keeps_to_the_surface.py](tests/unit/test_keeps_to_the_surface.py)
  holds the sources and the tests to the contract, the SDK's declared
  surface and the package's own modules.
- [tests/pipeline/test_container_runtime.py](tests/pipeline/test_container_runtime.py)
  drives a dry `run --all` over this package's own fixture and checks the
  emitted docker sources, what validation refuses, the builder's answer
  for an unreachable daemon and its session hook. What the core and the
  other plugins do with a docker runtime in the system's shared fixture,
  whose one provider it is since the AWS family left for its own
  repository (an
  identity plugin's objection, the preflight's line per session) is the
  system's [tests/test_container_runtime.py](../../tests/test_container_runtime.py).
- [tests/pipeline/test_stubbed_daemon.py](tests/pipeline/test_stubbed_daemon.py)
  runs the plugin over the test kit's daemon: a container read and
  another configuration's read as absent, a session and a verification,
  our images listed, retagged with movable tags and disposed, the
  inventory with its owners, a volume looked up, an unreachable daemon,
  and two runtimes each reaching its own daemon by address.
- [tests/live/](tests/live) holds the one test that needs a real daemon:
  the modification tests of the fixture on this package's own stand-in.
  It is in no default path and no isolated run; `just test-docker-live`
  runs it, as a leg of `just full-test`, and without a daemon it fails.
- `just test-docker-bake`, a leg of `just full-test`, bakes an AlmaLinux 10
  and a Debian 12 base image and an instance image on the local daemon,
  checks the lineage and the tags, and disposes them. Without docker (a
  daemon that answers `docker info`) it fails: its test skips, and the
  strict session every pytest run here uses counts a skip as a failure,
  because a skipped test is a test that did not run. Under
  `just full-test` a missing daemon fails this leg, and every other leg
  that needs docker, by name before the first leg runs; to run the rest
  without docker, exclude it by name: `just full-test without=docker`,
  whose verdict then says `passed WITH EXCLUSIONS`.
- The bootstrap section is tested without a daemon: its discovery and
  wanting, the reach rule (an `ssh://` host or none declared is reachable;
  a socket, a context, `tcp://` and a marker are not), the quiet interview
  of the `standard-docker` starter, the guard default in a tree with a
  runtime CI cannot reach, and that no address or marker reaches the
  generated README.

### The instances and the storage

- `packages/docker-plugin/tests/`: the module arguments from a resolved,
  a pinned and a deferred provider-specific image; the machine type's
  limits; the memory and cpus spellings; the volume's module arguments and
  labels; the launch-script template on a volume mount.
- [tests/pipeline/test_container_runtime.py](tests/pipeline/test_container_runtime.py):
  a dry run over this package's own fixture emits both roots, the module
  calls, the uploaded launch script and the environment prefix on every
  tofu line; an encrypted host stays a marker in the script; the launch
  parameters record the delivery and the platform mount; the container
  answers over a stubbed daemon. The delivery of the launch script by the
  core's hook is the system's
  [tests/test_container_runtime.py](../../tests/test_container_runtime.py).
- `tests/containers/test_docker_cycle_live.py` (`just test-docker-cycle`, a leg of
  `just full-test`): the cycle on the local daemon from nothing to nothing:
  bake, launch two containers on one volume, verify, reconcile accounts,
  stop one and show the next apply leaves it stopped, start it, upgrade one
  to a new build (a new generation), decommission, destroy the volume,
  dispose the images.
- The verification of a launched container (`verify instance`): the launch
  marker, each declared mount point, the booted image, and the image's
  declared post-bake tests over the session.
- The refusal of a word qualified by a namespace no installed plugin
  has (the line [When it fails](#when-it-fails) shows for the roots'
  former words) is the system's general rule, tested in
  [tests/test_unknown_prefix.py](../../tests/test_unknown_prefix.py);
  that `docker-instances/tofu-docker` names the same root as
  `tofu-docker` is in
  [tests/test_registration_namespaces.py](../../tests/test_registration_namespaces.py).

## When it fails

Incidents that have happened, with their cause and fix, are recorded on
[INCIDENTS.md](../../docs/INCIDENTS.md); what follows keeps each
failure's symptom, its meaning and what to do.

### The runtime and the images

| Symptom | Cause | Remedy |
|---|---|---|
| `the configuration cannot load: docker runtime X: the daemon at ... cannot be reached` | The daemon is not running, or `host`/`context` names the wrong one. | Start it (OrbStack, Docker Desktop, the engine on the host) or fix the address; `preflight` shows which daemon answers. |
| `executable 'docker' is not declared in cfg/executables.yml` | The runtime's `executable` names no entry. | Declare `- name: docker` with its `binary`. |
| `image_id '...' is not a digest reference` | An entry pins a tag. | Pin `<repository>@sha256:<digest>` (`docker image inspect --format '{{index .RepoDigests 0}}'`). |
| `image ... is in use by container(s) ...` at disposal | A container stands on the build. | Decommission the container first; the image is never pulled from under it. |
| On a docker runtime, `validate` says the image-source catalog has no `docker` block for a family, or that the runtime translates nothing; a run says `DockerContainerBuilder cannot query images` or `DockerContainerBuilder declares no packer source type` | The run holds no image provider for `docker`, so the runtime answers with the kit's defaults, and the catalog has no `docker` blocks, which are the provider's: the images part was skipped at discovery, and its line, `Plugin docker-images (cs-image-system-docker-plugin) is skipped: ...`, says why. | Fix what that line names; the runtime part is not affected by it. |
| An ansible step cannot reach the container | The bake ran against a daemon other than the one the local `docker` CLI uses. | The runtime's `host`/`context` is what both read; check `DOCKER_HOST` is not also set in the shell to something else. |
| The bootstrap says `docker.runtime: ... -- no default can be derived` under `--quiet` | The tree declares no runtime of type `docker`, or the section was kept from an earlier interview of a tree that had one. | Declare the runtime, or answer `want_docker: no`. |
| `parent: lineage=<id> tag=series:<name>` in the state query on a Podman daemon | Podman spells `RepoTags` as `docker.io/<repository>:<tag>`, so a tag must be compared with its registry prefix stripped; a release that compares `RepoTags` as written reads every movable tag as missing ([the stage index](../../docs/CHANGES.md#s109) names the release that strips it). | Take a release that strips the prefix; nothing on the daemon needs repairing, the movable tags are there. |
| `a docker tag is at most 128 characters` at validate | A declared `output_image_name` is too long once the timestamp is appended. | Shorten it. |

### The instances and the storage

Incidents that have happened, with their cause and fix, are recorded on
[INCIDENTS.md](../../docs/INCIDENTS.md); what follows keeps each
failure's symptom, its meaning and what to do.

- `instance type 'tf-docker/tofu-docker' is refused: no installed plugin
  has the namespace 'tf-docker'; write 'docker-instances/tofu-docker' or
  'tofu-docker'` (or the same for `storage type
  'tf-docker/tf-docker-volume'`, naming
  `docker-storage/tf-docker-volume`): the configuration qualifies a root
  by the roots' former namespace, which no part registers since
  specification 018. Write the bare word or the qualified word the line
  names; nothing was generated or applied.
- `the daemon at ... cannot be reached`: the runtime's `host` or `context`
  does not answer; preflight says the same in one line.
- `machine_type 'x' is not one of runtime ...'s machine_types`: the instance
  names a type the runtime does not declare.
- `memory '...' is not a size docker understands`: a machine type's memory
  is not `512m`, `4g` or a number of MB.
- A plan that wants to replace a container the operator did not upgrade:
  a volume attachment changed (a detach on a container is a re-create, not
  an in-place detach as on the clouds), or `cpus`/`memory` of its machine
  type changed. The gate refuses the unwhitelisted destroy; an `upgrade
  instance` sanctions the replacement.
- `relabel: could not retag instance ...: a container's labels are fixed`:
  expected; the labels arrive with the next re-create.
- `verify ...: launch script: no completion marker`: the launch script did
  not run or failed; the next applying run delivers it again
  (`csis launch:` lines in the log say why).

## Related

- [docs/OPERATIONS.md](../../docs/OPERATIONS.md), [docs/CONFIGURATION.md](../../docs/CONFIGURATION.md)
- [packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md) (`type: packer-docker`; in its own repository, installed by `cs-image-system[packer]`), [posix-identity-plugin](../posix-identity-plugin/README.md)
- [cs-image-system-tofu-roots](../tofu-roots/README.md#the-terraform-roots):
  the provider-neutral terraform roots this plugin subclasses, their
  hooks and the version checker.
- [cs-image-system-aws-tofu-ebs-instance-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md):
  the AWS root on the same bases, for comparison; not a dependency, and
  in the AWS family's own repository.
- [instances/tfmodules/docker_container](src/cs_image_system/docker/instances/tfmodules/docker_container),
  [storage/tfmodules/docker_volume](src/cs_image_system/docker/storage/tfmodules/docker_volume):
  the modules.
- [specification 018](../../specs/018-docker-plugin-by-concern/spec.md):
  why the plugin is in parts, and the image provider's kind.
- `docs/OPERATIONS.md`: the cycle, power states and generations.
