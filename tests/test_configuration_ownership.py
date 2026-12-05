# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Everything the system makes carries its configuration's id, and the
inventories count this configuration's alone.

Two configurations in one project or account once each saw the other's
storages as leftovers (``cloud-empty``) or as foreign (``state query``),
and a declared storage's volume or a machine was found by its Name across
the whole account. Every module call tags or labels its thing
``csis_config``; a lookup by name takes ours or an unlabelled one and never
another configuration's; the emptiness check leaves another's alone and
says so; ``lineage relabel`` gives the id to what stands without it.

The core's cases run on the docker family (``docker-volume``'s volume
and ``docker-fixture``'s container, over an in-process daemon). Relabelling
in place is what docker refuses (a label is fixed at creation): that case
is proven on the test kit's cloud double, in the core suite
(``packages/system/tests/test_cloud_double_storage_rules.py``, specification 007,
research R6).

AWS-only (specification 007, carried to the AWS family by T040): the EBS,
S3 and EC2 lookups below are the AWS family's own; the docker cases and
the double prove the same core rule.

History: stage 93 (the walk's F47 and F53).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from tests.harness import (
    DOCKER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_STORAGE,
    DOCKER_STORAGE_BUILDER,
    FixtureRun,
    copy_config,
    docker_daemons,
    docker_id,
)

OURS = "cs-image-action-test"          # the fixture's top-level id
THEIRS = "cs-image-system-walk"
AWS = "aws-east2-runtime"


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path), dry_run=False)
    try:
        yield r
    finally:
        r.restore_cwd()


def _aws_tags(d: dict[str, str]) -> list[dict[str, str]]:
    return [{"Key": k, "Value": v} for k, v in d.items()]


def _rec(found: dict[str, Any] | None) -> dict[str, Any]:
    assert found is not None
    return found


# ------------------------------------------------------------ 1. everything carries the id

def test_every_storage_and_instance_module_call_carries_the_id(run):
    assert run.run(["storage", "instance-image"], apply=False).ok
    calls = [p for p in run.generated.rglob("*.tf") if "storage-generation" in str(p) or "instance-generation" in str(p)]
    assert calls
    missing = []
    for p in calls:
        text = p.read_text()
        if "module \"" in text and ("tags" in text or "labels" in text) and f'"csis_config" = "{OURS}"' not in text:
            missing.append(str(p.relative_to(run.generated)))
    assert not missing, missing
    # docker's volume root and container root are among the module calls checked, and carry the id as a label
    docker = {p.parent.parent.name: p.read_text() for p in calls
              if p.parent.parent.name in (DOCKER_STORAGE_BUILDER, DOCKER_INSTANCE_BUILDER) and 'module "' in p.read_text()}
    assert set(docker) == {DOCKER_STORAGE_BUILDER, DOCKER_INSTANCE_BUILDER}
    assert all("labels" in text and f'"csis_config" = "{OURS}"' in text for text in docker.values())


# ------------------------------------------------------------ 2. lookups take ours, never theirs

def _real_query_state(self):
    """A storage root's query over its own lookups (the harness stubs every
    root's ``query_state``)."""
    return {s.get_name(): {"present": (r := self._lookup(s)) is not None, "type": self.capability_type(), **(r or {})}
            for s in self.model._storages}


def test_a_volume_of_our_name_that_is_theirs_is_absent_and_noted(run, monkeypatch):
    from cs_image_system.engine import state_query as sq
    from cs_image_system.tf_docker_plugin.tf_docker_storage_builder import TofuDockerVolumeStorageBuilder
    daemon, _ = docker_daemons(monkeypatch)
    sb = run.ctx.storage_builders[DOCKER_STORAGE_BUILDER]
    storage = next(s for s in run.ctx.storages if s.get_name() == DOCKER_STORAGE)
    daemon.add_volume(DOCKER_STORAGE, {"csis_config": OURS})
    assert _rec(sb._lookup(storage))["id"] == DOCKER_STORAGE                  # ours
    daemon.add_volume(DOCKER_STORAGE, {"purpose": "data"})
    assert _rec(sb._lookup(storage))["id"] == DOCKER_STORAGE                  # unlabelled is still taken for ours
    daemon.add_volume(DOCKER_STORAGE, {"csis_config": THEIRS})
    assert sb._lookup(storage) == {"present": False, "elsewhere": THEIRS, "what": "a volume"}
    monkeypatch.setattr(TofuDockerVolumeStorageBuilder, "query_state", _real_query_state)
    report = sq.StateReport(run="r")
    found = sq.query_storages(run.ctx, report)
    assert found[DOCKER_STORAGE]["present"] is False
    assert any(n.startswith(f"storages/{DOCKER_STORAGE}") and THEIRS in n
               for n in report.notes), (report.notes, report.unavailable, found[DOCKER_STORAGE])
    del daemon.volumes[DOCKER_STORAGE]
    assert sb._lookup(storage) is None                                        # none of that name: absent


