# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The storage proofs a docker volume cannot show, moved off AWS onto the
test kit's cloud double (specification 007, T018, research R6), with no
provider installed.

Each case came from a file of the shared suite that proved it through the
AWS family, and keeps what that case asserted of the core:

* ``tests/test_storage_semantics.py``: the single-attach refusal naming
  the multi-host builders; archiving a disk (snapshot first, a
  whitelisted destroy, the archive recorded), restoring it (after the
  apply) and destroying an archived one (the archive deleted, nothing
  whitelisted); declared data lifecycles reaching the module call and the
  read model, refused per builder, and reported by the state query when
  the resource lacks one;
* ``tests/test_storage_state_machine.py``: the read model's cardinality,
  POSIX and public_read fields; archiving refused while attached; archive
  and restore legal when unattached and recorded only under an enabled
  apply; the plugin's transition action (a bucket's wipe) before a
  whitelisted destroy; single-attach cardinality;
* ``tests/test_availability_zones.py``: the zone check's rules over
  stand-ins (its words made neutral);
* ``tests/test_configuration_ownership.py``: ``lineage relabel`` giving
  the id to a standing storage and machine that lack it.

Where ``test_cloud_double.py`` held a case on the same subject, the two
are one case here, holding what either asserted (specification 007,
T110); a refusal is asserted by the names its message carries.

The core fixture declares the double (runtime ``aloft``, the zonal
single-attach disk ``aloft_data`` that can be archived, attached by
``aloft-one``, and the non-POSIX bucket ``aloft_bucket`` with a data
lifecycle); a case that needs more declares it in its own copy.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from types import SimpleNamespace
from typing import TYPE_CHECKING, Any, cast

import pytest
import yaml

from cs_image_system.contract.lifecycles import Lifecycle
from cs_image_system.engine.commands.validate import check_availability_zones
from cs_image_system.engine.read_models import record_storage_transitions
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

if TYPE_CHECKING:
    from cs_image_system.base.run_context import RunContext

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"

OURS = "cs-image-core-test"                  # the core fixture's id
THEIRS = "another-configuration"
RUNTIME, DISK, BUCKET, ROOTS = "aloft", "aloft-disk", "aloft-bucket", "aloft-roots"
DATA, OBJECTS, MACHINE = "aloft_data", "aloft_bucket", "aloft-one"
#: a second bucket a case declares in its own copy
MORE = "aloft_more"
STORAGES = Path("storages") / "cloud-double.yaml"
INSTANCES = Path("instances") / "cloud-double.yaml"
DISK_FACTS = {"builder": DISK, "type": "disk"}
BUCKET_FACTS = {"builder": BUCKET, "type": "bucket"}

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


def _more_bucket(root: Path, **fields: Any) -> None:
    _edit(root, STORAGES, lambda doc: doc["storages"].append(
        {"name": MORE, "type": BUCKET, "runtime": RUNTIME, "public_read": True, **fields}))


def _second_machine(root: Path) -> None:
    """``aloft-two`` attaches the disk ``aloft-one`` already attaches."""
    _edit(root, INSTANCES, lambda doc: doc["instances"].append(
        {"name": "aloft-two", "image": "imgfile-aloft", "runtime": RUNTIME, "type": ROOTS,
         "storages": [{"name": DATA, "mount_point": "/mnt/data"}]}))


def _no_instances(root: Path) -> None:
    _edit(root, INSTANCES, lambda doc: doc.update(instances=[]))


def _record(root: Path, name: str, state: str, facts: dict[str, Any] | None = None) -> None:
    """Seed ``meta-state/storage-state.yaml`` as an earlier run would have."""
    path = root / "meta-state" / "storage-state.yaml"
    path.parent.mkdir(exist_ok=True)
    doc = yaml.safe_load(path.read_text()) if path.exists() else {}
    doc.setdefault("storages", {})[name] = {
        "state": state, "generation": 1, **({"facts": facts} if facts else {}),
        "history": [{"from": None, "to": state, "run": "seed", "generation": 1}]}
    path.write_text(yaml.safe_dump(doc, sort_keys=True))


def _commands(run: kit.Run, root_dir: str) -> list[str]:
    """The storage runner's command lines that run in one root."""
    text = (run.generated / "storage" / "run-storage.sh").read_text()
    return [ln for ln in kit.command_lines(text) if ln.split('"')[1] == f"{root_dir}/storage-generation"]


def _index(lines: list[str], needle: str) -> int:
    return next(i for i, ln in enumerate(lines) if needle in ln)


