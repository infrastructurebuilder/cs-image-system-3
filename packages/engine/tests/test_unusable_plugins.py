# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""An installed plugin that cannot be used is an absence, and two that
collide are two absences: nothing either does can change or break another.

Held on entry points the test supplies. A plugin whose module does not
import, one that is refused, and two plugins that collide are each skipped
with one error line that names them; the plugins beside them load; and
neither side of a collision wins, whichever was found first. The same class
registered by several plugins is one registration and no collision.
"""
from __future__ import annotations

import logging
import types
from typing import Any, cast

import pytest

from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.engine import loader

WORD = "thing"


class _CheckerOne:
    """A version checker: a classification no protocol holds, so a
    synthetic class needs only its name and its classification."""

    @classmethod
    def csis_name(cls) -> str:
        return WORD

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER


class _CheckerTwo(_CheckerOne):
    pass


def _point(name: str, cls: type | None = None, *, namespace: str | None = None, dist: str | None = None) -> Any:
    md = PluginMetadata(services={WORD: [cast(Any, cls)]} if cls else {}, namespace=namespace)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=dist or f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def _discover(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, *points: Any):
    monkeypatch.setattr(loader, "entry_points", lambda group: list(points) if group.endswith(".other") else [])
    with caplog.at_level(logging.ERROR, logger=loader.__name__):
        found, unusable = loader.discover()
    return [d.name for d in found], unusable, [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]


def test_two_plugins_with_different_classes_under_one_key_are_both_skipped(monkeypatch, caplog):
    points = [_point("alpha", _CheckerOne, namespace="shared"), _point("beta", _CheckerTwo, namespace="shared"),
              _point("gamma", _CheckerOne, namespace="apart")]
    found, unusable, lines = _discover(monkeypatch, caplog, *points)
    assert found == ["gamma"]                                          # the bystander loads
    assert sorted(u.plugin for u in unusable) == ["alpha", "beta"]
    assert all(u.cause == loader.COLLIDES and f"shared/{WORD}" in u.claim for u in unusable)
    assert len(lines) == 1 and "alpha" in lines[0] and "beta" in lines[0] and f"shared/{WORD}" in lines[0]


def test_neither_side_of_a_collision_wins_whichever_was_found_first(monkeypatch, caplog):
    forward = [_point("alpha", _CheckerOne, namespace="shared"), _point("beta", _CheckerTwo, namespace="shared")]
    assert _discover(monkeypatch, caplog, *forward)[0] == []
    assert _discover(monkeypatch, caplog, *reversed(forward))[0] == []


def test_the_same_class_from_two_plugins_is_one_registration_and_no_collision(monkeypatch, caplog):
    points = [_point("alpha", _CheckerOne, namespace="shared"), _point("beta", _CheckerOne, namespace="shared")]
    found, unusable, lines = _discover(monkeypatch, caplog, *points)
    assert found == ["alpha", "beta"] and unusable == () and lines == []


def test_two_distributions_declaring_one_entry_point_name_are_both_skipped(monkeypatch, caplog):
    points = [_point("same", dist="cs-image-system-first-plugin", namespace="first"),
              _point("same", dist="cs-image-system-second-plugin", namespace="second"),
              _point("other", namespace="other")]
    found, unusable, lines = _discover(monkeypatch, caplog, *points)
    assert found == ["other"]
    assert sorted(u.distribution for u in unusable) == ["cs-image-system-first-plugin", "cs-image-system-second-plugin"]
    assert len(lines) == 1 and "cs-image-system-first-plugin" in lines[0] and "cs-image-system-second-plugin" in lines[0]


def test_a_refused_plugin_keeps_the_words_it_would_have_registered(monkeypatch, caplog):
    """So a configuration that needs one of them can be told the plugin is
    installed and why it could not be used."""
    misfiled = _point("misfiled", _CheckerOne, namespace="mis")        # a checker is not an image plugin
    monkeypatch.setattr(loader, "entry_points", lambda group: [misfiled] if group.endswith(".image") else [])
    found, unusable = loader.discover()
    assert found == ()
    [refused] = unusable
    assert refused.cause == loader.REFUSED and refused.words == (f"{VCT.VERSION_CHECKER.value}:{WORD}",)
    assert refused.distribution == "cs-image-system-misfiled-plugin" and "misfiled" in refused.said()


def test_what_this_process_could_not_use_is_empty_for_the_installed_plugins():
    """The installed plugins of this repository are all usable; the record
    is read from the one discovery every run shares."""
    assert loader.unusable_plugins() == ()


# ------------------------------------------------------------ what a configuration that needs one is told

def _unknown(word: str):
    from cs_image_system.base.registry import UnknownTypeError
    return UnknownTypeError(VCT.RUNTIME_BUILDER_MODEL, word, ["something-else"])


def test_a_word_of_an_unusable_plugin_is_said_to_be_installed_but_unusable_with_the_cause():
    from cs_image_system.engine.commands.load_failures import unknown_type_lines
    refused = loader.Unusable("thing", "cs-image-system-thing-plugin", "runtime", loader.REFUSED,
                              "it lacks a member", (f"container_builder_model:{WORD}",))
    [line] = unknown_type_lines(_unknown(WORD), (refused,))
    assert "thing (cs-image-system-thing-plugin)" in line          # the plugin is named, with its cause,
    assert "it lacks a member" in line and "install the extra" not in line   # and nobody is told to install it


def test_a_word_nothing_registers_keeps_its_own_line_and_names_plugins_whose_words_are_not_known():
    from cs_image_system.engine.commands.load_failures import unknown_type_lines
    broken = loader.Unusable("broken", "cs-image-system-broken-plugin", "runtime", loader.FAILED_TO_IMPORT,
                             "ImportError: No module named 'x'")
    other = loader.Unusable("other", "cs-image-system-other-plugin", "runtime", loader.REFUSED, "refused", ("x:unrelated",))
    lines = unknown_type_lines(_unknown(WORD), (broken, other))
    assert len(lines) == 2 and WORD in lines[0]
    assert "broken (cs-image-system-broken-plugin)" in lines[1] and "No module named 'x'" in lines[1]
    assert unknown_type_lines(_unknown(WORD), ()) == [lines[0]]            # nothing unusable: the word's own line alone


def test_the_credential_prefixes_asked_are_those_of_the_declared_builders_when_given():
    from cs_image_system.engine.commands import preflight

    class _Mine:
        @classmethod
        def credential_environment_prefixes(cls):
            return ("MINE_",)

    class _Neighbour:
        @classmethod
        def credential_environment_prefixes(cls):
            return ("NEIGHBOUR_",)

    reg = types.SimpleNamespace(runtime_builder_classes=lambda: {"mine": _Mine, "neighbour": _Neighbour},
                                vct_type_registry={})
    env = {"MINE_TOKEN": "", "NEIGHBOUR_TOKEN": ""}
    assert preflight.empty_environment_credentials(reg, env) == ["MINE_TOKEN", "NEIGHBOUR_TOKEN"]      # nothing loaded: all
    assert preflight.empty_environment_credentials(reg, env, declared=[_Mine]) == ["MINE_TOKEN"]        # a loaded tree's own


def test_a_collision_is_said_with_both_plugins_to_a_configuration_that_needs_the_word():
    from cs_image_system.engine.commands.load_failures import unknown_type_lines
    collided = loader.Unusable("alpha", "cs-image-system-alpha-plugin", "runtime", loader.COLLIDES, "x",
                               (f"container_builder_model:{WORD}",), "beta (cs-image-system-beta-plugin)",
                               f"enrollment kind {WORD!r}")
    [line] = unknown_type_lines(_unknown(WORD), (collided,))
    assert "alpha (cs-image-system-alpha-plugin)" in line and "beta (cs-image-system-beta-plugin)" in line
    assert "enrollment kind" in line and "install the extra" not in line


# ------------------------------------------------------------ the ways a single plugin is skipped

def _raising(name: str, error: Exception) -> Any:
    def load() -> Any:
        raise error
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"), load=load)


def test_a_plugin_that_fails_to_import_is_skipped_named_and_the_others_load(monkeypatch, caplog):
    found, unusable, lines = _discover(monkeypatch, caplog, _raising("broken", ImportError("no module named gone")),
                                       _point("sound", _CheckerOne, namespace="sound"))
    assert found == ["sound"]
    [broken] = unusable
    assert broken.cause == loader.FAILED_TO_IMPORT and "no module named gone" in broken.detail
    assert len(lines) == 1 and "broken (cs-image-system-broken-plugin)" in lines[0] and "no module named gone" in lines[0]


def test_a_plugin_with_no_namespace_is_refused_skipped_and_the_others_load(monkeypatch, caplog):
    nameless = _point("nameless", _CheckerOne)
    nameless.dist = None                                   # no distribution to derive one from, and none named
    found, unusable, lines = _discover(monkeypatch, caplog, nameless, _point("sound", _CheckerOne, namespace="sound"))
    assert found == ["sound"]
    [refused] = unusable
    assert refused.cause == loader.REFUSED and "namespace" in refused.detail
    assert len(lines) == 1 and "nameless" in lines[0]


class _NotAGroupBuilder:
    """Filed as a group builder and carrying none of its protocol's members."""

    @classmethod
    def csis_name(cls) -> str:
        return WORD

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.GROUP_BUILDER


