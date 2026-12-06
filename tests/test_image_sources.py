# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The image-source catalog and the system's query vocabulary.

The vocabulary (``contract.image.ImageQuery``) is the system's; each runtime
translates it. The catalog has two layers (the release's, the tree's) and
answers a block per family, version and runtime type; an OS builder's own
query and its runtime entry's land on the block key by key. A family may say
what it IS, and everything that branches on a family reads that. ``validate``
refuses an unknown key, an entry with no source, and a key the runtime cannot
translate, naming the entry each time, and prints every resolved query in
both vocabularies. The fingerprint hashes the effective query.

The release's layer is the union of what the INSTALLED runtime plugins ship
as package data (``image_source_entries()`` on each runtime builder class),
merged by family; the core names no runtime, and the stand-in block the
modification tests read is keyed by the one runtime that offers a local
test target (``local_test_target()``).

The core's rules are proven on the docker runtime and, where a rule needs
a runtime type that is not the stand-in beside it, on the test kit's
cloud double declared beside docker (specification 007); the cases marked
AWS-only read the AWS family's own catalog part or its own words.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path

import pytest
import yaml
from harness import (
    CLOUD_BASE,
    DOCKER_BASE,
    DOCKER_DIGEST,
    DOCKER_IMAGE,
    FIXTURE_CONFIG,
    copy_config,
    declare_cloud_double,
    declare_docker_base,
    equip_docker_2,
    load_context,
    stub_cloud_double,
    stub_environment,
)

from cs_image_system.contract.image import QUERY_KEYS, ImageQuery
from cs_image_system.system.testing import cloud_double

AWS_RUNTIME = "aws-east2-runtime"
ALMA_AWS_ACCOUNT = "764336703387"
#: the docker base's entry on the fixture's docker image builder
DOCKER_ENTRY = "docker-rh10"


def _words(line: str) -> set[str]:
    """The words a log line carries (names, keys, references), split on
    blanks, quotes, brackets and commas, trailing ``:;.`` dropped: what
    a test asserts a line names, never the prose around them."""
    return {w.rstrip(":;.") for w in re.split(r"[\s'\"`(),\[\]{}]+", line)} - {""}


def _block(cat, family: str, version: str, runtime_type: str) -> ImageQuery:
    block = cat.block(family, version, runtime_type)
    assert block is not None, (family, version, runtime_type)
    return block


def _entry(ctx, osb_name: str, image_builder: str):
    osb = ctx.os_builders[osb_name]
    return next(e for e in osb.get_configs_for_image_builders().values() if e.get_image_builder() == image_builder)


def _edit_os_builders(root: Path, change) -> None:
    p = root / "cfg" / "os-builders.yml"
    doc = yaml.safe_load(p.read_text())
    change(doc["os_builders"])
    p.write_text(yaml.safe_dump(doc, sort_keys=False))


def _edit_image_sources(root: Path, change) -> None:
    p = root / "cfg" / "image-sources.yml"
    doc = yaml.safe_load(p.read_text())
    change(doc["image_sources"])
    p.write_text(yaml.safe_dump(doc, sort_keys=False))


def _tree_entry(entries: list, family: str) -> dict:
    return next(e for e in entries if e["family"] == family)


