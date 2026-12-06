# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Registrations carry their plugin's namespace.

Every class-level registry table is keyed by ``RegistrationKey``
(classification, namespace, name). The namespace is derived from the
plugin's distribution name (``cs-image-system-`` and ``-plugin`` dropped)
or named by ``PluginMetadata.namespace``; a plugin with neither is refused
at discovery with the field named. A bare ``type:`` word resolves when one
class answers to it, whatever the namespaces carrying it; different
classes under one word are ambiguous, and the error names every qualified
form (``<namespace>/<name>``), which resolves directly. The same class
under several namespaces is one registration (two terraform roots, one
version checker); a different class under one key is the collision.
"""
from __future__ import annotations

import types
from typing import Any, cast

import pytest

from cs_image_system.base.registry import AmbiguousTypeError, RegistrationKey, Registry
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.engine import loader

# version checkers: a classification the contract declares no protocol for,
# so a synthetic class needs only csis_name/csis_classifier
WORD = "tofu"
#: the docker instance root's word, one plugin's alone
DOCKER_ROOT_WORD = "tofu-docker"


class _CheckerOne:
    @classmethod
    def csis_name(cls) -> str:
        return WORD

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER


class _CheckerTwo(_CheckerOne):
    pass


def _plugin(namespace: str | None, cls: type) -> PluginMetadata:
    return PluginMetadata(services={WORD: [cast(Any, cls)]}, namespace=namespace)


def _load(reg: Registry, md: PluginMetadata, namespace: str) -> None:
    """What the loader does for one plugin's metadata."""
    reg.register_plugin_metadata(md, namespace=namespace)
    for services in md.services.values():
        for service in services:
            reg.register_service(service, namespace=namespace)


@pytest.fixture
def two_plugins() -> Registry:
    reg = Registry()
    _load(reg, _plugin(None, _CheckerOne), "one")
    _load(reg, _plugin(None, _CheckerTwo), "two")
    return reg


# --------------------------------------------------------------- two plugins, one word

def test_two_plugins_register_one_word_under_one_classification_and_the_load_succeeds(two_plugins: Registry):
    keys = two_plugins.registration_keys(VCT.VERSION_CHECKER)
    assert keys == [RegistrationKey(VCT.VERSION_CHECKER, "one", WORD), RegistrationKey(VCT.VERSION_CHECKER, "two", WORD)]
    assert two_plugins.models[keys[0]] is _CheckerOne and two_plugins.models[keys[1]] is _CheckerTwo
    assert two_plugins.registry[keys[0]] is _CheckerOne and two_plugins.registry[keys[1]] is _CheckerTwo
    # the typed key, never a joined string
    assert all(isinstance(k, RegistrationKey) for k in two_plugins.models) and all(isinstance(k, tuple) for k in two_plugins.registry)
    assert two_plugins.vct_type_registry[VCT.VERSION_CHECKER] == [_CheckerOne, _CheckerTwo]
    assert two_plugins.reverse_registry[_CheckerOne] == [keys[0]]


def test_the_bare_word_is_refused_naming_both_qualified_forms(two_plugins: Registry):
    with pytest.raises(AmbiguousTypeError) as refused:
        two_plugins.get_model(VCT.VERSION_CHECKER, WORD)
    message = str(refused.value)
    assert message.startswith(f"type '{WORD}' is ambiguous") and f"one/{WORD}, two/{WORD}" in message
    assert refused.value.keys == two_plugins.registration_keys(VCT.VERSION_CHECKER)
    with pytest.raises(AmbiguousTypeError, match=f"one/{WORD}, two/{WORD}"):
        two_plugins.get_builder_for_model(WORD, VCT.VERSION_CHECKER)
    # the listing by classification shows the qualified forms where the bare word is taken twice
    assert two_plugins.models_under(VCT.VERSION_CHECKER) == {f"one/{WORD}": _CheckerOne, f"two/{WORD}": _CheckerTwo}


