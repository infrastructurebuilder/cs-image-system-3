# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The read-only state query, its drift classes, the import (migration)
path and the validator that refuses to run on hard drift.

Providers are faked at the plugin hook seam (``query_images`` /
``query_state``): the drift rules are what is under test, not a daemon. A
lookup a builder cannot answer is reported unavailable, never dropped; a
booted image differing from the pin is changed drift.

The vehicle is the fixture's docker runtime (``docker-fixture``): its
image listing (``csis_series`` labels), the boot image of a container
(``.Image``) on ``container-test``, and the ``docker-volume`` root's
lookup over the copy's docker volumes (specification 007).

History: EXPLORE "Using Systemic State" / "Existing Systemic State Migration", finding 49, stage 63 item 17.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from cs_image_system.base.lineage import TAG_PREFIX
from cs_image_system.contract.lifecycles import Lifecycle
from cs_image_system.engine import state_query as sq
from tests.harness import DOCKER_BASE, DOCKER_IMAGE, DOCKER_INSTANCE, DOCKER_STORAGE, FixtureRun, docker_id

#: two more docker volumes a copy declares beside the fixture's container_data, so the storage rules have three
MORE_VOLUMES = ("container_scratch", "container_archive")


def _tags(series: str, run: str = "run-1", parent: str = "external", fp: str = "abc") -> dict[str, str]:
    return {f"{TAG_PREFIX}series": series, f"{TAG_PREFIX}run": run,
            f"{TAG_PREFIX}parent": parent, f"{TAG_PREFIX}fingerprint": fp,
            f"{TAG_PREFIX}identity_types": "posix", f"{TAG_PREFIX}storage_types": "volume"}


def _image(image_id: str, series: str, **kw) -> dict:
    return {"image_id": image_id, "name": f"{series}-{image_id[-12:]}", "state": "available",
            "created": "2026-08-27T00:00:00Z", "tags": _tags(series, **kw)}


def _build(build_id: str, series: str, runtime: str, run: str = "run-1", parent: str = "external",
           fp: str = "abcdef0123456789") -> dict:
    return {"build_id": build_id, "series": series, "runtime": runtime, "name": f"{series}-{build_id[-12:]}",
            "parent": parent, "input_fingerprint": fp, "run": run,
            "capabilities": {"identity_types": ["posix"], "storage_types": ["volume"]}, "mods": [], "chain": []}


#: docker image ids, each derived from a word
ONE, GONE, OLD, HAND, NOWHERE, NEW, ODD = (docker_id(w) for w in ("one", "gone", "old", "hand", "nowhere", "new",
                                                                   "odd"))


def _world(tmp_path: Path, monkeypatch, config_root: Path | None = None):
    """A context whose plugins answer from canned reality. The identity
    provider is the posix group builder, made to answer as a provider with a
    central record would (the real one keeps none and answers ``{}``): the
    group rules are what is under test, not a provider."""
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.posix_identity_plugin.posix_builders import PosixGroupBuilder
    from cs_image_system.tofu_roots.tofu_storage_builder import TofuStorageBuilderBase

    reality: dict = {"images": {}, "storages": {}, "groups": {}}   # images keyed by runtime name
    run = FixtureRun(tmp_path, monkeypatch, config_root=config_root)   # first: its stubs would override ours
    monkeypatch.setattr(DockerContainerBuilder, "query_images",
                        lambda self, series: list(reality["images"].get(self.get_name(), [])))
    monkeypatch.setattr(TofuStorageBuilderBase, "query_state",
                        lambda self: {s.get_name(): reality["storages"].get(s.get_name(), {"present": False, "type": self.capability_type()})
                                      for s in self.model._storages})
    monkeypatch.setattr(PosixGroupBuilder, "query_state",
                        lambda self: {g.get_name(): reality["groups"].get(g.get_name(), {"present": True, "gid": 1})
                                      for g in self.get_groups_for_builder()})
    try:
        yield run, reality
    finally:
        run.restore_cwd()


@pytest.fixture
def world(tmp_path: Path, monkeypatch):
    yield from _world(tmp_path, monkeypatch)


@pytest.fixture
def volume_world(tmp_path: Path, monkeypatch):
    """The world over a private copy that declares two more docker volumes
    beside container_data, all on docker-volume."""
    import yaml

    from tests.harness import copy_config
    root = copy_config(tmp_path)
    path = root / "storages" / "container.yaml"
    doc = yaml.safe_load(path.read_text())
    doc["storages"] += [{"name": name, "type": "docker-volume", "runtime": "docker-fixture",
                         "mount_point": f"/mnt/{name}", "groups": ["pxgroup"], "state": "active"}
                        for name in MORE_VOLUMES]
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    yield from _world(tmp_path, monkeypatch, config_root=root)