@pytest.fixture
def ctx(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    c = load_context(copy_config(tmp_path))
    yield c


@pytest.fixture
def ctx_beside_the_double(tmp_path, monkeypatch):
    """A copy with the test kit's cloud double declared beside docker: an OS
    builder (``CLOUD_BASE``) on a runtime type that is not the stand-in, and
    the fixture's custom family given a block of that type in the tree's
    layer (the frozen fixture gives it the AWS family's alone)."""
    root = copy_config(tmp_path)
    declare_cloud_double(root)
    _edit_image_sources(root, lambda entries: _tree_entry(entries, "rhel-from-fixture")["sources"].update(
        {cloud_double.CLOUD: {"publisher": ["self"], "name": "fixture-rhel10-golden-*"}}))
    stub_cloud_double(monkeypatch)
    stub_environment(monkeypatch)
    yield load_context(root)


# ------------------------------------------------------------- the vocabulary
def test_the_vocabulary_reads_the_old_spellings_and_refuses_the_unknown():
    q = ImageQuery.from_mapping({"owners": ["self", "amazon"],
                                 "filters": {"name": "RHEL-9*", "root_device_type": "ebs", "virtualization_type": "hvm",
                                             "state": "available", "tag:Env": "prod"}})
    assert q.to_mapping() == {"name": "RHEL-9*", "publisher": ["self", "amazon"], "state": "available",
                              "virtualization": "hvm", "root_device": "ebs", "tags": {"Env": "prod"}}
    assert q.keys() == {"name", "publisher", "state", "virtualization", "root_device", "tags"}
    with pytest.raises(ValueError, match="totally_custom"):
        ImageQuery.from_mapping({"filters": {"totally_custom": "x"}}, where="entry a")
    assert list(ImageQuery.from_mapping({"newest": "false"}).to_mapping()) == ["newest"]


def test_an_override_lands_on_a_query_key_by_key():
    base = ImageQuery.from_mapping({"publisher": ["x"], "name": "a-{version}*", "root_device": "ebs",
                                    "tags": {"a": "1"}, "native": {"p": "q"}})
    over = ImageQuery.from_mapping({"name": "b*", "tags": {"b": "2"}, "publisher": ["self"]})
    merged = base.substituted(version="10").merged(over)
    assert merged.to_mapping() == {"name": "b*", "publisher": ["self"], "root_device": "ebs",
                                   "tags": {"a": "1", "b": "2"}, "native": {"p": "q"}}
    assert base.substituted(version="10").name == "a-10*"      # the one placeholder
    # name and family are two ways to say which image: an override saying one clears the other
    # (found live: the reference's GCE entry names the image, the catalog's rhel block names the
    # family, and the two ANDed found nothing in almalinux-cloud)
    catalog = ImageQuery.from_mapping({"publisher": ["rhel-cloud"], "family": "rhel-10"})
    assert catalog.merged(ImageQuery.from_mapping({"name": "almalinux-10-v*", "owners": ["almalinux-cloud"]})).to_mapping() == {
        "name": "almalinux-10-v*", "publisher": ["almalinux-cloud"]}
    assert ImageQuery(name="x*").merged(ImageQuery(family="f")).to_mapping() == {"family": "f"}
    assert ImageQuery(name="x*").merged(ImageQuery(name="y*", family="f")).to_mapping() == {"name": "y*", "family": "f"}
    assert base.merged(None).to_mapping() == base.to_mapping()


# ----------------------------------------------------------------- the catalog
def test_the_release_catalog_knows_the_families_the_plugins_serve():
    from cs_image_system.base.image_sources import packaged_default_entries
    from cs_image_system.engine.loader import installed_registry
    entries = packaged_default_entries(installed_registry().runtime_builder_classes())
    families = {e.family for e in entries}
    assert {"rhel", "alma-linux", "rocky-linux", "debian", "ubuntu", "fedora"} <= families
    assert all(e.block("docker") is not None for e in entries if e.family in ("rhel", "alma-linux", "debian"))
    assert next(e for e in entries if e.family == "alma-linux").is_ == "rhel"


#: every (family, versions, runtime type, query) the release catalog carried
#: for this repository's runtimes (aws, docker) when it was one file in the
#: base package: the split by runtime must lose none of them and invent none
CATALOG_BEFORE_THE_SPLIT: list[tuple[str, tuple[str, ...], str, dict]] = [
    ('rhel', (), 'aws', {'publisher': ['309956199498'], 'name': 'RHEL-{version}*x86_64*', 'root_device': 'ebs', 'virtualization': 'hvm'}),
    ('rhel', (), 'docker', {'publisher': ['library'], 'name': 'rockylinux', 'version': '{version}'}),
    ('rhel', ('10',), 'docker', {'publisher': ['library'], 'name': 'almalinux', 'version': '{version}'}),
    ('alma-linux', (), 'aws', {'publisher': ['764336703387'], 'name': 'AlmaLinux OS {version}*x86_64*', 'root_device': 'ebs', 'virtualization': 'hvm'}),
    ('alma-linux', (), 'docker', {'publisher': ['library'], 'name': 'almalinux', 'version': '{version}'}),
    ('rocky-linux', (), 'aws', {'publisher': ['792107900819'], 'name': 'Rocky-{version}-EC2-Base*x86_64*', 'root_device': 'ebs', 'virtualization': 'hvm'}),
    ('rocky-linux', (), 'docker', {'publisher': ['library'], 'name': 'rockylinux', 'version': '{version}'}),
    ('centos-stream', (), 'docker', {'publisher': ['quay.io/centos'], 'name': 'centos', 'version': 'stream{version}'}),
    ('fedora', (), 'aws', {'publisher': ['125523088429'], 'name': 'Fedora-Cloud-Base*{version}*x86_64*', 'root_device': 'ebs', 'virtualization': 'hvm'}),
    ('fedora', (), 'docker', {'publisher': ['library'], 'name': 'fedora', 'version': '{version}'}),
    ('debian', (), 'aws', {'publisher': ['136693071363'], 'name': 'debian-{version}-amd64-*', 'root_device': 'ebs'}),
    ('debian', (), 'docker', {'publisher': ['library'], 'name': 'debian', 'version': '{version}'}),
    ('ubuntu', (), 'aws', {'publisher': ['099720109477'], 'name': 'ubuntu/images/hvm-ssd*/ubuntu-*-{version}*-amd64-server-*', 'root_device': 'ebs'}),
    ('ubuntu', (), 'docker', {'publisher': ['library'], 'name': 'ubuntu', 'version': '{version}'}),
]
#: what each family said it IS before the split
IS_BEFORE_THE_SPLIT = {"alma-linux": "rhel", "rocky-linux": "rhel", "centos-stream": "rhel"}


def test_the_split_catalog_merges_back_to_exactly_what_the_one_file_held():
    """The docker runtime's part, alone, is exactly the docker rows the one
    file held: none lost, none invented, none counted twice."""
    from cs_image_system.base.image_sources import packaged_default_entries
    from cs_image_system.engine.loader import installed_registry
    ours = {word: cls for word, cls in installed_registry().runtime_builder_classes().items() if word == "docker"}
    rows = [row for row in CATALOG_BEFORE_THE_SPLIT if row[2] == "docker"]
    entries = packaged_default_entries(ours)
    merged = {(e.family, tuple(e.versions), rt) for e in entries for rt in e.sources}
    assert len(rows) == 8
    assert merged == {(f, v, rt) for f, v, rt, _ in rows}
    assert sum(len(e.sources) for e in entries) == 8                        # no block counted twice
    for f, v, rt, q in rows:
        entry = next(e for e in entries if e.family == f and tuple(e.versions) == v)
        assert entry.sources[rt] == q, (f, v, rt)
        assert entry.is_ == IS_BEFORE_THE_SPLIT.get(f), f
        assert entry.description, (f, v)                     # every family keeps a description


def test_the_split_catalog_with_the_aws_part_merges_back_to_exactly_what_the_one_file_held():
    """AWS-only (specification 007): the AWS runtime's part merged with
    docker's, against the one file's every row."""
    from cs_image_system.base.image_sources import packaged_default_entries
    from cs_image_system.engine.loader import installed_registry
    ours = {word: cls for word, cls in installed_registry().runtime_builder_classes().items() if word in ("aws", "docker")}
    entries = packaged_default_entries(ours)
    merged = {(e.family, tuple(e.versions), rt) for e in entries for rt in e.sources}
    assert len(CATALOG_BEFORE_THE_SPLIT) == 14
    assert merged == {(f, v, rt) for f, v, rt, _ in CATALOG_BEFORE_THE_SPLIT}
    assert sum(len(e.sources) for e in entries) == 14                       # no block counted twice
    for f, v, rt, q in CATALOG_BEFORE_THE_SPLIT:
        entry = next(e for e in entries if e.family == f and tuple(e.versions) == v)
        assert entry.sources[rt] == q, (f, v, rt)
        assert entry.is_ == IS_BEFORE_THE_SPLIT.get(f), f
        assert entry.description, (f, v)                     # every family keeps a description


@pytest.mark.parametrize("package, runtime_type", [
    ("cs_image_system.aws_runtime.aws_runtime_builders", "aws"),
    ("cs_image_system.docker_runtime.docker_runtime_builders", "docker"),
])
def test_each_runtime_ships_only_its_own_blocks(package: str, runtime_type: str):
    import importlib

    from cs_image_system.base.image_sources import structure_entries
    module = importlib.import_module(package)
    cls = next(c for c in vars(module).values()
               if isinstance(c, type) and getattr(c, "csis_name", None) and c.__module__ == package
               and "Builder" in c.__name__ and not c.__name__.endswith(("Checker", "Model"))
               and c.csis_name() == runtime_type)
    raw = cls.image_source_entries()
    assert raw, f"{runtime_type} ships no catalog entries"
    entries = structure_entries(list(raw), where=runtime_type)
    assert all(e.runtime_types() == [runtime_type] for e in entries), [(e.family, e.runtime_types()) for e in entries]
    assert {f for f, _, rt, _ in CATALOG_BEFORE_THE_SPLIT if rt == runtime_type} == {e.family for e in entries}


def test_the_stand_in_runtime_is_the_one_that_offers_a_local_target():
    from cs_image_system.base.image_sources import ImageSourceCatalog, stand_in_runtime_type
    from cs_image_system.engine.loader import installed_registry
    installed = installed_registry()
    assert stand_in_runtime_type(installed.runtime_builder_classes()) == "docker"
    # a registry holding no runtime that offers one: no stand-in at all
    cloud = cloud_double.CloudDouble                       # a runtime with no local target
    assert stand_in_runtime_type({cloud_double.CLOUD: cloud}) is None
    assert stand_in_runtime_type({}) is None
    # a merged catalog from one runtime alone carries only its blocks
    from cs_image_system.base.image_sources import packaged_default_entries
    only_cloud = packaged_default_entries({cloud_double.CLOUD: cloud})
    assert {rt for e in only_cloud for rt in e.runtime_types()} == {cloud_double.CLOUD}
    assert ImageSourceCatalog(installed).stand_in_block("debian", "12") is not None


def test_a_conflict_between_two_runtimes_parts_is_said_and_a_disputed_block_is_neithers(caplog):
    """What a family IS keeps the first part's word, with a warning. A
    runtime type's block that two parts give differently is a collision:
    neither is used, whichever part was read first, and both are named."""
    from cs_image_system.base.image_sources import ImageSource, merge_entries, structure_entries
    a = structure_entries([{"family": "x", "is": "rhel", "description": "one",
                            "sources": {"alpha": {"name": "a-{version}"}}}], where="alpha")
    b = structure_entries([{"family": "x", "is": "debian", "description": "one",
                            "sources": {"beta": {"name": "b-{version}"}, "alpha": {"name": "other"}}}], where="beta")
    with caplog.at_level(logging.WARNING, logger="cs_image_system.base.image_sources"):
        merged = merge_entries([("alpha", a), ("beta", b)])
    assert len(merged) == 1 and isinstance(merged[0], ImageSource)
    assert merged[0].is_ == "rhel" and merged[0].runtime_types() == ["beta"]
    messages = [r.getMessage() for r in caplog.records]
    assert any("says is='debian'" in m and "keeping the first" in m for m in messages), messages
    errors = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert len(errors) == 1 and "alpha" in errors[0] and "beta" in errors[0] and "image-source block 'alpha'" in errors[0]
    # the other order: the same catalog
    assert merge_entries([("beta", b), ("alpha", a)])[0].runtime_types() == ["beta"]


def test_the_tree_layer_lands_on_the_releases_and_a_version_on_the_generic(tmp_path, monkeypatch):
    from cs_image_system.base.image_sources import container_reference
    root = copy_config(tmp_path)
    # the tree narrows the release's debian block for docker, as the fixture's layer does for AWS
    _edit_image_sources(root, lambda entries: _tree_entry(entries, "debian")["sources"].update(
        {"docker": {"publisher": ["mirror.example"], "name": "debian", "version": "{version}-slim"}}))
    stub_environment(monkeypatch)
    cat = load_context(root).image_sources   # the run's: the tree's layer over the release's
    debian = cat.block("debian", "12", "docker")
    assert debian is not None and debian.publisher == ("mirror.example",)                 # the tree's layer
    assert debian.name == "debian" and container_reference(debian) == "mirror.example/debian:12-slim"
    assert container_reference(_block(cat, "rhel", "9", "docker")) == "rockylinux:9"      # the generic answers
    assert container_reference(_block(cat, "rhel", "10", "docker")) == "almalinux:10"     # the version entry lands


def test_the_tree_layer_lands_on_the_aws_part_and_a_version_on_the_generic(ctx):
    """AWS-only (specification 007): the fixture's layer over the AWS
    runtime's part, and the AWS part's generic rhel block."""
    from cs_image_system.base.image_sources import container_reference
    cat = ctx.image_sources   # the run's: the tree's layer over the release's
    debian = cat.block("debian", "12", "aws")
    assert debian is not None and debian.publisher == ("self", "amazon", "136693071363")   # the fixture's layer
    assert debian.name == "debian-12-amd64-*" and debian.root_device == "ebs"
    assert container_reference(_block(cat, "rhel", "9", "docker")) == "rockylinux:9"
    assert container_reference(_block(cat, "rhel", "10", "docker")) == "almalinux:10"      # the version entry lands
    assert _block(cat, "rhel", "10", "aws").name == "RHEL-10*x86_64*"                      # the generic still answers


def test_a_family_is_what_the_catalog_says_it_is(ctx_beside_the_double):
    from cs_image_system.base.image_sources import container_reference
    from cs_image_system.engine.mod_tests import test_image_for
    ctx = ctx_beside_the_double
    model = ctx.os_builders[DOCKER_BASE].model
    assert model.get_vendor_family() == "alma-linux" and model.get_family() == "rhel"
    assert type(model).families() == ("rhel", "alma-linux", "rocky-linux", "centos", "centos-stream")
    assert test_image_for(ctx, ctx.images_map[DOCKER_IMAGE]) == "almalinux:10"
    cat = ctx.image_sources
    # the fixture's custom family: treated as rhel, queried its own way on a runtime that is not the
    # stand-in, tested as what it is
    assert cat.effective_family("rhel-from-fixture", "10") == "rhel"
    assert _block(cat, "rhel-from-fixture", "10", cloud_double.CLOUD).name == "fixture-rhel10-golden-*"
    assert cat.block("rhel-from-fixture", "10", "docker") is None
    stand_in = cat.stand_in_block("rhel-from-fixture", "10")
    assert stand_in is not None and container_reference(stand_in) == "almalinux:10"
    assert cat.effective_family("nobody-knows", "1") == "nobody-knows"


def test_container_references():
    from cs_image_system.base.image_sources import container_reference
    assert container_reference(ImageQuery(publisher=("library",), name="debian", version="12")) == "debian:12"
    assert container_reference(ImageQuery(publisher=("quay.io/centos",), name="centos", version="stream9")) == "quay.io/centos/centos:stream9"
    assert container_reference(ImageQuery(native={"image": "registry.example/ubi10"})) == "registry.example/ubi10"
    assert container_reference(ImageQuery()) is None


# ------------------------------------------------------------------- the stack
def test_the_effective_query_is_the_catalog_under_the_declarations(tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    # a second docker base whose entry declares a query and owners, as basic-rhel-9's AWS entry does
    declare_docker_base(root, "rh9-container", family="rhel", family_version=9, os_type="rhel")
    _edit_os_builders(root, lambda entries: next(e for e in entries if e["name"] == "rh9-container")["runtimes"][0]
                      .update(owners=["quay.io/rockylinux"], query={"version": "9.5"}))
    stub_environment(monkeypatch)
    ctx = load_context(root)
    docker = _entry(ctx, DOCKER_BASE, DOCKER_IMAGE_BUILDER)
    assert docker.runtime_type() == "docker"
    assert docker.image_query().to_mapping() == {"name": "almalinux", "publisher": ["library"], "version": "10"}
    # a declared query lands on the catalog's block, key by key: the name is the block's (nothing
    # declares one), the version the declaration's; declared owners replace the block's publisher
    rhel9 = _entry(ctx, "rh9-container", DOCKER_IMAGE_BUILDER)
    assert rhel9.image_query().to_mapping() == {"name": "rockylinux", "publisher": ["quay.io/rockylinux"],
                                                "version": "9.5"}
    assert dict(rhel9.query) == {"version": "9.5"}                                      # as declared
    assert rhel9.get_query() == rhel9.image_query().to_mapping()


def test_the_effective_query_is_the_aws_part_under_the_declarations(ctx):
    """AWS-only (specification 007): the AWS runtime's part under the
    fixture's AWS entries."""
    aws = _entry(ctx, "basic-rh-10", "pckr-ebs-ans")
    assert aws.runtime_type() == "aws"
    assert aws.image_query().to_mapping() == {"name": "AlmaLinux OS 10*x86_64*", "publisher": [ALMA_AWS_ACCOUNT],
                                              "virtualization": "hvm", "root_device": "ebs"}
    # a declared query lands on the catalog's block; declared owners replace its publisher
    rhel9 = _entry(ctx, "basic-rhel-9", "pckr-ebs-ans")
    assert rhel9.image_query().to_mapping() == {"name": "RHEL-9.5*x86_64*", "publisher": ["self", "amazon"],
                                                "virtualization": "hvm", "root_device": "ebs"}
    assert dict(rhel9.query) == {"filters": {"name": "RHEL-9.5*x86_64*", "root_device_type": "ebs"}}   # as declared
    assert rhel9.get_query() == rhel9.image_query().to_mapping()


def test_the_aws_runtime_translates_the_query_into_its_own_words(ctx):
    """AWS-only (specification 007): the AWS runtime's own words."""
    aws = ctx.runtime_builders[AWS_RUNTIME]
    native = aws.translate_image_query(_entry(ctx, "basic-rh-10", "pckr-ebs-ans").image_query())
    assert native == {"owners": [ALMA_AWS_ACCOUNT],
                      "filters": {"name": "AlmaLinux OS 10*x86_64*", "root-device-type": "ebs",
                                  "virtualization-type": "hvm", "state": "available"},
                      "most_recent": True}
    assert "root_device" in aws.supported_query_keys()
    assert "family" not in aws.supported_query_keys()
    assert set(QUERY_KEYS) > aws.supported_query_keys()


def test_the_fingerprint_hashes_the_effective_query(ctx):
    from cs_image_system.base.lineage import _vendor_source
    # the base image exists only after a resolution; the hash reads the OS builder by the image's name
    base = type("BaseImageStandIn", (), {"get_name": lambda self: DOCKER_BASE})()
    source = _vendor_source(ctx, base, DOCKER_RUNTIME)
    assert source["family"] == "alma-linux"
    assert source["runtime_source"]["query"] == _entry(ctx, DOCKER_BASE, DOCKER_IMAGE_BUILDER).image_query().to_mapping()


# ----------------------------------------------------------------- validation
def test_validate_prints_every_resolved_query_in_both_vocabularies(tmp_path, monkeypatch, caplog):
    from cs_image_system.engine.commands.validate import check_image_sources
    root = copy_config(tmp_path)
    # docker OS builders beside the fixture's one: its entry on the second docker runtime, and two more bases
    equip_docker_2(root, image=False, storage=False, instance=False)
    declare_docker_base(root, "deb12-container")
    declare_docker_base(root, "rocky9-container", family="rocky-linux", family_version=9, os_type="rhel")
    stub_environment(monkeypatch)
    ctx = load_context(root)
    with caplog.at_level(logging.INFO, logger="cs_image_system.engine.commands.validate"):
        assert check_image_sources(ctx) == []
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("image source:")]
    assert any(ln.startswith("image source:") and f"'{DOCKER_BASE}'" in ln and DOCKER_RUNTIME in ln and "name=almalinux" in ln
               and "'reference': 'almalinux:10'" in ln for ln in lines), lines
    declared = {rt["name"] for rt in yaml.safe_load((FIXTURE_CONFIG / "cfg" / "runtime-builders.yml").read_text())["runtime_builders"]}
    named = {ln.split(" on runtime ")[1].split(" ")[0] for ln in lines}
    assert len(lines) >= 4 and named <= declared and DOCKER_RUNTIME in named, lines   # one line per (OS builder, runtime)


def test_validate_prints_every_resolved_aws_query_in_both_vocabularies(ctx, caplog):
    """AWS-only (specification 007): the AWS runtime's words in the line."""
    from cs_image_system.engine.commands.validate import check_image_sources
    with caplog.at_level(logging.INFO, logger="cs_image_system.engine.commands.validate"):
        assert check_image_sources(ctx) == []
    lines = [r.getMessage() for r in caplog.records if r.getMessage().startswith("image source:")]
    assert any(ln.startswith("image source:") and "'basic-rh-10'" in ln and AWS_RUNTIME in ln and "name=AlmaLinux OS 10*x86_64*" in ln
               and "'root-device-type': 'ebs'" in ln for ln in lines), lines
    declared = {rt["name"] for rt in yaml.safe_load((FIXTURE_CONFIG / "cfg" / "runtime-builders.yml").read_text())["runtime_builders"]}
    named = {ln.split(" on runtime ")[1].split(" ")[0] for ln in lines}
    assert len(lines) >= 4 and named <= declared and AWS_RUNTIME in named, lines   # one line per (OS builder, runtime)


def _errors(tmp_path, monkeypatch, change) -> list[str]:
    from cs_image_system.engine.commands.validate import check_image_sources
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    _edit_os_builders(root, change)
    c = load_context(root)
    return [str(e) for e in check_image_sources(c)]


def test_validate_refuses_an_unknown_key_by_name_and_place(tmp_path, monkeypatch):
    def change(entries):
        rh = next(e for e in entries if e["name"] == DOCKER_BASE)
        next(r for r in rh["runtimes"] if r["name"] == DOCKER_ENTRY)["query"] = {"filters": {"totally_custom": "x"}}
    errors = _errors(tmp_path, monkeypatch, change)
    assert len(errors) == 1 and "totally_custom" in errors[0] and f"runtime entry {DOCKER_ENTRY}" in errors[0]


def test_validate_refuses_an_entry_with_no_source_at_all(tmp_path, monkeypatch):
    def change(entries):
        entries.append({"name": "mystery", "identity_types": ["posix"], "storage_types": ["volume"], "type": "rhel",
                        "family": "nobody-knows", "family_version": "10",
                        "runtimes": [{"name": "docker-mystery", "image_builder": DOCKER_IMAGE_BUILDER}]})
    errors = _errors(tmp_path, monkeypatch, change)
    assert len(errors) == 1 and "'mystery'" in errors[0] and "no image source" in errors[0]
    assert "no `docker` block for family 'nobody-knows' 10" in errors[0] and "cfg/image-sources.yml" in errors[0]


def test_a_pinned_entry_needs_no_query(tmp_path, monkeypatch):
    def change(entries):
        entries.append({"name": "pinned", "identity_types": ["posix"], "storage_types": ["volume"], "type": "rhel",
                        "family": "nobody-knows", "family_version": "10",
                        "runtimes": [{"name": "docker-pinned", "image_builder": DOCKER_IMAGE_BUILDER,
                                      "image_id": DOCKER_DIGEST}]})
    assert _errors(tmp_path, monkeypatch, change) == []


# ------------------------------------------------------- the type and the family
def test_the_type_is_defaulted_from_what_the_family_is(tmp_path, monkeypatch):
    from cs_image_system.default_os_plugin.debian_type import DebianOsBuilderModel
    from cs_image_system.default_os_plugin.rhel_type import RhelOsBuilderModel
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    declare_docker_base(root, "deb12-container")

    def change(entries):
        for e in entries:
            if e["name"] in (DOCKER_BASE, "deb12-container"):
                del e["type"]
    _edit_os_builders(root, change)
    c = load_context(root)
    assert isinstance(c.os_builders[DOCKER_BASE].model, RhelOsBuilderModel)      # alma-linux IS rhel
    assert isinstance(c.os_builders["deb12-container"].model, DebianOsBuilderModel)


def test_a_type_that_does_not_serve_the_family_is_refused(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)

    def change(entries):
        next(e for e in entries if e["name"] == DOCKER_BASE)["type"] = "debian"
    _edit_os_builders(root, change)
    with pytest.raises(Exception, match="family 'alma-linux' is 'rhel'.*which type 'debian' does not serve"):
        load_context(root)


def test_a_family_nobody_serves_needs_a_declared_type(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)

    def change(entries):
        entries.append({"name": "mystery", "family": "nobody-knows", "family_version": "1",
                        "runtimes": [{"name": "docker-mystery", "image_builder": DOCKER_IMAGE_BUILDER,
                                      "query": {"name": "mystery", "publisher": ["library"]}}]})
    _edit_os_builders(root, change)
    with pytest.raises(Exception, match="declare `type`"):
        load_context(root)


def test_the_frozen_fixture_carries_the_trees_layer_and_nothing_else_changed():
    doc = yaml.safe_load((FIXTURE_CONFIG / "cfg" / "image-sources.yml").read_text())
    assert [e["family"] for e in doc["image_sources"]] == ["debian", "rhel-from-fixture"]


# ------------------------------------------------------------ what is declared, not what is installed

def _part(name: str, family_is: str | None, blocks: tuple[str, ...]) -> type:
    entry: dict = {"family": "x", "sources": {b: {"name": f"{name}-{{version}}"} for b in blocks}}
    if family_is:
        entry["is"] = family_is
    return type(f"Runtime_{name.replace('-', '_')}", (), {"image_source_entries": classmethod(lambda cls: [entry])})


def _catalog(**parts: type):
    from types import SimpleNamespace
    from typing import Any, cast

    from cs_image_system.base.image_sources import ImageSourceCatalog
    return ImageSourceCatalog(cast(Any, SimpleNamespace(runtime_builder_classes=lambda: dict(parts))))


def test_what_a_family_is_comes_from_the_declared_runtimes_and_not_from_one_installed_beside_them():
    """A provider installed beside the declared one has no say: before the
    loader says what is declared the release layer is every installed
    runtime's, and after it the declared runtimes' alone."""
    catalog = _catalog(aaa=_part("aaa", "debian", ("aaa",)), mine=_part("mine", "rhel", ("mine",)))
    assert catalog.effective_family("x") == "debian"                  # nothing declared: the first part by name
    catalog.set_declared(["mine"])
    assert catalog.effective_family("x") == "rhel"                    # the declared runtime's own word
    assert catalog.block("x", "9", "mine") is not None and catalog.block("x", "9", "aaa") is None
    alone = _catalog(mine=_part("mine", "rhel", ("mine",)))
    alone.set_declared(["mine"])
    assert [e.sources for e in catalog.default_entries()] == [e.sources for e in alone.default_entries()]


def test_a_qualified_word_names_its_runtime_and_a_word_that_names_none_changes_nothing():
    catalog = _catalog(aaa=_part("aaa", "debian", ("aaa",)), mine=_part("mine", "rhel", ("mine",)))
    catalog.set_declared(["some-namespace/mine"])
    assert catalog.effective_family("x") == "rhel"
    catalog.set_declared(["mine", "a-word-nothing-registers"])        # the load refuses the word itself
    assert catalog.effective_family("x") == "debian"


def test_the_stand_in_reads_its_own_block_beside_the_declared_runtimes_and_nothing_else_of_its_part():
    """The local stand-in is an installed runtime, declared or not: its
    block is read, and what the family IS stays the declared runtime's."""
    class _StandIn(_part("standin", "debian", ("standin",))):       # type: ignore[misc]
        @classmethod
        def csis_name(cls) -> str:
            return "standin"

        @classmethod
        def local_test_target(cls):
            return lambda image, executables=None: None
    catalog = _catalog(mine=_part("mine", "rhel", ("mine",)), standin=_StandIn)
    catalog.set_declared(["mine"])
    assert catalog.block("x", "9", "standin") is None                 # not declared: not in the run's layer
    block = catalog.stand_in_block("x", "9")
    assert block is not None                                          # the stand-in's own block, read beside it
    assert catalog.effective_family("x") == "rhel"



def test_where_two_plugins_share_a_runtime_word_the_qualified_word_reads_its_own_part():
    """The registry lists two classes that share a bare word by their
    qualified words; a tree that writes one of them reads that runtime's
    part, and the other's has no say."""
    catalog = _catalog(**{"theirs/docker": _part("theirs", "debian", ("docker",)),
                          "mine/docker": _part("mine", "rhel", ("docker",))})
    catalog.set_declared(["mine/docker"])
    assert catalog.effective_family("x") == "rhel"
    block = catalog.block("x", "9", "docker")
    assert block is not None and "mine" in str(block)
    catalog.set_declared(["theirs/docker"])
    assert catalog.effective_family("x") == "debian"



# ------------------------------------------------- a runtime's word, bare or qualified (spec 006)
def _catalog_in(namespaces: dict[str, str], **parts: type):
    """A catalog over stand-in parts whose registry also says each listed
    word's namespace, as a real registry does for its classes."""
    from types import SimpleNamespace
    from typing import Any, cast

    from cs_image_system.base.image_sources import ImageSourceCatalog
    by_class = {cls: namespaces[listed] for listed, cls in parts.items() if listed in namespaces}
    return ImageSourceCatalog(cast(Any, SimpleNamespace(runtime_builder_classes=lambda: dict(parts),
                                                        namespace_of_class=lambda cls: by_class.get(cls, "base"))))


def _name(catalog, word: str, version: str = "9") -> str | None:
    block = catalog.block("x", version, word)
    return block.name if block is not None else None


def test_a_qualified_runtime_word_reads_the_block_its_bare_word_reads():
    """FR-001: the catalog resolves the word to the runtime it names and
    reads that runtime's blocks; a namespace that is not the runtime's
    names nothing, and a word no installed runtime answers to is looked up
    exactly as written."""
    catalog = _catalog_in({"mine": "my-plugin", "aaa": "other"},
                          aaa=_part("aaa", "debian", ("aaa",)), mine=_part("mine", "rhel", ("mine",)))
    catalog.set_declared(["my-plugin/mine"])
    assert _name(catalog, "mine") == "mine-9"
    assert _name(catalog, "my-plugin/mine") == "mine-9"
    assert _name(catalog, "other/mine") is None                       # another plugin's namespace: no runtime
    catalog.set_tree([{"family": "x", "sources": {"nobody/rt": {"name": "exact"}}}])
    assert _name(catalog, "nobody/rt") == "exact"                     # names no installed runtime: the exact key


def test_every_installed_runtime_type_reads_one_block_whichever_form_it_is_written_in():
    """FR-001 over the installed plugins: for every runtime type and every
    family and version its part answers, the qualified word's query is the
    bare word's."""
    from cs_image_system.base.image_sources import ImageSourceCatalog
    from cs_image_system.base.registry import bare_name
    from cs_image_system.engine.loader import installed_registry
    installed = installed_registry()
    catalog = ImageSourceCatalog(installed)
    compared = 0
    for listed, cls in sorted(installed.runtime_builder_classes().items()):
        qualified = f"{installed.namespace_of_class(cls)}/{bare_name(listed)}"
        for entry in catalog.default_entries():
            for version in entry.versions or ["9"]:
                bare = catalog.block(entry.family, version, listed)
                if bare is None:
                    continue
                assert catalog.block(entry.family, version, qualified) == bare, (qualified, entry.family, version)
                compared += 1
    assert compared, "no installed runtime answers any family"


def test_two_runtimes_of_one_bare_word_each_read_their_own_part_and_no_collision_is_said(caplog):
    """FR-003: two plugins that share a bare runtime word, both declared,
    each answer from their own part; the merge says no collision for them,
    because no block is lost."""
    catalog = _catalog(**{"theirs/docker": _part("theirs", "debian", ("docker",)),
                          "mine/docker": _part("mine", "rhel", ("docker",))})
    catalog.set_declared(["mine/docker", "theirs/docker"])
    with caplog.at_level(logging.ERROR, logger="cs_image_system.base.image_sources"):
        catalog.default_entries()
        assert _name(catalog, "mine/docker") == "mine-9"
        assert _name(catalog, "theirs/docker") == "theirs-9"
    assert [r.getMessage() for r in caplog.records if r.levelno >= logging.ERROR] == []


def test_a_block_one_part_gives_for_another_runtimes_type_is_still_a_collision(caplog):
    from cs_image_system.base.image_sources import merge_entries, structure_entries
    parts = [("aaa", structure_entries([{"family": "x", "sources": {"bbb": {"name": "a"}}}], where="aaa")),
             ("bbb", structure_entries([{"family": "x", "sources": {"bbb": {"name": "b"}}}], where="bbb"))]
    with caplog.at_level(logging.ERROR, logger="cs_image_system.base.image_sources"):
        merged = merge_entries(parts)
    assert merged[0].sources == {}
    said = [r.getMessage() for r in caplog.records if r.levelno == logging.ERROR]
    assert len(said) == 1 and "aaa" in said[0] and "bbb" in said[0], said


def test_a_trees_block_answers_its_runtime_bare_or_qualified_and_another_namespaces_key_does_not():
    """FR-004: a tree's bare key answers the runtime written either way; a
    qualified key of the runtime's own namespace lands on it key by key;
    a key of another namespace is not read for it."""
    catalog = _catalog_in({"docker": "docker-runtime"}, docker=_part("docker", "debian", ("docker",)))
    catalog.set_declared(["docker-runtime/docker"])
    catalog.set_tree([{"family": "x", "sources": {"docker": {"name": "tree-{version}", "publisher": ["t"]}}}])
    for word in ("docker", "docker-runtime/docker"):
        assert _name(catalog, word) == "tree-9", word
    catalog.set_tree([{"family": "x", "sources": {"docker": {"name": "bare", "publisher": ["t"]},
                                                  "docker-runtime/docker": {"name": "mine"},
                                                  "someone-else/docker": {"name": "theirs"}}}])
    for word in ("docker", "docker-runtime/docker"):
        block = catalog.block("x", "9", word)
        assert block is not None and (block.name, block.publisher) == ("mine", ("t",)), word


def test_a_tree_gives_two_runtimes_of_one_bare_word_blocks_of_their_own_by_qualified_keys():
    catalog = _catalog(**{"one/rt": _part("one", "rhel", ("rt",)), "two/rt": _part("two", "rhel", ("rt",))})
    catalog.set_declared(["one/rt", "two/rt"])
    catalog.set_tree([{"family": "x", "sources": {"rt": {"publisher": ["shared"]},
                                                  "one/rt": {"name": "one-tree"}, "two/rt": {"name": "two-tree"}}}])
    for word, name in (("one/rt", "one-tree"), ("two/rt", "two-tree")):
        block = catalog.block("x", "9", word)
        assert block is not None and (block.name, block.publisher) == (name, ("shared",)), word


def test_a_tree_key_that_names_no_installed_runtime_is_named():
    """FR-004's second half: a key that no installed runtime answers to is
    named, never silently left unread."""
    catalog = _catalog_in({"docker": "docker-runtime"}, docker=_part("docker", "debian", ("docker",)))
    catalog.set_tree([{"family": "debian", "sources": {"docker": {"name": "a"}, "docker-runtime/docker": {"name": "b"},
                                                       "awz": {"name": "c"}, "nobody/docker": {"name": "d"}}}])
    assert catalog.unread_tree_keys() == [("debian", "awz"), ("debian", "nobody/docker")]


#: the shared fixture's container runtime and its image builder: the docker
#: family stays in this repository when spec 007 moves the AWS family out
#: (research R10), so the tests of spec 006 that load the fixture use it
DOCKER_RUNTIME, DOCKER_IMAGE_BUILDER = "docker-fixture", "pckr-docker"
QUALIFIED_DOCKER = "docker-runtime/docker"


def test_validate_names_a_tree_key_no_runtime_reads_and_refuses_nothing_for_it(tmp_path, monkeypatch, caplog):
    """FR-004's second half through ``validate``: a tree entry whose keys
    are the docker runtime's bare word, its qualified word and a typo of
    it. The typo alone is named, with the installed words; neither form
    of the runtime's word is."""
    from cs_image_system.engine.commands.validate import check_image_sources
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    path = root / "cfg" / "image-sources.yml"
    doc = yaml.safe_load(path.read_text())
    doc["image_sources"].append({"family": "probe-family", "sources": {
        "docker": {"name": "bare"}, QUALIFIED_DOCKER: {"name": "qualified"}, "dockr": {"name": "typo"}}})
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    ctx = load_context(root)
    caplog.clear()
    with caplog.at_level(logging.WARNING):
        assert check_image_sources(ctx) == []
    # every WARNING that names the entry's family: one line per unread key,
    # so a rule that also named a valid key (the bare `docker`, the
    # qualified `docker-runtime/docker`) would give more than one here
    lines = [r.getMessage() for r in caplog.records
             if r.levelno == logging.WARNING and "probe-family" in _words(r.getMessage())]
    assert len(lines) == 1, lines
    words = _words(lines[0])
    assert "dockr" in words and QUALIFIED_DOCKER not in words, lines
    assert set(ctx.reg.runtime_builder_classes()) <= words, lines   # every installed runtime word


# ------------------------------------------------- convergence of spec 006 (T033, T034, T035)
def test_a_qualified_runtime_with_no_source_is_refused_naming_its_word_as_written(tmp_path, monkeypatch):
    """FR-006: the docker runtime written ``docker-runtime/docker``, an OS
    builder entry on it whose family no layer gives a block for: the
    refusal names the entry and the runtime's word as the tree wrote it."""
    from cs_image_system.engine.commands.validate import check_image_sources
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    path = root / "cfg" / "runtime-builders.yml"
    doc = yaml.safe_load(path.read_text())
    next(rt for rt in doc["runtime_builders"] if rt["name"] == DOCKER_RUNTIME)["type"] = QUALIFIED_DOCKER
    path.write_text(yaml.safe_dump(doc, sort_keys=False))
    _edit_os_builders(root, lambda entries: entries.append(
        {"name": "mystery", "identity_types": ["posix"], "storage_types": ["volume"], "type": "rhel",
         "family": "nobody-knows", "family_version": "10",
         "runtimes": [{"name": "docker-mystery", "image_builder": DOCKER_IMAGE_BUILDER}]}))
    errors = [str(e) for e in check_image_sources(load_context(root))]
    assert len(errors) == 1 and "'mystery'" in errors[0] and DOCKER_RUNTIME in errors[0], errors
    assert f"`{QUALIFIED_DOCKER}`" in errors[0] and "'nobody-knows'" in errors[0], errors


@pytest.mark.parametrize("named, serves", [("docker", True), ("docker-runtime/docker", True),
                                           ("nobody/docker", False), ("aws-runtime/docker", False)])
def test_the_stand_in_named_by_a_namespace_not_its_own_cannot_serve(named: str, serves: bool):
    """The stand-in a run names is read by the rule a tree's word is: a
    namespace that is not the runtime's names nothing, so the catalog's
    stand-in block is refused as one that cannot serve."""
    from cs_image_system.base.image_sources import ImageSourceCatalog, StandInChoiceError
    from cs_image_system.engine.loader import installed_registry
    catalog = ImageSourceCatalog(installed_registry())
    catalog.named_stand_in = named
    if serves:
        assert catalog.stand_in_block("debian", "12") is not None
    else:
        with pytest.raises(StandInChoiceError) as e:
            catalog.stand_in_block("debian", "12")
        assert named in str(e.value) and "docker" in str(e.value).replace(named, "")


@pytest.mark.parametrize("named, serves", [("docker-runtime/docker", True), ("nobody/docker", False)])
def test_validate_reads_a_named_stand_in_with_the_registrys_namespaces(ctx_beside_the_double, caplog, named: str,
                                                                        serves: bool):
    """``validate`` reads the run's named stand-in with the registry's
    namespaces (T034, T045): named under its own namespace the docker
    runtime is the stand-in, and every OS builder's stand-in line names
    the OS builder, its stand-in image and the stand-in's word; named
    under one that is not its own it is not taken, no line names them,
    and nothing is refused for it. Read on the OS builders with no entry
    on the docker image builder (pckr-docker), whose other lines never
    name a stand-in image: among them the cloud double's, on a runtime
    type that is not the stand-in."""
    from cs_image_system.base.image_sources import container_reference
    from cs_image_system.engine.commands.validate import check_image_sources
    ctx = ctx_beside_the_double
    ctx.image_sources.named_stand_in = QUALIFIED_DOCKER
    images: dict[str, str | None] = {}
    for name, osb in ctx.os_builders.items():
        if all(e.get_image_builder() != DOCKER_IMAGE_BUILDER for e in osb.get_configs_for_image_builders().values()):
            block = ctx.image_sources.stand_in_block(osb.model.get_vendor_family(), osb.model.get_family_version())
            images[name] = container_reference(block) if block is not None else None
    assert images and all(images.values()) and CLOUD_BASE in images, images
    ctx.image_sources.named_stand_in = named
    caplog.clear()
    with caplog.at_level(logging.INFO):
        assert check_image_sources(ctx) == []
    said = [_words(r.getMessage()) for r in caplog.records]
    for name, image in images.items():
        assert any(name in words for words in said), name        # the OS builder is named by validate at all
        assert any({name, str(image), "docker"} <= words for words in said) is serves, (name, image)


def _carried_by(*namespaces: str, part: type):
    """A real registry that holds one runtime class under each namespace,
    as it does for a class two plugins both carry."""
    from cs_image_system.base.registry import RegistrationKey, Registry
    from cs_image_system.contract.constants import VCT
    reg = Registry()
    for namespace in namespaces:
        reg._register_model(RegistrationKey(VCT.RUNTIME_BUILDER, namespace, "rt"), part)
    return reg


def test_a_runtime_class_two_plugins_carry_is_read_under_either_qualified_form():
    """FR-001 and FR-002: the class answers its bare word and each
    namespace's qualified word alike, a third namespace names nothing, and
    a tree key of either namespace is read, never named unread."""
    from cs_image_system.base.image_sources import ImageSourceCatalog
    reg = _carried_by("two", "one", part=_part("rt", "rhel", ("rt",)))
    assert list(reg.runtime_builder_classes()) == ["rt"]
    catalog = ImageSourceCatalog(reg)
    catalog.set_declared(["two/rt"])
    for word in ("rt", "one/rt", "two/rt"):
        assert _name(catalog, word) == "rt-9", word
    assert _name(catalog, "three/rt") is None
    catalog.set_tree([{"family": "x", "sources": {"one/rt": {"publisher": ["one"]}, "two/rt": {"root_device": "ebs"},
                                                  "three/rt": {"name": "theirs"}}}])
    assert catalog.unread_tree_keys() == [("x", "three/rt")]
    block = catalog.block("x", "9", "two/rt")
    for word in ("rt", "one/rt"):
        assert catalog.block("x", "9", word) == block, word
    assert block is not None and (block.name, block.publisher, block.root_device) == ("rt-9", ("one",), "ebs")


def test_a_namespace_that_holds_the_class_under_another_classification_is_not_the_runtimes():
    """FR-002, FR-004 and research R5: a runtime's namespaces are those the
    registry holds its class under AS a runtime, as the registry resolves
    a runtime's word. The same class held by another namespace under
    another classification gives that namespace no say: its qualified
    word names nothing, its tree key is named unread, and a stand-in named
    under it cannot serve."""
    from cs_image_system.base.image_sources import (
        ImageSourceCatalog,
        StandInChoiceError,
        registry_namespaces,
        stand_in_runtime_type,
    )
    from cs_image_system.base.registry import RegistrationKey, Registry
    from cs_image_system.contract.constants import VCT

    class _Rt(_part("rt", "rhel", ("rt",))):                         # type: ignore[misc]
        @classmethod
        def local_test_target(cls):
            return lambda image, executables=None: None
    reg = Registry()
    reg._register_model(RegistrationKey(VCT.CONTAINER_BUILDER, "one", "rt"), _Rt)
    reg._register_model(RegistrationKey(VCT.INSTANCE_BUILDER, "other", "rt"), _Rt)
    assert registry_namespaces(reg)(_Rt) == ("one",)
    catalog = ImageSourceCatalog(reg)
    assert _name(catalog, "one/rt") == "rt-9" and _name(catalog, "other/rt") is None
    catalog.set_tree([{"family": "x", "sources": {"one/rt": {"publisher": ["one"]}, "other/rt": {"publisher": ["o"]}}}])
    assert catalog.unread_tree_keys() == [("x", "other/rt")]
    with pytest.raises(StandInChoiceError):
        stand_in_runtime_type(reg.runtime_builder_classes(), "other/rt", namespaces=registry_namespaces(reg))


def test_two_runtimes_of_two_classifications_that_share_a_bare_word_each_keep_their_own():
    """T049, FR-003, SC-003 and story 3 across classifications: a cloud
    runtime ``one/rt`` and a container runtime ``two/rt`` are each listed
    by their qualified word, each reads its own block, neither tree key is
    named unread, each is found as the stand-in by its qualified word, and
    the bare word they share is refused naming both."""
    from cs_image_system.base.image_sources import (
        ImageSourceCatalog,
        StandInChoiceError,
        registry_namespaces,
        stand_in_runtime_type,
    )
    from cs_image_system.base.registry import RegistrationKey, Registry
    from cs_image_system.contract.constants import VCT

    def _offering(name: str) -> type:
        class _Rt(_part(name, None, ("rt",))):                       # type: ignore[misc]
            @classmethod
            def local_test_target(cls):
                return lambda image, executables=None: None
        return _Rt
    one, two = _offering("one"), _offering("two")
    reg = Registry()
    reg._register_model(RegistrationKey(VCT.CLOUD_BUILDER, "one", "rt"), one)
    reg._register_model(RegistrationKey(VCT.CONTAINER_BUILDER, "two", "rt"), two)
    classes = reg.runtime_builder_classes()
    assert classes == {"one/rt": one, "two/rt": two}
    catalog = ImageSourceCatalog(reg)
    assert (_name(catalog, "one/rt"), _name(catalog, "two/rt")) == ("one-9", "two-9")
    catalog.set_tree([{"family": "x", "sources": {"one/rt": {"publisher": ["p1"]}, "two/rt": {"publisher": ["p2"]},
                                                  "three/rt": {"name": "theirs"}}}])
    assert catalog.unread_tree_keys() == [("x", "three/rt")]
    for word, own in (("one/rt", "p1"), ("two/rt", "p2")):
        block = catalog.block("x", "9", word)
        assert block is not None and (block.name, block.publisher) == (f"{word[:3]}-9", (own,)), word
    known = registry_namespaces(reg)
    for word in ("one/rt", "two/rt"):
        assert stand_in_runtime_type(classes, word, namespaces=known) == word
    with pytest.raises(StandInChoiceError) as e:
        stand_in_runtime_type(classes, "rt", namespaces=known)
    assert "one/rt" in str(e.value) and "two/rt" in str(e.value)


# ------------------------------------------------- convergence of spec 006 (T056, T057)
@pytest.mark.parametrize("listed", ["rt", "one/rt"])
def test_one_runtimes_own_part_that_gives_a_familys_block_twice_differently_is_a_collision(caplog, listed: str):
    """T056, FR-004 and research R4: one runtime's own part with two entries
    of one family and versions, each giving a different block for its own
    word, is a collision: one ERROR line names the runtime, the family and
    the block, and the block is used neither in the merge nor when the
    runtime's word is looked up."""
    from cs_image_system.base.image_sources import merge_entries, structure_entries
    entries = [{"family": "x", "versions": ["9"], "sources": {"rt": {"name": "first"}}},
               {"family": "x", "versions": ["9"], "sources": {"rt": {"name": "second"}}}]
    with caplog.at_level(logging.ERROR, logger="cs_image_system.base.image_sources"):
        merged = merge_entries([(listed, structure_entries(entries, where=listed))])
        catalog = _catalog(**{listed: type("Twice", (), {"image_source_entries": classmethod(lambda cls: entries)})})
        assert catalog.block("x", "9", listed) is None
    assert [e.sources for e in merged] == [{}]
    said = [_words(r.getMessage()) for r in caplog.records if r.levelno == logging.ERROR]
    assert said and all({listed, "x", "rt"} <= words for words in said), said


def _carried_with_another(other_offers: bool):
    """A real registry holding one runtime class ``A`` under two plugins'
    namespaces (``one``, ``three``) and a different class ``B`` under a
    third (``two``), all of the bare word ``rt``: so the registry lists
    ``A`` by both qualified words and ``B`` by its own. ``A`` offers a
    local test target; ``B`` does when ``other_offers``."""
    from cs_image_system.base.registry import RegistrationKey, Registry
    from cs_image_system.contract.constants import VCT

    class _A(_part("a", "rhel", ("rt",))):                           # type: ignore[misc]
        @classmethod
        def local_test_target(cls):
            return lambda image, executables=None: None

    class _B(_part("b", "rhel", ("rt",))):                           # type: ignore[misc]
        @classmethod
        def local_test_target(cls):
            return (lambda image, executables=None: None) if other_offers else None
    reg = Registry()
    for namespace, cls in (("one", _A), ("three", _A), ("two", _B)):
        reg._register_model(RegistrationKey(VCT.RUNTIME_BUILDER, namespace, "rt"), cls)
    assert reg.runtime_builder_classes() == {"one/rt": _A, "three/rt": _A, "two/rt": _B}
    return reg, _A


def test_a_runtime_class_two_plugins_carry_reads_one_query_whichever_qualified_form_is_written():
    """T057 and FR-002: the class ``A`` two plugins carry, beside another
    class of its bare word, written ``one/rt`` or ``three/rt``, reads the
    same query from a tree that gives blocks under both qualified keys,
    and the stand-in (``A`` alone offers a target, none named) reads it
    too."""
    from cs_image_system.base.image_sources import ImageSourceCatalog
    reg, _a = _carried_with_another(other_offers=False)
    catalog = ImageSourceCatalog(reg)
    catalog.set_tree([{"family": "x", "sources": {"one/rt": {"publisher": ["one"]},
                                                  "three/rt": {"publisher": ["three"]}}}])
    block = catalog.block("x", "9", "one/rt")
    assert block is not None and block.name == "a-9"
    assert catalog.block("x", "9", "three/rt") == block
    assert catalog.stand_in_block("x", "9") == block
    assert catalog.unread_tree_keys() == []
