# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Every refusal at discovery logs one line of the contract's form.

Spec 001's contracts/commands.md: ``Plugin <name> (<distribution>) is
skipped: refused: <reason>``. The skip names the plugin and its
distribution once; the reason is the cause alone, never a second "Plugin
<name> is refused". Held for each refusal the loader makes: a namespace,
a class that does not conform, a class that names no classification, a
group that does not fit, what it registers cannot be loaded (and, in
test_declared_kinds.py, the declared kinds).
"""
from __future__ import annotations

import logging
import types
from typing import Any, cast

import pytest

from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.engine import loader

NAME = "zed"
DIST = "cs-image-system-zed-plugin"


class _Checker:
    @classmethod
    def csis_name(cls) -> str:
        return "checker"

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER


class _Storage:
    """A storage builder that holds none of its protocol's members."""

    @classmethod
    def csis_name(cls) -> str:
        return "bare"

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.STORAGE_BUILDER


def _point(md: Any) -> Any:
    return types.SimpleNamespace(name=NAME, value=f"{__name__}:{NAME}", dist=types.SimpleNamespace(name=DIST),
                                 load=lambda: (lambda: md))


def _line(monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture, md: Any,
          entry_group: str = "other") -> str:
    point = _point(md)
    monkeypatch.setattr(loader, "entry_points", lambda group: [point] if group.endswith(f".{entry_group}") else [])
    caplog.clear()
    with caplog.at_level(logging.ERROR, logger=loader.__name__):
        found, unusable = loader.discover()
    assert [d.name for d in found] == [] and [u.plugin for u in unusable] == [NAME]
    lines = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert len(lines) == 1, lines
    return lines[0]


def _checker_md(**kw: Any) -> PluginMetadata:
    return PluginMetadata(services={"c": [cast(Any, _Checker)]}, **kw)


@pytest.mark.parametrize("make, group, cause", [
    pytest.param(lambda: _checker_md(namespace="a/b"), "other", "'/'", id="namespace"),
    pytest.param(lambda: PluginMetadata(services={"s": [cast(Any, _Storage)]}, namespace=NAME), "storage",
                 "StorageBuilderProtocol", id="conformance"),
    pytest.param(lambda: PluginMetadata(services={"o": [cast(Any, object)]}, namespace=NAME), "other",
                 "csis_classifier", id="no classification"),
    pytest.param(lambda: _checker_md(namespace=NAME), "runtime", "cs_image_system.plugins.runtime", id="group"),
])
def test_a_refused_plugins_line_names_it_once_then_the_cause(monkeypatch, caplog, make, group, cause):
    line = _line(monkeypatch, caplog, make(), group)
    assert line.startswith(f"Plugin {NAME} ({DIST}) is skipped: refused: "), line
    assert line.count("Plugin ") == 1 and "is refused" not in line and cause in line, line


def test_a_plugin_whose_registrations_cannot_be_loaded_has_the_same_form(monkeypatch, caplog):
    def broken(metadata: list[Any]) -> Any:
        raise RuntimeError("unreadable hook")
    monkeypatch.setattr(loader, "_image_source_blocks", broken)
    line = _line(monkeypatch, caplog, _checker_md(namespace=NAME))
    assert line.startswith(f"Plugin {NAME} ({DIST}) is skipped: refused: "), line
    assert line.count("Plugin ") == 1 and "is refused" not in line, line
    assert "cannot be loaded" in line and "RuntimeError" in line and "unreadable hook" in line, line


def test_a_plugin_that_cannot_be_loaded_beside_the_others_has_the_same_form(monkeypatch, caplog):
    """Spec 004's T046: the refusal made when the candidates' registrations
    are replayed into one registry together (``_loadable_together``) names
    the plugin once too. Here each plugin's registrations load on their own,
    and the second one's cannot load into a registry already holding the
    first's."""
    real = loader._register
    held: list[Any] = []

    def beside(reg: Any, pname: str, derived: str | None, metadata: list[Any]) -> Any:
        if any(reg is r for r in held):
            raise RuntimeError("already held")
        held.append(reg)
        return real(reg, pname, derived, metadata)
    monkeypatch.setattr(loader, "_register", beside)
    first = types.SimpleNamespace(name="alpha", value=f"{__name__}:alpha",
                                  dist=types.SimpleNamespace(name="cs-image-system-alpha-plugin"),
                                  load=lambda: (lambda: _checker_md(namespace="alpha")))
    points = [first, _point(_checker_md(namespace=NAME))]
    monkeypatch.setattr(loader, "entry_points", lambda group: points if group.endswith(".other") else [])
    caplog.clear()
    with caplog.at_level(logging.ERROR, logger=loader.__name__):
        found, unusable = loader.discover()
    assert [d.name for d in found] == ["alpha"] and [u.plugin for u in unusable] == [NAME]
    lines = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert len(lines) == 1, lines
    line = lines[0]
    assert line.startswith(f"Plugin {NAME} ({DIST}) is skipped: refused: "), line
    assert line.count("Plugin ") == 1 and "is refused" not in line, line
    assert "cannot be loaded beside" in line and "RuntimeError" in line and "already held" in line, line
