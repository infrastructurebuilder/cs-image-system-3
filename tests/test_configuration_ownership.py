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

The EBS, S3 and EC2 lookups are the AWS family's own, proven in its own
repository (specification 007); the docker cases and the double prove the
same core rule.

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


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path), dry_run=False)
    try:
        yield r
    finally:
        r.restore_cwd()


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