def _gate(lines: list[str]) -> str:
    return next(ln for ln in lines if "gate-plan" in ln)


def _tf(run: kit.Run, builder: str) -> str:
    return "\n".join(p.read_text() for p in sorted((run.generated / "storage" / builder).rglob("*.tf")))


def _the(run: kit.Run, name: str):
    return next(s for s in run.ctx.storages if s.get_name() == name)


def _errors_naming(errors: list[str], *names: str) -> list[str]:
    return [e for e in errors if all(n in e for n in names)]


def _state(run: kit.Run) -> dict[str, Any]:
    return yaml.safe_load((run.meta_state / "storage-state.yaml").read_text())["storages"]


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


# ---------------------------------------------- from tests/test_storage_semantics.py

def test_single_attach_refusal_names_the_multi_host_builders(cloud):
    """Single-attach cardinality (N16): one machine attaches the disk, a
    second is refused, naming both machines and the multi-host builders
    that would serve instead."""
    assert cloud().run(["storage"], apply=False).ok           # one instance attaches the disk: fine
    summary = cloud(_second_machine).run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, "N16", DATA, MACHINE, "aloft-two", BUCKET), \
        summary.validation_errors


def test_archiving_a_disk_snapshots_first_and_destroys_it(cloud):
    def mutate(root):
        _no_instances(root)                                     # aloft-one attaches the disk (N21: unattached only)
        _record(root, DATA, "active", DISK_FACTS)
        _storage(root, DATA, state="archived")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, DISK)
    assert _index(lines, f"bash archive-{DATA}.sh") < _index(lines, "plan -input=false")
    assert f"--allow-destroy module.storage_{DATA}" in _gate(lines)
    archive = run.ctx.storage_builders[DISK].archive_name(_the(run, DATA))
    body = (run.generated / "storage" / DISK / "storage-generation" / f"archive-{DATA}.sh").read_text()
    assert f"snapshot create --disk {DATA} --name {archive}" in body   # the plugin's snapshot, written into the root
    assert f"snapshot exists --name {archive} && exit 0" in body          # and made once: a rerun stops at the guard
    tf = _tf(run, DISK)
    assert f'module "storage_{DATA}"' not in tf and "ARCHIVED" in tf
    run.ctx.config["apply_storage"] = [RUNTIME]
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    entry = run.ctx.meta_state.storage_states()[DATA]
    assert entry["state"] == "archived" and entry["facts"]["archive"] == archive


def test_restoring_a_disk_creates_it_from_the_snapshot_then_deletes_it(cloud):
    run = cloud(lambda root: _record(root, DATA, "archived", {**DISK_FACTS, "archive": "the-archive"}))
    archive = run.ctx.storage_builders[DISK].archive_name(_the(run, DATA))   # declared active (the fixture)
    run.ctx.config["apply_storage"] = [RUNTIME]
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    assert f'snapshot_name = "{archive}"' in _tf(run, DISK)
    lines = _commands(run, DISK)
    assert _index(lines, f"bash restore-{DATA}.sh") > _index(lines, "apply -input=false tfplan")
    body = (run.generated / "storage" / DISK / "storage-generation" / f"restore-{DATA}.sh").read_text()
    assert f"snapshot delete --name {archive}" in body      # the archive is deleted once restored
    assert "snapshot create" not in body                    # and never made again
    assert "--allow-destroy" not in _gate(lines)


def test_destroying_an_archived_disk_deletes_the_archive_and_whitelists_nothing(cloud):
    def mutate(root):
        _no_instances(root)
        _record(root, DATA, "archived", {**DISK_FACTS, "archive": "the-archive"})
        _storage(root, DATA, state="destroyed")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)
    assert summary.ok, summary.validation_errors or summary.error
    lines = _commands(run, DISK)
    assert any(f"bash unarchive-{DATA}.sh" in ln for ln in lines)
    assert "--allow-destroy" not in _gate(lines)


def test_declared_lifecycles_reach_the_modules_and_the_read_model(cloud):
    run = cloud()                                            # the fixture declares the bucket's
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    tf = _tf(run, BUCKET)
    assert "lifecycle_rules = [{" in tf and '"tier" = "cool"' in tf and '"transition_days" = 30' in tf
    rm = run.ctx.meta_state.storage_read_model()["storages"]
    assert rm[OBJECTS]["lifecycle"] == {"transition_days": 30, "tier": "cool"}
    assert rm[DATA]["lifecycle"] == {}


