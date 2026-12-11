# Writing a provider

This is the one guide to writing a provider for `cs-image-system`: a
package that adds a place images are baked and machines are run (a
cloud, a container daemon), with the OpenTofu roots that go with it.
Its example throughout is the docker provider,
[packages/docker-plugin](../packages/docker-plugin/README.md), which
is built and tested exactly as described here. An identity plugin, a
state backend or a modification builder follows the same rules; only
what it registers differs.

A provider written this way can be tested with nothing else of this
repository beside it, and can be installed beside any other provider
without changing what the other does.

## What a provider is made of

A provider is one distribution. The docker provider's is
`cs-image-system-docker-plugin`, and its
[pyproject.toml](../packages/docker-plugin/pyproject.toml) declares
everything the system needs to find it:

| It declares | Where | For docker |
| --- | --- | --- |
| The runtime type | an entry point in `cs_image_system.plugins.runtime` | `docker` |
| An image provider, if the runtime gives its image work to one ([below](#giving-a-runtimes-image-work-to-an-image-provider)) | an entry point in `cs_image_system.plugins.runtime` | the provider for `docker`, under the entry point `docker-images` |
| The instance roots | an entry point in `cs_image_system.plugins.instance` | `tofu-docker` |
| The storage roots | an entry point in `cs_image_system.plugins.storage`, or beside the instance roots in theirs | `tf-docker-volume` |
| The Terraform modules its roots call | an entry point in `cs_image_system.modules` for each directory of package data that holds them | [instances/tfmodules/](../packages/docker-plugin/src/cs_image_system/docker/instances/tfmodules) and [storage/tfmodules/](../packages/docker-plugin/src/cs_image_system/docker/storage/tfmodules), each with the root that calls it |
| Its part of the image-source catalog | `data/image-sources.yml` in the package that its runtime class, or its image provider's class, names as `image_source_package` | the `docker` blocks, in [images/data/image-sources.yml](../packages/docker-plugin/src/cs_image_system/docker/images/data/image-sources.yml) |
| A setup section, if it has one | an entry point in `cs_image_system.bootstrap` | the container-host section |
| Commands, if it has any | an entry point in `cs_image_system.commands` | none |

Each entry point in a `cs_image_system.plugins.*` group names an
`initialize` function that returns the plugin's metadata: the model
and builder classes it registers and the `type:` word each answers
to. One distribution may hold several import packages, or one package
in several parts that release together. Docker's is one package,
`cs_image_system.docker`, with a subpackage for each concern: the
runtime (`runtime/`: reaching the daemon and describing it), its
images (`images/`, the image provider), the instances (`instances/`,
the container root and the answers about a container) and the storage
(`storage/`, the volume root). Each part is registered by an entry
point of its own. The parts import nothing of each other but the
module they share, `names.py`: the docker naming rules, the runtime
type's word, and the daemon's call as a protocol the parts are typed
against. The wiring,
[plugin.py](../packages/docker-plugin/src/cs_image_system/docker/plugin.py),
holds each part's registration record and composes the runtime class
the run registers: the daemon, with the instances part's answers about
a container mixed in, and an inventory joined from what the images,
instances and storage parts each list of their own (the labelled
images, the containers, the volumes).

**Kinds.** A plugin that brings an enrollment kind (what a machine
does at first boot to enroll with an identity agent) or a field kind
(a late-binding behaviour for configuration fields) declares it in its
metadata, beside its classes: `enrollment_kinds`, a sequence of the
contract's `EnrollmentKind`, and `field_kinds`, a mapping from a kind's
name to its `FieldKindHandler`. On the kit's metadata base class these
are two properties a subclass overrides; both are empty by default. The
system registers the declared kinds once, after the plugins are
discovered, and only for a plugin it accepts, so a plugin that is
skipped leaves no kind behind. A plugin cannot register a kind by a
call, and the four field kinds of the system's own (`fk`, `templated`,
`deferred_list`, `deferred_list_fk`) are no plugin's to declare. A
plugin that declares one of those, declares one kind twice, or
declares a kind (of either sort) with an empty name is refused at
discovery and skipped, the line naming the plugin and the kind. The
example is the Okta plugin's `OktaTypes`, which declares the
`sftd-token` enrollment kind; the plugin is no longer in this
repository but in its own,
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta),
and the class is in its
[`main.py`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/src/cs_image_system/okta_opa_plugin/main.py).

