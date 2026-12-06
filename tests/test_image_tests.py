# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""In-bake image tests.

* every image's bake ends with a verification provisioner: capability
  checks derived from the plugins that baked them, the admin user and the
  image's declared ``tests:``; a failing assertion fails the bake;
* the ``tests:`` spec is validated; lineage records the assertion count
  per build.

The release half (marking a tested build) is tests/test_release_lifecycle.py.

Shown on docker (specification 007): the fixture's base ``rh10-container``
and instance image ``imgfile-container`` (``pxgroup``), baked by
``pckr-docker``; the test's copy gives the base a declared package test
and declares beside them a docker image owned by ``coops`` with that
group's declared tests, and, where two bases are compared, a docker base
that declares no identity type. The prerequisites a base image's storage
types declare (docker volumes declare none) are shown on the cloud double
in ``packages/system/tests/test_cloud_double_in_bake_prerequisites.py``. The case that
checks AWS's own prerequisite lines is AWS-only (for T040).

History: EXPLORE "Automated Testing for Image Builds".
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from harness import (
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    FixtureRun,
    copy_config,
    declare_docker_base,
    declare_docker_image,
    docker_id,
    docker_manifest,
)

BASE_BUILD = Path("base-image/pckr-docker/image-generation/block-000/pckr-docker-image-generation-block-000-build.pkr.hcl")
INST_BUILD = Path("instance-image/pckr-docker/image-generation/block-000/pckr-docker-image-generation-block-000-build.pkr.hcl")
#: the AWS family's bake (the AWS-only case)
AWS_BASE_BUILD = Path("base-image/pckr-ebs-ans/image-generation/block-000/pckr-ebs-ans-image-generation-block-000-build.pkr.hcl")
#: a docker image the copy declares, owned by coops (gid 3102), with that image's declared tests
COOPS_IMAGE = "imgfile-container-coops"
#: a docker base the copy declares with no identity type
BARE_BASE = "bare-container"


def _docker_tree(root: Path) -> None:
    """The copy's docker additions: a declared package test on the base, and the coops image."""
    p = root / "cfg" / "os-builders.yml"
    data = yaml.safe_load(p.read_text())
    base = next(o for o in data["os_builders"] if o["name"] == DOCKER_BASE)
    base.setdefault("tests", {})["packages"] = ["nfs-utils"]
    p.write_text(yaml.safe_dump(data, sort_keys=False))
    declare_docker_image(root, COOPS_IMAGE, group="coops", tests={
        "commands": [{"run": "git --version", "contains": "git version"}], "packages": ["git"],
        "users": ["csisadmin"]})


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    _docker_tree(root)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    yield run
    run.restore_cwd()


def _section(build: str, label: str) -> str:
    """The verify provisioner block for one source."""
    key = f"in-bake verification for {label}"
    start = build.index(key)
    end = build.find("  # ", start + len(key))
    return build[start:end if end > 0 else None]


def test_base_image_bake_ends_with_verification_of_its_admin_tools_and_declared_tests(fixture_run):
    assert fixture_run.run(["base-image"], apply=False).ok
    build = (fixture_run.generated / BASE_BUILD).read_text()
    sect = _section(build, f"base image {DOCKER_BASE}")
    assert '"set -e",' in sect
    assert "id -u csisadmin" in sect and "authorized_keys" in sect
    # the fixture's admin key is encrypted, so the emission carries
    # the ciphertext and the key body is taken in the shell, after materialize
    assert "ENC[age:" in sect and "awk '{print $2}'" in sect          # key body verified
    assert "AAAAC3NzaC1lZDI1NTE5AAAAIPlaceholderKey" not in sect
    assert "command -v groupadd >/dev/null" in sect                  # the declared posix type's tools
    assert "rpm -q nfs-utils" in sect                                 # the declared tests
    # verification is the LAST provisioner for that source
    only = f'only   = ["docker.{DOCKER_BASE}"]'
    assert build.rindex(only) == sect.index(only) + build.index(f"in-bake verification for base image {DOCKER_BASE}")


def test_base_image_bake_ends_with_capability_verification(tmp_path, monkeypatch):
    """AWS-only (specification 007, for T040): the prerequisite checks of
    AWS's storage types (the EFS mount helper, the AWS command line) in the
    AWS base image's verification. The core's shape is shown on docker
    above; a storage type's prerequisites in the verification, on the cloud
    double (``packages/system/tests/test_cloud_double_in_bake_prerequisites.py``)."""
    fixture_run = FixtureRun(tmp_path, monkeypatch)
    try:
        assert fixture_run.run(["base-image"], apply=False).ok
        build = (fixture_run.generated / AWS_BASE_BUILD).read_text()
    finally:
        fixture_run.restore_cwd()
    sect = _section(build, "base image basic-rh-10")
    assert '"set -e",' in sect
    assert "id -u csisadmin" in sect and "authorized_keys" in sect
    # the fixture's admin key is encrypted, so the emission carries
    # the ciphertext and the key body is taken in the shell, after materialize
    assert "ENC[age:" in sect and "awk '{print $2}'" in sect          # key body verified
    assert "AAAAC3NzaC1lZDI1NTE5AAAAIPlaceholderKey" not in sect
    assert "command -v groupadd >/dev/null" in sect                  # the declared posix type's tools
    assert "mount.efs" in sect and "command -v aws" in sect
    assert "rpm -q nfs-utils" in sect                                 # the fixture's declared tests
    # verification is the LAST provisioner for that source
    assert build.rindex('only   = ["amazon-ebs.basic-rh-10"]') == sect.index('only   = ["amazon-ebs.basic-rh-10"]') + build.index("in-bake verification for base image basic-rh-10")


