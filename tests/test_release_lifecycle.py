# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The release lifecycle: marking a tested build as released.

* ``release <image> --build <id> --model <m>`` marks a tested build; it
  refuses unbuilt, untested or mod-test-failed builds and, under
  ``require_mod_tests``, a mod without any result;
* the ``release`` lifecycle is registered by base, takes its place after
  instance-image, and defers the artifact marking behind ``apply_release``;
* ``require_released_builds`` gates instance pins.

Shown on docker (specification 007): the fixture's ``imgfile-container``
(``pckr-docker``, its two mods) and ``container-test``. The test's copy
gives the image the declarations a release reads (``release:`` and post-bake
tests) and takes ``release:`` off the AWS image that declares it, so only
the docker image asks for the release step; the other series is the docker
base ``rh10-container``. Docker marks a released build by moving the tag
``<repository>:<series>--<model>`` onto it. The case that checks AWS's own
marking line (``aws ec2 create-tags``) is AWS-only (for T040).

History: EXPLORE "Automated Testing for Image Builds" (the release half).
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    FixtureRun,
    copy_config,
    docker_id,
    docker_manifest,
)

INST_BUILD = Path("instance-image/pckr-ebs-ans/image-generation/block-000/pckr-ebs-ans-image-generation-block-000-build.pkr.hcl")
#: a build of the docker image, and one no bake made
BUILD, NOPE = docker_id("build imgfile-container"), docker_id("build nope")
#: the tag docker's release marking moves onto the build
RELEASE_TAG = f"csis/fixture:{DOCKER_IMAGE}--secofs"


def _docker_release_tree(root: Path) -> None:
    """The docker image declares what a release reads; the AWS image no longer asks for the release step."""
    def change(path: Path, fn) -> None:
        doc = yaml.safe_load(path.read_text())
        fn(doc)
        path.write_text(yaml.safe_dump(doc, sort_keys=False))

    def docker(doc) -> None:
        image = next(i for i in doc["images"] if i["name"] == DOCKER_IMAGE)
        image["tests"]["post_bake"] = {"commands": [{"run": "python3 --version"}],
                                       "files": [{"path": "/var/lib/csis/launch-applied"}], "mounts": ["/mnt/data"]}
        image["release"] = {"model": "default"}

    def aws(doc) -> None:
        for image in doc["images"]:
            image.pop("release", None)
    change(root / "images" / "image5.yaml", docker)
    change(root / "images" / "image1.yaml", aws)


