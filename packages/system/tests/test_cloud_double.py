# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The core's rules that only a cloud-shaped runtime and its storages can
show, proven on the test kit's cloud double with no provider installed
(specification 007, research R6).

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

Each case says which row of R6 it proves: archive and restore with their
transitions; the single-attach refusal; a bucket's wipe before its destroy
and its lookup; data lifecycle rules; zonal storage and the zone check;
relabelling a storage and an instance in place; network facts (refused
offline, discovered online, recorded, adopted); an SSH proxy command and a
baked session agent; the base-image prerequisites a storage type declares.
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
RUNTIME, DISK, BUCKET, ROOTS = "aloft", "aloft-disk", "aloft-bucket", "aloft-roots"
DATA, OBJECTS, MACHINE = "aloft_data", "aloft_bucket", "aloft-one"
OS_BUILDER, IMAGE_BUILDER = "base-aloft-10", "pckr-aloft"
CFG = Path("cfg") / "cloud-double.yml"
STORAGES = Path("storages") / "cloud-double.yaml"
INSTANCES = Path("instances") / "cloud-double.yaml"
FACTS = Path("meta-state") / "runtime-facts.yaml"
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


def _no_instances(root: Path) -> None:
    _edit(root, INSTANCES, lambda doc: doc.update(instances=[]))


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


def _record_facts(root: Path, checked_at: str = kit.FIXED_CHECKED_AT) -> None:
    """``meta-state/runtime-facts.yaml`` as if a real run had checked the
    double's declared networking, derived from the tree's own declaration."""
    doc = yaml.safe_load((root / CFG).read_text())
    net = next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME)["networking"]
    facts = {"network": net["network"], "subnets": [s["subnet_id"] for s in net["subnets"]],
             "security_groups": list(net.get("security_groups") or []), "checked_at": checked_at}
    (root / FACTS).parent.mkdir(exist_ok=True)
    (root / FACTS).write_text(yaml.safe_dump({"runtimes": {RUNTIME: facts}}))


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


# ------------------------------------------------- storage: archive and restore

def test_archiving_a_disk_snapshots_first_then_plans_its_whitelisted_destroy(cloud):
    def mutate(root):
        _no_instances(root)                                   # an attached storage cannot be archived
        _record(root, DATA, "active", {"builder": DISK, "type": "disk"})
        _storage(root, DATA, state="archived")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, DISK)
    assert _index(lines, f"bash archive-{DATA}.sh") < _index(lines, "plan -input=false")
    assert f"--allow-destroy module.storage_{DATA}" in _gate(lines)
    assert f'module "storage_{DATA}"' not in _text(run.generated / "storage" / DISK, "*.tf")
    run.ctx.config["apply_storage"] = [RUNTIME]
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    entry = run.ctx.meta_state.storage_states()[DATA]
    assert entry["state"] == "archived"
    assert entry["facts"]["archive"] == run.ctx.storage_builders[DISK].archive_name(_the(run, DATA))


def test_restoring_a_disk_creates_it_from_the_archive_then_deletes_the_archive(cloud):
    archive: dict[str, str] = {}

    def mutate(root):
        _record(root, DATA, "archived", {"builder": DISK, "type": "disk", "archive": "the-archive"})
    run = cloud(mutate)                                       # declared active (the fixture)
    archive["name"] = run.ctx.storage_builders[DISK].archive_name(_the(run, DATA))
    run.ctx.config["apply_storage"] = [RUNTIME]
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    assert f'snapshot_name = "{archive["name"]}"' in _text(run.generated / "storage" / DISK, "*.tf")
    lines = _commands(run, DISK)
    assert _index(lines, f"bash restore-{DATA}.sh") > _index(lines, "apply -input=false tfplan")
    assert "--allow-destroy" not in _gate(lines)


def test_destroying_an_archived_disk_deletes_the_archive_and_whitelists_nothing(cloud):
    def mutate(root):
        _no_instances(root)
        _record(root, DATA, "archived", {"builder": DISK, "type": "disk", "archive": "the-archive"})
        _storage(root, DATA, state="destroyed")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, DISK)
    assert any(f"bash unarchive-{DATA}.sh" in ln for ln in lines)
    assert "--allow-destroy" not in _gate(lines)


def test_archived_is_refused_where_the_builder_cannot_archive_and_where_the_disk_is_attached(cloud):
    def mutate(root):
        _record(root, DATA, "active", {"builder": DISK, "type": "disk"})
        _record(root, OBJECTS, "active", {"builder": BUCKET, "type": "bucket"})
        _storage(root, DATA, state="archived")                # aloft-one attaches it
        _storage(root, OBJECTS, state="archived")             # a bucket does not archive
    run = cloud(mutate)
    summary = run.run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, OBJECTS, "archived"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, DATA, MACHINE, "archived"), summary.validation_errors


