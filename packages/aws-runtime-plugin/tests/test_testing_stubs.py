# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The stubs the family ships for a stubbed test run
(``cs_image_system.aws_runtime.testing``) answer what they say they answer,
so a suite that runs the family beside other providers, or the family's own,
reaches no AWS."""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
import yaml

from cs_image_system.aws_runtime import aws_utils
from cs_image_system.aws_runtime import testing as aws_testing
from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder

CHECKED_AT = "2026-01-01T00:00:00Z"


def _tree(root: Path, runtimes: list[dict[str, Any]]) -> Path:
    (root / "cfg").mkdir(parents=True)
    (root / "cfg" / "runtime-builders.yml").write_text(yaml.safe_dump({"runtime_builders": runtimes}))
    return root


def test_the_facts_record_each_aws_runtimes_network_subnets_and_groups_and_no_other_runtime(tmp_path):
    root = _tree(tmp_path, [
        {"name": "east", "type": "aws", "networking": {"network": "default"}},
        {"name": "west", "type": "aws", "networking": {"network": "vpc-1", "subnets": [{"subnet_id": "subnet-a"}],
                                                       "addl_security_groups": ["sg-1"]}},
        {"name": "box", "type": "docker", "networking": {"network": "bridge"}},
    ])
    path = aws_testing.record_runtime_facts(root, CHECKED_AT)
    assert path == root / "meta-state" / "runtime-facts.yaml"
    facts = yaml.safe_load(path.read_text())["runtimes"]
    assert facts == {
        "east": {"network": "default", "subnets": [], "security_groups": [], "checked_at": CHECKED_AT},
        "west": {"network": "vpc-1", "subnets": ["subnet-a"], "security_groups": ["sg-1"], "checked_at": CHECKED_AT},
    }


def test_the_stub_answers_every_call_to_aws_and_journals_a_retag(monkeypatch):
    retags: list[tuple[str, dict[str, str]]] = []
    aws_testing.stub(monkeypatch, retags)
    vpcs, default, groups = aws_utils.get_vpc_map_and_default_vpc_id({})
    assert set(vpcs) == set(aws_testing.VPCS) and default == "default" and "sg-anything" in groups
    builder: Any = AwsCloudBuilder          # the stubs replace the methods on the class; no builder is made
    assert builder.query_provider_image(None, None)[0] == aws_testing.VENDOR_AMI
    assert builder.query_images(None, ["series"]) == []
    assert builder.retag_image(None, "ami-1", {"k": "v"}) is True
    assert retags == [("ami-1", {"k": "v"})]
    assert builder.run_session_command(None, "m", "echo CSIS_TEST 2 PASS; echo CSIS_TEST 1 PASS") == \
        (0, "CSIS_TEST 1 PASS\nCSIS_TEST 2 PASS\n")


def test_ec2_knows_no_machine_and_refuses_anything_else(monkeypatch):
    aws_testing.stub(monkeypatch)
    ec2 = aws_utils.ec2_client({})
    assert ec2.describe_instances(Filters=[]) == {"Reservations": []}
    with pytest.raises(RuntimeError):
        ec2.describe_images()


def test_a_tests_own_ec2_fake_installed_first_stands(monkeypatch):
    fake = SimpleNamespace(describe_instances=lambda **kw: {"Reservations": [{"Instances": [{}]}]})
    monkeypatch.setattr(aws_utils, "ec2_client", lambda session_config: fake)
    aws_testing.stub(monkeypatch)
    assert aws_utils.ec2_client({}) is fake


def test_without_machines_ec2_is_left_alone(monkeypatch):
    real = aws_utils.ec2_client
    aws_testing.stub(monkeypatch, machines=False)
    assert aws_utils.ec2_client is real


def test_the_declared_networks_are_what_the_discovery_answers(monkeypatch):
    aws_testing.stub_declared_networks(monkeypatch, [
        {"name": "a", "type": "aws", "networking": {"network": "vpc-team"}},
        {"name": "b", "type": "aws"},
        {"name": "c", "type": "docker", "networking": {"network": "bridge"}},
    ])
    vpcs, default, groups = aws_utils.get_vpc_map_and_default_vpc_id({})
    assert set(vpcs) == {"default", "vpc-team"} and default == "default" and "sg-anything" in groups