@pytest.fixture
def docker_run(tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    _docker_release_tree(root)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    yield run
    run.restore_cwd()


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    yield run
    run.restore_cwd()


def _docker_passed_post_bake(ms, build_id: str) -> None:
    """`release` requires a passing post-bake record where the image
    declares tests.post_bake (the copy's docker image does); these tests are
    about the other refusals, so record one."""
    ms.record_image_test(build_id, {"ok": True, "run": "post-bake", "instance": DOCKER_INSTANCE,
                                    "runtime": DOCKER, "image": DOCKER_IMAGE, "time": "t", "checks": []})


def _docker_bake(run: FixtureRun, lifecycle: str, builds: dict[str, str]) -> None:
    """The docker bake's manifest (each image's committed id), read by pckr-docker as a finished bake reads it."""
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    docker_manifest(run, lifecycle, builds, run_uuid="u")
    run.ctx.current_lifecycle = Lifecycle(lifecycle)
    run.ctx.image_builders[DOCKER_IMAGE_BUILDER].post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    run.ctx.current_lifecycle = None


def _passed_post_bake(ms, build_id: str) -> None:
    """The AWS-only case's: the fixture's dask image declares tests.post_bake."""
    ms.record_image_test(build_id, {"ok": True, "run": "post-bake", "instance": "test2",
                                    "runtime": "aws-east2-runtime", "image": "imgfile-basic-dask", "time": "t", "checks": []})


def _bake(fixture_run, lifecycle, block_dir, amis):
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    (fixture_run.generated / block_dir / "manifest.json").write_text(json.dumps({"last_run_uuid": "u", "builds": [
        {"name": n, "packer_run_uuid": "u", "artifact_id": f"us-east-2:{a}"} for n, a in amis.items()]}))
    fixture_run.ctx.current_lifecycle = Lifecycle(lifecycle)
    fixture_run.ctx.image_builders["pckr-ebs-ans"].post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    fixture_run.ctx.current_lifecycle = None


def test_release_requires_evidence_and_records(docker_run):
    from cs_image_system.engine.release import ReleaseError, release, released_builds
    assert docker_run.run(["base-image", "instance-image"], apply=False).ok
    with pytest.raises(ReleaseError, match="not recorded in lineage"):
        release(docker_run.ctx, DOCKER_IMAGE, NOPE)
    _docker_bake(docker_run, "instance-image", {DOCKER_IMAGE: BUILD})
    _docker_passed_post_bake(docker_run.ctx.meta_state, BUILD)   # the copy's image declares post-bake tests
    with pytest.raises(ReleaseError, match="belongs to series"):
        release(docker_run.ctx, DOCKER_BASE, BUILD)
    # a failed mod test on one of the build's mods refuses the release
    ms = docker_run.ctx.meta_state
    build = ms.build(BUILD)
    h = build["mods"][0]["content_hash"]
    ms.write("mod-tests.yaml", {"results": {h: {"status": "pass", "idempotent": False}}})
    with pytest.raises(ReleaseError, match="failed its local mod test"):
        release(docker_run.ctx, DOCKER_IMAGE, BUILD)
    ms.write("mod-tests.yaml", {"results": {h: {"status": "pass", "idempotent": True}}})
    entry = release(docker_run.ctx, DOCKER_IMAGE, BUILD, model="secofs", note="first cut")
    assert entry["model"] == "secofs" and entry["capabilities"]["identity_types"] == ["posix"]
    data = yaml.safe_load((docker_run.meta_state / "releases.yaml").read_text())
    assert data["current"]["secofs"][DOCKER_IMAGE] == BUILD
    assert released_builds(ms, DOCKER_IMAGE) == {BUILD}
    # require_mod_tests: a mod without any result is refused
    docker_run.ctx.config["require_mod_tests"] = True
    ms.write("mod-tests.yaml", {"results": {}})
    with pytest.raises(ReleaseError, match="no local mod-test result"):
        release(docker_run.ctx, DOCKER_IMAGE, BUILD, model="other")


def test_release_lifecycle_is_registered_and_gated(docker_run):
    from cs_image_system.base.lifecycles import all_lifecycles
    from cs_image_system.engine.commands.run_lifecycles import load_hook_plugins
    load_hook_plugins()          # as the CLI does before names resolve; alone, this test ran first
    names = [lc.value for lc in all_lifecycles()]
    assert names == ["identity", "storage", "base-image", "instance-image", "release", "retention"]
    summary = docker_run.run(["release"], apply=True)
    assert summary.ok, summary.error
    # the docker image declares `release:`, so the runner carries the
    # deferred `release --declared` step (dry-run here); nothing is released yet
    assert summary.apply["release"] == "dry-run"
    rm = yaml.safe_load((docker_run.generated / "release" / "releases.yaml").read_text())
    assert rm["count"] == 0 and rm["current"] == {}


def test_the_release_lifecycle_marks_the_artifact_only_under_apply_release(docker_run):
    from cs_image_system.engine.release import release
    assert docker_run.run(["instance-image"], apply=False).ok
    _docker_bake(docker_run, "instance-image", {DOCKER_IMAGE: BUILD})
    _docker_passed_post_bake(docker_run.ctx.meta_state, BUILD)   # the copy's image declares post-bake tests
    release(docker_run.ctx, DOCKER_IMAGE, BUILD, model="secofs")
    assert docker_run.run(["release"], apply=True).ok
    # the docker image declares `release:`, so the runner exists for the
    # deferred `release --declared` step; artifact marking still needs apply_release
    script0 = (docker_run.generated / "release" / "run-release.sh").read_text()
    assert "release --declared" in script0 and RELEASE_TAG not in script0   # apply_release off
    docker_run.ctx.config["apply_release"] = True
    summary = docker_run.run(["release"], apply=True)
    assert summary.ok and summary.apply["release"] == "dry-run"
    script = (docker_run.generated / "release" / "run-release.sh").read_text()
    assert f"tag {BUILD} {RELEASE_TAG}" in script


def test_release_lifecycle_defers_artifact_marking_only_when_enabled(fixture_run):
    """AWS-only (specification 007, for T040): AWS's own marking line for
    a released AMI. The core's rule (artifact marking only under
    apply_release, `release --declared` always) is shown on docker above."""
    from cs_image_system.engine.release import release
    assert fixture_run.run(["instance-image"], apply=False).ok
    _bake(fixture_run, "instance-image", INST_BUILD.parent, {"imgfile-basic-dask": "ami-0dask0001"})
    _passed_post_bake(fixture_run.ctx.meta_state, "ami-0dask0001")   # dask declares post-bake tests
    release(fixture_run.ctx, "imgfile-basic-dask", "ami-0dask0001", model="secofs")
    assert fixture_run.run(["release"], apply=True).ok
    # the dask image declares `release:`, so the runner exists for the
    # deferred `release --declared` step; artifact marking still needs apply_release
    script0 = (fixture_run.generated / "release" / "run-release.sh").read_text()
    assert "release --declared" in script0 and "create-tags" not in script0   # apply_release off
    fixture_run.ctx.config["apply_release"] = True
    summary = fixture_run.run(["release"], apply=True)
    assert summary.ok and summary.apply["release"] == "dry-run"
    script = (fixture_run.generated / "release" / "run-release.sh").read_text()
    assert "aws ec2 create-tags --region us-east-2 --resources ami-0dask0001 --tags Key=csis_release,Value=secofs Key=csis_series,Value=imgfile-basic-dask --profile noaa" in script


def test_require_released_builds_gates_instance_pins(docker_run):
    from cs_image_system.engine.release import release
    assert docker_run.run(["instance-image"], apply=False).ok
    _docker_bake(docker_run, "instance-image", {DOCKER_IMAGE: BUILD})
    _docker_passed_post_bake(docker_run.ctx.meta_state, BUILD)   # the copy's image declares post-bake tests
    docker_run.ctx.meta_state.bind_instance(DOCKER_INSTANCE, BUILD, docker_run.ctx.run_id)
    docker_run.ctx.config["require_released_builds"] = True
    summary = docker_run.run(["instance-image"], apply=False)
    assert not summary.ok
    assert any("not a released build" in e for e in summary.validation_errors)
    release(docker_run.ctx, DOCKER_IMAGE, BUILD)
    assert docker_run.run(["instance-image"], apply=False).ok
