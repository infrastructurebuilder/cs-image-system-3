# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Lineage, pinning and upgrades.

* rebuilding an image yields a new, uniquely named build linked to its
  series, carrying the root's stamp and its recorded mods;
* consumers bind once (first bind, to the series head) and stay pinned;
  existing instances keep their build when the series moves on (zero
  planned changes);
* only an explicit upgrade moves a pin -- exactly one edge, never
  cascading -- and an instance upgrade is a whitelisted replacement; an
  image upgrade never touches instance pins;
* a rebuilt instance image bakes FROM its pinned base build; a launch binds
  unpinned instances to the launched build.

Shown on docker (specification 007): the chain base ``rh10-container`` ->
``imgfile-container`` (``pckr-docker``) -> ``container-test``
(``tofu-docker``) on ``docker-fixture``. A docker build is the committed
image's id; a bake's lineage is its labels; a series' deferred lookup is
its floating tag (the daemon has no "newest image matching a pattern"
query, so the tag the bake moves IS that query). Where a second image off
the same base, or a container of an image never built, is needed, the
test's copy declares one.

History: gate 6 (DESIGN §4 phases F3-F5 and M; N17, N23c, N24).
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml
from harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    FIXED_TIMESTAMP,
    FixtureRun,
    copy_config,
    declare_container,
    declare_docker_image,
    docker_id,
    docker_manifest,
    tree,
)

BASE1, BASE2 = docker_id("build rh10-container r1"), docker_id("build rh10-container r2")
IMG1, IMG2, IMG7 = (docker_id("build imgfile-container r1"), docker_id("build imgfile-container r2"),
                    docker_id("build imgfile-container r7"))
NOPE = docker_id("build nope")
#: the series' floating tags (a deferred parent, a deferred instance image)
BASE_FLOATING = f"csis/fixture:{DOCKER_BASE}-{DOCKER}"
#: a second docker image off the same base, and an image no bake made with a container of it
SIBLING, UNBUILT, UNBUILT_INSTANCE = "imgfile-container-sibling", "imgfile-container-unbuilt", "container-unbuilt"
#: the docker instance root's module address for container-test
CONTAINER = "module.instance_container_test.docker_container.this"


