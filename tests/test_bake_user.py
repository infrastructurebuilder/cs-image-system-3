# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The bake user is decided in one place, in the operator's order.

The three fields (``config_username``, ``default_config_username``,
``default_owners``) are read; the entry beats the runtime's
``ssh_username``; an image entry's user is the most specific; nothing
to name a user is refused at validate; the packer source emits what the
resolver answers.

History: stage 63 items 22 and 23 (decided 2026-09-25).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import yaml

from tests.harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    copy_config,
    declare_docker_base,
    load_context,
    stub_environment,
)


def _edit(path: Path, fn) -> None:
    data = yaml.safe_load(path.read_text())
    fn(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


def _osb(data: dict, name: str) -> dict:
    return next(o for o in data["os_builders"] if o["name"] == name)


def _entry(osb: dict, image_builder: str) -> dict:
    return next(e for e in osb["runtimes"] if e.get("image_builder") == image_builder)


def _runtime(data: dict, name: str) -> dict:
    return next(r for r in data["runtime_builders"] if r["name"] == name)


def _ctx(root: Path, monkeypatch) -> Any:
    stub_environment(monkeypatch)
    return load_context(root)


def _resolve(ctx: Any, image_name: str, runtime: str) -> str:
    from cs_image_system.base.bake_user import entry_for_runtime, resolve_bake_user, resolve_for_entry
    if image_name in ctx.os_builders:
        osb = ctx.os_builders[image_name]
        return resolve_for_entry(ctx, osb, entry_for_runtime(ctx, osb, runtime), runtime)
    return resolve_bake_user(ctx, ctx.images_map[image_name], runtime)


def _without_entry_user(data: dict, name: str) -> None:
    """Drop the ``ssh_username`` an OS builder's docker entry names, which
    would beat every field these cases read."""
    _entry(_osb(data, name), DOCKER_IMAGE_BUILDER).pop("ssh_username", None)


def _second_docker_base(root: Path, **fields: Any) -> None:
    """A second docker OS builder (debian 12) whose entry names no user."""
    declare_docker_base(root, SECOND_BASE, **fields)
    _edit(root / "cfg" / "os-builders.yml", lambda d: _without_entry_user(d, SECOND_BASE))


#: the second docker OS builder these cases declare in their copy
SECOND_BASE = "deb12-container"


# ------------------------------------------------ the order, as it stands

def test_the_fixture_resolves_as_it_always_baked(tmp_path: Path, monkeypatch):
    """Pins what held: the golden did not move, and these are its users."""
    ctx = _ctx(copy_config(tmp_path), monkeypatch)
    assert _resolve(ctx, DOCKER_BASE, DOCKER) == "root"             # the entry's
    assert _resolve(ctx, DOCKER_IMAGE, DOCKER) == "root"            # its chain root's


def test_the_aws_family_defaults_resolve_as_they_always_baked(tmp_path: Path, monkeypatch):
    """AWS-only (specification 007): the AWS runtime's own family defaults."""
    ctx = _ctx(copy_config(tmp_path), monkeypatch)
    assert _resolve(ctx, "basic-rhel-9", "aws-east2-runtime") == "ec2-user"   # family default
    assert _resolve(ctx, "my-deb-12", "aws-east2-runtime") == "admin"
    assert _resolve(ctx, "imgfile-data-science", "aws-east2-runtime") == "admin"


# ------------------------------- 22. the two config_username fields live

def test_config_username_is_read_and_beats_the_runtimes_user(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _second_docker_base(root)

    def edit(d):
        _without_entry_user(d, DOCKER_BASE)
        _osb(d, DOCKER_BASE).update(config_username="cloud-user")
    _edit(root / "cfg" / "os-builders.yml", edit)
    _edit(root / "cfg" / "runtime-builders.yml",
          lambda d: _runtime(d, DOCKER).update(default_config_username="runtime-user"))
    ctx = _ctx(root, monkeypatch)
    assert _resolve(ctx, DOCKER_BASE, DOCKER) == "cloud-user"
    # an OS builder without config_username falls to the runtime's user
    assert _resolve(ctx, SECOND_BASE, DOCKER) == "runtime-user"


def test_config_username_is_read_and_beats_the_runtimes_ssh_username(tmp_path: Path, monkeypatch):
    """AWS-only (specification 007): the AWS runtime model's own
    ``ssh_username``; T040 carries it. The core rule (a runtime's user is the
    bake user unless the OS builder names one) is proven on the cloud double,
    ``packages/system/tests/test_cloud_double_runtime_rules.py``."""
    root = copy_config(tmp_path)
    _edit(root / "cfg" / "os-builders.yml", lambda d: _osb(d, "basic-rhel-9").update(config_username="cloud-user"))
    _edit(root / "cfg" / "runtime-builders.yml",
          lambda d: _runtime(d, "aws-east2-runtime").update(ssh_username="runtime-user"))
    ctx = _ctx(root, monkeypatch)
    assert _resolve(ctx, "basic-rhel-9", "aws-east2-runtime") == "cloud-user"
    # an OS builder without config_username falls to the runtime's user
    assert _resolve(ctx, "basic-rh-10", "aws-east2-runtime") == "runtime-user"


def test_default_config_username_is_the_runtimes_fallback(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _second_docker_base(root)
    _edit(root / "cfg" / "os-builders.yml", lambda d: _without_entry_user(d, DOCKER_BASE))
    _edit(root / "cfg" / "runtime-builders.yml",
          lambda d: _runtime(d, DOCKER).update(default_config_username="rocky"))
    ctx = _ctx(root, monkeypatch)
    assert _resolve(ctx, DOCKER_BASE, DOCKER) == "rocky"
    assert _resolve(ctx, SECOND_BASE, DOCKER) == "rocky"


def test_a_runtimes_default_owners_join_the_entrys_owners(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)
    _edit(root / "cfg" / "runtime-builders.yml",
          lambda d: _runtime(d, DOCKER).update(default_owners=["111122223333"]))
    ctx = _ctx(root, monkeypatch)
    osb = ctx.os_builders[DOCKER_BASE]
    entry = next(e for e in osb.get_configs_for_image_builders().values()
                 if e.get_image_builder() == DOCKER_IMAGE_BUILDER)
    owners = list(entry.get_owners())
    assert "111122223333" in owners and len(owners) == len(set(owners)), owners


def test_nothing_to_name_a_user_is_refused_at_validate(tmp_path: Path, monkeypatch):
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.engine.commands.validate import check_bake_users
    root = copy_config(tmp_path)
    _edit(root / "cfg" / "os-builders.yml", lambda d: _without_entry_user(d, DOCKER_BASE))
    monkeypatch.setattr(DockerContainerBuilder, "default_bake_user", lambda self, family: None)
    ctx = _ctx(root, monkeypatch)
    errors = [str(e) for e in check_bake_users(ctx)]
    assert any(DOCKER_BASE in e and DOCKER in e and "config_username" in e for e in errors), errors


# ------------------------------------------------------ 23. the entry wins

def test_the_fixture_has_no_bake_user_finding(tmp_path: Path, monkeypatch):
    from cs_image_system.engine.commands.validate import check_bake_users
    ctx = _ctx(copy_config(tmp_path), monkeypatch)
    assert check_bake_users(ctx) == []


def test_an_image_entry_user_is_the_most_specific(tmp_path: Path, monkeypatch):
    root = copy_config(tmp_path)

    def edit(d):
        image = next(i for i in d["images"] if i["name"] == DOCKER_IMAGE)
        next(r for r in image["runtimes"] if r["image_builder"] == DOCKER_IMAGE_BUILDER)["ssh_username"] = "dask-user"
    _edit(root / "images" / "image5.yaml", edit)
    ctx = _ctx(root, monkeypatch)
    assert _resolve(ctx, DOCKER_IMAGE, DOCKER) == "dask-user"


def test_the_resolver_is_what_the_source_emits(tmp_path: Path, monkeypatch):
    """The packer source no longer carries its own fallback.

    AWS-only (specification 007): it reads the AWS family's packer source."""
    import inspect

    from cs_image_system.aws_runtime import aws_packer_source
    src = inspect.getsource(aws_packer_source)
    assert "resolve_bake_user(" in src and "model.ssh_username" not in src, aws_packer_source.__name__
