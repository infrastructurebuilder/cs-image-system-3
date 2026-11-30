# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Which installed runtime is the local stand-in is declared and, when
there is a choice, named: never settled by a type's name or by order.

A runtime declares itself a stand-in by returning a target factory from
``local_test_target()``. One such runtime installed is the stand-in. Two or
more need one named. None means there is none.
"""
from __future__ import annotations

import pytest

from cs_image_system.base.image_sources import StandInChoiceError, stand_in_runtime_type, stand_in_types


def _runtime(name: str, offers: bool) -> type:
    return type(f"Runtime_{name}", (), {
        "csis_name": classmethod(lambda cls: name),
        "local_test_target": classmethod(lambda cls: (lambda image, executables=None: None) if offers else None),
    })


ALPHA, BETA, PLAIN = _runtime("alpha", True), _runtime("beta", True), _runtime("plain", False)


def test_a_runtime_is_a_stand_in_only_when_it_returns_a_target_factory():
    assert stand_in_types({"alpha": ALPHA, "plain": PLAIN}) == ["alpha"]
    assert stand_in_types({"plain": PLAIN}) == []


def test_with_no_stand_in_installed_there_is_none():
    assert stand_in_runtime_type({"plain": PLAIN}) is None
    assert stand_in_runtime_type({}) is None


def test_the_only_stand_in_installed_is_the_one_used():
    assert stand_in_runtime_type({"beta": BETA, "plain": PLAIN}) == "beta"


def test_two_stand_ins_and_none_named_is_refused_naming_both():
    with pytest.raises(StandInChoiceError) as e:
        stand_in_runtime_type({"beta": BETA, "alpha": ALPHA})
    assert "alpha" in str(e.value) and "beta" in str(e.value) and "--stand-in" in str(e.value)


@pytest.mark.parametrize("named", ["alpha", "beta"])
def test_two_stand_ins_and_one_named_is_the_one_named_whatever_the_order(named: str):
    assert stand_in_runtime_type({"alpha": ALPHA, "beta": BETA}, named) == named
    assert stand_in_runtime_type({"beta": BETA, "alpha": ALPHA}, named) == named


@pytest.mark.parametrize("classes", [{"alpha": ALPHA}, {"alpha": ALPHA, "beta": BETA}, {}])
def test_a_name_that_cannot_serve_is_refused(classes):
    with pytest.raises(StandInChoiceError):
        stand_in_runtime_type({**classes, "plain": PLAIN}, "plain")


# ------------------------------------------- a stand-in named bare or qualified (spec 006)
ONE_RT, TWO_RT = _runtime("rt", True), _runtime("rt", True)
#: two stand-ins that share one bare word, listed by their qualified words as a registry lists them
SHARED = {"one/rt": ONE_RT, "two/rt": TWO_RT}


def _namespaces(table: dict[type, tuple[str, ...]]):
    """What a registry knows of each class's namespaces, as the callers pass it."""
    return lambda cls: table.get(cls, ())


def test_a_qualified_name_for_a_stand_in_listed_bare_is_the_word_it_is_listed_by():
    classes = {"alpha": ALPHA, "beta": BETA}
    assert stand_in_runtime_type(classes, "some-plugin/alpha") == "alpha"
    known = _namespaces({ALPHA: ("some-plugin",), BETA: ("other-plugin",)})
    assert stand_in_runtime_type(classes, "some-plugin/alpha", namespaces=known) == "alpha"
    assert stand_in_runtime_type(classes, "other-plugin/beta", namespaces=known) == "beta"


@pytest.mark.parametrize("named", sorted(SHARED))
def test_two_stand_ins_of_one_bare_word_are_each_found_by_their_qualified_name(named: str):
    known = _namespaces({ONE_RT: ("one",), TWO_RT: ("two",)})
    for kw in ({}, {"namespaces": known}):
        assert stand_in_runtime_type(SHARED, named, **kw) == named


def test_the_bare_word_two_stand_ins_share_is_refused_naming_both():
    with pytest.raises(StandInChoiceError) as e:
        stand_in_runtime_type(SHARED, "rt")
    assert "one/rt" in str(e.value) and "two/rt" in str(e.value)


@pytest.mark.parametrize("named", ["nobody/alpha", "other-plugin/alpha"])
def test_a_qualified_name_whose_namespace_is_not_the_stand_ins_cannot_serve(named: str):
    """The rule the catalog reads a runtime's blocks by: a namespace that is
    not the runtime's names nothing, so it is refused as one that cannot
    serve, naming the stand-in that can."""
    known = _namespaces({ALPHA: ("some-plugin",), BETA: ("other-plugin",)})
    with pytest.raises(StandInChoiceError) as e:
        stand_in_runtime_type({"alpha": ALPHA, "plain": PLAIN}, named, namespaces=known)
    assert named in str(e.value) and "alpha" in str(e.value).replace(named, "")


@pytest.mark.parametrize("named", ["one/alpha", "two/alpha", "alpha"])
def test_a_stand_in_two_plugins_carry_is_named_under_either_namespace(named: str):
    assert stand_in_runtime_type({"alpha": ALPHA}, named, namespaces=_namespaces({ALPHA: ("one", "two")})) == "alpha"


def test_a_registry_knows_every_namespace_a_class_is_registered_under():
    """The registry's knowledge the callers pass: every namespace its
    table holds the class under, not only the one its instances are
    keyed by; a class it does not hold has none but the core's."""
    from cs_image_system.base.image_sources import registry_namespaces
    from cs_image_system.base.registry import CORE_NAMESPACE, RegistrationKey, Registry
    from cs_image_system.contract.constants import VCT
    reg = Registry()
    for namespace in ("two", "one"):
        reg._register_model(RegistrationKey(VCT.RUNTIME_BUILDER, namespace, "alpha"), ALPHA)
    known = registry_namespaces(reg)
    assert known(ALPHA) == ("one", "two")
    assert known(BETA) == (CORE_NAMESPACE,)
    assert stand_in_runtime_type(reg.runtime_builder_classes(), "two/alpha", namespaces=known) == "alpha"
    with pytest.raises(StandInChoiceError):
        stand_in_runtime_type(reg.runtime_builder_classes(), "three/alpha", namespaces=known)
