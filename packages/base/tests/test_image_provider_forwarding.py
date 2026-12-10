# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A runtime's image work is answered by the image provider registered for
its type, asked of the runtime or of the provider; a runtime's own answer
comes first, and a runtime with no provider answers as it always did.

The runtime here is a container runtime on the kit's base and its provider
a provider on the kit's, both registered in a registry of the test's own
as a run registers them, the runtime's model bound to it as a load binds
it (specification 018, plan D4 and D5)."""
from __future__ import annotations

import types
from typing import Any, cast

import pytest
from pydantic.dataclasses import dataclass

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.base.basic.builder_base_container import ContainerBuilderBase
from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase, image_class_for
from cs_image_system.base.image_sources import ImageSourceCatalog
from cs_image_system.base.models.container_builder import ContainerBuilderModel
from cs_image_system.base.models.provider_specific_image import (
    GenericProviderSpecificImage,
    ProviderSpecificImage,
    PSISourceKind,
    psi_key,
)
from cs_image_system.base.registry import Registry
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG

RUNTIME = "forwarded"
IMAGES = [{"image_id": "img-1", "name": "one", "state": "available", "created": "", "tags": {}}]
#: the image members an instance answers, and one way to ask each (the contract's table)
ASKED: dict[str, tuple[tuple[Any, ...], dict[str, Any]]] = {
    "query_provider_image": ((None,), {}),
    "query_provider_image_by_id": ((None, "id-1"), {}),
    "query_images": (([],), {}),
    "dispose_image": (("b-1",), {}),
    "retag_image": (("i-1", {"k": "v"}), {}),
    "release_commands": (("b-1", {}), {}),
    "image_name_problem": (("n",), {}),
    "image_name_as_made": (("n",), {}),
    "supported_query_keys": ((), {}),
    "translate_image_query": ((None,), {}),
    "packer_source_type": ((), {}),
    "packer_source_blocks": ((None,), dict(runtime=RUNTIME, source_type="s", subconfig=None, self_subconfig=None,
                                           psi=None, tags={}, final_name="f", pinned=None)),
    "packer_post_processor_blocks": ((None,), dict(runtime=RUNTIME, source_type="s", subconfig=None, final_name="f")),
    "build_id_from_artifact": (("r:a-1",), {}),
    "provider_specific_image_class": ((), {}),
}


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class _Model(ContainerBuilderModel):
    @classmethod
    def csis_name(cls) -> str:
        return RUNTIME


class _Runtime(ContainerBuilderBase[_Model]):
    @classmethod
    def csis_name(cls) -> str:
        return RUNTIME


class _OwnQuery(_Runtime):
    """A runtime that answers one image question itself."""

    def query_images(self, series: list[str]) -> list[dict[str, Any]]:
        return [{"image_id": "its-own"}]


class _OwnClass(_Runtime):
    """A runtime that names its own provider-specific image class."""

    def provider_specific_image_class(self) -> type[ProviderSpecificImage]:
        return _OwnImage


class _OwnImage(GenericProviderSpecificImage):
    pass


class _Provider(ImageProviderBase):
    @classmethod
    def csis_name(cls) -> str:
        return RUNTIME

    def query_images(self, series: list[str]) -> list[dict[str, Any]]:
        return list(IMAGES)

    def retag_image(self, image_id: str, tags: dict[str, str]) -> bool:
        return True

    def packer_source_type(self) -> str:
        return "provided"

    def build_id_from_artifact(self, artifact_id: str) -> str:
        return f"provided:{artifact_id}"


class _Metadata(AbstractPluginMetadata):
    def __init__(self, *services: type) -> None:
        super().__init__("1", "3.13", {RUNTIME: list(services)}, {}, _namespace="forwarding")


def _bound(runtime_cls: type[_Runtime] = _Runtime, *services: type) -> tuple[_Runtime, Registry]:
    reg = Registry()
    reg.register_plugin_metadata(cast(Any, _Metadata(_Model, runtime_cls, *services)))
    model = _Model(name="rt", type_=RUNTIME, default_machine_type="small")
    model.bind_run(reg)
    runtime = runtime_cls(model)
    runtime.bind(cast(Any, types.SimpleNamespace(reg=reg)))
    return runtime, reg


def _unbound(runtime_cls: type[_Runtime] = _Runtime) -> _Runtime:
    return runtime_cls(_Model(name="rt", type_=RUNTIME, default_machine_type="small"))


def test_asked_of_the_runtime_or_of_its_provider_the_providers_answers_come_back():
    runtime, _reg = _bound(_Runtime, _Provider)
    provider = runtime.image_provider()
    assert isinstance(provider, _Provider)
    for ask in (runtime, provider):
        assert ask.query_images([]) == IMAGES
        assert ask.retag_image("i-1", {"k": "v"}) is True
        assert ask.packer_source_type() == "provided"
        assert ask.build_id_from_artifact("a-1") == "provided:a-1"


def test_a_runtimes_own_answer_comes_first():
    runtime, _reg = _bound(_OwnQuery, _Provider)
    assert runtime.query_images([]) == [{"image_id": "its-own"}]
    assert runtime.packer_source_type() == "provided"          # what it does not answer, its provider does


def test_with_no_provider_registered_a_runtime_answers_as_before():
    runtime, _reg = _bound(_Runtime)
    assert runtime.query_provider_image(None) is None
    assert runtime.supported_query_keys() == frozenset()
    with pytest.raises(NotImplementedError, match=_Runtime.__name__) as refused:
        runtime.packer_source_type()
    assert ImageProviderBase.__name__ not in str(refused.value)


def test_outside_a_run_a_runtime_has_the_defaults_until_its_model_is_bound():
    runtime = _unbound()
    assert runtime.query_provider_image(None) is None
    with pytest.raises(NotImplementedError, match=_Runtime.__name__):
        runtime.query_images([])
    reg = Registry()
    reg.register_plugin_metadata(cast(Any, _Metadata(_Model, _Runtime, _Provider)))
    runtime.model.bind_run(reg)
    assert runtime.query_images([]) == IMAGES


def test_one_provider_per_runtime_bound_to_it():
    runtime, _reg = _bound(_Runtime, _Provider)
    assert runtime.image_provider() is runtime.image_provider()
    assert runtime.image_provider().runtime is runtime


@pytest.mark.parametrize("runtime_cls, made", [(_Runtime, GenericProviderSpecificImage), (_OwnClass, _OwnImage)],
                         ids=["the kit's class", "the runtime's own class"])
def test_the_images_a_runtime_makes_are_its_own_class_and_registered_under_its_name(runtime_cls, made):
    runtime, reg = _bound(runtime_cls)
    resolved = runtime.create_provider_specific_image_resolved(source_name="some-os", source_kind=PSISourceKind.OS_BUILDER,
                                                               identifier="id-1")
    assert type(resolved) is made and resolved.runtime == "rt"
    assert reg.get_instance_by_name_or_alias(VCT.PROVIDER_SPECIFIC_IMAGE, psi_key("some-os", "rt")) is resolved
    image = types.SimpleNamespace(get_name=lambda: "my-image", architecture="x86_64")
    subconfig = types.SimpleNamespace(get_image_output_name=lambda: "my-image-out")
    deferred = runtime.create_provider_specific_image_deferred(image=cast(Any, image), subconfig=cast(Any, subconfig))
    assert type(deferred) is made and deferred.deferred_name_pattern == "my-image-out"
    assert reg.get_instance_by_name_or_alias(VCT.PROVIDER_SPECIFIC_IMAGE, psi_key("my-image", "rt")) is deferred


@pytest.mark.parametrize("member", sorted(ASKED))
def test_with_neither_an_override_nor_a_provider_every_member_ends(member):
    runtime, _reg = _bound(_Runtime)
    args, kwargs = ASKED[member]
    try:
        getattr(runtime, member)(*args, **kwargs)
    except NotImplementedError as refused:
        assert _Runtime.__name__ in str(refused)


# ------------------------------------------------------------ the answers asked of a class

class _Catalogued(_Runtime):
    image_source_package = "somewhere.of.its.own"


class _Keyed(_Runtime):
    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ("its-own",)


class _KeyedProvider(_Provider):
    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ("provided",)

    @classmethod
    def image_source_entries(cls) -> list[Any]:
        return [{"family": "alma-linux", "sources": {RUNTIME: {"name": "provided-base"}}}]


def test_the_class_level_answers_are_each_settled_by_themselves():
    catalog, keys = "image_source_entries", "vendor_image_keys"
    assert image_class_for(_Runtime, _KeyedProvider, catalog) is _KeyedProvider
    assert image_class_for(_Runtime, _KeyedProvider, keys) is _KeyedProvider
    assert image_class_for(_Runtime, None, catalog) is _Runtime
    assert image_class_for(_Catalogued, _KeyedProvider, catalog) is _Catalogued
    assert image_class_for(_Keyed, _KeyedProvider, keys) is _Keyed
    # a runtime that names its catalog's package, beside a provider that declares the keys: each answers its own
    assert image_class_for(_Catalogued, _KeyedProvider, catalog) is _Catalogued
    assert image_class_for(_Catalogued, _KeyedProvider, keys) is _KeyedProvider


def test_the_image_source_catalog_lists_the_providers_entries():
    _runtime, reg = _bound(_Runtime, _KeyedProvider)
    families = {e.family: e for e in ImageSourceCatalog(reg).default_entries()}
    assert dict(families["alma-linux"].sources[RUNTIME]) == {"name": "provided-base"}
