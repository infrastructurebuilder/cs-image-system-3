# The packages

The uv workspace is the packages under `packages/`. Each has its own
README that describes it on its own terms: what it registers, its models
and how they extend the base models, its builder's hooks, what it emits,
and one example configuration. The core and the CLI are packages too.
The tables below also list the AWS family's three packages
(`aws-runtime-plugin`, `aws-tofu-ebs-instance-plugin`, `aws-state-plugin`),
because a tree uses them like any other plugin; they are not in
`packages/`. They live in the AWS family's own repository,
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws),
which builds, tests and releases them on a version line of their own,
and their links below point there. The tables list the Google Cloud
family's three packages (`gcloud-runtime-plugin`, `gcloud-tofu-plugin`,
`gcloud-state-plugin`) the same way and for the same reason: they live in
the Google Cloud family's own repository,
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud),
which builds, tests and releases them on a version line of their own,
and their links below point there. The tables list the Okta identity
plugin (`okta-opa-plugin`) the same way and for the same reason: it is
not in `packages/` either, but in its own repository,
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta),
which builds, tests and releases it on its own version line, and its
links below point there. The tables list the Packer image builder
(`packer-plugin`) the same way and for the same reason: it was in
`packages/` until specification 023 moved it to its own repository,
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin),
which builds, tests and releases it on its own version line (its 0.2.0
was the first release from there), and its links below point there.

