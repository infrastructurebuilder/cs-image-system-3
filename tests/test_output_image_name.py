# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0
"""A declared output image name.

``output_image_name`` is real at three levels, each overriding the one
above: the OS builder, its ``runtimes[]`` entry, and an image's
``runtimes[]`` entry. The declared value is the PREFIX of every build's
name; the run's timestamp is still appended. A tree that declares nothing
gets the default names (``<image>-<image builder>``, a base image
``<OS builder>-<runtime>``). ``validate`` refuses a prefix that carries the
run's timestamp (an ``execution.timestamp`` template, rendered at load),
two prefixes on one runtime of which one begins the other as the runtime
makes them (the ``<prefix>*`` lookups would cross), and a full name the
runtime cannot take (on docker, a tag longer than docker takes). The
frozen fixture declares its names without the timestamp, and the golden
carries them.

The core's rules are proven on the docker runtime (specification 007);
the cases marked AWS-only read the AWS entries' own declarations or the
AWS runtime's own name rules.

History: stage 105 (the names stage 22.3 had commented out).
"""
from __future__ import annotations

import logging
import re
from collections import Counter
from pathlib import Path

import yaml
from harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    FIXED_TIMESTAMP,
    copy_config,
    declare_docker_base,
    declare_docker_image,
    load_context,
    stub_environment,
)

REPO = Path(__file__).resolve().parents[1]
AWS = "aws-east2-runtime"
#: the names the fixture's OS builders and their AWS entries declare
DECLARED = ['"{{ this.name }}-{{ this.family }}-{{ this.family_version }}"',
            '"AWS-{{ this.display_name }}-{{ this.parent.family }}-{{ this.parent.family_version }}"',
            '"NOSCSB-{{ this.name }}-{{ this.family }}-{{ this.family_version }}"',
            '"NOSCSB-AWS-RHEL9-{{ this.name }}"',
            '"{{ this.name }}-{{ this.family }}-{{ this.family_version }}"',
            '"NOSCSB-AWS-RH10-{{ this.parent.name }}-{{ this.name }}"']
#: what a docker case declares on the docker base in its copy: the OS builder's prefix and its entry's
DOCKER_OSB_NAME = "NOSCSB-{{ this.name }}-{{ this.family }}-{{ this.family_version }}"
DOCKER_ENTRY_NAME = "NOSCSB-DOCKER-RH10-{{ this.parent.name }}-{{ this.name }}"
#: a second docker instance image, declared in a copy beside the fixture's
SECOND = "imgfile-container-b"


