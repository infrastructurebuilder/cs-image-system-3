# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Run scoping safe by construction.

* `--apply-runtime <rt>` implies the bake filter: images on other
  runtimes read `skip: outside the apply scope` in the bake plan;
* a run whose apply scope is a proper subset of the runtimes (a
  list-valued apply flag or --apply-runtime) REFUSES under --no-dry-run
  when its plan would still bake outside that scope -- before any bake --
  unless the operator allowed it or selected images explicitly; a dry
  run warns; a run with no scope at all is untouched;
* the preflight reads the credential caches (never a value) and reports
  each runtime's session against the expected run length; a strict
  preflight refuses on a session that will not outlast the run.
"""
from __future__ import annotations

import re
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

import pytest
import yaml

from tests.harness import (
    DOCKER,
    DOCKER_2,
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_STORAGE_BUILDER,
    DOCKER_VOLUME_2,
    TOFU_DOCKER_2,
    FixtureRun,
    copy_config,
    docker_build,
    docker_id,
    equip_docker_2,
)


def _fresh_copy(tmp_path: Path) -> Path:
    """A config copy with no lineage: every image needs a bake."""
    root = copy_config(tmp_path)
    for f in ("lineage.yaml", "pins.yaml"):
        (root / "meta-state" / f).unlink(missing_ok=True)
    return root


@contextmanager
def _runs_over(tmp_path: Path, monkeypatch, root: Path) -> Iterator:
    """``make(**kw)``: a run over the copy at ``root``; every run's working
    directory is restored at the end."""
    runs: list[FixtureRun] = []

    def make(**kw) -> FixtureRun:
        run = FixtureRun(tmp_path, monkeypatch, config_root=root, **kw)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for r in runs:
            r.restore_cwd()


@pytest.fixture
def fresh(tmp_path: Path, monkeypatch):
    with _runs_over(tmp_path, monkeypatch, _fresh_copy(tmp_path)) as make:
        yield make


@pytest.fixture
def fresh_2(tmp_path: Path, monkeypatch):
    """A fresh copy whose second docker runtime has builders, an image, a
    volume and a container of its own: the runtime outside a docker scope."""
    root = _fresh_copy(tmp_path)
    equip_docker_2(root)
    with _runs_over(tmp_path, monkeypatch, root) as make:
        yield make


@pytest.fixture
def fresh_follow(tmp_path: Path, monkeypatch):
    """A fresh copy whose docker image follows its parent (``parent_policy:
    follow``): the base ``rh10-container`` and its child ``imgfile-container``."""
    root = _fresh_copy(tmp_path)
    path = root / "images" / "image5.yaml"
    doc = yaml.safe_load(path.read_text())
    next(i for i in doc["images"] if i["name"] == DOCKER_IMAGE)["parent_policy"] = "follow"
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    with _runs_over(tmp_path, monkeypatch, root) as make:
        yield make


def _cli_scope(run: FixtureRun, runtime: str) -> list[str]:
    """What `run --apply-runtime <rt>` does before run_lifecycles (the CLI's
    implied filter), as the harness has no CLI."""
    from cs_image_system.engine.commands.runtime_facts import images_on_runtime
    run.ctx.apply_runtime = runtime
    for key in ("apply_storage", "apply_instances"):
        run.ctx.config[key] = [runtime]
    run.ctx.implied_scope = runtime
    return [f"{img}@{runtime}" for img in images_on_runtime(run.ctx, runtime)] or ["none"]


def test_apply_runtime_implies_the_bake_filter_and_the_plan_says_so(fresh_2):
    run = fresh_2()
    only = _cli_scope(run, DOCKER)
    summary = run.run(["base-image", "instance-image"], apply=False, only=only)
    assert summary.ok, summary.error
    plan = summary.bake_plan
    assert all(v.startswith("bake:") for k, v in plan.items() if k.endswith(f"@{DOCKER}"))
    other = {k: v for k, v in plan.items() if k.endswith(f"@{DOCKER_2}")}
    assert other and all(v == f"skip: outside the apply scope (--apply-runtime {DOCKER})" for v in other.values())
    files = [p.relative_to(run.generated).parts for p in run.generated.rglob("*source-*.pkr.hcl")]
    assert files and all(DOCKER_IMAGE_BUILDER in parts for parts in files)   # no other runtime's bake surface at all


def test_a_scoped_run_refuses_bakes_outside_its_scope_before_any_bake(fresh_2):
    from cs_image_system.engine.commands.run_scope import apply_scope_runtimes, unscoped_bakes
    run = fresh_2(dry_run=False)
    run.ctx.config["apply_instances"] = [DOCKER]                # a scoped apply overlay's shape, no --only
    assert apply_scope_runtimes(run.ctx) == {DOCKER}
    summary = run.run(["base-image"], apply=False)
    assert not summary.ok
    assert "run scope:" in str(summary.error) and "['docker-fixture']" in str(summary.error)
    assert f"{DOCKER_BASE}@{DOCKER_2}" in str(summary.error) and "--allow-unscoped-bakes" in str(summary.error)
    assert unscoped_bakes(run.ctx, summary.bake_plan) == sorted(
        k for k, v in summary.bake_plan.items() if v.startswith("bake:") and not k.endswith(f"@{DOCKER}"))   # every other runtime's
    assert not list(run.generated.rglob("*.pkr.hcl"))            # nothing generated, nothing baked


def test_the_operator_may_allow_or_select_explicitly_and_a_dry_run_only_warns(fresh_2, caplog):
    run = fresh_2(dry_run=False)
    run.ctx.config["apply_instances"] = [DOCKER]
    run.ctx.allow_unscoped_bakes = True
    assert run.run(["base-image"], apply=False).ok
    run = fresh_2(dry_run=False)
    run.ctx.config["apply_instances"] = [DOCKER]
    run.ctx.explicit_bake_selection = True                        # --only / --only-runtime was given
    assert run.run(["base-image"], apply=False, only=[f"{DOCKER_BASE}@{DOCKER_2}"]).ok
    run = fresh_2()                                               # dry run
    run.ctx.config["apply_instances"] = [DOCKER]
    with caplog.at_level("WARNING"):
        summary = run.run(["base-image"], apply=False)
    assert summary.ok and any("not refused" in r.message for r in caplog.records)


def test_a_run_with_no_apply_scope_bakes_wherever_the_tree_says(fresh):
    from cs_image_system.engine.commands.run_scope import apply_scope_runtimes
    run = fresh(dry_run=False)
    assert apply_scope_runtimes(run.ctx) is None                  # flags off, no --apply-runtime
    run.ctx.config["apply_instances"] = True
    assert apply_scope_runtimes(run.ctx) is None                  # a bool flag: the whole lifecycle
    run.ctx.config["apply_instances"] = ["tofu-docker"]           # a ROOT name maps to its runtime
    assert apply_scope_runtimes(run.ctx) == {DOCKER}


# ------------------------------------------------------ session lifetimes

# ------------------------------------------------------- roots and follow

def test_only_runtime_scopes_the_terraform_roots_too(tmp_path, monkeypatch):
    """A run scoped to one runtime's images generates and plans no OTHER
    runtime's root (another provider's instance root's family lookup 404'd
    during a scoped bake). A list-valued apply flag alone is NOT a scope: the
    per-root scoping decision keeps every root planning and gating under it.
    The scope is the second docker runtime, whose own instance and storage
    roots are the only ones generated; the first runtime's are the others."""
    from cs_image_system.base.utils import root_in_runtime_scope
    root = copy_config(tmp_path)
    equip_docker_2(root)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    first_runtimes_root = re.compile(rf"{DOCKER_INSTANCE_BUILDER}(?!-2)")   # tofu-docker, never tofu-docker-2
    try:
        run.ctx.only_runtime_scope = DOCKER_2
        assert root_in_runtime_scope(run.ctx, DOCKER_2) and not root_in_runtime_scope(run.ctx, DOCKER) \
            and root_in_runtime_scope(run.ctx, None)
        summary = run.run(["storage", "instance-image"], apply=True, only=["none"])
        assert summary.ok, summary.error
        roots = {p.relative_to(run.generated).parts[1] for p in run.generated.rglob("*.tf")}
        assert TOFU_DOCKER_2 in roots and DOCKER_VOLUME_2 in roots
        assert roots == {TOFU_DOCKER_2, DOCKER_VOLUME_2}                # no other runtime's root at all
        assert not {DOCKER_INSTANCE_BUILDER, DOCKER_STORAGE_BUILDER} & roots
        script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        assert not first_runtimes_root.search(script) and f"{TOFU_DOCKER_2}/instance-generation" in script
        run.ctx.only_runtime_scope = None
        run.ctx.config["apply_instances"] = [DOCKER]                # a flag list scopes applies only
        summary = run.run(["instance-image"], apply=True, only=["none"])
        assert summary.ok, summary.error
        script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        assert f"{DOCKER_INSTANCE_BUILDER}/instance-generation" in script \
            and f"{TOFU_DOCKER_2}/instance-generation" in script
    finally:
        run.restore_cwd()


