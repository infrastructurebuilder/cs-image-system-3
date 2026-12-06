# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Credentials and session lifetimes, proven on the cloud double with no
provider installed (specification 007, moved from the shared suite, where
they were proven through AWS):

* a runtime whose credentials class has fields of its own gets them from
  its declaration, as a mapping, through the converter a run uses, and an
  unset field is left out rather than passed as None
  (``tests/test_credentials.py``);
* the preflight reads each runtime's session (never a value) and reports it
  against the expected run length: one line per credential SOURCE naming
  every runtime that uses it, the default window, the operator's own window,
  EXPIRED; and an expired session does not stop the load, so the loaded
  tree -- an overlay's ``preflight.expected_run_minutes`` with it -- reports
  it (``tests/test_run_scoping.py``).

The cloud double reads a declared ``credentials.profile`` from its
account's login cache (``cloud_double.account().sessions``); the core
fixture's copy gives ``aloft`` that profile and declares a second runtime of
the double, ``aloft-2``, on the same one.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.engine.commands.preflight import session_lines, session_readiness
from cs_image_system.engine.loader import installed_registry
from cs_image_system.engine.orchestrator import PydanticConverter
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
RUNTIME, RUNTIME_2, PROFILE = "aloft", "aloft-2", "double-profile"
CFG = Path("cfg") / "cloud-double.yml"
#: a static key set beside the profile: the profile is what is read, and no value is ever shown
SECRET = "SECRET-NEVER-PRINTED"

Mutation = Callable[[Path], None]


def _on_one_profile(root: Path) -> None:
    """``aloft`` reads its session from ``PROFILE``, and a second runtime of
    the double, ``aloft-2``, uses the same profile."""
    path = root / CFG
    doc = yaml.safe_load(path.read_text())
    first = next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME)
    first["credentials"] = {"profile": PROFILE}
    doc["runtime_builders"].append({**first, "name": RUNTIME_2, "description": "a second runtime on one profile"})
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


@pytest.fixture
def cloud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(mutate=None)``: a fresh copy of the core fixture, changed by
    ``mutate``, loaded with both doubles registered (a fresh account)."""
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


# -------------------------------------------------------------- the credentials

def _converter() -> PydanticConverter:
    """A converter over a registry of the call's own, the installed plugins
    loaded into it, as ``tests/test_credentials.py`` makes it."""
    return PydanticConverter(installed_registry())


def _entry(name: str) -> dict[str, Any]:
    """One entry of the double's runtime; each test names its own."""
    return {"name": name, "type": cloud_double.CLOUD, "region": "double-east", "default_machine_type": "medium"}


def test_declared_credentials_reach_the_model_and_convert_to_a_mapping():
    m = _converter().structure({**_entry("cred-a"), "credentials": {"profile": PROFILE}},
                               cloud_double.CloudDoubleModel)
    assert m.credentials.profile == PROFILE
    # every consumer wants a mapping (a client's keyword arguments, a --profile flag)
    assert m.get_credentials() == {"profile": PROFILE}


def test_unset_fields_are_omitted_rather_than_passed_as_none():
    """A client library must not receive key_env=None."""
    m = _converter().structure({**_entry("cred-c"), "credentials": {"profile": PROFILE}},
                               cloud_double.CloudDoubleModel)
    assert m.get_credentials() == {"profile": PROFILE}
    assert "key_env" not in m.get_credentials()


# ------------------------------------------------------------ session lifetimes

def test_preflight_lines_flag_a_session_shorter_than_the_expected_run(cloud, monkeypatch):
    run = cloud(_on_one_profile)
    now = datetime.now(timezone.utc)
    account = cloud_double.account()
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=12))
    monkeypatch.setenv(cloud_double.KEY_ENV, SECRET)
    lines, blocking = session_lines(run.ctx, now)
    line = next(ln for ln in lines if RUNTIME in ln and f"({cloud_double.CLOUD}, profile {PROFILE})" in ln)
    assert "12 min" in line and "SHORTER" in line
    assert blocking == [line]                                    # one line per SOURCE, default window 30 min
    assert line.startswith(f"session: {RUNTIME}, {RUNTIME_2}")   # every runtime on that profile
    run.ctx.config["preflight"] = {"expected_run_minutes": 10}   # the operator's own window
    _, blocking = session_lines(run.ctx, now)
    assert blocking == []
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now - timedelta(minutes=1))
    _, blocking = session_lines(run.ctx, now)
    assert blocking and "EXPIRED" in blocking[0]
    assert not any(SECRET in ln for ln in lines)


def test_a_state_backend_on_the_runtimes_profile_joins_their_session_line(cloud, monkeypatch):
    """A state backend whose session is the runtimes' own (the same source)
    is one line with them, the line naming the backend beside the runtimes:
    three runtimes and two backends on one profile are one session (the AWS
    runtimes and their s3 backends proved this before; spec 007)."""
    from cs_image_system.local_state_plugin.local_state_builder import LocalStateBuilder
    run = cloud(_on_one_profile)
    now = datetime.now(timezone.utc)
    cloud_double.account().sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=12))

    def on_the_profile(cls, settings, executables, runtime_classes=None):
        return cloud_double.CloudDouble.session_status({"credentials": {"profile": PROFILE}}, executables)
    monkeypatch.setattr(LocalStateBuilder, "session_status", classmethod(on_the_profile))
    lines, blocking = session_lines(run.ctx, now)
    (line,) = [ln for ln in lines if f"profile {PROFILE}" in ln]                 # one line for the source ...
    assert RUNTIME in line and RUNTIME_2 in line and "state local-dev" in line   # ... the runtimes AND the backend
    assert "local" in line and cloud_double.CLOUD in line
    assert blocking == [line] and "SHORTER" in line


def test_an_expired_session_does_not_stop_the_load_and_the_loaded_tree_reports_it(cloud, tmp_path):
    """The load reaches no cloud, so the sessions are read over the LOADED
    configuration -- an expired one included -- and an overlay's
    `preflight.expected_run_minutes` counts because the overlay was loaded
    with the tree."""
    root = cloud(_on_one_profile).config_root
    now = datetime.now(timezone.utc)
    account = cloud_double.account()
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now - timedelta(minutes=5))
    ctx = kit.load_context(root)                                 # loads: nothing asked the cloud
    lines, _, expired, blocking, _ = session_readiness(ctx, now)
    assert any(ln.startswith(f"session: {RUNTIME}, {RUNTIME_2}") and "EXPIRED" in ln for ln in lines)
    assert expired and expired == blocking[:1]
    overlay = tmp_path / "pre.yaml"
    overlay.write_text("config:\n  preflight:\n    expected_run_minutes: 100000\n")
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(hours=8))
    lines, _, expired, blocking, _ = session_readiness(kit.load_context(root, overlays=[overlay]), now)
    assert not expired and blocking and "SHORTER" in blocking[0] and "100000 min" in blocking[0]
