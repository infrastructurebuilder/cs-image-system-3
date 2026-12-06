# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Convergent bakes: an image bakes only when its inputs changed,
its parent moved under `parent_policy: follow`, `update.refresh_days` is
due, or the operator forced it -- a second run on a converged tree bakes
nothing, and the bake plan says why for every image.

Cloud-free, on the fixture's docker runtime (docker-fixture, baked by
pckr-docker, launched by tofu-docker): the chain is the docker base
rh10-container and its child imgfile-container (which carries
setup_dask.yml), the child following its base as the chain's child does;
the test's copy declares a third docker series from the same base, the one
`--only` leaves out. The copy gets a seeded lineage whose recorded
fingerprints are the ones the current tree computes (the converged state),
then one input at a time is changed.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
import yaml

from tests.harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_CAPABILITIES,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    FixtureRun,
    cli_context,
    copy_config,
    declare_docker_image,
    docker_id,
    load_context,
    stub_environment,
)

RT = DOCKER
BUILDER = DOCKER_IMAGE_BUILDER    # the docker runtime's image builder
BASE = DOCKER_BASE
DASK = DOCKER_IMAGE               # the chain's child: it carries setup_dask.yml
#: a third series of the docker runtime, declared in the test's copy, from the same base
THIRD = "imgfile-container-third"
# the seeded chain's builds (a build id on docker is the image id)
BASE_ID, BASE_NEW = docker_id("base build 0901"), docker_id("base build 0902")
DASK_ID, DASK_NEW = docker_id("child build 0901"), docker_id("child build 0902")


def _pkr_sources(run: FixtureRun) -> set[str]:
    """`<series>@<runtime>` for every emitted packer source, the runtime read
    from the image builder whose directory holds it."""
    out: set[str] = set()
    for p in run.generated.rglob("*source-*.pkr.hcl"):
        builder = p.relative_to(run.generated).parts[1]
        rt = str(run.ctx.image_builders[builder].model.get_runtime_provider())
        name = p.name.split("-source-", 1)[1].rsplit("-block-", 1)[0]
        out.add(f"{name}@{rt}")
    return out


def _set_dask_parent_policy(root: Path, policy: str) -> None:
    p = root / "images" / "image5.yaml"
    d = yaml.safe_load(p.read_text())
    for img in d.get("images") or []:
        if img.get("name") == DASK:
            img["parent_policy"] = policy
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _set_refresh_days(root: Path, days: int) -> None:
    """Add `refresh_days` INSIDE the OS builder's existing `update:` block."""
    p = root / "cfg" / "os-builders.yml"
    text = p.read_text()
    start = text.index(f"  - name: {BASE}\n")
    end = text.find("\n  - name: ", start + 1)
    entry = text[start:end if end != -1 else len(text)]
    assert entry.count("    update:\n") == 1, f"the fixture's {BASE} entry declares one update: block"
    entry = entry.replace("    update:\n", f"    update:\n      refresh_days: {days}\n")
    p.write_text(text[:start] + entry + (text[end:] if end != -1 else ""))


def chain_copy(tmp_path: Path) -> Path:
    """A copy of the fixture whose chain child follows its base and whose
    docker runtime bakes a third series from the same base."""
    root = copy_config(tmp_path)
    _set_dask_parent_policy(root, "follow")
    declare_docker_image(root, THIRD)
    return root