Everything a provider needs at run time ships in its own
distribution, the Terraform modules included. A provider never relies
on a file that lives in another package.

**The namespace.** What a plugin registers carries a namespace: the
one its metadata names, or else the distribution's name with
`cs-image-system-` and `-plugin` dropped. Docker's parts each name
their own, one namespace per part, in their records in
[plugin.py](../packages/docker-plugin/src/cs_image_system/docker/plugin.py).
The runtime's is `docker-runtime`, the namespace it had when it was a
distribution of its own, so a configuration that wrote
`docker-runtime/docker` still loads. The namespace the roots shared
before they became parts of their own (specification 018) is no longer
registered: a word qualified by it is refused at load, in one line
that names the words to write instead (for the container root,
`docker-instances/tofu-docker` or `tofu-docker`). Renaming a namespace
has that cost for every configuration that wrote a word qualified by
the old one, so keep the namespaces you have published. A
configuration may write a `type:` word bare (`docker`)
while only one installed plugin registers it, and qualified
(`docker-runtime/docker`) always. Your model's `type_` holds its
class's registered word, whichever form the tree wrote (the rule is in
[CONFIGURATION.md, 1.2](CONFIGURATION.md#12-type-aliases-and-is_default)),
and that word is `<namespace>/<word>` where two plugins register
different classes under the same word. A runtime is the one exception:
its `type_` keeps the word the tree wrote, bare or qualified, and the
image-source catalog resolves that word where it reads it
(specification 006). Copy `type_` into your records and comments; a
runtime that needs its bare word takes it from its plugin's own
constant, never from `type_`, since a tree may have written it
qualified. A word an external tool reads never comes from `type_`
either: take it from your plugin's own constant, or from your backend
kind. A state backend's root label, and a consumer's remote-state
`backend`, are your backend kind's `type`, the word OpenTofu reads.

## Giving a runtime's image work to an image provider

A runtime's image work is what it does with images rather than with
machines: finding the vendor's image an OS builder entry asks for,
listing, retagging, disposing of and releasing the system's own
images, the rules an image name keeps on it, and what a bake on it
needs from Packer (the source type, the source and post-processor
blocks, and the build id read from Packer's result). A runtime may
answer all of that itself, as the AWS and Google Cloud families'
runtimes do. Or it may give it to an **image provider**: a class of
its own that answers the image work of one runtime type, as the docker
runtime does. Nothing else about the runtime changes; its machines,
sessions and bake user stay its own questions.

The members an image provider answers are those of the contract's
`ImageProviderProtocol`, declared in
[`contract/image_provider.py`](../packages/contract/src/cs_image_system/contract/image_provider.py).
This guide lists none of them: the
[contract's README](../packages/contract/README.md#the-surface) says
where each protocol's members are declared and why they are kept, and
the [kit's README](../packages/base/README.md#builder-base-classes-and-hooks)
describes the base classes a plugin builds on.

### Writing one

- **Its base.** Subclass the kit's `ImageProviderBase`, from
  [`base/basic/builder_base_image_provider.py`](../packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py),
  which is on the kit's declared surface. The base sets the
  classification, the contract's `VCT.IMAGE_PROVIDER`
  (`image_provider`), and holds the kit's default answers: what a
  runtime with no provider says, most of it "cannot" or nothing.
  Override what your platform can do.
- **Its name.** `csis_name()` returns the runtime type the provider
  serves, the same word its runtime registers: docker's provider,
  `DockerImageProvider` in
  [images/provider.py](../packages/docker-plugin/src/cs_image_system/docker/images/provider.py),
  answers `docker`.
- **Its runtime.** A provider is built with the runtime it answers
  for, and keeps it as `runtime`. A default that needs another image
  answer asks that runtime for it, and a refusal names the runtime's
  class, so a caller sees what it saw before the work moved. Docker's
  provider reaches the daemon only through its runtime.
- **Its registration.** Register it in a record of its own, returned
  by an entry point in the runtime group
  (`cs_image_system.plugins.runtime`) of the distribution that
  registers the runtime. Docker's is the entry point `docker-images`,
  whose record in
  [plugin.py](../packages/docker-plugin/src/cs_image_system/docker/plugin.py)
  registers the provider alone. A run finds a runtime's provider by the
  runtime's type, whichever record holds it (the test kit's container
  double registers its provider in its runtime's own record), and no
  configuration writes a word for it.

### Who answers an image question

The kit's runtime base finds the provider registered for its type in
its run (`image_provider()`), builds it once for that runtime and
keeps it. Every image question asked of a runtime is still asked of
it, by the core and by the Packer plugin, so a caller that asks a
runtime has no need to know a provider exists, and a Packer plugin
released before image providers existed bakes as it did. (The answers
asked of a class, below, are read another way.) The runtime answers each question in this
order:

1. the runtime class's own answer, when the runtime class defines that
   member itself;
2. else its image provider's;
3. else the kit's default, `ImageProviderBase`'s.

So a runtime that keeps one of its own image answers is still heard
for that one, with a provider registered. A runtime made in code,
outside a run, has no run to find its provider in, and gets the kit's
defaults: a unit test of image work builds the provider on a runtime
and asks it (`DockerImageProvider(runtime)`).

### The answers asked of a class

Some image answers are asked of a class, not of a runtime:
`image_source_entries()` (the runtime type's part of the image-source
catalog, by default the `data/image-sources.yml` of the package named
by `image_source_package`) and
`vendor_image_keys()` (which keys of the bake's source name the
vendor's image, read by `config-drift` and `runtime-unchanged`). A
class has no run to find a provider in, so the core asks the kit's
`image_class_for(runtime_cls, provider_cls, member)` which class
answers each, one question at a time: the runtime class when it
answers that question itself (for the catalog, by defining
`image_source_entries` or naming an `image_source_package`; for the
keys, by defining `vendor_image_keys`), else the provider's class,
else the runtime class. Discovery, the catalog, `config-drift` and
`runtime-unchanged` all read the answers this way. A runtime that gives its image work to
a provider names the catalog's package on the provider: docker's names
`cs_image_system.docker.images`, whose `data/image-sources.yml` holds
the `docker` blocks. A plugin may ship the blocks of the runtime types
its providers serve, when the same distribution registers that type,
or nothing does.

### What discovery refuses

- A provider class that falls short of `ImageProviderProtocol` is
  refused, naming the class, the protocol and each member it lacks or
  answers with other parameters, as a runtime or a root is held to
  its own protocol.
- A provider for a runtime type that a plugin of **another
  distribution** registers is refused, alone, in one line naming the
  runtime type and that distribution. A provider is used only from the
  distribution that registers its runtime, so installing one never
  changes the answers of another plugin's runtime; that runtime loads
  and answers as it did without it.
- **Two providers of different classes for one runtime type**, from
  two namespaces of the runtime's distribution or for a type nothing
  registers, are both skipped, in one line naming both and the runtime
  type; the same class registered by two plugins is one provider, and
  both load. A plugin that registers two different providers for one
  type by itself, in records of two namespaces, is refused. Either way
  the plugin that registers that runtime is skipped with them, its
  cause naming them, so a configuration that uses the runtime is
  refused at load, in one line saying the runtime's plugin is installed
  but could not be used, and why. It is never run on the kit's defaults
  without a word.
- A provider for a runtime type that nothing registers loads, and no
  runtime ever asks it.

The lines these are written in are those of
[How a plugin that cannot be used shows itself](#how-a-plugin-that-cannot-be-used-shows-itself).

## What it may import

A provider's sources import three things and nothing else of this
system:

1. **The contract**, `cs_image_system.contract`: everything public in
   it.
2. **The SDK's declared surface.** The SDK is three libraries: the
   kit (`cs_image_system.base`) and the two Terraform libraries
   (`cs_image_system.hashicorp_utils`, the HCL builder and the
   collectors; `cs_image_system.tofu_roots`, the base classes for
   roots). Each ships a declaration of what a plugin may use, in its
   `surface` module: the names it may import, and the
   underscore-prefixed members of the library's classes it may
   override or call (the hooks).
3. **Its own packages**, and those of a plugin it declares as a
   dependency.

It never imports the engine (`cs_image_system.engine`), the command
line (`cs_image_system.system`) or another provider.

A provider's tests may import one thing more, the test kit
(`cs_image_system.system.testing`).

### Checking it

The kit carries the check. It reads source files and never imports
them, and it reads each library's declaration from the library that is
installed:

```sh
python -m cs_image_system.base.surface check src
python -m cs_image_system.base.surface check --tests tests --source src
```

Each finding is one line: the file, the line, what was reached and
why it is not allowed. Docker runs the same check as two tests, so it
runs wherever the suite runs:
[tests/unit/test_keeps_to_the_surface.py](../packages/docker-plugin/tests/unit/test_keeps_to_the_surface.py).

If a provider needs something the surface does not list, the answer
is to add it to the library's declaration in a change to that
library, which is an addition and raises the last number of its
version. Reaching past the surface is not an answer: nothing promises
that what is found there will still be there.

## How it depends on the SDK

A provider declares the contract and each SDK library it uses **by a
range** covering one middle number, never by an exact version. The form,
with `M` the middle number it is written against and `M+1` the next:

```toml
dependencies = [
    "cs-image-system-contract>=0.M,<0.M+1",
    "cs-image-system-base>=0.M,<0.M+1",
    "cs-image-system-hashicorp-utils>=0.M,<0.M+1",
    "cs-image-system-tofu-roots>=0.M,<0.M+1",
]
```

The docker provider's own lines, with the values in force today, are in
its [pyproject.toml](../packages/docker-plugin/pyproject.toml); each
library's current version is in its own manifest.

The range means something because the SDK's libraries keep one rule
about their versions:

- **Removing or altering anything on a declared surface raises the
  middle number** (`0.M.x` to `0.M+1.0`).
- **Anything else raises the last number** (`0.M.x` to `0.M.x+1`): an
  addition to a surface, a fix, a change behind it.

So a provider that passes its tests against the first release of a
middle number works with every later release of it, and a range of
`>=0.M,<0.M+1` says exactly that. The kit is on
one version line; the two Terraform libraries share another. Neither
follows the version of the system as a whole.

Each library keeps a baseline of its surface as it stood when its
middle number began, and a test in the library compares the two, so
the rule is held by a check and not by care. Inside this repository
`just surface-check` runs it for all three, and a release is refused
while it fails.

A provider tests itself at **both ends** of its range: the lowest
version it claims to work with and the highest. The low end is where
a provider learns that it has begun to use something a later release
added, and must raise the bottom of its range.

## Where its tests live

Everything a provider's tests need lives in the provider's own
directory. Docker's:

| Path | Holds |
| --- | --- |
| [tests/unit/](../packages/docker-plugin/tests/unit) | Tests that need the contract, the SDK and the package, and nothing else. They are what runs at the low end of the range, so nothing they need may sit in a `conftest.py` above them. |
| [tests/pipeline/](../packages/docker-plugin/tests/pipeline) | Tests that drive a whole run through the test kit. |
| [tests/live/](../packages/docker-plugin/tests/live) | Tests that need the real thing (here, a container daemon). They are in no default path and no isolated run; a recipe of their own runs them (`just test-docker-live`), as a leg of `full-test`, and they fail without it. |
| [tests/fixture/](../packages/docker-plugin/tests/fixture) | A configuration that declares this provider and no other. |
| [tests/golden/](../packages/docker-plugin/tests/golden) | What a run over the fixture emits, pinned byte for byte. |
| [tests/regen_golden.py](../packages/docker-plugin/tests/regen_golden.py) | Rewrites the golden, on purpose (`just golden-regen docker`). |
| [docker/testing.py](../packages/docker-plugin/src/cs_image_system/docker/testing.py) | The provider's stub: what answers in place of its calls to the outside world. |

**The stub ships in the package**, not in its tests. It is a function
that takes a test's `monkeypatch` and replaces the provider's own
calls to a daemon or a cloud. Shipping it means the provider's own
suite and any suite that runs it beside other providers use the same
answers.

**The fixture declares only this provider**, plus the core plugins
whose `type:` words it needs (an image builder, an OS family, a state
backend, an identity). The package's `test` extra names those plugins
and the command line with its test kit. The ones built in this
repository are pinned to its version. The Packer image builder is
released from its own repository on its own version line, so the extra
names it by a range of that line, as the umbrella's `packer` extra does:

```toml
[project.optional-dependencies]
test = [
    "cs-image-system-system[testing]==<version>",
    "cs-image-system-packer-plugin>=0.2,<0.3",
    # ... one line per core plugin the fixture declares
]
```

It does not name the top-level `cs-image-system` package, which lists
the provider in an extra of its own: a dependency in both directions
is a cycle no release can order.

**The golden is the provider's own.** When an intended change moves
the emission, regenerate it and read the rewritten files one by one;
a golden regenerated to make a test pass is how a defect becomes the
expected output.

**What stays outside.** A provider's suite tests the provider. What the
core or another plugin does with it beside other providers (an identity
plugin's objection to a container runtime, the preflight's line for each
session) needs more than the provider installed, and is tested where
those providers are installed together: in this repository's `tests/`
for the providers its workspace installs (the docker family, the
always-installed plugins, and the Packer image builder, which is
released from its own repository but which `just init` installs into
this workspace from the package index, because this repository's own
suite bakes through it), and in a family's own repository for what that
family does beside them.

## What the test kit gives it

`cs_image_system.system.testing` drives a whole run over a fixture
with nothing outside the process touched. It names no provider and
imports none.

| It offers | For |
| --- | --- |
| `Run(tmp_path, monkeypatch, fixture=..., stubs=(...))` | A private copy of the fixture, with none of a run's output, loaded, with every external command recorded instead of executed, a fixed clock and the fixture's own test identity. `run("all")` drives the lifecycles. |
| `copy_fixture`, `stub_core`, `load_context`, `drive_lifecycles` | The same in separate steps, for a test that needs to stand between them. |
| `emitted(generated, meta_state)`, `assert_matches(golden, emitted, ...)` | Comparing what a run emitted with a golden, with a unified diff per file on a difference. |
| `validation_errors(ctx)` | What `validate` would print for a loaded configuration; empty when it is valid. |
| `encrypted(config_root, plaintext)` | A value as an `ENC[age:...]` marker the fixture's test identity opens, for a test that declares a secret. |
| `run_mod_tests(ctx, images=...)` | The modification tests on the stand-in an installed runtime offers, as `test-mods` runs them. It reaches a real target, so it belongs in a provider's `tests/live`. |
| `broken_neighbour(monkeypatch)` | A plugin that fails to import, installed beside the one under test for the length of one test. |
| `isolation.process_unchanged()` | A context manager that fails, naming what changed, if a block leaves the environment, the working directory, `sys.path` or the root logger other than it found them. |
| `isolation.root_logger_restored` | A fixture's body that puts the root logger back after each test; a suite applies it in its `conftest.py`. |
| `double` (a module of the kit) | A runtime type that exists only inside a test run, for a fixture that should declare no provider at all. Its image work is answered by an image provider of its own, registered beside it. |

A pipeline test is short. This is the whole of docker's golden test:

```python
def test_the_emission_matches_the_family_golden(family_run, golden_dir):
    run = family_run()
    summary = run.run("all", apply=True)
    assert summary.ok, summary.error
    kit.assert_matches(golden_dir, kit.emitted(run.generated, run.meta_state),
                       regenerate_with="just golden-regen docker")
```

`family_run` is the suite's own fixture, in
[tests/pipeline/conftest.py](../packages/docker-plugin/tests/pipeline/conftest.py):
it makes a `Run` over the provider's fixture with the provider's
stubs.

Two more tests are worth having in every provider, and docker has
both. [test_broken_neighbour.py](../packages/docker-plugin/tests/pipeline/test_broken_neighbour.py)
shows that a broken plugin installed beside the provider changes
nothing: the fixture validates and the run emits the golden.
[test_leaves_the_process_alone.py](../packages/docker-plugin/tests/pipeline/test_leaves_the_process_alone.py)
shows that loading and running the provider changes nothing
process-wide that another plugin could observe.

The test kit never skips. A test that cannot run fails.

## Running its tests alone

The workspace's own environment cannot show that a provider stands
alone, because every package is installed in it. The proof is a run
in an environment that holds only the provider and what it declares:

```sh
just test-docker-alone
```

It builds the wheels and runs docker's suite three times, each in an
empty environment of its own:

| Run | Holds | Runs |
| --- | --- | --- |
| High end, in place | The package, its dependencies and its `test` extra, the SDK at the highest version of its range | The whole suite |
| High end, from a copy | The same, with the package's directory copied outside the workspace and built there | The whole suite |
| Low end | The package, the contract and the SDK at the lowest version of its range | The unit tests, the surface check among them |

A run fails when no test was collected, when any test was skipped, or
when any failed. For each SDK library it says where the version came
from, in one of two forms:

```text
cs-image-system-base <version> from the index
cs-image-system-base <version> from this repository's build (development install)
```

The second form is a development install, and is never to be read as
proof against a release. No container daemon is needed: the suite's
runs are stubbed.

The same suite also runs in the workspace's environment, beside the
other providers this repository holds, as part of `just pytest`, against
the same golden.
Passing in both places is what shows that installing other providers
beside this one does not change what it emits.

One more check covers what a person who installs the provider gets:

```sh
just test-quickstart
```

It runs the [quickstart page](QUICKSTART.md)'s own commands against the
built wheels, in a temporary tool directory: they install
`cs-image-system[docker,packer]` (the Packer image builder, which is
not built here, comes from the package index by the `packer` extra's
range), write the
[standard-docker](examples/standard-docker) starter with the installed
command, and run `validate` and a dry `run --all` on it. This one needs
a container daemon that answers, and it fails without one.

The recipes and what each needs are listed in the recipe table of
[OPERATIONS.md](OPERATIONS.md).

## How a plugin that cannot be used shows itself

An installed plugin that cannot be used is treated as absent, never
as a reason for the system to stop. The command continues, one line
at ERROR names the plugin and the cause, and every command on a
configuration that does not use the plugin works as if it were not
installed.

```text
Plugin <name> (<distribution>) is skipped: failed to import: <error>
Plugin <name> (<distribution>) is skipped: refused: <reason>
Plugins <a> (<distribution>) and <b> (<distribution>) are both skipped: both register <what>
```

A plugin is skipped when:

- its entry point does not import, or its `initialize` raises;
- it is **refused**: a class it registers does not satisfy the
  contract's protocol for its kind, it sits in an entry-point group
  whose kind it does not register, it has no namespace, it declares a
  field kind of the system's own, it declares one kind twice, it
  declares a kind with an empty name, or what it registers cannot be
  loaded, on its own or beside the plugins found before it (the
  registry's own words follow). A plugin is also refused when it
  registers an image provider for a runtime type that a plugin of
  another distribution registers, registers different image providers
  for one runtime type by itself, or registers a runtime type that has
  more than one image provider ([above](#what-discovery-refuses));
- it **collides** with another plugin. Two plugins that claim one
  thing are both skipped, so the outcome never depends on which was
  found first. The things that can collide are a registered class
  under one namespace and name, an entry-point name within a group, a
  command, a setup section, an enrollment kind or a field kind that
  two plugins declare differently (one declared alike by both is one
  registration, and both load), an image-source block for a runtime
  type another plugin registers (except a block for a runtime type its
  image provider serves, when the same distribution registers that type
  or nothing does), and the image provider of one runtime type, when
  two plugins register different classes for it.

A configuration that needs a skipped plugin fails validation, and the
message says the plugin is installed and why it could not be used. It
does not suggest installing it:

```text
 - <kind> type '<word>' is registered by <plugin>, which is installed but could not be used: <cause>
```

Two cases are refusals of the thing asked for, not skips. Two
distributions that ship a Terraform module directory of one name are
refused when modules are read, naming both. Two plugins that register
one bare `type:` word under different namespaces both load, and a
configuration that writes the bare word is asked to write one of the
qualified forms.

For a provider's author this means three things. Choose names that
are yours: the namespace comes from the distribution, so module
directories, commands and section names are where a clash can happen.
Keep per-run state on the run, through
`ctx.plugin_state("<namespace>/<name>", factory)`, never in a module
variable. And change nothing process-wide: not the environment, not
the working directory, not the logging.

## Where the rest is

- The protocols a model and a builder satisfy, and the phases a hook
  keys on: the [contract's README](../packages/contract/README.md).
- The base classes and what the run context offers: the
  [kit's README](../packages/base/README.md).
- The collectors and the HCL builder: the
  [hashicorp-utils README](../packages/hashicorp-utils/README.md).
  The base classes for roots: the
  [tofu-roots README](../packages/tofu-roots/README.md).
- The smallest plugin there is, written against the contract and
  nothing else: the
  [contract example plugin](../packages/contract-example-plugin/README.md).
- Every package, with what it registers: [PLUGINS.md](PLUGINS.md).
