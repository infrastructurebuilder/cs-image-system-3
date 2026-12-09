# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The in-bake verification of a base image proves the prerequisites of
the storage types it declares, shown on the test kit's cloud double with no
provider installed (specification 007, research R6: "base-image
prerequisites a storage type declares", which docker volumes do not have).

This is the storage half of ``tests/test_image_tests.py``'s
``test_base_image_bake_ends_with_capability_verification``, which showed
it through AWS's storage types (the EFS mount helper and the AWS command
line); its core shape is shown there on docker. Here the double's base
image ``base-aloft-10`` declares, in the test's copy of the core fixture, a
mount-helper store (the share root of ``cs_image_system.tofu_roots.testing``)
beside the fixture's disk and bucket (whose prerequisite is the double's
command line): its verification checks both, under ``set -e``, beside the
admin user and the POSIX tools, and it is the last provisioner of that
source.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
RUNTIME, OS_BUILDER, IMAGE_BUILDER = "aloft", "base-aloft-10", "pckr-aloft"
CFG = Path("cfg") / "cloud-double.yml"
STORAGES = Path("storages") / "cloud-double.yaml"
SHARE_BUILDER, SHARE = "aloft-share", "aloft_share"
BASE_BUILD = Path("base-image") / IMAGE_BUILDER / "image-generation" / "block-000" / (
    f"{IMAGE_BUILDER}-image-generation-block-000-build.pkr.hcl")


def _edit(root: Path, rel: Path, fn: Callable[[Any], Any]) -> None:
    path = root / rel
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _declare_share(root: Path) -> None:
    """The double's mount-helper store: its root, a share of it, and the
    storage type on the double's base image."""
    _edit(root, CFG, lambda doc: doc["storage_builders"].append(
        {"name": SHARE_BUILDER, "type": roots_testing.SHARE, "runtime": RUNTIME, "executable": "tofu"}))
    _edit(root, CFG, lambda doc: next(o for o in doc["os_builders"] if o["name"] == OS_BUILDER)[
        "storage_types"].append("share"))
    _edit(root, STORAGES, lambda doc: doc["storages"].append(
        {"name": SHARE, "type": SHARE_BUILDER, "runtime": RUNTIME, "mount_point": "/mnt/share",
         "groups": ["pxgroup"]}))


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = kit.copy_fixture(FIXTURE, tmp_path, "config")
    _declare_share(root)
    r = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, config_root=root,
                stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
    try:
        yield r
    finally:
        r.restore_cwd()


def _section(build: str, label: str) -> str:
    """The verify provisioner block for one source."""
    key = f"in-bake verification for {label}"
    start = build.index(key)
    end = build.find("  # ", start + len(key))
    return build[start:end if end > 0 else None]


def test_base_image_verification_checks_the_prerequisites_of_its_storage_types(run):
    summary = run.run(["base-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    build = (run.generated / BASE_BUILD).read_text()
    sect = _section(build, f"base image {OS_BUILDER}")
    assert '"set -e",' in sect
    assert "id -u csisadmin" in sect and "authorized_keys" in sect
    # the fixture's admin key is encrypted, so the emission carries
    # the ciphertext and the key body is taken in the shell, after materialize
    assert "ENC[age:" in sect and "awk '{print $2}'" in sect          # key body verified
    assert "AAAAC3NzaC1lZDI1NTE5AAAAIPlaceholderKey" not in sect
    assert "command -v groupadd >/dev/null" in sect                  # the declared posix type's tools
    # the declared storage types' prerequisites: the share's mount helper, the bucket's command line
    assert f"mount.{roots_testing.SHARE}" in sect and f"command -v {roots_testing.CLI}" in sect
    for name in (SHARE_BUILDER, "aloft-bucket", "aloft-disk"):
        for line in run.ctx.storage_builders[name].verify_commands("alma-linux"):
            assert line in sect, line
    # verification is the LAST provisioner for that source
    only = f'only   = ["null.{OS_BUILDER}"]'
    assert build.rindex(only) == sect.index(only) + build.index(f"in-bake verification for base image {OS_BUILDER}")
