# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Image retention and ephemeral runtimes: the closing
`retention` lifecycle disposes of the builds the declared retention no
longer keeps -- beyond `retention.keep` per image / `retention_keep` per
runtime, or everything on an `ephemeral: true` runtime -- never a build an
instance is pinned to or was launched from (retention debt, reported).
Declared storages are never touched. Proven on the fixture's docker
runtime (docker-fixture), with its second docker runtime
(docker-fixture-2) as the other runtime whose builds must stay put.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from tests.harness import (
    DOCKER,
    DOCKER_2,
    DOCKER_BASE,
    DOCKER_CAPABILITIES,
    DOCKER_IMAGE,
    DOCKER_INSTANCE,
    DOCKER_STORAGE_BUILDER,
    FixtureRun,
    command_lines,
    copy_config,
    docker_id,
)

RT = DOCKER                        # the runtime under test
OTHER = DOCKER_2                   # another runtime, holding builds of the same series


def _seed_builds(root: Path, builds: list[tuple[str, str, str, str]]) -> None:
    """(build_id, series, runtime, run) -- run ids sort chronologically."""
    ms = root / "meta-state"
    ms.mkdir(exist_ok=True)
    common = {"parent": "vendor", "chain": [], "mods": [], "local_mods": False, "update": None,
              "input_fingerprint": "0" * 64, "tests": {"assertions": 0, "in_bake": True},
              "capabilities": {k: list(v) for k, v in DOCKER_CAPABILITIES.items()}}
    (ms / "lineage.yaml").write_text(yaml.safe_dump({"builds": [
        {"build_id": b, "name": b, "series": s, "runtime": r, "run": run, **common} for b, s, r, run in builds
    ]}, sort_keys=True))


def _set_runtime(root: Path, name: str, **fields) -> None:
    p = root / "cfg" / "runtime-builders.yml"
    d = yaml.safe_load(p.read_text())
    for r in d["runtime_builders"]:
        if r["name"] == name:
            r.update(fields)
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _set_image(root: Path, name: str, **fields) -> None:
    for p in (root / "images").glob("*.y*ml"):
        d = yaml.safe_load(p.read_text())
        changed = False
        for img in d.get("images") or []:
            if img.get("name") == name:
                img.update(fields)
                changed = True
        if changed:
            p.write_text(yaml.safe_dump(d, sort_keys=False))


#: the seeded builds' ids: three of the image here, one of the base here, two of the image on the other runtime
IMG_1, IMG_2, IMG_3 = docker_id("image build 1"), docker_id("image build 2"), docker_id("image build 3")
BASE_1 = docker_id("base build 1")
OTHER_1, OTHER_2 = docker_id("other image build 1"), docker_id("other image build 2")

BUILDS = [
    (IMG_1, DOCKER_IMAGE, RT, "2026_09_01t00_00_00_000000"),
    (IMG_2, DOCKER_IMAGE, RT, "2026_09_02t00_00_00_000000"),
    (IMG_3, DOCKER_IMAGE, RT, "2026_09_03t00_00_00_000000"),
    (BASE_1, DOCKER_BASE, RT, "2026_09_01t00_00_00_000000"),
    (OTHER_1, DOCKER_IMAGE, OTHER, "2026_09_01t00_00_00_000000"),
    (OTHER_2, DOCKER_IMAGE, OTHER, "2026_09_02t00_00_00_000000"),
]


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


def test_retention_keeps_the_newest_n_and_reports_debt(prepared):
    from cs_image_system.engine.commands.dispose import retention_plan
    root, make = prepared
    _seed_builds(root, BUILDS)
    _set_image(root, DOCKER_IMAGE, retention={"keep": 1})
    run = make()
    disposable, debt = retention_plan(run.ctx)
    # keep 1 per runtime: the two older here and the older build on the other
    # runtime (by series, then runtime, oldest first)
    assert [b["build_id"] for b in disposable] == [IMG_1, IMG_2, OTHER_1]
    assert debt == []
    assert BASE_1 not in {b["build_id"] for b in disposable}      # no retention declared
    # a pinned build is debt, never disposed
    run.ctx.meta_state.bind_instance(DOCKER_INSTANCE, IMG_1, run.ctx.run_id)
    disposable, debt = retention_plan(run.ctx)
    assert [b["build_id"] for b in disposable] == [IMG_2, OTHER_1]
    assert [(b["build_id"], why) for b, why in debt][0][0] == IMG_1


