# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Storage semantics (the operator's ruling): a storage exists
exactly as long as its declaration.

* deleting the entry is the demise: the next storage run plans the
  whitelisted destroy of the UNDECLARED storage and records the
  tombstone with action `undeclared`;
* a tombstone keeps history, not the name: a re-declared name is a new
  GENERATION (action `regenerate`), never a refused resurrection;
* a builder that cannot archive refuses `archived`;
* the instance root reads the storage root's state from wherever that
  root keeps it.

The core's cases run on the docker family's volume (``docker-volume``,
the fixture's default storage builder) and the second local backend
(``local-2``). Single-attach cardinality, archive and restore, and data
lifecycles are what a docker volume has none of: those cases are proven
on the test kit's cloud double, in the core suite
(``packages/system/tests/test_cloud_double_storage_rules.py``, specification 007,
research R6).

AWS-only (specification 007, carried to the AWS family by T040): the
cases below that name ``aws-ebs``, ``aws-efs`` or ``aws-s3`` prove the
AWS family's own implementation (its snapshot commands, its lookups, its
lifecycle words); their core halves are the double's.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tests.harness import (
    DOCKER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_STORAGE,
    DOCKER_STORAGE_BUILDER,
    DOCKER_VOLUME_2,
    LOCAL_2,
    FixtureRun,
    command_lines,
    copy_config,
    equip_docker_2,
)

#: the fixture's docker volume, the container that mounts it, and its root
VOLUME, CONTAINER, VOLUMES = DOCKER_STORAGE, DOCKER_INSTANCE, DOCKER_STORAGE_BUILDER
#: the facts a storage run records for the volume
VOLUME_FACTS = {"builder": VOLUMES, "type": "volume"}


def _record(root: Path, name: str, state: str, facts: dict | None = None, generation: int = 1) -> None:
    ms = root / "meta-state"
    ms.mkdir(exist_ok=True)
    p = ms / "storage-state.yaml"
    data = yaml.safe_load(p.read_text()) if p.exists() else {}
    data.setdefault("storages", {})[name] = {
        "state": state, "generation": generation,
        "history": [{"from": None, "to": "active", "run": "r0", "generation": 1}]
        + ([{"from": "active", "to": "destroyed", "run": "r1", "generation": 1}] if state == "destroyed" else []),
        **({"facts": facts} if facts else {}),
    }
    p.write_text(yaml.safe_dump(data, sort_keys=True))


def _undeclare_storage(root: Path, name: str) -> None:
    for p in (root / "storages").glob("*.y*ml"):
        d = yaml.safe_load(p.read_text()) or {}
        before = len(d.get("storages") or [])
        d["storages"] = [s for s in (d.get("storages") or []) if s.get("name") != name]
        if len(d["storages"]) != before:
            p.write_text(yaml.safe_dump(d, sort_keys=False))


def _undeclare_instance(root: Path, *names: str) -> None:
    p = root / "instances" / "instances.yaml"
    d = yaml.safe_load(p.read_text()) or {}
    d["instances"] = [i for i in (d.get("instances") or []) if i["name"] not in names]
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _bind_storage_root(root: Path, builder: str, backend: str) -> None:
    """The storage root ``builder`` keeps its state in ``backend``."""
    p = root / "cfg" / "storage-builders.yml"
    d = yaml.safe_load(p.read_text())
    next(b for b in d["storage_builders"] if b["name"] == builder)["state_configuration"] = backend
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _gates(script: str) -> dict[str, str]:
    out = {}
    for line in command_lines(script):
        if "gate-plan" in line:
            out[line.split('"')[1]] = line
    return out


def _tf(run: FixtureRun, builder: str) -> str:
    return "\n".join(p.read_text() for p in (run.generated / "storage" / builder).rglob("*.tf"))