def test_lifecycle_declarations_are_validated_per_builder(cloud):
    def wrong(root):
        _storage(root, DATA, lifecycle={"transition_days": 30})                     # a disk: no data lifecycle
        _storage(root, OBJECTS, lifecycle={"transition_days": 30, "tier": "tape", "nope": 1})
    summary = cloud(wrong).run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, DATA, "lifecycle"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, OBJECTS, "nope"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, OBJECTS, "tape"), summary.validation_errors
    summary = cloud(lambda root: _storage(root, OBJECTS, lifecycle={"expire_days": 0})).run(["storage"], apply=False)
    assert not summary.ok and _errors_naming(summary.validation_errors, OBJECTS, "expire_days")


def test_the_state_query_reports_a_declared_lifecycle_the_bucket_lacks(cloud):
    """Through the bucket builder's own lookup: a declared lifecycle the
    bucket does not carry is stale; carried, nothing; a provider that
    reports nothing makes no claim."""
    from cs_image_system.engine.state_query import DRIFT_STALE, storage_drift
    run = cloud(lambda root: _record(root, OBJECTS, "active", BUCKET_FACTS))
    builder = run.ctx.storage_builders[BUCKET]
    account = roots_testing.roots_account()
    account.buckets[OBJECTS] = {"tags": {"csis_config": OURS}, "rules": []}
    drift = storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]})
    assert [(d.name, d.drift) for d in drift] == [(OBJECTS, DRIFT_STALE)]
    account.buckets[OBJECTS]["rules"] = ["csis"]
    assert storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]}) == []
    del account.buckets[OBJECTS]["rules"]                     # nothing reported: no claim
    assert storage_drift(run.ctx, {OBJECTS: builder.query_state()[OBJECTS]}) == []


# ---------------------------------------------- from tests/test_storage_state_machine.py

def test_storage_read_model_is_the_instance_inventory(cloud):
    run = cloud()
    assert run.run(["storage"], apply=False).ok
    st = yaml.safe_load((run.meta_state / "storage.yaml").read_text())["storages"]
    assert st[DATA]["type"] == "disk"
    assert st[DATA]["attachment_cardinality"] == "single"
    assert st[DATA]["allowed_groups"] == ["pxgroup"]
    assert st[DATA]["attachments"] == [MACHINE]
    assert st[DATA]["requested_state"] == "active"
    assert st[DATA]["current_state"] is None  # never applied yet
    assert st[OBJECTS]["public_read"] is True and st[OBJECTS]["posix"] is False


def test_archived_is_refused_where_the_builder_cannot_archive_and_where_the_disk_is_attached(cloud):
    def mutate(root):
        _record(root, DATA, "active", DISK_FACTS)
        _record(root, OBJECTS, "active", BUCKET_FACTS)
        _storage(root, DATA, state="archived")                # aloft-one attaches it
        _storage(root, OBJECTS, state="archived")             # a bucket does not archive
    summary = cloud(mutate).run(["storage"], apply=False)
    assert not summary.ok
    assert _errors_naming(summary.validation_errors, OBJECTS, "archived"), summary.validation_errors
    assert _errors_naming(summary.validation_errors, DATA, MACHINE, "archived"), summary.validation_errors


def test_archive_and_restore_are_legal_when_unattached(cloud):
    def mutate(root):
        _no_instances(root)
        _record(root, DATA, "active")
        _storage(root, DATA, state="archived")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors
    # archived: the resource is retained, the read-model shows requested vs current
    model = yaml.safe_load((run.meta_state / "storage.yaml").read_text())
    assert model["storages"][DATA] == {**model["storages"][DATA],
                                       "requested_state": "archived",
                                       "current_state": "active"}
    # truthful-recorders (finding 21): the recorder refuses to write a
    # reality-claiming record while the apply flag is off ...
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    assert _state(run)[DATA]["state"] == "active"  # unchanged
    # ... and records only under an enabled apply
    run.ctx.config["apply_storage"] = True
    record_storage_transitions(run.ctx, Lifecycle.STORAGE)
    state = _state(run)
    assert state[DATA]["state"] == "archived"
    assert state[DATA]["history"][-1]["to"] == "archived"
    assert state[DATA]["history"][-1]["run"] == run.ctx.run_id


def test_apply_off_run_records_no_transitions(cloud):
    """truthful-recorders (finding 21): a full storage run with the apply
    flag off leaves storage-state.yaml exactly as seeded -- the after-apply
    hook must not write reality-claiming records without a real apply."""
    def mutate(root):
        _no_instances(root)
        _record(root, DATA, "active")
        _storage(root, DATA, state="archived")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=True)  # apply step runs; flag stays false
    assert summary.ok, summary.validation_errors
    state = _state(run)
    assert state[DATA]["state"] == "active"
    assert state[DATA]["history"][-1]["run"] == "seed"