def test_a_plugin_whose_class_does_not_conform_is_refused_skipped_and_the_others_load(monkeypatch, caplog):
    found, unusable, lines = _discover(monkeypatch, caplog, _point("short", _NotAGroupBuilder, namespace="short"),
                                       _point("sound", _CheckerOne, namespace="sound"))
    assert found == ["sound"]
    [refused] = unusable
    assert refused.cause == loader.REFUSED and "does not conform" in refused.detail
    assert refused.words == (f"{VCT.GROUP_BUILDER.value}:{WORD}",)
    assert len(lines) == 1 and "short (cs-image-system-short-plugin)" in lines[0]


# ------------------------------------------------------------ an image-source block for another plugin's runtime

def _runtime(name: str, blocks: tuple[str, ...]) -> Any:
    """A plugin that registers the runtime type ``name`` and ships an
    image-source catalog with a block for each of ``blocks``."""
    cls = type(f"Runtime_{name}", (), {
        "csis_name": classmethod(lambda cls: name),
        "csis_classifier": classmethod(lambda cls: VCT.RUNTIME_BUILDER),
        "image_source_entries": classmethod(lambda cls: [{"family": "x", "sources": {b: {"name": name} for b in blocks}}]),
    })
    md = PluginMetadata(services={name: [cast(Any, cls)]}, namespace=name)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def test_a_plugin_shipping_an_image_source_block_for_anothers_runtime_type_skips_both(monkeypatch, caplog):
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the classes here are stand-ins
    found, unusable, lines = _discover(monkeypatch, caplog, _runtime("alpha", ("alpha",)),
                                       _runtime("beta", ("beta", "alpha")), _runtime("gamma", ("gamma", "nobodys")))
    assert found == ["gamma"]                             # a block for a type nobody registers is no collision
    assert sorted(u.plugin for u in unusable) == ["alpha", "beta"]
    assert all(u.cause == loader.COLLIDES and u.claim == "image-source block 'alpha'" for u in unusable)
    assert len(lines) == 1 and "alpha (cs-image-system-alpha-plugin)" in lines[0] \
        and "beta (cs-image-system-beta-plugin)" in lines[0] and "image-source block 'alpha'" in lines[0]


