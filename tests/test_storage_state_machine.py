# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The storage roots and the storage state machine.

* a storage root takes the POSIX groups as declared and keeps its own
  state in its declared backend; the storage read-model is the instance inventory;
  the runner is gated;
* state transitions validate (no resurrection, tombstone permanence) and
  are recorded only under an enabled apply; a recorded storage that left
  the YAML is a planned destroy; a tombstone regenerates as a new generation;
* the attach rule, public_read's exemption and unknown groups are hard
  failures; retired fields are refused at load;
* the apply gate whitelists only operation-driven destroys.

The core's cases run on the docker family's volume (``docker-volume``,
the fixture's default storage builder, and its ``container_data``) and
the second local backend (``local-2``). Archiving (the unattached-only
guard and its transitions), a plugin's transition action before a
destroy (a bucket's wipe) and single-attach cardinality are what a docker
volume has none of: those cases are proven on the test kit's cloud
double, in the core suite (``packages/system/tests/test_cloud_double_storage_rules.py``,
specification 007, research R6).

AWS-only (specification 007, carried to the AWS family by T040): the
EFS gids, EBS and S3 emission of the first case's AWS half, the S3
lookup asking for the storage's own bucket, and the S3 wipe command a
bucket's destroy fires.

History: gate 4 (storage half), stage 63 dead-code item 9.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any, cast

import pytest
import yaml
from harness import (
    DOCKER_INSTANCE,
    DOCKER_STORAGE,
    DOCKER_STORAGE_BUILDER,
    LOCAL_2,
    FixtureRun,
    command_lines,
    copy_config,
    load_context,
    stub_environment,
    tree,
)

#: the fixture's docker volume, the container that mounts it, and its root
VOLUME, CONTAINER, VOLUMES = DOCKER_STORAGE, DOCKER_INSTANCE, DOCKER_STORAGE_BUILDER
#: a second POSIX group this file's copies declare, owning no image
OTHER_GROUP = "pxother"


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    yield run
    run.restore_cwd()


def _write_yaml(path: Path, data) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _prepared(tmp_path, monkeypatch, mutate):
    """A config copy mutated BEFORE the context loads."""
    root = copy_config(tmp_path)
    mutate(root)
    return FixtureRun(tmp_path, monkeypatch, config_root=root)


def _set_storage(root: Path, name: str, **fields) -> None:
    for p in (root / "storages").glob("*.y*ml"):
        data = yaml.safe_load(p.read_text()) or {}
        found = [s for s in data.get("storages") or [] if s["name"] == name]
        for s in found:
            s.update(fields)
        if found:
            _write_yaml(p, data)


def _declare_volume(root: Path, name: str, **fields) -> None:
    """One more docker volume in the copy, on the fixture's volume root."""
    p = root / "storages" / "container.yaml"
    data = yaml.safe_load(p.read_text())
    data["storages"].append({"name": name, "type": VOLUMES, "runtime": "docker-fixture",
                             "mount_point": "/mnt/scratch", "groups": ["pxgroup"], **fields})
    _write_yaml(p, data)


def _declare_other_group(root: Path) -> None:
    """A second POSIX group in the copy, which owns no image."""
    p = root / "groups" / "group-pxgroup.yaml"
    data = yaml.safe_load(p.read_text())
    data["groups"].append({"name": OTHER_GROUP, "type": "posix-local", "gid": 3109,
                           "description": "{{ group.name }} group",
                           "members": ["unity_uniform"], "admins": ["unity_uniform"]})
    _write_yaml(p, data)


def _bind_storage_root(root: Path, builder: str, backend: str) -> None:
    p = root / "cfg" / "storage-builders.yml"
    data = yaml.safe_load(p.read_text())
    next(b for b in data["storage_builders"] if b["name"] == builder)["state_configuration"] = backend
    _write_yaml(p, data)


def _seed_storage_state(root: Path, states: dict[str, str]) -> None:
    ms = root / "meta-state"
    ms.mkdir(exist_ok=True)
    _write_yaml(ms / "storage-state.yaml",
                {"storages": {n: {"state": s, "history": [{"from": None, "to": s, "run": "seed"}]}
                              for n, s in states.items()}})


def test_storage_root_keeps_its_own_state_in_its_declared_backend(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _bind_storage_root(root, VOLUMES, LOCAL_2))
    try:
        assert run.run(["identity", "storage"], apply=False).ok
        volumes = tree(run.generated / "storage" / VOLUMES / "storage-generation")
        root = volumes[f"{VOLUMES}-storage-generation.tf"]
        # the POSIX groups are declared, not exported by an identity root: no remote-state read
        assert "terraform_remote_state" not in root
        module = volumes[f"{VOLUMES}-storage-generation-storage-{VOLUME}.tf"]
        assert '"csis_group_pxgroup" = "true"' in module      # the declared group reaches the module call
        assert f'output "storage_{VOLUME}"' in module
        # the storage root keeps its own state in the second local backend
        backend = volumes[f"{VOLUMES}-storage-generation.tfbackend.hcl"]
        assert 'path = "../../../../state-2/docker_volume.tfstate"' in backend
    finally:
        run.restore_cwd()


def test_storage_root_takes_the_posix_gids_and_keeps_its_own_state(fixture_run):
    """AWS-only (T040): the EFS access points' gids, path and permissions,
    the EBS root's lack of gids and the S3 public_read emission are the AWS
    family's; the core half is the case above."""
    assert fixture_run.run(["identity", "storage"], apply=False).ok
    efs = tree(fixture_run.generated / "storage" / "aws-efs" / "storage-generation")
    root = efs["aws-efs-storage-generation.tf"]
    # the POSIX groups' gids are declared, not exported by an identity root: no remote-state read
    assert "terraform_remote_state" not in root
    module = efs["aws-efs-storage-generation-storage-efs_storage.tf"]
    assert re.search(r'"coops" = \{\s*"gid" = 3102\b', module) and re.search(r'"stofs" = \{\s*"gid" = 3103\b', module)
    assert '"path" = "/coops"' in module and '"permissions" = "2775"' in module
    assert 'output "storage_efs_storage"' in module
    # the storage root keeps its own state in the second S3 backend
    backend = efs["aws-efs-storage-generation.tfbackend.hcl"]
    assert 'bucket = "my-east1-tfstate-bucket"' in backend and 'key = "statefiles/csia/aws_efs.tfstate"' in backend
    # ebs carries no gid at the cloud level (ownership is applied at mount time)
    ebs = tree(fixture_run.generated / "storage" / "aws-ebs" / "storage-generation")
    assert "group_gids" not in ebs["aws-ebs-storage-generation-storage-mnt_data.tf"]
    s3 = tree(fixture_run.generated / "storage" / "aws-s3" / "storage-generation")
    assert "public_read = true" in s3["aws-s3-storage-generation-storage-default_bucket.tf"]


def test_storage_read_model_is_the_instance_inventory(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _set_storage(root, VOLUME, share_mode="2775"))
    try:
        assert run.run(["storage"], apply=False).ok
        model = yaml.safe_load((run.meta_state / "storage.yaml").read_text())
        st = model["storages"]
        assert st[VOLUME]["type"] == "volume"
        assert st[VOLUME]["attachment_cardinality"] == "many"
        assert st[VOLUME]["allowed_groups"] == ["pxgroup"]
        assert st[VOLUME]["attachments"] == [CONTAINER]
        assert st[VOLUME]["requested_state"] == "active"
        assert st[VOLUME]["current_state"] is None  # never applied yet
        assert st[VOLUME]["share_mode"] == "2775"
        assert st[VOLUME]["public_read"] is False and st[VOLUME]["posix"] is True
    finally:
        run.restore_cwd()


def test_storage_runner_is_gated(fixture_run):
    assert fixture_run.run(["storage"], apply=False).ok
    cmds = command_lines((fixture_run.generated / "storage" / "run-storage.sh").read_text())
    roots = len(yaml.safe_load((fixture_run.config_root / "cfg" / "storage-builders.yml").read_text())["storage_builders"])
    assert roots >= 1
    assert sum("tofu plan -input=false -out=tfplan" in c for c in cmds) == roots   # one plan per declared storage root
    assert sum("gate-plan --planfile tfplan" in c for c in cmds) == roots          # and one gate per plan
    assert any(f'"{VOLUMES}/storage-generation"' in c and "tofu plan -input=false -out=tfplan" in c for c in cmds)
    assert not any(" apply " in c for c in cmds)


def test_absent_apply_flag_key_means_false(tmp_path, monkeypatch):
    """finding 20 pinned: a missing apply_<lifecycle> key behaves as OFF."""
    run = _prepared(tmp_path, monkeypatch, lambda root: None)
    try:
        from cs_image_system.base import utils
        for key in ("storage", "instances", "identity", "release", "never-a-lifecycle"):
            run.ctx.config.pop(f"apply_{key}", None)
            assert utils.apply_enabled(run.ctx, key) is False
    finally:
        run.restore_cwd()


def test_new_storages_start_active_and_a_tombstone_regenerates(tmp_path, monkeypatch):
    """A destroyed storage is not terminal (DESIGN N22): a declared storage
    whose record is a tombstone is a NEW generation of the name (legal),
    while a never-applied storage must start active."""
    run = _prepared(tmp_path, monkeypatch, lambda root: (
        _seed_storage_state(root, {VOLUME: "destroyed"}),
        _set_storage(root, VOLUME, state="active"),
        _declare_volume(root, "container_scratch", state="destroyed")))
    try:
        summary = run.run(["storage"], apply=False)
        assert not summary.ok
        errs = "\n".join(summary.validation_errors)
        assert "container_scratch" in errs and "'active'" in errs
        assert not any(VOLUME in e for e in summary.validation_errors)   # the tombstone regenerates
    finally:
        run.restore_cwd()


def test_a_recorded_storage_that_left_the_yaml_is_a_planned_destroy(tmp_path, monkeypatch):
    """A storage leaves the system by leaving the YAML (DESIGN N22): a
    still-live record without an entry is destroyed by the next run (its
    root known from the record's facts), and a tombstone without an entry
    is simply history."""
    def mutate(root: Path):
        _seed_storage_state(root, {"old_scratch": "destroyed"})
    run = _prepared(tmp_path, monkeypatch, mutate)
    try:
        summary = run.run(["storage"], apply=False)
        assert summary.ok, summary.validation_errors      # a tombstone needs nothing
    finally:
        run.restore_cwd()


# AWS-only (specification 007): the AWS family's own wipe command for an S3 bucket before its
# destroy; T040 carries it. The core rule (a plugin's transition action fires before a destroy,
# whitelisted in that root's gate alone) is proven on the cloud double's bucket.
def test_destroy_transition_fires_plugin_action_and_whitelists_only_that_destroy(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: (
        _seed_storage_state(root, {"default-bucket": "active"}),
        _set_storage(root, "default-bucket", state="destroyed")))
    try:
        summary = run.run(["storage"], apply=False)
        assert summary.ok, summary.validation_errors
        s3 = tree(run.generated / "storage" / "aws-s3" / "storage-generation")
        assert 'module "storage_default_bucket"' not in s3["aws-s3-storage-generation-storage-default_bucket.tf"]
        assert "DESTROYED (tombstone" in s3["aws-s3-storage-generation-storage-default_bucket.tf"]
        cmds = command_lines((run.generated / "storage" / "run-storage.sh").read_text())
        assert any("aws s3 rm s3://noscsb-csis-test-514190660293-default-bucket --recursive --profile noaa" in c for c in cmds)
        gates = [c for c in cmds if "gate-plan" in c]
        s3_gate = next(c for c in gates if 'cd "aws-s3/storage-generation"' in c)
        assert "--allow-destroy module.storage_default_bucket" in s3_gate
        for other in (c for c in gates if c is not s3_gate):
            assert "--allow-destroy" not in other
    finally:
        run.restore_cwd()


def test_attach_rule_is_a_hard_failure(tmp_path, monkeypatch):
    # container-test's image belongs to pxgroup; take pxgroup off the volume's allowed list
    run = _prepared(tmp_path, monkeypatch, lambda root: (
        _declare_other_group(root), _set_storage(root, VOLUME, groups=[OTHER_GROUP])))
    try:
        summary = run.run(["storage"], apply=False)
        assert not summary.ok
        assert any(f"'{VOLUME}'" in e and "(N2)" in e for e in summary.validation_errors)
    finally:
        run.restore_cwd()


def test_public_read_exempts_the_attach_rule(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: (
        _declare_other_group(root), _set_storage(root, VOLUME, groups=[OTHER_GROUP], public_read=True)))
    try:
        assert run.run(["storage"], apply=False).ok
    finally:
        run.restore_cwd()


def test_retired_all_value_and_per_instance_groups_are_rejected_at_load(tmp_path, monkeypatch):
    from cs_image_system.base.models.storage import Storage
    with pytest.raises(ValueError, match="retired 'ALL'"):
        Storage(name="x", type_="aws-ebs", runtime="aws", groups=["ALL"])
    from cs_image_system.base.models.instance import Instance
    with pytest.raises(ValueError, match="an instance takes no per-instance groups"):
        Instance(name="i", image="img", **{"groups": ["coops"]})   # type: ignore[call-arg]   not a field of an instance
    with pytest.raises(ValueError, match="share_mode"):
        Storage(name="x", type_="aws-ebs", runtime="aws", share_mode="0777")
    with pytest.raises(ValueError, match="unknown state"):
        Storage(name="x", type_="aws-ebs", runtime="aws", state="deleted")


def test_unknown_allowed_group_is_a_hard_failure(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _set_storage(root, VOLUME, groups=["nope"]))
    try:
        summary = run.run(["storage"], apply=False)
        assert not summary.ok
        assert any("'nope'" in e and VOLUME in e for e in summary.validation_errors)
    finally:
        run.restore_cwd()


def test_gate_plan_whitelists_only_operation_driven_destroys(tmp_path):
    from cs_image_system.engine.commands.gate import gate_plan
    plan = {"resource_changes": [
        {"address": "module.storage_default_bucket.aws_s3_bucket.this", "change": {"actions": ["delete"]}},
        {"address": "module.storage_mnt_data.aws_ebs_volume.this", "change": {"actions": ["update"]}},
        {"address": "module.instance_test.aws_instance.this", "change": {"actions": ["delete", "create"]}},
        {"address": "module.group_coops.oktapam_group.user", "change": {"actions": ["delete"]}},
    ]}
    assert gate_plan(plan, ["module.storage_default_bucket", "module.instance_test.aws_instance.this"]) == [
        "module.group_coops.oktapam_group.user"]
    assert gate_plan(plan, []) == [
        "module.storage_default_bucket.aws_s3_bucket.this",
        "module.instance_test.aws_instance.this",
        "module.group_coops.oktapam_group.user"]
    p = tmp_path / "plan.json"
    import json
    p.write_text(json.dumps({"resource_changes": []}))
    assert gate_plan(p, []) == []


# -------------------------------------------------------- the S3 lookup

def test_the_s3_lookup_asks_for_the_storages_own_bucket(tmp_path: Path, monkeypatch):
    """AWS-only (T040): the core rule of a non-POSIX store's lookup is
    proven on the cloud double's bucket."""
    from types import SimpleNamespace

    from cs_image_system.aws_tofu_ebs_instance_plugin.tf_storage_builder import TofuS3StorageBuilder
    stub_environment(monkeypatch)
    ctx = load_context(copy_config(tmp_path))
    s3b = ctx.storage_builders["aws-s3"]
    asked: list[str] = []
    fake = SimpleNamespace(get_bucket_tagging=lambda Bucket: asked.append(Bucket) or {"TagSet": []})
    monkeypatch.setattr(TofuS3StorageBuilder, "_aws_client", lambda self, service: fake)
    storage = next(s for s in ctx.storages if str(s.get_type()) == "aws-s3")
    TofuS3StorageBuilder._lookup(cast(Any, s3b), storage)
    expected = getattr(storage, "bucket_name", None) or storage.get_name()
    assert asked == [expected], asked
    other = SimpleNamespace(bucket_name="second-bucket", get_name=lambda: "second")
    TofuS3StorageBuilder._lookup(cast(Any, s3b), cast(Any, other))
    assert asked[-1] == "second-bucket", "a second storage on the same builder is its own bucket"
