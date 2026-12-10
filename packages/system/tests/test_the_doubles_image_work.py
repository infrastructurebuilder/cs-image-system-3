# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Image work served both ways, on the test kit's two doubles, in a stubbed
run with no provider installed (specification 018, FR-009; US3 scenarios 1
and 2).

The container double (``test-double``, the fixture's runtime ``here``)
gives its image work to an image provider of its own, registered beside
it: asked of the runtime or of the provider, the answer is the provider's.
Its bake user stays a runtime question. The cloud double (``test-cloud``,
the runtime ``aloft``) has no provider and answers its image work itself,
as it did before image providers existed.
"""
from __future__ import annotations

import types
from pathlib import Path
from typing import Any

import pytest

from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

FIXTURE = Path(__file__).resolve().parent / "fixture"
#: the core fixture's runtime of each double
CONTAINER, CLOUD = "here", "aloft"


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE,
                  stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
    yield run
    run.restore_cwd()


def _bake(image_name: str) -> tuple[Any, dict[str, Any]]:
    """What ``packer_source_blocks`` is handed for one image, as far as the doubles read it."""
    return (types.SimpleNamespace(get_name=lambda: image_name),
            {"runtime": CONTAINER, "source_type": double.NULL_SOURCE, "subconfig": None, "self_subconfig": None,
             "psi": None, "tags": {}, "final_name": f"{image_name}-1", "pinned": None})


def test_the_container_doubles_image_work_is_its_providers_asked_of_either(run, monkeypatch):
    runtime = run.ctx.runtime_builders[CONTAINER]
    provider = runtime.image_provider()
    assert isinstance(provider, double.DoubleImageProvider) and provider.runtime is runtime
    image, bake = _bake("one")
    # asked of either, the same answers
    assert runtime.query_images([]) == provider.query_images([])
    assert runtime.packer_source_type() == provider.packer_source_type() == double.NULL_SOURCE
    assert runtime.packer_source_blocks(image, **bake) == provider.packer_source_blocks(image, **bake) != []
    # and the provider's: an answer only the provider is made to give is what the runtime gives
    marks: dict[str, Any] = {"query_images": [{"image_id": "the provider's"}], "packer_source_type": "the provider's",
                             "packer_source_blocks": ["the provider's"]}
    for member, mark in marks.items():
        monkeypatch.setattr(double.DoubleImageProvider, member, lambda self, *a, mark=mark, **kw: mark)
    assert runtime.query_images([]) == marks["query_images"]
    assert runtime.packer_source_type() == marks["packer_source_type"]
    assert runtime.packer_source_blocks(image, **bake) == marks["packer_source_blocks"]


def test_the_container_doubles_bake_user_is_still_the_runtimes(run):
    assert run.ctx.runtime_builders[CONTAINER].default_bake_user("alma-linux") == "root"


def test_the_cloud_double_answers_its_image_work_itself_with_no_provider(run):
    runtime = run.ctx.runtime_builders[CLOUD]
    assert type(runtime.image_provider()) is ImageProviderBase                  # none is registered for it
    image = {"image_id": "img-1", "name": "aloft-image-1", "state": "available", "created": "", "tags": {}}
    cloud_double.account().images.append(image)
    assert runtime.query_images([]) == [image]                                    # from its own account
    assert runtime.retag_image("img-1", {"csis_parent": "p"}) is True
    assert cloud_double.account().retags == [("image", "img-1", {"csis_parent": "p"})]
    assert runtime.query_provider_image(None) == (cloud_double.BASE_IMAGE, "nobody", {})
    image_obj, bake = _bake("two")
    assert runtime.packer_source_blocks(image_obj, **{**bake, "runtime": CLOUD}) != []