# ------------------------------------------------------------ who is asked about a failed load

def test_a_failed_load_is_classified_only_by_the_classes_the_configuration_declares():
    """A provider installed beside a configuration and not used by it is
    never asked what a failure means: it cannot claim another's failure."""
    from cs_image_system.contract.session import LoadFailureReport
    from cs_image_system.engine.commands import load_failures

    def claiming(word: str) -> type:
        return type(f"Builder_{word}", (), {
            "csis_name": classmethod(lambda cls: word),
            "classify_failure": classmethod(
                lambda cls, exc: LoadFailureReport("environment", [f"{word} claims it"], code=2)),
        })

    reg = cast(Any, types.SimpleNamespace(builders={"m1": claiming("neighbour"), "m2": claiming("mine")}))
    failed = RuntimeError("the daemon did not answer")
    # nothing known of the configuration: every installed class is asked, and the first to claim it answers
    assert cast(Any, load_failures.classify_load_failure(failed, reg)).lines == ["neighbour claims it"]
    # the configuration declares only `mine` (a qualified word names it too): the neighbour is not asked
    for declared in (["mine"], ["ns/mine"]):
        assert cast(Any, load_failures.classify_load_failure(failed, reg, declared_types=declared)).lines == ["mine claims it"]
    # a configuration that declares neither: nobody claims it, and it keeps its traceback
    assert load_failures.classify_load_failure(failed, reg, declared_types=["something-else"]) is None