def test_each_qualified_form_resolves_to_its_class(two_plugins: Registry):
    assert two_plugins.get_model(VCT.VERSION_CHECKER, f"one/{WORD}") is _CheckerOne
    assert two_plugins.get_model(VCT.VERSION_CHECKER, f"two/{WORD}") is _CheckerTwo
    assert two_plugins.get_builder_for_model(f"one/{WORD}", VCT.VERSION_CHECKER) is _CheckerOne
    assert two_plugins.get_builder_for_model(f"two/{WORD}", VCT.VERSION_CHECKER) is _CheckerTwo
    assert two_plugins.get_model(VCT.VERSION_CHECKER, f"three/{WORD}") is None, "a namespace nobody registered"
    assert two_plugins.get_model(VCT.VERSION_CHECKER, "nobody") is None, "a word nobody registered"
    assert two_plugins.get_model(VCT.INSTANCE_BUILDER_MODEL, WORD) is None, "another classification"


def test_register_service_refuses_a_second_class_under_the_same_key(two_plugins: Registry):
    with pytest.raises(ValueError, match=f"Type Collision: service one/{WORD} under version_checker"):
        two_plugins.register_service(cast(Any, _CheckerTwo), namespace="one")
    # the same class again under the same key is the same registration
    two_plugins.register_service(cast(Any, _CheckerOne), namespace="one")
    assert two_plugins.reverse_registry[_CheckerOne] == [RegistrationKey(VCT.VERSION_CHECKER, "one", WORD)]
    # register_plugin_metadata holds the models table to the same rule
    with pytest.raises(ValueError, match=f"Type Collision: one/{WORD} under version_checker"):
        two_plugins.register_plugin_metadata(_plugin(None, _CheckerTwo), namespace="one")
    # and a service needs its namespace
    with pytest.raises(TypeError):
        two_plugins.register_service(cast(Any, _CheckerOne))  # type: ignore[call-arg]


def test_validate_reports_the_ambiguous_word_as_one_configuration_error(two_plugins: Registry):
    from cs_image_system.engine.commands.load_failures import classify_load_failure
    try:
        two_plugins.get_model(VCT.VERSION_CHECKER, WORD)
    except AmbiguousTypeError as e:
        failure = classify_load_failure(e)
    else:  # pragma: no cover
        pytest.fail("not refused")
    assert failure is not None and failure.kind == "configuration" and failure.code == 1
    assert len(failure.lines) == 2 and "is ambiguous" in failure.lines[0] and f"one/{WORD}, two/{WORD}" in failure.lines[0]
    assert "1 error(s)" in failure.lines[1]


# ----------------------------------------------------- the same class under two namespaces

ROOTS = {"aws-tofu-ebs-instance": "cs_image_system.aws_tofu_ebs_instance_plugin.main",
         "tf-docker": "cs_image_system.tf_docker_plugin.main"}
#: a second terraform-root plugin's namespace, a stand-in carrying the same checker beside the docker roots
#: (spec 007: the AWS roots that were the second leave with the AWS family)
STAND_IN_ROOTS = "stand-in-roots"


def _same_class_under_two_namespaces(reg: Registry, namespaces: list[str]) -> None:
    from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker
    keys = [k for k in reg.registration_keys(VCT.VERSION_CHECKER) if k.name == WORD]
    assert [k.namespace for k in keys] == sorted(namespaces)
    assert reg.get_model(VCT.VERSION_CHECKER, WORD) is TofuVersionChecker
    assert reg.get_builder_for_model(WORD, VCT.VERSION_CHECKER) is TofuVersionChecker
    for namespace in namespaces:
        assert reg.get_model(VCT.VERSION_CHECKER, f"{namespace}/{WORD}") is TofuVersionChecker
    assert reg.models_under(VCT.VERSION_CHECKER)[WORD] is TofuVersionChecker
    assert reg.vct_type_registry[VCT.VERSION_CHECKER].count(TofuVersionChecker) == 1
    assert sorted(k.namespace for k in reg.reverse_registry[TofuVersionChecker]) == sorted(namespaces)


def test_the_same_class_under_two_namespaces_is_one_registration():
    """The version checker every terraform-root plugin carries, so a tree
    with roots on one provider alone still has its tool checked: two keys,
    one class, and the bare word resolves to it (not ambiguous). The docker
    roots and a stand-in second roots plugin carry it."""
    from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker
    reg = Registry()
    _load(reg, __import__(ROOTS["tf-docker"], fromlist=["initialize"]).initialize(), "tf-docker")
    _load(reg, _plugin(None, TofuVersionChecker), STAND_IN_ROOTS)
    _same_class_under_two_namespaces(reg, ["tf-docker", STAND_IN_ROOTS])