def _edit(path: Path, fn) -> None:
    data = yaml.safe_load(path.read_text())
    fn(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _image_entry(d, image: str, builder: str) -> dict:
    img = next(i for i in d["images"] if i["name"] == image)
    return next(r for r in img["runtimes"] if r.get("image_builder") == builder)


def _declare(root: Path, image: str, builder: str, prefix: str) -> None:
    """Declare ``output_image_name`` on one image's entry, in whichever
    file of the copy's ``images/`` holds the image."""
    for f in sorted((root / "images").glob("*.yaml")):
        if any(i.get("name") == image for i in (yaml.safe_load(f.read_text()) or {}).get("images", [])):
            _edit(f, lambda d: _image_entry(d, image, builder).update(output_image_name=prefix))
            return
    raise AssertionError(f"no image {image} in {root / 'images'}")


def _docker_base(d) -> dict:
    return next(o for o in d["os_builders"] if o["name"] == DOCKER_BASE)


def _docker_entry(d) -> dict:
    return next(e for e in _docker_base(d)["runtimes"] if e.get("image_builder") == DOCKER_IMAGE_BUILDER)


def _declare_docker_base_names(root: Path) -> None:
    """Declare on the docker base, in the copy, an OS-builder prefix and an
    entry prefix, as the fixture's AWS OS builders declare theirs."""
    def edit(d):
        _docker_base(d)["output_image_name"] = DOCKER_OSB_NAME
        _docker_entry(d)["output_image_name"] = DOCKER_ENTRY_NAME
    _edit(root / "cfg" / "os-builders.yml", edit)


def _names(ctx, runtime: str) -> dict[str, tuple[str, bool]]:
    from cs_image_system.base.image_names import output_names_by_runtime
    return {who: (prefix, declared) for who, prefix, declared in output_names_by_runtime(ctx)[runtime]}


def _findings(ctx) -> list[str]:
    from cs_image_system.engine.commands.validate import check_image_names
    return [str(e) for e in check_image_names(ctx)]


# ------------------------------------------------------------------ the field
def test_the_shadowing_property_is_gone_and_the_field_is_real_at_three_levels():
    from cs_image_system.base.models.base_image import BaseImageImageBuilderSubconfig
    from cs_image_system.base.models.image import ImageImageBuilderSubconfig
    from cs_image_system.base.models.os_builder_model import OsBuilderModel
    from cs_image_system.base.models.os_builder_runtime_config import OSBuilderBaseImageBuilderSubconfig
    from cs_image_system.contract.operating_system import OsBuilderModelProtocol
    assert not isinstance(getattr(OSBuilderBaseImageBuilderSubconfig, "output_image_name", None), property)
    for cls in (OsBuilderModel, OSBuilderBaseImageBuilderSubconfig, ImageImageBuilderSubconfig, BaseImageImageBuilderSubconfig):
        assert "output_image_name" in cls.__dataclass_fields__, cls.__name__
    # the field and its getter are the kit model's (no plugin reads
    # them; the core does), not the protocol's
    assert "output_image_name" not in OsBuilderModelProtocol.__annotations__
    assert callable(getattr(OsBuilderModel, "get_output_image_name", None))


def test_the_fixture_declares_its_names_without_a_timestamp():
    """AWS-only (specification 007): the names it reads are the fixture's
    AWS OS builders' and their AWS entries'; the fixture's docker base
    declares none."""
    text = (REPO / "tests" / "fixtures" / "config" / "cfg" / "os-builders.yml").read_text()
    declared = re.findall(r'^\s+output_image_name: (".*")$', text, re.M)
    assert not Counter(DECLARED) - Counter(declared), declared
    assert not any("execution" in d for d in declared)
    assert not re.search(r"^\s+# output_image_name", text, re.M), "stage 22.3's commented lines are gone"


def test_the_fixtures_prefixes_resolve_as_declared_and_have_no_finding(tmp_path: Path, monkeypatch, caplog):
    """AWS-only (specification 007): the prefixes it resolves are the
    fixture's AWS declarations; the case below proves the rule on docker."""
    stub_environment(monkeypatch)
    ctx = load_context(copy_config(tmp_path))
    aws = _names(ctx, AWS)
    assert aws["OS builder 'my-deb-12'"] == ("AWS-aws-my-deb-12BB-debian-12", True)     # the entry's, over the builder's
    assert aws["OS builder 'basic-rhel-9'"] == ("NOSCSB-AWS-RHEL9-aws-my-rhel9", True)
    assert aws["OS builder 'basic-rh-10'"] == ("NOSCSB-AWS-RH10-basic-rh-10-aws-my-rhel8", True)
    assert aws["image 'imgfile-basic-dask'"] == ("imgfile-basic-dask-pckr-ebs-ans", False)
    with caplog.at_level(logging.INFO, logger="cs_image_system.engine.commands.validate"):
        assert _findings(ctx) == []
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("image name:")]
    assert any("imgfile-basic-dask-pckr-ebs-ans-<timestamp>" in ln and AWS in ln and "declared" not in ln for ln in lines), lines
    assert any("NOSCSB-AWS-RH10-basic-rh-10-aws-my-rhel8-<timestamp>" in ln and "declared" in ln for ln in lines), lines