def test_destroy_transition_fires_plugin_action_and_whitelists_only_that_destroy(cloud):
    def mutate(root):
        _record(root, OBJECTS, "active")
        _storage(root, OBJECTS, state="destroyed")
    run = cloud(mutate)
    summary = run.run(["storage"], apply=False)
    assert summary.ok, summary.validation_errors
    bucket = kit.tree(run.generated / "storage" / BUCKET / "storage-generation")
    call = bucket[f"{BUCKET}-storage-generation-storage-{OBJECTS}.tf"]
    assert f'module "storage_{OBJECTS}"' not in call and "DESTROYED (tombstone" in call
    cmds = kit.command_lines((run.generated / "storage" / "run-storage.sh").read_text())
    assert any(f"{roots_testing.CLI} bucket wipe {OBJECTS}" in c for c in cmds)
    lines = _commands(run, BUCKET)                            # the wipe runs before the bucket's gate
    assert _index(lines, f"{roots_testing.CLI} bucket wipe {OBJECTS}") < _index(lines, "gate-plan")
    gates = [c for c in cmds if "gate-plan" in c]
    bucket_gate = next(c for c in gates if f'cd "{BUCKET}/storage-generation"' in c)
    assert f"--allow-destroy module.storage_{OBJECTS}" in bucket_gate
    for other in (c for c in gates if c is not bucket_gate):
        assert "--allow-destroy" not in other


# ---------------------------------------------- from tests/test_availability_zones.py
#
# An availability zone is declared, never inferred, and a set that is not
# compatible is refused at validate. Compatible, not identical: an unset
# zone constrains nothing, and a REGIONAL storage constrains nothing
# either. What is refused is more than one distinct zone across an
# instance, the zonal storages it mounts, and its runtime's subnet --
# because a zone is a replace-forcing attribute, so the alternative to
# this refusal is a plan that destroys and recreates a volume. The check
# reads four collections off the context; stand-ins carrying those are
# the whole fixture it needs.

def _ctx(*, storages=None, instances=None, runtimes=None, builders=None) -> RunContext:
    # storages and instances are LISTS on the real context; the builders are
    # dicts keyed by name
    return cast("RunContext", SimpleNamespace(
        storages=list((storages or {}).values()),
        instances=list((instances or {}).values()),
        runtime_builders=runtimes or {}, storage_builders=builders or {}))


def _zoned_storage(name, *, type_=DISK, runtime=RUNTIME, zone=None):
    return SimpleNamespace(availability_zone=zone, runtime=runtime,
                           get_type=lambda: type_, get_name=lambda: name)


def _instance(name, *, runtime=RUNTIME, zone=None, storages=()):
    return SimpleNamespace(availability_zone=zone, runtime=runtime,
                           storages=[SimpleNamespace(name=s) for s in storages],
                           get_name=lambda: name)


def _runtime(*, subnet_zone=None, default_zone=None, subnet_name="a"):
    subnet = SimpleNamespace(availability_zone=subnet_zone, get_name=lambda: subnet_name)
    net = SimpleNamespace(default_availability_zone=default_zone, default_subnet=subnet)
    return SimpleNamespace(model=SimpleNamespace(networking=net))


ZONAL = SimpleNamespace(is_zonal=lambda: True)
REGIONAL = SimpleNamespace(is_zonal=lambda: False)


def test_one_zone_everywhere_is_fine():
    ctx = _ctx(storages={"vol": _zoned_storage("vol", zone="double-east-a")},
               instances={"i": _instance("i", storages=["vol"])},
               runtimes={RUNTIME: _runtime(subnet_zone="double-east-a")},
               builders={DISK: ZONAL})
    assert check_availability_zones(ctx) == []


def test_a_zonal_storage_in_another_zone_than_its_runtime_is_refused():
    ctx = _ctx(storages={"vol": _zoned_storage("vol", zone="double-east-a")},
               runtimes={RUNTIME: _runtime(subnet_zone="double-east-b")},
               builders={DISK: ZONAL})
    errs = check_availability_zones(ctx)
    assert len(errs) == 1
    assert "double-east-a" in str(errs[0]) and "double-east-b" in str(errs[0]) and "REPLACES" in str(errs[0])


