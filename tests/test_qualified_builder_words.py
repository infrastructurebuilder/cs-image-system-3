# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A builder written by its qualified class word works as its bare word
does (specification 009).

* Every builder kind but the runtimes (which keep their written word,
  specification 006) is read at the load as the word the registry lists its
  class by: the bare word while one class answers to it, so a tree that
  writes ``aws-state/s3`` loads, emits and records what a tree writing
  ``s3`` does; a tree mixing the forms loads as the bare tree.
* Two plugins that register one bare state-backend word (the local state
  plugin and a test-only twin of it) are each reached by their qualified
  word, with their own builder, in either discovery order; each root's
  backend label is the word OpenTofu reads (``local``); the bare word is
  refused naming both.
* A root made of an emitted backend block and backend file initialises
  under OpenTofu (a full ``tofu init``, offline).
* No image fingerprint moves with the form written.
"""
from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml
from harness import copy_config, drive_lifecycles, load_context, stub_environment, tool, tree
from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.engine import loader
from cs_image_system.local_state_plugin.local_state_builder import LocalStateBuilder
from cs_image_system.local_state_plugin.local_state_models import LocalStateBuilderModel

#: every builder collection but the runtimes', and the classification its entries' `type` names
KINDS: dict[str, VCT] = {
    "state_backends": VCT.STATE_BACKEND_MODEL, "os_builders": VCT.OS_BUILDER_MODEL,
    "storage_builders": VCT.STORAGE_BUILDER_MODEL, "instance_builders": VCT.INSTANCE_BUILDER_MODEL,
    "image_builders": VCT.IMAGE_BUILDER_MODEL, "group_builders": VCT.GROUP_BUILDER_MODEL,
    "user_builders": VCT.USER_BUILDER_MODEL, "mod_builders": VCT.MOD_BUILDER_MODEL,
}
#: run-local files, never compared
IGNORED = {"run-summary.json", "runs.yaml", "runtime-facts.yaml"}
#: the shared fixture's local state backend, which the docker family's roots are bound to
LOCAL_DEV = "local-dev"
#: its second local backend, which nothing binds; qualified too where the twin
#: registers `local`, since its bare word would then be ambiguous
LOCAL_2 = "local-2"
TWIN = "twin"


# ------------------------------------------------------------------ the twin of the local state plugin
@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class TwinStateModel(LocalStateBuilderModel):
    """A different model class that registers the local state plugin's bare word."""


class TwinStateBuilder(LocalStateBuilder):
    """A different builder class for it."""


class TwinMetadata(AbstractPluginMetadata):
    def __init__(self) -> None:
        super().__init__("1", "3.13", {"local": [TwinStateModel, TwinStateBuilder]},
                         {TwinStateModel: TwinStateBuilder}, _namespace=TWIN)


def _with_the_twin(monkeypatch: Any, first: bool) -> None:
    """Add the twin to the plugins every registry is loaded with, before or
    after the installed ones, for the length of the test."""
    discovered = loader._discovered_plugins
    twin = loader.DiscoveredPlugin("state", "twin-local", None, TwinMetadata)

    def with_it() -> tuple[loader.DiscoveredPlugin, ...]:
        return (twin, *discovered()) if first else (*discovered(), twin)

    monkeypatch.setattr(loader, "_discovered_plugins", with_it)


# ------------------------------------------------------------------ helpers
def _qualify(root: Path, reg: Any, kinds: tuple[str, ...], only: str | None = None,
             words: dict[str, str] | None = None) -> list[str]:
    """Write each builder entry's own `type` under ``kinds`` by its class's
    qualified word (or the word ``words`` gives an entry by name; ``only``
    names one entry). Returns the words written."""
    written: list[str] = []
    for path in sorted((root / "cfg").glob("*.y*ml")):
        doc = yaml.safe_load(path.read_text()) or {}
        changed = False
        for key in kinds:
            for entry in doc.get(key) or []:
                if only is not None and entry.get("name") != only:
                    continue
                word = entry.get("type")
                if not isinstance(word, str) or "/" in word:
                    continue
                if words and entry.get("name") in words:
                    new = words[entry["name"]]
                else:
                    cls = reg.get_model(KINDS[key], word)
                    if cls is None:
                        continue
                    new = f"{reg.namespace_of_class(cls)}/{word}"
                entry["type"] = new
                written.append(new)
                changed = True
        if changed:
            path.write_text(yaml.safe_dump(doc, sort_keys=False))
    return written


