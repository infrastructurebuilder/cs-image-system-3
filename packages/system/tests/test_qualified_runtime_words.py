# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Two plugins that register one bare runtime word, through a whole load
(specification 006, story 3).

Two test-only runtime plugins, built on the test kit's double, each
register the bare word ``rt`` from a namespace of their own (``one`` and
``two``) and each ship an image-source block for it. A tree that declares
one runtime of each, written ``one/rt`` and ``two/rt``, loads, and each
OS builder entry's vendor-image query comes from its own plugin's block,
never the other's. The same plugins under a tree that writes the bare
``rt`` are refused as ambiguous, the refusal naming both qualified forms.
No provider is needed: the core's own fixture is the tree.
"""
from __future__ import annotations

from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml
from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.engine import loader
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

FIXTURE = Path(__file__).resolve().parent / "fixture"
WORD = "rt"


def _block(namespace: str) -> list[Mapping[str, Any]]:
    """The plugin's part of the catalog: one block, under the bare word, naming its namespace."""
    return [{"family": "alma-linux", "is": "rhel",
             "sources": {WORD: {"publisher": [namespace], "name": f"{namespace}-base"}}}]


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class OneModel(double.DoubleRuntimeModel):
    type = WORD

    @classmethod
    def csis_name(cls) -> str:
        return WORD


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class TwoModel(double.DoubleRuntimeModel):
    type = WORD

    @classmethod
    def csis_name(cls) -> str:
        return WORD


class OneBuilder(double.DoubleRuntimeBuilder):
    @classmethod
    def csis_name(cls) -> str:
        return WORD

    @classmethod
    def image_source_entries(cls) -> list[Mapping[str, Any]]:
        return _block("one")


class TwoBuilder(double.DoubleRuntimeBuilder):
    @classmethod
    def csis_name(cls) -> str:
        return WORD

    @classmethod
    def image_source_entries(cls) -> list[Mapping[str, Any]]:
        return _block("two")


class WordImages(double.DoubleImageProvider):
    """The double's image work, for the word: a provider is found by its
    runtime's bare word, so both plugins register this one class beside
    their runtimes (one provider, not two)."""

    @classmethod
    def csis_name(cls) -> str:
        return WORD


class OneMetadata(AbstractPluginMetadata):
    def __init__(self) -> None:
        super().__init__("1", "3.13", {WORD: [OneModel, OneBuilder, WordImages]}, {OneModel: OneBuilder},
                         _namespace="one")


class TwoMetadata(AbstractPluginMetadata):
    def __init__(self) -> None:
        super().__init__("1", "3.13", {WORD: [TwoModel, TwoBuilder, WordImages]}, {TwoModel: TwoBuilder},
                         _namespace="two")


def _stub(monkeypatch: Any) -> None:
    """Add the two plugins to the ones every registry is loaded with, for
    the test's length, beside the cloud double the core fixture also declares."""
    cloud_double.stub(monkeypatch, roots=roots_testing.cloud_roots)
    discovered = loader._discovered_plugins

    def with_both() -> tuple[loader.DiscoveredPlugin, ...]:
        return (*discovered(), loader.DiscoveredPlugin("runtime", "one-rt", None, OneMetadata),
                loader.DiscoveredPlugin("runtime", "two-rt", None, TwoMetadata))

    monkeypatch.setattr(loader, "_discovered_plugins", with_both)


def _tree(tmp_path: Path, words: tuple[str, str]) -> Path:
    """The core fixture with two runtimes (``here`` and ``there``) of the
    two words, an image builder and an OS builder entry on each, and no
    image source of the tree's own: the plugins' blocks are the only ones."""
    root = kit.copy_fixture(FIXTURE, tmp_path)
    cfg = root / "cfg"

    def edit(name: str, change) -> None:
        p = cfg / name
        doc = yaml.safe_load(p.read_text())
        change(doc)
        p.write_text(yaml.safe_dump(doc, sort_keys=False))

    def runtimes(doc: dict) -> None:
        here = doc["runtime_builders"][0]
        here["type"] = words[0]
        doc["runtime_builders"].append({**here, "name": "there", "type": words[1], "is_default": False})

    def image_builders(doc: dict) -> None:
        pckr = doc["image_builders"][0]
        doc["image_builders"].append({**pckr, "name": "pckr-there", "runtime": "there", "is_default": False})

    def os_builders(doc: dict) -> None:
        doc["os_builders"][0]["runtimes"].append({"name": "there-10", "image_builder": "pckr-there",
                                                  "ssh_username": "root"})

    edit("runtime-builders.yml", runtimes)
    edit("image-builders.yml", image_builders)
    edit("os-builders.yml", os_builders)
    (cfg / "image-sources.yml").unlink()
    return root


def _queries(ctx) -> dict[str, tuple[str | None, tuple[str, ...]]]:
    """Each runtime entry of the OS builder by its runtime's name: the name and publishers its query asks for."""
    out: dict[str, tuple[str | None, tuple[str, ...]]] = {}
    for entry in ctx.os_builders["base-10"].model.get_runtimes():
        query = entry.image_query()
        out[str(entry._runtime_model().get_name())] = (query.name, tuple(query.publisher or ()))
    return out


def test_two_runtimes_of_one_bare_word_each_read_their_own_plugins_block(tmp_path, monkeypatch):
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(_stub,),
                  config_root=_tree(tmp_path / "tree", ("one/rt", "two/rt")))
    try:
        assert kit.validation_errors(run.ctx) == []
        assert _queries(run.ctx) == {"here": ("one-base", ("one",)), "there": ("two-base", ("two",))}
    finally:
        run.restore_cwd()


def test_each_qualified_word_reads_its_own_block_whichever_is_declared_first(tmp_path, monkeypatch):
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(_stub,),
                  config_root=_tree(tmp_path / "tree", ("two/rt", "one/rt")))
    try:
        assert _queries(run.ctx) == {"here": ("two-base", ("two",)), "there": ("one-base", ("one",))}
    finally:
        run.restore_cwd()


def test_the_bare_word_two_plugins_share_is_refused_naming_both_qualified_forms(tmp_path, monkeypatch):
    monkeypatch.chdir(Path.cwd())                                     # put back even when the load refuses
    try:
        run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(_stub,),
                      config_root=_tree(tmp_path / "tree", ("rt", "one/rt")))
    except Exception as refused:                                      # the load refuses the word
        said = str(refused)
    else:                                                             # or validation names it
        said = "\n".join(kit.validation_errors(run.ctx))
        run.restore_cwd()
    assert "one/rt" in said and "two/rt" in said, said
