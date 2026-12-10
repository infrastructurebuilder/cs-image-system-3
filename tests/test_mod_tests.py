# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Automated testing for modifications: every modification runs twice
against a throwaway local target; run 1 must succeed, run 2 must change
nothing.

This is the core's harness, exercised with a FAKE target (no container
tool) over the frozen fixture. The real target comes from a runtime plugin
(``local_test_target()``); the core's harness names no runtime. The docker
runtime's target is tested in the docker package: without a daemon in
packages/docker-plugin/tests/unit/test_local_target.py, and on a real one
in packages/docker-plugin/tests/live/test_mod_tests_live.py.

History: EXPLORE "Automated Testing for Modifications".
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from harness import FixtureRun, copy_config

#: the fixture's posix-owned container image (from rh10-container, AlmaLinux 10), whose bash modification
#: these cases test
IMAGE = "imgfile-container"
#: the bash modification under test: inline lines, a script file and declarative steps. The fixture's AWS
#: image that declared it left with the AWS family (spec 007), so a copy of the fixture gives it to IMAGE in
#: place of IMAGE's own inline-only one
DERIVATIVE_SETUP = {
    "name": "derivative-setup",
    "type": "bash-remote",
    "script": ["echo 'derivative setup'",
               "sudo mkdir -p /opt/derivative && echo 1.0.0 | sudo tee /opt/derivative/VERSION"],
    "scripts": ["mod_image.sh"],
    "ensure": {
        "packages": ["git"],
        "files": [{"path": "/etc/derivative.conf", "content": "version=1.0.0\n", "mode": "0644"}],
        "commands": [{"run": "sudo mkdir -p /opt/derivative/data", "unless": "test -d /opt/derivative/data"}],
    },
    "config": {"derivative_version": "1.0.0"},
}


def derivative_tree(tmp_path: Path) -> Path:
    """A copy of the fixture whose IMAGE carries DERIVATIVE_SETUP as its one bash modification."""
    root = copy_config(tmp_path)
    path = root / "images" / "image5.yaml"
    doc = yaml.safe_load(path.read_text())
    image = next(i for i in doc["images"] if i["name"] == IMAGE)
    image["modifications"] = [m for m in image["modifications"] if m["type"] != "bash-remote"] + [DERIVATIVE_SETUP]
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    return root


class FakeTarget:
    """Records commands; simulates a filesystem diff that grows on the
    first application only (idempotent) or on every application (not)."""
    instances: list["FakeTarget"] = []
    ansible_connection = "fake"

    def __init__(self, image: str, idempotent: bool = True, fail_first: bool = False):
        self.image = image
        self.name = f"fake-{len(FakeTarget.instances)}"
        self.commands: list[str] = []
        self.copied: list[tuple[Path, str]] = []
        self._diff: set[str] = set()
        self._applies = 0
        self.idempotent = idempotent
        self.fail_first = fail_first
        self.closed = False
        FakeTarget.instances.append(self)

    def exec(self, command: str):
        self.commands.append(command)
        # one "application" = the inline step (the last command of an apply)
        if command == "sh /tmp/csis-test/inline.sh":
            self._applies += 1
            if self.fail_first and self._applies == 1:
                return 1, "boom"
            if self._applies == 1 or not self.idempotent:
                self._diff.add(f"A /opt/derivative/run{self._applies}")
            self._diff.add("C /tmp/csis-test")   # volatile, ignored by the harness
        return 0, ""

    def copy_in(self, source: Path, dest: str):
        self.copied.append((source, dest))

    def diff(self):
        return sorted(self._diff)

    def volatile(self, path_line: str) -> bool:
        return path_line[2:].startswith("/tmp")

    def close(self):
        self.closed = True


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch, config_root=derivative_tree(tmp_path))
    FakeTarget.instances.clear()
    yield run
    run.restore_cwd()


def _only_bash(ctx):
    """Keep the fixture's bash mod only (ansible needs a real ansible run)."""
    for img in ctx.images:
        img.modifications = [m for m in (img.modifications or []) if not isinstance(m, dict)
                             and getattr(m, "get_type", lambda: "")() == "bash-remote"]


