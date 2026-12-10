# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The in-process daemon a test seeds (``docker_testing.Daemon``, installed
by ``docker_testing.stub_daemon``) answers the runtime's own code whole:
containers, their power, identity, boot image and labels; a session on one
and the verification over it; the images of ours, their movable tags and
their disposal; the volumes and their lookup; the inventory; an
unreachable daemon; and two runtimes reaching two daemons.
"""
from __future__ import annotations

from typing import Any

import pytest

from cs_image_system.contract import power_state
from cs_image_system.docker import testing as docker_testing
from cs_image_system.docker.plugin import DockerContainerBuilder
from cs_image_system.docker.runtime.daemon import DockerUnreachable

RUNTIME, INSTANCE, STORAGE, VOLUME_BUILDER = "docker-fixture", "container-test", "container_data", "docker-volume"
SERIES = "imgfile-container"
THEIRS = "another-configuration"


def _ours(run) -> str:
    return str(run.ctx.services.lineage.config_tags()["csis_config"])


@pytest.fixture
def world(family_run, monkeypatch):
    """A stubbed run of the family's fixture, then a fresh daemon installed."""
    run = family_run()
    return run, docker_testing.stub_daemon(monkeypatch)


def test_a_container_is_read_as_the_runtime_reads_one_and_another_configurations_is_absent(world):
    run, daemon = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    build = docker_testing.image_id("a build")
    assert runtime.query_instance_power_state(INSTANCE) == power_state.ABSENT
    daemon.launch(INSTANCE, build, hostname="container-test-001", address="172.17.0.9",
                  labels={"csis_config": _ours(run), "purpose": "proof"})
    assert runtime.query_instance_power_state(INSTANCE) == power_state.RUNNING
    assert runtime.query_instance_boot_image(INSTANCE) == build
    identity = runtime.query_instance_identity(INSTANCE)
    assert identity == {"instance_id": daemon.containers[INSTANCE].id, "provider_hostname": "container-test-001",
                        "address": "172.17.0.9"}
    assert runtime.instance_tags(INSTANCE) == {"csis_config": _ours(run), "purpose": "proof"}
    assert runtime.stop_instance(INSTANCE) is True and daemon.containers[INSTANCE].status == "exited"
    assert runtime.query_instance_power_state(INSTANCE) == power_state.STOPPED
    assert runtime.query_instance_identity(INSTANCE)["address"] == ""          # a stopped container has none
    assert runtime.start_instance(INSTANCE) is True
    daemon.containers[INSTANCE].labels = {"csis_config": THEIRS}
    assert runtime.query_instance_power_state(INSTANCE) == power_state.ABSENT
    assert runtime.query_instance_boot_image(INSTANCE) is None and runtime.instance_tags(INSTANCE) is None


def test_a_session_runs_on_a_running_container_and_verification_reads_the_marker_mounts_and_image(world):
    run, daemon = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    build = docker_testing.image_id("a build")
    container = daemon.launch(INSTANCE, build, mounts=["/mnt/data"])
    result = runtime.verify_instance(INSTANCE, expected_build=build, mount_points=["/mnt/data"])
    assert result["ok"], result
    assert [c["name"] for c in result["checks"]] == ["launch script", "booted image", "data disks mounted"]
    assert daemon.sessions and daemon.sessions[-1][0] == INSTANCE
    container.marker, container.mounts = None, []
    result = runtime.verify_instance(INSTANCE, expected_build=docker_testing.image_id("another"),
                                     mount_points=["/mnt/data"])
    assert not result["ok"] and not any(c["ok"] for c in result["checks"])
    assert "no completion marker" in result["checks"][0]["detail"]
    rc, out = runtime.run_session_command(INSTANCE, "echo 'CSIS_TEST 1 PASS'; echo 'CSIS_TEST 2 PASS'")
    assert (rc, out) == (0, "CSIS_TEST 1 PASS\nCSIS_TEST 2 PASS\n")
    container.session = lambda script: (3, "refused\n") if "umount" in script else None
    assert runtime.run_session_command(INSTANCE, "umount /mnt/data") == (3, "refused\n")
    container.status = "exited"
    rc, out = runtime.run_session_command(INSTANCE, "true")
    assert rc != 0 and "not running" in out
    assert runtime.verify_instance(INSTANCE)["checks"][0]["detail"].startswith("the session failed")


