# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The core's rules that only a cloud-shaped runtime and its storages can
show, proven on the test kit's cloud double with no provider installed
(specification 007, research R6): the cases no other file of this suite
holds.

The core fixture declares the double beside the container double: the
runtime ``aloft`` (``test-cloud``), an instance root, a zonal single-attach
disk that can be archived (``aloft_data``) and a non-POSIX bucket with a
data lifecycle (``aloft_bucket``). The runtime is the test kit's; its
roots are the Terraform library's test support
(``cs_image_system.tofu_roots.testing``), which the kit never imports and
this test module hands to the kit's stub. The double's account lives in the
process, in two parts; each test seeds them after its run is made, through
``cloud_double.account()`` (networks, machines, images, sessions) and
``roots_testing.roots_account()`` (volumes, snapshots, buckets).

Each case says which row of R6 it proves: an archived disk's lookup; an
undeclared bucket's wipe and destroy, and a bucket's lookup; the zone
check over the fixture's own builders, and a declared zone reaching the
module call; a machine another configuration labels; an online check the
plugin fails in its own words; a storage type the OS builder does not
declare; the double itself. The rest of R6 is proven once, in the file of
its subject (specification 007, T110): archive, restore, single attach,
a bucket's wipe, data lifecycles and relabelling in
``test_cloud_double_storage_rules.py``; network facts and the login proof
through the runtime's tunnel in ``test_cloud_double_runtime_rules.py``;
the session agent, the dead end with neither key nor session, and the
base-image prerequisites in ``test_cloud_double_launch_and_capabilities.py``
and ``test_cloud_double_in_bake_prerequisites.py``.
"""
from __future__ import annotations

import importlib.metadata
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.base import power_state as ps
from cs_image_system.contract.lifecycles import Lifecycle
from cs_image_system.engine import loader
from cs_image_system.engine.read_models import record_storage_transitions
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"

OURS = "cs-image-core-test"                  # the core fixture's id
THEIRS = "another-configuration"
RUNTIME, DISK, BUCKET = "aloft", "aloft-disk", "aloft-bucket"
DATA, OBJECTS, MACHINE = "aloft_data", "aloft_bucket", "aloft-one"
OS_BUILDER = "base-aloft-10"
CFG = Path("cfg") / "cloud-double.yml"
STORAGES = Path("storages") / "cloud-double.yaml"
INSTANCES = Path("instances") / "cloud-double.yaml"
NETWORKING = {"network": "default", "security_groups": ["sg-relay"],
              "subnets": [{"name": "a", "subnet_id": "subnet-a", "is_default": True,
                           "availability_zone": "double-east-a"}]}

Mutation = Callable[[Path], None]


# ------------------------------------------------------------------ helpers

def _edit(root: Path, rel: Path | str, fn: Callable[[Any], Any]) -> None:
    path = root / rel
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _storage(root: Path, name: str, **fields: Any) -> None:
    """Set (or, given None, remove) fields of one declared storage."""
    def change(doc):
        for s in doc["storages"]:
            if s["name"] == name:
                for key, value in fields.items():
                    if value is None:
                        s.pop(key, None)
                    else:
                        s[key] = value
    _edit(root, STORAGES, change)


def _runtime(root: Path, **fields: Any) -> None:
    def change(doc):
        entry = next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME)
        for key, value in fields.items():
            if value is None:
                entry.pop(key, None)
            else:
                entry[key] = value
    _edit(root, CFG, change)


def _undeclare(root: Path, name: str) -> None:
    _edit(root, STORAGES, lambda doc: doc.update(storages=[s for s in doc["storages"] if s["name"] != name]))


def _record(root: Path, name: str, state: str, facts: dict[str, Any]) -> None:
    """Seed ``meta-state/storage-state.yaml`` as an earlier run would have."""
    path = root / "meta-state" / "storage-state.yaml"
    path.parent.mkdir(exist_ok=True)
    doc = yaml.safe_load(path.read_text()) if path.exists() else {}
    doc.setdefault("storages", {})[name] = {
        "state": state, "generation": 1, "facts": facts,
        "history": [{"from": None, "to": "active", "run": "seed", "generation": 1}]}
    path.write_text(yaml.safe_dump(doc, sort_keys=True))


def _commands(run: kit.Run, root_dir: str) -> list[str]:
    """The storage runner's command lines that run in one root."""
    text = (run.generated / "storage" / "run-storage.sh").read_text()
    return [ln for ln in kit.command_lines(text) if ln.split('"')[1] == f"{root_dir}/storage-generation"]


def _index(lines: list[str], needle: str) -> int:
    return next(i for i, ln in enumerate(lines) if needle in ln)


