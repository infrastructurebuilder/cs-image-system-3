# Contract: the image-provider kind

What a plugin author writes against, and what the core and the kit
promise in return. Everything here is an addition: no protocol, member or
signature of the contract or the kit is removed or altered (FR-007,
FR-010). The defaults behind each choice are the plan's decisions D2 to
D7.

## The contract (`cs-image-system-contract` 0.5.8)

### The classification

`VCT.IMAGE_PROVIDER = "image_provider"` in `contract/constants.py`. There
is no model classification: an image provider has nothing a
configuration declares. `PLUGIN_TYPES` does not change (research R3).

### `ImageProviderProtocol`

In a new module, `contract/image_provider.py` (one module per kind, as
the other kinds have). It extends `PluginArtifactProtocol`
(`csis_name()` is the runtime type the provider serves;
`csis_classifier()` is `VCT.IMAGE_PROVIDER`), and declares 20 members of
its own:

| Member | Signature, as `RuntimeBuilderProtocol` declares it |
| --- | --- |
| `runtime` | the runtime the provider is bound to (a property) |
| `query_provider_image` | `(self, os_builder: Any) -> tuple[str, str, Any] \| None` |
| `query_provider_image_by_id` | `(self, os_builder: Any, image_id: str) -> tuple[str, str, Any] \| None` |
| `query_images` | `(self, series: list[str]) -> list[dict[str, Any]]` |
| `dispose_image` | `(self, build_id: str) -> bool` |
| `retag_image` | `(self, image_id: str, tags: dict[str, str]) -> bool` |
| `release_commands` | `(self, build_id: str, tags: dict[str, str]) -> Any` |
| `image_name_problem` | `(self, name: str) -> str \| None` |
| `image_name_as_made` | `(self, name: str) -> str` |
| `supported_query_keys` | `(self) -> frozenset[str]` |
| `translate_image_query` | `(self, query: ImageQuery) -> Any` |
| `packer_source_type` | `(self) -> str` |
| `packer_source_blocks` | `(self, image, *, runtime, source_type, subconfig, self_subconfig, psi, tags, final_name, pinned) -> list[str]` |
| `packer_post_processor_blocks` | `(self, image, *, runtime, source_type, subconfig, final_name) -> list[str]` |
| `build_id_from_artifact` | `(self, artifact_id: str) -> str` |
| `provider_specific_image_class` | `(self) -> type[Any]` |
| `create_provider_specific_image_resolved` | `(self, *, source_name, source_kind, identifier, owner=None, raw_query_result=None, architecture=None) -> Any` |
| `create_provider_specific_image_deferred` | `(self, *, image, subconfig, source_kind=PSISourceKind.IMAGE, architecture=None) -> Any` |
| `image_source_entries` | class method: `(cls) -> list[Mapping[str, Any]]` |
| `vendor_image_keys` | class method: `(cls) -> tuple[str, ...] \| None` |

Not members: `inventory` and `label_key_problem`, which stay runtime
questions (plan D6). The docker runtime's inventory joins three lists,
the images' among them, from the docker plugin's own parts, not through
this protocol.

`RuntimeBuilderProtocol` keeps every member it has, the 19 image members
among them: a caller may ask either.

### `protocol_for`

`contract.testing.protocol_for(VCT.IMAGE_PROVIDER)` returns
`ImageProviderProtocol`, so discovery holds every registered provider to
it and refuses a shortfall naming each member (the existing conformance
check, `loader.check_conformance`).

## The kit (`cs-image-system-base` 0.2.11)

On the kit's declared surface, recorded by `just surface-record`.

### `ImageProviderBase`

In `base/basic/builder_base_image_provider.py`.

- `ImageProviderBase(runtime)`: bound to one runtime instance, kept as
  `runtime`.
- `csis_classifier()` is `VCT.IMAGE_PROVIDER`; a provider names its
  runtime type in `csis_name()`.
