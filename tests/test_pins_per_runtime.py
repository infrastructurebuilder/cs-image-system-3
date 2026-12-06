# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Image pins are keyed per runtime (`<image>@<runtime>`), the follow-up the
GCP exploration asked for: the same logical image baked on two runtimes has
two parents, two builds and two pins, and one runtime's build must never
become another runtime's bake's parent. Legacy single-runtime pins keep
working. The runtimes here are the fixture's two docker runtimes
(`docker-fixture` and `docker-fixture-2`, two runtimes of one type; the
second AWS region carried this before specification 007); the records are
meta-state's, keyed by the runtime's name."""
from __future__ import annotations

import yaml

from cs_image_system.base import lineage
from cs_image_system.engine.commands.upgrade import upgrade
from tests.harness import (
    DOCKER,
    DOCKER_2,
    DOCKER_BASE,
    DOCKER_IMAGE,
    FixtureRun,
    copy_config,
    declare_docker_image,
    docker_build,
    docker_id,
)

HERE = DOCKER                     # the runtime the docker image bakes on
OTHER = DOCKER_2                  # a second runtime of the same type
SERIES = DOCKER_BASE              # the docker image's parent series
#: a second docker image, baked on ``HERE`` alone, as the fixture's other images are
ALONE = "imgfile-container-alone"

#: the builds the cases record (docker image ids)
FIRST, SECOND, ELSEWHERE, UNKNOWN = (docker_id(w) for w in ("here 1", "here 2", "other 1", "unknown"))


def _run(tmp_path, monkeypatch) -> FixtureRun:
    root = copy_config(tmp_path)
    declare_docker_image(root, ALONE)
    return FixtureRun(tmp_path, monkeypatch, config_root=root)


def _build(build_id: str, series: str, runtime: str) -> dict:
    return docker_build(series, build_id, runtime=runtime, run="run-1", input_fingerprint="f")


def test_pins_and_series_heads_are_per_runtime(tmp_path, monkeypatch):
    run = _run(tmp_path, monkeypatch)
    try:
        ms = run.ctx.meta_state
        ms.add_build(_build(FIRST, SERIES, HERE))
        ms.add_build(_build(ELSEWHERE, SERIES, OTHER))
        assert (ms.series_head(SERIES) or {})["build_id"] == ELSEWHERE      # any runtime: latest
        assert (ms.series_head(SERIES, HERE) or {})["build_id"] == FIRST
        assert (ms.series_head(SERIES, OTHER) or {})["build_id"] == ELSEWHERE
        ms.bind_image(DOCKER_IMAGE, FIRST, "run-2", HERE)
        ms.bind_image(DOCKER_IMAGE, ELSEWHERE, "run-2", OTHER)
        assert ms.image_pin(DOCKER_IMAGE, HERE) == FIRST
        assert ms.image_pin(DOCKER_IMAGE, OTHER) == ELSEWHERE
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert pins["images"] == {f"{DOCKER_IMAGE}@{HERE}": FIRST,
                                  f"{DOCKER_IMAGE}@{OTHER}": ELSEWHERE}
        assert all(u["runtime"] for u in pins["upgrades"])
    finally:
        run.restore_cwd()


def test_legacy_pin_never_crosses_runtimes(tmp_path, monkeypatch):
    run = _run(tmp_path, monkeypatch)
    try:
        ms = run.ctx.meta_state
        ms.add_build(_build(FIRST, SERIES, HERE))
        ms.bind_image(DOCKER_IMAGE, FIRST, "run-1")          # legacy, unkeyed
        assert ms.image_pin(DOCKER_IMAGE) == FIRST
        assert ms.image_pin(DOCKER_IMAGE, HERE) == FIRST      # lineage says HERE: honoured
        assert ms.image_pin(DOCKER_IMAGE, OTHER) is None      # another runtime's build is no parent here
        # a build lineage does not know is honoured for any runtime (pre-lineage data)
        ms.bind_image(ALONE, UNKNOWN, "run-1")
        assert ms.image_pin(ALONE, OTHER) == UNKNOWN
        # re-binding with a runtime supersedes the legacy key
        ms.bind_image(DOCKER_IMAGE, FIRST, "run-2", HERE)
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert DOCKER_IMAGE not in pins["images"] and pins["images"][f"{DOCKER_IMAGE}@{HERE}"] == FIRST
    finally:
        run.restore_cwd()


def test_pinned_parent_build_follows_the_bake_runtime(tmp_path, monkeypatch):
    run = _run(tmp_path, monkeypatch)
    try:
        ctx = run.ctx
        ms = ctx.meta_state
        ms.add_build(_build(FIRST, SERIES, HERE))
        ms.add_build(_build(ELSEWHERE, SERIES, OTHER))
        image = ctx.images_map[DOCKER_IMAGE]
        assert lineage.primary_runtime_of(ctx, image) == HERE
        # first bind on each runtime picks THAT runtime's series head (the second runtime is
        # docker-fixture-2, where aws-east1 and GCE were before it)
        assert lineage.pinned_parent_build(ctx, image, OTHER) == ELSEWHERE
        assert lineage.pinned_parent_build(ctx, image) == FIRST        # primary runtime
        assert lineage.parent_reference(ctx, image, OTHER) == ELSEWHERE
        assert lineage.lineage_tags(ctx, image, OTHER)["csis_parent"] == ELSEWHERE
        assert lineage.lineage_tags(ctx, image, HERE)["csis_parent"] == FIRST
        assert lineage.input_fingerprint(ctx, image, HERE) != lineage.input_fingerprint(ctx, image, OTHER)
    finally:
        run.restore_cwd()


def test_upgrade_image_moves_one_runtime_pin(tmp_path, monkeypatch):
    run = _run(tmp_path, monkeypatch)
    try:
        ms = run.ctx.meta_state
        ms.add_build(_build(FIRST, SERIES, HERE))
        ms.add_build(_build(SECOND, SERIES, HERE))
        ms.add_build(_build(ELSEWHERE, SERIES, OTHER))
        ms.bind_image(DOCKER_IMAGE, FIRST, "run-1", HERE)
        # single-runtime image: --runtime optional, head is HERE's head
        previous, to = upgrade(run.ctx, "image", DOCKER_IMAGE, runtime=HERE)
        assert (previous, to) == (FIRST, SECOND)
        assert ms.image_pin(DOCKER_IMAGE, HERE) == SECOND
        # a build from another runtime is refused
        try:
            upgrade(run.ctx, "image", DOCKER_IMAGE, to=ELSEWHERE, runtime=HERE)
            raise AssertionError("expected refusal")
        except ValueError as e:
            assert "baked on runtime" in str(e)
        # the config-level refusal: an image is upgraded only on a runtime it bakes on
        try:
            upgrade(run.ctx, "image", ALONE, runtime=OTHER)
            raise AssertionError("expected refusal")
        except ValueError as e:
            assert "not baked on runtime" in str(e)
        assert ms.image_pin(DOCKER_IMAGE, HERE) == SECOND
    finally:
        run.restore_cwd()