def test_container_image_is_derived_from_the_root_os(fixture_run):
    from cs_image_system.engine.mod_tests import test_image_for
    image = fixture_run.ctx.images_map[IMAGE]                         # <- rh10-container
    assert test_image_for(fixture_run.ctx, image) == "almalinux:10"    # family_version 10; AlmaLinux from 10
    # (another family's stand-in, debian's, is the fixture's own layer: tests/test_image_sources.py)
    fixture_run.ctx.os_builders["rh10-container"].model.local_test_image = "registry.example/ubi8"
    assert test_image_for(fixture_run.ctx, image) == "registry.example/ubi8"


def test_bash_mod_passes_and_is_idempotent(fixture_run):
    from cs_image_system.engine.mod_tests import run_mod_tests
    _only_bash(fixture_run.ctx)
    results = run_mod_tests(fixture_run.ctx, images=[IMAGE], make_target=lambda img: FakeTarget(img))
    assert [r.status for r in results] == ["pass"]
    r = results[0]
    assert r.mod == "derivative-setup" and r.idempotent is True and r.changes_on_rerun == []
    t = FakeTarget.instances[-1]
    assert t.image == "almalinux:10" and t.closed
    # staged files reached the target and both script forms ran, twice
    assert any(dest == "/tmp/csis-test-src" for _, dest in t.copied)
    assert t.commands.count("sh /tmp/csis-test/mod_image.sh") == 2
    assert t.commands.count("sh /tmp/csis-test/inline.sh") == 2
    assert t.commands[0].startswith("command -v sudo")     # the sudo shim comes first
    recorded = yaml.safe_load((fixture_run.meta_state / "mod-tests.yaml").read_text())["results"]
    assert recorded[r.content_hash]["status"] == "pass"


def test_non_idempotent_mod_is_reported(fixture_run):
    from cs_image_system.engine.mod_tests import run_mod_tests
    _only_bash(fixture_run.ctx)
    results = run_mod_tests(fixture_run.ctx, images=[IMAGE],
                            make_target=lambda img: FakeTarget(img, idempotent=False))
    r = results[0]
    assert r.status == "pass" and r.idempotent is False
    assert r.changes_on_rerun == ["A /opt/derivative/run2"]


def test_failing_mod_is_reported_and_cached_results_are_reused(fixture_run):
    from cs_image_system.engine.mod_tests import run_mod_tests
    _only_bash(fixture_run.ctx)
    results = run_mod_tests(fixture_run.ctx, images=[IMAGE],
                            make_target=lambda img: FakeTarget(img, fail_first=True))
    assert results[0].status == "fail" and results[0].first_run_rc == 1 and "boom" in results[0].detail
    # a pass is cached by content hash; the next run does not touch a target
    ok = run_mod_tests(fixture_run.ctx, images=[IMAGE], make_target=lambda img: FakeTarget(img))
    assert ok[0].status == "pass"
    n = len(FakeTarget.instances)
    again = run_mod_tests(fixture_run.ctx, images=[IMAGE], make_target=lambda img: FakeTarget(img))
    assert again[0].status == "pass" and again[0].detail.startswith("cached")
    assert len(FakeTarget.instances) == n
    forced = run_mod_tests(fixture_run.ctx, images=[IMAGE], make_target=lambda img: FakeTarget(img), force=True)
    assert forced[0].status == "pass" and len(FakeTarget.instances) == n + 1


def test_without_a_daemon_results_are_skipped_not_failed(fixture_run, monkeypatch):
    """The modification tests' own `skipped` status, for a target whose daemon does not answer, is a
    result the harness records, not a pytest skip: this test runs and passes. The command reads that
    result as a test that did not run and exits 1 (`test-mods`, and so the `test-mods --strict` leg of
    `full-test`), unless `--allow-not-run` excludes it: packages/system/tests/test_stand_in_command.py,
    `test_a_stand_in_whose_daemon_does_not_answer_did_not_run_either`."""
    from cs_image_system.docker.runtime import local_target
    from cs_image_system.engine import mod_tests
    monkeypatch.setattr(local_target, "docker_available", lambda docker="docker": False)
    _only_bash(fixture_run.ctx)
    results = mod_tests.run_mod_tests(fixture_run.ctx, images=[IMAGE])
    assert [r.status for r in results] == ["skipped"]
    assert "docker" in re.split(r"[\s:;,()]+", results[0].detail)    # the runtime's type, from the registry


