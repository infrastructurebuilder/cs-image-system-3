# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A runtime has not declared its vendor image's keys until it says so.

The contract's runtime protocol carries ``vendor_image_keys()``: the keys of
a runtime's base packer source that name the vendor's image. The kit's
runtime base, and the cloud and container bases beside it, answer ``None``
("not declared"), so a plugin written before the hook keeps the core's
older reading.
(specification 007, T090)
"""
from __future__ import annotations

from typing import Any, cast

from cs_image_system.base.basic.builder_base_cloud import CloudBuilderBase
from cs_image_system.base.basic.builder_base_container import ContainerBuilderBase
from cs_image_system.base.basic.builder_base_runtime import RuntimeBuilderBase
from cs_image_system.contract import runtime


def test_the_protocol_names_the_member():
    assert "vendor_image_keys" in cast(Any, runtime.RuntimeBuilderProtocol).__protocol_attrs__


def test_the_kits_runtime_bases_answer_not_declared():
    for base in (RuntimeBuilderBase, CloudBuilderBase, ContainerBuilderBase):
        assert base.vendor_image_keys() is None, base
