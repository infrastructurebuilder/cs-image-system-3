# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Post-bake image tests and a release that means "known correct".

* `tests.post_bake` (the in-bake vocabulary plus `mounts`) is validated at
  generation and run ON the launched instance by `verify instance` over the
  runtime's session command, as one more check ("declared tests");
* the result is recorded per BUILD in meta-state/image-tests.yaml;
* `release` refuses a build whose image declares post-bake tests but has no
  passing record (config.require_image_tests, default on);
* released builds are exempt from retention and an ephemeral runtime's
  disposal (kept, reported as debt), and `empty --runtime` treats them as
  declared -- the operator's decision.

Proven on the fixture's docker runtime (docker-fixture) and its container
container-test, which mounts container_data: the test's copy gives the
container's image (imgfile-container) post-bake tests that mount the
container's data volume and a declared release. The suite runs over the
runtime's own session (`docker exec`), answered by an in-process daemon on
which the case stands the container. The released build's emptiness case
answers the runtime's inventory itself, as the original did (see
`_inventory`).
"""
from __future__ import annotations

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
    DOCKER_STORAGE,
    FIXTURE_CONFIG,
    FixtureRun,
    cli_context,
    copy_config,
    docker_daemons,
    docker_id,
)

RT = DOCKER
DASK = DOCKER_IMAGE                     # the container's image: it carries setup_dask.yml
INSTANCE = DOCKER_INSTANCE              # the fixture's container on the docker runtime
BUILD = docker_id("container build 0910")
BASE = docker_id("base build 0910")


def _declared_mount_point() -> str:
    """The one mount point the fixture's container declares (its data volume)."""
    doc = yaml.safe_load((FIXTURE_CONFIG / "instances" / "instances.yaml").read_text())
    container = next(i for i in doc["instances"] if i["name"] == INSTANCE)
    (mount,) = [m["mount_point"] for m in container["storages"] if m["name"] == DOCKER_STORAGE]
    return str(mount)


MOUNT = _declared_mount_point()


def _with_post_bake_tests(root: Path) -> None:
    """The container's image declares post-bake tests (a command, a file and
    the data volume's mount) and a release for `default`, in the copy at
    ``root``."""
    p = root / "images" / "image5.yaml"
    d = yaml.safe_load(p.read_text())
    for img in d["images"]:
        if img["name"] == DASK:
            img.setdefault("tests", {})["post_bake"] = {
                "commands": [{"run": "python3 -c 'import dask'"}],
                "files": [{"path": "/var/lib/csis/launch-applied"}],
                "mounts": [MOUNT]}
            img["release"] = {"model": "default"}
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def _seed_chain(run: FixtureRun) -> None:
    ms = run.ctx.meta_state
    common = {"chain": [], "mods": [], "local_mods": False, "update": None,
              "tests": {"assertions": 3, "in_bake": True},
              "capabilities": {k: list(v) for k, v in DOCKER_CAPABILITIES.items()}, "runtime": RT}
    ms.add_build({**common, "build_id": BASE, "series": DOCKER_BASE, "name": f"{DOCKER_BASE}-{RT}-20260910-000000",
                  "parent": "vendor", "run": "2026_09_10t00_00_00_000000", "input_fingerprint": "0" * 64})
    ms.add_build({**common, "build_id": BUILD, "series": DASK, "name": f"{DASK}-{DOCKER_IMAGE_BUILDER}-20260910-000000",
                  "parent": BASE, "run": "2026_09_10t00_01_00_000000", "input_fingerprint": "1" * 64})
    ms.bind_instance(INSTANCE, BUILD, "r0")
    ms.record_launch_params(INSTANCE, {"image": DASK, "build": BUILD, "mounts": [{"storage": DOCKER_STORAGE}],
                                       "ephemeral": True, "hostname": INSTANCE, "launched_run": "r0"})


def _standing(run: FixtureRun, monkeypatch, build: str = BUILD):
    """The container standing on the runtime's daemon, created from
    ``build``, with its data volume mounted: ``(daemon, container)``."""
    daemon, _ = docker_daemons(monkeypatch)
    labels = {str(k): str(v) for k, v in run.ctx.services.lineage.config_tags().items()}
    return daemon, daemon.launch(INSTANCE, build, labels=labels, mounts=[MOUNT])


def _inventory(monkeypatch, images: list[str]) -> None:
    """The docker runtime's inventory, answered: no container, ``images``
    (by build id) and the declared data volume. Answered here rather than
    by the daemon: the core matches a released build by its id, and the
    docker runtime's own inventory names an image by its tag or short id
    (specification 007, T016's report), so a released build would read as a
    leftover there."""
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    monkeypatch.setattr(DockerContainerBuilder, "inventory", lambda self: {
        "instances": [], "images": list(images), "disks": [DOCKER_STORAGE], "buckets": []})


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _with_post_bake_tests(root)
    r = FixtureRun(tmp_path, monkeypatch, config_root=root, dry_run=False)
    try:
        yield r
    finally:
        r.restore_cwd()


