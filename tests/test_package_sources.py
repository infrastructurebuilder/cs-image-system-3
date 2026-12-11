# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A retired Debian version's package sources reach every target before
any package command (specification 014): the modification tests'
stand-in runs them right after the sudo shim, before the preparation for
ansible; a bake runs them first.

The Debian chain is the docker family's (specification 007): each copy
declares a Debian 12 docker base (``deb-12-container``, on
``pckr-docker``), whose own sources are right, and a docker instance image
on it carrying an ansible modification (``imgfile-deb-science``); each
test that needs a retired version moves the loaded model to 11, so the
frozen fixture (and the golden) stay as they are.
"""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import pytest
from harness import FixtureRun, copy_config, declare_docker_base, declare_docker_image

from cs_image_system.default_os_plugin import debian_type
from cs_image_system.default_os_plugin.debian_type import DebianOsBuilderModel

DEBIAN_BUILDER = "deb-12-container"         # a Debian 12 docker base, declared in each copy
DEBIAN_INSTANCE = "imgfile-deb-science"     # its chain root is deb-12-container
#: the ansible modification the Debian instance image carries (the fixture's data-science one)
ANSIBLE_MOD = {"name": "data-science-setup", "playbooks": ["setup_data_science.yml"],
               "config": {"python_version": "3.10", "r_version": "4.2.1"}}


def debian_copy(tmp_path: Path) -> Path:
    """A fixture copy with the Debian docker base and the Debian instance image on it."""
    root = copy_config(tmp_path)
    declare_docker_base(root, DEBIAN_BUILDER, family="debian", family_version=12, os_type="debian")
    declare_docker_image(root, DEBIAN_INSTANCE, source_image=DEBIAN_BUILDER, modifications=[dict(ANSIBLE_MOD)])
    return root


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch, config_root=debian_copy(tmp_path))
    yield run
    run.restore_cwd()


def _debian_at(run: FixtureRun, version: str) -> Any:
    model = run.ctx.os_builders[DEBIAN_BUILDER].model
    model.family_version = version
    return model


# ------------------------------------------------- the modification tests

class RecordingTarget:
    """A stand-in target that records every line it is asked to run and
    answers each with success, except a line it is told to fail."""
    ansible_connection = "fake"

    def __init__(self, fail_on: str | None = None):
        self.name = "recording"
        self.commands: list[str] = []
        self.fail_on = fail_on

    def exec(self, command: str) -> tuple[int, str]:
        self.commands.append(command)
        return (1, "refused") if command == self.fail_on else (0, "")

    def copy_in(self, source: Path, dest: str) -> None:
        pass

    def diff(self) -> list[str]:
        return []

    def volatile(self, path_line: str) -> bool:
        return False

    def close(self) -> None:
        pass


APPLY = "# the modification itself"


def _run_the_ansible_mod(run: FixtureRun, monkeypatch, target: RecordingTarget):
    """One modification test of the fixture's ansible modification on
    the Debian instance image; the modification itself is recorded, not
    run (no ansible here)."""
    from cs_image_system.engine import mod_tests

    def _apply(ctx, mod, tgt, staged):
        tgt.exec(APPLY)
        return 0, ""
    monkeypatch.setattr(mod_tests, "apply_mod", _apply)
    image = run.ctx.images_map[DEBIAN_INSTANCE]
    mod = next(m for m in image.modifications if getattr(m, "playbooks", None))
    return mod_tests.test_mod(run.ctx, image, mod, {"content_hash": "h"}, target)


def test_a_retired_debian_stand_in_runs_the_archive_lines_after_the_shim_and_before_ansible(fixture_run, monkeypatch):
    from cs_image_system.engine.mod_tests import SUDO_SHIM, ansible_prep_command
    sources = _debian_at(fixture_run, "11").package_sources_commands()
    assert sources
    target = RecordingTarget()
    result = _run_the_ansible_mod(fixture_run, monkeypatch, target)
    assert result.status == "pass"
    prep = ansible_prep_command(fixture_run.ctx, fixture_run.ctx.images_map[DEBIAN_INSTANCE])
    n = len(sources)
    assert target.commands[0] == SUDO_SHIM
    assert target.commands[1:1 + n] == sources
    assert target.commands[1 + n] == prep
    assert target.commands[2 + n] == APPLY


def test_a_current_debian_stand_in_runs_no_sources_lines(fixture_run, monkeypatch):
    from cs_image_system.engine.mod_tests import SUDO_SHIM, ansible_prep_command
    assert _debian_at(fixture_run, "12").package_sources_commands() == []
    target = RecordingTarget()
    result = _run_the_ansible_mod(fixture_run, monkeypatch, target)
    assert result.status == "pass"
    prep = ansible_prep_command(fixture_run.ctx, fixture_run.ctx.images_map[DEBIAN_INSTANCE])
    assert target.commands[:3] == [SUDO_SHIM, prep, APPLY]


def test_a_failing_sources_line_ends_the_test_before_anything_else_runs(fixture_run, monkeypatch):
    sources = _debian_at(fixture_run, "11").package_sources_commands()
    target = RecordingTarget(fail_on=sources[0])
    result = _run_the_ansible_mod(fixture_run, monkeypatch, target)
    assert result.status == "fail"
    assert result.first_run_rc is None                    # the modification never ran
    assert target.commands[-1] == sources[0]
    assert APPLY not in target.commands
    assert "refused" in result.detail                     # the line's own output is kept


# ------------------------------------------------------------- the bakes
#
# Every bake's first step, the settle, runs the chain root's lines after
# the machine's own first boot and before the runtime's own settle, which
# may install packages (a container's sudo and python3); nothing else in
# the bake moves.

DOCKER_BASE = "rh10-container"            # the fixture's docker base
DOCKER_INSTANCE = "imgfile-container"     # its chain root is rh10-container
BOOT_WAIT = 2                             # the settle's first lines: the first-boot wait and its comment


def _unquote(value: str) -> str:
    """One emitted HCL string as the shell line it carries (the archive's
    lines hold no backslash, so the two emitters' quoting reads alike)."""
    s = value[1:-1] if value.startswith('"') and value.endswith('"') else value
    return s.replace('\\"', '"').replace("$${", "${").replace("%%{", "%{")


def _provisioners(run: FixtureRun, lifecycle: str, label: str) -> list[tuple[str, list[str]]]:
    """The provisioners of the source ``label`` in the order the bake runs
    them, from every build file the lifecycle wrote: each its kind and the
    lines it runs."""
    import hcl2
    out: list[tuple[str, list[str]]] = []
    for path in sorted((run.generated / lifecycle).rglob("*-build.pkr.hcl")):
        for build in hcl2.loads(path.read_text()).get("build", []):
            for prov in build.get("provisioner", []):
                (kind, body), = prov.items()
                if f'"{label}"' in (body.get("only") or []):
                    out.append((kind.strip('"'), [_unquote(c) for c in (body.get("inline") or [])]))
    return out


def _bake(tmp_path: Path, monkeypatch, version: str, lifecycle: str, label: str,
          update: dict[str, Any] | None = None, docker: bool = False) -> tuple[list[tuple[str, list[str]]], list[str]]:
    """Emit the lifecycle with the fixture's Debian builder at ``version``;
    with ``docker``, the docker base answers as that Debian version too."""
    where = tmp_path / f"{version}-{lifecycle}-{docker}"
    run = FixtureRun(where, monkeypatch, config_root=debian_copy(where))
    try:
        model = _debian_at(run, version)
        if update is not None:
            model.update = update
        sources = model.package_sources_commands()
        if docker:
            docker_model = run.ctx.os_builders[DOCKER_BASE].model
            monkeypatch.setattr(type(docker_model), "package_sources_commands", lambda self: list(sources))
        assert run.run(["base-image", "instance-image"], apply=False).ok
        return _provisioners(run, lifecycle, label), sources
    finally:
        run.restore_cwd()


def _settle_with(current: list[str], sources: list[str]) -> list[str]:
    """Today's settle step with the archive's lines after the first-boot
    wait and before the runtime's own settle. The two lines that bracket
    the archive's come from the Packer image builder as installed, which
    is released from its own repository (specification 023)."""
    from cs_image_system.packer_plugin.bake_provisioners import SOURCES_SUDO_RESTORED, SOURCES_WITHOUT_SUDO
    return current[:BOOT_WAIT] + [SOURCES_WITHOUT_SUDO, *sources, SOURCES_SUDO_RESTORED] + current[BOOT_WAIT:]


def _commands(lines: list[str]) -> list[str]:
    return [line for line in lines if not line.lstrip().startswith("#")]


def _assert_archive_first(current: list[tuple[str, list[str]]], retired: list[tuple[str, list[str]]],
                          sources: list[str]) -> None:
    assert sources and current and retired
    (kind_c, settle_c), (kind_r, settle_r) = current[0], retired[0]
    assert kind_c == kind_r == "shell"
    assert _commands(settle_r) == _commands(_settle_with(settle_c, sources))
    assert retired[1:] == current[1:]            # nothing after the settle step moves
    assert not any("archive.debian.org" in line for _, lines in current for line in lines)


def test_a_retired_debian_base_settles_onto_the_archive_first_even_with_no_update_policy(tmp_path, monkeypatch):
    label = f"docker.{DEBIAN_BUILDER}"
    current, none_ = _bake(tmp_path, monkeypatch, "12", "base-image", label)
    retired, sources = _bake(tmp_path, monkeypatch, "11", "base-image", label)
    assert none_ == []
    _assert_archive_first(current, retired, sources)


def test_a_retired_debian_base_settles_onto_the_archive_before_its_update_policy(tmp_path, monkeypatch):
    label = f"docker.{DEBIAN_BUILDER}"
    current, _ = _bake(tmp_path, monkeypatch, "12", "base-image", label, update={"policy": "full"})
    retired, sources = _bake(tmp_path, monkeypatch, "11", "base-image", label, update={"policy": "full"})
    _assert_archive_first(current, retired, sources)
    assert any("apt-get" in line for _, lines in retired[1:] for line in lines)   # the policy's step follows


def test_a_retired_debian_instance_settles_onto_the_archive_before_its_modifications(tmp_path, monkeypatch):
    label = f"docker.{DEBIAN_INSTANCE}"
    current, _ = _bake(tmp_path, monkeypatch, "12", "instance-image", label)
    retired, sources = _bake(tmp_path, monkeypatch, "11", "instance-image", label)
    _assert_archive_first(current, retired, sources)


@pytest.mark.parametrize(("lifecycle", "image"), [("base-image", DOCKER_BASE), ("instance-image", DOCKER_INSTANCE)])
def test_a_retired_debian_container_has_its_archive_before_the_runtime_installs_sudo_and_python3(
        tmp_path, monkeypatch, lifecycle, image):
    """The docker runtime's settle installs sudo and python3 when a bare
    image lacks them: the archive's lines come before that install, and
    run without sudo there (the container is root and has none yet)."""
    label = f"docker.{image}"
    current, _ = _bake(tmp_path, monkeypatch, "12", lifecycle, label, docker=True)
    retired, sources = _bake(tmp_path, monkeypatch, "11", lifecycle, label, docker=True)
    _assert_archive_first(current, retired, sources)
    settle = retired[0][1]
    first_install = next(i for i, line in enumerate(settle) if "apt-get" in line)
    assert settle.index(sources[-1]) < first_install


def _dry_run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, version: str) -> tuple[Any, int]:
    """A dry run of the copy's base and instance images with its Debian
    builder (Debian 12 on disk) moved to this version: the run's summary,
    and how many times the run asked the Debian type for that builder's
    lines."""
    asked = 0
    answer = DebianOsBuilderModel.package_sources_commands

    def counted(self: DebianOsBuilderModel) -> list[str]:
        nonlocal asked
        if self.get_name() == DEBIAN_BUILDER:
            asked += 1
        return answer(self)
    monkeypatch.setattr(DebianOsBuilderModel, "package_sources_commands", counted)
    run = FixtureRun(tmp_path / version, monkeypatch, config_root=debian_copy(tmp_path / version))
    try:
        run.ctx.os_builders[DEBIAN_BUILDER].model.family_version = version
        return run.run(["base-image", "instance-image"], apply=False), asked
    finally:
        run.restore_cwd()


def test_a_run_with_a_retired_version_ends_as_it_would_otherwise_and_notes_it_once(
        tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture) -> None:
    """FR-007 for a whole run: the run's outcome at Debian 11 is the
    outcome at Debian 12 (no refusal), and a run that asks for the lines
    more than once (the base image's OS step, the instance image's first
    step) notes the retirement once, at INFO."""
    monkeypatch.setattr(debian_type, "_noted", set())    # a fresh run, whatever asked before in this worker
    current, _ = _dry_run(tmp_path, monkeypatch, "12")
    assert current.ok, current.error
    caplog.clear()
    caplog.set_level(logging.DEBUG, logger=debian_type.__name__)

    retired, asked = _dry_run(tmp_path, monkeypatch, "11")
    assert (retired.ok, retired.error, retired.validation_errors) == (
        current.ok, current.error, current.validation_errors)
    assert asked > 1
    assert [r.levelno for r in [r for r in caplog.records if r.name == debian_type.__name__]] == [logging.INFO]
