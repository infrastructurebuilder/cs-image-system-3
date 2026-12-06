# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What a failed or interrupted run records.

A failed packer block does not discard the lineage records of the builds
that completed before it: stale manifests are removed before the phase, so
what is read after a failure is exactly what this run built; other phases
record nothing after a failure; the runner calls every builder's failure
hook instead of its post hook, even after one raised. The after-apply hooks
run after a failed apply, so what applied is recorded. An interrupted run
is journalled as interrupted and not ok.

history: bundle X item 2, XII items 19 and 32.
"""
from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import pytest
import yaml

from tests.harness import (
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    FixtureRun,
    copy_config,
    docker_id,
    docker_manifest,
)


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path))
    try:
        yield r
    finally:
        r.restore_cwd()


# ------------------------------------- what completed is recorded
#
# The bake is the docker image builder's (pckr-docker), and the image it bakes
# in block-000 of the instance-image tree is the fixture's container image; a
# build's artifact is the committed image's id, as packer's docker builder
# reports it.

#: an earlier run's build, and this run's completed one
OLD, COMPLETED = docker_id("an earlier run's build"), docker_id("the build that completed")


def _block_dir(run: FixtureRun, block: str) -> Path:
    return run.generated / "instance-image" / DOCKER_IMAGE_BUILDER / "image-generation" / block


def _manifest(path: Path, builds: dict[str, str], uuid: str = "u1") -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({
        "last_run_uuid": uuid,
        "builds": [{"name": n, "packer_run_uuid": uuid, "artifact_id": b} for n, b in builds.items()],
    }))


def _instance_bake(run: FixtureRun):
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    assert run.run(["base-image", "instance-image"], apply=False).ok
    run.ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
    return run.ctx.image_builders[DOCKER_IMAGE_BUILDER], ExecutionLifecyclePhase.IMAGE_GENERATION


def test_an_earlier_runs_manifests_are_removed_before_the_bake(run):
    from cs_image_system.engine.materialize import mirror_path
    builder, phase = _instance_bake(run)
    try:
        block = _block_dir(run, "block-000")
        generated = docker_manifest(run, "instance-image", {DOCKER_IMAGE: OLD})
        assert generated == block / "manifest.json"
        mirrored = mirror_path(Path(run.ctx.working_path), block) / "manifest.json"
        _manifest(mirrored, {DOCKER_IMAGE: OLD})
        builder.pre_finalize_phase(phase)
        assert not generated.exists() and not mirrored.exists()
    finally:
        run.ctx.current_lifecycle = None


def test_a_failed_phase_records_the_builds_that_completed_and_nothing_else(run, caplog):
    builder, phase = _instance_bake(run)
    try:
        builder.pre_finalize_phase(phase)                         # what a real phase does first
        docker_manifest(run, "instance-image", {DOCKER_IMAGE: COMPLETED})
        # no manifest in any other block: those builds failed, or never ran
        with caplog.at_level(logging.WARNING):
            builder.post_failed_phase(phase)
    finally:
        run.ctx.current_lifecycle = None
    builds = yaml.safe_load((run.meta_state / "lineage.yaml").read_text())["builds"]
    assert [b["build_id"] for b in builds] == [COMPLETED]
    assert builds[0]["series"] == DOCKER_IMAGE and builds[0]["tests"]["in_bake"] is True
    assert any(COMPLETED in r.getMessage() for r in caplog.records), "the completed build is named"


def test_other_phases_record_nothing_after_a_failure(run):
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    builder, _ = _instance_bake(run)
    try:
        docker_manifest(run, "instance-image", {DOCKER_IMAGE: COMPLETED})
        builder.post_failed_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
    finally:
        run.ctx.current_lifecycle = None
    lineage = run.meta_state / "lineage.yaml"
    assert not lineage.exists() or not (yaml.safe_load(lineage.read_text()) or {}).get("builds")


class _Builder:
    def __init__(self, calls: list[str], name: str, fail: bool = False):
        self.calls, self.name, self.fail = calls, name, fail

    def get_display_name(self) -> str:
        return self.name

    def pre_finalize_phase(self, phase):
        self.calls.append(f"{self.name}:pre")

    def post_finalize_phase(self, phase):
        self.calls.append(f"{self.name}:post")

    def post_failed_phase(self, phase):
        self.calls.append(f"{self.name}:failed")
        if self.fail:
            raise RuntimeError("cannot read")


@pytest.mark.parametrize("how", ["exit code", "exception"])
def test_the_runner_calls_the_failure_hook_instead_of_post(run, tmp_path, how):
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.commands.run_lifecycles import _execute_in_process
    calls: list[str] = []

    def execute(skips: bool = False):
        if how == "exception":
            raise RuntimeError("packer died")
        return SimpleNamespace(returncode=1)

    # the one executor renders the line itself, so the stand-in executable
    # carries what a line is rendered from
    executable = SimpleNamespace(execute=execute, binary="packer", args=["build", "."], working_directory=None)
    ctx = SimpleNamespace(
        current_lifecycle=None, dry_run=False, generation_path=tmp_path,
        all_sorted_builders=[_Builder(calls, "a", fail=True), _Builder(calls, "b")])
    # the failure hook is the finalizer's, bound to the run; the fake context
    # gets a real Finalizer over itself, and the lifecycle runner's loop IS
    # the finalizer's one executor (execute_phase). The runner asks the
    # finalizer for the phases and their executables, so the stand-ins for
    # the queue are the finalizer's
    from cs_image_system.engine.finalizer import Finalizer
    finalizer = cast(Any, Finalizer(cast(Any, ctx)))
    finalizer.finalization_phases_for = lambda lc: [ExecutionLifecyclePhase.IMAGE_GENERATION]
    finalizer.get_finalization_executables_for_phase = lambda phase, lc: [executable]
    ctx.finalizer = finalizer
    cwd = os.getcwd()
    assert _execute_in_process(cast(Any, ctx), Lifecycle.INSTANCE_IMAGE) is False
    # every builder's failure hook ran, even after the first one raised; no post hook ran
    assert calls == ["a:pre", "b:pre", "a:failed", "b:failed"]
    assert os.getcwd() == cwd


# ------------------------------------- after a failed apply, and after an interrupt

def test_the_after_apply_hooks_run_after_a_failed_apply_so_what_applied_is_recorded(tmp_path, monkeypatch):
    from cs_image_system.engine.commands import run_lifecycles as rl
    run = FixtureRun(tmp_path, monkeypatch, dry_run=False)
    try:
        seen: list[str] = []
        monkeypatch.setattr(rl, "_execute_in_process", lambda ctx, lc: False)
        monkeypatch.setattr(rl, "_AFTER_APPLY", [lambda ctx, lc: seen.append(lc.value)])
        summary = run.run(["storage"], apply=True)
        assert not summary.ok and summary.apply.get("storage") == "failed"
        assert seen == ["storage"], "the hooks ran once, after the failed apply"
    finally:
        run.restore_cwd()


def test_an_interrupted_run_is_journalled_as_interrupted_and_not_ok(tmp_path, monkeypatch):
    from cs_image_system.engine.commands import run_lifecycles as rl
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        def ctrl_c(ctx, summary):
            raise KeyboardInterrupt
        monkeypatch.setattr(rl, "apply_lifecycles", ctrl_c)
        with pytest.raises(KeyboardInterrupt):
            run.run(["identity"], apply=True)
        entries = yaml.safe_load((run.meta_state / "runs.yaml").read_text())["runs"]
        last = entries[-1]
        assert last["ok"] is False and "KeyboardInterrupt" in last["error"], last
        summary = (run.generated / "run-summary.json").read_text()
        assert '"ok": false' in summary and "interrupted" in summary
    finally:
        run.restore_cwd()
