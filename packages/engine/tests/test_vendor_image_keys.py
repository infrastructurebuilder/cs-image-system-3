# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The core reads a vendor image's move on the keys each runtime declares.

A runtime class answers ``vendor_image_keys()`` with the keys of its base's
packer source that name the vendor's image, or ``None`` when it has not
declared them; the core then reads the keys it read before runtimes
declared theirs (``UNDECLARED_VENDOR_IMAGE_KEYS``), so a family released
before the declaration keeps its reading. A docker line
(``image = "<name>@sha256:..."``) is a move on a runtime that declares
``image`` and is not one on the undeclared keys. No provider is needed:
the runtime classes here are the kit's base and two of the test's own.
(specification 007, T090)
"""
from __future__ import annotations

from typing import Any, cast

from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase
from cs_image_system.base.basic.builder_base_runtime import RuntimeBuilderBase
from cs_image_system.base.registry import Registry
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.engine.commands.emission import (
    UNDECLARED_VENDOR_IMAGE_KEYS,
    vendor_image_keys,
    vendor_image_moves,
)

OLD = "almalinux@sha256:" + "f" * 64
NEW = "almalinux@sha256:" + "e" * 64
#: a base's packer source whose vendor image moved, as docker emits it
DOCKER_MOVE = ["diff base-image/pckr-docker/image-generation/block-000/pckr-docker-source-rh10.pkr.hcl",
               "--- committed/x", "+++ now/x", "@@ -1,5 +1,5 @@", ' source "docker" "rh10" {',
               f'-    image = "{OLD}"', f'+    image = "{NEW}"', "     pull = false"]
#: the same move as AWS emits it: the ``image-id`` filter
AWS_MOVE = ["diff base-image/pckr-ebs-ans/image-generation/block-000/source.pkr.hcl",
            '-        image-id = "ami-0426928e75e7093d4",', '+        image-id = "ami-0281f4b4279b17b5b",']


class _DeclaresImage(RuntimeBuilderBase):
    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ("image",)


class _DeclaresNone(RuntimeBuilderBase):
    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ()


class _NoHook:
    """A runtime class written before the hook existed (structurally, no kit base)."""


def test_the_core_reads_the_keys_a_runtime_declares():
    assert vendor_image_keys([_DeclaresImage]) == ("image",)
    assert vendor_image_keys([_DeclaresImage, _DeclaresImage]) == ("image",)
    # an empty declaration is a declaration: this runtime names no vendor image
    assert vendor_image_keys([_DeclaresNone]) == ()


def test_an_undeclared_runtime_reads_the_keys_the_core_always_read():
    assert RuntimeBuilderBase.vendor_image_keys() is None
    assert vendor_image_keys([RuntimeBuilderBase]) == tuple(sorted(UNDECLARED_VENDOR_IMAGE_KEYS))
    assert vendor_image_keys([_NoHook]) == tuple(sorted(UNDECLARED_VENDOR_IMAGE_KEYS))
    assert {"image-id", "source_image", "source_image_name", "image_name"} == set(UNDECLARED_VENDOR_IMAGE_KEYS)
    # beside a declaring runtime, each contributes its own
    assert set(vendor_image_keys([_DeclaresImage, RuntimeBuilderBase])) == {"image", *UNDECLARED_VENDOR_IMAGE_KEYS}


def test_a_docker_line_is_a_move_on_the_declared_key_and_not_on_the_undeclared_ones():
    assert vendor_image_moves(DOCKER_MOVE, vendor_image_keys([_DeclaresImage])) == [
        f'{DOCKER_MOVE[0][5:]}: image = "{OLD}" -> image = "{NEW}"']
    # the keys the core read before runtimes declared theirs never read docker's line
    assert vendor_image_moves(DOCKER_MOVE, vendor_image_keys([RuntimeBuilderBase])) == []
    assert vendor_image_moves(DOCKER_MOVE) == []
    # a runtime's declared keys replace the undeclared ones: AWS's line is no move on docker's key
    assert vendor_image_moves(AWS_MOVE, vendor_image_keys([_DeclaresImage])) == []
    assert len(vendor_image_moves(AWS_MOVE, vendor_image_keys([RuntimeBuilderBase]))) == 1
    # no keys at all: nothing is a move
    assert vendor_image_moves(DOCKER_MOVE, vendor_image_keys([_DeclaresNone])) == []


# ------------------------------------------------------------ a runtime whose provider declares the keys (specification 018)

class _Undeclared(RuntimeBuilderBase):
    """A runtime that declares no keys of its own; its provider does."""

    @classmethod
    def csis_name(cls) -> str:
        return "provided"


class _DeclaresItsOwn(_Undeclared):
    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ("its-own",)


class _ProviderKeys(ImageProviderBase):
    @classmethod
    def csis_name(cls) -> str:
        return "provided"

    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        return ("image",)


def _holding(*services: type) -> Registry:
    reg = Registry()
    reg.register_plugin_metadata(PluginMetadata(services={"provided": [cast(Any, s) for s in services]}, namespace="provided"))
    return reg


def test_a_runtime_that_declares_no_keys_reads_its_providers():
    assert vendor_image_keys([_Undeclared], _holding(_Undeclared, _ProviderKeys)) == ("image",)
    # without a provider, the undeclared runtime reads the keys the core always read
    assert vendor_image_keys([_Undeclared], _holding(_Undeclared)) == tuple(sorted(UNDECLARED_VENDOR_IMAGE_KEYS))


def test_a_runtime_that_declares_its_own_keys_keeps_them_beside_a_provider():
    assert vendor_image_keys([_DeclaresItsOwn], _holding(_DeclaresItsOwn, _ProviderKeys)) == ("its-own",)