def test_an_archive_is_recorded_only_under_an_enabled_apply(cloud):
    def mutate(root):
        _no_instances(root)
        _record(root, DATA, "active", {"builder": DISK, "type": "disk"})
        _storage(root, DATA, state="archived")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)                # the apply step runs; the flag stays off
    assert summary.ok, summary.validation_errors or summary.error
    state = yaml.safe_load((run.meta_state / "storage-state.yaml").read_text())["storages"][DATA]
    assert state["state"] == "active" and state["history"][-1]["run"] == "seed"
    model = yaml.safe_load((run.meta_state / "storage.yaml").read_text())["storages"][DATA]
    assert (model["requested_state"], model["current_state"]) == ("archived", "active")
    run.ctx.config["apply_storage"] = True
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    state = yaml.safe_load((run.meta_state / "storage-state.yaml").read_text())["storages"][DATA]
    assert state["state"] == "archived" and state["history"][-1]["run"] == run.ctx.run_id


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


# ---------------------------------------------------- storage: single attach

def test_single_attach_refusal_names_the_multi_host_builders(cloud):
    assert cloud().run(["storage"], apply=False).ok           # one instance attaches the disk: fine

    def second(root):
        _edit(root, INSTANCES, lambda doc: doc["instances"].append(
            {"name": "aloft-two", "image": "imgfile-aloft", "runtime": RUNTIME, "type": ROOTS,
             "storages": [{"name": DATA, "mount_point": "/mnt/data"}]}))
    summary = cloud(second).run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, DATA, MACHINE, "aloft-two", BUCKET), summary.validation_errors


# ------------------------------------------- storage: a non-POSIX bucket

def test_destroying_a_bucket_wipes_it_before_the_whitelisted_destroy(cloud):
    def mutate(root):
        _record(root, OBJECTS, "active", {"builder": BUCKET, "type": "bucket"})
        _storage(root, OBJECTS, state="destroyed")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, BUCKET)
    wipe = _index(lines, f"{roots_testing.CLI} bucket wipe {OBJECTS}")
    assert wipe < _index(lines, "gate-plan")
    assert f"--allow-destroy module.storage_{OBJECTS}" in _gate(lines)
    assert "--allow-destroy" not in _gate(_commands(run, DISK))
    assert f'module "storage_{OBJECTS}"' not in _text(run.generated / "storage" / BUCKET, "*.tf")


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


# --------------------------------------------------- storage: data lifecycles

def test_declared_lifecycles_reach_the_module_call_and_the_read_model(cloud):
    run = cloud()                                             # the fixture declares the bucket's
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    tf = _text(run.generated / "storage" / BUCKET, "*.tf")
    assert "lifecycle_rules" in tf and '"tier" = "cool"' in tf and '"transition_days" = 30' in tf
    model = run.ctx.meta_state.storage_read_model()["storages"]
    assert model[OBJECTS]["lifecycle"] == {"transition_days": 30, "tier": "cool"}
    assert model[DATA]["lifecycle"] == {}


def test_lifecycle_declarations_are_validated_per_builder(cloud):
    def wrong(root):
        _storage(root, DATA, lifecycle={"transition_days": 30})                       # a disk has none
        _storage(root, OBJECTS, lifecycle={"transition_days": 30, "tier": "tape", "nope": 1})
    summary = cloud(wrong).run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, DATA, "lifecycle"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, OBJECTS, "nope"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, OBJECTS, "tape"), summary.validation_errors
    summary = cloud(lambda root: _storage(root, OBJECTS, lifecycle={"expire_days": 0})).run(["storage"], apply=False)
    assert not summary.ok and _errors_naming(summary.validation_errors, OBJECTS, "expire_days")


def test_the_state_query_reports_a_declared_lifecycle_the_bucket_lacks(cloud):
    from cs_image_system.engine.state_query import DRIFT_STALE, storage_drift
    run = cloud(lambda root: _record(root, OBJECTS, "active", {"builder": BUCKET, "type": "bucket"}))
    builder = run.ctx.storage_builders[BUCKET]
    account = roots_testing.roots_account()
    account.buckets[OBJECTS] = {"tags": {"csis_config": OURS}, "rules": []}
    drift = storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]})
    assert [(d.name, d.drift) for d in drift] == [(OBJECTS, DRIFT_STALE)]
    account.buckets[OBJECTS]["rules"] = ["csis"]
    assert storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]}) == []
    del account.buckets[OBJECTS]["rules"]                     # nothing reported: no claim
    assert storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]}) == []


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


