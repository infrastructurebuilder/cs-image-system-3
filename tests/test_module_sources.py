# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The terraform modules ship inside their plugin's package.

Each plugin declares its modules directory through the contract's
``cs_image_system.modules`` entry point; the core lists them, writes them
into a tree with a stamp per copy, refreshes only unmodified copies and
refuses an edited one by name; ``config: module_sources`` names a source
for one module at a time and keeps an edit past a refresh.

The installed modules these cases read are the docker family's and the
engine's (specification 007). The cases marked AWS-only read the AWS
family's own modules, and go to the AWS family's repository.
"""
from __future__ import annotations

from importlib.metadata import entry_points
from importlib.util import find_spec
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from typer.testing import CliRunner

from cs_image_system.base.utils import module_source, module_source_overrides
from cs_image_system.contract.modules import MODULES_ENTRY_POINT_GROUP
from cs_image_system.engine import modules as m
from cs_image_system.system.cli import app

EXPECTED = {
    # the docker package is one distribution (cs-image-system-docker-plugin), and a module's namespace is
    # its distribution's; the package's REGISTRATIONS keep the namespaces docker-runtime and tf-docker
    "docker": {"docker_container", "docker_volume"},
    "engine": {"bootstrap_github"},                      # the engine's bootstrap module, shipped by the engine (spec 011)
}
#: the AWS family's own modules, while it is installed here (AWS-only, specification 007; T040 carries the
#: cases that read them, and they leave the installed count with the family)
AWS_EXPECTED = {
    "aws-runtime": {"aws_instance", "aws_storage_ebs", "aws_storage_efs", "aws_storage_s3", "bootstrap_aws"},
}
AWS_PACKAGE = "cs_image_system.aws_runtime"
#: the content hash of `bootstrap_github` as every tree's stamp of it carries: the move to the engine
#: (specification 011) changed where it ships, never its files
BOOTSTRAP_GITHUB_HASH = "sha256:88a02015d96db7965f395d10dac820d172748bdddae42f073c6a8088a84e9634"
# every module the installed plugins ship: the AWS family's count only while it is installed here, so the
# docker cases' counts hold when it leaves
AWS_INSTALLED = find_spec(AWS_PACKAGE) is not None
TOTAL = sum(len(names) for names in (*EXPECTED.values(), *(AWS_EXPECTED.values() if AWS_INSTALLED else ())))


# ------------------------------------------------------------ the declaration

def _by_namespace() -> dict[str, set[str]]:
    installed = m.installed_modules()
    by_namespace: dict[str, set[str]] = {}
    for name, source in installed.items():
        by_namespace.setdefault(source.namespace, set()).add(name)
        assert source.name == name and source.path.is_dir() and any(source.path.glob("*.tf")), name
        assert source.version and source.distribution.startswith("cs-image-system")
    assert list(installed) == sorted(installed), "deterministic, sorted by name"
    return by_namespace


def test_every_plugin_ships_its_modules_under_its_namespace():
    by_namespace = _by_namespace()
    assert {ns: names for ns, names in by_namespace.items() if ns not in AWS_EXPECTED} == EXPECTED


# AWS-only (specification 007): the AWS family's own modules, under its namespace; T040 carries it.
def test_the_aws_family_ships_its_modules_under_its_namespace():
    by_namespace = _by_namespace()
    assert {ns: names for ns, names in by_namespace.items() if ns in AWS_EXPECTED} == AWS_EXPECTED


def _resolves(ep) -> None:
    package, sep, dirname = ep.value.partition(":")
    assert sep and dirname == "tfmodules", ep.value
    from importlib.resources import files
    assert Path(str(files(package) / dirname)).is_dir(), ep.value


def test_every_entry_point_value_resolves_to_an_existing_directory():
    eps = [e for e in entry_points(group=MODULES_ENTRY_POINT_GROUP) if not e.value.startswith(AWS_PACKAGE)]
    assert len(eps) == len(EXPECTED), [e.value for e in eps]
    for ep in eps:
        _resolves(ep)


# AWS-only (specification 007): the AWS family's own entry point; T040 carries it.
def test_the_aws_entry_point_value_resolves_to_an_existing_directory():
    eps = [e for e in entry_points(group=MODULES_ENTRY_POINT_GROUP) if e.value.startswith(AWS_PACKAGE)]
    assert len(eps) == len(AWS_EXPECTED), [e.value for e in eps]
    for ep in eps:
        _resolves(ep)



def test_the_bootstrap_module_ships_once_and_from_the_engine():
    """Specification 011, FR-002 and FR-007: `bootstrap_github` is listed once, from the engine, under the
    engine's namespace, with the content trees' stamps already carry."""
    source = m.installed_modules()["bootstrap_github"]
    assert (source.distribution, source.namespace) == ("cs-image-system-engine", "engine")
    assert m.content_hash(source.path) == BOOTSTRAP_GITHUB_HASH

def test_a_module_two_distributions_ship_is_refused_naming_both(tmp_path: Path, monkeypatch):
    (tmp_path / "pkg_a" / "mods" / "shared").mkdir(parents=True)
    (tmp_path / "pkg_a" / "mods" / "shared" / "main.tf").write_text("a\n")
    (tmp_path / "pkg_b" / "mods" / "shared").mkdir(parents=True)
    (tmp_path / "pkg_b" / "mods" / "shared" / "main.tf").write_text("b\n")

    def fake(group):
        assert group == MODULES_ENTRY_POINT_GROUP
        return [SimpleNamespace(name="modules", value="pkg_a:mods", dist=SimpleNamespace(name="cs-image-system-a-plugin", version="1")),
                SimpleNamespace(name="modules", value="pkg_b:mods", dist=SimpleNamespace(name="cs-image-system-b-plugin", version="1"))]
    monkeypatch.setattr(m, "entry_points", fake)
    monkeypatch.setattr(m, "files", lambda package: tmp_path / package)
    with pytest.raises(ValueError, match="cs-image-system-a-plugin.*cs-image-system-b-plugin"):
        m.installed_modules()


# ------------------------------------------------------------ the resolver

def _ctx(tmp_path: Path, **config) -> Any:
    """A stand-in for the run context: ``module_source`` reads ``config``,
    ``working_path`` and ``generation_path`` and nothing else."""
    root = tmp_path / "cfg-root"
    (root / "generated").mkdir(parents=True, exist_ok=True)
    return SimpleNamespace(config={"module_source_base": "../tfmodules", **config},
                           working_path=root, generation_path=root / "generated")


WS = Path("aws-ebs/storage-generation")


def test_an_override_resolves_for_one_module_and_the_base_for_the_rest(tmp_path: Path):
    ctx = _ctx(tmp_path, module_sources={"aws_instance": "../my-modules/aws_instance"})
    # relative: relative to the configuration root, rewritten for the workspace's depth, nothing appended
    assert module_source(ctx, "aws_instance", WS) == "../../../../my-modules/aws_instance"
    assert module_source(ctx, "aws_storage_ebs", WS) == "../../../../tfmodules/aws_storage_ebs"
    assert module_source(ctx, "aws_instance") == "../my-modules/aws_instance"           # no workspace: as declared


def test_an_absolute_or_remote_override_passes_through_as_the_module(tmp_path: Path):
    ctx = _ctx(tmp_path, module_sources={"aws_instance": "/opt/modules/instance/",
                                         "okta_opa_module": "git::https://example.com/modules.git//okta?ref=v3"})
    assert module_source(ctx, "aws_instance", WS) == "/opt/modules/instance"
    assert module_source(ctx, "okta_opa_module", WS) == "git::https://example.com/modules.git//okta?ref=v3"
    assert module_source(ctx, "docker_volume", WS) == "../../../../tfmodules/docker_volume"


def test_a_bad_module_sources_value_is_refused_by_key(tmp_path: Path):
    with pytest.raises(ValueError, match="module_sources must be a mapping"):
        module_source_overrides(_ctx(tmp_path, module_sources="../mods"))
    with pytest.raises(ValueError, match="'docker_volume' must be a path or URL"):
        module_source(_ctx(tmp_path, module_sources={"docker_volume": ["a"]}), "aws_instance", WS)
    with pytest.raises(ValueError, match="'docker_volume' must be a path or URL"):
        module_source_overrides(_ctx(tmp_path, module_sources={"docker_volume": ""}))
    assert module_source_overrides(_ctx(tmp_path)) == {}


def test_validation_names_a_bad_module_sources_value(tmp_path: Path):
    from cs_image_system.engine.validation_rules import validate_module_sources
    problems = validate_module_sources(_ctx(tmp_path, module_sources=[1]), [])
    assert len(problems) == 1 and problems[0].startswith("config: module_sources") and problems[0].endswith("not list")
    assert validate_module_sources(_ctx(tmp_path, module_sources={"x": "../x"}), []) == []


def test_declared_overrides_reads_the_raw_yaml(tmp_path: Path):
    assert m.declared_overrides(tmp_path) == []
    (tmp_path / "cfg").mkdir()
    (tmp_path / "cfg" / "_config.yml").write_text("config:\n  module_source_base: tfmodules\n")
    assert m.declared_overrides(tmp_path) == []
    (tmp_path / "cfg" / "_config.yml").write_text(
        "config:\n  module_sources:\n    aws_instance: ../mine/aws_instance\n    okta_opa_module: git::x\n")
    assert m.declared_overrides(tmp_path) == ["aws_instance", "okta_opa_module"]
    (tmp_path / "cfg" / "_config.yml").write_text("config:\n  module_sources: nope\n")
    with pytest.raises(ValueError, match="module_sources must be a mapping"):
        m.declared_overrides(tmp_path)


# ------------------------------------------------------------ the materialisation

def _stamp(copy: Path) -> m.Stamp:
    stamp = m.Stamp.read(copy / m.STAMP_FILE)
    assert stamp is not None, copy
    return stamp


def test_materialise_writes_and_stamps_every_module(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    report = m.materialise_modules(dest)
    assert report.ok and sorted(report.written) == sorted(m.installed_modules()) and not report.kept
    for name, source in m.installed_modules().items():
        stamp = _stamp(dest / name)
        assert stamp == m.Stamp(plugin=source.namespace, release=source.version, hash=m.content_hash(source.path))
        assert m.content_hash(dest / name) == stamp.hash
        assert {p.name for p in (dest / name).iterdir()} == {p.name for p in source.path.iterdir()
                                                                if p.name not in (".DS_Store", "__pycache__")} | {m.STAMP_FILE}
    assert (dest / "docker_volume" / m.STAMP_FILE).read_text().splitlines()[0] == "plugin: docker"
    assert report.lines()[0].startswith(f"modules: {TOTAL} written, 0 refreshed")
    assert "modules: docker_volume: written from the release" in report.lines()


# AWS-only (specification 007): the AWS family's module stamped with its namespace; T040 carries it.
def test_materialise_stamps_the_aws_module_with_its_plugin(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    report = m.materialise_modules(dest)
    assert (dest / "aws_instance" / m.STAMP_FILE).read_text().splitlines()[0] == "plugin: aws-runtime"
    assert "modules: aws_instance: written from the release" in report.lines()


def test_a_second_materialise_keeps_everything(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    again = m.materialise_modules(dest)
    assert again.ok and sorted(again.kept) == sorted(m.installed_modules()) and not again.written and not again.notes


def test_an_unmodified_copy_of_an_older_release_is_refreshed(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    copy = dest / "docker_volume"
    (copy / "main.tf").write_text("# an older release's content\n")
    m.Stamp(plugin="docker-runtime", release="0.0.1", hash=m.content_hash(copy)).write(copy / m.STAMP_FILE)
    report = m.materialise_modules(dest)
    assert report.ok and report.refreshed == ["docker_volume"]
    assert (copy / "main.tf").read_bytes() == (m.installed_modules()["docker_volume"].path / "main.tf").read_bytes()
    assert _stamp(copy).hash == m.content_hash(copy)



def _as_another_plugin_shipped_it(copy: Path, plugin: str = "somewhere-else") -> m.Stamp:
    """The copy left as written, its stamp naming another plugin: a module that moved since the tree took it."""
    old = _stamp(copy)
    moved = m.Stamp(plugin=plugin, release="0.0.1", hash=old.hash)
    moved.write(copy / m.STAMP_FILE)
    return moved


def test_an_unedited_copy_whose_stamp_names_another_plugin_is_refreshed(tmp_path: Path):
    """Specification 011, FR-004: the module moved to another plugin, its files did not. Judged with the plugin
    that ships it now, the copy is to be refreshed; judged without one, as before, it is current. An edit is
    decided first, so a moved module never costs an edit."""
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    copy = dest / "docker_volume"
    shipped = m.installed_modules()["docker_volume"]
    release_hash = m.content_hash(shipped.path)
    _as_another_plugin_shipped_it(copy)
    assert m.module_verdict(copy, release_hash, shipped.namespace) == m.REFRESH
    assert m.module_verdict(copy, release_hash, "somewhere-else") == m.CURRENT
    assert m.module_verdict(copy, release_hash) == m.CURRENT
    (copy / "main.tf").write_text("# the team's edit\n")
    assert m.module_verdict(copy, release_hash, shipped.namespace) == m.EDITED


def test_a_moved_modules_copy_is_restamped_its_files_untouched_and_the_report_names_both_plugins(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    copy = dest / "docker_volume"
    shipped = m.installed_modules()["docker_volume"]
    before = {f.name: f.read_bytes() for f in copy.iterdir() if f.name != m.STAMP_FILE}
    _as_another_plugin_shipped_it(copy)
    report = m.materialise_modules(dest)
    assert report.ok and report.refreshed == ["docker_volume"]
    assert {f.name: f.read_bytes() for f in copy.iterdir() if f.name != m.STAMP_FILE} == before
    assert _stamp(copy) == m.Stamp(plugin=shipped.namespace, release=shipped.version, hash=m.content_hash(copy))
    line = next(x for x in report.lines() if x.startswith("modules: docker_volume:"))
    assert shipped.namespace in line and "somewhere-else" in line
    # an edited copy stamped by another plugin is refused, force or not; a named one is never touched
    _as_another_plugin_shipped_it(copy)
    (copy / "main.tf").write_text("# the team's edit\n")
    for force in (False, True):
        assert m.materialise_modules(dest, force=force).refused == ["docker_volume"]
    stamp = (copy / m.STAMP_FILE).read_text()
    skipped = m.materialise_modules(dest, overrides=["docker_volume"])
    assert skipped.skipped == ["docker_volume"] and (copy / m.STAMP_FILE).read_text() == stamp

def test_an_edited_copy_survives_a_refresh_and_is_named_even_with_force(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    copy = dest / "docker_container"
    (copy / "main.tf").write_text("# the team's edit\n")
    for force in (False, True):
        report = m.materialise_modules(dest, force=force)
        assert not report.ok and report.refused == ["docker_container"]
        assert (copy / "main.tf").read_text() == "# the team's edit\n"
        line = next(x for x in report.lines() if x.startswith("modules: REFUSED docker_container"))
        assert "config: module_sources (docker_container: <path or URL>)" in line and "delete the copy" in line
    assert len(report.kept) == TOTAL - 1


def test_an_unstamped_identical_copy_is_adopted(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    (dest / "docker_volume" / m.STAMP_FILE).unlink()
    report = m.materialise_modules(dest)
    assert report.ok and report.adopted == ["docker_volume"] and _stamp(dest / "docker_volume").plugin == "docker"


def test_an_unstamped_different_copy_is_refused_without_force_and_replaced_with_it(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    m.materialise_modules(dest)
    copy = dest / "docker_container"
    (copy / m.STAMP_FILE).unlink()
    (copy / "main.tf").write_text("# from before the stamps\n")
    report = m.materialise_modules(dest)
    assert not report.ok and report.refused == ["docker_container"]
    assert "--force overwrites it" in next(x for x in report.lines() if "REFUSED docker_container" in x)
    forced = m.materialise_modules(dest, force=True)
    assert forced.ok and forced.written == ["docker_container"] and any("--force" in n for n in forced.notes)
    assert (copy / "main.tf").read_bytes() == (m.installed_modules()["docker_container"].path / "main.tf").read_bytes()
    assert _stamp(copy).hash == m.content_hash(copy)


def test_an_overridden_module_is_skipped_and_only_narrows(tmp_path: Path):
    dest = tmp_path / "tfmodules"
    report = m.materialise_modules(dest, overrides=["docker_container"], only=["docker_container", "docker_volume"])
    assert report.ok and report.skipped == ["docker_container"] and report.written == ["docker_volume"]
    assert not (dest / "docker_container").exists() and (dest / "docker_volume" / "main.tf").is_file()
    (dest / "docker_container").mkdir()
    (dest / "docker_container" / "main.tf").write_text("# the team's own module\n")
    again = m.materialise_modules(dest, overrides=m.declared_overrides(tmp_path) + ["docker_container"], force=True)
    assert again.ok and again.skipped == ["docker_container"]
    assert (dest / "docker_container" / "main.tf").read_text() == "# the team's own module\n"


def test_content_hash_ignores_the_stamp_and_follows_the_files(tmp_path: Path):
    d = tmp_path / "mod"
    d.mkdir()
    (d / "main.tf").write_text("resource {}\n")
    before = m.content_hash(d)
    assert before.startswith("sha256:")
    m.Stamp(plugin="p", release="r", hash=before).write(d / m.STAMP_FILE)
    (d / ".DS_Store").write_bytes(b"junk")
    (d / "__pycache__").mkdir()
    (d / "__pycache__" / "x.pyc").write_bytes(b"junk")
    assert m.content_hash(d) == before
    (d / "variables.tf").write_text("variable \"x\" {}\n")
    assert m.content_hash(d) != before
    assert m.Stamp.read(d / "main.tf") is None and m.Stamp.read(d / "absent") is None


# ------------------------------------------------------------ the command

def test_the_command_lists_and_writes(tmp_path: Path):
    listed = CliRunner().invoke(app, ["modules"])
    assert listed.exit_code == 0, listed.output
    lines = listed.output.strip().splitlines()
    ours = [line for line in lines if line.split()[0] not in AWS_EXPECTED["aws-runtime"]]   # the AWS family's apart
    assert len(lines) == TOTAL and ours[0].startswith("bootstrap_github  engine ")
    assert all(Path(line.split("  ")[-1]).is_dir() for line in lines)
    dest = tmp_path / "tfmodules"
    written = CliRunner().invoke(app, ["modules", "--write", str(dest)])
    assert written.exit_code == 0, written.output
    assert f"modules: {TOTAL} written" in written.output and (dest / "bootstrap_github" / m.STAMP_FILE).is_file()
    (dest / "bootstrap_github" / "main.tf").write_text("# edited\n")
    refused = CliRunner().invoke(app, ["modules", "--write", str(dest), "--force"])
    assert refused.exit_code == 1 and "REFUSED bootstrap_github" in refused.output


# AWS-only (specification 007): the command lists the AWS family's module first, with its namespace; T040
# carries it.
def test_the_command_lists_the_aws_module_with_its_namespace():
    listed = CliRunner().invoke(app, ["modules"])
    assert listed.exit_code == 0, listed.output
    assert listed.output.strip().splitlines()[0].startswith("aws_instance  aws-runtime ")


# ------------------------------------------------------------ the dry run's copy

def test_a_relative_override_outside_the_tree_is_copied_beside_the_dry_run_copy(tmp_path: Path):
    from cs_image_system.engine.commands.emission import copy_tree_for_a_dry_run
    site = tmp_path / "site"
    root = site / "cfg-repo"
    (root / "cfg").mkdir(parents=True)
    (site / "mine" / "aws_instance").mkdir(parents=True)
    (site / "mine" / "aws_instance" / "main.tf").write_text("mine\n")
    (root / "tfmodules" / "docker_volume").mkdir(parents=True)
    (root / "tfmodules" / "docker_volume" / "main.tf").write_text("inside\n")
    (root / "cfg" / "_config.yml").write_text(
        "config:\n  module_source_base: tfmodules\n  module_sources:\n    aws_instance: ../mine/aws_instance\n"
        "    okta_opa_module: git::https://example.com/m.git//okta\n")
    copy = copy_tree_for_a_dry_run(root, tmp_path / "work")
    assert (copy / "tfmodules" / "docker_volume" / "main.tf").read_text() == "inside\n"
    assert (copy / "../mine/aws_instance/main.tf").resolve().read_text() == "mine\n"