def test_an_instance_cannot_be_in_two_zones():
    ctx = _ctx(storages={"vol": _zoned_storage("vol", zone="double-east-a")},
               instances={"i": _instance("i", zone="double-east-b", storages=["vol"])},
               runtimes={RUNTIME: _runtime()},
               builders={DISK: ZONAL})
    errs = check_availability_zones(ctx)
    assert len(errs) == 1
    message = str(errs[0])
    assert "instance 'i'" in message and "storage 'vol'" in message
    assert "double-east-a" in message and "double-east-b" in message


def test_an_unset_zone_constrains_nothing():
    """The point of 'compatible' rather than 'identical'."""
    ctx = _ctx(storages={"vol": _zoned_storage("vol", zone=None)},
               instances={"i": _instance("i", zone="double-east-b", storages=["vol"])},
               runtimes={RUNTIME: _runtime()},
               builders={DISK: ZONAL})
    assert check_availability_zones(ctx) == []


def test_a_regional_storage_constrains_nothing():
    """A regional store is reachable from every zone, so its declared zone
    -- if someone sets one -- is not a constraint on the instance."""
    ctx = _ctx(storages={"share": _zoned_storage("share", type_=BUCKET, zone="double-east-a")},
               instances={"i": _instance("i", zone="double-east-b", storages=["share"])},
               runtimes={RUNTIME: _runtime()},
               builders={BUCKET: REGIONAL})
    assert check_availability_zones(ctx) == []


def test_the_runtimes_declared_zone_wins_over_its_subnets():
    ctx = _ctx(instances={"i": _instance("i", zone="double-east-b")},
               runtimes={RUNTIME: _runtime(subnet_zone="double-east-b", default_zone="double-east-a")},
               builders={})
    errs = check_availability_zones(ctx)
    assert len(errs) == 1 and "double-east-a" in str(errs[0])


def test_the_error_names_every_claimant():
    ctx = _ctx(storages={"a": _zoned_storage("a", zone="double-east-a"),
                         "b": _zoned_storage("b", zone="double-east-c")},
               instances={"i": _instance("i", storages=["a", "b"])},
               runtimes={RUNTIME: _runtime(subnet_zone="double-east-b")},
               builders={DISK: ZONAL})
    errs = [str(e) for e in check_availability_zones(ctx)]
    # each zonal storage is refused against its runtime, AND the instance is
    # refused for being asked into three zones at once
    message = next(e for e in errs if "instance 'i'" in e)
    for needle in ("storage 'a'", "storage 'b'", "subnet", "double-east-a", "double-east-b", "double-east-c"):
        assert needle in message, needle


# ---------------------------------------------- from tests/test_configuration_ownership.py

def test_relabel_gives_the_id_to_standing_storages_and_machines_that_lack_it(cloud):
    from cs_image_system.engine.commands.relabel import relabel, relabel_plan
    run = cloud(_more_bucket, dry_run=False)
    account, storages = cloud_double.account(), roots_testing.roots_account()
    storages.volumes["vol-legacy"] = {"id": "vol-legacy", "name": DATA, "tags": {"Name": DATA}}
    storages.buckets[MORE] = {"tags": {"csis_config": OURS}}
    storages.buckets[OBJECTS] = {"tags": {"csis_config": THEIRS}}
    account.machines[MACHINE] = [cloud_double.Machine(id="m-1", image="img-1")]
    run.ctx.meta_state.record_launch_params(MACHINE, {"launched": True, "hostname": "aloft-one-001"})
    plan = relabel_plan(run.ctx, RUNTIME)
    assert [(r.kind, r.build_id, r.series, r.tags) for r in plan] == [
        ("storage", "vol-legacy", DATA, {"csis_config": OURS}),        # lacks the id: relabelled
        ("instance", "aloft-one-001", MACHINE, {"csis_config": OURS})]  # one bucket is ours already, the other theirs
    assert "vol-legacy" in plan[0].differences[0]
    done = relabel(run.ctx, RUNTIME)
    assert [r.retagged for r in done] == [True, True]
    assert [(kind, rid) for kind, rid, _ in storages.retags + account.retags] == [
        ("storage", "vol-legacy"), ("instance", "m-1")]
    assert account.machines[MACHINE][0].tags["csis_config"] == OURS
    assert storages.volumes["vol-legacy"]["tags"]["csis_config"] == OURS
    assert storages.buckets[OBJECTS]["tags"]["csis_config"] == THEIRS                 # theirs, untouched
    assert relabel_plan(run.ctx, RUNTIME) == []                                       # now ours: nothing to relabel
    # a build filter asks about images alone
    assert relabel_plan(run.ctx, RUNTIME, ["img-none"]) == []
