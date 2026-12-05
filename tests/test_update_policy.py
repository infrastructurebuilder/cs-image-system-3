# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A base image declares an update POLICY (none | security | packages |
full, with packages/exclude/pin); the OS plugin realizes it per family;
the bake records a package manifest; lineage carries the policy;
``auto_update`` stays an alias for ``full``; instance images never update;
a bare policy name is refused.

Shown on the fixture's docker base ``rh10-container`` (EL10, baked by
``pckr-docker`` on ``docker-fixture``; specification 007): the test's copy
gives it the package ``openssl`` to update, and where a second base is
needed (one that declares no update, one whose policy is incomplete) the
copy declares a docker base beside it.

History: EXPLORE "More Targeted Updates?", stage 63 dead-code item 4.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml
from harness import (
    DOCKER_BASE,
    DOCKER_IMAGE_BUILDER,
    FixtureRun,
    copy_config,
    declare_docker_base,
    docker_id,
    docker_manifest,
)

BASE_BUILD = Path("base-image/pckr-docker/image-generation/block-000/pckr-docker-image-generation-block-000-build.pkr.hcl")
#: a docker base the copy declares beside rh10-container
OTHER_BASE = "deb-container"


def _set_update(root: Path, base: str, **fields) -> None:
    """Change the OS builder ``base``'s fields in the copy at ``root`` (a value of None drops the key)."""
    p = root / "cfg" / "os-builders.yml"
    d = yaml.safe_load(p.read_text())
    for osb in d["os_builders"]:
        if osb["name"] == base:
            for k, v in fields.items():
                if v is None:
                    osb.pop(k, None)
                else:
                    osb[k] = v
    p.write_text(yaml.safe_dump(d, sort_keys=False))


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    """The docker base with a security policy, a package to update and an exclusion."""
    root = copy_config(tmp_path)
    _set_update(root, DOCKER_BASE, update={"policy": "security", "packages": ["openssl"], "exclude": ["kernel*"]})
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    yield run
    run.restore_cwd()


def _update_block(build: str, image: str) -> str:
    start = build.index(f"# OS update for base image {image}")
    end = build.index("\n  }", start)          # the provisioner's closing brace
    return build[start:end]


def test_security_policy_with_packages_and_exclude_on_rhel(fixture_run):
    assert fixture_run.run(["base-image"], apply=False).ok
    build = (fixture_run.generated / BASE_BUILD).read_text()
    blk = _update_block(build, DOCKER_BASE)
    assert "policy=security" in blk and "packages=['openssl']" in blk and "exclude=['kernel*']" in blk
    assert "subscription-manager repos --enable='rhel-10-for-x86_64-baseos-rpms'" in blk   # EL10
    assert "sudo dnf -y update --security --exclude=kernel*" in blk
    # finding 42: the targeted-package update is guarded by check-update so
    # dnf5 (EL10) does not fail the bake when the package is already current
    assert "sudo dnf -q check-update --exclude=kernel* openssl" in blk
    assert "sudo dnf -y update --exclude=kernel* openssl" in blk
    assert 'if [ \\"$rc\\" -eq 100 ]' in blk     # quotes HCL-escaped in the emitted inline
    assert "dnf -y upgrade" not in blk and "autoremove" not in blk         # not a full update
    assert "/var/lib/csis/packages.txt" in blk                            # package manifest recorded


def test_auto_update_is_an_alias_for_full(tmp_path, monkeypatch):
    # the shared fixture does not use auto_update: mutate a copy; beside it, a docker base that declares no update
    root = copy_config(tmp_path)
    _set_update(root, DOCKER_BASE, update=None, auto_update=True)
    declare_docker_base(root, OTHER_BASE)
    fixture_run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        assert fixture_run.run(["base-image"], apply=False).ok
        build = (fixture_run.generated / BASE_BUILD).read_text()
        _assert_alias_full(build)
    finally:
        fixture_run.restore_cwd()


def _assert_alias_full(build: str) -> None:
    blk = _update_block(build, DOCKER_BASE)
    assert "policy=full" in blk
    # single upgrade pass with one RHUI retry: update was a
    # redundant alias of upgrade and RHUI cache flips need the second try
    assert "sudo dnf -y upgrade || { sudo dnf clean all; sudo dnf -y upgrade; }" in blk and "sudo dnf -y autoremove" in blk
    assert "rhel-10-for-x86_64-baseos-rpms" in blk
    # the second docker base declares nothing: baked in the same build, with no update block at all
    assert f"docker.{OTHER_BASE}" in build
    assert f"OS update for base image {OTHER_BASE}" not in build


