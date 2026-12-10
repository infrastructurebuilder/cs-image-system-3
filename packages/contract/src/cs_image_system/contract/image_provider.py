# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The image-provider kind: a class, bound to one runtime, that answers
that runtime's image work: the vendor query and the listing of the
system's images, disposal, retagging and release, the image naming rules,
the Packer source and post-processor blocks, the source type, the build id
read from Packer's result, the provider-specific image, and the runtime's
part of the image-source catalog.

A provider names the runtime type it serves in ``csis_name()`` and
registers under ``VCT.IMAGE_PROVIDER``; it has no configuration word and
no model. The runtime keeps every image hook of its own protocol
(:class:`~cs_image_system.contract.runtime.RuntimeBuilderProtocol`), so a
caller may ask either: the kit's runtime base answers an image question a
runtime class does not answer itself by asking its provider, and the
kit's default when it has none. The signatures here are the runtime
protocol's. Items of other kinds (images, subconfigs, provider-specific
images) are ``Any`` here, as they are there."""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol

from .core import PluginArtifactProtocol
from .image import ImageQuery, PSISourceKind
from .runtime import RuntimeBuilderProtocol


class ImageProviderProtocol(PluginArtifactProtocol, Protocol):
    """An image provider: the runtime it is bound to, and the image work it
    answers for that runtime."""

    @property
    def runtime(self) -> RuntimeBuilderProtocol: ...

    # --- the vendor query and the system's images
    def query_provider_image(self, os_builder: Any) -> tuple[str, str, Any] | None: ...

    def query_provider_image_by_id(self, os_builder: Any, image_id: str) -> tuple[str, str, Any] | None: ...

    def query_images(self, series: list[str]) -> list[dict[str, Any]]: ...

    def dispose_image(self, build_id: str) -> bool: ...

    def retag_image(self, image_id: str, tags: dict[str, str]) -> bool: ...

    def release_commands(self, build_id: str, tags: dict[str, str]) -> Any: ...

    # --- the names of builds
    def image_name_problem(self, name: str) -> str | None: ...

    def image_name_as_made(self, name: str) -> str: ...

    # --- the image query, translated
    def supported_query_keys(self) -> frozenset[str]: ...

    def translate_image_query(self, query: ImageQuery) -> Any: ...

    # --- packer
    def packer_source_type(self) -> str: ...

    def packer_source_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any, self_subconfig: Any,
                             psi: Any, tags: dict[str, str], final_name: str, pinned: str | None) -> list[str]: ...

    def packer_post_processor_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                                     final_name: str) -> list[str]: ...

    def build_id_from_artifact(self, artifact_id: str) -> str: ...

    # --- the provider-specific image
    def provider_specific_image_class(self) -> type[Any]: ...

    def create_provider_specific_image_resolved(self, *, source_name: str, source_kind: PSISourceKind, identifier: str,
                                                owner: str | None = None, raw_query_result: Any | None = None,
                                                architecture: str | None = None) -> Any: ...

    def create_provider_specific_image_deferred(self, *, image: Any, subconfig: Any,
                                                source_kind: PSISourceKind = PSISourceKind.IMAGE,
                                                architecture: str | None = None) -> Any: ...

    # --- what the core asks of the provider's CLASS, before or without a tree
    @classmethod
    def image_source_entries(cls) -> list[Mapping[str, Any]]:
        """The runtime's part of the release-owned image-source catalog, as
        :meth:`RuntimeBuilderProtocol.image_source_entries` says."""
        ...

    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        """The keys of the runtime's packer source for a base that name the
        vendor's image, as :meth:`RuntimeBuilderProtocol.vendor_image_keys`
        says; ``None`` when not declared."""
        ...