def test_follow_child_bakes_when_its_parent_bakes_in_the_same_run(fresh_follow):
    """The child under parent_policy: follow read "current" while its
    parent was being re-baked in the same run (the new head is recorded only
    after the bake, so the pin/head comparison saw nothing). A parent that
    bakes this run is a move: the child bakes from the series and the pin
    follows at record time. The chain is the docker base and its container
    image, ``rh10-container -> imgfile-container``."""
    from cs_image_system.base.lineage import effective_parent_build, find_image
    run = fresh_follow()
    ms = run.ctx.meta_state
    base_old, child_old = docker_id("rh10-container old"), docker_id("imgfile-container old")
    ms.add_build(docker_build(DOCKER_BASE, base_old, name="b", run="2026_09_01t00_00_00_000000",
                              input_fingerprint="0" * 64))                                  # stale: will re-bake
    ms.add_build(docker_build(DOCKER_IMAGE, child_old, name="d", parent=base_old, run="2026_09_01t00_00_00_000000",
                              input_fingerprint="1" * 64))
    ms.bind_image(DOCKER_IMAGE, base_old, "r0", DOCKER)
    summary = run.run(["base-image", "instance-image"], apply=False, only=[f"{DOCKER_BASE}@{DOCKER}",
                                                                          f"{DOCKER_IMAGE}@{DOCKER}"])
    assert summary.ok, summary.error
    plan = summary.bake_plan
    assert plan[f"{DOCKER_BASE}@{DOCKER}"].startswith("bake: inputs changed")
    assert plan[f"{DOCKER_IMAGE}@{DOCKER}"] == f"bake: parent {base_old} re-bakes this run (parent_policy: follow)"
    child = find_image(run.ctx, DOCKER_IMAGE, DOCKER)
    # the parent REFERENCE (and so the fingerprint) stays the pin: a bake decision never moves a fingerprint
    assert effective_parent_build(run.ctx, child, DOCKER) == (base_old, None)