def test_apt_family_realizes_every_policy():
    from cs_image_system.base.models.update_policy import UpdatePolicy
    from cs_image_system.default_os_plugin.apt_type import AptOsBuilderModel
    m = AptOsBuilderModel.__new__(AptOsBuilderModel)
    sec = AptOsBuilderModel.commands_for_policy(m, UpdatePolicy.from_config({"policy": "security", "exclude": ["linux-image*"]}))
    assert "sudo apt-mark hold 'linux-image*'" in sec[1]
    assert any("security" in c and "--only-upgrade" in c for c in sec)
    assert sec[-1] == "sudo apt-mark unhold 'linux-image*'"
    pkgs = AptOsBuilderModel.commands_for_policy(m, UpdatePolicy.from_config({"policy": "packages", "packages": ["curl"], "pin": {"openssl": "3.0.2-0ubuntu1"}}))
    # every apt command waits for the dpkg lock
    assert "sudo apt-get -o DPkg::Lock::Timeout=600 install -y --only-upgrade curl" in pkgs
    assert ("sudo apt-get -o DPkg::Lock::Timeout=600 install -y --allow-downgrades 'openssl=3.0.2-0ubuntu1' "
            "&& sudo apt-mark hold 'openssl'") in pkgs
    assert AptOsBuilderModel.commands_for_policy(m, UpdatePolicy.from_config(None)) == []


def test_dnf_pins_use_versionlock():
    from cs_image_system.base.models.update_policy import UpdatePolicy
    from cs_image_system.default_os_plugin.dnf_type import DnfOsBuilderModel
    m = DnfOsBuilderModel.__new__(DnfOsBuilderModel)
    cmds = DnfOsBuilderModel.commands_for_policy(m, UpdatePolicy.from_config({"policy": "none", "pin": {"glibc": "2.28-236.el8"}}))
    assert any("versionlock" in c for c in cmds)
    assert "sudo dnf -y install 'glibc-2.28-236.el8' && sudo dnf versionlock add 'glibc-2.28-236.el8'" in cmds
    assert not any("dnf -y update" in c for c in cmds)


def test_policy_validation_is_a_hard_failure(tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    _set_update(root, DOCKER_BASE, update={"policy": "yolo", "packages": ["kernel"], "exclude": ["kernel"]})
    declare_docker_base(root, OTHER_BASE, update={"policy": "packages"})
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        summary = run.run(["base-image"], apply=False)
        assert not summary.ok
        errs = "\n".join(summary.validation_errors)
        assert "'yolo'" in errs
        assert "['kernel']" in errs
        assert "update.packages" in errs
    finally:
        run.restore_cwd()


def test_lineage_carries_the_policy_and_fingerprint_changes_with_it(fixture_run):
    from cs_image_system.base.lineage import input_fingerprint
    assert fixture_run.run(["base-image"], apply=False).ok
    ctx = fixture_run.ctx
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    built = docker_id("build rh10-container base")
    docker_manifest(fixture_run, "base-image", {DOCKER_BASE: built}, run_uuid="u")
    ctx.current_lifecycle = Lifecycle.BASE_IMAGE
    ctx.image_builders[DOCKER_IMAGE_BUILDER].post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    ctx.current_lifecycle = None
    build = next(b for b in yaml.safe_load((fixture_run.meta_state / "lineage.yaml").read_text())["builds"]
                 if b["build_id"] == built)
    assert build["update"] == {"policy": "security", "packages": ["openssl"], "exclude": ["kernel*"], "pin": {}}
    base = next(i for i in ctx.image_builders[DOCKER_IMAGE_BUILDER].get_images(os_builder=True)
                if i.get_name() == DOCKER_BASE)
    before = input_fingerprint(ctx, base)
    ctx.os_builders[DOCKER_BASE].model.update = {"policy": "full"}
    assert input_fingerprint(ctx, base) != before


def test_a_bare_update_policy_name_stays_refused():
    from cs_image_system.base.models.update_policy import UpdatePolicy
    with pytest.raises(ValueError, match="must be a mapping"):
        UpdatePolicy.from_config("none")