def test_post_bake_spec_is_validated_and_compiles_to_reportable_assertions(run):
    from cs_image_system.base.image_tests import (
        parse_post_bake_output,
        post_bake_assertions,
        post_bake_script,
        post_bake_spec,
        validate_tests_spec,
    )
    dask = run.ctx.images_map[DASK]
    spec = post_bake_spec(dask)
    assert MOUNT.startswith("/")
    assert spec["mounts"] == [MOUNT] and spec["commands"][0]["run"] == "python3 -c 'import dask'"
    labels = [lbl for lbl, _ in post_bake_assertions(spec)]
    assert labels[-1] == f"mount {MOUNT}" and len(labels) == 3
    script = post_bake_script(spec)
    assert script.startswith("set +e") and script.count("CSIS_TEST") == 6 and f"findmnt -n {MOUNT}" in script
    checks = parse_post_bake_output(spec, "CSIS_TEST 0 PASS\nCSIS_TEST 1 PASS\nCSIS_TEST 2 FAIL\n")
    assert [c["ok"] for c in checks] == [True, True, False] and checks[2]["detail"] == "FAIL"
    checks = parse_post_bake_output(spec, "CSIS_TEST 0 PASS\n")            # the session died after one
    assert [c["ok"] for c in checks] == [True, False, False] and "session ended early" in checks[1]["detail"]
    problems = validate_tests_spec({"post_bake": {"mounts": ["relative"]}}, "x")
    assert len(problems) == 1 and problems[0].startswith("x.post_bake:") and "absolute" in problems[0]
    assert validate_tests_spec({"post_bake": {"nope": 1}}, "x")[0].startswith("x: unknown tests.post_bake keys ['nope']")
    assert validate_tests_spec({"post_bake": []}, "x") == ["x: tests.post_bake must be a map"]
    assert validate_tests_spec({"files": [{"path": "/a"}], "post_bake": {"users": ["u"]}}, "x") == []


def test_verify_runs_the_suite_on_the_instance_and_records_it_per_build(run, monkeypatch):
    from cs_image_system.base.commands.verify_instance import VerificationFailed, verify_instance
    _seed_chain(run)
    daemon, container = _standing(run, monkeypatch)
    record = verify_instance(run.ctx, INSTANCE)
    assert record["ok"] and record["checks"][-1] == {"name": "declared tests", "ok": True,
                                                     "detail": "3 assertion(s) passed"}
    scripts = [script for name, script in daemon.sessions if name == INSTANCE and "CSIS_TEST" in script]
    assert scripts and "import dask" in scripts[0]
    result = run.ctx.meta_state.image_tests()[BUILD]
    assert result["ok"] and result["image"] == DASK and result["instance"] == INSTANCE
    assert [c["ok"] for c in result["checks"]] == [True, True, True]
    # a failing assertion fails the verification and records the failure per build
    container.session = lambda script: ((0, "CSIS_TEST 0 PASS\nCSIS_TEST 1 FAIL\nCSIS_TEST 2 PASS\n")
                                        if "CSIS_TEST" in script else None)
    with pytest.raises(VerificationFailed, match="declared tests: 1 of 3 failed"):
        verify_instance(run.ctx, INSTANCE)
    assert run.ctx.meta_state.image_tests()[BUILD]["ok"] is False


def test_an_image_without_post_bake_tests_verifies_as_before(run, monkeypatch):
    from cs_image_system.base.commands.verify_instance import verify_instance
    _seed_chain(run)
    run.ctx.images_map[DASK].tests = {}
    daemon, _ = _standing(run, monkeypatch)
    record = verify_instance(run.ctx, INSTANCE)
    # the runtime's own checks, and nothing added: no suite, so no session ran one
    assert record["ok"] and [c["name"] for c in record["checks"]] == ["launch script", "booted image",
                                                                      "data disks mounted"]
    assert not [script for _, script in daemon.sessions if "CSIS_TEST" in script], "no session expected"
    assert run.ctx.meta_state.image_tests() == {}


def test_release_requires_a_passing_post_bake_record_where_declared(run):
    from cs_image_system.engine.release import ReleaseError, release
    _seed_chain(run)
    ms = run.ctx.meta_state
    with pytest.raises(ReleaseError, match=f"has no post-bake test record while '{DASK}' declares"):
        release(run.ctx, DASK, BUILD)
    ms.record_image_test(BUILD, {"ok": False, "run": "r1", "instance": INSTANCE, "runtime": RT, "image": DASK,
                                 "time": "t", "checks": [{"name": f"mount {MOUNT}", "ok": False, "detail": "FAIL"}]})
    with pytest.raises(ReleaseError, match=f"failed its post-bake tests in run r1: mount {MOUNT}"):
        release(run.ctx, DASK, BUILD)
    ms.record_image_test(BUILD, {"ok": True, "run": "r2", "instance": INSTANCE, "runtime": RT, "image": DASK,
                                 "time": "t", "checks": []})
    entry = release(run.ctx, DASK, BUILD)
    assert entry["build_id"] == BUILD
    # the knob turns the requirement off; a base image (no post-bake tests) is unaffected either way
    run.ctx.config["require_image_tests"] = False
    ms.record_image_test(BUILD, {"ok": False, "run": "r3", "checks": []})
    assert release(run.ctx, DASK, BUILD, model="other")["model"] == "other"
    assert release(run.ctx, DOCKER_BASE, BASE)["build_id"] == BASE


