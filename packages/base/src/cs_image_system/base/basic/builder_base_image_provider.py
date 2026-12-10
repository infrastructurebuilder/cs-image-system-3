# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The image provider's base: the kit's default image answers, for a
runtime that gives its image work to a provider of its own and for one
that has none.

A plugin's provider subclasses :class:`ImageProviderBase`, names the
runtime type it serves in ``csis_name()``, overrides what its platform can
do and registers beside its runtime, in the runtime entry-point group. The
kit's runtime base asks the provider registered for its type in its run
(:meth:`RuntimeBuilderBase.image_provider`), and this base when none is,
so every answer below is also what a runtime with no provider says. In
order, an image question is answered by the runtime class's own member,
else its provider's, else the default here.

A default that needs another image answer asks the runtime for it (the
``create_*`` members read ``self.runtime.provider_specific_image_class()``
and hand the image to ``self.runtime.prepare_provider_specific_image``), so
a runtime's own answer is still the one heard; and every refusal names the
runtime's class, as it did when these answers were the runtime base's.
The module types the runtime by the contract's protocol and imports no
runtime base.

The class-level answers (``image_source_entries``, ``vendor_image_keys``)
are asked of a class, which has no run: :func:`image_class_for` says which
class answers them for a runtime type, its runtime class or its
provider's."""
from __future__ import annotations

import logging
from collections.abc import Mapping
from typing import Any, cast

from cs_image_system.contract.constants import VCT
from cs_image_system.contract.image import ImageQuery
from cs_image_system.contract.image_provider import ImageProviderProtocol
from cs_image_system.contract.runtime import RuntimeBuilderProtocol

# image_class_for is declared here, beside the base it chooses between; it is written in image_sources, the
# catalog's module, whose readers it serves and which may import nothing of this one (a top-level cycle)
from ..image_sources import image_class_for, packaged_entries_of  # noqa: F401 - image_class_for re-exported
from ..models.provider_specific_image import GenericProviderSpecificImage, ProviderSpecificImage, PSISourceKind

log = logging.getLogger(__name__)


def image_source_entries_of(cls: type) -> list[Mapping[str, Any]]:
    """The kit's answer to ``image_source_entries()`` for ``cls``, a provider
    class or a runtime class: the entries of the catalog file its
    ``image_source_package`` ships, none when it names no package."""
    package = getattr(cls, "image_source_package", None)
    return packaged_entries_of(package) if package else []


