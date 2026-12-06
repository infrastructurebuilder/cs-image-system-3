# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What stands in for the AWS runtime's calls to AWS in a stubbed test run.

A test that drives a whole run over a fixture declaring an ``aws`` runtime
hands :func:`stub` to the test kit (``cs_image_system.system.testing``). The
network discovery, the vendor image query, the image listing, the post-bake
test session, the retagging and the lowest seam to EC2's machines are then
answered here, so no test reaches AWS and a golden can pin the family's
emission.

This module is test support shipped with the plugin, so that the family's
own tests and any suite that runs it beside other providers use the same
answers. Nothing in a run imports it.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from pathlib import Path
from typing import Any

import yaml

from cs_image_system.contract.constants import OOPS_DEFAULTS

from . import aws_utils
from .aws_runtime_builders import AwsCloudBuilder

#: the networks every stubbed account holds (the fixture's runtimes name them)
VPCS: tuple[str, ...] = ("vpc-0c78d0d63b7a100df", "vpc-0381e9f82c9ae68e7", "default")

#: what a stubbed runtime's vendor image query answers
VENDOR_AMI = "ami-0feedfacecafebeef"


class _AnySecurityGroups(dict):
    """A stubbed account's security group map: membership is always true.
    Which security groups exist is a live-account fact; a fixture's
    configured ids are data, not values the tests should restate."""

    def __contains__(self, key: object) -> bool:
        return True


class _NoMachines:
    """An EC2 client that knows no machine: ``describe_instances`` finds
    nothing, and any other call is refused as unreachable (the code asking
    treats it as a provider that could not answer)."""

    def describe_instances(self, **kwargs: Any) -> dict[str, Any]:
        return {"Reservations": []}

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError(f"EC2 is not reachable from the tests ({name})")


def _passing_session(real: Callable[..., tuple[int, str]]) -> Callable[..., tuple[int, str]]:
    """Answer PASS for every assertion a post-bake test script carries; hand
    any other script (an unmount, say) to ``real`` (its subprocess is what
    those tests fake)."""
    def _run(self, name, script, timeout=300):
        idx = re.findall(r'CSIS_TEST (\d+) PASS', script)
        if not idx:
            return real(self, name, script, timeout)
        return 0, "".join(f"CSIS_TEST {i} PASS\n" for i in sorted(set(idx), key=int))
    return _run


def network_map(vpcs: tuple[str, ...] | list[str] = VPCS) -> Callable[..., tuple[dict[str, Any], str, dict[str, Any]]]:
    """The network discovery's answer: each of ``vpcs``, holding no subnet,
    with ``default`` as the account's default, and every security group
    known."""
    def _answer(session_config: Any) -> tuple[dict[str, Any], str, dict[str, Any]]:
        return ({v: {"subnets": []} for v in vpcs}, "default", _AnySecurityGroups())
    return _answer


def stub_declared_networks(monkeypatch: Any, runtimes: list[dict[str, Any]]) -> None:
    """Answer the network discovery from ``runtimes`` (runtime declarations
    as a configuration's ``runtime-builders`` files hold them): ``default``
    and each ``aws`` runtime's declared network. For a test over a tree that
    names its own placeholders, not the fixture's ids."""
    vpcs = sorted({"default"} | {str((r.get("networking") or {}).get("network") or "default")
                                 for r in runtimes if r.get("type") == "aws"})
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id", network_map(vpcs))


def record_runtime_facts(root: Path, checked_at: str) -> Path:
    """Write ``<root>/meta-state/runtime-facts.yaml`` for the tree under
    ``root`` from its own ``cfg/*.yml``, as a real run's discovery would
    have: every ``aws`` runtime's declared network (an unset or default one
    recorded as ``default``, what :func:`network_map` answers as the
    account's default), its declared subnet ids and its declared security
    groups, checked at ``checked_at`` (the test kit's ``FIXED_CHECKED_AT``).
    An offline load then adopts the networks the stub answers. The path is
    returned."""
    runtimes: dict[str, dict[str, Any]] = {}
    for p in sorted((root / "cfg").glob("*.y*ml")):
        doc = yaml.safe_load(p.read_text()) or {}
        for r in (doc.get("runtime_builders") or []) if isinstance(doc, dict) else []:
            if not isinstance(r, dict) or r.get("type") != "aws" or not r.get("name"):
                continue
            net = r.get("networking") or {}
            network = net.get("network")
            runtimes[str(r["name"])] = {
                "network": "default" if network in OOPS_DEFAULTS else str(network),
                "subnets": [str(s.get("subnet_id")) for s in net.get("subnets") or []],
                "security_groups": [str(sg) for sg in net.get("addl_security_groups") or []],
                "checked_at": checked_at,
            }
    path = root / "meta-state" / "runtime-facts.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"runtimes": runtimes}, sort_keys=True, default_flow_style=False))
    return path


def no_machines(monkeypatch: Any) -> None:
    """Answer the lowest seam to AWS's machines in-process, so a call no
    other stub answers never reaches a network (cs-image-system-3 spec 010,
    R13: six tests reached the AWS login endpoint through it). A test's own
    EC2 fake, installed before this is called, stands."""
    if getattr(aws_utils.ec2_client, "__module__", "") == aws_utils.__name__:
        monkeypatch.setattr(aws_utils, "ec2_client", lambda session_config: _NoMachines())


def stub(monkeypatch: Any, retags: list[tuple[str, dict[str, str]]] | None = None, *,
         vpcs: tuple[str, ...] | list[str] = VPCS, machines: bool = True) -> None:
    """Replace the AWS runtime's calls to AWS for the length of the test that
    owns ``monkeypatch``: the network discovery answers :func:`network_map`
    of ``vpcs``, the vendor image query :data:`VENDOR_AMI` (with no extra
    facts), the image listing "nothing of ours exists", a post-bake test
    session PASS, and a retag is appended to ``retags`` (a journal the
    caller may share with other providers' stubs; one is made when none is
    given). With ``machines``, EC2 itself knows no machine
    (:func:`no_machines`).

    A load never calls the discovery (the copy's
    ``meta-state/runtime-facts.yaml``, :func:`record_runtime_facts`, says what
    it would answer), but a real run's ``discover`` and a test's
    ``validate --online`` do, and get the same answers. Tests of the image
    listing or of the session re-patch those after calling this."""
    journal = retags if retags is not None else []
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id", network_map(vpcs))
    monkeypatch.setattr(AwsCloudBuilder, "query_provider_image", lambda self, osb: (VENDOR_AMI, "amazon", {}))
    monkeypatch.setattr(AwsCloudBuilder, "query_images", lambda self, series: [])
    monkeypatch.setattr(AwsCloudBuilder, "retag_image",
                        lambda self, image_id, tags: journal.append((image_id, dict(tags))) or True)
    monkeypatch.setattr(AwsCloudBuilder, "run_session_command",
                        _passing_session(AwsCloudBuilder.run_session_command))
    if machines:
        no_machines(monkeypatch)