# ------------------------------------------------------------ nothing a plugin answers or registers stops a load

def _answering(name: str, hook) -> Any:
    """A runtime plugin whose image-source hook is ``hook``."""
    cls = type(f"Runtime_{name}", (), {
        "csis_name": classmethod(lambda cls: name),
        "csis_classifier": classmethod(lambda cls: VCT.RUNTIME_BUILDER),
        "image_source_entries": classmethod(hook),
    })
    md = PluginMetadata(services={name: [cast(Any, cls)]}, namespace=name)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def _raises(cls):
    raise RuntimeError("the catalog file is unreadable")


@pytest.mark.parametrize("hook", [_raises, lambda cls: ["not a mapping"]], ids=["raises", "answers no mapping"])
def test_an_image_source_hook_that_cannot_be_read_skips_its_plugin_and_the_others_load(monkeypatch, caplog, hook):
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the classes here are stand-ins
    found, unusable, lines = _discover(monkeypatch, caplog, _answering("broken", hook),
                                       _runtime("sound", ("sound",)))
    assert found == ["sound"]
    [skipped] = unusable
    assert skipped.plugin == "broken" and skipped.cause == loader.REFUSED
    assert len(lines) == 1 and "broken (cs-image-system-broken-plugin)" in lines[0]


class _Model:
    pass


class _BuilderOne:
    pass


class _BuilderTwo:
    pass


def _building(name: str, builder: type) -> Any:
    md = PluginMetadata(services={WORD: [cast(Any, _CheckerOne)]}, builders_for_models={cast(Any, _Model): cast(Any, builder)},
                        namespace=name)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def test_two_plugins_naming_different_builders_for_one_model_are_both_skipped_whichever_was_first(monkeypatch, caplog):
    pair = [_building("alpha", _BuilderOne), _building("beta", _BuilderTwo)]
    for points in (pair, list(reversed(pair))):
        caplog.clear()
        found, unusable, lines = _discover(monkeypatch, caplog, *points, _building("gamma", _BuilderOne),
                                           _point("sound", _CheckerOne, namespace="sound"))
        # gamma names the builder alpha names, and is in the collision all the same: the model is disputed, and
        # letting the plugins that agree keep it would make the outcome depend on who else was found
        assert found == ["sound"]
        assert sorted(u.plugin for u in unusable) == ["alpha", "beta", "gamma"]
        assert all(u.cause == loader.COLLIDES for u in unusable)
        assert lines and all("beta" in line and "_Model" in line for line in lines)      # each line names two that differ


def test_the_same_builder_for_one_model_from_two_plugins_is_no_collision(monkeypatch, caplog):
    found, unusable, lines = _discover(monkeypatch, caplog, _building("alpha", _BuilderOne), _building("beta", _BuilderOne))
    assert found == ["alpha", "beta"] and unusable == () and lines == []