def _names(tmp_path: Path) -> Any:
    return load_context(copy_config(tmp_path / "names")).reg


def _emission(root: Path) -> dict[str, str]:
    ctx = load_context(root)
    summary = drive_lifecycles(ctx, "all", apply=True)
    assert summary.ok, (summary.error, summary.validation_errors)
    out = {f"generated/{k}": v for k, v in tree(root / "generated").items()}
    out.update({f"meta-state/{k}": v for k, v in tree(root / "meta-state").items()})
    return {k: v for k, v in out.items() if Path(k).name not in IGNORED}


# ------------------------------------------------------------------ the rule at the load
@pytest.mark.parametrize("kind", sorted(KINDS))
def test_a_builder_written_qualified_records_the_word_its_class_is_listed_by(kind, tmp_path, monkeypatch):
    """Research R6 and R7: with one class per bare word the model's type is
    the bare word, whichever form the tree wrote."""
    stub_environment(monkeypatch)
    reg = _names(tmp_path)
    root = copy_config(tmp_path / "qualified")
    written = _qualify(root, reg, (kind,))
    assert written, f"the shared fixture declares no {kind}: KINDS names a kind the fixture no longer holds"
    types = _types(load_context(root), kind)
    assert types and not any("/" in t for t in types), types


def _types(ctx: Any, kind: str) -> list[str]:
    """The `type` of every builder of one collection, as the run holds it."""
    return sorted(str(b.model.get_type()) for b in getattr(ctx, kind).values())