def _seed_converged(root: Path, tmp_path: Path, monkeypatch, *, run_id: str = "2026_09_01t00_00_00_000000",
                    dask_policy: str | None = None) -> None:
    """Record a docker base + child chain whose fingerprints equal what the
    tree computes now, with the child's pin at the base: a converged state."""
    if dask_policy:
        _set_dask_parent_policy(root, dask_policy)
    stub_environment(monkeypatch)          # never a real daemon
    ctx = load_context(root)
    from cs_image_system.base.lineage import find_image, input_fingerprint
    ms = root / "meta-state"
    ms.mkdir(exist_ok=True)
    base_id, dask_id = BASE_ID, DASK_ID
    (ms / "pins.yaml").write_text(yaml.safe_dump({"images": {f"{DASK}@{RT}": base_id},
                                                  "instances": {}, "upgrades": []}, sort_keys=True))
    common = {"mods": [], "local_mods": False, "update": None, "tests": {"assertions": 0, "in_bake": True},
              "capabilities": {k: list(v) for k, v in DOCKER_CAPABILITIES.items()}}

    def write(base_fp: str, dask_fp: str) -> None:
        (ms / "lineage.yaml").write_text(yaml.safe_dump({"builds": [
            {"build_id": base_id, "name": f"{BASE}-{RT}-20260901-000000", "series": BASE, "runtime": RT,
             "parent": "vendor",
             "run": run_id, "chain": [], "input_fingerprint": base_fp, **common},
            {"build_id": dask_id, "name": f"{DASK}-{BUILDER}-20260901-000100", "series": DASK, "runtime": RT,
             "parent": base_id,
             "run": run_id, "chain": [DASK], "input_fingerprint": dask_fp, **common},
        ]}, sort_keys=True))
    # two passes: the child's capability stamp is inherited from the RECORDED
    # parent build (N24), so the records must exist before fingerprinting
    write("", "")
    ctx = load_context(root)
    base_fp = input_fingerprint(ctx, find_image(ctx, BASE, RT), RT)
    dask_fp = input_fingerprint(ctx, find_image(ctx, DASK, RT), RT)
    write(base_fp, dask_fp)


@pytest.fixture
def converged(tmp_path: Path, monkeypatch):
    root = chain_copy(tmp_path)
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


def test_converged_tree_bakes_nothing_on_docker(converged, tmp_path, monkeypatch):
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch)
    run = make()
    summary = run.run(["base-image", "instance-image"], apply=True, only=[f"{BASE}@{RT}", f"{DASK}@{RT}"])
    assert summary.ok, summary.error
    assert _pkr_sources(run) == set()
    assert summary.bake_plan[f"{BASE}@{RT}"].startswith("skip: current (build ")
    assert summary.bake_plan[f"{DASK}@{RT}"].startswith("skip: current (build ")
    assert summary.bake_plan[f"{THIRD}@{RT}"] == "skip: not selected (--only)"
    assert (run.generated / "run-summary.json").read_text().count("skip: current") >= 2


def test_first_build_and_forced_bakes(converged, tmp_path, monkeypatch):
    root, make = converged
    run = make()   # no lineage at all: everything is a first build
    summary = run.run(["base-image"], apply=True, only=[f"{BASE}@{RT}"])
    assert summary.ok, summary.error
    assert _pkr_sources(run) == {f"{BASE}@{RT}"}
    entry = summary.bake_plan[f"{BASE}@{RT}"]
    assert entry.startswith("bake:") and "no build" in entry
    _seed_converged(root, tmp_path, monkeypatch)
    run = make()
    summary = run.run(["base-image"], apply=True, only=[f"{BASE}@{RT}"])
    assert summary.ok and _pkr_sources(run) == set()          # --only is a pure filter
    run = make()
    summary = run.run(["base-image"], apply=True, only=[f"{BASE}@{RT}"], force_bake=[BASE])
    assert summary.ok and _pkr_sources(run) == {f"{BASE}@{RT}"}
    assert summary.bake_plan[f"{BASE}@{RT}"] == "bake: forced (--force-bake)"


def test_changed_mod_rebakes_only_the_image_that_carries_it(converged, tmp_path, monkeypatch):
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch)
    (root / "setup_dask.yml").write_text((root / "setup_dask.yml").read_text() + "\n# changed\n")
    run = make()
    summary = run.run(["base-image", "instance-image"], apply=True, only=[f"{BASE}@{RT}", f"{DASK}@{RT}"])
    assert summary.ok, summary.error
    assert _pkr_sources(run) == {f"{DASK}@{RT}"}
    assert summary.bake_plan[f"{DASK}@{RT}"].startswith("bake: inputs changed (")
    assert summary.bake_plan[f"{BASE}@{RT}"].startswith("skip: current")