The workspace root is the umbrella, `cs-image-system`: no sources of its
own, a `==` pin on the core -- the CLI, the engine, the libraries and
every plugin that needs no provider account but the Packer image
builder (the OS families, ansible, bash, POSIX identity, the local
state) -- an extra per provider (`[aws]`, `[gcloud]`, `[docker]`,
`[okta]`), an extra for the Packer image builder (`[packer]`), and
`[all]` for every one of them. So
`uv pip install cs-image-system==<version>` carries no runtime and no
image builder, `'cs-image-system[aws]==<version>'` adds a runtime, and
a tree that bakes images adds `[packer]` beside its provider
(`'cs-image-system[docker,packer]==<version>'` is what the quickstart
installs). The `[docker]` extra brings the docker runtime, its image
provider and its roots, not the Packer image builder: no extra but
`[packer]` and `[all]` brings that (see "Installing a release"
in [OPERATIONS.md](OPERATIONS.md); the table from a `type:` word to its
extra is `cs_image_system.extras`, the umbrella's one module). In this
tree the `[aws]` and `[all]` extras name the AWS family by the range of
its own line rather than by a `==` pin, since it is released from its own
repository; the `[gcloud]` and `[all]` extras name the Google Cloud family
the same way, the `[okta]` and `[all]` extras the Okta plugin, and the
`[packer]` and `[all]` extras the Packer image builder (`>=0.2,<0.3`
for each); a release pins each exactly, in its
commit and its tag, at the newest TestPyPI release inside the range, and
puts the range back in the commit after. The workspace's `just init`
syncs every extra but four, `[aws]`, `[gcloud]`, `[okta]` and `[all]`,
and the commands that load a tree declaring the AWS family, the Google
Cloud family or the Okta plugin layer it in from the index for that
command alone. The `[packer]` extra is the one named by a range that
`just init` does sync: the venv takes the Packer image builder from
TestPyPI (the root's `[tool.uv.sources]` names that index for it),
because this repository's own suite still bakes through Packer (the
shared fixture, its golden emission, the docker bake legs); and
`just test-core` installs `cs-image-system[packer]` into its isolated
environment, the plugin from the index by the extra's range. How an operator installs any of them is stated once, in
["Installing a release"](OPERATIONS.md#installing-a-release). The dummy plugin
and the
contract example plugin are workspace-only: classified `Private :: Do
Not Upload`, installed through the root's `dev` group, never on the
index. Every package declares exactly the
third-party distributions its sources import, and
`tests/test_package_metadata.py` holds it to that.

How a package names its siblings depends on what the sibling is. The
contract has a version of its own and is named by the range of its
series by every package but the umbrella, which pins it exactly. The SDK's libraries (the kit, and the two terraform libraries
together) each keep a version line of their own: the core and the
plugins that release with it pin them exactly, and a provider that
stands alone, as the docker provider does, names them by a range. The
AWS family, the Google Cloud family, the Okta plugin and the Packer
image builder, each released from its own repository, name the
contract, the kit and the terraform libraries they use by ranges too
(the Packer image builder uses one of the two, `hashicorp-utils`), and
the umbrella names each by a range in turn in this tree,
pinned exactly by each release (above).
Everything else carries the workspace's one version and is pinned at it.
[WRITING_A_PROVIDER.md](WRITING_A_PROVIDER.md) says what the SDK's
version numbers promise.

## The core

| Package | What it is |
| --- | --- |
| [contract](../packages/contract/README.md) | The plugin contract: the protocols a model and a builder satisfy, the constants and field helpers a model is declared with, the lifecycle phases a hook keys on, the data carriers a hook returns. Depends on nothing of the system; the kit and the engine depend on it. A plugin is written against this package. |
| [base](../packages/base/README.md) | The kit: the base models and builder bases that implement the contract, the registry (one per run, made by the loader), the lifecycles and phases, the run context (made by the loader and bound to every builder; nothing on it loads or executes), encryption, lineage, generations, launch parameters, capabilities. Exactly what the plugins import from the core, measured; it imports nothing of the engine. Every built-in plugin depends on it; an external one need not. |
| [engine](../packages/engine/README.md) | The engine: the plugin loader, the configuration reader, the resolver, the finalizer, the lifecycle runner and its commands, meta-state on disk, the public-safe gate, the state query, releases, retention, the bootstrap. Depends on the kit; no plugin imports it. The CLI host and the umbrella depend on it. |
| [system](../packages/system/README.md) | The CLI host: the `cs-image-system` command and every subcommand. |
| [hashicorp-utils](../packages/hashicorp-utils/README.md) | A library, not a plugin, that depends on the contract and nothing else of the system: the terraform and packer collectors (providers, plugins, backends, sensitive values by reference; one instance per run, reached through the run context, never a process singleton), HCL rendering. It imports nothing of the core. |
| [tofu-roots](../packages/tofu-roots/README.md) | A library, not a plugin: the terraform roots every OpenTofu root plugin subclasses -- the root mixin (init, the gated plan → gate → apply sequence), the provider-neutral instance and storage roots (`TofuInstanceBuilderBase`, `TofuStorageBuilderBase`, their models and the `tofu` version checker) and the run hooks that check and record state locations for the core, which knows no terraform. |

## The plugins

Discovered through Python entry points (`cs_image_system.plugins.*`); each
registers model and builder classes under the classifications it claims,
and the group it declares names the kind it is: the loader refuses a
plugin that registers no class of its group's kind (a plugin may register
more than that kind -- the AWS and Google Cloud families' terraform root
plugins declare `instance` and carry their storage roots; the identity
plugins declare `group` and carry their user builders -- and one that
registers none of the named kinds declares `other`). An image provider is
declared in the `runtime` group, beside the runtimes. The docker plugin
declares each of its parts in the group of its kind: its runtime and
its image provider in `runtime`, its instance root in `instance` and its
storage root in `storage`.