@pytest.fixture
def fixture_run(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    yield run
    run.restore_cwd()


def _write_yaml(path: Path, data) -> None:
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _prepared(tmp_path, monkeypatch, mutate):
    root = copy_config(tmp_path)
    mutate(root)
    return FixtureRun(tmp_path, monkeypatch, config_root=root)


def _seed(root: Path, builds: list[dict], pins: dict | None = None) -> None:
    ms = root / "meta-state"
    ms.mkdir(exist_ok=True)
    _write_yaml(ms / "lineage.yaml", {"builds": builds})
    if pins is not None:
        _write_yaml(ms / "pins.yaml", {"instances": pins.get("instances", {}),
                                        "images": pins.get("images", {}), "upgrades": []})


def _build(build_id: str, series: str, caps=None, run="r0") -> dict:
    return {"build_id": build_id, "series": series, "runtime": DOCKER,
            "name": f"{series}-{run}", "parent": "vendor", "run": run,
            "capabilities": caps or {"identity_types": ["posix"], "storage_types": ["volume"]}}


def _image_pin(pins: dict, image: str, runtime: str = DOCKER) -> str | None:
    """Keyed (`<image>@<runtime>`) or legacy unkeyed image pin."""
    return pins["images"].get(f"{image}@{runtime}") or pins["images"].get(image)


def _label(text: str, key: str, value: str) -> bool:
    """A lineage label the docker source commits into the image (`LABEL key="value"`, HCL-escaped)."""
    return f'"LABEL {key}=\\"{value}\\""' in text


def _source(fixture_run, lifecycle: str, block: str, image: str) -> str:
    return (fixture_run.generated / lifecycle / DOCKER_IMAGE_BUILDER / "image-generation" / block
            / f"{DOCKER_IMAGE_BUILDER}-image-generation-source-{image}-{block}.pkr.hcl").read_text()


def _build_file(fixture_run, lifecycle: str, block: str) -> str:
    return (fixture_run.generated / lifecycle / DOCKER_IMAGE_BUILDER / "image-generation" / block
            / f"{DOCKER_IMAGE_BUILDER}-image-generation-{block}-build.pkr.hcl").read_text()


def _module(run, instance: str = DOCKER_INSTANCE) -> str:
    label = instance.replace("-", "_")
    return (run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation"
            / f"{DOCKER_INSTANCE_BUILDER}-instance-generation-instance-{label}.tf").read_text()


def _fake_manifest(fixture_run, lifecycle: str, block: str, builds: dict[str, str]) -> None:
    docker_manifest(fixture_run, lifecycle, builds, block=block)


def _unbuilt_container(root: Path) -> None:
    """A container of an image no bake made (it still uses the deferred lookup)."""
    declare_docker_image(root, UNBUILT)
    declare_container(root, UNBUILT_INSTANCE, image=UNBUILT)


# ------------------------------------------------------------- naming/tags

def test_every_build_is_uniquely_named_and_lineage_tagged(fixture_run):
    assert fixture_run.run(["base-image", "instance-image"], apply=False).ok
    base = _source(fixture_run, "base-image", "block-000", DOCKER_BASE)
    # the build's unique name is a tag carrying the run's timestamp, beside the series' floating tag
    assert f'"{DOCKER_BASE}-{DOCKER}-{FIXED_TIMESTAMP}"' in _build_file(fixture_run, "base-image", "block-000")
    assert "{{" not in base.replace("{{.Image}}", ""), "unique naming must resolve the run timestamp"
    assert _label(base, "csis_series", DOCKER_BASE)
    assert _label(base, "csis_parent", "vendor")
    assert _label(base, "csis_run", "2026_08_26t12_00_00")
    assert _label(base, "csis_identity_types", "posix")
    # the stamp is the bake's runtime's storage types
    assert _label(base, "csis_storage_types", "volume")
    assert re.search(r'LABEL csis_fingerprint=\\"[0-9a-f]{16}\\"', base)
    image = _source(fixture_run, "instance-image", "block-000", DOCKER_IMAGE)
    assert f'"{DOCKER_IMAGE}-{DOCKER_IMAGE_BUILDER}-{FIXED_TIMESTAMP}"' in _build_file(
        fixture_run, "instance-image", "block-000")
    assert _label(image, "csis_parent", f"series:{DOCKER_BASE}")   # base built this run: bound after the bake
    assert _label(image, "csis_storage_types", "volume")  # root stamp inherited (N24), on this runtime


# ------------------------------------------------------ lineage + first bind

def test_bake_records_lineage_and_first_binds_the_base_edge(fixture_run):
    assert fixture_run.run(["base-image", "instance-image"], apply=False).ok
    ctx = fixture_run.ctx
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    ib = ctx.image_builders[DOCKER_IMAGE_BUILDER]
    # base bake
    _fake_manifest(fixture_run, "base-image", "block-000", {DOCKER_BASE: BASE1})
    ctx.current_lifecycle = Lifecycle.BASE_IMAGE
    ib.post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    # instance-image bake (block-000 holds the images chained directly off the bases)
    _fake_manifest(fixture_run, "instance-image", "block-000", {DOCKER_IMAGE: IMG1})
    ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
    ib.post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    ctx.current_lifecycle = None
    lineage = yaml.safe_load((fixture_run.meta_state / "lineage.yaml").read_text())["builds"]
    by_id = {b["build_id"]: b for b in lineage}
    base = by_id[BASE1]
    assert base["series"] == DOCKER_BASE and base["parent"] == "vendor"
    assert base["capabilities"] == {"identity_types": ["posix"], "storage_types": ["volume"]}   # item 21: this runtime's
    assert base["name"] == f"{DOCKER_BASE}-{DOCKER}-{FIXED_TIMESTAMP}"
    image = by_id[IMG1]
    assert image["parent"] == BASE1            # resolved from this run's base manifest
    assert image["chain"] == [DOCKER_IMAGE]
    assert image["capabilities"] == base["capabilities"]  # N24
    mods = {m["name"]: m for m in image["mods"]}
    assert mods["container-ansible"]["operation"] == "ansible"
    assert re.fullmatch(r"[0-9a-f]{64}", mods["container-ansible"]["content_hash"])
    assert re.fullmatch(r"[0-9a-f]{64}", mods["container-shell"]["content_hash"])
    assert {m["run"] for m in image["mods"]} == {ctx.run_id}
    pins = yaml.safe_load((fixture_run.meta_state / "pins.yaml").read_text())
    assert pins["images"][f"{DOCKER_IMAGE}@{DOCKER}"] == BASE1
    assert pins["upgrades"][-1]["op"] == "bind"
    # builds are never deleted: recording again is a no-op, never a replacement
    ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
    ib.post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
    ctx.current_lifecycle = None
    assert len(yaml.safe_load((fixture_run.meta_state / "lineage.yaml").read_text())["builds"]) == len(lineage)
    # zero-drift-report: every recorded build is re-tagged with lineage's
    # RESOLVED parent and fingerprint -- generation-time tags on a
    # same-run-chained image carried `series:<name>` (the step-3 follow-up
    # finding's one standing `changed` drift line)
    retagged = {build: tags for build, tags in fixture_run.retags}
    assert retagged[IMG1]["csis_parent"] == BASE1
    assert retagged[IMG1]["csis_fingerprint"] == image["input_fingerprint"][:16]
    assert retagged[BASE1]["csis_parent"] == "vendor"


def _set_parent_policy(root, image: str, policy: str) -> None:
    """N17's pinned behaviour is proven on a copy that declares pinned."""
    p = root / "images" / "image5.yaml"
    d = yaml.safe_load(p.read_text())
    for img in d.get("images") or []:
        if img.get("name") == image:
            img["parent_policy"] = policy
    p.write_text(yaml.safe_dump(d, sort_keys=False))


def test_rebuild_bakes_from_the_pinned_base_never_most_recent(tmp_path, monkeypatch):
    def prepare(root):
        _seed(root, [_build(BASE1, DOCKER_BASE, run="r1"), _build(BASE2, DOCKER_BASE, run="r2")],
              {"images": {DOCKER_IMAGE: BASE1}})
        _set_parent_policy(root, DOCKER_IMAGE, "pinned")
        declare_docker_image(root, SIBLING)
    run = _prepared(tmp_path, monkeypatch, prepare)
    try:
        assert run.run(["instance-image"], apply=False).ok
        image = _source(run, "instance-image", "block-000", DOCKER_IMAGE)
        assert f'image = "{BASE1}"' in image
        assert BASE_FLOATING not in image                       # not the series' newest
        assert _label(image, "csis_parent", BASE1)
        # an unpinned sibling of the same base binds to the series HEAD (first bind)
        sibling = _source(run, "instance-image", "block-000", SIBLING)
        assert BASE_FLOATING in sibling or 'image = "sha256:' in sibling
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert _image_pin(pins, DOCKER_IMAGE) == BASE1
    finally:
        run.restore_cwd()


def test_first_bind_of_an_image_goes_to_the_series_head(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _seed(
        root, [_build(BASE1, DOCKER_BASE, run="r1"), _build(BASE2, DOCKER_BASE, run="r2")]))
    try:
        assert run.run(["instance-image"], apply=False).ok
        image = _source(run, "instance-image", "block-000", DOCKER_IMAGE)
        assert f'image = "{BASE2}"' in image
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert pins["images"][f"{DOCKER_IMAGE}@{DOCKER}"] == BASE2
        assert pins["upgrades"][0] == {"kind": "image", "name": f"{DOCKER_IMAGE}@{DOCKER}",
                                       "to": BASE2, "run": run.ctx.run_id, "op": "bind",
                                       "runtime": DOCKER}
    finally:
        run.restore_cwd()


# ---------------------------------------------------------- instance pins

def test_existing_instances_keep_their_build_when_the_series_moves(tmp_path, monkeypatch):
    def prepare(root):
        _seed(root, [_build(IMG1, DOCKER_IMAGE, run="r1"), _build(IMG2, DOCKER_IMAGE, run="r2")],
              {"instances": {DOCKER_INSTANCE: IMG1}})
        _unbuilt_container(root)
    run = _prepared(tmp_path, monkeypatch, prepare)
    try:
        assert run.run(["instance-image"], apply=False).ok
        inst = tree(run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation")
        module = inst[f"{DOCKER_INSTANCE_BUILDER}-instance-generation-instance-container_test.tf"]
        assert f'image = "{IMG1}"' in module        # pinned literal, not the head
        assert "image_tag" not in module
        assert "-replace=" not in (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        lp = yaml.safe_load((run.meta_state / "launch-params.yaml").read_text())
        assert lp["instances"][DOCKER_INSTANCE]["build"] == IMG1
        # the unbound instance (its image never built) still uses the deferred lookup
        assert "image_tag" in inst[f"{DOCKER_INSTANCE_BUILDER}-instance-generation-instance-container_unbuilt.tf"]
    finally:
        run.restore_cwd()


def test_upgrade_moves_exactly_one_edge_and_replaces_the_instance(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _seed(
        root, [_build(BASE1, DOCKER_BASE, run="r1"),
               _build(IMG1, DOCKER_IMAGE, run="r1"),
               _build(IMG2, DOCKER_IMAGE, run="r2")],
        {"instances": {DOCKER_INSTANCE: IMG1}, "images": {DOCKER_IMAGE: BASE1}}))
    try:
        from cs_image_system.engine.commands.upgrade import upgrade
        previous, target = upgrade(run.ctx, "instance", DOCKER_INSTANCE)      # default: series head
        assert (previous, target) == (IMG1, IMG2)
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert pins["instances"][DOCKER_INSTANCE] == IMG2
        assert _image_pin(pins, DOCKER_IMAGE) == BASE1   # never cascades
        assert pins["upgrades"][-1]["op"] == "upgrade"
        assert pins["pending_replacements"] == {DOCKER_INSTANCE: IMG2}
        with pytest.raises(ValueError, match="already pinned"):
            upgrade(run.ctx, "instance", DOCKER_INSTANCE, IMG2)
        with pytest.raises(ValueError, match="not recorded in lineage"):
            upgrade(run.ctx, "instance", DOCKER_INSTANCE, NOPE)
        with pytest.raises(ValueError, match="belongs to series"):
            upgrade(run.ctx, "instance", DOCKER_INSTANCE, BASE1)
        assert run.run(["instance-image"], apply=False).ok
        assert f'image = "{IMG2}"' in _module(run)
        script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        assert f"tofu plan -input=false -out=tfplan -replace={CONTAINER}" in script
        assert f"--allow-destroy {CONTAINER}" in script
    finally:
        run.restore_cwd()


def test_image_upgrade_never_touches_instance_pins(tmp_path, monkeypatch):
    run = _prepared(tmp_path, monkeypatch, lambda root: _seed(
        root, [_build(BASE1, DOCKER_BASE, run="r1"),
               _build(BASE2, DOCKER_BASE, run="r2"),
               _build(IMG1, DOCKER_IMAGE, run="r1")],
        {"instances": {DOCKER_INSTANCE: IMG1}, "images": {DOCKER_IMAGE: BASE1}}))
    try:
        from cs_image_system.engine.commands.upgrade import upgrade
        assert upgrade(run.ctx, "image", DOCKER_IMAGE, runtime=DOCKER) == (BASE1, BASE2)
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert pins["images"][f"{DOCKER_IMAGE}@{DOCKER}"] == BASE2
        assert pins["instances"][DOCKER_INSTANCE] == IMG1
        assert "pending_replacements" not in pins or not pins["pending_replacements"]
        assert run.run(["instance-image"], apply=False).ok
        image = _source(run, "instance-image", "block-000", DOCKER_IMAGE)
        assert f'image = "{BASE2}"' in image
        assert f'image = "{IMG1}"' in _module(run)   # zero planned changes for the instance
    finally:
        run.restore_cwd()


def test_launch_binds_unpinned_instances_to_the_launched_build(tmp_path, monkeypatch):
    def mutate(root: Path):
        p = root / "cfg" / "_config.yml"
        data = yaml.safe_load(p.read_text())
        data["config"]["apply_instances"] = True
        _write_yaml(p, data)
        _unbuilt_container(root)
    run = _prepared(tmp_path, monkeypatch, mutate)
    try:
        assert run.run(["instance-image"], apply=False).ok
        ctx = run.ctx
        from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
        from cs_image_system.contract.lifecycles import Lifecycle
        ib = ctx.image_builders[DOCKER_IMAGE_BUILDER]
        _fake_manifest(run, "instance-image", "block-000", {DOCKER_IMAGE: IMG7})
        ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
        ib.post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
        instance_builder = ctx.instance_builders[DOCKER_INSTANCE_BUILDER]
        instance_builder.pre_finalize_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
        tfvars = (run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation"
                  / "instances.auto.tfvars").read_text()
        assert f'container_test_image = "{IMG7}"' in tfvars
        instance_builder.post_finalize_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
        ctx.current_lifecycle = None
        pins = yaml.safe_load((run.meta_state / "pins.yaml").read_text())
        assert pins["instances"][DOCKER_INSTANCE] == IMG7
        assert UNBUILT_INSTANCE not in pins["instances"]   # its image was not built: still unbound
        script = (run.generated / "instance-image" / "run-instance-image.sh").read_text()
        assert "tofu apply -input=false tfplan" in script
    finally:
        run.restore_cwd()
