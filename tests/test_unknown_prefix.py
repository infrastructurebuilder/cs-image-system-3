# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A qualified ``type:`` word whose prefix no installed plugin has is
refused naming the qualified forms the installed plugins offer for its
bare word (specification 016, FR-005, research R2).

The rule is general and keeps no list of former namespaces: a renamed
plugin's old prefix (``tf-ebs-instance/tofu``, ``tf-s3-state/s3``) and a
mistyped one (``aws-stat/s3``) are refused alike, as one configuration
error carrying the word as written, the prefix no installed plugin has,
and the installed qualified form (``aws-tofu-ebs-instance/tofu``,
``aws-state/s3``) with the bare word when one class answers to it. The
new prefixes resolve. A qualified word whose bare word nothing registers
keeps today's unknown-type refusal. The tests assert what is refused and
the names the line carries, never its sentence (Constitution IX).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, cast

import pytest
from harness import copy_config, load_context, stub_environment
from typer.testing import CliRunner

from cs_image_system.base.registry import Registry, UnknownTypeError
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.engine import loader, orchestrator
from cs_image_system.engine.commands.load_failures import classify_load_failure, unknown_type_lines

runner = CliRunner()

INSTANCE = ("instance-builders.yml", "    type: tofu\n", "tofu")
STATE = ("state-backends.yml", "    type: s3\n", "s3")

#: (where, the word written, the installed qualified form the refusal names)
REFUSED = [
    pytest.param(INSTANCE, "tf-ebs-instance/tofu", "aws-tofu-ebs-instance/tofu", id="old-instance-prefix"),
    pytest.param(STATE, "tf-s3-state/s3", "aws-state/s3", id="old-state-prefix"),
    pytest.param(STATE, "aws-stat/s3", "aws-state/s3", id="mistyped-prefix"),
]


def _write(root: Path, where: tuple[str, str, str], word: str) -> None:
    path = root / "cfg" / where[0]
    text = path.read_text()
    assert where[1] in text, f"the fixture no longer declares {where[1].strip()!r} in {where[0]}"
    path.write_text(text.replace(where[1], f"    type: {word}\n", 1))


def _refusal(root: Path) -> UnknownTypeError:
    """The unknown-type refusal the load of ``root`` raises, wherever in
    its cause chain."""
    try:
        load_context(root)
    except Exception as e:  # noqa: BLE001 - the chain is read below
        seen: BaseException | None = e
        while seen is not None:
            if isinstance(seen, UnknownTypeError):
                return seen
            seen = seen.__cause__ or seen.__context__
        raise
    pytest.fail("the load was not refused")


@pytest.mark.parametrize("where, written, qualified", REFUSED)
def test_a_prefix_no_installed_plugin_has_is_refused_naming_the_installed_form(
        where: tuple[str, str, str], written: str, qualified: str, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    _write(root, where, written)
    refused = _refusal(root)
    bare = where[2]
    assert refused.word == written
    assert getattr(refused, "namespace", None) == written.split("/")[0]
    forms = list(getattr(refused, "forms", ()))
    assert qualified in forms and bare in forms, forms
    line = str(refused)
    assert written in line and qualified in line
    # validate reports it as ONE configuration error
    failure = classify_load_failure(refused)
    assert failure is not None and failure.kind == "configuration" and failure.code == 1
    assert len(failure.lines) == 2 and written in failure.lines[0] and qualified in failure.lines[0]


@pytest.mark.parametrize("where, written, qualified", REFUSED)
def test_validate_refuses_the_word_in_one_line_and_exits_1(where: tuple[str, str, str], written: str,
                                                           qualified: str, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    _write(root, where, written)
    from cs_image_system.system.cli import app
    result = runner.invoke(app, ["--root-dir", str(root), "validate"], catch_exceptions=False, input="")
    assert result.exit_code == 1, result.output
    # the configuration errors are the ` - ` entries (the loader's own log of the failure is above them)
    [line] = [ln for ln in result.output.splitlines() if ln.startswith(" - ")]
    assert written in line and qualified in line
    assert "Traceback" not in result.output


@pytest.mark.parametrize("where, written", [(INSTANCE, "aws-tofu-ebs-instance/tofu"), (STATE, "aws-state/s3")])
def test_the_new_prefixes_resolve(where: tuple[str, str, str], written: str, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    _write(root, where, written)
    assert load_context(root) is not None


@pytest.mark.parametrize("written", ["aws-state/nothing", "tf-s3-state/nothing"])
def test_a_qualified_word_whose_bare_word_nothing_registers_keeps_the_unknown_type_refusal(
        written: str, tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    _write(root, STATE, written)
    refused = _refusal(root)
    assert refused.word == written
    assert getattr(refused, "forms", None) is None, "no installed form to name: today's refusal"
    assert "s3" in refused.registered


def test_an_unusable_plugin_registering_the_bare_word_does_not_hide_the_installed_form():
    """An old package left installed and refused (an environment upgraded
    in place) registers the bare word: the refusal still names the
    installed qualified form, and the unusable plugin after it."""
    refused = orchestrator.unknown_type(loader.installed_registry(), VCT.STATE_BACKEND_MODEL, "aws-stat/s3")
    old = loader.Unusable("tf_s3_state", "cs-image-system-tf-s3-state-plugin", "state", loader.REFUSED,
                          "it lacks a member", (f"{VCT.STATE_BACKEND_MODEL.value}:s3",))
    first, *after = unknown_type_lines(refused, (old,))
    assert "aws-stat/s3" in first and "aws-state/s3" in first
    assert len(after) == 1 and old.distribution in after[0]


class _One:
    @classmethod
    def csis_name(cls) -> str:
        return "tool"

    @classmethod
    def csis_classifier(cls) -> VCT:
        return VCT.VERSION_CHECKER


class _Two(_One):
    pass


@pytest.mark.parametrize("classes, bare_named", [((_One, _One), True), ((_One, _Two), False)], ids=["one-class", "two-classes"])
def test_the_bare_word_is_named_only_when_one_class_answers_to_it(classes: tuple[type, type], bare_named: bool):
    reg = Registry()
    for namespace, cls in zip(("one", "two"), classes, strict=True):
        reg.register_plugin_metadata(PluginMetadata(services={"tool": [cast(Any, cls)]}), namespace=namespace)
    refused = orchestrator.unknown_type(reg, VCT.VERSION_CHECKER, "absent/tool")
    assert isinstance(refused, orchestrator.UnknownPrefixError)
    assert {"one/tool", "two/tool"} <= set(refused.forms)
    assert ("tool" in refused.forms) is bare_named, refused.forms
