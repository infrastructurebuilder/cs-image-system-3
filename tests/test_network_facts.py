# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Loading once, without the cloud: what the AWS runtime answers.

A load asks no cloud about networking: the runtime models' ``finalize()``
is pure, and what an account answers a runtime's networking declaration
with is discovered ONLINE by a real run and by ``validate --online`` (the
builder's ``network_facts`` hook), recorded in
``meta-state/runtime-facts.yaml``, and adopted OFFLINE by every load (the
builder's ``adopt_network_facts`` hook).

The core's rules (a load asks nothing, a missing or stale record is a
validation error naming ``validate --online``, discovery writes the record
and the next load adopts it, a real run refreshes it, a failing online
check is one classified line with its exit code, ``preflight`` over a
loaded tree) are proven in the core's own suite, on the test kit's cloud
double (``packages/system/tests/test_cloud_double_runtime_rules.py``). What stays
here is the AWS runtime's own: its lapsed-session classification
(botocore's ``ProfileNotFound``, by name), its session lines in
``preflight``, the harness's record of its runtimes, and its refusal of a
subnet outside the VPC, in its words; and the core's pure record helpers.

History: stage 127 item 1, stage 63 dead-code item 2.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml
from harness import (
    copy_config,
    load_context,
    record_network_facts,
    stub_environment,
)

FACTS = Path("meta-state") / "runtime-facts.yaml"
AWS_RUNTIMES = {"aws-east2-runtime", "aws-east1", "west1"}


def _cloud_runtimes(root: Path) -> set[str]:
    """Every runtime the tree declares except the container ones: the
    runtimes whose networking is discovered and recorded."""
    d = yaml.safe_load((root / "cfg" / "runtime-builders.yml").read_text())
    return {r["name"] for r in d["runtime_builders"] if r.get("type") != "docker"}


def _forbid_discovery(monkeypatch) -> list[str]:
    """Every cloud discovery call raises; the journal says which one was made."""
    from cs_image_system.aws_runtime import aws_utils
    calls: list[str] = []

    def aws(session_config):
        calls.append("aws")
        raise AssertionError("a load reached EC2 (get_vpc_map_and_default_vpc_id)")
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id", aws)
    return calls


# ------------------------------------------- the AWS plugin's lapsed session, classified

def test_a_failing_online_check_is_one_classified_line_with_its_exit_code(tmp_path: Path, monkeypatch):
    """The plugin's own refusal (a subnet outside the VPC) keeps its words; a
    lapsed session is the one line a load-time failure used to get."""
    from cs_image_system.aws_runtime import aws_utils
    from cs_image_system.base import network_facts
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    ctx = load_context(root)

    class ProfileNotFound(Exception):          # botocore's class, matched by name
        pass

    def lapsed(session_config):
        raise ProfileNotFound("The config profile (noaa) could not be found")
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id", lapsed)
    with pytest.raises(network_facts.NetworkFactsError) as exc:
        network_facts.discover(ctx)
    assert exc.value.runtime == "aws-east1" and isinstance(exc.value.__cause__, ProfileNotFound)
    assert exc.value.lines[0].startswith("runtime 'aws-east1'")
    # the CLI prints those lines and exits with that code
    from typer.testing import CliRunner

    from cs_image_system.system.cli import app
    result = CliRunner().invoke(app, ["--root-dir", str(root), "validate", "--online"])
    assert result.exit_code == 2, result.output
    assert "ProfileNotFound" in result.output and "Traceback" not in result.output


# ------------------------------------------------------ the record and its helpers

def test_the_record_is_derived_from_the_tree_and_the_hooks_are_optional():
    """The base builder's hooks answer nothing: a runtime without them is
    neither asked nor judged; the record's entry and its coverage are the
    core's pure helpers."""
    from cs_image_system.base.basic.builder_base_runtime import RuntimeBuilderBase
    from cs_image_system.base.network_facts import coverage_problems, facts_of
    assert RuntimeBuilderBase.network_facts(object()) == {}         # type: ignore[arg-type]
    assert RuntimeBuilderBase.adopt_network_facts(object(), {}) == []   # type: ignore[arg-type]
    facts = facts_of("vpc-1", ["subnet-a"], ["sg-1"])
    assert facts["network"] == "vpc-1" and facts["subnets"] == ["subnet-a"] and facts["security_groups"] == ["sg-1"]
    assert "+00:00" in facts["checked_at"]
    assert "security_groups" not in facts_of("default", ["s"])
    assert coverage_problems("r", facts, declared_network="vpc-1", subnets=["subnet-a"], security_groups=["sg-1"]) == []
    assert coverage_problems("r", {}, declared_network="default", subnets=["subnet-a"]) == []     # adopt() says it
    assert "records nothing" in coverage_problems("r", {}, declared_network="vpc-1", subnets=["subnet-a"])[0]


def test_the_harness_records_every_aws_runtime_of_the_tree(tmp_path: Path):
    """The harness's record (the AWS family's test support) covers every
    cloud runtime the tree declares: the AWS ones."""
    root = copy_config(tmp_path)
    written = yaml.safe_load(record_network_facts(root).read_text())["runtimes"]
    assert set(written) == _cloud_runtimes(root) and AWS_RUNTIMES <= set(written)


# ------------------------------------------------- the AWS sessions in preflight over a loaded tree

def _preflight(monkeypatch, root: Path, *args: str, **env: str):
    from typer.testing import CliRunner

    from cs_image_system.system.cli import app
    for var in ("AWS_PROFILE", "AWS_ACCESS_KEY_ID"):
        monkeypatch.delenv(var, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return CliRunner().invoke(app, ["--root-dir", str(root), "preflight", *args])


def test_preflight_loads_the_configuration_offline_and_exits_as_documented(tmp_path: Path, monkeypatch):
    stub_environment(monkeypatch)
    calls = _forbid_discovery(monkeypatch)
    # the fixture's container runtime is no cloud session: its daemon probe answers here
    from cs_image_system.docker_runtime import docker_runtime_builders as drb
    monkeypatch.setattr(drb, "probe_daemon", lambda binary, env, timeout=20: (True, "answers: stub"))
    root = copy_config(tmp_path)
    (root / FACTS).unlink()                      # preflight judges sessions, not the record
    # conftest: an empty AWS dir, no ADC -- every session absent: exit 2
    result = _preflight(monkeypatch, root)
    assert result.exit_code == 2, result.output
    assert "aws-east2-runtime" in result.output
    assert "EXPIRED" in result.output and calls == []
    # static keys and an ADC: present, NOT JUDGED, exit 0, never "every session present"
    adc = tmp_path / "adc.json"
    adc.write_text(json.dumps({"type": "authorized_user"}))
    result = _preflight(monkeypatch, root, AWS_ACCESS_KEY_ID="AKIA-test", GOOGLE_APPLICATION_CREDENTIALS=str(adc))
    assert result.exit_code == 0, result.output
    assert "NOT JUDGED" in result.output and "AKIA-test" not in result.output
    # a credential set but EMPTY: exit 2, by name
    result = _preflight(monkeypatch, root, AWS_ACCESS_KEY_ID="AKIA-test", GOOGLE_APPLICATION_CREDENTIALS=str(adc),
                        TF_VAR_NOS_KEY="")
    assert result.exit_code == 2 and "TF_VAR_NOS_KEY" in result.output and "EMPTY" in result.output, result.output
    assert calls == [] and not (root / FACTS).exists()
    # `preflight` loads: a tree that cannot load is the loader's one line, not a session verdict
    result = _preflight(monkeypatch, tmp_path / "nowhere")
    assert result.exit_code != 0 and "preflight:" not in result.output


# ------------------------------------------------- the AWS plugin's own online refusal

def test_a_subnet_outside_the_vpc_is_refused(tmp_path: Path, monkeypatch):
    """The check is the runtime's ONLINE network check (run by a
    real run and `validate --online` through `network_facts.discover`, never
    by a load), and the refusal keeps its words."""
    from cs_image_system.aws_runtime import aws_utils
    from cs_image_system.base import network_facts
    stub_environment(monkeypatch)
    real = aws_utils.get_vpc_map_and_default_vpc_id

    def with_subnets(session_config):
        vpcs, default, sgs = real(session_config)
        return ({v: {"subnets": [{"subnet_id": "subnet-somewhere-else"}]} for v in vpcs}, default, sgs)
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id", with_subnets)
    ctx = load_context(copy_config(tmp_path))          # the load asks nothing
    with pytest.raises(network_facts.NetworkFactsError) as exc:
        network_facts.discover(ctx)
    assert "VPC" in str(exc.value) and "aws-east1" in str(exc.value), str(exc.value)
    assert isinstance(exc.value.__cause__, ValueError)