def _defaulting(name: str, model_name: str) -> Any:
    model = type(model_name, (), {})
    md = PluginMetadata(services={}, injected_models={VCT.VERSION_CHECKER: cast(Any, model)},
                        is_injected_models_default=True, namespace=name)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def test_two_plugins_each_marking_a_default_of_one_classification_are_both_skipped(monkeypatch, caplog):
    found, unusable, lines = _discover(monkeypatch, caplog, _defaulting("alpha", "ModelA"), _defaulting("beta", "ModelB"),
                                       _point("sound", _CheckerOne, namespace="sound"))
    assert found == ["sound"]
    assert sorted(u.plugin for u in unusable) == ["alpha", "beta"] and all(u.cause == loader.COLLIDES for u in unusable)
    assert len(lines) == 1 and "alpha" in lines[0] and "beta" in lines[0]


def test_whatever_else_a_registry_refuses_skips_the_plugin_it_refused_and_never_the_load(monkeypatch, caplog):
    """The net under the collisions known by kind: a registration the
    registry refuses for a reason discovery has no name for skips that
    plugin, named with the registry's words, and the load goes on."""
    from cs_image_system.base import registry
    real = registry.Registry.register_service

    def refuses_beta(self, service, **kwargs):
        if kwargs.get("namespace") == "beta" and self.models:
            raise ValueError("the registry refuses this one beside the others")
        return real(self, service, **kwargs)
    monkeypatch.setattr(registry.Registry, "register_service", refuses_beta)
    found, unusable, lines = _discover(monkeypatch, caplog, _point("alpha", _CheckerOne, namespace="alpha"),
                                       _point("beta", _CheckerOne, namespace="beta"))
    assert found == ["alpha"]
    [skipped] = unusable
    assert skipped.plugin == "beta" and skipped.cause == loader.REFUSED and "beside the others" in skipped.detail
    assert len(lines) == 1 and "beta" in lines[0]
    reg = registry.Registry()
    monkeypatch.setattr(loader, "_discovered_plugins", lambda: loader.discover()[0])
    loader.load_plugins(reg)                                   # what discovery left loads without raising


def test_a_refusal_is_written_on_one_line_however_many_shortfalls_it_has(monkeypatch, caplog):
    class _TwoShortfalls(_NotAGroupBuilder):
        pass
    md = PluginMetadata(services={WORD: [cast(Any, _NotAGroupBuilder)], "other": [cast(Any, _TwoShortfalls)]}, namespace="short")
    point = types.SimpleNamespace(name="short", dist=types.SimpleNamespace(name="cs-image-system-short-plugin"),
                                  load=lambda: (lambda: md))
    _found, [refused], lines = _discover(monkeypatch, caplog, point)
    assert refused.detail.count("does not conform") == 2            # two classes fall short,
    assert len(lines) == 1 and "\n" not in lines[0]                  # and the record is still one line


# ------------------------------------------------------------ who is named

def _injecting(name: str, model_name: str) -> Any:
    model = type(model_name, (), {})
    md = PluginMetadata(services={}, injected_models={VCT.VERSION_CHECKER: cast(Any, model)}, namespace="shared")
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=f"cs-image-system-{name}-plugin"),
                                 load=lambda: (lambda: md))


def test_two_plugins_injecting_different_models_under_one_key_are_both_skipped_in_either_order(monkeypatch, caplog):
    pair = [_injecting("alpha", "Thing"), _injecting("beta", "Thing")]
    for points in (pair, list(reversed(pair))):
        caplog.clear()
        found, unusable, lines = _discover(monkeypatch, caplog, *points, _point("sound", _CheckerOne, namespace="sound"))
        assert found == ["sound"]
        assert sorted(u.plugin for u in unusable) == ["alpha", "beta"] and all(u.cause == loader.COLLIDES for u in unusable)
        assert len(lines) == 1 and "alpha" in lines[0] and "beta" in lines[0]


