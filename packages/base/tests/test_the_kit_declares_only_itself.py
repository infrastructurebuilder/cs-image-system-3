# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The kit declares nothing it does not ship (specification 011, FR-001).

A plugin author installs the kit alone. Every entry point the kit's
distribution declares must load there and name the kit's own code: the
base plugin and the terraform modules are the engine's, and the engine
declares them. `just test-kit-alone` runs this file in an environment
that holds the kit and only what it declares.
"""
from __future__ import annotations

from importlib.metadata import distribution

KIT = "cs-image-system-base"
#: the groups only the engine declares: the plugin it loads first, and the modules its bootstrap uses
ENGINES = ("cs_image_system.plugins.base", "cs_image_system.modules")


def test_the_kit_declares_neither_the_base_plugin_nor_a_module_directory():
    groups = {ep.group for ep in distribution(KIT).entry_points}
    assert not groups & set(ENGINES), sorted(groups)


def test_every_entry_point_the_kit_declares_loads_and_names_the_kit():
    declared = list(distribution(KIT).entry_points)
    assert declared, "the kit declares its surface at least"
    for ep in declared:
        module = ep.value.partition(":")[0]
        assert module == "cs_image_system.base" or module.startswith("cs_image_system.base."), ep.value
        ep.load()