def test_the_target_comes_from_the_runtime_that_offers_one(fixture_run, monkeypatch):
    """The harness asks the registry, never a name of its own: with no
    runtime offering a local target every modification is skipped, and the
    factory it does find is handed the tree's executables."""
    from cs_image_system.engine import mod_tests
    _only_bash(fixture_run.ctx)
    seen: list[tuple[str, object]] = []

    def factory(image, executables=None):
        seen.append((image, executables))
        return FakeTarget(image)
    monkeypatch.setattr(mod_tests, "stand_in_target_factory", lambda classes, named=None, **kw: ("fake", factory))
    results = mod_tests.run_mod_tests(fixture_run.ctx, images=[IMAGE])
    assert [r.status for r in results] == ["pass"]
    assert seen == [("almalinux:10", fixture_run.ctx.executables)]
    monkeypatch.setattr(mod_tests, "stand_in_target_factory", lambda classes, named=None, **kw: None)
    results = mod_tests.run_mod_tests(fixture_run.ctx, images=[IMAGE], force=True)
    assert [r.status for r in results] == ["skipped"]
    assert "local test target" in results[0].detail


@pytest.mark.parametrize("named, serves", [("docker-runtime/docker", True), ("nobody/docker", False)])
def test_a_stand_in_named_under_a_namespace_not_its_own_is_refused_by_the_run(fixture_run, monkeypatch,
                                                                              named: str, serves: bool):
    """The run reads a named stand-in with the registry's namespaces
    (T034, T045): the docker runtime named under its own namespace serves,
    and under one that is not its own is refused before anything is
    tested. Every OS builder declares its own test image, so the catalog's
    stand-in block is never read and the refusal can only be the run's."""
    from cs_image_system.base.image_sources import StandInChoiceError
    from cs_image_system.docker.runtime import local_target
    from cs_image_system.engine import mod_tests
    monkeypatch.setattr(local_target, "docker_available", lambda docker="docker": False)
    _only_bash(fixture_run.ctx)
    for osb in fixture_run.ctx.os_builders.values():
        monkeypatch.setattr(osb.model, "local_test_image", "almalinux:10", raising=False)
    if serves:
        results = mod_tests.run_mod_tests(fixture_run.ctx, images=[IMAGE], stand_in=named)
        # the skip names the stand-in by the word the registry lists it by
        assert [r.status for r in results] == ["skipped"] and "docker" in re.split(r"[\s:;,()]+", results[0].detail)
    else:
        with pytest.raises(StandInChoiceError) as e:
            mod_tests.run_mod_tests(fixture_run.ctx, images=[IMAGE], stand_in=named)
        assert named in str(e.value)


# ------------------------------------------- the stand-in's factory, named bare or qualified (spec 006)
def _stand_in(name: str) -> type:
    return type(f"Runtime_{name}", (), {
        "csis_name": classmethod(lambda cls: name),
        "local_test_target": classmethod(lambda cls: (lambda image, executables=None: None)),
    })


ONE_RT, TWO_RT = _stand_in("rt"), _stand_in("rt")
#: two stand-ins that share one bare word, listed by their qualified words as a registry lists them
SHARED = {"one/rt": ONE_RT, "two/rt": TWO_RT}
NAMESPACES = {ONE_RT: ("one",), TWO_RT: ("two",)}


@pytest.mark.parametrize("named", sorted(SHARED))
def test_the_factory_finds_each_of_two_stand_ins_of_one_bare_word_by_its_qualified_name(named: str):
    from cs_image_system.engine.mod_tests import stand_in_target_factory
    for kw in ({}, {"namespaces": lambda cls: NAMESPACES.get(cls, ())}):
        found = stand_in_target_factory(SHARED, named, **kw)
        assert found is not None and found[0] == named


@pytest.mark.parametrize("named", ["rt", "three/rt"])
def test_the_factory_refuses_a_name_that_is_not_one_stand_in(named: str):
    """The bare word the two share names both; a namespace neither has
    names none: each is refused, the refusal naming the two that can serve."""
    from cs_image_system.base.image_sources import StandInChoiceError
    from cs_image_system.engine.mod_tests import stand_in_target_factory
    with pytest.raises(StandInChoiceError) as e:
        stand_in_target_factory(SHARED, named, namespaces=lambda cls: NAMESPACES.get(cls, ()))
    assert "one/rt" in str(e.value) and "two/rt" in str(e.value)
