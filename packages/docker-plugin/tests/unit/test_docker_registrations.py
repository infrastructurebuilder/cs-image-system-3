# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The docker plugin registers four parts, each a record of its own under a
namespace of its own: the runtime (the daemon), its image provider, the
container root and the volume root (specification 018,
contracts/docker-registrations.md). Each record is read as the registry
reads it: every class it lists, by its classification and its name."""
from __future__ import annotations

from typing import Any

import pytest

from cs_image_system.contract.constants import VCT
from cs_image_system.docker import plugin

#: each initializer, the namespace its record carries and the (classification, name) keys it declares
RECORDS: dict[str, tuple[str, set[tuple[VCT, str]]]] = {
    "initialize_runtime": ("docker-runtime", {(VCT.CONTAINER_BUILDER_MODEL, "docker"), (VCT.RUNTIME_BUILDER, "docker"),
                                              (VCT.VERSION_CHECKER, "docker")}),
    "initialize_images": ("docker-images", {(VCT.IMAGE_PROVIDER, "docker")}),
    "initialize_instances": ("docker-instances", {(VCT.INSTANCE_BUILDER_MODEL, "tofu-docker"),
                                                  (VCT.INSTANCE_BUILDER, "tofu-docker"), (VCT.VERSION_CHECKER, "tofu")}),
    "initialize_storage": ("docker-storage", {(VCT.STORAGE_BUILDER_MODEL, "tf-docker-volume"),
                                              (VCT.STORAGE_BUILDER, "tf-docker-volume")}),
}


def _declared(record: Any) -> list[tuple[VCT, str]]:
    """Every (classification, name) a record's classes register under."""
    return [(cls.csis_classifier(), cls.csis_name()) for classes in record.services.values() for cls in classes]


@pytest.mark.parametrize("initializer", sorted(RECORDS))
def test_each_part_registers_its_own_under_its_own_namespace(initializer: str):
    namespace, keys = RECORDS[initializer]
    record: Any = getattr(plugin, initializer)()
    assert record.namespace == namespace
    assert set(_declared(record)) == keys


@pytest.mark.parametrize("initializer", sorted(RECORDS))
def test_each_record_builds_its_own_models(initializer: str):
    """A record's model-to-builder map names its own models alone; the
    image provider's record has no model."""
    record: Any = getattr(plugin, initializer)()
    registered = {cls for classes in record.services.values() for cls in classes}
    assert set(record.builders_for_models) <= registered
    assert set(record.builders_for_models.values()) <= registered


def test_no_key_is_declared_by_two_parts():
    declared = [key for name in sorted(RECORDS) for key in _declared(getattr(plugin, name)())]
    assert len(declared) == len(set(declared))
