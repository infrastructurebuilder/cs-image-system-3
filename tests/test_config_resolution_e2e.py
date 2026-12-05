# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""End-to-end characterization of the config-load pipeline over the frozen
fixture's cfg/ (``tests/fixtures/config``).

The loader has no base-only mode (it read no item kinds and no
command could request it); these tests load the whole tree.
"""
import os
import types
from pathlib import Path
from typing import Any, cast

import pytest
import yaml
from harness import FIXTURE_CONFIG, copy_config, declare_docker_image

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture
def cwd_guard():
    prev = os.getcwd()
    try:
        yield
    finally:
        os.chdir(prev)


#: the docker runtime's answer to the vendor-image query: a digest reference
VENDOR_DIGEST = "almalinux@sha256:" + "f" * 64


@pytest.fixture(autouse=True)
def no_cloud(monkeypatch):
    """Nothing here reaches a daemon or a cloud: these tests exercise the
    config pipeline, not a provider (a load asks no cloud anything)."""
    # The Okta workspace's finalization asserts its TF_VAR_* credentials exist
    # (okta_tf_workspace._require_tfvar); the harness (tests/harness.py) stubs them, and so
    # must these tests -- they had inherited them from the developer's shell,
    # which is why CI never passed.
    monkeypatch.setenv("OKTA_API_PRIVATE_KEY", "dummy")
    monkeypatch.setenv("TF_VAR_nos_coastal_modeling_cloud_sandbox_key", "dummy")
    monkeypatch.setenv("TF_VAR_nos_coastal_modeling_cloud_sandbox_secret", "dummy")
    monkeypatch.setenv("CSIS_CONFIG_IDENTITY", str(FIXTURE_CONFIG / ".age-identity"))   # the fixture's TEST identity
    # the fixture's docker runtime names a daemon that exists nowhere: its
    # pull is answered here as the clouds' queries are
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    monkeypatch.setattr(DockerContainerBuilder, "query_provider_image",
                        lambda self, osb: (VENDOR_DIGEST, "library", {}))


def _fresh_copy(tmp_path: Path) -> Path:
    """A copy of the fixture with the lineage and pins stripped: every image
    still needs a bake (the frozen fixture carries no meta-state at all; the
    strip is kept as the guard)."""
    root = copy_config(tmp_path)
    for f in ("lineage.yaml", "pins.yaml"):
        (root / "meta-state" / f).unlink(missing_ok=True)
    return root


def test_pipeline_loads_and_resolves_builders(monkeypatch, cwd_guard, tmp_path):
    monkeypatch.setenv("USER", "testuser")
    # the loader makes the run's registry, catalog and resolver: nothing of
    # an earlier test's load is in the process to clear first
    from cs_image_system.engine.config_loader import read_config_and_transform

    # over a COPY: loading creates the generation directories where it runs,
    # and the frozen fixture must never be written into
    cntx = types.SimpleNamespace(obj={})
    ctx = read_config_and_transform(cast(Any, cntx), copy_config(tmp_path), False)

    declared = yaml.safe_load((FIXTURE_CONFIG / "cfg" / "runtime-builders.yml").read_text())["runtime_builders"]
    assert set(ctx.runtime_builders) == {r["name"] for r in declared}
    assert "pckr-docker" in ctx.image_builders
    assert len(ctx.os_builders) >= 1


def test_every_resolution_of_the_load_settles_before_the_pass_limit(monkeypatch, cwd_guard, tmp_path):
    """Each ``resolve_all`` call of a load ends on a pass that changed
    nothing, before the pass limit: an image builder subconfig's
    ``machine_type`` that rendered to `default` stays rendered, and no
    later pass counts rendering its template back to `default` as a
    change. The subconfig is a docker image's whose entry names no machine
    type, declared in the copy (the fixture's container image names one)."""
    monkeypatch.setenv("USER", "testuser")
    from cs_image_system.base.models.image import ImageImageBuilderSubconfig
    from cs_image_system.contract.constants import DEFAULT
    from cs_image_system.engine.config_loader import read_config_and_transform
    from cs_image_system.engine.orchestrator import MAX_RESOLVE_PASSES, TemplateResolver

    root = copy_config(tmp_path)
    declare_docker_image(root, "imgfile-container-untyped")      # its entry: an image builder, no machine type
    ctx = read_config_and_transform(cast(Any, types.SimpleNamespace(obj={})), root, False)

    resolver = ctx.template_resolver
    assert isinstance(resolver, TemplateResolver)   # the passes it made are the engine's resolver's own
    subconfigs = [o for o in resolver.flattened_map.values()
                  if isinstance(o, ImageImageBuilderSubconfig) and o.image_builder == "pckr-docker"]
    assert any(o.machine_type == DEFAULT for o in subconfigs)
    assert resolver.passes_made and all(n < MAX_RESOLVE_PASSES for n in resolver.passes_made), resolver.passes_made


def test_string_stage_resolves_config_document(monkeypatch):
    """The string stage (``string_stage`` over the ONE parsed tree) resolves
    ENV/config over the real cfg; the files are parsed once, here, and
    never dumped or parsed again."""
    monkeypatch.setenv("USER", "testuser")
    import glob

    import yaml

    from cs_image_system.engine.template_utils import string_stage

    def _extend(old, new):
        for k, v in new.items():
            if isinstance(v, list) and isinstance(old.get(k), list):
                old[k].extend(v)
            else:
                old[k] = v
        return old

    merged = {}
    for f in sorted(glob.glob(str(FIXTURE_CONFIG / "cfg" / "*.yml"))):
        with open(f) as fh:
            d = yaml.safe_load(fh)
            if isinstance(d, dict):
                _extend(merged, d)

    out = string_stage(merged, addl={"execution": {"timestamp": "T"}})
    assert out["config"]["systemuser"] == "testuser"
    # the fixture's `_config.yml` carries an ENC[age:...] marker: the string
    # stage carries a ciphertext through as the text it is, never a plaintext
    keys = out["config"]["admin_public_keys"]
    assert keys and all(isinstance(k, str) and k.startswith("ENC[age:") for k in keys), keys
    # these assertions used to ride on the fixture's `output_image_name`,
    # which was commented out for a while (it is real now, without the
    # timestamp). Template scoping is a property of the
    # engine, not of any one configuration key, so the test owns its input
    # and cannot be broken again by a fixture edit.
    probe = string_stage({
        "os_builders": [{
            "name": "probe-os", "family": "debian", "family_version": "11",
            "scoped": "{{ this.name }}-{{ this.family }}-{{ this.family_version }}",
            "runtimes": [{
                "name": "rt-a",
                "scoped": "AWS-{{ this.name }}-{{ this.parent.family }}"
                          "-{{ this.parent.family_version }}-{{ execution.timestamp }}",
            }],
        }]
    }, addl={"execution": {"timestamp": "T"}})
    pob = probe["os_builders"][0]
    # nearest `this` = the os_builder
    assert pob["scoped"] == "probe-os-debian-11"
    # inside a runtime, nearest `this` = the runtime, `this.parent` = the os_builder
    assert pob["runtimes"][0]["scoped"] == "AWS-rt-a-debian-11-T"


def test_image_to_source_bakes_the_base_from_the_psi_resolution_registered(monkeypatch, cwd_guard, tmp_path):
    """image_to_source consumes ProviderSpecificImages directly.

    Runs the pipeline over the fixture's cfg/ with the vendor-image query
    stubbed (the docker runtime answers a digest), then converts an
    os-resolved base image to packer HCL on the docker image builder and
    asserts its source block bakes from the PSI's resolved image.
    """
    monkeypatch.setenv("USER", "testuser")
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.engine.config_loader import read_config_and_transform

    # the premise is a base image that still NEEDS a bake (an os-resolved base
    # attached to the image builder): a copy with no lineage and no pins
    ctx = read_config_and_transform(cast(Any, types.SimpleNamespace(obj={})), _fresh_copy(tmp_path), False)
    # every other runtime the fixture declares answers a placeholder: only
    # the docker emission is asserted here
    for rtb in ctx.runtime_builders.values():
        if not isinstance(rtb, DockerContainerBuilder):
            monkeypatch.setattr(type(rtb), "query_provider_image", lambda self, osb: ("vendor-image", "vendor", {}))

    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.engine.commands.resolve import predefined_resolve
    assert predefined_resolve(ctx, ExecutionLifecyclePhase.RESOLUTION, True)

    # Resolution registered a resolved PSI per os-builder x runtime.
    psis = ctx.provider_specific_images
    assert psis, "resolution should have registered provider-specific images"
    assert any(p.identifier == VENDOR_DIGEST and p.is_resolved() for p in psis.values())

    ib = ctx.image_builders["pckr-docker"]
    runtime = ib.model.get_runtime_provider()
    base_images = [i for i in ib.get_images(os_builder=True)
                   if i.get_image_runtime_subconfig_for_runtime(runtime)]
    assert base_images, "os-resolved base images should be attached to the image builder"
    bi = base_images[0]
    psi = ctx.get_provider_specific_image(bi.get_name(), runtime)
    assert psi is not None and psi.is_resolved() and psi.identifier == VENDOR_DIGEST

    hcl = "\n".join(cast(Any, ib).image_to_source("docker", runtime, bi))
    assert f'source "docker" "{bi.name}"' in hcl
    assert f'image = "{VENDOR_DIGEST}"' in " ".join(hcl.split())


def test_execution_run_defers_base_images_and_a_chained_image_bakes_from_the_series_tag(
        monkeypatch, cwd_guard, tmp_path):
    """Execution runs never build base images.

    The execution run consumes the base run's RESULTS: resolution here makes
    no vendor-image query, hands no base image to an image builder, and
    registers a DEFERRED PSI per base image whose name pattern locates the
    base run's built artifact -- which a chained docker image consumes as the
    series' floating tag, the daemon's own "newest of the series".
    """
    monkeypatch.setenv("USER", "testuser")
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder

    def _no_query(self, osb):
        raise AssertionError(
            "execution runs must not query the provider for base images")
    monkeypatch.setattr(DockerContainerBuilder, "query_provider_image", _no_query)

    # the premise is a FRESH system (no pins): a chained image with a pinned
    # parent would bake from the pin instead of the deferred lookup
    from cs_image_system.engine.config_loader import read_config_and_transform
    ctx = read_config_and_transform(cast(Any, types.SimpleNamespace(obj={})), _fresh_copy(tmp_path), False)
    for rtb in ctx.runtime_builders.values():                 # whichever runtimes the fixture declares
        monkeypatch.setattr(type(rtb), "query_provider_image", _no_query)

    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.engine.commands.resolve import predefined_resolve
    assert predefined_resolve(ctx, ExecutionLifecyclePhase.RESOLUTION, False)

    from cs_image_system.contract.image import PSISourceKind
    base_psis = [p for p in ctx.provider_specific_images.values()
                 if p.source_kind == PSISourceKind.OS_BUILDER]
    assert base_psis, "each os builder x runtime should register a base-image PSI"
    assert all(not p.is_resolved() and p.deferred_name_pattern for p in base_psis)
    # User-image deferred PSIs are still created alongside.
    assert any(p.source_kind == PSISourceKind.IMAGE and not p.is_resolved()
               for p in ctx.provider_specific_images.values())

    for name, ib in ctx.image_builders.items():
        assert ib.get_images(os_builder=True) == [], (
            f"execution run handed base images to image builder {name}")

    # A chained image (source_image = a base image) bakes from the base run's
    # artifact by the series' floating tag, not from a vendor image.
    ib = ctx.image_builders["pckr-docker"]
    runtime = ib.model.get_runtime_provider()
    chained = [i for i in ib.get_images(os_builder=False)
               if i.source_image and i.source_image in ctx.os_builders
               and i.get_image_runtime_subconfig_for_runtime(runtime)]
    assert chained, "fixture should include an image chained from a base image"
    img = chained[0]
    hcl = "\n".join(cast(Any, ib).image_to_source("docker", runtime, img))
    base_psi = cast(Any, ctx.get_provider_specific_image(cast(str, img.source_image), runtime))
    assert base_psi is not None and base_psi.deferred_name_pattern is not None
    tag = base_psi.floating_tag()
    assert tag and f'image = "{tag}"' in " ".join(hcl.split())
    assert VENDOR_DIGEST not in hcl and "@sha256:" not in hcl


# aws-only (T040 carries it): AWS's packer words (data "amazon-ami", source
# "amazon-ebs", the image-id filter). The core rule is proven on docker above.
def test_image_to_source_emits_psi_backed_data_block(monkeypatch, cwd_guard, tmp_path):
    """image_to_source consumes ProviderSpecificImages directly.

    Runs the pipeline over the fixture's cfg/ with the cloud image query
    stubbed, then converts an os-resolved BaseImage to packer HCL and asserts
    the data "amazon-ami" block carries the PSI's resolved image-id filter.
    """
    monkeypatch.setenv("USER", "testuser")

    # Stub the cloud queries: no EC2 calls during resolution.
    from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder
    monkeypatch.setattr(AwsCloudBuilder, "query_provider_image",
                        lambda self, osb: ("ami-0feedfacecafebeef", "amazon", {}))

    # This test's premise is a base image that still NEEDS a bake (an
    # os-resolved base attached to the image builder). Since convergent bakes
    # a current series head is skipped, and the live meta-state
    # records real AWS heads for every base (the last one, basic-rh-10@aws)
    # -- work on a copy with the lineage/pins stripped,
    # like the execution-run test below. (The frozen fixture carries no
    # meta-state at all; the strip is kept as the guard.)
    import shutil
    import types
    root = tmp_path / "config"
    shutil.copytree(FIXTURE_CONFIG, root,
                    ignore=shutil.ignore_patterns("generated", ".terraform"))
    for f in ("lineage.yaml", "pins.yaml"):
        (root / "meta-state" / f).unlink(missing_ok=True)
    from cs_image_system.engine.config_loader import read_config_and_transform
    ctx = read_config_and_transform(cast(Any, types.SimpleNamespace(obj={})),
                                    root, False)
    # every other runtime the fixture declares answers a placeholder: only
    # the AWS emission is asserted here
    for rtb in ctx.runtime_builders.values():
        if not isinstance(rtb, AwsCloudBuilder):
            monkeypatch.setattr(type(rtb), "query_provider_image", lambda self, osb: ("vendor-image", "vendor", {}))

    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.engine.commands.resolve import predefined_resolve
    assert predefined_resolve(ctx, ExecutionLifecyclePhase.RESOLUTION, True)

    # Resolution registered a resolved PSI per os-builder x runtime.
    psis = ctx.provider_specific_images
    assert psis, "resolution should have registered provider-specific images"
    assert any(p.identifier == "ami-0feedfacecafebeef" and p.is_resolved()
               for p in psis.values())

    ib = ctx.image_builders["pckr-ebs-ans"]
    runtime = ib.model.get_runtime_provider()
    base_images = [i for i in ib.get_images(os_builder=True)
                   if i.get_image_runtime_subconfig_for_runtime(runtime)]
    assert base_images, "os-resolved base images should be attached to the image builder"
    bi = base_images[0]

    lines = cast(Any, ib).image_to_source("amazon-ebs", runtime, bi)
    hcl = "\n".join(lines)
    assert f'data "amazon-ami" "{bi.name}_{runtime}"' in hcl
    assert '"image-id" = "ami-0feedfacecafebeef"' in hcl.replace("  ", " ") or \
           "ami-0feedfacecafebeef" in hcl
    assert f'source "amazon-ebs" "{bi.name}"' in hcl
    assert f"data.amazon-ami.{bi.name}_{runtime}.id" in hcl


# aws-only (T040 carries it): AWS's deferred lookup words (owners "self",
# most_recent). The core rule is proven on docker above.
def test_execution_run_defers_base_images_no_query_no_build(monkeypatch, cwd_guard, tmp_path):
    """Execution runs never build base images.

    Two-run spec: the base run (--base-only) builds base images; the execution
    run consumes its RESULTS. So resolution here must make no vendor-image
    cloud query, must not hand base images to the image builder (packer never
    builds them), and must register a DEFERRED PSI per base image whose name
    pattern locates the base run's built artifact -- which chained images then
    consume as an owners=self / most_recent data lookup.
    """
    monkeypatch.setenv("USER", "testuser")

    from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder

    def _no_query(self, osb):
        raise AssertionError(
            "execution runs must not query the provider for base images")
    monkeypatch.setattr(AwsCloudBuilder, "query_provider_image", _no_query)
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    monkeypatch.setattr(DockerContainerBuilder, "query_provider_image", _no_query)

    # This test's premise is a FRESH system (no pins): since the first live
    # bake, the live tree's committed meta-state recorded real
    # builds, and a chained image would correctly pin to the series head
    # (N17) instead of emitting the deferred name-pattern lookup. Work on a
    # copy with the lineage/pins stripped (the frozen fixture carries none;
    # the strip is kept as the guard).
    import shutil
    root = tmp_path / "config"
    shutil.copytree(FIXTURE_CONFIG, root,
                    ignore=shutil.ignore_patterns("generated", ".terraform"))
    for f in ("lineage.yaml", "pins.yaml"):
        (root / "meta-state" / f).unlink(missing_ok=True)

    from cs_image_system.engine.config_loader import read_config_and_transform
    ctx = read_config_and_transform(cast(Any, types.SimpleNamespace(obj={})),
                                    root, False)
    for rtb in ctx.runtime_builders.values():                 # whichever runtimes the fixture declares
        monkeypatch.setattr(type(rtb), "query_provider_image", _no_query)

    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.engine.commands.resolve import predefined_resolve
    assert predefined_resolve(ctx, ExecutionLifecyclePhase.RESOLUTION, False)

    from cs_image_system.contract.image import PSISourceKind
    base_psis = [p for p in ctx.provider_specific_images.values()
                 if p.source_kind == PSISourceKind.OS_BUILDER]
    assert base_psis, "each os builder x runtime should register a base-image PSI"
    assert all(not p.is_resolved() and p.deferred_name_pattern for p in base_psis)
    # User-image deferred PSIs are still created alongside.
    assert any(p.source_kind == PSISourceKind.IMAGE and not p.is_resolved()
               for p in ctx.provider_specific_images.values())

    for name, ib in ctx.image_builders.items():
        assert ib.get_images(os_builder=True) == [], (
            f"execution run handed base images to image builder {name}")

    # A chained image (source_image = a base image) emits the deferred lookup
    # against the base run's artifact, not a vendor image-id.
    ib = ctx.image_builders["pckr-ebs-ans"]
    runtime = ib.model.get_runtime_provider()
    chained = [i for i in ib.get_images(os_builder=False)
               if i.source_image and i.source_image in ctx.os_builders
               and i.get_image_runtime_subconfig_for_runtime(runtime)]
    assert chained, "fixture should include an image chained from a base image"
    img = chained[0]
    hcl = "\n".join(cast(Any, ib).image_to_source("amazon-ebs", runtime, img))
    base_psi = ctx.get_provider_specific_image(cast(str, img.source_image), runtime)
    assert base_psi is not None and base_psi.deferred_name_pattern is not None
    assert base_psi.deferred_name_pattern in hcl
    assert '"self"' in hcl and "most_recent" in hcl
    assert "image-id" not in hcl
