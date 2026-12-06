# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""AWS parity for the sanctioned paths: the AWS runtime answers
the booted-image query, disposes of an AMI (deregister + snapshots) and
verifies a launched instance over SSM, so `dispose image` works for AMIs
and an AWS instance may be declared ephemeral.

AWS-only (specification 007, for T040): every case here proves the AWS
family's own implementation (EC2's describe/deregister answers, the AMI
path of `dispose image`, verification and sessions over SSM, the AWS
instance root's ephemeral wording) and goes to the AWS family's
repository with it. The core rules these once showed through AWS are
proven on docker: the launch script's completion marker and `userdata`
in ``tests/test_user_data_completion_marker.py``, `restamp` in
``tests/test_restamp.py``, the ephemeral rule in ``tests/test_ephemeral.py``.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.harness import FixtureRun, copy_config


class FakeEC2:
    def __init__(self) -> None:
        self.instances = {"test2": {"InstanceId": "i-1", "ImageId": "ami-dask-1"}}
        self.images = {"ami-old": {"ImageId": "ami-old", "BlockDeviceMappings": [
            {"Ebs": {"SnapshotId": "snap-1"}}, {"Ebs": {"SnapshotId": "snap-2"}}, {"VirtualName": "ephemeral0"}]}}
        self.deregistered: list[str] = []
        self.deleted_snapshots: list[str] = []

    def describe_instances(self, Filters):
        name = next(f["Values"][0] for f in Filters if f["Name"] == "tag:Name")
        inst = self.instances.get(name)
        return {"Reservations": [{"Instances": [inst]}] if inst else []}

    def describe_images(self, ImageIds):
        return {"Images": [self.images[i] for i in ImageIds if i in self.images]}

    def deregister_image(self, ImageId):
        self.deregistered.append(ImageId)

    def delete_snapshot(self, SnapshotId):
        self.deleted_snapshots.append(SnapshotId)


@pytest.fixture
def aws(tmp_path: Path, monkeypatch):
    from cs_image_system.aws_runtime import aws_utils
    ec2 = FakeEC2()
    monkeypatch.setattr(aws_utils, "ec2_client", lambda cfg: ec2)
    run = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path), dry_run=False)
    try:
        yield run, ec2
    finally:
        run.restore_cwd()


def test_aws_boot_image_query(aws):
    run, ec2 = aws
    rtb = run.ctx.runtime_builders["aws-east2-runtime"]
    assert rtb.can_query_instance_boot_image()
    assert rtb.query_instance_boot_image("test2") == "ami-dask-1"
    assert rtb.query_instance_boot_image("nobody") is None


def test_aws_dispose_deregisters_and_deletes_snapshots(aws):
    run, ec2 = aws
    rtb = run.ctx.runtime_builders["aws-east2-runtime"]
    assert rtb.dispose_image("ami-old") is True
    assert ec2.deregistered == ["ami-old"] and ec2.deleted_snapshots == ["snap-1", "snap-2"]
    assert rtb.dispose_image("ami-gone") is False            # already gone: record still dropped by the caller


def test_dispose_image_command_now_works_for_amis(aws):
    from cs_image_system.engine.commands.dispose import dispose_images
    run, ec2 = aws
    ms = run.ctx.meta_state
    ms.add_build({"build_id": "ami-old", "series": "imgfile-basic-dask", "runtime": "aws-east2-runtime",
                  "name": "old", "parent": "vendor", "run": "r0"})
    results = dispose_images(run.ctx, ["ami-old"])
    assert [r.build_id for r in results] == ["ami-old"] and results[0].deleted is True
    assert ms.build("ami-old") is None and ec2.deregistered == ["ami-old"]


def test_aws_verification_over_ssm(aws, monkeypatch):
    from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder
    run, ec2 = aws
    rtb = run.ctx.runtime_builders["aws-east2-runtime"]
    monkeypatch.setattr("time.sleep", lambda s: None)
    monkeypatch.setattr(AwsCloudBuilder, "run_session_command",
                        lambda self, name, script, timeout=300: (0, "LAUNCH_APPLIED\n1\n"))
    result = rtb.verify_instance("test2", expected_build="ami-dask-1", expect_mounts=1, timeout=1)
    assert result["ok"] and {c["name"]: c["ok"] for c in result["checks"]} == {
        "startup scripts": True, "booted image": True, "data disks mounted": True}
    monkeypatch.setattr(AwsCloudBuilder, "run_session_command",
                        lambda self, name, script, timeout=300: (0, "LAUNCH_APPLIED\n0\n"))
    result = rtb.verify_instance("test2", expected_build="ami-other", expect_mounts=1, timeout=1)
    assert not result["ok"]
    assert {c["name"]: c["ok"] for c in result["checks"]} == {
        "startup scripts": True, "booted image": False, "data disks mounted": False}
    monkeypatch.setattr(AwsCloudBuilder, "run_session_command",
                        lambda self, name, script, timeout=300: (1, "TargetNotConnected"))
    result = rtb.verify_instance("test2", expected_build="ami-dask-1", timeout=0)
    assert not result["ok"] and "no completion marker" in result["checks"][0]["detail"]


def test_an_aws_instance_may_be_ephemeral(tmp_path, monkeypatch):
    import yaml
    root = copy_config(tmp_path)
    p = root / "instances" / "instances.yaml"
    d = yaml.safe_load(p.read_text())
    for i in d["instances"]:
        if i["name"] == "test2":
            i["ephemeral"] = True
    p.write_text(yaml.safe_dump(d, sort_keys=False))
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        run.ctx.config["apply_instances"] = ["aws-east2-runtime"]
        summary = run.run(["instance-image"], apply=True, only=["none"])
        assert summary.ok, summary.error
        script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        assert "verify instance test2" in script and "-var=ephemeral_present=false" in script
        assert "--allow-destroy module.instance_test2" in script
    finally:
        run.restore_cwd()


def test_session_command_tolerates_the_invocation_race(aws, monkeypatch):
    """SSM's GetCommandInvocation raises InvocationDoesNotExist for a moment
    after SendCommand returns; the poll keeps waiting instead of failing
    (found live: the unmount had run on the instance, no receipt was written)."""
    from cs_image_system.aws_runtime import aws_utils
    run, ec2 = aws

    class Err(Exception):
        def __init__(self, code):
            super().__init__(code)
            self.response = {"Error": {"Code": code}}

    class FakeSSM:
        def __init__(self):
            self.polls = 0

        def send_command(self, **kw):
            return {"Command": {"CommandId": "cmd-1"}}

        def get_command_invocation(self, **kw):
            self.polls += 1
            if self.polls < 3:
                raise Err("InvocationDoesNotExist")
            return {"Status": "Success", "StandardOutputContent": "unmounted: /mnt/x\n", "StandardErrorContent": ""}
    ssm = FakeSSM()
    monkeypatch.setattr(aws_utils, "aws_client", lambda service, cfg: ssm)
    monkeypatch.setattr("time.sleep", lambda s: None)
    rtb = run.ctx.runtime_builders["aws-east2-runtime"]
    rc, out = rtb.run_session_command("test2", "true", timeout=30)
    assert (rc, out) == (0, "unmounted: /mnt/x\n") and ssm.polls == 3
    # any other client error still raises
    ssm.polls = -100
    ssm.get_command_invocation = lambda **kw: (_ for _ in ()).throw(Err("AccessDeniedException"))
    with pytest.raises(Err):
        rtb.run_session_command("test2", "true", timeout=30)