@pytest.fixture
def prepared(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    runs: list[FixtureRun] = []

    def make(**kw) -> FixtureRun:
        run = FixtureRun(tmp_path, monkeypatch, config_root=root, **kw)
        runs.append(run)
        return run
    try:
        yield root, make
    finally:
        for r in runs:
            r.restore_cwd()


def test_a_declared_storage_with_a_tombstone_is_a_new_generation(prepared):
    root, make = prepared
    _record(root, VOLUME, "destroyed", VOLUME_FACTS)
    run = make()
    summary = run.run(["storage"], apply=True)          # no "cannot be resurrected"
    assert summary.ok, summary.error
    assert f'module "storage_{VOLUME}"' in _tf(run, VOLUMES)   # created again
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.read_models import record_storage_transitions
    run.ctx.config["apply_storage"] = [DOCKER]
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    ms = run.ctx.meta_state
    assert ms.storage_state(VOLUME) == "active"
    assert ms.storage_generation(VOLUME) == 2
    last = ms.storage_states()[VOLUME]["history"][-1]
    assert last["action"] == "regenerate" and last["generation"] == 2
    assert ms.storage_read_model()["storages"][VOLUME]["generation"] == 2


def test_an_undeclared_storage_is_a_whitelisted_destroy_with_its_wipe(prepared):
    root, make = prepared
    equip_docker_2(root)                                 # a second storage root: docker-volume-2
    _record(root, VOLUME, "active", VOLUME_FACTS)
    _undeclare_instance(root, CONTAINER)                 # container-test attached the volume
    _undeclare_storage(root, VOLUME)
    run = make()
    assert not any(s.get_name() == VOLUME for s in run.ctx.storages)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.error                     # N22 is gone: not an error
    script = (run.generated / "storage" / "run-storage.sh").read_text()
    gates = _gates(script)
    assert f"--allow-destroy module.storage_{VOLUME}" in gates[f"{VOLUMES}/storage-generation"]
    # the module call is absent (that IS the destroy); the root still exists
    tf = _tf(run, VOLUMES)
    assert f'module "storage_{VOLUME}"' not in tf and "backend" in tf
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.read_models import record_storage_transitions
    ms = run.ctx.meta_state
    run.ctx.config["apply_storage"] = [DOCKER_VOLUME_2]  # another root applied
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    assert ms.storage_state(VOLUME) == "active"          # its root only planned
    run.ctx.config["apply_storage"] = [VOLUMES]          # only the volume's root applied
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    assert ms.storage_state(VOLUME) == "destroyed"
    assert ms.storage_states()[VOLUME]["history"][-1]["action"] == "undeclared"


def test_an_undeclared_storage_whose_record_names_no_root_is_refused(prepared):
    root, make = prepared
    _record(root, VOLUME, "active")                      # no facts, no read-model
    _undeclare_instance(root, CONTAINER)
    _undeclare_storage(root, VOLUME)
    run = make()
    summary = run.run(["storage"], apply=False)
    assert not summary.ok
    assert any("names no storage builder" in e for e in summary.validation_errors)


# ---------------------------------------------------------------- archived

def _set_storage_state(root: Path, name: str, state: str) -> None:
    for p in (root / "storages").glob("*.y*ml"):
        d = yaml.safe_load(p.read_text()) or {}
        changed = False
        for s in d.get("storages") or []:
            if s.get("name") == name:
                s["state"] = state
                changed = True
        if changed:
            p.write_text(yaml.safe_dump(d, sort_keys=False))


def test_archived_is_refused_where_the_builder_cannot_archive(prepared):
    root, make = prepared
    _undeclare_instance(root, CONTAINER)                  # unattached: only the builder refuses
    _record(root, VOLUME, "active", VOLUME_FACTS)
    _set_storage_state(root, VOLUME, "archived")          # a docker volume has no snapshot
    run = make()
    summary = run.run(["storage"], apply=False)
    assert not summary.ok
    assert any("archived" in e and "does not realize" in e for e in summary.validation_errors)


# ----------------------------------------------------- archived for EBS
#
# AWS-only (T040): the core ordering of each case below is proven on the
# cloud double's disk; these keep the AWS family's own snapshot commands.

def test_archiving_an_ebs_volume_snapshots_first_and_destroys_it(prepared):
    root, make = prepared
    _undeclare_instance(root, "test2")                      # test2 attaches mnt_data (N21: unattached only)
    _record(root, "mnt_data", "active", {"builder": "aws-ebs", "type": "ebs"})
    _set_storage_state(root, "mnt_data", "archived")
    run = make()
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = [ln for ln in command_lines((run.generated / "storage" / "run-storage.sh").read_text())
             if ln.split('"')[1] == "aws-ebs/storage-generation"]
    archive = next(i for i, ln in enumerate(lines) if "bash archive-mnt_data.sh" in ln)
    plan = next(i for i, ln in enumerate(lines) if "plan -input=false" in ln)
    assert archive < plan
    assert "--allow-destroy module.storage_mnt_data" in next(ln for ln in lines if "gate-plan" in ln)
    body = (run.generated / "storage" / "aws-ebs" / "storage-generation" / "archive-mnt_data.sh").read_text()
    assert 'aws ec2 create-snapshot --region "us-east-2" --profile "noaa"' in body
    assert "Key=Name,Value=csis-mnt-data-archive" in body and "wait snapshot-completed" in body
    assert "already exists" in body                        # idempotent across attempts
    tf = "\n".join(p.read_text() for p in (run.generated / "storage" / "aws-ebs").rglob("*.tf"))
    assert 'module "storage_mnt_data"' not in tf and "ARCHIVED" in tf
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.read_models import record_storage_transitions
    run.ctx.config["apply_storage"] = ["aws-east2-runtime"]
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    entry = run.ctx.meta_state.storage_states()["mnt_data"]
    assert entry["state"] == "archived" and entry["facts"]["archive"] == "csis-mnt-data-archive"


def test_restoring_an_ebs_volume_creates_it_from_the_snapshot_then_deletes_it(prepared):
    root, make = prepared
    _record(root, "mnt_data", "archived", {"builder": "aws-ebs", "type": "ebs", "archive": "csis-mnt-data-archive"})
    run = make()                                            # declared active (the fixture)
    run.ctx.config["apply_storage"] = ["aws-east2-runtime"]
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    tf = "\n".join(p.read_text() for p in (run.generated / "storage" / "aws-ebs").rglob("*.tf"))
    assert 'snapshot_name = "csis-mnt-data-archive"' in tf
    lines = [ln for ln in command_lines((run.generated / "storage" / "run-storage.sh").read_text())
             if ln.split('"')[1] == "aws-ebs/storage-generation"]
    apply_i = next(i for i, ln in enumerate(lines) if "apply -input=false tfplan" in ln)
    restore = next(i for i, ln in enumerate(lines) if "bash restore-mnt_data.sh" in ln)
    assert restore > apply_i
    body = (run.generated / "storage" / "aws-ebs" / "storage-generation" / "restore-mnt_data.sh").read_text()
    assert "delete-snapshot" in body and "csis-mnt-data-archive" in body
    assert "--allow-destroy" not in next(ln for ln in lines if "gate-plan" in ln)


def test_archived_ebs_lookup_expects_the_snapshot_not_the_volume(prepared, monkeypatch):
    root, make = prepared
    _record(root, "mnt_data", "archived", {"builder": "aws-ebs", "type": "ebs", "archive": "csis-mnt-data-archive"})
    run = make()

    class FakeEC2:
        def __init__(self, snaps):
            self.snaps, self.calls = snaps, []

        def describe_snapshots(self, **kw):
            self.calls.append(("snapshots", kw)); return {"Snapshots": self.snaps}

        def describe_volumes(self, **kw):
            self.calls.append(("volumes", kw)); return {"Volumes": []}
    ec2 = FakeEC2([{"SnapshotId": "snap-1", "State": "completed", "VolumeSize": 100,
                    "Tags": [{"Key": "Name", "Value": "csis-mnt-data-archive"}]}])
    from cs_image_system.aws_tofu_ebs_instance_plugin import tf_storage_builder
    monkeypatch.setattr(tf_storage_builder, "aws_client", lambda service, cfg: ec2)   # patched where it is read (a top-level import)
    builder = run.ctx.storage_builders["aws-ebs"]
    storage = next(s for s in run.ctx.storages if s.get_name() == "mnt_data")
    rec = builder._lookup(storage)
    assert rec == {"id": "snap-1", "state": "archived", "size": 100, "archive": "snap-1", "snapshot_state": "completed",
                   "tags": {"Name": "csis-mnt-data-archive"}}
    assert ec2.calls[0][0] == "snapshots" and ec2.calls[0][1]["Filters"][0]["Values"] == ["csis-mnt-data-archive"]
    assert builder._lookup(storage) is not None and not any(c[0] == "volumes" for c in ec2.calls)
    ec2.snaps = []
    assert builder._lookup(storage) is None                 # archive gone: HARD missing for the state query


# ------------------------------------------------------ data lifecycles
#
# AWS-only (T040): the read model and the per-builder refusals are proven
# on the cloud double's bucket and disk; these keep the AWS family's own
# lifecycle words (S3 storage classes, EFS's transition to IA).

def _set_storage_lifecycle(root: Path, name: str, spec) -> None:
    for p in (root / "storages").glob("*.y*ml"):
        d = yaml.safe_load(p.read_text()) or {}
        changed = False
        for s in d.get("storages") or []:
            if s.get("name") == name:
                if spec is None:
                    s.pop("lifecycle", None)
                else:
                    s["lifecycle"] = spec
                changed = True
        if changed:
            p.write_text(yaml.safe_dump(d, sort_keys=False))


def test_declared_lifecycles_reach_the_modules_and_the_read_model(prepared):
    root, make = prepared
    run = make()                                            # the fixture declares both
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    s3 = "\n".join(p.read_text() for p in (run.generated / "storage" / "aws-s3").rglob("*.tf"))
    assert 'lifecycle_rules = [{' in s3 and '"storage_class" = "STANDARD_IA"' in s3 and '"transition_days" = 30' in s3
    efs = "\n".join(p.read_text() for p in (run.generated / "storage" / "aws-efs").rglob("*.tf"))
    assert 'transition_to_ia = "AFTER_30_DAYS"' in efs
    rm = run.ctx.meta_state.storage_read_model()["storages"]
    assert rm["default-bucket"]["lifecycle"] == {"transition_days": 30, "storage_class": "STANDARD_IA"}
    assert rm["efs-storage"]["lifecycle"] == {"ia_days": 30} and rm["mnt_data"]["lifecycle"] == {}


def test_lifecycle_declarations_are_validated_per_builder(prepared):
    root, make = prepared
    _set_storage_lifecycle(root, "mnt_data", {"ia_days": 30})               # EBS: no data lifecycle
    _set_storage_lifecycle(root, "default-bucket", {"transition_days": 30, "storage_class": "TAPE", "nope": 1})
    _set_storage_lifecycle(root, "efs-storage", {"ia_days": 45})
    run = make()
    summary = run.run(["storage"], apply=False)
    assert not summary.ok
    errs = "\n".join(summary.validation_errors)
    assert "'mnt_data'" in errs and "data lifecycle" in errs and "does not realize" in errs
    assert "unknown lifecycle keys ['nope']" in errs and "storage_class must be one of" in errs
    assert "lifecycle.ia_days must be one of" in errs
    _set_storage_lifecycle(root, "mnt_data", None)
    _set_storage_lifecycle(root, "default-bucket", {"expire_days": 0})
    _set_storage_lifecycle(root, "efs-storage", None)
    run = make()
    summary = run.run(["storage"], apply=False)
    assert not summary.ok and any("expire_days must be a positive int" in e for e in summary.validation_errors)


# ------------------------------------------------- the second backend

def test_the_instance_root_reads_storage_state_from_the_second_backend(prepared):
    """The instance root's own state is in the default backend; the
    storage state it binds to lives in the second, and the datasource says so."""
    root, make = prepared
    _bind_storage_root(root, VOLUMES, LOCAL_2)
    run = make()
    assert run.run(["identity", "storage", "instance-image"], apply=False).ok
    storage_backend = (run.generated / "storage" / VOLUMES / "storage-generation"
                       / f"{VOLUMES}-storage-generation.tfbackend.hcl").read_text()
    assert 'path = "../../../../state-2/docker_volume.tfstate"' in storage_backend
    inst = run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation"
    root_tf = (inst / f"{DOCKER_INSTANCE_BUILDER}-instance-generation.tf").read_text()
    datasource = root_tf[root_tf.index('data "terraform_remote_state" "docker_volume"'):]
    datasource = datasource[:datasource.index("}\n}") + 3]
    assert 'backend = "local"' in datasource and 'path = "../../../../state-2/docker_volume.tfstate"' in datasource
    own = (inst / f"{DOCKER_INSTANCE_BUILDER}-instance-generation.tfbackend.hcl").read_text()
    assert 'path = "../../../../state/tofu_docker.tfstate"' in own