def test_declared_prefixes_resolve_as_declared_and_have_no_finding(tmp_path: Path, monkeypatch, caplog):
    root = copy_config(tmp_path)
    _declare_docker_base_names(root)
    stub_environment(monkeypatch)
    ctx = load_context(root)
    docker = _names(ctx, DOCKER)
    # the entry's, over the builder's
    assert docker[f"OS builder '{DOCKER_BASE}'"] == ("NOSCSB-DOCKER-RH10-rh10-container-docker-rh10", True)
    assert docker[f"image '{DOCKER_IMAGE}'"] == ("imgfile-container-pckr-docker", False)
    with caplog.at_level(logging.INFO, logger="cs_image_system.engine.commands.validate"):
        assert _findings(ctx) == []
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("image name:")]
    assert any("imgfile-container-pckr-docker-<timestamp>" in ln and DOCKER in ln and "declared" not in ln
               for ln in lines), lines
    assert any("NOSCSB-DOCKER-RH10-rh10-container-docker-rh10-<timestamp>" in ln and "declared" in ln
               for ln in lines), lines


def test_a_tree_that_declares_nothing_keeps_todays_names(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _declare_docker_base_names(root)
    declare_docker_base(root, "deb12-container", output_image_name="deb-{{ this.name }}")
    declare_docker_image(root, SECOND)

    def declare_nothing(d):
        for osb in d["os_builders"]:
            osb.pop("output_image_name", None)
            for entry in osb.get("runtimes") or []:
                entry.pop("output_image_name", None)
    _edit(root / "cfg" / "os-builders.yml", declare_nothing)
    stub_environment(monkeypatch)
    ctx = load_context(root)
    for runtime, who in ((DOCKER, f"OS builder '{DOCKER_BASE}'"), (DOCKER, "OS builder 'deb12-container'")):
        osb = who.split("'")[1]
        assert _names(ctx, runtime)[who] == (f"{osb}-{runtime}", False)
    assert _names(ctx, DOCKER)[f"image '{SECOND}'"] == (f"{SECOND}-{DOCKER_IMAGE_BUILDER}", False)
    assert _findings(ctx) == []


def test_the_os_builders_name_is_the_entrys_when_the_entry_names_none(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _declare_docker_base_names(root)
    _edit(root / "cfg" / "os-builders.yml", lambda d: _docker_entry(d).pop("output_image_name"))
    stub_environment(monkeypatch)
    ctx = load_context(root)
    assert _names(ctx, DOCKER)[f"OS builder '{DOCKER_BASE}'"] == ("NOSCSB-rh10-container-alma-linux-10", True)


def test_an_images_entry_names_its_builds_and_the_deferred_lookup(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _declare(root, DOCKER_IMAGE, DOCKER_IMAGE_BUILDER, "coops-dask-{{ this.name }}")
    stub_environment(monkeypatch)
    ctx = load_context(root)
    sub = ctx.images_map[DOCKER_IMAGE]._runtime_map[DOCKER]
    assert sub.get_image_output_name() == "coops-dask-pckr-docker"             # `this` is the entry
    # the object stage renders the run's timestamp into `_final_name` at load (the run's `execution`
    # scope is in every load's resolver map, as it is in a CLI process's); the packer builder's own
    # rendering of the name then finds nothing left to render
    assert sub.get_final_name() == f"coops-dask-pckr-docker-{FIXED_TIMESTAMP}"
    from cs_image_system.packer_plugin.packer_image_builder import PackerDockerImageBuilder
    assert PackerDockerImageBuilder._final_name(ctx, sub) == f"coops-dask-pckr-docker-{FIXED_TIMESTAMP}"
    rtb = ctx.runtime_builders[DOCKER]
    psi = rtb.create_provider_specific_image_deferred(image=ctx.images_map[DOCKER_IMAGE], subconfig=sub)
    assert psi.deferred_name_pattern == "coops-dask-pckr-docker"


# ------------------------------------------------------------------ the rules
def test_a_template_naming_the_timestamp_is_refused(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    # the run's timestamp is rendered at load wherever it is written: an OS builder's entry in
    # cfg/ by the string stage, an image's entry (the collections are not string-cycled) by the
    # object stage. Both are the same refusal, and each names the stamp it would carry twice.
    _declare(root, DOCKER_IMAGE, DOCKER_IMAGE_BUILDER, "dask-{{ execution.timestamp }}")
    _edit(root / "cfg" / "os-builders.yml",
          lambda d: _docker_entry(d).update(output_image_name="rhel10-{{ execution.timestamp }}"))
    stub_environment(monkeypatch)
    ctx = load_context(root)
    found = _findings(ctx)
    assert len(found) == 2, found
    img = next(f for f in found if f.startswith(f"image '{DOCKER_IMAGE}'"))
    assert DOCKER in img and f"dask-{FIXED_TIMESTAMP}" in img
    osb = next(f for f in found if f.startswith(f"OS builder '{DOCKER_BASE}'"))
    assert f"rhel10-{FIXED_TIMESTAMP}" in osb
    assert all("execution.timestamp" in f for f in found)       # the remedy is named


def test_a_template_nothing_renders_is_refused(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _declare(root, DOCKER_IMAGE, DOCKER_IMAGE_BUILDER, "dask-{{ nobody.home }}")
    stub_environment(monkeypatch)
    ctx = load_context(root)
    found = _findings(ctx)
    assert len(found) == 1 and "nobody.home" in found[0], found


def test_a_prefix_that_begins_anothers_on_one_runtime_is_refused(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    declare_docker_image(root, SECOND)
    _declare(root, SECOND, DOCKER_IMAGE_BUILDER, "imgfile-container-pckr-docker-two")
    stub_environment(monkeypatch)
    ctx = load_context(root)
    found = _findings(ctx)
    assert len(found) == 1, found
    assert found[0].startswith(f"image '{DOCKER_IMAGE}' and image '{SECOND}'")
    assert DOCKER in found[0] and "'imgfile-container-pckr-docker-two'" in found[0]


def test_a_name_the_runtime_cannot_take_is_refused_naming_the_rule(tmp_path: Path, monkeypatch):
    from cs_image_system.docker_runtime.docker_names import TAG_MAX
    root = copy_config(tmp_path)
    long = "dask" + "-head" * 30                      # past what a docker tag holds, once stamped
    _declare(root, DOCKER_IMAGE, DOCKER_IMAGE_BUILDER, long)
    stub_environment(monkeypatch)
    ctx = load_context(root)
    found = _findings(ctx)
    assert len(found) == 1, found
    docker = next(f for f in found if f"on runtime {DOCKER}" in f)
    assert f"'{long}-{FIXED_TIMESTAMP}'" in docker and str(TAG_MAX) in docker


def test_the_runtime_rules_themselves():
    """AWS-only (specification 007): the AWS runtime's own image name rules;
    the two RuntimeBuilderBase lines are the core's defaults."""
    from cs_image_system.base.basic.builder_base_runtime import RuntimeBuilderBase
    aws = __import__("cs_image_system.aws_runtime.aws_runtime_builders", fromlist=["AwsCloudBuilder"]).AwsCloudBuilder
    aws_rule = aws.image_name_problem
    short = aws_rule(None, "ab")
    assert short and "3 to 128" in short and "'ab'" in short
    assert "3 to 128" in (aws_rule(None, "a" * 129) or "")
    assert aws_rule(None, "Fine (name) [v1] a.b/c-d'e@f_g") is None
    assert aws.image_name_as_made(None, "NOSCSB.AWS.RH10") == "NOSCSB.AWS.RH10"              # AWS keeps case
    assert RuntimeBuilderBase.image_name_problem(None, "anything at all!") is None            # type: ignore[arg-type]
    assert RuntimeBuilderBase.image_name_as_made(None, "As Is") == "As Is"                   # type: ignore[arg-type]


# ------------------------------------------------------------------ the docs
def test_the_docs_say_how_a_build_is_named():
    conf = (REPO / "docs" / "CONFIGURATION.md").read_text()
    assert conf.count("| `output_image_name` |") == 3, "the field at its three levels"
    ops = (REPO / "docs" / "OPERATIONS.md").read_text()
    assert "How an image is named" in ops and "`<prefix>*`" in ops
    daily = " ".join((REPO / "docs" / "DAILY_DRIVER.md").read_text().split())
    assert "How an image is named" in daily          # the operations section, by its title