| Package | Kind | `type:` keys it answers to |
| --- | --- | --- |
| [aws-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/README.md), in the AWS family's repository | runtime | `aws` |
| [gcloud-runtime-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/README.md), in the Google Cloud family's repository | runtime | `gcloud` |
| [docker-plugin](../packages/docker-plugin/README.md) | runtime and its image provider; instance and storage builders, each part registered apart | `docker` (a durable host's container daemon, reached through the Docker Engine API), whose image work (the images in the daemon's store, their tags and release, and the Packer source a bake uses) its image provider answers under no `type:` word of its own; `tofu-docker` (containers through OpenTofu's `kreuzwerker/docker` provider) and `tf-docker-volume` (named volumes); a subclass of tofu-roots' neutral roots, with no dependency on the AWS root |
| [default-os-plugin](../packages/default-os-plugin/README.md) | OS families | the family names an OS builder declares |
| [packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md), in the Packer image builder's repository | image builders | the one `packer` image builder, for every runtime (the older keys `packer-ebs`, `packer-gce` and `packer-docker` still load for one release) |
| [ansible-plugin](../packages/ansible-plugin/README.md) | modifications | `ansible` (playbooks) |
| [bash-mod-plugin](../packages/bash-mod-plugin/README.md) | modifications | `bash-remote` (script, scripts, ensure) |
| [okta-opa-plugin](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md), in the Okta identity plugin's repository | groups and users | the OPA group builder, the managed and read-only user builders |
| [posix-identity-plugin](../packages/posix-identity-plugin/README.md) | groups and users | `posix` (a group and a user builder: POSIX accounts with declared ids) |
| [aws-tofu-ebs-instance-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/README.md), in the AWS family's repository | instances and storages | the AWS terraform roots: `tofu` (instances) and `tf-aws-ebs`, `tf-aws-efs`, `tf-aws-s3` (storages); a subclass of tofu-roots' neutral roots with the `aws` provider |
| [gcloud-tofu-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/README.md), in the Google Cloud family's repository | instances and storages | the GCE terraform roots: `tofu-gce` (instances) and `tf-gcp-pd`, `tf-gcp-filestore`, `tf-gcp-gcs` (storages); a subclass of tofu-roots' neutral roots with the `google` provider, with no dependency on the AWS root |
| [aws-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md), in the AWS family's repository | state backends | `s3` |
| [contract-example-plugin](../packages/contract-example-plugin/README.md) | state backends | `inmem` (OpenTofu's in-memory state; the proof of the contract: written against the contract and nothing else, never a backend for a real tree) |
| [local-state-plugin](../packages/local-state-plugin/README.md) | state backends | `local` (a state file on disk) |
| [gcloud-state-plugin](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-state-plugin/README.md), in the Google Cloud family's repository | state backends | `gcs` (a Google Cloud Storage bucket) |
| [dummy-plugin](../packages/dummy-plugin/README.md) | extension template and test double | see its README |

**Renamed, 2026-12-04 (specification 016).** Two of the AWS family's
packages and two of the Google Cloud family's took their provider's
name, and their namespaces moved with them. The Google Cloud family's
two were first released under their new names in its 0.2.3, beside
`gcloud-runtime-plugin`, which kept its name:

| Before | After | Namespace before | Namespace after |
| --- | --- | --- | --- |
| `cs-image-system-tf-ebs-instance-plugin` | `cs-image-system-aws-tofu-ebs-instance-plugin` | `tf-ebs-instance` | `aws-tofu-ebs-instance` |
| `cs-image-system-tf-s3-state-plugin` | `cs-image-system-aws-state-plugin` | `tf-s3-state` | `aws-state` |
| `cs-image-system-tf-gcp-plugin` | `cs-image-system-gcloud-tofu-plugin` | `tf-gcp` | `gcloud-tofu` |
| `cs-image-system-gcs-state-plugin` | `cs-image-system-gcloud-state-plugin` | `gcs-state` | `gcloud-state` |

The bare `type:` words (`tofu`, `tf-aws-ebs`, `tf-aws-efs`, `tf-aws-s3`,
`s3`; `tofu-gce`, `tf-gcp`, `tf-gcp-pd`, `tf-gcp-filestore`,
`tf-gcp-gcs`, `gcs`) did not change. The storage word `tf-gcp` is one of
them and stays; only the namespace of the same spelling went. A tree
that writes a qualified word writes the new namespace
(`gcloud-tofu/tofu-gce`, not `tf-gcp/tofu-gce`); an old one is refused,
naming the qualified form that is installed. The old projects stay on
the index at their last versions and get no new release: an environment
upgraded in place is reinstalled, or has the old names uninstalled.

The exact keys, aliases and classifications are in each README's "What it
registers" section, which is written from the package's `pyproject.toml`
and its `main.py` (the docker plugin's `plugin.py`, which holds the
records of its parts). The field-by-field reference for the YAML each plugin
reads is [CONFIGURATION.md](CONFIGURATION.md).

Every plugin registers under a **namespace**, and every class it registers
is keyed by its classification, that namespace and its canonical name. A
plugin names its namespace with `PluginMetadata(namespace="...")`, or
inherits it from its distribution: the distribution name with the
`cs-image-system-` prefix and the `-plugin` suffix dropped. The docker
package names its namespaces itself, one for each of its parts, which
register apart ([its README](../packages/docker-plugin/README.md) says
what each part holds). The runtime keeps the `docker-runtime` it had
when the plugin was two packages, so a tree that wrote
`docker-runtime/docker` still loads. The roots, once both under
`tf-docker`, each have a namespace of their own now, so a word qualified
by `tf-docker` is refused, naming the qualified form that is installed.
The image provider has a namespace too, though no tree writes a word
for it. The
packages above (the AWS family's three, the Google Cloud family's three,
the Okta plugin and the Packer image builder among them, each from its
own repository) therefore register as `aws-runtime`, `gcloud-runtime`,
`docker-runtime`, `docker-images`, `docker-instances`, `docker-storage`,
`default-os`, `packer`, `ansible`,
`bash-mod`, `okta-opa`, `posix-identity`, `aws-tofu-ebs-instance`, `gcloud-tofu`,
`aws-state`, `contract-example`, `local-state`, `gcloud-state` and
`dummy`, and the plugin the engine loads first as `engine`. Two plugins may
therefore answer to one `type:` word: a tree writes the bare word while
one class answers to it, and the qualified form `<namespace>/<name>`
(`aws-tofu-ebs-instance/tofu`) when different classes do, which `validate`
says in one line. A plugin whose entry point has no distribution behind
it must name the namespace, or it is refused at discovery with the field
named: skipped, with one error line, like any plugin that cannot be used
([WRITING_A_PROVIDER.md](WRITING_A_PROVIDER.md#how-a-plugin-that-cannot-be-used-shows-itself)). The reasoning is in [the stage index](CHANGES.md#s131); the
registry's tables and the resolution rule are in
[base's README](../packages/base/README.md#the-registry).

What a tree declares is keyed the same way: an instance is registered
under its classification, the namespace of the plugin whose class it is,
its ancestry (the global id of the item it is declared in, empty for a
top-level item) and its name. A top-level name or alias is still one
instance's per table across every plugin: the emission names every
instance by its own name, so another plugin's instance under a held name
(a cloud runtime and a container runtime both named `x`) or alias is
refused at load, and a bare name never has two answers. A builder
registers what it makes
with `ctx.reg.register_built_instance`, which refuses a key or a global
id another instance holds; the one registration that replaces on purpose
is `replace_built_instance` (a runtime's provider-specific image, made
again for the same source and runtime). A tree may write any reference in
the qualified form, and the load reads it as the bare word before any
reader sees it: a foreign key is read so already, and a plain field of a
plugin's model that names instances is marked with
`metadata={REFERENCE_TARGET: VCT.<KIND>}` (`cs_image_system.base.models.references`)
to be read the same way (the okta group builder's `posix` is).

The three terraform root plugins (`aws-tofu-ebs-instance-plugin`,
`gcloud-tofu-plugin`, `docker-plugin`; the AWS family's
`aws-tofu-ebs-instance-plugin` and the Google Cloud family's
`gcloud-tofu-plugin` come from their families' own repositories, and
each depends on the released `tofu-roots` by a range) share one
implementation of the
root: the provider-neutral bases in
[tofu-roots](../packages/tofu-roots/README.md#the-terraform-roots)
own the workspace, the variables, the state binding, the module calls,
the gated runner lines, the finalization hooks and the state query, and
each plugin subclasses them and answers the hooks with its provider,
its modules and its module arguments. No root plugin depends on another
provider's root plugin: `gcloud-tofu-plugin` and `docker-plugin` do not
depend on `aws-tofu-ebs-instance-plugin`, so installing either installs
neither the AWS root nor `aws-runtime-plugin` nor `boto3`. The change is
recorded in the stage index under
[a provider-neutral terraform root](CHANGES.md#s120).

### What a runtime provides

A runtime plugin registers a runtime builder class under its `type:` key
(the contract's `RuntimeBuilderProtocol`, with defaults on the core's
`RuntimeBuilderBase`). Besides the instance hooks a tree's declarations
exercise, seven things are asked of the CLASS itself, before or without a
tree, so that the core can name no runtime and still carry the release's
knowledge of each. Every one has a default that answers nothing, so a
runtime declares only what it has. Of these, `image_source_entries()`
and `vendor_image_keys()` are image work: a runtime that gives its image
work to an image provider of its own (the docker runtime does; the
contract's [`image_provider`](../packages/contract/README.md) module is
the kind) may leave both to the provider's class, and the core asks the
class the kit's `image_class_for` names for each, the runtime class when
it answers for itself, else its provider's
([the kit's README](../packages/base/README.md#builder-base-classes-and-hooks)).

- `image_source_entries()`: the runtime's part of the release-owned
  image-source catalog (CONFIGURATION 5a), the blocks keyed by its own
  type, read from the plugin's package data (`data/image-sources.yml`
  beside its code). The core merges, by family, what the runtimes a tree
  declares answer, and reads from that merge what a family IS (a runtime
  installed and not declared has no say). A runtime's own blocks
  are read from its own part, not from the merge, whether the tree
  writes its `type:` bare or qualified, so two plugins that register one
  bare runtime word each answer for their own runtime (CONFIGURATION 5a
  is the reference). A runtime that ships none answers an empty list.
- `local_test_target()`: a factory `factory(image, executables)` for the
  throwaway target the local modification tests run on, or `None` for a
  runtime that offers none. Offering one is what makes a runtime a
  stand-in. With one installed the modification tests use it and say so;
  with two or more they need one named (`test-mods --stand-in <type>`)
  and fail until it is; with none they did not run, which is a failure
  unless the caller asked for the exclusion (`--allow-not-run`). The core
  reads the tests' stand-in block from the catalog under the chosen
  runtime's type and hands the factory the tree's executables so the
  plugin can find its CLI. The docker runtime plugin is the one that
  offers a target today.
- `session_status(settings, executables)`: the session the runtime will
  use, read from its caches and never a credential value: a
  `SessionStatus` saying what was read, a fixed expiry when one is
  readable, whether the credential renews itself, the command that renews
  it, or that nothing was found. `settings` is the entry as written (or
  the model's fields), so `preflight` can ask before a tree loads. A
  runtime that needs no session answers `None` and prints nothing. A
  state-backend builder class answers the same question (the `s3` and
  `gcs` backends reach their cloud's reading through the registry by its
  type key, without importing the runtime's package).
- `credential_environment_prefixes()`: the prefixes of the environment
  variables its tools read credentials from; `preflight` adds them to its
  check for a variable that is set and empty, reported by name.
- `network_facts()` and `adopt_network_facts(facts)` (both optional; the
  core reaches them through `getattr`, so a runtime that has neither is
  neither asked nor judged): a loaded configuration never reaches a
  cloud, so the check of a runtime's networking declaration against its
  account is split in two. `network_facts()` is the ONLINE half, called
  by every real run and by `validate --online` on the builder instance:
  it checks the declaration (a `default` network resolves to the
  account's default; every declared subnet must be in it; on AWS every
  declared security group must exist) and answers the facts the
  declaration resolved to -- `network`, the declared `subnets` (and
  `security_groups`) it checked, `checked_at` -- which the core records
  under the runtime's name in `meta-state/runtime-facts.yaml`. Small and
  public-safe: the ids the tree already declares, never the account's
  inventory. A failure (lapsed credentials) propagates and is classified
  through `classify_failure` into the same one line a load-time failure
  gets. `adopt_network_facts(facts)` is the OFFLINE half, called by every
  load with the runtime's recorded entry (`{}` when none): it takes the
  recorded network into the model when the declaration says `default`
  and answers the problems the record leaves -- nothing recorded, a
  declared id the record never checked, a concrete network that differs
  from the recorded one -- which a validator reports, each naming
  `validate --online`. The helpers `facts_of` and `coverage_problems` in
  `cs_image_system.base.network_facts` build both answers; the cloud
  runtime plugins use them.
- `classify_failure(exc)`: the one-line form of a load-time failure that
  is this plugin's to explain (lapsed credentials, an unreachable daemon,
  a missing key pair), as a `LoadFailureReport` with its exit code. This
  one is every builder's, not only a runtime's: the OPA group builder
  names its missing key pair. The core asks every registered builder
  class about every exception in a failure's cause chain and prints the
  first answer.
- `secret_patterns()`: the shapes of the runtime's own secrets that must
  never reach a public repository, as named regular expressions (an
  access key id's prefix and length, a service-account key id). The
  public-safety scan adds them to the rules it carries itself (tokens,
  PEM bodies, an age identity, a literal `TF_VAR_*=` value).
- `vendor_image_keys()`: the keys of the runtime's packer source for a
  base that name the vendor's image as the generation resolved it (the
  docker image provider's `image`, AWS's `image-id` filter). When the vendor
  publishes again, a base not yet baked names the new image, and the
  committed emission differs by that line alone: `config-drift` (over
  every installed runtime's keys) and `runtime-unchanged` (over the named
  runtime's) read a difference on these keys and nothing else as that
  move, say so, and pass. A runtime that has not declared answers `None`
  and the core reads the keys it read before runtimes declared theirs
  (AWS's and Google Cloud's), so a family released before the hook keeps
  its reading.

### What a plugin may import

A plugin is written against `cs-image-system-contract` and the declared
surface of the SDK: the kit and the two terraform libraries, each of
which lists what a plugin may use in its `surface` module.
[WRITING_A_PROVIDER.md](WRITING_A_PROVIDER.md) is the guide: what a
provider is made of, what it may import and how to check it, how it
names the SDK by a range, where its tests live and how to run them
alone. Everything else a plugin needs
of a run it reads from the context it is handed at `bind(ctx)`, typed as
the contract's `RunContextProtocol`: the collections and paths, the
meta-state, and the services under `ctx.services`, each a protocol sized
by what plugins use (`lineage`, `launch`, `secrets`, `files`, `commands`,
`images`, `identity`, `storage`, `workspaces`, `scope`, `cli`,
`lifecycles`, `meta_state`). The words a plugin reads and writes (tag
names, the enrollment variable, the mount mark, storage states, gid
policies, power states, the secret marker type) are the contract's
vocabulary modules; the hooks entry point and the bootstrap facts protocol
are the contract's too. What a plugin may use of the kit is what the kit's
`surface` module declares, and `tests/test_plugins_keep_to_the_surface.py`
holds every plugin to it; no plugin fetches the process's current context
or registry, and the process keeps neither. A model method that needs
something of its run is handed it (the caller passes `ctx.config`, or the
runtime builder, or the image provider that answers its image work, gives
the image what it needs in
`prepare_provider_specific_image`), and a state backend's `session_status`
is handed the run's runtime classes by the preflight
(`runtime_classes`, the third parameter the kit's `StateBuilderBase`
adds). The
contract's protocols hold what a plugin calls on the core's objects and
what the core calls on a plugin's, nothing mirrored from the base classes
for its own sake; a plugin that falls short of its kind's protocol is
refused when the plugins are discovered, by name and by member, and is
skipped: the plugins beside it load.

### What a plugin adds to the command line

The console script `cs-image-system` owns the root command and its
built-in sub-apps (`run`, `verify`, `state`, ...). A plugin whose work
needs a command of its own -- a token only its client can mint, a login
proof only its client can drive -- registers one entry point in the group
`cs_image_system.commands`. The entry point is a callable that returns a
list of the contract's `CommandMount` records
([`contract/commands.py`](../packages/contract/src/cs_image_system/contract/commands.py));
the console script reads every installed entry point when it starts and
mounts each record, so the command appears exactly when the plugin is
installed and is absent otherwise (`cs-image-system --help` lists what is
there). A mount is one of two things:

- a **sub-app**: `CommandMount(name="workload", app=<a typer.Typer>)`
  adds the whole sub-app under the root. With `deferred_load=True` the
  sub-app's commands decide for themselves whether the configuration tree
  loads: they find a `deferred_load` callable in the typer context's
  `obj` and call it when they need the tree (the okta-opa plugin's
  `workload token` takes its names from the environment, because the probe
  workflow runs on a checkout with no configuration, and loads only when a
  name is missing);
- a **command under an existing sub-app**: `CommandMount(name="login",
  path=("verify",), callback=<a function>)` adds `cs-image-system verify
  login`; the callback's signature and docstring make its options and help
  the way any typer command's do, and it loads the tree the way the
  enclosing sub-app does.

The shared-command rule: two plugins may mount the *same* callback (the
same function object) or the same sub-app object under the same name and
path, and the script mounts it once -- `verify login` is one callback in
the core (`cs_image_system.engine.commands.login_proof.verify_login_command`)
that every identity plugin mounts, so the proof is there whichever
identity plugin a tree installs. A *different* callback or sub-app under a
name is never a silent replacement. Two plugins that mount different
things under one name are both skipped, with one error line that names
both; a plugin that takes a built-in command's name is skipped alone.
The script still starts, and `--help` still answers. The examples: the okta-opa plugin's
[`cli.py`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/src/cs_image_system/okta_opa_plugin/cli.py)
mounts the `workload` sub-app (`describe`, `token`, `probe`) and `verify
login`; the posix-identity plugin's
[`cli.py`](../packages/posix-identity-plugin/src/cs_image_system/posix_identity_plugin/cli.py)
mounts `verify login`.

## The README contract

Every package README ends with the same four sections, in this order, so
a reader finds the same thing in the same place in every package; only a
`## Related` section may follow them.
[tests/test_docs_contract.py](../tests/test_docs_contract.py) holds
every README to the contract and checks that every relative link in the
READMEs, in this file, in the root README, in the starter trees'
CI setup guide and in [DAILY_DRIVER.md](DAILY_DRIVER.md) resolves.

| Section | Answers |
| --- | --- |
| `## Prerequisites and integration` | what must exist outside the system before the plugin works (accounts, roles, APIs, tools, credentials, network), and how the plugin finds it -- which field or variable; "nothing" is an answer |
| `## Configuration reference` | every field the plugin reads, with type, default and meaning, in tables; fields accepted but not read, named as such; then the variations: what the plugin does differently by declaration (ephemeral or durable, pinned or follow, ensure or script, encrypted or clear, one runtime or another, dry or real) |
| `## What it tests and verifies` | what the plugin checks, when (at load, validate, generation, apply, after apply, in the state query), and where the verdict lands; "nothing" is an answer |
| `## When it fails` | the failures the plugin produces, what each means, where to look, what to do; failures that have actually happened first, with their dates |

The sections are written from the package's models, builders, tests and
`pyproject.toml` and from the two manuals, never from memory; where a
README and the code disagree, the code wins and the README is corrected.
Where the choice is between a little more explanation and a little less,
the README errs on the side of more.