def test_instance_image_bake_verifies_activation_and_declared_tests(fixture_run):
    assert fixture_run.run(["instance-image"], apply=False).ok
    build = (fixture_run.generated / INST_BUILD).read_text()
    sect = _section(build, f"instance image {COOPS_IMAGE}")
    assert "test \\\"$(getent group coops | cut -d: -f3)\\\" = '3102'" in sect   # coops, a posix group
    assert "( git --version ) 2>&1 | grep -q -- 'git version'" in sect
    # the package assertion is still dpkg-guarded, but it must also
    # be able to STOP the bake: the `|| { ... }` form it used to have could not,
    # and this assertion once pinned that form as correct
    assert "rpm -q git" in sect and "dpkg -s git" in sect
    assert "exit 1" in sect, "a package assertion that cannot fail the bake is not an assertion"
    assert "id -u csisadmin" in sect
    assert build.index("groupadd -g 3102 coops") < build.index(f"in-bake verification for instance image {COOPS_IMAGE}")


def test_a_base_image_declaring_posix_verifies_its_tools_in_the_bake(tmp_path, monkeypatch):
    """The capability checks come from the plugin of each declared type:
    rh10-container declares posix, so its verification proves the shadow
    tools and sudo, and it is still the last provisioner for that source.
    Every docker base of the fixture declares posix, so a copy declares a
    second docker base that declares none: its verification has no posix
    check."""
    root = copy_config(tmp_path)
    declare_docker_base(root, BARE_BASE, identity_types=())
    fixture_run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        assert fixture_run.run(["base-image"], apply=False).ok
        build = (fixture_run.generated / BASE_BUILD).read_text()
    finally:
        fixture_run.restore_cwd()
    sect = _section(build, f"base image {DOCKER_BASE}")
    assert '"set -e",' in sect and "id -u csisadmin" in sect
    for tool in ("groupadd", "useradd", "gpasswd", "visudo"):
        assert f"command -v {tool} >/dev/null" in sect, tool
    assert "command -v visudo" not in _section(build, f"base image {BARE_BASE}"), f"{BARE_BASE} declares no posix"
    only = f'only   = ["docker.{DOCKER_BASE}"]'
    assert build.rindex(only) == sect.index(only) + build.index(f"in-bake verification for base image {DOCKER_BASE}")


def test_an_instance_image_of_a_posix_group_verifies_its_activation(fixture_run):
    """imgfile-container belongs to pxgroup: its verification proves the group
    stands with its declared gid, after the bake made it."""
    assert fixture_run.run(["instance-image"], apply=False).ok
    build = (fixture_run.generated / INST_BUILD).read_text()
    sect = _section(build, f"instance image {DOCKER_IMAGE}")
    assert '"set -e",' in sect
    assert "test \\\"$(getent group pxgroup | cut -d: -f3)\\\" = '3101'" in sect
    assert build.index("groupadd -g 3101 pxgroup") < build.index(f"in-bake verification for instance image {DOCKER_IMAGE}")


def test_tests_spec_is_validated(tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    p = root / "images" / "image5.yaml"
    data = yaml.safe_load(p.read_text())
    next(i for i in data["images"] if i["name"] == DOCKER_IMAGE)["tests"] = {"ports": [22], "files": [{"mode": "0644"}]}
    p.write_text(yaml.safe_dump(data, sort_keys=False))
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        summary = run.run(["instance-image"], apply=False)
        assert not summary.ok
        errs = "\n".join(summary.validation_errors)
        assert "['ports']" in errs and "path" in errs
    finally:
        run.restore_cwd()


def _bake(fixture_run, lifecycle, builds):
    """The docker bake's manifest (each image's committed id), read by pckr-docker as a finished bake reads it."""
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    docker_manifest(fixture_run, lifecycle, builds, run_uuid="u")
    fixture_run.ctx.current_lifecycle = Lifecycle(lifecycle)
    fixture_run.ctx.image_builders[DOCKER_IMAGE_BUILDER].post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    fixture_run.ctx.current_lifecycle = None


def test_lineage_records_assertion_counts(fixture_run):
    base, coops = docker_id("build rh10-container"), docker_id("build imgfile-container-coops")
    assert fixture_run.run(["base-image", "instance-image"], apply=False).ok
    _bake(fixture_run, "base-image", {DOCKER_BASE: base})
    _bake(fixture_run, "instance-image", {COOPS_IMAGE: coops})
    builds = {b["build_id"]: b for b in yaml.safe_load((fixture_run.meta_state / "lineage.yaml").read_text())["builds"]}
    assert builds[base]["tests"]["in_bake"] is True
    assert builds[base]["tests"]["assertions"] >= 8
    assert builds[coops]["tests"]["assertions"] >= 4      # coops's gid, git twice, the admin user