def test_changed_base_under_pinned_bakes_the_base_alone_and_reports_stale(converged, tmp_path, monkeypatch):
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch, dask_policy="pinned")   # the chain's child follows otherwise
    # a new base build recorded AFTER the pin: the child stays on its pin (N17)
    ms = root / "meta-state"
    lineage = yaml.safe_load((ms / "lineage.yaml").read_text())
    newer = dict(lineage["builds"][0]); newer["build_id"], newer["name"] = BASE_NEW, f"{BASE}-{RT}-20260902-000000"
    newer["run"] = "2026_09_02t00_00_00_000000"
    lineage["builds"].append(newer)
    (ms / "lineage.yaml").write_text(yaml.safe_dump(lineage, sort_keys=True))
    run = make()
    summary = run.run(["instance-image"], apply=True, only=[f"{DASK}@{RT}"])
    assert summary.ok, summary.error
    assert _pkr_sources(run) == set()                            # pinned: the child does not follow
    from cs_image_system.engine.state_query import DRIFT_STALE, image_drift
    drift = image_drift(run.ctx, {RT: [{"image_id": b["build_id"], "tags": {}} for b in lineage["builds"]]})
    stale = [d for d in drift if d.drift == DRIFT_STALE]
    assert [d.name for d in stale] == [f"{DASK}@{RT}"] and not stale[0].hard
    assert "behind series head" in stale[0].detail


def test_follow_rebakes_the_child_from_the_new_base_and_moves_the_pin(converged, tmp_path, monkeypatch):
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch, dask_policy="follow")
    ms = root / "meta-state"
    lineage = yaml.safe_load((ms / "lineage.yaml").read_text())
    base_new = BASE_NEW
    newer = dict(lineage["builds"][0]); newer["build_id"], newer["name"] = base_new, f"{BASE}-{RT}-20260902-000000"
    newer["run"] = "2026_09_02t00_00_00_000000"
    lineage["builds"].append(newer)
    (ms / "lineage.yaml").write_text(yaml.safe_dump(lineage, sort_keys=True))
    run = make()
    summary = run.run(["instance-image"], apply=True, only=[f"{DASK}@{RT}"])
    assert summary.ok, summary.error
    assert _pkr_sources(run) == {f"{DASK}@{RT}"}
    assert summary.bake_plan[f"{DASK}@{RT}"].startswith("bake: parent moved ")
    text = "\n".join(p.read_text() for p in run.generated.rglob(f"*source-{DASK}*.pkr.hcl"))
    assert f'image = "{base_new}"' in text                        # the bake starts from the new base build
    # a dry run moved nothing
    assert run.ctx.meta_state.image_pin(DASK, RT) == BASE_ID
    # the record of a successful bake moves the pin (op: follow)
    from cs_image_system.base.lineage import find_image, record_build
    record_build(run.ctx, find_image(run.ctx, DASK, RT), RT, DASK_NEW,
                 None, lambda series: None)
    assert run.ctx.meta_state.image_pin(DASK, RT) == base_new
    ops = [(u["op"], u["from"], u["to"]) for u in run.ctx.meta_state._pins()["upgrades"]]
    assert ("follow", BASE_ID, base_new) in ops


def test_refresh_days_rebakes_an_old_head(converged, tmp_path, monkeypatch):
    """`update.refresh_days`: package updates are invisible to the fingerprint,
    so an old-enough head bakes again by age alone."""
    root, make = converged
    _set_refresh_days(root, 30)
    _seed_converged(root, tmp_path, monkeypatch, run_id="2026_08_01t00_00_00_000000")   # ~5 weeks before "now"
    from cs_image_system.base import lineage

    class _Now(datetime):
        @classmethod
        def now(cls, tz=None):
            return cls(2026, 9, 7, 12, 0, 0)
    monkeypatch.setattr(lineage, "datetime", _Now)
    run = make()
    summary = run.run(["base-image"], apply=True, only=[f"{BASE}@{RT}"])
    assert summary.ok, summary.error
    assert summary.bake_plan[f"{BASE}@{RT}"].startswith("bake: update policy: head ")
    assert _pkr_sources(run) == {f"{BASE}@{RT}"}
    # a young enough head is current
    _seed_converged(root, tmp_path, monkeypatch, run_id="2026_09_01t00_00_00_000000")
    run = make()
    summary = run.run(["base-image"], apply=True, only=[f"{BASE}@{RT}"])
    assert summary.ok and _pkr_sources(run) == set()


def test_policies_are_validated(converged, tmp_path, monkeypatch):
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch, dask_policy="sometimes")
    run = make()
    summary = run.run(["instance-image"], apply=False, only=["none"])
    assert not summary.ok
    assert any("parent_policy 'sometimes'" in e for e in summary.validation_errors)


