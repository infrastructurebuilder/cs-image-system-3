# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Loading once, without the cloud: the core's pure record helpers.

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
double (``packages/system/tests/test_cloud_double_runtime_rules.py``). What
stays here is the core's pure record helpers. The AWS runtime's own cases
(its lapsed-session classification, its session lines in ``preflight``,
the harness's record of its runtimes, its refusal of a subnet outside the
VPC) are in the AWS family's repository (specification 007).

History: stage 127 item 1, stage 63 dead-code item 2.
"""
from __future__ import annotations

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

