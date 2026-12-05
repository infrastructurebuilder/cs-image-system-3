# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""scoped-runs (PLAN.md; findings 23, 24, 33): the run does exactly what
was asked, and the gate judges exactly what was planned.

* every gated apply sequence starts by deleting any leftover tfplan and
  re-checks the apply_* flag at execution time (`apply-check`);
* `gate-plan --planfile` refuses a planfile older than the root's HCL;
* `run --only <image>` scopes the bake surface to the named images and
  hard-fails on unknown names; terraform roots stay declarative.
"""
from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path

import pytest

from tests.harness import (
    DOCKER,
    DOCKER_2,
    DOCKER_BASE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_STORAGE,
    DOCKER_STORAGE_BUILDER,
    DOCKER_VOLUME_2,
    PCKR_DOCKER_2,
    STORAGE_2,
    TOFU_DOCKER_2,
    FixtureRun,
    command_lines,
    copy_config,
    declare_container,
    declare_docker_base,
    equip_docker_2,
)

#: a second docker base, declared in a test's own copy for the --only cases
OTHER_BASE = "deb12-container"
#: a second container of the fixture's docker image, declared in a test's own copy
OTHER_CONTAINER = "container-test-b"


@pytest.fixture
def fixture_run(tmp_path: Path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        yield run
    finally:
        run.restore_cwd()


@pytest.fixture
def fixture_run_of(tmp_path: Path, monkeypatch):
    """``make(*declare)``: a run over a copy of the fixture to which each of
    ``declare`` (a function of the copy's root) added its declarations."""
    runs: list[FixtureRun] = []

    def make(*declare: Callable[[Path], object]) -> FixtureRun:
        root = copy_config(tmp_path)
        for add in declare:
            add(root)
        run = FixtureRun(tmp_path, monkeypatch, config_root=root)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for run in runs:
            run.restore_cwd()


@pytest.fixture
def fixture_run_2(fixture_run_of):
    """A run whose second docker runtime has an image builder, an instance
    root, a storage root, an image, a volume and a container of its own."""
    return fixture_run_of(equip_docker_2)


def _script(run: FixtureRun, lifecycle: str) -> str:
    return (run.generated / lifecycle / f"run-{lifecycle}.sh").read_text()


def _set_flag_in_file(run: FixtureRun, key: str, value: bool | str) -> None:
    """Write the flag into the COPY's config file (what apply-check reads);
    the live fixture's transient flag state must not leak into these tests.
    A string is written verbatim (a YAML flow list for per-root scoping)."""
    import re
    cfg = run.config_root / "cfg" / "_config.yml"
    shown = value if isinstance(value, str) else str(value).lower()
    text, n = re.subn(rf"^(  {key}:) \S+.*$", rf"\1 {shown}", cfg.read_text(), flags=re.M)
    assert n == 1, key
    cfg.write_text(text)


def _applies_by_workspace(script: str) -> dict[str, dict[str, object]]:
    """Per workspace directory of a runner script: whether an apply is
    emitted there, and which ``--root`` its guarding apply-check names."""
    out: dict[str, dict[str, object]] = {}
    for line in command_lines(script):
        ws = line.split('"')[1]
        entry = out.setdefault(ws, {"apply": False, "root": None})
        if "apply -input=false tfplan" in line:
            entry["apply"] = True
        if "apply-check" in line:
            entry["root"] = line.split("--root ")[1].split()[0]
    return out


def test_gated_sequences_clear_stale_planfiles_and_recheck_flags(fixture_run):
    """Findings 24/33 in the emitted runner scripts: rm -f tfplan opens every
    plan->gate->apply sequence, and (with the apply flag on) apply-check
    guards the apply at execution time."""
    fixture_run.ctx.config["apply_storage"] = True
    fixture_run.ctx.config["apply_instances"] = False
    summary = fixture_run.run(["storage", "instance-image"], apply=True)
    assert summary.ok, summary.error
    storage = _script(fixture_run, "storage")
    instances = _script(fixture_run, "instance-image")
    for script in (storage, instances):
        assert "rm -f tfplan" in script
        rm_i, plan_i = script.index("rm -f tfplan"), script.index("plan -input=false")
        assert rm_i < plan_i
    # flag on -> the apply is guarded by an execution-time re-check
    assert "apply-check --lifecycle storage" in storage
    assert storage.index("gate-plan") < storage.index("apply-check --lifecycle storage") \
        < storage.index("apply -input=false tfplan")
    # flag off -> no apply, hence no check to emit
    assert "apply-check" not in instances
    assert "apply -input=false" not in instances


def test_apply_check_refuses_when_flag_is_off_now(fixture_run, tmp_path, capsys):
    """Finding 24 end to end: a script generated under yesterday's flags asks
    apply-check at execution time, and TODAY's config says no."""
    import typer

    from cs_image_system.system.cli import apply_check_command
    _set_flag_in_file(fixture_run, "apply_storage", False)
    os.chdir(fixture_run.config_root / "cfg")  # anywhere under the config root
    with pytest.raises(typer.Exit) as e:
        apply_check_command(lifecycle="storage", config_root=None)
    assert e.value.exit_code == 3
    assert "apply_storage is false NOW" in capsys.readouterr().err
    # flip the flag in the FILE (what apply-check actually reads) -> passes
    cfg = fixture_run.config_root / "cfg" / "_config.yml"
    cfg.write_text(cfg.read_text().replace("apply_storage: false", "apply_storage: true"))
    apply_check_command(lifecycle="storage", config_root=None)
    # outside any config tree -> refuses rather than guessing
    os.chdir(tmp_path)
    with pytest.raises(typer.Exit) as e:
        apply_check_command(lifecycle="storage", config_root=None)
    assert e.value.exit_code == 3


def test_apply_check_works_through_the_real_cli(fixture_run):
    """Found live (first GCP apply): the CLI root callback loaded the full
    configuration tree from the runner's working directory and died before
    apply-check ran; apply-check must be a config-free utility command like
    gate-plan."""
    import subprocess
    _set_flag_in_file(fixture_run, "apply_storage", False)
    r = subprocess.run(["uv", "run", "cs-image-system", "apply-check", "--lifecycle", "storage"],
                       cwd=fixture_run.config_root / "cfg", capture_output=True, text=True)
    assert r.returncode == 3, r.stderr  # flag is off -> clean refusal, not a config crash
    assert "apply_storage is false NOW" in r.stderr
    assert "Failed to read configuration" not in r.stderr


@pytest.mark.parametrize("value, root, aliases, expected", [
    (True, None, (), True),
    (True, "docker-volume-2", (), True),
    (False, "docker-volume-2", (), False),
    (None, "docker-volume-2", (), False),
    ([], "docker-volume-2", (), False),
    (["docker-fixture"], None, (), True),                          # the lifecycle as a whole is "on"
    (["docker-fixture"], "docker-volume", ["docker-fixture"], True),   # listed by runtime alias
    (["docker-volume"], "docker-volume", ["docker-fixture"], True),    # listed by root name
    (["docker-fixture"], "docker-volume-2", ["docker-fixture-2"], False),
    ("docker-fixture", "docker-volume", ["docker-fixture"], True),     # a bare string is a one-entry list
    (["docker-volume", "tofu-docker-2"], "tofu-docker-2", (), True),
])
def test_apply_flag_allows(value, root, aliases, expected):
    """The one rule behind apply_<lifecycle>: bool → everything or nothing;
    a list → exactly the roots listed by builder name or runtime."""
    from cs_image_system.base.utils import apply_flag_allows
    assert apply_flag_allows(value, root, aliases) is expected


def test_list_valued_flag_scopes_the_apply_to_the_listed_roots(fixture_run_2):
    """Per-root apply scoping: with apply_storage listing one
    runtime and apply_instances one root, only those roots' sequences carry
    an apply (guarded by an apply-check naming the root); every other root
    of the lifecycle -- the second docker runtime's among them -- still
    plans and gates: nothing is undeclared."""
    fixture_run = fixture_run_2
    fixture_run.ctx.config["apply_storage"] = ["docker-fixture"]   # by runtime
    fixture_run.ctx.config["apply_instances"] = ["tofu-docker"]    # by root name
    summary = fixture_run.run(["identity", "storage", "instance-image"], apply=True)
    assert summary.ok, summary.error
    storage = _applies_by_workspace(_script(fixture_run, "storage"))
    assert {e["root"] for e in storage.values() if e["root"]} == {"docker-volume"}
    for ws, e in storage.items():
        assert "plan -input=false" not in ws  # (workspace dirs only)
        assert e["apply"] is (e["root"] is not None), ws
    assert "--root docker-volume --root-alias docker-fixture" in _script(fixture_run, "storage")
    instances = _applies_by_workspace(_script(fixture_run, "instance-image"))
    assert {e["root"] for e in instances.values() if e["root"]} == {"tofu-docker"}
    for ws, e in instances.items():
        assert e["apply"] is (e["root"] is not None), ws
    script = _script(fixture_run, "instance-image")
    assert "--root tofu-docker --root-alias docker-fixture" in script
    assert f"--root {TOFU_DOCKER_2}" not in script
    assert f"--root {DOCKER_VOLUME_2}" not in _script(fixture_run, "storage")
    unlisted = [ws for ws in [*storage, *instances] if TOFU_DOCKER_2 in ws or DOCKER_VOLUME_2 in ws]
    assert unlisted and not any((storage | instances)[ws]["apply"] for ws in unlisted)   # planned, not applied
    import yaml as _yaml
    declared = _yaml.safe_load((fixture_run.config_root / "cfg" / "instance-builders.yml").read_text())["instance_builders"]
    assert script.count("plan -input=false") == len(declared)  # every root still plans and gates
    assert script.count("gate-plan") == len(declared)


SECOND_ROOT_2, SECOND_STORAGE_2 = "docker-volume-2b", "container_data_2b"


def _two_storage_roots_on_docker_2(root) -> None:
    """The second docker runtime's own builders, and a second storage root on
    it beside its first, each with a volume: listing the runtime must select
    every storage root it holds, not only one."""
    import yaml
    equip_docker_2(root)
    for rel, key, entry in (
            ("cfg/storage-builders.yml", "storage_builders",
             {"name": SECOND_ROOT_2, "type": "tf-docker-volume", "runtime": DOCKER_2, "executable": "open-tofu-1",
              "variables": {"tags": {"project": "MyProject"}}}),
            ("storages/container.yaml", "storages",
             {"name": SECOND_STORAGE_2, "type": SECOND_ROOT_2, "runtime": DOCKER_2, "mount_point": "/mnt/more",
              "groups": ["pxgroup"], "state": "active"})):
        path = root / rel
        doc = yaml.safe_load(path.read_text())
        doc[key].append(entry)
        path.write_text(yaml.safe_dump(doc, sort_keys=False))


def test_storage_transitions_are_recorded_only_for_roots_that_applied(fixture_run_of):
    """The after-apply storage hook reads the list the same way: a copy
    without meta-state has every storage pending None -> active; with the
    flag listing the second docker runtime alone, the storages of every
    root on it become real, and none elsewhere."""
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.read_models import record_storage_transitions
    fixture_run = fixture_run_of(_two_storage_roots_on_docker_2)
    assert fixture_run.run(["storage"], apply=False).ok
    ms = fixture_run.ctx.meta_state
    fixture_run.ctx.config["apply_storage"] = [DOCKER_2]
    record_storage_transitions(fixture_run.ctx, Lifecycle.STORAGE)
    # storages are declared by name under a builder (their root): container_data_2
    # and container_data_2b are on the second runtime's two roots, container_data
    # a docker-volume one on the first
    assert ms.storage_state(STORAGE_2) == "active" and ms.storage_state(SECOND_STORAGE_2) == "active"
    assert ms.storage_state(DOCKER_STORAGE) is None
    fixture_run.ctx.config["apply_storage"] = [DOCKER_STORAGE_BUILDER]   # by builder name: one root
    record_storage_transitions(fixture_run.ctx, Lifecycle.STORAGE)
    assert ms.storage_state(DOCKER_STORAGE) == "active"


def test_apply_check_refuses_an_unlisted_root(fixture_run, capsys):
    """The execution-time re-check reads a list-valued flag the same way
    generation does: an unlisted root is refused, a root listed by its
    runtime alias passes, and an unscoped check treats the list as 'on'."""
    import typer

    from cs_image_system.system.cli import apply_check_command
    _set_flag_in_file(fixture_run, "apply_storage", "[docker-fixture]")
    os.chdir(fixture_run.config_root / "cfg")
    with pytest.raises(typer.Exit) as e:
        apply_check_command(lifecycle="storage", config_root=None,
                            apply_root=DOCKER_VOLUME_2, root_alias=[DOCKER_2])
    assert e.value.exit_code == 3
    err = capsys.readouterr().err
    assert "apply_storage is ['docker-fixture'] NOW" in err and f"for root '{DOCKER_VOLUME_2}'" in err
    apply_check_command(lifecycle="storage", config_root=None,
                        apply_root="docker-volume", root_alias=["docker-fixture"])
    apply_check_command(lifecycle="storage", config_root=None)


def test_stale_planfile_is_refused_by_the_gate(tmp_path):
    """Finding 33: the exact live failure -- a plan fails, the previous
    sequence's tfplan remains, the gate must not judge it."""
    from cs_image_system.engine.commands.gate import planfile_is_stale
    root = tmp_path / "instance-generation"
    root.mkdir()
    plan = root / "tfplan"
    assert planfile_is_stale(plan)  # missing: the plan step produced nothing
    plan.write_bytes(b"old")
    time.sleep(0.01)
    (root / "main.tf").write_text("# regenerated after the plan")
    reason = planfile_is_stale(plan)
    assert reason and "main.tf" in reason
    # fresh plan (newer than every .tf) passes
    time.sleep(0.01)
    plan.write_bytes(b"fresh")
    assert planfile_is_stale(plan) is None


def test_only_scopes_the_bake_surface(fixture_run_of):
    """Finding 23: --only generates sources and bake blocks for the named
    image alone; unselected images leave no bake surface at all. Two docker
    bases: the fixture's and one the copy declares."""
    fixture_run = fixture_run_of(lambda root: declare_docker_base(root, OTHER_BASE))
    summary = fixture_run.run(["base-image"], apply=True, only=[DOCKER_BASE])
    assert summary.ok, summary.error
    files = [str(p.relative_to(fixture_run.generated)) for p in fixture_run.generated.rglob("*.pkr.hcl")]
    text = "\n".join((fixture_run.generated / f).read_text() for f in files)
    assert DOCKER_BASE in text
    assert f"{OTHER_BASE}@{DOCKER}" in summary.bake_plan                  # a candidate the selection left out
    for other in (OTHER_BASE,):
        assert not any(other in f for f in files)
        assert f'"{other}"' not in text


def test_only_with_unknown_name_is_a_hard_error(fixture_run):
    summary = fixture_run.run(["base-image"], apply=True, only=["no-such-image"])
    assert not summary.ok
    assert "unknown image" in (summary.error or "")
    assert "no-such-image" in (summary.error or "")


def _checksums(root: Path) -> dict[str, str]:
    """``{relative path: sha256}`` of every file under ``root``."""
    import hashlib
    return {str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*")) if p.is_file()}


def test_a_refused_only_changes_nothing_and_records_nothing(fixture_run, monkeypatch):
    """The ``--only`` name check is the first thing a run does: the refusal
    comes back to its caller, and the tree (generated output and
    meta-state), the hook plugins, the context's generated lifecycles and
    the on-summary hooks are exactly as they were."""
    from cs_image_system.engine.commands import run_lifecycles as rl
    assert fixture_run.run(["storage"], apply=False).ok         # generated output, a summary and a journal entry
    before = _checksums(fixture_run.config_root)
    generated = fixture_run.ctx.generated_lifecycles
    assert generated
    loads: list[bool] = []
    notified: list[object] = []
    monkeypatch.setattr(rl, "load_hook_plugins", lambda force=False: loads.append(force) or 0)
    monkeypatch.setattr(rl, "_ON_SUMMARY", [notified.append])
    summary = fixture_run.run(["base-image"], apply=True, only=["no-such-image"])
    assert summary.ok is False and summary.requested == [] and summary.error
    assert _checksums(fixture_run.config_root) == before
    assert loads == [] and notified == []
    assert fixture_run.ctx.generated_lifecycles == generated


def test_only_leaves_terraform_roots_declarative(fixture_run_of):
    """--only never filters the instance root: every non-destroyed instance
    is present regardless of the bake selection. The docker instance root
    holds the fixture's container and one the copy declares; the selection
    names their base, not their image."""
    fixture_run = fixture_run_of(lambda root: declare_container(root, OTHER_CONTAINER))
    summary = fixture_run.run(["identity", "storage", "base-image", "instance-image"],
                     apply=False, only=[DOCKER_BASE])
    assert summary.ok, summary.error
    root = fixture_run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER
    tf = "\n".join(p.read_text() for p in root.rglob("*.tf"))
    module = {name: f'module "instance_{name.replace("-", "_")}"' for name in (DOCKER_INSTANCE, OTHER_CONTAINER)}
    assert module[DOCKER_INSTANCE] in tf and module[OTHER_CONTAINER] in tf


def test_stale_scripts_of_unrequested_lifecycles_are_skipped(fixture_run):
    """Finding 34 (found live, first GCP apply): a leftover runner script
    from an earlier run must never execute for an unrequested lifecycle --
    bare-bash execution bypasses the lifecycle hooks, so bakes/applies would
    change reality with no lineage or meta-state recording."""
    assert fixture_run.run(["storage", "base-image"], apply=True).ok  # leaves both scripts
    before = len(fixture_run.journal)
    summary = fixture_run.run(["storage"], apply=True)
    assert summary.ok, summary.error
    assert summary.apply["storage"] == "dry-run"  # requested: enumerated (tests run dry)
    assert summary.apply["base-image"] == "stale-script-skipped"
    # nothing from the base-image tree executed in the second run
    assert not any("image-generation" in c for c in fixture_run.journal[before:])


def test_only_with_runtime_scopes_to_that_runtime_alone(fixture_run_2):
    """`--only <image>@<runtime>`: a multi-runtime DAG bakes the same name on
    several runtimes; the qualified form scopes the bake surface to one. The
    docker base bakes on both docker runtimes, each by its own image builder."""
    fixture_run = fixture_run_2
    summary = fixture_run.run(["base-image"], apply=True, only=[f"{DOCKER_BASE}@{DOCKER}"])
    assert summary.ok, summary.error
    files = [p.relative_to(fixture_run.generated).parts for p in fixture_run.generated.rglob("*.pkr.hcl")]
    assert any(DOCKER_IMAGE_BUILDER in parts for parts in files)
    assert not any(PCKR_DOCKER_2 in parts and "source-" in parts[-1] for parts in files)
    bad = fixture_run.run(["base-image"], apply=True, only=[f"{DOCKER_BASE}@no-such-runtime"])
    assert not bad.ok and f"{DOCKER_BASE}@no-such-runtime" in (bad.error or "")