def _gate(lines: list[str]) -> str:
    return next(ln for ln in lines if "gate-plan" in ln)


def _text(directory: Path, pattern: str = "*") -> str:
    return "\n".join(p.read_text() for p in sorted(directory.rglob(pattern)) if p.is_file())


def _errors_naming(errors: list[str], *names: str) -> list[str]:
    return [e for e in errors if all(n in e for n in names)]


def _the(run: kit.Run, name: str):
    return next(s for s in run.ctx.storages if s.get_name() == name)


@pytest.fixture
def cloud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(mutate=None, *, dry_run=True)``: a fresh copy of the core
    fixture, changed by ``mutate``, loaded with both doubles registered."""
    runs: list[kit.Run] = []

    def make(mutate: Mutation | None = None, *, dry_run: bool = True) -> kit.Run:
        root = kit.copy_fixture(FIXTURE, tmp_path, f"config-{len(runs)}")
        if mutate is not None:
            mutate(root)
        stubs = () if runs else (double.stub,                      # the doubles are registered once per test
                                 cloud_double.with_roots(roots_testing.cloud_roots))
        run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=stubs, config_root=root, dry_run=dry_run)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for run in runs:
            run.restore_cwd()


# ------------------------------------------------- storage: an archived disk

def test_an_archived_disks_lookup_reads_the_archive_not_the_disk(cloud):
    run = cloud(lambda root: _record(root, DATA, "archived", {"builder": DISK, "type": "disk"}))
    builder = run.ctx.storage_builders[DISK]
    storage = _the(run, DATA)
    account = roots_testing.roots_account()
    account.volumes["vol-standing"] = {"id": "vol-standing", "name": DATA, "tags": {}}
    account.snapshots[builder.archive_name(storage)] = {"id": "snap-1", "tags": {}}
    found = builder.query_state()[DATA]
    assert found["present"] and found["state"] == "archived" and found["id"] == "snap-1"
    del account.snapshots[builder.archive_name(storage)]
    assert builder.query_state()[DATA]["present"] is False   # the archive gone: missing, whatever volume stands


# ------------------------------------------- storage: a non-POSIX bucket

def test_an_undeclared_bucket_is_a_whitelisted_destroy_with_its_wipe(cloud):
    def mutate(root):
        _record(root, OBJECTS, "active", {"builder": BUCKET, "type": "bucket"})
        _undeclare(root, OBJECTS)
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, BUCKET)
    assert _index(lines, f"{roots_testing.CLI} bucket wipe {OBJECTS}") < _index(lines, "gate-plan")
    assert f"--allow-destroy module.storage_{OBJECTS}" in _gate(lines)
    ms = run.ctx.meta_state
    run.ctx.config["apply_storage"] = [DISK]                  # another root applied
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    assert ms.storage_state(OBJECTS) == "active"
    run.ctx.config["apply_storage"] = [BUCKET]                # the bucket's own root applied
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    assert ms.storage_state(OBJECTS) == "destroyed"
    assert ms.storage_states()[OBJECTS]["history"][-1]["action"] == "undeclared"


def test_a_bucket_lookup_reads_its_own_bucket_and_leaves_another_configurations_alone(cloud):
    def second(root):
        _edit(root, STORAGES, lambda doc: doc["storages"].append(
            {"name": "aloft_more", "type": BUCKET, "runtime": RUNTIME, "public_read": True}))
    run = cloud(second)
    assert run.run(["storage"], apply=False).ok
    builder = run.ctx.storage_builders[BUCKET]
    account = roots_testing.roots_account()
    account.buckets["aloft_more"] = {"tags": {"csis_config": OURS}}
    found = builder.query_state()
    assert found["aloft_more"]["present"] and not found[OBJECTS]["present"]
    account.buckets[OBJECTS] = {"tags": {"csis_config": THEIRS}}
    theirs = builder.query_state()[OBJECTS]
    assert theirs["present"] is False and theirs["elsewhere"] == THEIRS
    model = run.ctx.meta_state.storage_read_model()["storages"]
    assert model[OBJECTS]["posix"] is False and model[DATA]["posix"] is True
    assert (model[DATA]["attachment_cardinality"], model[OBJECTS]["attachment_cardinality"]) == ("single", "many")


# ------------------------------------------------ storage: zones

def test_a_zonal_disk_in_another_zone_than_its_runtime_is_refused_and_a_regional_bucket_constrains_nothing(cloud):
    from cs_image_system.engine.commands.validate import check_availability_zones
    assert check_availability_zones(cloud().ctx) == []
    errors = [str(e) for e in check_availability_zones(
        cloud(lambda root: _storage(root, DATA, availability_zone="double-east-b")).ctx)]
    assert _errors_naming(errors, DATA, "double-east-a", "double-east-b"), errors
    assert check_availability_zones(
        cloud(lambda root: _storage(root, OBJECTS, availability_zone="double-east-b")).ctx) == []

    def instance_elsewhere(root):
        _edit(root, INSTANCES, lambda doc: doc["instances"][0].update(availability_zone="double-east-c"))
    errors = [str(e) for e in check_availability_zones(cloud(instance_elsewhere).ctx)]
    assert _errors_naming(errors, MACHINE, DATA), errors


def test_a_declared_zone_reaches_the_disks_module_call(cloud):
    def own_zone(root):
        _runtime(root, zone=None)
        _storage(root, DATA, availability_zone="double-east-b")
    run = cloud(own_zone)
    assert run.run(["storage"], apply=False).ok
    assert 'zone = "double-east-b"' in _text(run.generated / "storage" / DISK, "*.tf")
    run = cloud(lambda root: _storage(root, DATA, availability_zone=None))
    assert run.run(["storage"], apply=False).ok
    assert 'zone = "double-east-a"' in _text(run.generated / "storage" / DISK, "*.tf")   # the runtime's


# ------------------------------------------- another configuration's machine

def test_another_configurations_machine_is_not_ours_to_read_stop_or_retag(cloud):
    rtb = cloud().ctx.runtime_builders[RUNTIME]
    account = cloud_double.account()
    account.machines[MACHINE] = [cloud_double.Machine(id="m-theirs", image="img-theirs",
                                                      tags={"csis_config": THEIRS})]
    assert rtb.query_instance_boot_image(MACHINE) is None
    assert rtb.query_instance_power_state(MACHINE) == ps.ABSENT
    assert rtb.ssh_proxy_command(MACHINE) is None
    assert rtb.retag_instance(MACHINE, {"csis_config": OURS}) is False
    account.machines[MACHINE].append(cloud_double.Machine(id="m-legacy", image="img-legacy"))
    assert rtb.query_instance_boot_image(MACHINE) == "img-legacy"              # unlabelled: still ours
    assert rtb.instance_tags(MACHINE) == {}
    assert rtb.retag_instance(MACHINE, {"csis_config": OURS}) is True
    assert account.machines[MACHINE][1].tags == {"csis_config": OURS}
    assert account.machines[MACHINE][0].tags == {"csis_config": THEIRS}


# ------------------------------------------------------- runtime: network facts

def test_a_subnet_outside_the_network_fails_the_online_check_in_the_plugins_words(cloud):
    from typer.testing import CliRunner

    from cs_image_system.base import network_facts
    from cs_image_system.system.cli import app
    outside = {**NETWORKING, "subnets": [{**NETWORKING["subnets"][0], "subnet_id": "subnet-elsewhere"}]}
    run = cloud(lambda root: _runtime(root, networking=outside))
    with pytest.raises(network_facts.NetworkFactsError) as exc:
        network_facts.discover(run.ctx)
    assert exc.value.runtime == RUNTIME and isinstance(exc.value.__cause__, ValueError)
    assert "subnet-elsewhere" in str(exc.value)
    result = CliRunner().invoke(app, ["--root-dir", str(run.config_root), "validate", "--online"])
    assert result.exit_code != 0, result.output
    assert "subnet-elsewhere" in result.output and "Traceback" not in result.output


# --------------------------------------- runtime: the storage types it declares

def test_an_undeclared_storage_type_breaks_the_cycle(cloud):
    def mutate(root):
        _edit(root, Path("cfg") / "cloud-double.yml", lambda doc: doc["os_builders"][0].update(
            storage_types=["bucket"]))
    summary = cloud(mutate).run(["instance-image"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, DATA, "disk", OS_BUILDER), summary.validation_errors


# ------------------------------------------------------------- the double itself

def test_the_cloud_double_keeps_to_the_contract_and_is_never_installed():
    runtime, roots = cloud_double.CloudDoubleMetadata(), roots_testing.CloudDoubleRootsMetadata()
    for group, md in (("runtime", runtime), ("instance", roots)):
        loader.check_conformance(cloud_double.CLOUD, md)
        loader.check_group(cloud_double.CLOUD, group, [md])
        loader.check_kinds(cloud_double.CLOUD, [md])
    words = {key.name for key in loader.installed_registry().registration_keys()}
    assert not words & {cloud_double.CLOUD, roots_testing.ROOTS, roots_testing.DISK, roots_testing.BUCKET}
    points = [ep for ep in importlib.metadata.entry_points() if ep.group.startswith("cs_image_system")]
    modules = (cloud_double.__name__, roots_testing.__name__, roots_testing.CloudDoubleRootsMetadata.__module__)
    assert points and not [ep for ep in points if any(m in ep.value for m in modules)]