def test_docker_machine_lookups_skip_another_configurations_container(run, monkeypatch):
    from cs_image_system.base import power_state as ps
    daemon, _ = docker_daemons(monkeypatch)
    rtb = run.ctx.runtime_builders[DOCKER]
    daemon.launch(DOCKER_INSTANCE, docker_id("theirs"), labels={"csis_config": THEIRS})
    assert rtb.query_instance_boot_image(DOCKER_INSTANCE) is None           # theirs is not ours to read
    assert rtb.query_instance_power_state(DOCKER_INSTANCE) == ps.ABSENT
    assert rtb.instance_tags(DOCKER_INSTANCE) is None
    daemon.launch(DOCKER_INSTANCE, docker_id("legacy"), labels={"purpose": "proof"})
    assert rtb.query_instance_boot_image(DOCKER_INSTANCE) == docker_id("legacy")   # unlabelled: still ours
    assert rtb.instance_tags(DOCKER_INSTANCE) == {"purpose": "proof"}
    daemon.launch(DOCKER_INSTANCE, docker_id("ours"), labels={"csis_config": OURS})
    assert rtb.query_instance_boot_image(DOCKER_INSTANCE) == docker_id("ours")
    assert rtb.query_instance_power_state(DOCKER_INSTANCE) == ps.RUNNING


# AWS-only (T040): the three cases below are the AWS family's own lookups.

def test_an_ebs_volume_of_our_name_that_is_theirs_is_absent_and_noted(run, monkeypatch):
    from cs_image_system.aws_tofu_ebs_instance_plugin.tf_storage_builder import TofuEbsStorageBuilder
    from cs_image_system.engine import state_query as sq

    class FakeEC2:
        volumes: list[dict[str, Any]] = []

        def describe_volumes(self, Filters):
            name = next(f["Values"][0] for f in Filters if f["Name"] == "tag:Name")
            return {"Volumes": [v for v in self.volumes if dict((t["Key"], t["Value"]) for t in v["Tags"]).get("Name") == name]}

        def describe_snapshots(self, **kw):
            return {"Snapshots": []}

        def create_tags(self, Resources, Tags):
            self.tagged = (Resources, Tags)
    ec2 = FakeEC2()
    monkeypatch.setattr(TofuEbsStorageBuilder, "_aws_client", lambda self, service: ec2)
    sb = next(b for b in run.ctx.storage_builders.values() if isinstance(b, TofuEbsStorageBuilder))
    storage = next(s for s in sb.model._storages)
    name = storage.get_name()
    theirs = {"VolumeId": "vol-theirs", "State": "in-use", "Size": 100, "Tags": _aws_tags({"Name": name, "csis_config": THEIRS})}
    ours = {"VolumeId": "vol-ours", "State": "available", "Size": 100, "Tags": _aws_tags({"Name": name, "csis_config": OURS})}
    legacy = {"VolumeId": "vol-legacy", "State": "available", "Size": 100, "Tags": _aws_tags({"Name": name})}
    FakeEC2.volumes = [theirs, ours]
    assert _rec(sb._lookup(storage))["id"] == "vol-ours"                       # ours wins over theirs
    FakeEC2.volumes = [theirs, legacy]
    assert _rec(sb._lookup(storage))["id"] == "vol-legacy"                     # unlabelled is still taken for ours
    FakeEC2.volumes = [theirs]
    rec = sb._lookup(storage)
    assert rec == {"present": False, "elsewhere": THEIRS, "what": "an EBS volume"}
    # the harness stubs every storage builder's query_state; this one asks its lookups for real
    def real_query_state(self):
        return {s.get_name(): {"present": (r := self._lookup(s)) is not None, "type": self.capability_type(), **(r or {})}
                for s in self.model._storages}
    monkeypatch.setattr(TofuEbsStorageBuilder, "query_state", real_query_state)
    report = sq.StateReport(run="r")
    found = sq.query_storages(run.ctx, report)
    assert found[name]["present"] is False
    assert any(n.startswith(f"storages/{name}") and THEIRS in n
               for n in report.notes), (report.notes, report.unavailable, found[name])
    # relabel adds the id to a standing volume that lacks it
    FakeEC2.volumes = [legacy]
    assert sb.retag_storage(storage, {"csis_config": OURS}) is True
    assert ec2.tagged == (["vol-legacy"], [{"Key": "csis_config", "Value": OURS}])


