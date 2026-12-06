# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The harness's helpers for the tests that move off the AWS family
(specification 007) do what they say, on a copy, with the frozen fixture
and its golden untouched:

* the second docker runtime equipped with its own builders, image, volume
  and container loads, validates and emits its own roots on its own
  backend, and the fixture's runtime keeps its own;
* a second container, image and base declared in a copy load and emit;
* the kit's cloud double declared beside docker loads, validates, bakes
  on its own builder and is no stand-in;
* a launched container seeded on the in-process daemons is read by the
  runtime as standing, verified, recorded and pinned; a docker build's
  lineage record and packer manifest read as docker's.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from cs_image_system.contract import power_state
from cs_image_system.packer_plugin.packer_image_builder import parse_packer_manifest
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double
from tests.harness import (
    CLOUD_BASE,
    CLOUD_IMAGE_BUILDER,
    CLOUD_RUNTIME,
    DOCKER,
    DOCKER_2,
    DOCKER_BASE,
    DOCKER_CAPABILITIES,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_VOLUME_2,
    IMAGE_2,
    INSTANCE_2,
    LOCAL_2,
    PCKR_DOCKER_2,
    STORAGE_2,
    TOFU_DOCKER_2,
    FixtureRun,
    copy_config,
    declare_cloud_double,
    declare_container,
    declare_docker_base,
    declare_docker_image,
    docker_build,
    docker_daemons,
    docker_id,
    docker_manifest,
    equip_docker_2,
    launched_container,
)


