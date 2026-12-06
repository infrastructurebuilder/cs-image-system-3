# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A runtime's facts and its emptiness, where the docker runtime cannot
show them (specification 007, T016): proven on the test kit's doubles in
the core fixture, with no provider installed.

`runtime describe` reads the facts a cloud runtime declares (its region and
zone) from the configuration, as it read the AWS runtime's account and
region; `empty --runtime` subtracts the declared storages' cloud names from
the runtime's inventory, buckets included (a docker runtime has no
bucket); a runtime without an inventory refuses. The rest of these files'
cases run on docker in ``tests/test_runtime_facts.py``.

The core fixture declares the cloud double ``aloft`` (a disk ``aloft_data``
and a bucket ``aloft_bucket``, the machine ``aloft-one`` of
``imgfile-aloft``) beside the container double ``here``. The cloud double
lists no inventory of its own, so the emptiness case answers the inventory
it would list, as the AWS case it replaces did.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"

RUNTIME, CONTAINER = "aloft", "here"
DATA, OBJECTS, MACHINE = "aloft_data", "aloft_bucket", "aloft-one"
OS_BUILDER, IMAGE = "base-aloft-10", "imgfile-aloft"


@pytest.fixture
def run(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """The core fixture, loaded with both doubles registered."""
    r = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE,
                stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
    try:
        yield r
    finally:
        r.restore_cwd()


def test_describe_reads_a_cloud_runtimes_declared_facts(run):
    from cs_image_system.engine.commands.runtime_facts import describe_runtime
    facts = describe_runtime(run.ctx, RUNTIME)
    assert facts["region"] == "double-east" and facts["zone"] == "double-east-a"
    assert facts["default_machine_type"] == "medium"
    assert facts["images"] == [OS_BUILDER, IMAGE]
    assert facts["storages"][DATA]["cloud_name"] == DATA
    assert facts["storages"][OBJECTS]["cloud_name"] == OBJECTS                 # a bucket, by its bucket name
    assert facts["instances"] == [MACHINE] and facts["ephemeral"] is False
    with pytest.raises(ValueError, match="unknown runtime"):
        describe_runtime(run.ctx, "nowhere")


def test_emptiness_subtracts_the_declared_buckets(run, monkeypatch):
    """The subtraction is the core's; the inventory is the runtime's, and the
    cloud double lists none of its own (the next test), so the inventory it
    would answer is given here: buckets alone, the one kind a docker
    runtime cannot hold. Instances, images (a released build among them)
    and disks are read from docker's own inventory in
    ``tests/test_runtime_facts.py`` and ``tests/test_post_bake_tests.py``."""
    from cs_image_system.engine.commands.runtime_facts import emptiness
    monkeypatch.setattr(cloud_double.CloudDouble, "inventory", lambda self: {
        "instances": [], "images": [], "disks": [], "buckets": [OBJECTS]}, raising=False)
    result = emptiness(run.ctx, RUNTIME)
    assert result["empty"] and result["declared_storages"] == [OBJECTS, DATA]
    monkeypatch.setattr(cloud_double.CloudDouble, "inventory", lambda self: {
        "instances": [], "images": [], "disks": [], "buckets": [OBJECTS, "stray-bucket"]}, raising=False)
    result = emptiness(run.ctx, RUNTIME)
    assert not result["empty"]
    assert result["leftovers"] == {"instances": [], "images": [], "disks": [], "buckets": ["stray-bucket"]}


@pytest.mark.parametrize("runtime", [CONTAINER, RUNTIME])
def test_a_runtime_without_an_inventory_refuses(run, runtime):
    from cs_image_system.engine.commands.runtime_facts import emptiness
    with pytest.raises(NotImplementedError, match="cannot list its inventory"):
        emptiness(run.ctx, runtime)


# ------------------------------------------------ the storage types of a runtime alone, a list partly filtered

def _second_cloud_with_a_bucket_alone(root: Path) -> None:
    """A second cloud runtime ``aloft-2`` that holds a bucket root and no disk
    root, so the base's ``[bucket, disk]`` narrows to ``[bucket]`` there."""
    import yaml
    path = root / "cfg" / "cloud-double-2.yml"
    path.write_text(yaml.safe_dump({
        "runtime_builders": [{"name": SECOND, "type": cloud_double.CLOUD, "is_default": False,
                              "region": "double-east", "zone": "double-east-b",
                              "state_configuration": "local-dev", "session_mechanism": "double-session",
                              "default_machine_type": "medium", "default_image_builder": "pckr-aloft"}],
        "storage_builders": [{"name": "aloft-bucket-2", "type": roots_testing.BUCKET, "runtime": SECOND,
                              "executable": "tofu"}],
    }, sort_keys=False))


SECOND = "aloft-2"


def test_a_bake_stamps_and_fingerprints_the_storage_types_of_its_runtime_alone(tmp_path, monkeypatch):
    """A base's declared storage types narrow, per runtime, to the types a
    storage root on that runtime serves, a list partly filtered as well as
    wholly: ``[bucket, disk]`` is both on ``aloft``, ``bucket`` alone on
    ``aloft-2`` and none on ``here``; a type another runtime serves moves no
    fingerprint of a runtime that lacks it (the AWS runtime proved this with
    ``[ebs, efs, s3, volume]`` before; spec 007)."""
    from cs_image_system.base.capabilities import declared_capabilities, effective_capabilities
    from cs_image_system.base.lineage import BaseImageRef, capability_stamp, input_fingerprint
    root = kit.copy_fixture(FIXTURE, tmp_path)
    _second_cloud_with_a_bucket_alone(root)
    r = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, config_root=root,
                stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
    try:
        ctx = r.ctx
        osb = ctx.os_builders[OS_BUILDER]
        osb.model.storage_types = ["bucket", "disk"]
        base = BaseImageRef(OS_BUILDER, osb.model)
        assert declared_capabilities(ctx, OS_BUILDER)["storage_types"] == ["bucket", "disk"]
        assert declared_capabilities(ctx, OS_BUILDER, RUNTIME)["storage_types"] == ["bucket", "disk"]
        assert declared_capabilities(ctx, OS_BUILDER, SECOND)["storage_types"] == ["bucket"]
        assert declared_capabilities(ctx, OS_BUILDER, CONTAINER)["storage_types"] == []
        assert capability_stamp(ctx, base, RUNTIME)["storage_types"] == ["bucket", "disk"]
        assert capability_stamp(ctx, base, SECOND)["storage_types"] == ["bucket"]
        # the declaration path of an instance image's effective capabilities is per runtime too
        img = ctx.images_map[IMAGE]
        caps = effective_capabilities(ctx, img, SECOND)
        assert caps is not None and caps.source == "declaration" and caps.storage_types == ["bucket"]
        whole = effective_capabilities(ctx, img)                                          # no runtime: as declared
        assert whole is not None and whole.storage_types == ["bucket", "disk"]
        # a type only the other runtime serves, dropped, moves no fingerprint of the runtime that lacks it
        before_second = input_fingerprint(ctx, base, SECOND)
        before_first = input_fingerprint(ctx, base, RUNTIME)
        osb.model.storage_types = ["bucket"]                                   # disk dropped
        base = BaseImageRef(OS_BUILDER, osb.model)
        assert input_fingerprint(ctx, base, SECOND) == before_second
        assert input_fingerprint(ctx, base, RUNTIME) != before_first
        osb.model.storage_types = ["disk"]                                     # bucket dropped instead
        base = BaseImageRef(OS_BUILDER, osb.model)
        assert input_fingerprint(ctx, base, SECOND) != before_second
    finally:
        r.restore_cwd()