#: four more posix groups beside the fixture's pxgroup, so the group rules have five managed subjects
DRIFT_GROUPS = [{"name": name, "type": "posix-local", "gid": gid, "description": "a drift subject",
                 "members": ["taylor_tango", "unity_uniform"], "admins": ["taylor_tango"]}
                for name, gid in (("pxdrifta", 3901), ("pxdriftb", 3902), ("pxdriftc", 3903), ("pxdriftd", 3904))]


@pytest.fixture
def posix_world(tmp_path: Path, monkeypatch):
    """The world over a private copy that declares five posix groups."""
    import yaml

    from tests.harness import copy_config
    root = copy_config(tmp_path)
    (root / "groups" / "group-drift-subjects.yaml").write_text(yaml.safe_dump({"groups": DRIFT_GROUPS}, sort_keys=False))
    yield from _world(tmp_path, monkeypatch, config_root=root)


def _runtime(ctx) -> str:
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    return sorted(n for n, b in ctx.runtime_builders.items() if isinstance(b, DockerContainerBuilder))[0]


def test_no_drift_when_reality_matches(world):
    run, reality = world
    ctx = run.ctx
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(ONE, DOCKER_BASE, rt))
    reality["images"] = {rt: [_image(ONE, DOCKER_BASE, fp="abcdef")]}
    report = sq.query_state(ctx)
    assert report.drift == []
    assert report.unavailable == []
    assert report.reality["images"][rt][0]["image_id"] == ONE


def test_missing_pinned_build_is_hard_drift(world):
    run, reality = world
    ctx = run.ctx
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(GONE, DOCKER_BASE, rt))
    ctx.meta_state.bind_instance("some-instance", GONE, ctx.run_id)
    reality["images"] = {}
    report = sq.query_state(ctx)
    missing = report.by_class(sq.DRIFT_MISSING)
    assert [d.name for d in missing] == [GONE]
    assert missing[0].hard and "PINNED" in missing[0].detail
    # the report persists and the next run refuses to proceed
    sq.write_state_report(ctx, report)
    errors = sq.validate_state_report(ctx, [Lifecycle.INSTANCE_IMAGE])
    assert len(errors) == 1 and GONE in errors[0] and "state query" in errors[0]


def test_unpinned_missing_build_is_soft(world):
    run, reality = world
    ctx = run.ctx
    ctx.meta_state.add_build(_build(OLD, DOCKER_BASE, _runtime(ctx)))
    report = sq.query_state(ctx)
    assert [d.hard for d in report.by_class(sq.DRIFT_MISSING)] == [False]
    sq.write_state_report(ctx, report)
    assert sq.validate_state_report(ctx, []) == []


def test_foreign_and_changed_images(world):
    run, reality = world
    ctx = run.ctx
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(ONE, DOCKER_BASE, rt, run="run-1", fp="abcdef"))
    reality["images"] = {rt: [
        _image(ONE, DOCKER_BASE, run="run-9", fp="abcdef"),       # label disagrees with lineage
        _image(HAND, DOCKER_BASE, run="by-hand"),                 # labelled as ours, unrecorded
    ]}
    report = sq.query_state(ctx)
    changed = report.by_class(sq.DRIFT_CHANGED)
    assert [d.name for d in changed] == [ONE] and "run: lineage=run-1 tag=run-9" in changed[0].detail
    foreign = report.by_class(sq.DRIFT_FOREIGN)
    assert [d.name for d in foreign] == [HAND] and "not in lineage" in foreign[0].detail


def test_pin_to_unknown_build_is_hard(world):
    run, _ = world
    ctx = run.ctx
    ctx.meta_state.bind_image("some-image", NOWHERE, ctx.run_id)
    report = sq.query_state(ctx)
    pins = [d for d in report.drift if d.kind == "pin"]
    assert pins and pins[0].hard and pins[0].name == "image:some-image"


def test_storage_drift_classes(volume_world):
    run, reality = volume_world
    ctx = run.ctx
    names = [DOCKER_STORAGE, *MORE_VOLUMES]
    assert set(names) <= {s.get_name() for s in ctx.storages}, names
    gone, foreign, tomb = names[0], names[1], names[2]
    ms = ctx.meta_state
    ms.record_storage_transition(gone, None, "active", "run-1")
    ms.record_storage_transition(tomb, None, "active", "run-1")
    ms.record_storage_transition(tomb, "active", "destroyed", "run-2")
    reality["storages"] = {
        foreign: {"present": True, "type": "volume", "id": foreign, "state": "available"},
        tomb: {"present": True, "type": "volume", "id": tomb, "state": "available"},
    }
    report = sq.query_state(ctx)
    by_name = {d.name: d for d in report.drift if d.kind == "storage"}
    assert by_name[gone].drift == sq.DRIFT_MISSING and by_name[gone].hard
    assert by_name[foreign].drift == sq.DRIFT_FOREIGN
    assert by_name[tomb].drift == sq.DRIFT_STALE and "still exists" in by_name[tomb].detail