@pytest.fixture
def made(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(root)``: a stubbed run over a copy the test changed."""
    runs: list[FixtureRun] = []

    def make(root: Path) -> FixtureRun:
        run = FixtureRun(tmp_path, monkeypatch, config_root=root)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for run in runs:
            run.restore_cwd()


def _text(directory: Path, pattern: str = "*") -> str:
    return "\n".join(p.read_text() for p in sorted(directory.rglob(pattern)) if p.is_file())


def test_the_second_docker_runtime_equipped_bakes_launches_and_mounts_on_its_own_roots(tmp_path, made):
    root = copy_config(tmp_path)
    equip_docker_2(root)
    run = made(root)
    assert kit.validation_errors(run.ctx) == []
    for name, runtime in ((PCKR_DOCKER_2, DOCKER_2), (DOCKER_IMAGE_BUILDER, DOCKER)):
        assert run.ctx.image_builders[name].model.get_runtime_provider() == runtime
    assert run.ctx.storage_builders[DOCKER_VOLUME_2].model.get_runtime_provider() == DOCKER_2
    summary = run.run(["base-image", "instance-image", "storage"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    gen = run.generated
    assert DOCKER_BASE in _text(gen / "base-image" / PCKR_DOCKER_2, "*source*")
    assert IMAGE_2 in _text(gen / "instance-image" / PCKR_DOCKER_2, "*source*")
    assert IMAGE_2 not in _text(gen / "instance-image" / DOCKER_IMAGE_BUILDER, "*source*")   # baked on DOCKER_2 alone
    instances = _text(gen / "instance-image" / TOFU_DOCKER_2, "*.tf")
    assert f'module "instance_{INSTANCE_2.replace("-", "_")}"' in instances
    assert f'module "instance_{DOCKER_INSTANCE.replace("-", "_")}"' not in instances
    assert f'module "storage_{STORAGE_2}"' in _text(gen / "storage" / DOCKER_VOLUME_2, "*.tf")
    for directory in (gen / "instance-image" / TOFU_DOCKER_2, gen / "storage" / DOCKER_VOLUME_2):
        assert "state-2" in _text(directory, "*.tfbackend.hcl"), directory              # the runtime's LOCAL_2
    assert run.ctx.state_backends[LOCAL_2] is not None
    assert f'module "instance_{DOCKER_INSTANCE.replace("-", "_")}"' in _text(
        gen / "instance-image" / DOCKER_INSTANCE_BUILDER, "*.tf")


def test_a_second_container_image_and_base_declared_in_a_copy_load_and_emit(tmp_path, made):
    root = copy_config(tmp_path)
    declare_docker_base(root, "deb-container")
    declare_docker_image(root, "imgfile-chained", source_image=DOCKER_IMAGE)
    declare_container(root, "container-two", storages=[{"name": "container_data", "mount_point": "/mnt/data"}])
    run = made(root)
    assert kit.validation_errors(run.ctx) == []
    summary = run.run(["base-image", "instance-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    assert "deb-container" in _text(run.generated / "base-image" / DOCKER_IMAGE_BUILDER, "*source*")
    assert run.ctx.os_builders["deb-container"].model.get_family() == "debian"
    assert "imgfile-chained" in _text(run.generated / "instance-image" / DOCKER_IMAGE_BUILDER, "*source*")
    roots = _text(run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER, "*.tf")
    assert 'module "instance_container_two"' in roots and 'module "instance_container_test"' in roots


def test_the_cloud_double_declared_beside_docker_loads_bakes_on_its_own_builder_and_is_no_stand_in(
        tmp_path, monkeypatch, made):
    from tests.harness import stub_cloud_double
    root = copy_config(tmp_path)
    declare_cloud_double(root)
    stub_cloud_double(monkeypatch)
    run = made(root)
    assert isinstance(run.ctx.runtime_builders[CLOUD_RUNTIME], cloud_double.CloudDouble)
    assert kit.validation_errors(run.ctx) == []
    cat = run.ctx.image_sources
    block = cat.block("alma-linux", "10", cloud_double.CLOUD)
    assert block is not None and block.name == cloud_double.BASE_IMAGE
    assert cat.block("alma-linux", "10", "docker") is not None
    summary = run.run(["base-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    assert CLOUD_BASE in _text(run.generated / "base-image" / CLOUD_IMAGE_BUILDER, "*source*")


def test_a_launched_container_on_the_daemons_is_standing_verified_recorded_and_pinned(tmp_path, monkeypatch, made):
    root = copy_config(tmp_path)
    run = made(root)
    first, second = docker_daemons(monkeypatch)
    build = docker_id("the container's build")
    container = launched_container(run, first, build_id=build)
    runtime = run.ctx.runtime_builders[DOCKER]
    assert runtime.query_instance_power_state(DOCKER_INSTANCE) == power_state.RUNNING
    assert runtime.query_instance_boot_image(DOCKER_INSTANCE) == build
    assert container.mounts == ["/mnt/data"] and container.hostname == f"{DOCKER_INSTANCE}-001"
    verdict = runtime.verify_instance(DOCKER_INSTANCE, expected_build=build, mount_points=container.mounts)
    assert verdict["ok"], verdict
    ms = run.ctx.meta_state
    assert ms.launch_params()[DOCKER_INSTANCE]["launched"] is True
    assert run.ctx.services.lineage.pinned_instance_build(
        next(i for i in run.ctx.instances if i.get_name() == DOCKER_INSTANCE)) == build
    second.launch(DOCKER_INSTANCE, docker_id("elsewhere"))
    assert run.ctx.runtime_builders[DOCKER_2].query_instance_boot_image(DOCKER_INSTANCE) == docker_id("elsewhere")
    assert DOCKER_INSTANCE in first.containers and len(second.containers) == 1


def test_a_docker_builds_record_and_manifest_read_as_dockers(tmp_path, made):
    run = made(copy_config(tmp_path))
    record = docker_build(DOCKER_BASE)
    run.ctx.meta_state.add_build(record)
    (stored,) = [b for b in run.ctx.meta_state.builds() if b["build_id"] == record["build_id"]]
    assert stored["capabilities"] == DOCKER_CAPABILITIES and stored["runtime"] == DOCKER
    assert docker_build(DOCKER_BASE)["build_id"] == record["build_id"] != docker_build(DOCKER_BASE, runtime=DOCKER_2)[
        "build_id"]
    path = docker_manifest(run, "instance-image", {DOCKER_IMAGE: record["build_id"]})
    assert path.parent == run.generated / "instance-image" / DOCKER_IMAGE_BUILDER / "image-generation" / "block-000"
    assert parse_packer_manifest(path, run.ctx.runtime_builders[DOCKER]) == {DOCKER_IMAGE: record["build_id"]}
