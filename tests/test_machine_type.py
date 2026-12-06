# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The machine type is a launch parameter, and the one that may change in place.

A launched instance whose declaration names another type is not refused;
the record keeps the type the machine RUNS on until the apply resized it,
and then the record, the open generation's snapshot and a ``resized``
history event carry the new one. A record from before the key existed
adopts it. Any other change riding along with the type is still refused.

Shown on the fixture's docker container (``container-test`` on
``docker-fixture``, whose machine types are ``small`` and ``medium``;
specification 007): the resize rule is the core's, and the docker
instance root emits the type's cpus and memory.

history: bundle VIII item 2.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

from cs_image_system.base import launch_params as lp
from cs_image_system.contract.lifecycles import Lifecycle
from tests.harness import (
    DOCKER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    FixtureRun,
    copy_config,
    declare_docker_image,
    docker_id,
)

#: the identity docker answers for a container: its id and the hostname the platform gave it
A = {"instance_id": docker_id("container container-test"), "provider_hostname": "container-test-001"}
#: a second docker image, declared in the copy, for a change beside the resize
OTHER_IMAGE = "imgfile-container-other"


@pytest.fixture
def prepared(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    runs: list[FixtureRun] = []

    def make(**kw) -> FixtureRun:
        run = FixtureRun(tmp_path, monkeypatch, config_root=root, **kw)
        runs.append(run)
        return run
    try:
        yield root, make
    finally:
        for r in runs:
            r.restore_cwd()


def _declare(root: Path, instance: str, **fields) -> None:
    p = root / "instances" / "instances.yaml"
    d = yaml.safe_load(p.read_text())
    for i in d["instances"]:
        if i["name"] == instance:
            i.update(fields)
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _launched_now(run: FixtureRun, name: str, build: str, *, drop: tuple[str, ...] = ()) -> dict:
    """Seed the launch record (and pin) from what the tree computes NOW, so
    only the later declaration change differs; ``drop`` removes keys, as a
    record written before they existed would lack them."""
    inst = next(i for i in run.ctx.instances if i.get_name() == name)
    params = {k: v for k, v in lp.compute_launch_params(run.ctx, inst).items() if k not in drop}
    ms = run.ctx.meta_state
    ms.record_launch_params(name, {**params, "build": build, "launched": True, "launched_run": "r0"})
    pins = ms.read("pins.yaml")
    pins.setdefault("instances", {})[name] = build
    ms.write("pins.yaml", pins)
    return params


def _docker_tf(run: FixtureRun) -> str:
    return "\n".join(p.read_text() for p in (run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER).rglob("*.tf"))


def test_the_machine_type_is_a_launch_parameter(prepared):
    root, make = prepared
    run = make()
    by_name = {i.get_name(): i for i in run.ctx.instances}
    assert lp.compute_launch_params(run.ctx, by_name[DOCKER_INSTANCE])["machine_type"] == "small"     # declared


def test_a_bare_type_change_on_a_launched_instance_is_a_resize_not_a_refusal(prepared):
    root, make = prepared
    probe = make()
    before = _launched_now(probe, DOCKER_INSTANCE, docker_id("build 000"))
    assert before["machine_type"] == "small"
    probe.ctx.meta_state.open_generation(DOCKER_INSTANCE, kind="durable", run_id="r0", how="observed",
                                         launch_params=before, identity=A)
    _declare(root, DOCKER_INSTANCE, machine_type="medium")
    run = make()
    run.ctx.config["apply_instances"] = [DOCKER]
    summary = run.run(["instance-image"], apply=True, only=["none"])
    assert summary.ok, summary.validation_errors or summary.error          # the immutability rule lets the type move
    assert lp.resize_of(run.ctx, next(i for i in run.ctx.instances if i.get_name() == DOCKER_INSTANCE)) == (
        "small", "medium")
    # the emission carries the new type (medium: 2 cpus, 4g); the record keeps the one the machine runs on
    # until the apply
    tf = _docker_tf(run)
    assert re.search(r'cpus\s*=\s*"2\.0"', tf) and re.search(r"memory\s*=\s*4096\b", tf)
    rec = run.ctx.meta_state.launch_params()[DOCKER_INSTANCE]
    assert rec["machine_type"] == "small" and rec["launched"] is True
    # after the apply: the record, the open generation's snapshot and the history move together
    lp.record_resizes(run.ctx, Lifecycle.INSTANCE_IMAGE)
    rec = run.ctx.meta_state.launch_params()[DOCKER_INSTANCE]
    assert rec["machine_type"] == "medium" and rec["launched"] is True and rec["launched_run"] == "r0"
    ms = run.ctx.meta_state
    cur = ms.current_generation(DOCKER_INSTANCE)
    assert cur and cur["number"] == 1 and cur["instance_id"] == A["instance_id"]        # the same machine
    assert cur["launch_params"]["machine_type"] == "medium"
    event = ms.instance_states()[DOCKER_INSTANCE]["history"][-1]
    assert event["event"] == "resized" and (event["from"], event["to"]) == ("small", "medium")
    assert event["run"] == run.ctx.run_id and event["number"] == 1 and event["kind"] == "durable"
    # idempotent: nothing left to record
    lp.record_resizes(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert len(ms.instance_states()[DOCKER_INSTANCE]["history"]) == 1


def test_any_other_change_riding_along_with_the_type_is_refused(prepared):
    root, make = prepared
    declare_docker_image(root, OTHER_IMAGE)
    probe = make()
    _launched_now(probe, DOCKER_INSTANCE, docker_id("build 000"))
    _declare(root, DOCKER_INSTANCE, machine_type="medium", image=OTHER_IMAGE)   # a real change beside the resize
    run = make()
    summary = run.run(["instance-image"], apply=False, only=["none"])
    assert not summary.ok
    err = next(e for e in summary.validation_errors if "immutable" in e)
    assert "image" in err and "machine_type" not in err


def test_a_record_from_before_the_key_existed_adopts_it(prepared):
    root, make = prepared
    probe = make()
    _launched_now(probe, DOCKER_INSTANCE, docker_id("build 000"), drop=("machine_type",))
    assert "machine_type" not in probe.ctx.meta_state.launch_params()[DOCKER_INSTANCE]
    run = make()
    inst = next(i for i in run.ctx.instances if i.get_name() == DOCKER_INSTANCE)
    assert lp.resize_of(run.ctx, inst) is None                              # adopted, not resized
    summary = run.run(["instance-image"], apply=False, only=["none"])
    assert summary.ok, summary.validation_errors or summary.error
    rec = run.ctx.meta_state.launch_params()[DOCKER_INSTANCE]
    assert rec["machine_type"] == "small" and rec["launched"] is True
    run.ctx.config["apply_instances"] = [DOCKER]
    lp.record_resizes(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert DOCKER_INSTANCE not in run.ctx.meta_state.instance_states()              # no event without a resize