# ------------------------------------------- relabelling a storage and an instance

def test_relabel_gives_the_id_to_a_standing_disk_and_machine_that_lack_it(cloud):
    from cs_image_system.engine.commands.relabel import relabel, relabel_plan
    run = cloud(dry_run=False)
    account, storages = cloud_double.account(), roots_testing.roots_account()
    storages.volumes["vol-standing"] = {"id": "vol-standing", "name": DATA, "tags": {}}
    storages.buckets[OBJECTS] = {"tags": {"csis_config": THEIRS}}
    account.machines[MACHINE] = [cloud_double.Machine(id="m-1", image="img-1")]
    run.ctx.meta_state.record_launch_params(MACHINE, {"launched": True, "hostname": "aloft-one-001"})
    plan = relabel_plan(run.ctx, RUNTIME)
    assert {(r.kind, r.build_id, r.series) for r in plan} == {
        ("storage", "vol-standing", DATA), ("instance", "aloft-one-001", MACHINE)}   # the bucket is theirs
    done = relabel(run.ctx, RUNTIME)
    assert done and all(r.retagged for r in done)
    assert account.machines[MACHINE][0].tags["csis_config"] == OURS
    assert storages.volumes["vol-standing"]["tags"]["csis_config"] == OURS
    assert storages.buckets[OBJECTS]["tags"]["csis_config"] == THEIRS                 # theirs, untouched
    assert relabel_plan(run.ctx, RUNTIME) == []                                       # now ours: nothing to relabel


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

def test_validate_online_discovers_records_and_the_next_load_adopts_it(cloud):
    from cs_image_system.engine.commands.run_lifecycles import validate_only
    run = cloud(lambda root: _runtime(root, networking=NETWORKING))
    assert _errors_naming(validate_only(run.ctx), RUNTIME, "--online")            # nothing recorded: refused offline
    assert validate_only(run.ctx, online=True) == []
    recorded = yaml.safe_load((run.config_root / FACTS).read_text())["runtimes"][RUNTIME]
    assert recorded["network"] == cloud_double.account().default_network
    assert recorded["subnets"] == ["subnet-a"] and recorded["security_groups"] == ["sg-relay"]
    again = kit.load_context(run.config_root)
    assert again.network_facts_problems == []
    assert again.runtime_builders[RUNTIME].model.networking.network == cloud_double.account().default_network