def test_our_images_are_listed_retagged_with_movable_tags_and_disposed(world):
    run, daemon = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    repo = runtime.model.get_repository()
    ours = daemon.add_image(docker_testing.image_id("ours"), series=SERIES, tags=[f"{repo}:{SERIES}-1"])
    daemon.add_image(docker_testing.image_id("not ours"))                   # no series label: not ours
    listed = runtime.query_images([SERIES])
    assert [(i["image_id"], i["name"], i["tags"]["csis_series"]) for i in listed] == [(ours.id, f"{SERIES}-1", SERIES)]
    assert runtime.query_images(["something-else"]) == []
    assert runtime.retag_image(ours.id, {"csis_fingerprint": "abc"}) is True
    assert runtime.query_images([SERIES])[0]["tags"]["csis_fingerprint"] == "abc"
    assert runtime.retag_image(ours.id, {"csis_fingerprint": "def"}) is True               # the older one moves off
    assert runtime.query_images([SERIES])[0]["tags"]["csis_fingerprint"] == "def"
    assert sum("csis_fingerprint" in t for t in ours.repo_tags) == 1
    daemon.launch(INSTANCE, ours.id)
    with pytest.raises(RuntimeError, match=INSTANCE):
        runtime.dispose_image(ours.id)                                     # in use by a container
    del daemon.containers[INSTANCE]
    assert runtime.dispose_image(ours.id) is True and ours.id not in daemon.images
    assert runtime.dispose_image(ours.id) is False                          # already gone


def test_the_inventory_lists_containers_images_and_volumes_with_their_owners(world):
    run, daemon = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    repo = runtime.model.get_repository()
    ours = daemon.add_image(docker_testing.image_id("ours"), series=SERIES, labels={"csis_config": _ours(run)},
                            tags=[f"{repo}:{SERIES}-1"])
    theirs = daemon.add_image(docker_testing.image_id("theirs"), series=SERIES, labels={"csis_config": THEIRS})
    daemon.add_image(docker_testing.image_id("not ours"))                   # no series label: not ours
    daemon.launch(INSTANCE, ours.id, labels={"csis_config": _ours(run)})
    daemon.launch("stray", ours.id, labels={"csis_config": THEIRS})
    daemon.add_volume(STORAGE, {"csis_config": _ours(run)})
    found = runtime.inventory()
    assert found["instances"] == [INSTANCE, "stray"] and found["disks"] == [STORAGE] and found["buckets"] == []
    # an image by the id a bake records of its build (its manifest's
    # artifact id, whole), never by a tag it carries or its short id, so the
    # core can tell a released build from a leftover
    recorded = runtime.build_id_from_artifact(ours.id)
    assert found["images"] == sorted([recorded, theirs.id])
    assert found["owners"]["images"] == {recorded: _ours(run), theirs.id: THEIRS}
    assert found["owners"]["instances"] == {INSTANCE: _ours(run), "stray": THEIRS}
    assert found["owners"]["disks"] == {STORAGE: _ours(run)}


def test_a_volume_is_looked_up_on_the_daemon_and_another_configurations_is_elsewhere(world):
    run, daemon = world
    builder = run.ctx.storage_builders[VOLUME_BUILDER]
    storage = next(s for s in run.ctx.storages if s.get_name() == STORAGE)
    assert builder._lookup(storage) is None
    daemon.add_volume(STORAGE, {"csis_config": _ours(run)})
    found = builder._lookup(storage)
    assert found is not None and found["state"] == "active" and found["id"] == STORAGE
    daemon.volumes[STORAGE].labels = {"csis_config": THEIRS}
    assert builder._lookup(storage) == {"present": False, "elsewhere": THEIRS, "what": "a volume"}


def test_an_unreachable_daemon_is_the_runtimes_one_line_failure_and_no_state(world):
    run, daemon = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    daemon.reachable = False
    with pytest.raises(DockerUnreachable):
        runtime.inventory()
    assert runtime.query_instance_power_state(INSTANCE) is None        # a read-only probe: unavailable
    status = DockerContainerBuilder.session_status({"context": "csis-fixture-daemon"}, {})
    assert status is not None and not status.present
    daemon.reachable = True
    status = DockerContainerBuilder.session_status({"context": "csis-fixture-daemon"}, {})
    assert status is not None and status.present and status.renews


def test_two_runtimes_reach_their_own_daemons_by_address(family_run, family_root, monkeypatch):
    import yaml
    path = family_root / "cfg" / "runtime-builders.yml"
    doc = yaml.safe_load(path.read_text())
    second: dict[str, Any] = {**doc["runtime_builders"][0], "name": "docker-two", "is_default": False,
                              "context": "daemon-two", "repository": "csis/two"}
    doc["runtime_builders"].append(second)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    run = family_run(config_root=family_root)
    here, there = docker_testing.Daemon(), docker_testing.Daemon()
    docker_testing.stub_daemon(monkeypatch, here, others={"daemon-two": there})
    there.launch(INSTANCE, docker_testing.image_id("there"))
    assert run.ctx.runtime_builders["docker-two"].query_instance_power_state(INSTANCE) == power_state.RUNNING
    assert run.ctx.runtime_builders[RUNTIME].query_instance_power_state(INSTANCE) == power_state.ABSENT
    assert here.calls and there.calls


def test_a_command_the_daemon_does_not_know_is_refused_by_name(world):
    run, _ = world
    runtime = run.ctx.runtime_builders[RUNTIME]
    with pytest.raises(RuntimeError, match="does not answer"):
        runtime.docker_call("system", "prune", "--force")
