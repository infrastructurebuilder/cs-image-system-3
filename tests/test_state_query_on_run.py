# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Every run first asks reality (read-only) and refuses
to proceed on hard drift; providers that cannot answer are reported, not
fatal; --no-state-query keeps the existing report.

The vehicle is the fixture's docker runtime: its image listing answers
from canned reality, and the pinned instance is ``container-test``
(specification 007)."""
from __future__ import annotations

import json

import pytest

from cs_image_system.engine import state_query as sq
from tests.harness import DOCKER, DOCKER_BASE, DOCKER_INSTANCE, FixtureRun, docker_id


@pytest.fixture
def stubbed(monkeypatch):
    """Image hook answering from canned reality, installed AFTER FixtureRun's own
    stubs (call ``stubbed(run)``)."""
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    reality: dict = {"images": {}, "fail_images": False}

    def install(run):
        def images(self, series):
            if reality["fail_images"]:
                raise RuntimeError("daemon unreachable")
            return list(reality["images"].get(self.get_name(), []))
        monkeypatch.setattr(DockerContainerBuilder, "query_images", images)
        return reality
    reality["install"] = install
    return reality


def test_run_queries_state_first_and_records_it(tmp_path, monkeypatch, stubbed):
    run = FixtureRun(tmp_path, monkeypatch)
    stubbed["install"](run)
    try:
        summary = run.run("identity", apply=False, state_query=True)
        assert summary.ok, summary.error
        assert summary.state == {"missing": 0, "foreign": 0, "changed": 0, "stale": 0, "unavailable": 0, "hard": 0}
        report = json.loads(sq.state_report_path(run.ctx).read_text())
        assert report["run"] == run.ctx.run_id
        assert "state" in summary.to_dict()
    finally:
        run.restore_cwd()


def test_hard_drift_refuses_the_run(tmp_path, monkeypatch, stubbed):
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        ms = run.ctx.meta_state
        gone = docker_id("gone")
        ms.add_build({"build_id": gone, "series": DOCKER_BASE, "runtime": DOCKER,
                      "name": "x", "parent": "vendor", "input_fingerprint": "f", "run": "r0",
                      "capabilities": {"identity_types": [], "storage_types": []}, "mods": [], "chain": []})
        ms.bind_instance(DOCKER_INSTANCE, gone, "r0")        # pinned to a build reality no longer has
        summary = run.run("identity", apply=False, state_query=True)
        assert not summary.ok
        assert summary.state and summary.state["hard"] == 1 and summary.state["missing"] == 1
        assert any(gone in e and "PINNED" in e for e in summary.validation_errors)
        # the operator can still run with the previous belief, explicitly
        sq.state_report_path(run.ctx).unlink()
        summary2 = run.run("identity", apply=False, state_query=False)
        assert summary2.ok and summary2.state is None
    finally:
        run.restore_cwd()


def test_unavailable_provider_does_not_block(tmp_path, monkeypatch, stubbed):
    stubbed["fail_images"] = True
    run = FixtureRun(tmp_path, monkeypatch)
    stubbed["install"](run)
    try:
        summary = run.run("identity", apply=False, state_query=True)
        assert summary.ok, summary.error
        assert summary.state and summary.state["unavailable"] >= 1 and summary.state["hard"] == 0
        report = json.loads(sq.state_report_path(run.ctx).read_text())
        assert any("daemon unreachable" in u for u in report["unavailable"])
    finally:
        run.restore_cwd()