def test_a_load_asks_the_account_nothing_and_stale_facts_are_errors(cloud, monkeypatch):
    from cs_image_system.engine.commands.run_lifecycles import validate_only

    def forbidden(self):
        raise AssertionError("a load or a dry run asked the account")

    def mutate(root):
        _runtime(root, networking=NETWORKING)
        _record_facts(root)
    run = cloud(mutate)
    monkeypatch.setattr(cloud_double.CloudDouble, "network_facts", forbidden)
    assert validate_only(run.ctx) == []
    summary = run.run("all", apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    data = yaml.safe_load((run.config_root / FACTS).read_text())
    data["runtimes"][RUNTIME]["security_groups"] = []                              # declared, never checked
    (run.config_root / FACTS).write_text(yaml.safe_dump(data))
    errors = validate_only(kit.load_context(run.config_root))
    assert _errors_naming(errors, RUNTIME, "sg-relay"), errors
    _record_facts(run.config_root)                                                # checked net-default ...
    _runtime(run.config_root, networking={**NETWORKING, "network": "net-other"})  # ... which changed since
    errors = validate_only(kit.load_context(run.config_root))
    assert _errors_naming(errors, RUNTIME, "net-other"), errors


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


def test_a_real_run_discovers_and_refreshes_checked_at(cloud):
    def mutate(root):
        _runtime(root, networking=NETWORKING)
        _record_facts(root)
    run = cloud(mutate, dry_run=False)
    summary = run.run("base-image", apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    after = yaml.safe_load((run.config_root / FACTS).read_text())["runtimes"][RUNTIME]
    assert after["checked_at"] != kit.FIXED_CHECKED_AT and after["subnets"] == ["subnet-a"]


# ------------------------------------- runtime: a session agent and an SSH proxy

def _base_build(run: kit.Run, builder: str) -> str:
    return _text(run.generated / "base-image" / builder, "*.pkr.hcl")


def _no_admin_keys(root: Path) -> None:
    _edit(root, Path("cfg") / "_config.yml", lambda doc: doc["config"].update(admin_public_keys=[]))


def test_the_session_agent_is_baked_verified_and_wired_to_launched_machines(cloud):
    run = cloud()
    summary = run.run(["base-image", "instance-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    rtb = run.ctx.runtime_builders[RUNTIME]
    build = _base_build(run, IMAGE_BUILDER)
    for line in [*rtb.session_agent_commands("alma-linux"), *rtb.session_verify_commands("alma-linux")]:
        assert line in build, line
    container = _base_build(run, "pckr")
    assert not any(line in container for line in rtb.session_agent_commands("alma-linux") if not line.startswith("#"))
    roots = _text(run.generated / "instance-image" / ROOTS, "*.tf")
    assert f'session_profile = "{run.ctx.runtime_builders[RUNTIME].session_instance_profile()}"' in roots
    launch = yaml.safe_load((run.meta_state / "launch-params.yaml").read_text())
    assert launch["instances"][MACHINE]["session"] == rtb.session_mechanism()


def test_no_key_and_no_session_is_a_dead_end(cloud):
    """With no admin key, the session is the cloud double's base image's
    only way in; without it, that base image is a dead end (N9). (The
    container double's base image, which has no session, is one either way.)"""
    summary = cloud(_no_admin_keys).run(["base-image"], apply=False)
    assert not _errors_naming(summary.validation_errors, OS_BUILDER, "N9"), summary.validation_errors

    def mutate(root):
        _no_admin_keys(root)
        _runtime(root, session_mechanism=None, session_instance_profile=None)
    summary = cloud(mutate).run(["base-image"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, OS_BUILDER, "N9"), summary.validation_errors


def test_the_login_proof_tunnels_through_the_runtimes_session_and_skips_a_stopped_machine(cloud, monkeypatch):
    from cs_image_system.engine.commands import login_proof as lp
    from cs_image_system.posix_identity_plugin import ssh_login
    user = "unity_uniform"

    def proof_user(root):
        users = root / "groups" / "users.yaml"
        old = f"- name: {user}\n  type: posix-users\n"
        assert old in users.read_text()
        users.write_text(users.read_text().replace(old, old + "  is_service_account: true\n"))
    run = cloud(proof_user)
    account = cloud_double.account()
    account.machines[MACHINE] = [cloud_double.Machine(id="m-1", image="img-1")]
    run.ctx.meta_state.record_launch_params(MACHINE, {"launched": True, "hostname": "aloft-one-001"})
    calls: list[list[str]] = []

    def fake_ssh(args, timeout=120):
        calls.append(list(args))
        return 0, f"uid=3202({user}) gid=3202({user}) groups=3202({user}),3101(pxgroup)\n"
    monkeypatch.setattr(ssh_login, "run_ssh", fake_ssh)
    monkeypatch.setenv(ssh_login.PROOF_KEY_ENV, "-----BEGIN " + "OPENSSH PRIVATE KEY-----\nZmFrZQ==\n")
    records = lp.login_proof(run.ctx, runtime=RUNTIME)
    assert [r["instance"] for r in records] == [MACHINE]
    assert records[0]["ok"], records[0]
    proxy = next(a for a in calls[0] if a.startswith("ProxyCommand="))
    assert f"{cloud_double.CLI} session tunnel" in proxy and "m-1" in proxy
    account.machines[MACHINE][0].state = "stopped"
    calls.clear()
    records = lp.login_proof(run.ctx, [MACHINE])
    assert records[0]["skipped"] and not records[0]["ok"] and calls == []
    assert account.machines[MACHINE][0].state == "stopped"                     # never started
    rtb = run.ctx.runtime_builders[RUNTIME]
    assert rtb.ssh_proxy_command(MACHINE) is None
    with pytest.raises(RuntimeError):
        rtb.run_session_command(MACHINE, "true")


# --------------------------------------- runtime: base-image prerequisites

def test_a_base_image_bakes_the_prerequisites_of_the_storage_types_it_declares_on_its_runtime(cloud):
    from cs_image_system.base.capabilities import declared_capabilities
    run = cloud()
    summary = run.run(["base-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    build, container = _base_build(run, IMAGE_BUILDER), _base_build(run, "pckr")
    for name in (DISK, BUCKET):
        builder = run.ctx.storage_builders[name]
        for line in [*builder.base_image_prerequisites("alma-linux"), *builder.verify_commands("alma-linux")]:
            assert line in build, line
    bucket = run.ctx.storage_builders[BUCKET]
    assert not any(line in container for line in bucket.base_image_prerequisites("alma-linux"))
    assert set(declared_capabilities(run.ctx, OS_BUILDER, RUNTIME)["storage_types"]) == {"disk", "bucket"}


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
