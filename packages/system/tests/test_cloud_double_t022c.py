# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Core rules the shared suite proved through the AWS family, proven on
the test kit's cloud double with no provider installed (specification
007, T022): the cases the docker family cannot show, from
``tests/test_justfile_contract.py`` and ``tests/test_os_types.py``.

* the `preflight` command over a session that is present but whose lapse
  nothing can read (a static key): it passes, says NOT JUDGED, and its
  closing line is never "every session present", which only a session
  judged by its expiry earns;
* an alpine base image on a cloud runtime bakes through the OS type's
  hooks alone: a storage type with nothing to install renders no package
  line, one whose prerequisites install packages and the runtime's session
  agent render apk's lines, and nothing says another family's manager.

The core fixture already declares the double (runtime ``aloft``, a disk
and a bucket); each case loads a fresh copy of it with both doubles
registered.
"""
from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double, os_type_for_family
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
RUNTIME, DISK, BUCKET, PROFILE = "aloft", "aloft-disk", "aloft-bucket", "double-profile"
CFG = Path("cfg") / "cloud-double.yml"
OTHER_MANAGERS = re.compile(r"(?<![a-z0-9])(yum|dnf|apt-get|apt|dpkg|rpm)(?![a-z0-9])")

Mutation = Callable[[Path], None]


def _runtime(root: Path, **fields: Any) -> None:
    path = root / CFG
    doc = yaml.safe_load(path.read_text())
    next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME).update(fields)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


@pytest.fixture
def cloud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(mutate=None)``: a fresh copy of the core fixture, changed by
    ``mutate``, loaded with both doubles registered."""
    runs: list[kit.Run] = []

    def make(mutate: Mutation | None = None) -> kit.Run:
        root = kit.copy_fixture(FIXTURE, tmp_path, f"config-{len(runs)}")
        if mutate is not None:
            mutate(root)
        stubs = () if runs else (double.stub, cloud_double.with_roots(roots_testing.cloud_roots))
        run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=stubs, config_root=root)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for run in runs:
            run.restore_cwd()


def _preflight(root: Path):
    from typer.testing import CliRunner

    from cs_image_system.system.cli import app
    return CliRunner().invoke(app, ["--root-dir", str(root), "preflight"])


# ------------------------------------------- preflight: present and NOT JUDGED

def test_preflight_passes_with_a_static_key_and_is_never_green_over_it(cloud, monkeypatch):
    """From tests/test_justfile_contract.py's static-keys case: a session
    present with no readable expiry passes, and the closing line says NOT
    JUDGED, never "every session present"; the key's value never shows."""
    secret = "not-a-real-key-t022c"
    monkeypatch.setenv(cloud_double.KEY_ENV, secret)
    run = cloud()
    result = _preflight(run.config_root)
    assert result.exit_code == 0, result.output
    assert f"session: {RUNTIME} " in result.output and cloud_double.KEY_ENV in result.output
    # keys are present and NOT JUDGED, never "every session present"
    assert "every session present" not in result.output and "NOT JUDGED" in result.output
    assert secret not in result.output


def test_preflight_is_green_only_over_a_session_judged_by_its_expiry(cloud, monkeypatch):
    """The other side of the rule: the same runtime on a login profile whose
    expiry is read, and far off, closes with "every session present"."""
    monkeypatch.delenv(cloud_double.KEY_ENV, raising=False)
    run = cloud(lambda root: _runtime(root, credentials={"profile": PROFILE}))
    cloud_double.account().sessions[PROFILE] = cloud_double.Session(
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=600))
    result = _preflight(run.config_root)
    assert result.exit_code == 0, result.output
    assert "every session present" in result.output and "NOT JUDGED" not in result.output


# -------------------------------------- an alpine image through the OS hooks

def _says_only_apk(lines: list[str]) -> None:
    commands = [line for line in lines if not line.startswith("#")]
    wrong = [line for line in commands if OTHER_MANAGERS.search(line)]
    assert wrong == [], f"an alpine bake would run another family's package manager: {wrong}"


def test_an_alpine_image_bakes_the_cloud_storages_and_session_agent_through_the_hooks(cloud):
    """From tests/test_os_types.py's alpine proof: what a cloud runtime's
    plugins would bake for an alpine base image. The posix group's and the
    disk's prerequisites install nothing (no manager at all); the bucket's
    prerequisite and the runtime's session agent are apk's lines, asked of
    the OS type's hooks. Nothing says yum, dnf, apt, dpkg or rpm."""
    ctx = cloud().ctx
    alpine = os_type_for_family("alpine")
    posix = ctx.group_builders["posix-local"]
    disk, bucket = ctx.storage_builders[DISK], ctx.storage_builders[BUCKET]
    for b in (posix, disk):
        lines = b.base_image_prerequisites("alpine") + b.verify_commands("alpine")
        _says_only_apk(lines)
        assert not any("apk" in line for line in lines), "nothing to install: no package line at all"
    bucket_lines = bucket.base_image_prerequisites("alpine")
    assert any(alpine.package_install_command([cloud_double.CLI]) in line for line in bucket_lines), bucket_lines
    assert any("apk add --no-cache" in line for line in bucket_lines), bucket_lines
    _says_only_apk(bucket_lines + bucket.verify_commands("alpine"))
    # the runtime's session agent, baked per family through the same hooks
    rtb = ctx.runtime_builders[RUNTIME]
    agent = rtb.session_agent_commands("alpine")
    assert any("apk add --no-cache" in line for line in agent), agent
    assert alpine.service_enable_command(f"{cloud_double.SESSION}-agent") in agent
    _says_only_apk(agent + rtb.session_verify_commands("alpine"))