def test_instance_follow_plans_a_replacement_and_moves_the_pin_after_apply(converged, tmp_path, monkeypatch):
    """An instance with image_policy: follow is replaced when its
    image's head moves; the pin moves after the apply, not at generation."""
    root, make = converged
    _seed_converged(root, tmp_path, monkeypatch)
    ms_dir = root / "meta-state"
    lineage = yaml.safe_load((ms_dir / "lineage.yaml").read_text())
    old_dask = lineage["builds"][1]["build_id"]
    new_dask = DASK_NEW
    newer = dict(lineage["builds"][1]); newer["build_id"], newer["name"] = new_dask, f"{DASK}-{BUILDER}-20260902-000100"
    newer["run"] = "2026_09_02t00_00_00_000000"
    lineage["builds"].append(newer)
    (ms_dir / "lineage.yaml").write_text(yaml.safe_dump(lineage, sort_keys=True))
    pins = yaml.safe_load((ms_dir / "pins.yaml").read_text())
    pins["instances"][DOCKER_INSTANCE] = old_dask
    (ms_dir / "pins.yaml").write_text(yaml.safe_dump(pins, sort_keys=True))
    (ms_dir / "launch-params.yaml").write_text(yaml.safe_dump(
        {"instances": {DOCKER_INSTANCE: {"build": old_dask, "launched": True, "launched_run": "r0",
                                         "hostname": DOCKER_INSTANCE}}}))
    inst = root / "instances" / "instances.yaml"
    d = yaml.safe_load(inst.read_text())
    for i in d["instances"]:
        if i["name"] == DOCKER_INSTANCE:
            i["image_policy"] = "follow"
    inst.write_text(yaml.safe_dump(d, sort_keys=False))
    run = make()
    summary = run.run(["instance-image"], apply=True, only=["none"])
    assert summary.ok, summary.error
    script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
    assert "-replace=module.instance_container_test.docker_container.this" in script
    tf = "\n".join(p.read_text() for p in (run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER).rglob("*.tf"))
    assert new_dask in tf and old_dask not in tf
    assert run.ctx.meta_state.instance_pin(DOCKER_INSTANCE) == old_dask     # nothing moved by generation
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    run.ctx.config["apply_instances"] = [RT]
    run.ctx.instance_builders[DOCKER_INSTANCE_BUILDER].post_finalize_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
    assert run.ctx.meta_state.instance_pin(DOCKER_INSTANCE) == new_dask
    ops = [(u["op"], u["name"]) for u in run.ctx.meta_state._pins()["upgrades"]]
    assert ("follow", DOCKER_INSTANCE) in ops
    assert DOCKER_INSTANCE not in run.ctx.meta_state.pending_replacements()


def test_strict_state_query_reports_stale_but_does_not_fail_on_it(monkeypatch, capsys):
    """`stale` is a pin-policy state (upgrade image / follow), not a reality
    mismatch: `state query --strict` prints it and still exits 0; a real
    drift class still fails."""
    import typer

    from cs_image_system.engine.state_query import DRIFT_MISSING, DRIFT_STALE, Drift, StateReport
    from cs_image_system.system import cli

    def fake_query(report_drift):
        r = StateReport(run="r")
        r.drift = report_drift
        return r
    sq = cli      # patched where they are read (top-level imports)
    monkeypatch.setattr(sq, "query_state", lambda ctx: fake_query([Drift("image", "x@rt", DRIFT_STALE, "behind")]))
    monkeypatch.setattr(sq, "write_state_report", lambda ctx, r: "report.json")
    from types import SimpleNamespace
    typer_cntx = cli_context(SimpleNamespace(run_id="run-1"))   # the command passes what the load returned (and reads its run_id)
    cli.state_query_command(typer_cntx, strict=True, as_json=False)          # exits 0
    assert "stale" in capsys.readouterr().out
    monkeypatch.setattr(sq, "query_state", lambda ctx: fake_query([Drift("image", "y", DRIFT_MISSING, "gone")]))
    with pytest.raises(typer.Exit) as e:
        cli.state_query_command(typer_cntx, strict=True, as_json=False)
    assert e.value.exit_code == 1
