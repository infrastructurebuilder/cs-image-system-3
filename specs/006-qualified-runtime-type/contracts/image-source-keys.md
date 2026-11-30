# Contract: the words an image source answers

**Feature**: [spec.md](../spec.md) | **Plan**: [../plan.md](../plan.md) |
**Data model**: [../data-model.md](../data-model.md)

Two interfaces change: what a tree may write as a key under
`image_sources[].sources` (read by an adopting team and an operator),
and what the kit's catalog answers for a runtime's word (read by the
kit's own models and the engine; not on the kit's declared surface).
The plugin contract (`packages/contract`) does not change, and no
plugin's part changes: a plugin keeps keying its blocks by its bare
runtime word.

## 1. A tree's `cfg/image-sources*.yml`

```yaml
image_sources:
  - family: debian
    sources:
      docker:                       # the bare word: every runtime of this word, either form
        publisher: ["library"]
        name: debian
        version: "{version}"
      docker-runtime/docker:        # a qualified word: this namespace's runtime only,
        version: "{version}-slim"   # landing on the bare block, key by key
```

| A key | Answers | Notes |
| --- | --- | --- |
| a runtime's bare word (`docker`) | every runtime of that bare word, whether the runtime is written `docker` or `docker-runtime/docker` | the documented form; unchanged for a bare tree |
| `<namespace>/<word>` of an installed runtime (`docker-runtime/docker`), `<namespace>` any one the registry holds the runtime's class under as a runtime | that runtime only, written either way; lands on the same entry's bare block | the one way to give two runtimes of one bare word (story 3) different blocks |
| a word no installed runtime registers (`awz`, `nobody/docker`) | nothing | `validate` prints one WARNING line naming the entry's OS family, the key and the installed runtime words. Not a refusal |

Keys are lowercased at load, as today. The landing order across
entries is unchanged: the release's generic entry, the release's entry
for the version, the tree's generic entry, the tree's entry for the
version; inside one tree entry, its bare block, then its qualified
block.

## 2. The kit's catalog: `ImageSourceCatalog`

[`packages/base/src/cs_image_system/base/image_sources.py`](../../../packages/base/src/cs_image_system/base/image_sources.py)

| Member | Before | After |
| --- | --- | --- |
| `block(family, version, runtime_type, *, beside_declared=False)` | `runtime_type` is the exact key in every layer | `runtime_type` is a written word, bare or qualified. It is resolved to the installed runtime it names (`_names_runtime`: the word's bare part, and a qualified word's namespace one of the runtime's own); the release layer answers from that runtime's own part under its bare word (while the runtime is declared, while no runtime is declared, or with `beside_declared`), the tree layer under the keys of section 1. A word that names no installed runtime, or more than one, is looked up exactly, as before |
| `stand_in_block(family, version)` | the block keyed by the stand-in's `csis_name()` | the block of the stand-in runtime, found by its listed word with the registry's namespaces; the same block for one class per bare word |
| `stand_in_types(classes)` (module function) | each stand-in's `csis_name()` | each stand-in's listed word (its key in `classes`), one per class: a class two plugins carry, listed by two words, by the first of them sorted |
| `stand_in_runtime_type(classes, named=None, *, namespaces=None)` (module function) | `stand_in_runtime_type(classes, named=None)`: `named` must equal a `csis_name()` | `named` is read bare or qualified by `_names_runtime`, each class's namespaces from `namespaces`; the listed word it names is returned. A qualified `named` of another namespace names nothing; one that names no stand-in, or more than one, is a `StandInChoiceError`. Every caller passes `registry_namespaces(reg)` |
| new: `registry_namespaces(reg)` (module function) | absent | a reader of `reg` answering, for a class, every namespace the registry holds it under as a runtime (classification in `RUNTIME_CLASSIFICATIONS`), sorted; the registry's `namespace_of_class` when it holds it under no runtime key |
| new: `unread_tree_keys()` | absent | a read-only method over the tree's entries: each (family, key) whose key names no installed runtime, for `validate`'s warning |
| new: `RUNTIME_CLASSIFICATIONS` ([registry.py](../../../packages/base/src/cs_image_system/base/registry.py)) | absent | the classifications a runtime's class is registered under, read by `Registry.runtime_builder_classes()`, `registry_namespaces` and the engine's loader |

*Corrected 2026-11-30 (T054)*: the table gave the stand-in's rule and
the namespaces as they were before the convergence runs (a runtime's
one namespace, `stand_in_runtime_type` without `namespaces`). The rows
above are the rule the code now has. None of these names is on the
kit's declared surface.

Unchanged: `set_declared`, `effective_family`, `knows`, `families`,
`default_entries`, `tree_entries`, `layers`, `merge_entries`'s result
for parts that do not share a bare word, and every message's wording
of the runtime's word (as written).

## 3. `validate`

[`check_image_sources`](../../../packages/engine/src/cs_image_system/engine/commands/validate.py):

- no entry is refused for want of an image source when the bare word's
  block would answer it (FR-001);
- the refusal for an entry with no source in any layer stays, naming
  the runtime's type as written (FR-006);
- one WARNING per tree key that names no installed runtime (FR-004).

## 4. The bootstrap interview's facts

[`runtimes_of_type(facts, word)`](../../../packages/engine/src/cs_image_system/engine/bootstrap/facts.py)
and `first_runtime_name(facts, prefer=...)`: a declared runtime whose
`type` is `word`, or `<namespace>/<word>`, is a runtime of that type
(lowercased). The name part is read by the kit's `bare_name`, which
splits at the first `/`: `one/two/beta` has the name part `two/beta`,
so it is not a runtime of the type `beta`. `first_runtime_name`'s
`prefer` reads the same words, with the runtime's aliases. The
`FactsProtocol` a plugin's section reads is the contract's and does not
change; only what it answers does.

*Corrected 2026-11-30 (T058)*: the section said `<anything>/word`,
which `one/two/beta` would have matched for `beta`; the rule above is
the one the code has.