# AWS-only (specification 007): the AWS instance root's own plugin carries the same checker as docker's;
# T040 carries it. The core rule is proven above on the docker roots and a stand-in.
def test_the_aws_and_docker_roots_carry_one_checker_registration():
    reg = Registry()
    for namespace, module in ROOTS.items():
        _load(reg, __import__(module, fromlist=["initialize"]).initialize(), namespace)
    _same_class_under_two_namespaces(reg, list(ROOTS))


def test_the_installed_roots_resolve_the_checker_by_the_bare_word():

    from cs_image_system.engine.loader import installed_registry
    from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker
    reg = installed_registry()
    assert reg.get_model(VCT.VERSION_CHECKER, WORD) is TofuVersionChecker
    assert reg.get_model(VCT.VERSION_CHECKER, f"tf-docker/{WORD}") is TofuVersionChecker
    # the installed instance-builder word is one root's alone, so bare and qualified agree (spec 007: the docker
    # root's word)
    docker_root = reg.get_model(VCT.INSTANCE_BUILDER_MODEL, DOCKER_ROOT_WORD)
    assert docker_root is not None
    assert reg.get_model(VCT.INSTANCE_BUILDER_MODEL, f"tf-docker/{DOCKER_ROOT_WORD}") is docker_root
    # the base plugin's registrations carry the namespace of the distribution that declares it, the
    # engine's (specification 011); the old qualified form names nothing
    assert reg.get_model(VCT.VERSION_CHECKER, "engine/executable") is reg.get_model(VCT.VERSION_CHECKER, "executable")
    assert reg.get_model(VCT.VERSION_CHECKER, "base/executable") is None


# AWS-only (specification 007): the AWS instance root's own word, `tofu`; T040 carries it.
def test_the_installed_aws_root_answers_the_bare_word_and_its_qualified_form():
    from cs_image_system.engine.loader import installed_registry
    reg = installed_registry()
    aws_root = reg.get_model(VCT.INSTANCE_BUILDER_MODEL, WORD)
    assert aws_root is not None and reg.get_model(VCT.INSTANCE_BUILDER_MODEL, f"aws-tofu-ebs-instance/{WORD}") is aws_root


# ------------------------------------------------------------- the namespace's derivation

@pytest.mark.parametrize("dist, namespace", [
    ("cs-image-system-aws-runtime-plugin", "aws-runtime"),
    ("cs-image-system-aws-tofu-ebs-instance-plugin", "aws-tofu-ebs-instance"),
    ("cs-image-system-okta-opa-plugin", "okta-opa"),
    ("cs-image-system-contract-example-plugin", "contract-example"),
    ("cs-image-system-tofu-roots", "tofu-roots"),
    ("cs-image-system-base", "base"),
    ("cs-image-system-engine", "engine"),
    ("somebody-elses-plugin", "somebody-elses"),
    ("acme-roots", "acme-roots"),
    ("CS-Image-System-Thing-Plugin", "thing"),
])
def test_the_namespace_is_derived_from_the_distribution_name(dist: str, namespace: str):
    assert loader.namespace_of_distribution(dist) == namespace


def test_every_installed_plugin_carries_the_namespace_of_its_distribution():
    loader.discover_plugins()
    derived = {d.name: d.derived_namespace for d in loader._discovered_plugins()}
    assert derived["base_plugin"] == "engine"            # declared by the engine, whose code it is (spec 011)
    # the docker distribution's two plugins, its runtime and its roots, take its one namespace (spec 007: in
    # place of the AWS runtime's and its root's)
    assert derived["docker"] == "docker"
    assert derived["contract_example_plugin"] == "contract-example"
    assert derived["posix_identity_plugin"] == "posix-identity"
    assert derived["tf-docker-plugin"] == "docker"
    assert all(ns for ns in derived.values()), derived


# AWS-only (specification 007): the AWS family's plugins take their distributions' namespaces; T040 carries it.
def test_the_aws_plugins_carry_the_namespaces_of_their_distributions():
    loader.discover_plugins()
    derived = {d.name: d.derived_namespace for d in loader._discovered_plugins()}
    assert derived["aws_plugin"] == "aws-runtime"
    assert derived["aws-tofu-ebs-instance-plugin"] == "aws-tofu-ebs-instance"