- Holds the kit's default image answers, **moved** from
  `RuntimeBuilderBase`, not copied: `None` for `query_provider_image`;
  empty for `supported_query_keys`, `retag_image`,
  `release_commands` and `packer_post_processor_blocks`; the real
  bodies of `create_provider_specific_image_*`,
  `provider_specific_image_class`, `prepare_provider_specific_image`,
  `build_id_from_artifact`, `image_name_as_made`, and
  `image_source_entries` (from the class attribute
  `image_source_package`); a refusal (`NotImplementedError`) for the
  rest, as today.
  *Note (2026-12-10, T062): "the rest" is too wide. `image_name_problem`
  ("any name is fine") and `vendor_image_keys` ("not declared") answer
  `None`, as they did on `RuntimeBuilderBase` before this
  specification; neither refuses
  (`packages/base/src/cs_image_system/base/basic/builder_base_image_provider.py`).*
- Inside the base, a default that needs another image answer asks the
  runtime for it (`self.runtime.provider_specific_image_class()` in
  `create_*`), so a runtime's own answer is still heard; and every
  refusal names the runtime's class, as today's do.
- `create_*` register the image in the runtime's run, under the
  runtime's name, as today.

### The forwarding in `RuntimeBuilderBase`

- `image_provider()`: the provider registered for this runtime's type in
  its run's registry (research R5), built once and kept; when none is
  registered, an `ImageProviderBase` bound to this runtime.
- Each image member of `RuntimeBuilderBase` (the contract's 17 instance
  members above and the kit's `prepare_provider_specific_image`) answers
  by asking `image_provider()`.
- The order, for every member: **the runtime class's own answer**, else
  **its provider's**, else **the kit's default**. A runtime class that
  overrides a member answers it itself, by Python's ordinary override;
  the kit never reaches past it.

### The class-level answers

`image_class_for(runtime_cls, provider_cls, member)`, a function on the
kit's surface (its module: `base/basic/builder_base_image_provider.py`):
the class that answers one class-level question for a runtime type,
`member` naming it (`"image_source_entries"` or `"vendor_image_keys"`).
Each question is settled by itself (added 2026-12-09, from the analysis,
U1):

- for `image_source_entries`, the runtime class when it defines the
  member or sets `image_source_package`, below the kit's bases;
- for `vendor_image_keys`, the runtime class when it defines the member
  below the kit's bases;
- else `provider_cls` when given; else the runtime class.

The core calls it where it reads those answers (research R7). It takes
the classes as arguments because a class has no run to look a provider
up in.

## The core

### Discovery (`engine/loader.py`)

- `GROUP_CLASSIFICATIONS["runtime"]` gains `VCT.IMAGE_PROVIDER`: an image
  provider is declared in `cs_image_system.plugins.runtime`.
- The image-source blocks a candidate ships are read from its runtime
  classes and its providers' classes, through `image_class_for`.
- A candidate may ship blocks for the runtime types it registers **and
  the types its providers serve**, when the same distribution registers
  that type or nothing does; a block for another distribution's runtime
  type stays a collision.
- **A provider from another distribution** (added 2026-12-09, from the
  analysis, C1; Constitution VI): a provider whose runtime type a
  candidate of another distribution registers is refused at discovery,
  alone. Its plugin is skipped, in one ERROR line naming the runtime type
  and that distribution; the runtime's plugin stays usable, its answers
  unchanged.
- **Two providers for one runtime type**, of different classes, from any
  namespaces of the distribution that registers that type (or for a type
  nothing registers): both candidates skipped, one ERROR line naming both
  (`Plugins A and B are both skipped: both register the image provider
  for runtime 'docker'`); each candidate that registers that runtime
  type skipped too, its cause naming both providers. A configuration that
  uses the runtime is refused at load in the existing line: `runtime type
  'docker' is registered by <plugin>, which is installed but could not be
  used: ...`.
- A provider for a runtime type no candidate registers loads and is
  never asked.

### The readers of class-level answers

The image-source catalog (`base/image_sources.py`) and `config-drift` and
`runtime-unchanged` (`engine/commands/emission.py`) read each runtime
type's answers from `image_class_for(runtime_cls, provider_cls, member)`,
the provider class taken from the registry they already read.

## What does not change

- Every caller that asks a runtime instance for image work: the engine,
  the Packer plugin, the Ansible plugin (research R6).
- `RuntimeBuilderProtocol`, every runtime member's signature, every kit
  base's existing members, `PLUGIN_TYPES`, every configuration key.
- A runtime with no provider: every answer it gave before, from the same
  code (its own, or the kit's default from its new place).