class ImageProviderBase(ImageProviderProtocol):
    """The kit's image provider: bound to one runtime, answering its image
    work with the defaults (most answer "cannot" or nothing)."""

    #: The package that ships the runtime's part of the image-source catalog
    #: (``<package>/data/image-sources.yml``); None for a provider that ships
    #: none. A plugin names the package; the core reads the file.
    image_source_package: str | None = None

    def __init__(self, runtime: RuntimeBuilderProtocol) -> None:
        self._bound_runtime = runtime

    @property
    def runtime(self) -> RuntimeBuilderProtocol:
        """The runtime this provider answers for."""
        return self._bound_runtime

    @classmethod
    def csis_name(cls) -> str:
        """The runtime type the provider serves: a concrete provider defines it."""
        raise NotImplementedError(f"{cls.__name__} names no runtime type: a concrete provider defines csis_name()")

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.IMAGE_PROVIDER

    def _refused(self) -> str:
        """The class a refusal names: the runtime's, as when these answers were its own."""
        return type(self.runtime).__name__

    # ------------------------------------------------- the vendor query and the system's images
    def query_provider_image(self, os_builder: Any) -> tuple[str, str, Any] | None:
        """The vendor image an OS builder entry's query finds: ``(identifier,
        owner, raw record)``. Default: none (a cloud plugin overrides this
        with its own query)."""
        return None

    def query_provider_image_by_id(self, os_builder: Any, image_id: str) -> tuple[str, str, Any] | None:
        """The vendor image an OS builder entry PINS by id (the entry's
        ``image_id``; the vendor query is skipped). Same shape as
        ``query_provider_image``; None when the provider does not know it."""
        raise NotImplementedError(f"{self._refused()} cannot look a vendor image up by id")

    def query_images(self, series: list[str]) -> list[dict[str, Any]]:
        """Reality check (EXPLORE state query): every image in this
        runtime that carries the system's lineage tags, ``[{image_id, name,
        state, created, tags}]``, read-only. ``series`` hints which series
        the caller knows about; a runtime may return more. Optional."""
        raise NotImplementedError(f"{self._refused()} cannot query images")

    def dispose_image(self, build_id: str) -> bool:
        """Delete one of OUR OWN recorded images from this runtime (the
        sanctioned disposal): the cloud artifact named by the
        lineage build id. Returns False when the runtime finds no such
        image (already gone -- the record is still dropped). Raises
        NotImplementedError when this runtime cannot dispose."""
        raise NotImplementedError(f"{self._refused()} cannot dispose images")

    def retag_image(self, image_id: str, tags: dict[str, str]) -> bool:
        """Update lineage tags on one of OUR OWN built images (zero-drift-
        report): a parent resolved after the bake leaves generation-time
        ``csis_parent``/``csis_fingerprint`` tags stale versus lineage, and
        the fix is to make reality right, not to look away. Returns False
        when this runtime cannot retag (the state query then keeps showing
        the honest ``changed`` line)."""
        log.info(f"{self._refused()} cannot retag {image_id}; tags {sorted(tags)} stay stale")
        return False

    def release_commands(self, build_id: str, tags: dict[str, str]) -> Any:
        """Executables that mark a built artifact as released in the cloud
        (e.g. tag the image). Default: none."""
        return []

    # ------------------------------------------------------- the names of builds
    def image_name_problem(self, name: str) -> str | None:
        """Why a build's full name (``<prefix>-<timestamp>``) cannot be an
        image name on this runtime, or None. Default: any name
        is fine. The runtime that shortens or rewrites names reports what
        it would make of one through ``image_name_as_made`` instead."""
        return None

    def image_name_as_made(self, name: str) -> str:
        """What this runtime makes of a build name: the name
        itself by default; one cloud lowercases, replaces what it cannot keep and
        shortens. ``validate`` compares images' prefixes AS MADE, so two
        names that collapse to one here are refused before a bake."""
        return name

    # ------------------------------------------------------------ the image query
    def supported_query_keys(self) -> frozenset[str]:
        """The keys of the system's image-query vocabulary this runtime can
        translate (``contract.image.QUERY_KEYS``); ``validate`` refuses an
        entry that uses any other on this runtime. Empty: none."""
        return frozenset()

    def translate_image_query(self, query: ImageQuery) -> Any:
        """The system's query in this runtime's own words: whatever its
        query path and its packer data source consume. A runtime that
        cannot query vendor images raises."""
        raise NotImplementedError(f"{self._refused()} cannot translate an image query")

    # ------------------------------------------------------------------ packer
    # (the packer builder is provider-neutral; the runtime's provider owns
    # everything that names its packer plugin)
    def packer_source_type(self) -> str:
        """The packer source/builder type this runtime bakes with
        (the type its packer plugin registers; each cloud plugin names its own)."""
        raise NotImplementedError(f"{self._refused()} declares no packer source type")

    def packer_source_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                             self_subconfig: Any, psi: Any, tags: dict[str, str],
                             final_name: str, pinned: str | None) -> list[str]:
        """HCL lines for the ``source "<type>" "<image>"`` block (plus any data
        lookups it needs) that bakes ``image`` on this runtime. ``psi`` is the
        provider-specific image of the bake's source; ``pinned`` the exact
        parent build id when the image is pinned (DESIGN N5); ``tags`` the
        merged image + lineage tags; ``final_name`` the artifact name."""
        raise NotImplementedError(f"{self._refused()} cannot emit packer sources")

    def packer_post_processor_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                                     final_name: str) -> list[str]:
        """HCL lines for the post-processor blocks this runtime's packer
        plugin wants in the build block for ``image``, before the manifest
        (the container runtime tags its committed image with the build's
        final name and the series' floating tag). Default: none --
        the clouds name their artifact in the source block itself."""
        return []

    def build_id_from_artifact(self, artifact_id: str) -> str:
        """The lineage build id carried by a packer manifest ``artifact_id``
        (one cloud's ``<region>:<image id>`` -> the image id; another's is the
        image name itself)."""
        return artifact_id.split(":")[-1] if artifact_id else artifact_id

    # ------------------------------------------------- the provider-specific image
    def provider_specific_image_class(self) -> type[ProviderSpecificImage]:
        """The ProviderSpecificImage subclass this runtime produces; a
        plugin overrides this to supply its provider-specific type."""
        return GenericProviderSpecificImage

    def prepare_provider_specific_image(self, psi: ProviderSpecificImage) -> None:
        """What this runtime gives an image it just made, before the
        image is registered (a container runtime's repository, which the
        image's floating tag is read from). An image holds no context, so
        what it needs of its runtime is handed to it here. Nothing by
        default."""
        return None

    def _register(self, psi: ProviderSpecificImage) -> None:
        """Hand ``psi`` to the runtime (:meth:`prepare_provider_specific_image`,
        its own answer first) and register it in the runtime's run, in the
        place of the one registered for its source on this runtime before:
        the deferred one a build promised, or one an earlier query found.
        The run is reached as the kit's runtime base reaches it (its run
        context's registry), which the contract's protocol does not name."""
        cast(Any, self.runtime).prepare_provider_specific_image(psi)
        cast(Any, self.runtime)._run_context().reg.replace_built_instance(psi)

    def create_provider_specific_image_resolved(
        self,
        *,
        source_name: str,
        source_kind: PSISourceKind,
        identifier: str,
        owner: str | None = None,
        raw_query_result: Any | None = None,
        architecture: str | None = None,
    ) -> ProviderSpecificImage:
        """Create and register a resolved ProviderSpecificImage for this runtime."""
        psi = self.runtime.provider_specific_image_class().resolved(
            source_name=source_name,
            source_kind=source_kind,
            runtime=self.runtime.get_name(),
            identifier=identifier,
            owner=owner,
            raw_query_result=raw_query_result,
            architecture=architecture,
        )
        self._register(psi)
        log.debug(f"Registered resolved provider-specific image {psi.get_name()} -> {identifier}")
        return psi

    def create_provider_specific_image_deferred(
        self,
        *,
        image: Any,
        subconfig: Any,
        source_kind: PSISourceKind = PSISourceKind.IMAGE,
        architecture: str | None = None,
    ) -> ProviderSpecificImage:
        """Create and register a deferred ProviderSpecificImage for a not-yet-built image.

        Deferred PSIs locate an artifact a build produces — a later block in
        this run (user Images) or a prior base-image run (BaseImages, which
        carry OS_BUILDER source_kind and must pass architecture explicitly).
        """
        psi = self.runtime.provider_specific_image_class().deferred(
            source_name=image.get_name(),
            source_kind=source_kind,
            runtime=self.runtime.get_name(),
            deferred_name_pattern=subconfig.get_image_output_name(),
            architecture=(architecture if architecture is not None
                          else getattr(image, "architecture", None)),
        )
        self._register(psi)
        log.debug(f"Registered deferred provider-specific image {psi.get_name()} "
                  f"with pattern {psi.deferred_name_pattern}")
        return psi

    # ------------------------------------------- asked of the class itself
    @classmethod
    def image_source_entries(cls) -> list[Mapping[str, Any]]:
        """The runtime's part of the image-source catalog: the entries of the
        file ``image_source_package`` ships, none when it names no package."""
        return image_source_entries_of(cls)

    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        """Default: not declared (the core reads the keys it has always read)."""
        return None