def test_the_base_plugin_is_declared_once_and_by_the_engine():
    """Specification 011, FR-007: an install that holds the engine finds the base plugin exactly once, from
    the engine's own declaration; the kit, which does not ship its code, declares none."""
    from importlib.metadata import entry_points
    found = [ep for ep in entry_points(group="cs_image_system.plugins.base") if ep.name == "base_plugin"]
    assert len(found) == 1, [(ep.value, ep.dist.name if ep.dist else None) for ep in found]
    assert found[0].dist is not None and found[0].dist.name == "cs-image-system-engine"

def test_the_metadata_field_overrides_the_derivation():
    md = PluginMetadata(namespace="chosen")
    assert loader.namespace_for("p", md, "derived") == "chosen"
    assert loader.namespace_for("p", PluginMetadata(), "derived") == "derived"
    assert Registry.namespace_of(md) == "chosen" and Registry.namespace_of(PluginMetadata(), "derived") == "derived"
    with pytest.raises(loader.PluginNamespaceError, match="may not contain '/'"):
        loader.namespace_for("p", PluginMetadata(namespace="a/b"), None)


class _FakeEntryPoints:
    """What ``entry_points(group=...)`` answers: a sized iterable of entry
    points, each by name."""

    def __init__(self, *points: Any) -> None:
        self._points = {p.name: p for p in points}

    def __len__(self) -> int:
        return len(self._points)

    def __iter__(self):
        return iter(self._points.values())

    def __getitem__(self, name: str) -> Any:
        return self._points[name]


def _with_entry_points(monkeypatch, *points: Any) -> None:
    # under ``other``: a synthetic plugin that registers nothing is of no
    # named kind, and the loader holds a named group to what is registered
    def fake_entry_points(group: str) -> _FakeEntryPoints:
        return _FakeEntryPoints(*points) if group.endswith(".other") else _FakeEntryPoints()
    monkeypatch.setattr(loader, "entry_points", fake_entry_points)


def test_a_plugin_without_a_distribution_and_without_the_field_is_refused_at_load(monkeypatch):
    nameless = types.SimpleNamespace(name="nameless", dist=None, load=lambda: (lambda: PluginMetadata()))
    _with_entry_points(monkeypatch, nameless)
    found, unusable = loader.discover()
    assert found == ()
    [refused] = unusable
    assert refused.cause == loader.REFUSED and "nameless" in str(refused) and "PluginMetadata.namespace" in refused.detail


def test_a_plugin_without_a_distribution_loads_when_its_metadata_names_the_namespace(monkeypatch):
    named = types.SimpleNamespace(name="named", dist=None, load=lambda: (lambda: PluginMetadata(namespace="mine")))
    _with_entry_points(monkeypatch, named)
    found = loader.discover()[0]
    assert [(d.plugin_type, d.name, d.derived_namespace) for d in found] == [("other", "named", None)]
    assert loader.namespace_for("named", found[0].initializer(), found[0].derived_namespace) == "mine"


def test_a_plugin_with_a_distribution_takes_its_namespace_from_it(monkeypatch):
    dist = types.SimpleNamespace(name="cs-image-system-stand-in-plugin")
    shipped = types.SimpleNamespace(name="shipped", dist=dist, load=lambda: (lambda: PluginMetadata()))
    _with_entry_points(monkeypatch, shipped)
    found = loader.discover()[0]
    assert found[0].derived_namespace == "stand-in"


# ------------------------------------------------------------------ what is recorded

def test_a_word_splits_into_its_namespace_and_its_name():
    """A bare word has no namespace and is its own name part; a qualified
    word splits at the first `/`. (What a run records for a builder is the
    word the registry lists its class by, specification 009: see
    tests/test_qualified_builder_words.py.)"""
    from cs_image_system.base.registry import bare_name, split_qualified
    assert split_qualified(WORD) == (None, WORD)
    assert split_qualified(f"tf-docker/{WORD}") == ("tf-docker", WORD)
    assert bare_name(f"tf-docker/{WORD}") == WORD == bare_name(WORD)
    assert RegistrationKey(VCT.VERSION_CHECKER, "tf-docker", WORD).qualified == f"tf-docker/{WORD}"


def test_the_default_word_keeps_its_meaning(two_plugins: Registry):
    two_plugins.set_default_for(VCT.VERSION_CHECKER, f"one/{WORD}")
    assert two_plugins.get_default_for(VCT.VERSION_CHECKER) == f"one/{WORD}"
    assert two_plugins.get_model(VCT.VERSION_CHECKER, two_plugins.get_default_for(VCT.VERSION_CHECKER) or "") is _CheckerOne
