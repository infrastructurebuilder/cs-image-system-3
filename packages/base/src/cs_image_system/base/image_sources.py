# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The image-source catalog: where a vendor image comes from, per family
and runtime type, in the system's query vocabulary
(``cs_image_system.contract.image.ImageQuery``).

Two layers, one lookup. The release-owned default catalog is the union of
what the INSTALLED runtime plugins ship as package data: for each runtime
type, the class that answers for it (the runtime builder class, or its
image provider's class: :func:`image_class_for`) answers
``image_source_entries()`` with that type's part (the blocks keyed by the
runtime type), and ``packaged_default_entries`` merges those by family. The core itself names no runtime: a runtime that is not
installed contributes nothing, and a new runtime brings its own part. A
tree's ``image_sources:`` entries (``cfg/image-sources*.yml``) are the
second layer, by family and version: what a family IS lands on the merged
catalog's, and a block lands on the block of the runtime it names, read
from that runtime's own part (below), not on the merge. An entry may say
what its family IS (``is: rhel``): everything that branches on a family
reads that, so a custom family (``rhel-from-jerry``) is treated as what
it is while its query is its own.

A block is looked up by (family, version, runtime type), the runtime type
being the word a tree wrote, bare (``rt``) or qualified
(``some-plugin/rt``). The word is resolved to the one installed
runtime it names, and that runtime's blocks are read: from its OWN part
of the release's layer, under its bare word, and from the tree's layer
under its bare word and then under a qualified key of each namespace
the registry holds it under as a runtime (``some-plugin/rt``), which
lands on the bare key's block key by key. So either form of the word
reads the same blocks, and two runtimes that share a bare word from two
plugins each read their own plugin's (specification 006). Within a
layer an entry naming the version lands on the generic entry for the
family, and the tree's layer lands on the default's. A runtime type
with no block in either layer answers None; the OS builder's own
``query`` and its runtime entry's may still provide one, and
``validate`` refuses the entry when nothing does, and names a tree key
that names no installed runtime
(:meth:`ImageSourceCatalog.unread_tree_keys`). The one placeholder,
``{version}``, is filled at lookup.