def _all_seen(ctx) -> None:
    """Mark every recorded group as SEEN in the provider:
    only then is its absence hard drift rather than "not created yet"."""
    model = ctx.meta_state.identity_read_model()
    for rec in model["groups"].values():
        rec["seen"] = True
    ctx.meta_state.write_identity_read_model(model)


def test_group_drift(posix_world):
    run, reality = posix_world
    ctx = run.ctx
    from cs_image_system.engine.read_models import identity_read_model
    ctx.meta_state.write_identity_read_model(identity_read_model(ctx))
    _all_seen(ctx)
    model = ctx.meta_state.identity_read_model()["groups"]
    # managed groups only: an unmanaged group never drifts, whatever the provider says
    names = sorted(n for n, rec in model.items() if rec["managed"] and rec["identity_type"] == "posix")
    assert len(names) >= 5, names
    root_admins = {a for rec in model.values() if rec["is_root"] for a in rec["admins"]}
    reality["groups"] = {
        names[0]: {"present": False},
        names[1]: {"present": True, "gid": None},
        names[2]: {"present": True, "gid": 180007,
                   "members": sorted(set(model[names[2]]["members"]) | {"stranger"}),
                   "admins": sorted(set(model[names[2]]["admins"]) | root_admins)},
        # token liveness (finding 32): deleted out-of-band -> HARD missing;
        # a record WITHOUT the key (probe silent) must say nothing
        names[3]: {"present": True, "gid": 180010, "enrollment_token": False,
                   "members": sorted(model[names[3]]["members"]),
                   "admins": sorted(set(model[names[3]]["admins"]) | root_admins)},
    }
    report = sq.query_state(ctx)
    by_name = {d.name: d for d in report.drift if d.kind == "group"}
    assert by_name[names[0]].drift == sq.DRIFT_MISSING and by_name[names[0]].hard
    assert by_name[names[1]].drift == sq.DRIFT_MISSING and "no gid" in by_name[names[1]].detail
    assert by_name[names[2]].drift == sq.DRIFT_CHANGED and "stranger" in by_name[names[2]].detail
    assert "admins" not in by_name[names[2]].detail  # root admins merged: no admin drift
    tok = by_name[names[3]]
    assert tok.drift == sq.DRIFT_MISSING and tok.hard and "enrollment token" in tok.detail
    assert "state rm" in tok.detail  # the repair is named (identity plans ERROR, finding 32)
    assert names[4] not in by_name  # matches, no token key: no drift


def test_unavailable_provider_is_reported_not_fatal(world, monkeypatch):
    run, _ = world
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder

    def boom(self, series):
        raise RuntimeError("daemon unreachable")
    monkeypatch.setattr(DockerContainerBuilder, "query_images", boom)
    report = sq.query_state(run.ctx)
    assert any(u.startswith("images/") and "daemon unreachable" in u for u in report.unavailable)
    assert not any(report.reality["images"].get(n) for n in report.reality["images"])   # nothing from docker
    assert not any(k.startswith("docker") for k in report.reality["images"])


def test_import_adopts_foreign_images_and_storages(world):
    run, reality = world
    ctx = run.ctx
    rt = _runtime(ctx)
    storage = DOCKER_STORAGE
    assert storage in {s.get_name() for s in ctx.storages}
    base = docker_id("base")
    reality["images"] = {rt: [_image(HAND, DOCKER_BASE, run="by-hand", parent=base, fp="feed")]}
    reality["storages"] = {storage: {"present": True, "type": "volume", "id": storage, "state": "available"}}
    before = sq.query_state(ctx)
    assert len(before.by_class(sq.DRIFT_FOREIGN)) == 2
    done = sq.import_foreign(ctx, before)
    assert done == [f"image {HAND} -> lineage series {DOCKER_BASE}",
                    f"storage {storage} -> active (imported)"]
    rec = ctx.meta_state.build(HAND)
    assert rec and rec["imported"] and rec["parent"] == base and rec["run"] == "by-hand"
    assert rec["capabilities"] == {"identity_types": ["posix"], "storage_types": ["volume"]}
    hist = ctx.meta_state.storage_states()[storage]["history"]
    assert hist[-1]["action"] == "import" and hist[-1]["from"] is None
    # meta-state and reality now agree; a second import is a no-op
    assert sq.query_state(ctx).by_class(sq.DRIFT_FOREIGN) == []
    assert sq.import_foreign(ctx, sq.query_state(ctx)) == []


