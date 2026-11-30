# Data model: the words a query is looked up by

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md) |
**Research**: [research.md](research.md)

Nothing new is stored. This is the vocabulary the lookup works in, and
the one rule that joins a runtime's written word to the blocks that
answer it.

## The words

| Term | What it is | Example | Where it lives |
| --- | --- | --- | --- |
| **Written word** | the `type:` a runtime entry carries, as the tree wrote it | `docker` or `docker-runtime/docker` | the runtime model's `type_` (`get_type()`); recorded as written, read by every message |
| **Bare word** | the class's own name, `csis_name()` | `docker` | the class; the key of its blocks in its plugin's part |
| **Namespace** | what qualifies the class's words: from its distribution, or what its metadata names | `docker-runtime`, `aws-runtime`, `testing` | every namespace the registry holds the class under as a runtime, `registry_namespaces(reg)(cls)`, so a class two plugins carry has both; the registry's `namespace_of_class(cls)` only when it holds the class under no runtime key |
| **Runtime classifications** | the classifications a runtime's class is registered under: the plain runtimes, the clouds, the containers | | `RUNTIME_CLASSIFICATIONS` in [registry.py](../../packages/base/src/cs_image_system/base/registry.py): the one list the registry's runtimes, the catalog's namespaces and the loader read |
| **Listed word** | the word the registry lists the class by: the bare word while one class answers to it, the qualified word where two different classes do | `docker`; `one/rt` and `two/rt` for a shared `rt` | the keys of `Registry.runtime_builder_classes()`, over the runtime classifications |
| **Resolved runtime** | the one installed runtime class a written word names, with its listed word | (`docker`, `DockerRuntimeBuilder`) | found by `_names_runtime(written, listed, namespaces)` over the listed words |

*Corrected 2026-11-30 (T054): this table and the paragraph below said
a runtime's namespace was `namespace_of_class` alone and a written word
was matched by `_names_the_same` alone, which is how the design began.
The convergence runs settled the rule the code now has, written here.*

`_names_runtime`
([image_sources.py](../../packages/base/src/cs_image_system/base/image_sources.py))
is the one rule for the catalog's lookups and for the stand-in a run
names. It reads a written word by the existing rule, `_names_the_same`
in the same module: a word matches its own spelling; a bare word or a
bare listed word matches the other's bare part; two qualified words
match only when equal. Then, for a qualified written word, it checks
the namespace: it must be one of the runtime's own (`_namespaces_of`:
every namespace that is the listed word's, where the registry lists it
qualified, or one `registry_namespaces` gives, sorted). With no
namespace known,
any is taken. So `nobody/docker` names no runtime, though its bare part
is `docker`. A written word that the load accepted names exactly one
listed word (a bare word two classes share is refused at load as
ambiguous, and a namespace no plugin has is refused as unknown); a
word that names none, or more than one, resolves to nothing.

## The two layers

| Layer | Made of | Blocks keyed by | What a block lookup reads (after this change) |
| --- | --- | --- | --- |
| **Release** | each installed runtime plugin's **part**, `image_source_entries()` of its builder class | the runtime's bare word | the resolved runtime's own part only, under its bare word, when the runtime is declared, while no declared runtime is known (no tree loaded, one declaring none, or one whose declared word names no installed runtime), or when the reader is the stand-in |
| **Tree** | `cfg/image-sources*.yml`, key `image_sources` | a bare word (the documented form) or a qualified word | the entry's block under the resolved runtime's bare word, then its block under `<namespace>/<bare word>` for each of the runtime's namespaces, each landing on the one before |

What a family IS (`is`, description, versions) is read from the merge
of the declared runtimes' parts under the tree's layer, as today; only
the per-runtime block changes how it is found.

## The lookup, in order

For an OS builder entry on a runtime whose written word is `W`, family
`F`, version `V`:

1. Resolve `W` to the runtime (listed word `L`, class `C`, bare word
   `b`, namespaces `N`: every namespace that is `L`'s, where `L` is
   qualified, or one of `registry_namespaces`, sorted, so the order does
   not depend on the form written) by
   `_names_runtime`. If `W` names no installed runtime, or more than
   one, the lookup is today's: `sources[W]` in every layer.
2. Release layer, while `C` is declared, no declared runtime is known
   (as the table above says), or the reader is the stand-in: the entries of `C`'s own part that match `F`
   and `V` (the generic entry, then the version's), each giving its `b`
   block.
3. Tree layer: the matching entries the same way, each giving its `b`
   block, then its `n/b` block for each `n` in `N`, in that order.
4. Every block found lands on the one before it, key by key; `{version}`
   is filled.
5. The OS builder's own `query`, the entry's `query` and the declared
   publishers land on that, as today (`image_query()`).

With one class per bare word, steps 2 and 3 read exactly what today's
lookup reads for the bare word, so a bare tree is unchanged.

## The tree's keys, checked

A key under a tree entry's `sources` **names an installed runtime**
when it is an installed runtime's bare word, or `<namespace>/<word>`
for an installed runtime of that bare word with `<namespace>` among its
namespaces (`N` above): the keys the lookup reads (`_keys`).
`unread_tree_keys` lists each key that names none, and `validate` says
one WARNING line for each, with the entry's OS family and the installed
words. Nothing is refused for it.

## The stand-in

| Before | After |
| --- | --- |
| `stand_in_types(classes)`: the `csis_name()` of each class with a local target | the listed word of each such class (the key in `classes`) |
| `stand_in_runtime_type(classes, named)`: `named` must equal one of them | `stand_in_runtime_type(classes, named=None, *, namespaces=None)`: `named` is read by `_names_runtime`, as a tree's `type:` word is, with each class's namespaces from `namespaces` (the registry's, `registry_namespaces`), and the listed word it names is returned. A qualified `named` of another namespace names nothing; a `named` that names no stand-in, or more than one, is a `StandInChoiceError`, as is none named while two or more can serve |

Every caller passes the registry's namespaces: the catalog's
`stand_in_block`, the modification tests, `validate` and the test
kit's `test-mods --stand-in`. With one class per bare word the listed
word is the bare word: the docker family's runtime is still `docker`
everywhere it is printed. *Corrected 2026-11-30 (T054): the row said
`_names_the_same` and the two-argument form.*

## Invariants

- A bare tree's queries, fingerprints and emission do not change.
- A written word is never rewritten: messages, logs and records name it
  as the tree wrote it.
- A block is read from one plugin's part only, the part of the runtime
  the word names; another plugin's part never answers it.
- `meta-state/runtime-facts.yaml` is keyed by a runtime's name, so the
  two forms record the same facts.
