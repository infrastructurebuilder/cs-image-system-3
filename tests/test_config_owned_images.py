# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""An image says which configuration owns it.

Found walking the daily driver: a second
configuration repository in the reference account reported the reference
configuration's 36 AMIs as ``foreign``, because an image carried the
system's lineage tags and nothing that said whose lineage. Every bake now
tags ``csis_config=<the configuration's id>``; the state query and ``state
import`` leave another configuration's images alone; ``lineage relabel``
adds the tag to recorded images that lack it.
"""
from __future__ import annotations

import logging
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest

from tests.harness import DOCKER, DOCKER_BASE, FixtureRun, copy_config, docker_id

OURS = "cs-image-action-test"          # the fixture's top-level id
#: docker image ids: another configuration's, one baked before the tag existed, and one of ours
THEIRS, LEGACY, MINE = docker_id("theirs 1"), docker_id("legacy 1"), docker_id("mine 1")


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path), dry_run=False)
    try:
        yield r
    finally:
        r.restore_cwd()


def _image(image_id: str, series: str, config: str | None) -> dict[str, Any]:
    tags = {"csis_series": series, "csis_run": "2026_10_05t00_00_00_000000", "csis_parent": "vendor"}
    if config is not None:
        tags["csis_config"] = config
    return {"image_id": image_id, "name": image_id, "state": "available", "created": "", "tags": tags}


def test_the_tag_is_the_configuration_id_made_label_safe(run):
    from cs_image_system.base.lineage import CONFIG_TAG, configuration_tag, find_image, lineage_tags
    assert CONFIG_TAG == "csis_config"
    assert configuration_tag(run.ctx) == OURS
    odd = SimpleNamespace(_read_config=SimpleNamespace(id="  My Team.Images/2026!  "))
    assert configuration_tag(cast(Any, odd)) == "my-team-images-2026-"
    long = SimpleNamespace(_read_config=SimpleNamespace(id="x" * 80))
    assert len(configuration_tag(cast(Any, long))) == 63                    # a GCE label value's limit
    assert configuration_tag(cast(Any, SimpleNamespace())) == ""
    image = find_image(run.ctx, DOCKER_BASE, DOCKER)
    assert lineage_tags(run.ctx, image, DOCKER)[CONFIG_TAG] == OURS


def test_every_generated_packer_source_carries_the_tag(run):
    assert run.run(["base-image", "instance-image"], apply=False).ok
    sources = list(run.generated.rglob("*source-*.pkr.hcl"))
    assert sources
    missing = [str(p.relative_to(run.generated)) for p in sources if "csis_config" not in p.read_text()]
    assert not missing, missing


def test_another_configurations_image_is_not_foreign_and_an_untagged_one_still_is(run, caplog):
    from cs_image_system.engine import state_query as sq
    images = {DOCKER: [_image(THEIRS, "team-node", "cs-image-system-walk"),
                       _image(docker_id("theirs 2"), "el10", "cs-image-system-walk"),
                       _image(LEGACY, "imgfile-old", None),          # baked before the stage
                       _image(docker_id("ours 1"), "imgfile-unrecorded", OURS)]}
    with caplog.at_level(logging.INFO):
        drift = sq.image_drift(run.ctx, images)
    foreign = sorted(d.name for d in drift if d.drift == sq.DRIFT_FOREIGN)
    assert foreign == sorted([LEGACY, docker_id("ours 1")])
    assert any(f"2 image(s) on {DOCKER} belong to configuration 'cs-image-system-walk'" in r.getMessage()
               for r in caplog.records)


def test_state_import_never_adopts_another_configurations_image(run):
    from cs_image_system.engine import state_query as sq
    report = sq.StateReport(run=run.ctx.run_id, reality={"images": {DOCKER: [
        _image(THEIRS, "team-node", "cs-image-system-walk"),
        _image(LEGACY, "imgfile-old", None)]}, "storages": {}})
    done = sq.import_foreign(run.ctx, report, storages=False)
    assert done == [f"image {LEGACY} -> lineage series imgfile-old"]
    assert run.ctx.meta_state.build(THEIRS) is None


def test_relabel_adds_the_tag_to_a_recorded_image_that_lacks_it(run, monkeypatch):
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.engine.commands.relabel import relabel, relabel_plan
    run.ctx.meta_state.add_build({"build_id": MINE, "series": DOCKER_BASE, "runtime": DOCKER,
                                  "parent": "vendor", "run": "2026_10_05t00_00_00_000000",
                                  "input_fingerprint": "", "mods": [], "chain": []})
    monkeypatch.setattr(DockerContainerBuilder, "query_images",
                        lambda self, series: [_image(MINE, DOCKER_BASE, None)])
    retagged: list[tuple[str, dict[str, str]]] = []
    monkeypatch.setattr(DockerContainerBuilder, "retag_image",
                        lambda self, image_id, tags: retagged.append((image_id, tags)) or True)
    plan = relabel_plan(run.ctx, DOCKER)
    assert [r.build_id for r in plan] == [MINE]
    assert len(plan[0].differences) == 1 and plan[0].differences[0].startswith("config:") and OURS in plan[0].differences[0]
    assert relabel(run.ctx, DOCKER)[0].retagged is True
    assert retagged[-1][0] == MINE and retagged[-1][1]["csis_config"] == OURS
    monkeypatch.setattr(DockerContainerBuilder, "query_images",
                        lambda self, series: [_image(MINE, DOCKER_BASE, OURS)])
    assert relabel_plan(run.ctx, DOCKER) == []                               # tagged: nothing left to do


# ------------------------------------------------------- not created yet

def _managed(run, seen: bool) -> None:
    model = {"run": "r", "groups": {"walk_team": {"builder": "oktagroups", "identity_type": "okta",
                                                   "managed": True, "is_root": False, "members": [], "admins": []}}}
    if seen:
        model["groups"]["walk_team"]["seen"] = True
    run.ctx.meta_state.write_identity_read_model(model)


def test_a_declared_group_never_seen_in_the_provider_is_a_note_not_drift(run):
    """The live case: a new tree's first dry run recorded its group as
    managed, and every later run refused on `missing group ... [HARD]`."""
    from cs_image_system.engine import state_query as sq
    _managed(run, seen=False)
    report = sq.StateReport(run="r")
    assert sq.group_drift(run.ctx, {"walk_team": {"present": False}}, report) == []
    assert len(report.notes) == 1 and report.notes[0].startswith("groups/walk_team:") and "apply_identity" in report.notes[0]


def test_once_seen_an_absent_group_is_hard_drift_again(run):
    from cs_image_system.engine import state_query as sq
    _managed(run, seen=True)
    report = sq.StateReport(run="r")
    drift = sq.group_drift(run.ctx, {"walk_team": {"present": False}}, report)
    assert [(d.name, d.drift, d.hard) for d in drift] == [("walk_team", sq.DRIFT_MISSING, True)]
    assert report.notes == []


def test_the_read_model_marks_a_group_seen_from_the_state_query_and_keeps_it(run):
    from cs_image_system.engine import state_query as sq
    from cs_image_system.engine.read_models import identity_read_model
    names = sorted(identity_read_model(run.ctx)["groups"])
    assert names and not any(g.get("seen") for g in identity_read_model(run.ctx)["groups"].values())
    first = names[0]
    report = sq.StateReport(run="r", reality={"images": {}, "storages": {}, "groups": {
        first: {"present": True}, names[-1]: {"present": False}}})
    sq.write_state_report(run.ctx, report)
    model = identity_read_model(run.ctx)
    assert model["groups"][first].get("seen") is True
    if names[-1] != first:
        assert "seen" not in model["groups"][names[-1]]
    run.ctx.meta_state.write_identity_read_model(model)
    sq.state_report_path(run.ctx).unlink()                    # the next run could not ask: the mark stays
    assert identity_read_model(run.ctx)["groups"][first].get("seen") is True