def test_an_ephemeral_runtime_keeps_nothing_and_the_other_runtime_is_untouched(prepared):
    from cs_image_system.engine.commands.dispose import retention_plan
    root, make = prepared
    _seed_builds(root, BUILDS)
    _set_runtime(root, RT, ephemeral=True)
    run = make()
    disposable, debt = retention_plan(run.ctx)
    assert {b["build_id"] for b in disposable} == {IMG_1, IMG_2, IMG_3, BASE_1}
    assert not any(b["runtime"] == OTHER for b in disposable)
    # runtime-level default applies where the image declares none
    _set_runtime(root, RT, ephemeral=False, retention_keep=2)
    run = make()
    disposable, _ = retention_plan(run.ctx, runtime=RT)
    assert [b["build_id"] for b in disposable] == [IMG_1]


def test_the_closing_lifecycle_emits_the_disposal_after_release(prepared):
    root, make = prepared
    _seed_builds(root, BUILDS)
    _set_runtime(root, RT, ephemeral=True)
    run = make()
    summary = run.run("all", apply=True, only=["none"])
    assert summary.ok, summary.error
    assert summary.requested[-2:] == ["release", "retention"]
    script = run.generated / "retention" / "run-retention.sh"
    assert script.exists()
    lines = command_lines(script.read_text())
    assert any("--no-dry-run dispose image --retention" in ln for ln in lines)
    assert summary.apply["retention"] == "dry-run"


def test_no_retention_declared_means_no_closing_script(prepared):
    root, make = prepared
    _seed_builds(root, BUILDS)
    run = make()
    summary = run.run("all", apply=True, only=["none"])
    assert summary.ok, summary.error
    assert summary.apply["retention"] == "no-script"


def test_retention_disposal_deletes_only_the_disposable_builds(prepared, monkeypatch):
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.engine.commands.dispose import dispose_images
    deleted: list[str] = []
    monkeypatch.setattr(DockerContainerBuilder, "dispose_image", lambda self, b: deleted.append(b) or True)
    root, make = prepared
    _seed_builds(root, [b for b in BUILDS if b[2] == RT])
    _set_image(root, DOCKER_IMAGE, retention={"keep": 1})
    run = make(dry_run=False)
    run.ctx.meta_state.bind_instance(DOCKER_INSTANCE, IMG_1, run.ctx.run_id)
    results = dispose_images(run.ctx, retention=True)
    assert deleted == [IMG_2] and [r.build_id for r in results] == [IMG_2]
    assert {b["build_id"] for b in run.ctx.meta_state.builds()} == {IMG_1, IMG_3, BASE_1}


def test_retention_values_are_validated(prepared):
    root, make = prepared
    _set_image(root, DOCKER_IMAGE, retention={"keep": -1})
    _set_runtime(root, RT, retention_keep=-3)          # a non-int fails at structuring, before validation
    run = make()
    summary = run.run(["instance-image"], apply=False, only=["none"])
    assert not summary.ok
    errs = "\n".join(summary.validation_errors)
    assert "retention must be {keep: <non-negative int>}" in errs
    assert "retention_keep must be a non-negative int" in errs


def test_transient_storages_on_an_ephemeral_runtime_are_torn_down_by_the_closing_phase(tmp_path, monkeypatch):
    """A storage declared by an overlay on an ephemeral runtime is
    destroyed by THIS run's closing phase -- a storage run without the
    declaring overlay -- not left for the next run."""
    root = copy_config(tmp_path)
    _set_runtime(root, RT, ephemeral=True)
    overlay = root / "overlays" / "scratch.yaml"
    overlay.write_text(f"storages:\n  - name: scratch\n    type: {DOCKER_STORAGE_BUILDER}\n    runtime: {RT}\n"
                       "    groups: [pxgroup]\n"
                       f"config:\n  apply_storage: [{RT}]\n")
    knobs = root / "overlays" / "knobs.yaml"
    knobs.write_text(f"config:\n  apply_instances: [{RT}]\n")
    run = FixtureRun(tmp_path, monkeypatch, config_root=root, overlays=[overlay, knobs])
    try:
        assert ("storages", "scratch") in run.ctx.overlay_declared
        summary = run.run("all", apply=True, only=["none"])
        assert summary.ok, summary.error
        lines = command_lines((run.generated / "retention" / "run-retention.sh").read_text())
        teardown = next(ln for ln in lines if "run storage --only none" in ln)
        assert '--overlay "$CSIS_ROOT/overlays/knobs.yaml"' in teardown         # config-only overlays carry over
        assert "scratch.yaml" not in teardown and str(root) not in teardown    # ...by reference
        assert "--no-state-query --no-commit" in teardown
        assert lines.index(teardown) > next(i for i, ln in enumerate(lines) if "dispose image --retention" in ln)
    finally:
        run.restore_cwd()
