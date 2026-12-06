# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""``restamp`` records the current input fingerprint on each series head
(never an older build) and retags the image with it, so a build whose
inputs only seemed to change is current again; a dry run changes nothing.

``restamp`` and ``bake_reason`` are the core's; shown on the fixture's
docker base ``rh10-container`` on ``docker-fixture``, whose retags the
docker package's stub journals (specification 007; these cases came from
``tests/test_aws_parity.py``, where they were shown on AWS's
``basic-rh-10``).
"""
from __future__ import annotations

from tests.harness import DOCKER, DOCKER_BASE, FixtureRun, copy_config, docker_build, docker_id

OLDER, OLD_HEAD, X = docker_id("build older"), docker_id("build old head"), docker_id("build x")


def test_restamp_records_the_current_fingerprint_on_heads_and_retags(tmp_path, monkeypatch):
    from cs_image_system.base.lineage import bake_reason, find_image
    from cs_image_system.engine.commands.restamp import restamp, restamp_plan
    root = copy_config(tmp_path)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root, dry_run=False)   # the harness journals retags
    retags = run.retags
    try:
        ms = run.ctx.meta_state
        ms.add_build(docker_build(DOCKER_BASE, OLDER, run="2026_09_01t00_00_00_000000", input_fingerprint="1" * 64))
        ms.add_build(docker_build(DOCKER_BASE, OLD_HEAD, run="2026_09_02t00_00_00_000000", input_fingerprint="0" * 64))
        image = find_image(run.ctx, DOCKER_BASE, DOCKER)
        reason = bake_reason(run.ctx, image, DOCKER)
        assert reason is not None and reason.startswith("inputs changed")
        plan = restamp_plan(run.ctx, DOCKER, [DOCKER_BASE])
        assert [(r.build_id, r.previous[:4]) for r in plan] == [(OLD_HEAD, "0000")]   # heads only
        results = restamp(run.ctx, DOCKER, [DOCKER_BASE])
        assert results[0].retagged is True and retags[-1][0] == OLD_HEAD
        assert set(retags[-1][1]) == {"csis_fingerprint"}
        head = ms.build(OLD_HEAD)
        assert head is not None and head["input_fingerprint"] == results[0].current
        assert head["fingerprint_restamped"][0]["previous"] == "0" * 64
        older = ms.build(OLDER)
        assert older is not None and older["input_fingerprint"] == "1" * 64   # untouched
        run.ctx.bake_decisions.clear()
        assert bake_reason(run.ctx, image, DOCKER) is None        # current now
        assert restamp_plan(run.ctx, DOCKER, [DOCKER_BASE]) == []
    finally:
        run.restore_cwd()


def test_restamp_dry_run_changes_nothing(tmp_path, monkeypatch):
    from cs_image_system.engine.commands.restamp import restamp
    root = copy_config(tmp_path)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)                    # dry run
    try:
        ms = run.ctx.meta_state
        ms.add_build({"build_id": X, "series": DOCKER_BASE, "runtime": DOCKER, "name": "n",
                      "run": "2026_09_02t00_00_00_000000", "parent": "vendor", "input_fingerprint": "0" * 64})
        plan = restamp(run.ctx, DOCKER)
        assert [r.build_id for r in plan] == [X] and plan[0].retagged is None
        untouched = ms.build(X)
        assert untouched is not None and untouched["input_fingerprint"] == "0" * 64
    finally:
        run.restore_cwd()