def test_each_line_over_one_key_names_two_plugins_that_register_different_classes(monkeypatch, caplog):
    points = [_point("alpha", _CheckerOne, namespace="shared"), _point("beta", _CheckerOne, namespace="shared"),
              _point("gamma", _CheckerTwo, namespace="shared")]
    found, unusable, lines = _discover(monkeypatch, caplog, *points)
    assert found == [] and sorted(u.plugin for u in unusable) == ["alpha", "beta", "gamma"]
    assert lines and all("gamma" in line for line in lines)          # alpha and beta agree: never named together
    assert {u.plugin: u.other.split(" ")[0] for u in unusable}["beta"] == "gamma"


def test_a_cause_that_runs_over_several_lines_is_written_on_one(monkeypatch, caplog):
    found, [broken], lines = _discover(monkeypatch, caplog,
                                       _raising("broken", ValueError("2 validation errors\n  field a\n    missing")))
    assert found == [] and "\n" not in broken.detail
    assert len(lines) == 1 and "\n" not in lines[0] and "field a missing" in lines[0]


# ------------------------------------------------------------ an image provider (specification 018)

def _provider_class(runtime_type: str, blocks: tuple[str, ...] = ()) -> type:
    """An image provider for ``runtime_type`` on the kit's base, shipping an
    image-source block for each of ``blocks``."""
    from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase
    return type(f"Provider_{runtime_type}", (ImageProviderBase,), {
        "csis_name": classmethod(lambda cls: runtime_type),
        "image_source_entries": classmethod(
            lambda cls: [{"family": "x", "sources": {b: {"name": runtime_type} for b in blocks}}] if blocks else []),
    })


def _providing(name: str, provider: type, *, dist: str) -> Any:
    """A plugin of the distribution ``dist`` that registers ``provider`` alone."""
    md = PluginMetadata(services={name: [cast(Any, provider)]}, namespace=name)
    return types.SimpleNamespace(name=name, dist=types.SimpleNamespace(name=dist), load=lambda: (lambda: md))


def _discover_runtimes(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, *points: Any):
    """Discovery of ``points``, each declared in the runtime entry-point group."""
    monkeypatch.setattr(loader, "entry_points", lambda group: list(points) if group.endswith(".runtime") else [])
    with caplog.at_level(logging.ERROR, logger=loader.__name__):
        found, unusable = loader.discover()
    return found, unusable, [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]


def test_a_plugin_in_the_runtime_group_that_registers_only_an_image_provider_is_usable(monkeypatch, caplog):
    found, unusable, lines = _discover_runtimes(
        monkeypatch, caplog, _providing("alpha-images", _provider_class("alpha"), dist="cs-image-system-alpha-plugin"))
    assert [f.name for f in found] == ["alpha-images"] and unusable == () and lines == []


def test_a_provider_may_ship_the_block_of_the_runtime_it_serves_from_that_runtimes_distribution(monkeypatch, caplog):
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    alpha = "cs-image-system-alpha-plugin"
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, _runtime("alpha", ()),
                                                _providing("alpha-images", _provider_class("alpha", ("alpha",)), dist=alpha))
    assert sorted(f.name for f in found) == ["alpha", "alpha-images"] and unusable == () and lines == []
    # a block for a runtime type it neither registers nor serves, which another plugin registers, skips both
    caplog.clear()
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, _runtime("alpha", ()), _runtime("beta", ()),
                                                _providing("alpha-images", _provider_class("alpha", ("alpha", "beta")),
                                                           dist=alpha))
    assert [f.name for f in found] == ["alpha"]
    assert sorted(u.plugin for u in unusable) == ["alpha-images", "beta"]
    assert all(u.cause == loader.COLLIDES and u.claim == "image-source block 'beta'" for u in unusable)
    assert len(lines) == 1


