# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Tests for the Registry lifecycle (state is instance-level; reset() clears it)."""
from typing import Any, cast

from cs_image_system.base import registry as _registry
from cs_image_system.contract.constants import VCT

THING = _registry.InstanceKey(VCT.STORAGE_MODEL, "test", "", "thing")


def test_a_registry_is_per_run_and_the_process_holds_none():
    # two constructions are two registries that share no table, and the
    # module offers no way to fetch "the" registry
    mine, other = _registry.Registry(), _registry.Registry()
    assert mine is not other
    mine.instances[VCT.STORAGE_MODEL][THING] = object()
    assert other.instances[VCT.STORAGE_MODEL] == {}
    assert not hasattr(_registry, "current_registry") and not hasattr(_registry, "bind_current_registry")


def test_reset_clears_registered_state(clean_registry):
    reg = clean_registry.reg

    reg.models[_registry.RegistrationKey(VCT.STORAGE_MODEL, "test", "thing")] = cast(Any, object)
    reg.instances[VCT.STORAGE_MODEL][THING] = object()
    assert reg.get_model(VCT.STORAGE_MODEL, "thing") is not None
    assert reg.get_model(VCT.STORAGE_MODEL, "test/thing") is not None

    reg.reset()

    # All registered state is gone, and the per-VCT dicts are rebuilt (present + empty).
    assert reg.get_model(VCT.STORAGE_MODEL, "thing") is None
    assert reg.models == {}
    assert reg.instances[VCT.STORAGE_MODEL] == {}
    assert set(reg.instances.keys()) == set(VCT)


def test_a_bare_word_runtimes_of_two_classifications_share_is_listed_by_its_qualified_words():
    """Spec 006 (T049): a bare word that a cloud runtime and a container
    runtime of two plugins share is listed by each one's qualified word,
    so neither overwrites the other; a word one class answers to stays
    bare, and one class two plugins (or two classifications) carry is one."""
    one, two, alone, shared = (type(n, (), {}) for n in ("One", "Two", "Alone", "Shared"))
    reg = _registry.Registry()
    reg._register_model(_registry.RegistrationKey(VCT.CLOUD_BUILDER, "one", "rt"), one)
    reg._register_model(_registry.RegistrationKey(VCT.CONTAINER_BUILDER, "two", "rt"), two)
    reg._register_model(_registry.RegistrationKey(VCT.CONTAINER_BUILDER, "two", "alone"), alone)
    reg._register_model(_registry.RegistrationKey(VCT.RUNTIME_BUILDER, "one", "shared"), shared)
    reg._register_model(_registry.RegistrationKey(VCT.CLOUD_BUILDER, "two", "shared"), shared)
    listed = reg.runtime_builder_classes()
    assert listed == {"one/rt": one, "two/rt": two, "alone": alone, "shared": shared}
    for word, cls in listed.items():
        assert any(reg.get_model(c, word) is cls for c in _registry.RUNTIME_CLASSIFICATIONS), word
