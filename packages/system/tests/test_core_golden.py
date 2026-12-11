# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Pins what the core emits with no provider installed, the Packer image builder beside it.

The core's own fixture (``fixture/``) declares the test kit's two doubles:
the container double ``here``, with one image with a shell and an ansible
modification, and the cloud double ``aloft``, with its instance root, a
disk, a bucket, one machine and its image; and the local state backend and
POSIX identity. A whole stubbed run over it is compared with the core's own
golden (``golden/``).

A failure here means the core's emission changed. If the change is
intended, run ``just golden-regen core`` and read the rewritten files one by
one. The fixture bakes through Packer, so the test needs the core and the
Packer image builder: it runs in ``just test-core``, which installs
``cs-image-system[packer]`` (the image builder from the index, released
from its own repository) and no provider, and in ``just pytest``, where
the providers this repository holds are, with the image builder that
``just init`` synced from the index.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
GOLDEN = HERE / "golden"
#: the cloud double's stub with its roots, which are the Terraform library's test support
CLOUD_STUB = cloud_double.with_roots(roots_testing.cloud_roots)


@pytest.fixture
def core_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(double.stub, CLOUD_STUB))
    yield run
    run.restore_cwd()


def test_the_core_emission_matches_the_core_golden(core_run):
    summary = core_run.run("all", apply=True)
    assert summary.ok, summary.error
    kit.assert_matches(GOLDEN, kit.emitted(core_run.generated, core_run.meta_state),
                       regenerate_with="just golden-regen core")


def test_the_core_fixture_with_its_runtime_written_qualified_emits_the_core_golden(tmp_path, monkeypatch):
    """Specification 006, stories 1 and 2 with no provider: the runtime
    written ``testing/test-double`` validates, reads the tree's own
    ``test-double`` block, and the run emits the core golden file for file."""
    root = kit.copy_fixture(FIXTURE, tmp_path / "qualified")
    path = root / "cfg" / "runtime-builders.yml"
    doc = yaml.safe_load(path.read_text())
    assert doc["runtime_builders"][0]["type"] == double.DOUBLE
    doc["runtime_builders"][0]["type"] = f"{double.NAMESPACE}/{double.DOUBLE}"
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(double.stub, CLOUD_STUB), config_root=root)
    try:
        assert kit.validation_errors(run.ctx) == []
        entry = run.ctx.os_builders["base-10"].model.get_runtimes()[0]
        assert entry.image_query().name == double.BASE_IMAGE           # the tree's own block, under the bare word
        summary = run.run("all", apply=True)
        assert summary.ok, summary.error
        kit.assert_matches(GOLDEN, kit.emitted(run.generated, run.meta_state),
                           regenerate_with="just golden-regen core")
    finally:
        run.restore_cwd()


#: every builder collection but the runtimes', and the classification its entries' `type` names
BUILDER_KINDS = ("state_backends", "os_builders", "storage_builders", "instance_builders", "image_builders",
                 "group_builders", "user_builders", "mod_builders")


def test_the_core_fixture_with_every_builder_word_qualified_emits_the_core_golden(tmp_path, monkeypatch):
    """Specification 009, stories 1 and 2 with no provider: the core
    fixture with its runtime and every builder entry's own `type` written
    by its plugin's qualified word emits the core golden file for file,
    the OS update comment and `meta-state/identity.yaml` among its files."""
    from cs_image_system.contract.constants import VCT
    from cs_image_system.engine.loader import installed_registry
    double.stub(monkeypatch)                                             # the doubles' roots are words too
    CLOUD_STUB(monkeypatch)
    reg = installed_registry()
    vcts = {"state_backends": VCT.STATE_BACKEND_MODEL, "os_builders": VCT.OS_BUILDER_MODEL,
            "storage_builders": VCT.STORAGE_BUILDER_MODEL, "instance_builders": VCT.INSTANCE_BUILDER_MODEL,
            "image_builders": VCT.IMAGE_BUILDER_MODEL, "group_builders": VCT.GROUP_BUILDER_MODEL,
            "user_builders": VCT.USER_BUILDER_MODEL, "mod_builders": VCT.MOD_BUILDER_MODEL}
    root = kit.copy_fixture(FIXTURE, tmp_path / "qualified")
    written: list[str] = []
    for path in sorted((root / "cfg").glob("*.yml")):
        doc = yaml.safe_load(path.read_text()) or {}
        for key in BUILDER_KINDS:
            for entry in doc.get(key) or []:
                cls = reg.get_model(vcts[key], str(entry.get("type", "")))
                if cls is not None:
                    entry["type"] = f"{reg.namespace_of_class(cls)}/{entry['type']}"
                    written.append(entry["type"])
        for entry in doc.get("runtime_builders") or []:
            assert entry["type"] in (double.DOUBLE, cloud_double.CLOUD), entry
            entry["type"] = f"{double.NAMESPACE}/{entry['type']}"            # both doubles' namespace
            written.append(entry["type"])
        path.write_text(yaml.safe_dump(doc, sort_keys=False))
    assert len(written) >= 6, written                                    # state, OS, image, groups, mods, runtime
    roots = {f"{roots_testing.NAMESPACE}/{word}"
             for word in (roots_testing.ROOTS, roots_testing.DISK, roots_testing.BUCKET)}
    assert roots <= set(written), written                                # the cloud double's roots among them
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(), config_root=root)   # the doubles are in place
    try:
        summary = run.run("all", apply=True)
        assert summary.ok, summary.error
        kit.assert_matches(GOLDEN, kit.emitted(run.generated, run.meta_state),
                           regenerate_with="just golden-regen core")
    finally:
        run.restore_cwd()


def test_the_core_fixture_declares_the_two_doubles_and_no_other_runtime(core_run):
    runtimes = core_run.ctx.runtime_builders
    assert {name: type(rb) for name, rb in runtimes.items()} == {
        "here": double.DoubleRuntimeBuilder, "aloft": cloud_double.CloudDouble}


def test_the_double_is_gone_when_the_test_that_asked_for_it_ends():
    """Nothing of the double outlives the patch: a registry loaded outside
    a run that asked for it does not know its type word."""
    from cs_image_system.contract.constants import VCT
    from cs_image_system.engine.loader import installed_registry
    words = {key.name for key in installed_registry().registration_keys()
             if key.classification == VCT.RUNTIME_BUILDER_MODEL}
    assert double.DOUBLE not in words and cloud_double.CLOUD not in words
