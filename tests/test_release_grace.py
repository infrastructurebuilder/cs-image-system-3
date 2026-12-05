# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The release grace: an unreleased pin under `require_released_builds`.

The pin is allowed while the series head is under its own proof (pending
replacement, launched, verified) and refused the moment the proof fails or
the pin is not the head, was never verified in bake, or the instance
neither stands on it nor is being replaced onto it.

Shown on the fixture's docker container (``container-test``, its image
``imgfile-container`` on ``docker-fixture``; specification 007): the rules
read only the meta-state, and the builds are docker image ids.

history: bundle V item 4.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.harness import DOCKER_INSTANCE, FixtureRun, docker_id

OLD, NEW = docker_id("build old"), docker_id("build new")
BUILD_A, BUILD_B, BUILD_C = docker_id("build a"), docker_id("build b"), docker_id("build c")
#: a build no lineage record knows
NOWHERE = docker_id("build nowhere")


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch)
    try:
        yield r
    finally:
        r.restore_cwd()


def _build(ms, build_id: str, series: str, runtime: str, in_bake: bool = True) -> None:
    ms.add_build({"build_id": build_id, "series": series, "runtime": runtime, "run": "r0", "parent": "p",
                  "input_fingerprint": "f", "name": build_id, "mods": [], "chain": [],
                  "capabilities": {"identity_types": [], "storage_types": []},
                  "tests": {"in_bake": in_bake, "assertions": 1} if in_bake else {}})


def test_the_series_head_under_its_own_proof_is_allowed_and_refused_when_the_proof_fails(run, caplog):
    from cs_image_system.engine.release import release, release_grace, validate_released_pins
    ctx = run.ctx
    ms = ctx.meta_state
    inst = next(i for i in ctx.instances if i.get_name() == DOCKER_INSTANCE)
    image, runtime = str(inst.image), str(inst.runtime)
    ctx.config["require_released_builds"] = True
    _build(ms, OLD, image, runtime)
    ms.record_image_test(OLD, {"ok": True, "run": "r0", "instance": DOCKER_INSTANCE, "runtime": runtime, "checks": []})
    release(ctx, image, OLD)
    ms.bind_instance(DOCKER_INSTANCE, OLD, ctx.run_id)
    assert validate_released_pins(ctx, []) == [], "a released pin needs no grace"

    # the second build: the pin moves (pending replacement) -- the run that replaces is allowed
    _build(ms, NEW, image, runtime)
    ms.move_pin("instance", DOCKER_INSTANCE, NEW, ctx.run_id)
    allowed, missing = release_grace(ctx, inst, NEW)
    assert allowed and NEW in allowed and missing == ""
    with caplog.at_level("WARNING"):
        assert validate_released_pins(ctx, []) == []
    assert any("grace" in r.message for r in caplog.records), "the grace is said, not silent"

    # replaced: the machine stands on the build, no proof yet -- the run that verifies is allowed
    ms.clear_pending_replacement(DOCKER_INSTANCE)
    ms.open_generation(DOCKER_INSTANCE, kind="durable", run_id=ctx.run_id, how="observed",
                       launch_params={"build": NEW, "hostname": "container-test-002"})
    assert "verify" in (release_grace(ctx, inst, NEW)[0] or "")

    # the proof FAILED: refused, naming the run that failed it
    ms.record_image_test(NEW, {"ok": False, "run": "rX", "instance": DOCKER_INSTANCE, "runtime": runtime, "checks": []})
    errors = validate_released_pins(ctx, [])
    assert len(errors) == 1 and "no grace" in errors[0] and "rX" in errors[0]

    # the proof passed: the run that releases is allowed
    ms.record_image_test(NEW, {"ok": True, "run": "rY", "instance": DOCKER_INSTANCE, "runtime": runtime, "checks": []})
    assert "release" in (release_grace(ctx, inst, NEW)[0] or "")
    assert validate_released_pins(ctx, []) == []

    # released: the grace is no longer consulted
    release(ctx, image, NEW)
    assert validate_released_pins(ctx, []) == []


def test_the_grace_is_only_for_the_series_head_that_was_verified_in_bake(run):
    from cs_image_system.engine.release import release_grace, validate_released_pins
    ctx = run.ctx
    ms = ctx.meta_state
    inst = next(i for i in ctx.instances if i.get_name() == DOCKER_INSTANCE)
    image, runtime = str(inst.image), str(inst.runtime)
    ctx.config["require_released_builds"] = True
    _build(ms, BUILD_A, image, runtime)
    _build(ms, BUILD_B, image, runtime, in_bake=False)
    # pinned to a build that is no longer the head: refused
    ms.move_pin("instance", DOCKER_INSTANCE, BUILD_A, ctx.run_id)
    allowed, missing = release_grace(ctx, inst, BUILD_A)
    assert allowed is None and "head" in missing
    # the head, but never verified in bake: refused
    ms.move_pin("instance", DOCKER_INSTANCE, BUILD_B, ctx.run_id)
    allowed, missing = release_grace(ctx, inst, BUILD_B)
    assert allowed is None and "in-bake" in missing
    # the head, verified, but the instance neither stands on it nor is being replaced onto it
    _build(ms, BUILD_C, image, runtime)
    ms.bind_instance(DOCKER_INSTANCE, BUILD_C, ctx.run_id)
    allowed, missing = release_grace(ctx, inst, BUILD_C)
    assert allowed is None and "pending replacement" in missing
    errors = validate_released_pins(ctx, [])
    assert len(errors) == 1 and BUILD_C in errors[0] and "no grace" in errors[0]
    # a pin lineage does not know at all
    allowed, missing = release_grace(ctx, inst, NOWHERE)
    assert allowed is None and "lineage" in missing