def test_an_s3_bucket_of_our_name_that_is_theirs_is_absent(run, monkeypatch):
    from cs_image_system.aws_tofu_ebs_instance_plugin.tf_storage_builder import TofuS3StorageBuilder

    class FakeS3:
        tags: dict[str, str] = {}
        put: dict[str, Any] = {}

        def get_bucket_tagging(self, Bucket):
            return {"TagSet": _aws_tags(self.tags)}

        def get_bucket_lifecycle_configuration(self, Bucket):
            return {"Rules": []}

        def put_bucket_tagging(self, Bucket, Tagging):
            self.put = {Bucket: {t["Key"]: t["Value"] for t in Tagging["TagSet"]}}
    s3 = FakeS3()
    monkeypatch.setattr(TofuS3StorageBuilder, "_aws_client", lambda self, service: s3)
    sb = next(b for b in run.ctx.storage_builders.values() if isinstance(b, TofuS3StorageBuilder))
    storage = next(s for s in sb.model._storages)
    FakeS3.tags = {"csis_config": THEIRS}
    assert sb._lookup(storage) == {"present": False, "elsewhere": THEIRS, "what": "an S3 bucket"}
    FakeS3.tags = {"team": "x"}
    assert _rec(sb._lookup(storage))["state"] == "active"
    assert sb.retag_storage(storage, {"csis_config": OURS}) is True
    assert list(s3.put.values())[0] == {"team": "x", "csis_config": OURS}      # merged, never replaced


def test_aws_machine_lookups_skip_another_configurations_machine(run, monkeypatch):
    from cs_image_system.aws_runtime import aws_utils
    from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder

    class FakeEC2:
        instances: list[dict[str, Any]] = []

        def describe_instances(self, Filters):
            name = next(f["Values"][0] for f in Filters if f["Name"] == "tag:Name")
            found = [i for i in self.instances if dict((t["Key"], t["Value"]) for t in i["Tags"]).get("Name") == name]
            return {"Reservations": [{"Instances": found}] if found else []}

        def create_tags(self, Resources, Tags):
            self.tagged = (Resources, Tags)
    ec2 = FakeEC2()
    monkeypatch.setattr(aws_utils, "ec2_client", lambda cfg: ec2)
    rtb = run.ctx.runtime_builders[AWS]
    assert isinstance(rtb, AwsCloudBuilder)
    theirs = {"InstanceId": "i-theirs", "ImageId": "ami-theirs", "State": {"Name": "running"},
              "Tags": _aws_tags({"Name": "test2", "csis_config": THEIRS})}
    FakeEC2.instances = [theirs]
    assert rtb.query_instance_boot_image("test2") is None                 # theirs is not ours to read
    assert rtb.query_instance_power_state("test2") == "absent"
    assert rtb.running_instance_id("test2") is None
    legacy = {"InstanceId": "i-legacy", "ImageId": "ami-legacy", "State": {"Name": "running"}, "Tags": _aws_tags({"Name": "test2"})}
    FakeEC2.instances = [theirs, legacy]
    assert rtb.query_instance_boot_image("test2") == "ami-legacy"         # unlabelled: still ours
    assert rtb.instance_tags("test2") == {"Name": "test2"}
    assert rtb.retag_instance("test2", {"csis_config": OURS}) is True
    assert ec2.tagged == (["i-legacy"], [{"Key": "csis_config", "Value": OURS}])
