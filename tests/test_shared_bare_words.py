# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Two installed plugins that register the same bare words with
different classes are warned of by ``preflight`` (specification 016,
FR-010, FR-011, research R3).

An environment upgraded in place can hold a renamed plugin beside its old
name: both register the same bare words, so using one bare is refused as
ambiguous, naming both qualified forms (today's refusal), and the
preflight says so before any run, one line per classification naming both
namespaces with their distributions and the shared words; its exit does
not change. One class several plugins register (the ``tofu`` checker) is
not ambiguous and is not warned of; the workspace's own plugins print no
such line. Two stand-in plugins, found by discovery from entry points of
the test's own, play the old and the new package. The tests assert the
names a line carries, never its sentence (Constitution IX).
"""
from __future__ import annotations

import types
from typing import Any, cast

import pytest
from harness import FIXTURE_CONFIG, copy_config, load_context, stub_environment
from pydantic.dataclasses import dataclass  # validation at construction
from typer.testing import CliRunner

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.base.registry import AmbiguousTypeError, Registry
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.engine import loader
from cs_image_system.engine.commands import preflight
from cs_image_system.local_state_plugin.local_state_builder import LocalStateBuilder
from cs_image_system.local_state_plugin.local_state_models import LocalStateBuilderModel

runner = CliRunner()

WORDS = ("stand-in-a", "stand-in-b")
OLD, NEW = "stand-in-old", "stand-in-new"
DISTRIBUTIONS = {OLD: f"cs-image-system-{OLD}-plugin", NEW: f"cs-image-system-{NEW}-plugin"}


# ------------------------------------------------------------------ the two stand-in plugins
def _state_classes(word: str) -> tuple[type, type]:
    """A state backend's model and builder of their own that register ``word``."""

    @dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
    class Model(LocalStateBuilderModel):
        @classmethod
        def csis_name(cls) -> str:
            return word

    class Builder(LocalStateBuilder):
        @classmethod
        def csis_name(cls) -> str:
            return word

    return Model, Builder


def _stand_in() -> type:
    """A plugin's metadata registering every word of :data:`WORDS` with
    classes no other plugin has."""
    pairs = [_state_classes(word) for word in WORDS]

    class Metadata(AbstractPluginMetadata):
        def __init__(self) -> None:
            super().__init__("1", "3.13", {word: [m, b] for word, (m, b) in zip(WORDS, pairs, strict=True)},
                             dict(pairs))

    return Metadata


STAND_INS = {OLD: _stand_in(), NEW: _stand_in()}


def _entry(namespace: str) -> Any:
    md = STAND_INS[namespace]
    return types.SimpleNamespace(name=namespace.replace("-", "_"), dist=types.SimpleNamespace(name=DISTRIBUTIONS[namespace]),
                                 load=lambda: (lambda: md()))


@pytest.fixture
def both_installed(monkeypatch) -> None:
    """The installed plugins and the two stand-ins, as discovery reads them
    from the entry points, for the length of the test."""
    loader.discover_plugins()                      # the installed plugins read first, as shipped
    real = loader.entry_points

    def with_stand_ins(group: str) -> list[Any]:
        found = list(real(group=group))
        return found + [_entry(OLD), _entry(NEW)] if group == "cs_image_system.plugins.state" else found

    monkeypatch.setattr(loader, "entry_points", with_stand_ins)
    usable, unusable = loader.discover()
    assert {p.derived_namespace for p in usable} >= {OLD, NEW}, unusable
    monkeypatch.setattr(loader, "_discovery", lambda: (usable, unusable))


# ------------------------------------------------------------------ the refusal stands
def test_a_shared_bare_word_is_refused_naming_both_qualified_forms(both_installed, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    path = root / "cfg" / "state-backends-3.yml"
    path.write_text(path.read_text().replace("    type: local\n", f"    type: {WORDS[0]}\n", 1))
    with pytest.raises(Exception) as refused:
        load_context(root)
    chain: list[BaseException] = []
    seen: BaseException | None = refused.value
    while seen is not None and seen not in chain:
        chain.append(seen)
        seen = seen.__cause__ or seen.__context__
    [ambiguous] = [e for e in chain if isinstance(e, AmbiguousTypeError)]
    assert {k.qualified for k in ambiguous.keys} == {f"{OLD}/{WORDS[0]}", f"{NEW}/{WORDS[0]}"}
    assert f"{OLD}/{WORDS[0]}" in str(ambiguous) and f"{NEW}/{WORDS[0]}" in str(ambiguous)


# ------------------------------------------------------------------ the preflight's warning
def test_the_installed_registry_names_the_shared_words_with_both_distributions(both_installed):
    shared = preflight.shared_bare_words(loader.installed_registry())
    assert shared, "no shared bare words found"
    assert {s.classification for s in shared} >= {VCT.STATE_BACKEND_MODEL}
    for s in shared:
        assert set(s.words) == set(WORDS)
        assert dict(s.namespaces) == DISTRIBUTIONS
        line = s.line()
        assert all(part in line for part in (OLD, NEW, *DISTRIBUTIONS.values(), *WORDS, s.classification.value)), line


def _preflight(monkeypatch, tmp_path) -> Any:
    """``preflight`` on the fixture with every session present (stubbed)."""
    from cs_image_system.docker_runtime import docker_runtime_builders as drb
    from cs_image_system.system.cli import app
    stub_environment(monkeypatch)
    monkeypatch.setattr(drb, "probe_daemon", lambda binary, env, timeout=20: (True, "answers: engine 29.0 (api 1.51)"))
    adc = tmp_path / "adc.json"
    adc.write_text('{"type": "authorized_user"}')
    monkeypatch.delenv("AWS_PROFILE", raising=False)
    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "AKIA-test")
    monkeypatch.setenv("GOOGLE_APPLICATION_CREDENTIALS", str(adc))
    return runner.invoke(app, ["--root-dir", str(FIXTURE_CONFIG), "preflight"])


def test_the_preflight_prints_the_warning_and_its_exit_does_not_change(both_installed, monkeypatch, tmp_path):
    with_them = _preflight(monkeypatch, tmp_path)
    warned = [ln for ln in with_them.output.splitlines() if OLD in ln and NEW in ln]
    assert warned, with_them.output
    assert all(d in ln for ln in warned for d in DISTRIBUTIONS.values()), warned
    assert any(VCT.STATE_BACKEND_MODEL.value in ln for ln in warned), warned
    monkeypatch.undo()                              # the workspace alone, the same environment
    alone = _preflight(monkeypatch, tmp_path)
    assert with_them.exit_code == alone.exit_code, (with_them.output, alone.output)
    assert not [ln for ln in alone.output.splitlines() if OLD in ln or NEW in ln]


# ------------------------------------------------------------------ what is not warned of
def test_the_workspace_alone_prints_no_line():
    reg = loader.installed_registry()
    assert preflight.shared_bare_words(reg) == []
    # the tofu checker is one class several plugins register: present, and not ambiguous. The docker roots
    # carry it; a stand-in roots plugin beside the workspace carries the same class (spec 007: the AWS roots
    # that were the second leave with the AWS family)
    from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker
    md = PluginMetadata(services={"tofu": [cast(Any, TofuVersionChecker)]})
    reg.register_plugin_metadata(md, namespace="stand-in-roots")
    reg.register_service(cast(Any, TofuVersionChecker), namespace="stand-in-roots")
    tofu = [k for k in reg.registration_keys(VCT.VERSION_CHECKER) if k.name == "tofu"]
    assert len({k.namespace for k in tofu}) >= 2, tofu
    assert preflight.shared_bare_words(reg) == []


# AWS-only (specification 007): the AWS instance root's plugin and docker's both register the tofu checker;
# T040 carries it.
def test_the_aws_and_docker_roots_share_the_tofu_checker_with_no_line():
    reg = loader.installed_registry()
    tofu = [k for k in reg.registration_keys(VCT.VERSION_CHECKER) if k.name == "tofu"]
    assert {"aws-tofu-ebs-instance", "tf-docker"} <= {k.namespace for k in tofu}, tofu
    assert preflight.shared_bare_words(reg) == []


class _CheckerOne:
    @classmethod
    def csis_name(cls) -> str:
        return "tool"

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER


class _CheckerTwo(_CheckerOne):
    pass


def _load(reg: Registry, cls: type, namespace: str) -> None:
    """What the loader does for one plugin's metadata."""
    md = PluginMetadata(services={"tool": [cast(Any, cls)]})
    reg.register_plugin_metadata(md, namespace=namespace)
    reg.register_service(cast(Any, cls), namespace=namespace)


def test_one_class_under_two_namespaces_is_not_warned_of():
    reg = Registry()
    _load(reg, _CheckerOne, "one")
    _load(reg, _CheckerOne, "two")
    assert preflight.shared_bare_words(reg, {"one": "dist-one", "two": "dist-two"}) == []


def test_two_classes_under_two_namespaces_are_one_line_naming_both():
    reg = Registry()
    _load(reg, _CheckerOne, "one")
    _load(reg, _CheckerTwo, "two")
    [shared] = preflight.shared_bare_words(reg, {"one": "dist-one", "two": "dist-two"})
    assert shared.classification is VCT.VERSION_CHECKER and set(shared.words) == {"tool"}
    assert dict(shared.namespaces) == {"one": "dist-one", "two": "dist-two"}
    assert all(part in shared.line() for part in ("one", "dist-one", "two", "dist-two", "tool", "version_checker"))