def test_released_builds_survive_retention_and_count_as_declared(run, monkeypatch):
    from cs_image_system.engine.commands.dispose import retention_plan
    from cs_image_system.engine.commands.runtime_facts import emptiness, released_ids
    from cs_image_system.engine.release import release
    _seed_chain(run)
    ms = run.ctx.meta_state
    ms.remove_launch_params(INSTANCE)
    ms.remove_instance_pin(INSTANCE, "r1", op="ephemeral")
    run.ctx.runtime_builders[RT].model.ephemeral = True                   # the runtime keeps nothing...
    disposable, debt = retention_plan(run.ctx, RT)
    assert {b["build_id"] for b in disposable} == {BASE, BUILD} and debt == []
    ms.record_image_test(BUILD, {"ok": True, "run": "r2", "checks": []})
    release(run.ctx, DASK, BUILD)                                         # ...except a released build
    disposable, debt = retention_plan(run.ctx, RT)
    assert {b["build_id"] for b in disposable} == {BASE}
    assert [b["build_id"] for b, _ in debt] == [BUILD] and "RELEASED" in debt[0][1]
    assert released_ids(run.ctx, RT) == {BUILD}
    _inventory(monkeypatch, [BUILD])
    result = emptiness(run.ctx, RT)
    assert result["empty"] and result["leftovers"]["images"] == []       # a kept release is not a leftover
    _inventory(monkeypatch, [BUILD, BASE])
    assert emptiness(run.ctx, RT)["leftovers"]["images"] == [BASE]


# ---------------------------------------------------- declared releases

def test_declared_release_targets_the_verified_head_only(run):
    """`release: {model}` on an image: the release lifecycle releases each
    runtime's series head that has a PASSING post-bake record and is not
    already current -- found live: on an ephemeral runtime the operator's
    explicit `release` has no moment between the verification and the
    closing retention, which disposed the verified build first."""
    from cs_image_system.engine.release import declared_release_targets, releases
    _seed_chain(run)
    ms = run.ctx.meta_state
    assert run.ctx.images_map[DASK].release == {"model": "default"}
    assert declared_release_targets(run.ctx) == []                        # no passing record yet
    ms.record_image_test(BUILD, {"ok": False, "run": "r1", "checks": []})
    assert declared_release_targets(run.ctx) == []                        # a failed one does not count
    ms.record_image_test(BUILD, {"ok": True, "run": "r2", "checks": []})
    assert declared_release_targets(run.ctx) == [(DASK, RT, BUILD, "default")]
    summary = run.run(["release"], apply=True, only=["none"])
    assert summary.ok, summary.error
    script = (run.generated / "release" / "run-release.sh").read_text()
    assert "release --declared" in script and "--no-dry-run" in script
    # the deferred step, executed: released, then nothing more to do
    from cs_image_system.engine.release import release
    for name, _rt, build_id, model in declared_release_targets(run.ctx):
        release(run.ctx, name, build_id, model=model)
    assert releases(ms)["current"]["default"][DASK] == BUILD
    assert declared_release_targets(run.ctx) == []


def test_release_cli_picks_the_runtimes_head(run):
    """`release <image> --runtime <rt>` releases that runtime's series head
    (the head without a runtime is runtime-blind: the most recent record)."""
    import typer

    from cs_image_system.system.cli import release_command
    _seed_chain(run)
    ms = run.ctx.meta_state
    ms.record_image_test(BUILD, {"ok": True, "run": "r2", "checks": []})
    release_command(ctx=cli_context(run.ctx), image=DASK, build="", model="default", note="", runtime=RT, declared=False)
    from cs_image_system.engine.release import releases
    assert releases(ms)["current"]["default"][DASK] == BUILD
    with pytest.raises(typer.Exit) as e:
        release_command(ctx=cli_context(run.ctx), image=None, build="", model="default", note="", runtime=None, declared=False)
    assert e.value.exit_code == 2


def test_release_declaration_is_validated(tmp_path, monkeypatch):
    import yaml
    root = copy_config(tmp_path)
    p = root / "images" / "image5.yaml"
    d = yaml.safe_load(p.read_text())
    for img in d["images"]:
        if img["name"] == DASK:
            img["release"] = {"nope": 1}
    p.write_text(yaml.safe_dump(d, sort_keys=False))
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        summary = run.run(["release"], apply=False, only=["none"])
        assert not summary.ok and any("release must be {model: <name>}" in e for e in summary.validation_errors)
    finally:
        run.restore_cwd()