The local modification tests read one more thing here: the STAND-IN
block, the block of the one installed runtime that offers a local test
target (``local_test_target()``), named by the word the registry lists it
by. A stand-in named for the run is read by the same rule as a tree's
``type:`` word (bare or qualified, its namespace the runtime's own);
``container_reference`` turns that block into an image reference a
container tool can pull.
"""
from __future__ import annotations

import logging
from collections.abc import Callable, Iterable, Mapping
from dataclasses import field
from importlib.resources import files
from typing import TYPE_CHECKING, Annotated, Any

import yaml
from pydantic import Field, TypeAdapter
from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.contract.constants import VCT
from cs_image_system.contract.image import ImageQuery
from cs_image_system.contract.image_sources import (  # noqa: F401 - re-exported: the words are the contract's
    IMAGE_SOURCES_KEY,
    PACKAGED_CATALOG_FILE,
    container_reference,
)
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.contract.names import safe_name

from .registry import NAMESPACE_SEPARATOR as REGISTRY_SEPARATOR
from .registry import RUNTIME_CLASSIFICATIONS, bare_name, split_qualified

if TYPE_CHECKING:
    from .registry import Registry

log = logging.getLogger(__name__)



@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class ImageSource:
    """One entry under ``image_sources:``."""

    family: str
    is_: Annotated[str | None, Field(alias="is")] = None
    versions: list[str] = field(default_factory=list)
    description: str | None = None
    #: runtime type -> a query in the system's vocabulary (``{version}`` allowed)
    sources: dict[str, dict[str, Any]] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.family = str(self.family).strip().lower()
        if not self.family:
            raise ValueError("image_sources: an entry needs a family")
        if self.is_ is not None:
            self.is_ = str(self.is_).strip().lower() or None
        self.versions = [str(v).strip() for v in (self.versions or []) if str(v).strip()]
        parsed: dict[str, dict[str, Any]] = {}
        for runtime_type, block in dict(self.sources or {}).items():
            key = str(runtime_type).strip().lower()
            if not isinstance(block, dict):
                raise ValueError(f"image_sources: family {self.family}: the `{key}` block must be a mapping")
            # the keys are checked here, at load, so a catalog with a key the
            # system does not know is refused before any runtime is asked
            ImageQuery.from_mapping(block, where=f"image_sources: family {self.family}, `{key}` block")
            parsed[key] = dict(block)
        self.sources = parsed

    def effective_family(self) -> str:
        return self.is_ or self.family

    def matches(self, family: str, version: str | None) -> bool:
        if self.family != str(family).strip().lower():
            return False
        return not self.versions or str(version or "").strip() in self.versions

    def block(self, runtime_type: str) -> ImageQuery | None:
        raw = self.sources.get(str(runtime_type).strip().lower())
        return ImageQuery.from_mapping(raw) if raw is not None else None

    def runtime_types(self) -> list[str]:
        return sorted(self.sources)


_ADAPTER = TypeAdapter(ImageSource)


def structure_entries(entries: list[Any], *, where: str) -> list[ImageSource]:
    """A list of raw entries (or ImageSource instances) as ImageSource objects."""
    out: list[ImageSource] = []
    for idx, raw in enumerate(entries or []):
        if isinstance(raw, ImageSource):
            out.append(raw)
            continue
        try:
            out.append(_ADAPTER.validate_python(raw))
        except Exception as e:
            raise ValueError(f"{where}: image_sources entry {idx} ({(raw or {}).get('family', '?') if isinstance(raw, dict) else raw!r}): {e}") from e
    return out


def packaged_entries_of(package: str) -> list[Mapping[str, Any]]:
    """The raw entries of ``<package>/data/image-sources.yml``, the file a
    runtime plugin ships its part of the catalog in: what the class that
    answers for a runtime type (the runtime builder class, or its image
    provider's class: :func:`image_class_for`) returns from
    ``image_source_entries()``. Empty when the package ships no such
    file."""
    resource = files(package) / "data" / PACKAGED_CATALOG_FILE
    if not resource.is_file():
        return []
    doc = yaml.safe_load(resource.read_text()) or {}
    return [dict(e) for e in (doc.get(IMAGE_SOURCES_KEY) or []) if isinstance(e, Mapping)]


def _runtime_entries(classes: Mapping[str, type]) -> list[tuple[str, list[ImageSource]]]:
    """Each runtime's part, read from the class that answers for it (the
    runtime's class or its image provider's, :func:`image_class_for`) and
    structured so that an error names the runtime whose file carries it,
    in name order for a deterministic merge."""
    out: list[tuple[str, list[ImageSource]]] = []
    for name, cls in sorted(classes.items()):
        hook: Any = getattr(cls, "image_source_entries", None)
        answered: Any = hook() if callable(hook) else None
        raw: list[Mapping[str, Any]] = list(answered or [])
        if raw:
            out.append((name, structure_entries(raw, where=f"the {name} runtime's {PACKAGED_CATALOG_FILE}")))
    return out


def merge_entries(parts: list[tuple[str, list[ImageSource]]]) -> list[ImageSource]:
    """The runtimes' parts as one catalog, merged by (family, versions):
    ``sources`` is the union by runtime type; ``description``, ``is`` and
    ``versions`` are the first non-empty value, a later part that says
    something else logged at WARNING and ignored. Families keep the order
    in which they were first seen.

    A runtime type's block that two parts give DIFFERENTLY is a collision,
    and neither wins: the block is left out of the merged family and one
    ERROR line names both parts, so what the merge says never depends on
    which part was read first. One runtime's own part that gives a block
    twice, differently, is the same collision, and its line names that
    part twice (:func:`_each_owns`). (Discovery already skips both plugins
    when one ships a block for a runtime type the other registers, unless
    the block is for a runtime type its image provider serves and that
    type's runtime comes from the same distribution or from none; this is
    the same rule for whatever reaches the merge.) Two runtimes that share a
    bare word from two plugins, each giving its own block for it, are not
    a collision and no line is said: a query reads each runtime's blocks
    from its own part (:meth:`ImageSourceCatalog.block`), never from the
    merge, so neither block is lost."""
    merged: dict[tuple[str, tuple[str, ...]], dict[str, Any]] = {}
    owners: dict[tuple[str, tuple[str, ...]], str] = {}
    block_owner: dict[tuple[tuple[str, tuple[str, ...]], str], str] = {}
    collided: set[tuple[tuple[str, tuple[str, ...]], str]] = set()
    for name, entries in parts:
        for e in entries:
            key = (e.family, tuple(e.versions))
            raw = merged.get(key)
            if raw is None:
                merged[key] = {"family": e.family, "versions": list(e.versions), "is": e.is_,
                               "description": e.description, "sources": {k: dict(v) for k, v in e.sources.items()}}
                owners[key] = name
                for runtime_type in e.sources:
                    block_owner[(key, runtime_type)] = name
                continue
            for attr, mine in (("is", e.is_), ("description", e.description)):
                if not mine:
                    continue
                if not raw[attr]:
                    raw[attr] = mine
                elif raw[attr] != mine:
                    log.warning(f"image sources: family {e.family}: the {name} runtime says {attr}={mine!r}, "
                                f"the {owners[key]} runtime said {raw[attr]!r}; keeping the first")
            for runtime_type, block in e.sources.items():
                slot = (key, runtime_type)
                if slot in collided:
                    continue
                if slot not in block_owner:
                    raw["sources"][runtime_type] = dict(block)
                    block_owner[slot] = name
                elif raw["sources"][runtime_type] != dict(block):
                    if not _each_owns(runtime_type, block_owner[slot], name):
                        log.error(f"image sources: family {e.family}: the {block_owner[slot]} and {name} runtimes both "
                                  f"register image-source block {runtime_type!r}, differently; neither is used")
                    del raw["sources"][runtime_type]
                    collided.add(slot)
    return structure_entries(list(merged.values()), where="the release's image-source catalog")


def _each_owns(runtime_type: str, first: str, second: str) -> bool:
    """Whether two parts that give a block for ``runtime_type`` are two
    runtimes of that bare word, each giving its own (the parts are named by
    the words the registry lists their runtimes by). One runtime's own part
    that gives the block twice, differently, is not: it is a collision."""
    return first != second and bare_name(first).lower() == runtime_type == bare_name(second).lower()


def packaged_default_entries(classes: Mapping[str, type]) -> list[ImageSource]:
    """The release-owned catalog: the parts the classes in ``classes`` ship
    (each runtime's word mapped to the class that answers for it, the
    runtime's own or its provider's), merged by family. The caller says which classes: the
    run's catalog hands the runtimes a configuration declares, or every
    installed one's while no configuration is loaded
    (:meth:`ImageSourceCatalog.set_declared`)."""
    return merge_entries(_runtime_entries(classes))


# ------------------------------------------------------------ who answers the class-level image questions

#: The questions about a runtime type's images that are asked of a class, which has no run to find a
#: provider in, and the names by which a runtime class answers each one itself.
_ANSWERED_BY: dict[str, tuple[str, ...]] = {
    "image_source_entries": ("image_source_entries", "image_source_package"),
    "vendor_image_keys": ("vendor_image_keys",),
}
#: The modules whose classes are the kit's bases and the contract's protocols: a name defined there is a default.
_KIT_MODULES = ("cs_image_system.base.", "cs_image_system.contract.")


def _defined_below_the_kit(cls: type, name: str) -> bool:
    """Whether the nearest class in ``cls``'s MRO that defines ``name`` is
    one of a plugin's (or a test's), not the kit's or the contract's. An
    ``image_source_package`` of None names no package and does not count."""
    for klass in cls.__mro__:
        if name in vars(klass):
            if name == "image_source_package" and vars(klass)[name] is None:
                return False
            return not klass.__module__.startswith(_KIT_MODULES)
    return False


def image_class_for(runtime_cls: type, provider_cls: type | None, member: str) -> type:
    """The class that answers one class-level image question for a runtime
    type, ``member`` naming it (``"image_source_entries"`` or
    ``"vendor_image_keys"``). Each question is settled by itself: the
    runtime class when it answers it below the kit's bases (for the
    catalog, by defining ``image_source_entries`` or naming an
    ``image_source_package``; for the keys, by defining
    ``vendor_image_keys``), else ``provider_cls``, its image provider's
    class, when it has one, else the runtime class. Declared on the kit's
    surface from ``basic.builder_base_image_provider``."""
    names = _ANSWERED_BY.get(member)
    if names is None:
        raise ValueError(f"{member!r} is not a class-level image question: one of {sorted(_ANSWERED_BY)}")
    if provider_cls is None or any(_defined_below_the_kit(runtime_cls, name) for name in names):
        return runtime_cls
    return provider_cls


def image_provider_class_for(reg: Any, runtime_cls: type) -> type | None:
    """The image provider class ``reg`` holds for ``runtime_cls``'s runtime
    type (its ``csis_name()``), from whichever namespace registered it;
    None when it holds none, or ``reg`` is no registry (a test's stand-in).
    Discovery lets at most one provider class through for a runtime type."""
    lookup = getattr(reg, "get_model", None)
    name = getattr(runtime_cls, "csis_name", None)
    if not callable(lookup) or not callable(name):
        return None
    found: Any = lookup(VCT.IMAGE_PROVIDER, name())
    return found


#: What a registry knows of a runtime class's namespaces: every namespace
#: it holds the class under as a runtime (:func:`registry_namespaces`).
Namespaces = Callable[[type], Iterable[str]]


def registry_namespaces(reg: Any) -> Callable[[type], tuple[str, ...]]:
    """Every namespace ``reg`` holds a class under AS a runtime, sorted:
    each key of its table of registered classes whose class it is and
    whose classification is a runtime's (``RUNTIME_CLASSIFICATIONS``),
    so a class two plugins carry has both, and a namespace that holds the
    class under another classification is not the runtime's. A registry
    that keeps no such table, or holds the class under no runtime key,
    answers the one namespace it keys the class's instances by
    (``namespace_of_class``), and one that says neither answers none (any
    namespace is then taken as the class's own). Read when asked, so a
    class registered later is seen."""
    def namespaces(cls: type) -> tuple[str, ...]:
        models = getattr(reg, "models", None)
        if isinstance(models, Mapping):
            held = sorted({str(key.namespace) for key, registered in models.items()
                           if registered is cls and getattr(key, "classification", None) in RUNTIME_CLASSIFICATIONS})
            if held:
                return tuple(held)
        of_class = getattr(reg, "namespace_of_class", None)
        return (str(of_class(cls)),) if callable(of_class) else ()
    return namespaces


def _namespaces_of(listed: str, of_class: Iterable[str]) -> tuple[str, ...]:
    """The namespaces a runtime's words are qualified by: the listed word's,
    where the registry lists it qualified, and those its class is
    registered under (``of_class``), each once, sorted: so a class two
    plugins carry, listed by each one's qualified word, has the same
    namespaces in the same order whichever word it is listed by."""
    return tuple(sorted({ns for ns in (split_qualified(listed)[0], *of_class) if ns}))


def _names_runtime(word: str, listed: str, of_class: Iterable[str]) -> bool:
    """Whether a written ``type:`` word names the runtime the registry lists
    as ``listed``, whose class is registered under the namespaces
    ``of_class``: the rule ``set_declared`` reads a word by
    (:func:`_names_the_same`), and for a qualified word, its namespace one
    of the runtime's own. With no namespace known any is taken. The one
    rule for the catalog's lookups and for the stand-in a run names."""
    if not _names_the_same(word, listed):
        return False
    namespace = split_qualified(word)[0]
    known = _namespaces_of(listed, of_class)
    return namespace is None or not known or namespace in known


class StandInChoiceError(ValueError):
    """The local stand-in cannot be settled: more than one installed runtime
    can serve and none was named, or the one named cannot serve. The message
    is the one line a command prints."""


def _stand_ins(classes: Mapping[str, type]) -> dict[str, tuple[str, ...]]:
    """Each runtime builder class in ``classes`` that has declared itself a
    local stand-in, ONCE: its first listed word in sorted order -> every
    word ``classes`` lists it by, sorted. A class two plugins carry beside
    another class of its bare word is listed by both plugins' qualified
    words, and is still one stand-in. The one rule for which word stands
    for such a class."""
    words: dict[type, list[str]] = {}
    for listed, cls in classes.items():
        hook = getattr(cls, "local_test_target", None)
        if callable(hook) and hook() is not None:
            words.setdefault(cls, []).append(str(listed))
    return {min(listed): tuple(sorted(listed)) for listed in words.values()}


def stand_in_types(classes: Mapping[str, type]) -> list[str]:
    """The runtime types that have declared themselves a local stand-in,
    sorted, one per class: the word ``classes`` (a registry's
    ``runtime_builder_classes()``) lists each runtime builder class by whose
    ``local_test_target()`` is not None -- the bare word, or the qualified
    word where two plugins share the bare one, and for a class listed by
    several words the first of them (:func:`_stand_ins`). Returning a
    target factory from that hook is the declaration; nothing else makes a
    runtime a stand-in."""
    return sorted(_stand_ins(classes))


def stand_in_runtime_type(classes: Mapping[str, type], named: str | None = None, *,
                          namespaces: Namespaces | None = None) -> str | None:
    """The runtime type whose catalog block the local modification tests
    read and whose target they run on. With exactly one stand-in among
    ``classes`` it is that one. With two or more, ``named`` says which,
    and none named is a :class:`StandInChoiceError`: the choice is never
    made by name or by order. ``named`` is read bare or qualified, as a
    tree's ``type:`` word is, and the word it names is returned;
    ``namespaces`` (the registry's, :func:`registry_namespaces`) says
    each class's own namespaces, so a qualified ``named`` of another
    namespace names nothing. A class listed by several words is one
    stand-in (:func:`_stand_ins`), named by any of them. ``named`` that
    cannot serve, or names more than one, is the same error. None when no
    installed runtime offers a local target."""
    stand_ins = _stand_ins(classes)
    offered = sorted(stand_ins)
    if named:
        hits: list[str] = []
        for first in offered:
            known = namespaces(classes[first]) if namespaces is not None else ()
            said = [word for word in stand_ins[first] if _names_runtime(named, word, known)]
            if said:
                hits.append(said[0])
        if len(hits) > 1:
            raise StandInChoiceError(f"stand-in: {named} names {', '.join(hits)}; name one of them")
        if not hits:
            raise StandInChoiceError(
                f"stand-in: {named} cannot serve; "
                + (f"those that can: {', '.join(offered)}" if offered else "no installed plugin can"))
        return hits[0]
    if len(offered) > 1:
        raise StandInChoiceError(f"stand-in: {', '.join(offered)} can both serve; name one with --stand-in")
    return offered[0] if offered else None


class ImageSourceCatalog:
    """The two layers and the lookups over them. One per run, like the
    registry: the loader makes it over the run's registry (whose runtime
    classes the release layer is read from) and hands it to the run
    context as ``ctx.image_sources`` and, through the run's converter, to
    every OS model it structures; the tree's entries are set on it once
    the configuration is parsed. The process holds none.

    The release layer is read from the runtimes a configuration DECLARES,
    once the loader has said which (:meth:`set_declared`): what a family
    is, and its blocks, are then the same whichever other providers are
    installed beside the declared ones. Until it is said -- a command with
    no configuration loaded -- the layer is every installed runtime's. The
    one reader that looks past the declared runtimes is the stand-in for
    the local modification tests (:meth:`stand_in_block`), which is an
    installed runtime by its nature and adds only its own blocks."""

    def __init__(self, reg: Registry) -> None:
        self._reg = reg
        self._declared: frozenset[str] | None = None
        self._releases: dict[frozenset[str], list[ImageSource]] = {}
        self._parts: dict[str, list[ImageSource]] = {}
        self._tree: list[ImageSource] = []
        #: the stand-in the caller named for this run, when more than one
        #: installed runtime can serve (:func:`stand_in_runtime_type`)
        self.named_stand_in: str | None = None

    # A catalog is an identity object, like the registry it reads: a model
    # copy keeps its handle to the run's catalog and never clones it.
    def __deepcopy__(self, memo: dict[int, Any]) -> ImageSourceCatalog:
        memo[id(self)] = self
        return self

    def __copy__(self) -> ImageSourceCatalog:
        return self

    def _classes(self) -> dict[str, type]:
        return dict(self._reg.runtime_builder_classes())

    def set_declared(self, runtime_types: Iterable[str]) -> None:
        """Say which runtime types the configuration declares (its
        ``type:`` words, bare or qualified): the release layer is read
        from those runtimes' parts alone. A word that names no installed
        runtime type leaves the layer as it was, every installed
        runtime's: the load refuses the word itself, in its own words."""
        installed = set(self._classes())
        chosen: set[str] = set()
        for word in (str(w) for w in runtime_types):
            hits = {name for name in installed if _names_the_same(word, name)}
            if not hits:
                self._declared = None
                return
            chosen |= hits
        self._declared = frozenset(chosen) or None

    def _runtime_named(self, word: str) -> tuple[str, type] | None:
        """The one installed runtime a written ``type:`` word names, as
        (the word the registry lists it by, its class): by the rule
        :meth:`set_declared` uses (``_names_the_same``), and for a
        qualified word over a bare listed word, its namespace the class's
        own. None when the word names no installed runtime, or more than one."""
        hits = [(listed, cls) for listed, cls in self._classes().items()
                if _names_runtime(word, listed, self._of_class(cls))]
        return hits[0] if len(hits) == 1 else None

    def _of_class(self, cls: type) -> tuple[str, ...]:
        return registry_namespaces(self._reg)(cls)

    def _namespaces(self, listed: str, cls: type) -> tuple[str, ...]:
        """The namespaces a runtime's words are qualified by: the listed
        word's, where the registry lists it qualified, and every one the
        registry holds its class under as a runtime."""
        return _namespaces_of(listed, self._of_class(cls))

    def _keys(self, listed: str, cls: type) -> tuple[str, ...]:
        """The keys a runtime's blocks answer under in a tree's layer, in
        landing order: its bare word, then ``<namespace>/<bare word>`` for
        each of its own namespaces (:meth:`_namespaces`), sorted, so the
        order is the same whichever word the tree wrote for it."""
        bare = bare_name(listed).strip().lower()
        return (bare, *(f"{namespace}{REGISTRY_SEPARATOR}{bare}".lower() for namespace in self._namespaces(listed, cls)))

    def _answering(self, cls: type) -> type:
        """The class that answers the runtime class ``cls``'s part of the
        release's layer: its own, or its image provider's in this registry
        (:func:`image_class_for`)."""
        return image_class_for(cls, image_provider_class_for(self._reg, cls), "image_source_entries")

    def _part(self, listed: str, cls: type) -> list[ImageSource]:
        """One runtime's own part of the release's layer."""
        if listed not in self._parts:
            self._parts[listed] = packaged_default_entries({listed: self._answering(cls)})
        return self._parts[listed]

    def _release(self, also: str | None = None) -> list[ImageSource]:
        """The release layer: the parts of the declared runtimes (every
        installed one's while none is declared), with the part of the
        runtime type ``also`` beside them when one is named."""
        classes = self._classes()
        if self._declared is not None:
            classes = {name: cls for name, cls in classes.items()
                       if name in self._declared or (also is not None and _names_the_same(also, name))}
        key = frozenset(classes)
        if key not in self._releases:
            self._releases[key] = packaged_default_entries({name: self._answering(cls) for name, cls in classes.items()})
        return self._releases[key]

    # ------------------------------------------------------------ the layers
    def default_entries(self) -> list[ImageSource]:
        return self._release()

    def tree_entries(self) -> list[ImageSource]:
        return list(self._tree)

    def set_tree(self, entries: list[Any]) -> None:
        self._tree = structure_entries(entries, where="cfg/image-sources")
        if self._tree:
            log.info(f"image sources: {len(self._tree)} tree entries over the release's {len(self.default_entries())}")

    def layers(self, also: str | None = None) -> tuple[tuple[str, list[ImageSource]], ...]:
        return (("release", self._release(also)), ("tree", self.tree_entries()))

    # ------------------------------------------------------------ the lookups
    def _matching(self, family: str, version: str | None, also: str | None = None) -> list[tuple[str, ImageSource]]:
        """Every matching entry, in landing order: the release's generic, the
        release's for this version, the tree's generic, the tree's for this
        version. Later ones land on earlier ones."""
        out: list[tuple[str, ImageSource]] = []
        for layer, entries in self.layers(also):
            out.extend((layer, e) for e in _in_landing_order(entries, family, version))
        return out

    def knows(self, family: str, version: str | None = None) -> bool:
        return bool(self._matching(family, version))

    def effective_family(self, family: str, version: str | None = None) -> str:
        """What ``family`` IS: the last matching entry's ``is``, else the token."""
        out = str(family).strip().lower()
        for _layer, entry in self._matching(family, version):
            if entry.is_:
                out = entry.is_
        return out

    def block(self, family: str, version: str | None, runtime_type: str, *,
              beside_declared: bool = False) -> ImageQuery | None:
        """The catalog's query for ``family`` on a runtime type, the layers
        merged, ``{version}`` filled; None when no layer has one.

        ``runtime_type`` is a written word, bare or qualified. It is
        resolved to the installed runtime it names, whose blocks are read:
        the release's from that runtime's own part under its bare word, the
        tree's under the keys :meth:`_keys` gives. The runtime's own part
        is read when the configuration declares that runtime, and also when
        nothing is declared (no tree is loaded, the tree declares no
        runtime, or it writes a word no installed runtime answers to:
        :meth:`set_declared`), the release layer then being every
        installed runtime's; it is left out only when the configuration
        declares other runtimes and not this one. A word that names no
        installed runtime, or more than one, is looked up exactly as
        written in every layer. ``beside_declared`` reads the runtime's
        own part when the configuration declares other runtimes and not
        this one (the stand-in's case)."""
        resolved = self._runtime_named(runtime_type)
        blocks: list[ImageQuery | None]
        if resolved is None:
            blocks = [entry.block(runtime_type)
                      for _layer, entry in self._matching(family, version, runtime_type if beside_declared else None)]
        else:
            listed, cls = resolved
            keys = self._keys(listed, cls)
            blocks = []
            if beside_declared or self._declared is None or listed in self._declared:
                blocks += [entry.block(keys[0]) for entry in _in_landing_order(self._part(listed, cls), family, version)]
            for entry in _in_landing_order(self.tree_entries(), family, version):
                blocks += [entry.block(key) for key in keys]
        merged: ImageQuery | None = None
        for b in blocks:
            if b is None:
                continue
            merged = b if merged is None else merged.merged(b)
        return merged.substituted(version=str(version or "")) if merged is not None else None

    def unread_tree_keys(self) -> list[tuple[str, str]]:
        """Every block key of the tree's entries that names no installed
        runtime, as (family, key), in the tree's order: a key is read when
        it is an installed runtime's bare word, or ``<namespace>/<word>`` of
        an installed runtime of that namespace (:meth:`_keys`). ``validate``
        names each; nothing is refused for one."""
        read = {key for listed, cls in self._classes().items() for key in self._keys(listed, cls)}
        return [(entry.family, key) for entry in self.tree_entries() for key in entry.runtime_types() if key not in read]

    def stand_in_block(self, family: str, version: str | None) -> ImageQuery | None:
        """The block the local modification tests read: the block of the
        runtime that offers the local test target, named by the word the
        registry lists it by (``stand_in_runtime_type``): the family's own, else the family it
        IS (a custom family with no container of its own is tested as what
        it is). None when no installed runtime offers a local target; a
        :class:`StandInChoiceError` when several do and none is named."""
        runtime_type = stand_in_runtime_type(self._classes(), self.named_stand_in,
                                             namespaces=registry_namespaces(self._reg))
        if runtime_type is None:
            return None
        own = self.block(family, version, runtime_type, beside_declared=True)
        if own is not None:
            return own
        real = self.effective_family(family, version)
        return self.block(real, version, runtime_type, beside_declared=True) \
            if real != str(family).strip().lower() else None

    def families(self) -> list[str]:
        out: list[str] = []
        for _layer, entries in self.layers():
            for e in entries:
                if e.family not in out:
                    out.append(e.family)
        return out


def _in_landing_order(entries: Iterable[ImageSource], family: str, version: str | None) -> list[ImageSource]:
    """The entries that match ``family`` and ``version``, in the order they
    land: the generic ones, then those naming the version."""
    matching = [e for e in entries if e.matches(family, version)]
    return [e for e in matching if not e.versions] + [e for e in matching if e.versions]


def _names_the_same(word: str, name: str) -> bool:
    """Whether a ``type:`` word a tree wrote names the runtime class the
    registry lists as ``name``. The registry lists a class by its bare word,
    or by its qualified word where different classes share the bare one: a
    word matches its own spelling, and a bare word or a bare name matches
    the other's bare part. Two qualified words match only when equal."""
    if word == name:
        return True
    qualified = REGISTRY_SEPARATOR in word and REGISTRY_SEPARATOR in name
    return not qualified and bare_name(word) == bare_name(name)


def default_os_type(catalog: ImageSourceCatalog, family: str, version: str | None,
                    registered: dict[str, type]) -> str | None:
    """The one registered OS model type that serves what ``family`` IS
    (``catalog.effective_family``), by the classes' ``families()``; None
    when none or more than one does."""
    real = catalog.effective_family(family, version)
    hits = sorted(name for name, cls in registered.items()
                  if real in tuple(str(f).lower() for f in getattr(cls, "families", lambda: ())()))
    return hits[0] if len(hits) == 1 else None


def tree_file_name(family: str) -> str:
    """A suggested file for a family's entry, for the refusal messages."""
    return f"cfg/image-sources.yml (family {safe_name(family)})"