def test_report_file_is_public_safe_json(world):
    run, reality = world
    ctx = run.ctx
    rt = _runtime(ctx)
    reality["images"] = {rt: [_image(ONE, DOCKER_BASE)]}
    path = sq.write_state_report(ctx, sq.query_state(ctx))
    assert path == run.generated / "state-report.json"
    data = json.loads(path.read_text())
    assert data["summary"] == {"missing": 0, "foreign": 1, "changed": 0, "stale": 0}
    assert data["run"] == ctx.run_id


def test_report_refuses_secret_shaped_reality(world):
    run, reality = world
    token = "gh" + "p_" + "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123"          # a shape the scan knows on its own
    reality["images"] = {_runtime(run.ctx): [{"image_id": ODD, "tags": {"note": token}}]}
    from cs_image_system.engine.public_safe import PublicSafeError
    with pytest.raises(PublicSafeError):
        sq.query_state(run.ctx)


def test_state_query_is_a_registered_validator():
    from cs_image_system.engine.commands import run_lifecycles as rl
    assert sq.validate_state_report in rl._VALIDATORS


# ------------------------------------------------ finding 49: booted image

def test_booted_image_differing_from_the_pin_is_changed_drift(world, monkeypatch):
    """Finding 49: a pin moved to a new series head while the instance kept
    running the old image, and nothing compared the two."""
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    run, _ = world
    ctx = run.ctx
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(OLD, DOCKER_IMAGE, rt))
    ctx.meta_state.add_build(_build(NEW, DOCKER_IMAGE, rt))
    ctx.meta_state.bind_instance(DOCKER_INSTANCE, NEW, "run-x")
    ctx.meta_state.record_launch_params(DOCKER_INSTANCE, {"launched": True})   # a machine never launched is not asked
    monkeypatch.setattr(DockerContainerBuilder, "query_instance_boot_image", lambda self, name: OLD)
    report = sq.query_state(ctx)
    hits = [d for d in report.drift if d.kind == "instance" and d.name == DOCKER_INSTANCE]
    assert len(hits) == 1 and hits[0].drift == sq.DRIFT_CHANGED
    assert f"booted image {OLD}" in hits[0].detail and NEW in hits[0].detail


def test_booted_image_matching_the_pin_is_clean_and_unanswered_is_unavailable(world, monkeypatch):
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    run, _ = world
    ctx = run.ctx
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(NEW, DOCKER_IMAGE, rt))
    ctx.meta_state.bind_instance(DOCKER_INSTANCE, NEW, "run-x")
    ctx.meta_state.record_launch_params(DOCKER_INSTANCE, {"launched": True})   # a machine never launched is not asked
    monkeypatch.setattr(DockerContainerBuilder, "query_instance_boot_image", lambda self, name: NEW)
    report = sq.query_state(ctx)
    assert not [d for d in report.drift if d.kind == "instance"]
    monkeypatch.setattr(DockerContainerBuilder, "query_instance_boot_image", lambda self, name: None)
    report = sq.query_state(ctx)
    assert not [d for d in report.drift if d.kind == "instance"]
    assert any(f"instances/{DOCKER_INSTANCE}" in u for u in report.unavailable)


def test_runtimes_without_the_boot_query_make_no_claim(world, monkeypatch):
    run, _ = world
    ctx = run.ctx
    # docker implements the boot query; the no-claim path is
    # proven by stubbing the capability back off
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    monkeypatch.setattr(DockerContainerBuilder, "can_query_instance_boot_image", lambda self: False)
    rt = _runtime(ctx)
    ctx.meta_state.add_build(_build(NEW, DOCKER_IMAGE, rt))
    ctx.meta_state.bind_instance(DOCKER_INSTANCE, NEW, "run-x")
    report = sq.query_state(ctx)
    assert not [d for d in report.drift if d.kind == "instance"]
    assert not [u for u in report.unavailable if "instances/" in u]


# ------------------------------------------- a lookup a builder cannot answer

def test_an_unimplemented_lookup_is_reported_unavailable_not_dropped():
    from cs_image_system.engine.state_query import StateReport, _query
    report = StateReport(run="test")

    def cannot():
        raise NotImplementedError("SomeBuilder cannot query identity state")
    assert _query(report, "groups/some", cannot) is None
    assert len(report.unavailable) == 1
    assert report.unavailable[0].startswith("groups/some") and "SomeBuilder" in report.unavailable[0]