def test_a_provider_short_of_its_protocol_is_refused_naming_the_member(monkeypatch, caplog):
    from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase
    short = type("ShortProvider", (), {**{k: v for k, v in vars(ImageProviderBase).items()
                                         if not k.startswith("__") and k != "retag_image"},
                                      "csis_name": classmethod(lambda cls: "alpha")})
    found, [refused], lines = _discover_runtimes(monkeypatch, caplog,
                                                 _providing("short", short, dist="cs-image-system-short-plugin"))
    assert found == () and refused.cause == loader.REFUSED
    assert len(lines) == 1 and all(word in lines[0] for word in ("ShortProvider", "ImageProviderProtocol", "retag_image"))


def test_a_provider_for_another_distributions_runtime_is_refused_alone(monkeypatch, caplog):
    """A provider is usable only from the distribution that registers its
    runtime type: one from another changes nothing of that runtime."""
    from cs_image_system.base import registry
    from cs_image_system.base.image_sources import image_provider_class_for
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    alpha = _runtime("alpha", ())
    intruder = _providing("intruder", _provider_class("alpha", ("alpha",)), dist="cs-image-system-intruder-plugin")
    lonely = _providing("lonely", _provider_class("nobodys"), dist="cs-image-system-lonely-plugin")
    for points in ([alpha, intruder, lonely], [lonely, intruder, alpha]):
        caplog.clear()
        found, unusable, lines = _discover_runtimes(monkeypatch, caplog, *points)
        assert sorted(f.name for f in found) == ["alpha", "lonely"]      # a provider for nobody's runtime still loads
        [refused] = unusable
        assert refused.plugin == "intruder" and refused.cause == loader.REFUSED
        assert len(lines) == 1 and "'alpha'" in lines[0] and "cs-image-system-alpha-plugin" in lines[0]
        # the runtime's run holds no provider for it: its image answers are those it gives with none installed
        reg = registry.Registry()
        monkeypatch.setattr(loader, "_discovered_plugins", lambda found=found: found)
        loader.load_plugins(reg, announce=False)
        assert image_provider_class_for(reg, reg.runtime_builder_classes()["alpha"]) is None


# ------------------------------------------------------------ two image providers for one runtime (specification 018)

#: the runtime type two providers dispute, and the distribution that registers it
X = "x"
X_DIST = "cs-image-system-x-plugin"


def _named(entry: str) -> str:
    """How a line names a plugin of ``X_DIST`` whose entry point is ``entry``."""
    return f"{entry} ({X_DIST})"


def _two_providers(entries: tuple[str, str]) -> list[Any]:
    """The runtime ``x``'s plugin (entry point ``x``) and two plugins of its
    distribution, under the entry points and namespaces ``entries``, each
    registering an image provider for ``x`` of a class of its own; and a
    bystander runtime of another distribution."""
    return [_runtime(X, ()), *(_providing(entry, _provider_class(X), dist=X_DIST) for entry in entries),
            _runtime("gamma", ())]


#: provider entry points that discovery finds before the runtime's (``x``), after it, and on either side of it
ORDERS = [("a-images", "b-images"), ("y-images", "z-images"), ("a-images", "z-images")]


@pytest.mark.parametrize("entries", ORDERS + [tuple(reversed(o)) for o in ORDERS],
                         ids=["before", "after", "either side", "before, swapped", "after, swapped",
                              "either side, swapped"])
def test_two_providers_for_one_runtime_are_both_skipped_and_so_is_the_runtime_whichever_is_found_first(
        monkeypatch, caplog, entries):
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, *_two_providers(entries))
    assert [f.name for f in found] == ["gamma"]                                     # the bystander loads
    skipped = {u.plugin: u for u in unusable}
    assert set(skipped) == {X, *entries}
    for entry in entries:                                                            # the two providers collide
        assert skipped[entry].cause == loader.COLLIDES and f"'{X}'" in skipped[entry].claim
    # the plugin that registers the runtime is skipped too, its cause naming both providers
    assert all(_named(entry) in skipped[X].said() for entry in entries)
    # one line for the two providers, naming both and the runtime type; the runtime's plugin has its own
    [collision] = [line for line in lines if _named(X) not in line]
    assert all(_named(entry) in collision for entry in entries) and f"'{X}'" in collision
    [runtime_line] = [line for line in lines if _named(X) in line]
    assert all(_named(entry) in runtime_line for entry in entries)