def test_a_tree_that_mixes_forms_loads_as_the_bare_tree(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    reg = _names(tmp_path)
    bare = load_context(copy_config(tmp_path / "bare"))
    root = copy_config(tmp_path / "mixed")
    _qualify(root, reg, ("state_backends", "os_builders"))                 # some kinds qualified, the rest bare
    mixed = load_context(root)
    for kind in KINDS:
        assert _types(mixed, kind) == _types(bare, kind), kind


# ------------------------------------------------------------------ story 1: the state backend
def test_a_qualified_state_backend_emits_every_root_and_record_as_the_bare_word(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    reg = _names(tmp_path)
    bare = _emission(copy_config(tmp_path / "bare"))
    root = copy_config(tmp_path / "qualified")
    assert _qualify(root, reg, ("state_backends",))
    qualified = _emission(root)
    assert sorted(qualified) == sorted(bare)
    moved = [k for k in sorted(bare) if qualified[k] != bare[k]]
    assert moved == [], moved


def test_a_root_of_a_qualified_local_backend_initialises_under_opentofu(tmp_path, monkeypatch):
    """SC-002: a full `tofu init` (never `-backend=false`, which cannot see a
    wrong backend type) of a root made of the emitted backend block and the
    emitted backend file, offline: a local backend and no provider."""
    tool("tofu")
    stub_environment(monkeypatch)
    reg = _names(tmp_path)
    root = copy_config(tmp_path / "qualified")
    assert _qualify(root, reg, ("state_backends",), only=LOCAL_DEV)
    emitted = _emission(root)
    backend_file = next(k for k, v in sorted(emitted.items())
                        if k.endswith(".tfbackend.hcl") and f"'{LOCAL_DEV}'" in v)
    tf = emitted[backend_file.removesuffix(".tfbackend.hcl") + ".tf"]
    label = next(line.split('"')[1] for line in tf.splitlines() if line.strip().startswith("backend "))
    work = tmp_path / "root"
    work.mkdir()
    (work / "main.tf").write_text(f'terraform {{\n  backend "{label}" {{\n  }}\n}}\n')
    settings = [line for line in emitted[backend_file].splitlines() if not line.startswith("#")]
    (work / "root.tfbackend.hcl").write_text(
        "\n".join(f'path = "{tmp_path / "state" / "root.tfstate"}"' if line.startswith("path") else line
                  for line in settings) + "\n")
    done = subprocess.run(["tofu", "init", "-input=false", "-backend-config=root.tfbackend.hcl"], cwd=work,
                          capture_output=True, text=True, timeout=120,
                          env={"PATH": __import__("os").environ["PATH"], "HOME": str(tmp_path),
                               "TF_IN_AUTOMATION": "1"})
    assert done.returncode == 0, done.stdout + done.stderr


# ------------------------------------------------------------------ story 2: every other kind, and fingerprints
def test_an_images_fingerprint_does_not_move_with_the_form_its_builders_are_written_in(tmp_path, monkeypatch):
    """Scenario 4, FR-005, SC-003: the lineage records of a whole run are the
    bare tree's whichever form every builder word is written in."""
    stub_environment(monkeypatch)
    reg = _names(tmp_path)
    bare = _emission(copy_config(tmp_path / "bare"))
    root = copy_config(tmp_path / "qualified")
    assert _qualify(root, reg, tuple(KINDS))
    qualified = _emission(root)
    fingerprints = sorted(k for k in bare if "fingerprint" in bare[k])
    assert fingerprints
    assert [k for k in fingerprints if qualified.get(k) != bare[k]] == []


# ------------------------------------------------------------------ story 3: two plugins, one bare word
@pytest.mark.parametrize("twin_first", [False, True], ids=["twin-after", "twin-before"])
@pytest.mark.parametrize("word", ["local-state/local", f"{TWIN}/local"])
def test_two_plugins_of_one_bare_state_word_each_use_their_own_builder_and_emit_the_tool_word(
        word, twin_first, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    bare = _emission(copy_config(tmp_path / "bare"))
    _with_the_twin(monkeypatch, twin_first)
    root = copy_config(tmp_path / "qualified")
    assert _qualify(root, None, ("state_backends",), only=LOCAL_DEV, words={LOCAL_DEV: word})
    assert _qualify(root, None, ("state_backends",), only=LOCAL_2, words={LOCAL_2: "local-state/local"})
    backend = load_context(root).state_backends[LOCAL_DEV]
    assert type(backend) is (TwinStateBuilder if word.startswith(TWIN) else LocalStateBuilder), type(backend)
    emitted = _emission(root)
    assert sorted(emitted) == sorted(bare)
    # what OpenTofu reads (every root's .tf, its backend label among it) is each plugin's own
    # output, exactly the bare tree's; the records and the backend file's comment name the
    # registered word, which is the qualified word here, and nothing else differs
    for k in sorted(bare):
        if k.endswith(".tf"):
            assert emitted[k] == bare[k], k
        else:
            assert emitted[k].replace(word, "local") == bare[k], k
    assert any(word in emitted[k] for k in emitted if k.endswith("state-locations.yaml"))


@pytest.mark.parametrize("twin_first", [False, True], ids=["twin-after", "twin-before"])
def test_the_bare_word_two_plugins_share_is_refused_naming_both(twin_first, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    _with_the_twin(monkeypatch, twin_first)
    root = copy_config(tmp_path / "bare")
    try:
        ctx = load_context(root)
    except Exception as refused:                                       # the load refuses the word
        said = str(refused)
    else:                                                              # or validation names it
        from cs_image_system.engine.commands.validate import collect_validation_errors
        said = "\n".join(str(e) for e in collect_validation_errors(ctx))
    assert "local-state/local" in said and f"{TWIN}/local" in said, said