def test_a_plugin_registering_two_providers_for_one_runtime_by_itself_is_skipped_and_so_is_the_runtime(
        monkeypatch, caplog):
    """Its two records (two namespaces) leave it nobody to collide with:
    it is refused alone, and the runtime's plugin with it, naming it."""
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    records = [PluginMetadata(services={X: [cast(Any, _provider_class(X))]}, namespace=space)
               for space in ("x-images", "x-pictures")]
    both = types.SimpleNamespace(name="x-both", dist=types.SimpleNamespace(name=X_DIST), load=lambda: (lambda: records))
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, _runtime(X, ()), both, _runtime("gamma", ()))
    assert [f.name for f in found] == ["gamma"]
    skipped = {u.plugin: u for u in unusable}
    assert set(skipped) == {X, "x-both"} and all(u.cause == loader.REFUSED for u in unusable)
    assert _named("x-both") in skipped[X].said() and f"'{X}'" in skipped["x-both"].said()
    assert len(lines) == 2                                                          # one line for each


def test_one_provider_class_from_two_plugins_is_no_collision(monkeypatch, caplog):
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    provider = _provider_class(X)
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, _runtime(X, ()),
                                                _providing("x-images", provider, dist=X_DIST),
                                                _providing("x-pictures", provider, dist=X_DIST))
    assert sorted(f.name for f in found) == [X, "x-images", "x-pictures"] and unusable == () and lines == []


def test_a_provider_for_a_runtime_type_nothing_registers_loads_and_is_never_asked(monkeypatch, caplog):
    from cs_image_system.base import registry
    from cs_image_system.base.image_sources import image_provider_class_for
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    lonely_cls = _provider_class("nobodys")
    lonely = _providing("lonely", lonely_cls, dist="cs-image-system-lonely-plugin")
    found, unusable, lines = _discover_runtimes(monkeypatch, caplog, lonely, _runtime("gamma", ()))
    assert sorted(f.name for f in found) == ["gamma", "lonely"] and unusable == () and lines == []
    reg = registry.Registry()
    monkeypatch.setattr(loader, "_discovered_plugins", lambda: found)
    loader.load_plugins(reg, announce=False)
    assert reg.get_model(VCT.IMAGE_PROVIDER, "nobodys") is lonely_cls                # it loads,
    assert all(image_provider_class_for(reg, runtime) is None                      # and no runtime is given it
               for runtime in reg.runtime_builder_classes().values())
    # two of them, of different classes, for that type are still two providers for one runtime type: both skipped
    caplog.clear()
    found, unusable, lines = _discover_runtimes(
        monkeypatch, caplog, lonely, _providing("other", _provider_class("nobodys"), dist="cs-image-system-other-plugin"),
        _runtime("gamma", ()))
    assert [f.name for f in found] == ["gamma"]
    assert sorted(u.plugin for u in unusable) == ["lonely", "other"] and all(u.cause == loader.COLLIDES for u in unusable)
    assert len(lines) == 1 and "'nobodys'" in lines[0]


def test_a_configuration_using_a_runtime_whose_providers_collide_is_refused_in_one_line(monkeypatch, caplog):
    """US3 scenario 3: the runtime's plugin is installed but could not be
    used, and the line says why, naming both providers."""
    from cs_image_system.engine.commands.load_failures import unknown_type_lines
    monkeypatch.setattr(loader, "check_conformance", lambda pname, md: None)     # the runtimes here are stand-ins
    entries = ("x-images", "x-pictures")
    _found, unusable, _lines = _discover_runtimes(monkeypatch, caplog, *_two_providers(entries))
    [line] = unknown_type_lines(_unknown(X), unusable)
    assert _named(X) in line and all(_named(entry) in line for entry in entries)
