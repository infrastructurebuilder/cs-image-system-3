# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What the cloud double answers beyond the ten rows of research R6, so
the core's rules a cloud runtime shows stay proven with no provider
installed (specification 007):

* its session: a login profile read with its expiry (fixed or renewing),
  absent, or a static key whose lapse nothing can read (NOT JUDGED);
* its credentials: a class of its own with optional fields, an unknown
  key refused where it stands, unset fields left out;
* a third storage root, a many-attach share whose launch variable comes
  after the disk's in declaration order;
* its own part of the image-source catalog, and no local stand-in.
"""
from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pydantic
import pytest
import yaml

from cs_image_system.base import launch_params
from cs_image_system.base.image_sources import packaged_default_entries, stand_in_runtime_type
from cs_image_system.engine import ansible_launch
from cs_image_system.engine.commands import preflight
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
RUNTIME, PROFILE = "aloft", "double-profile"
CFG = Path("cfg") / "cloud-double.yml"
STORAGES = Path("storages") / "cloud-double.yaml"
INSTANCES = Path("instances") / "cloud-double.yaml"
SHARE_BUILDER, SHARE = "aloft-share", "aloft_share"

Mutation = Callable[[Path], None]


def _edit(root: Path, rel: Path, fn: Callable[[Any], Any]) -> None:
    path = root / rel
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _runtime(root: Path, **fields: Any) -> None:
    _edit(root, CFG, lambda doc: next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME).update(fields))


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


def _mine(lines: list[str]) -> list[str]:
    return [ln for ln in lines if f"session: {RUNTIME} " in ln]


# ------------------------------------------------------------------ the session

def test_a_runtime_that_declares_no_session_says_nothing(cloud, monkeypatch):
    monkeypatch.delenv(cloud_double.KEY_ENV, raising=False)
    lines, *_ = preflight.session_readiness(cloud().ctx)
    assert _mine(lines) == []


def test_a_profiles_session_is_judged_by_its_expiry_and_an_absent_one_names_its_renewal(cloud):
    run = cloud(lambda root: _runtime(root, credentials={"profile": PROFILE}))
    now = datetime.now(timezone.utc)
    account = cloud_double.account()
    renew = cloud_double.RENEW.format(profile=PROFILE)

    lines, absent, expired, blocking, unjudged = preflight.session_readiness(run.ctx, now)
    assert _mine(absent) and _mine(absent) == _mine(lines) and renew in _mine(absent)[0]

    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=600))
    lines, absent, expired, blocking, unjudged = preflight.session_readiness(run.ctx, now)
    assert _mine(lines) and not (_mine(absent) or _mine(expired) or _mine(blocking) or _mine(unjudged))
    assert preflight.session_minutes_left(run.ctx, now) == pytest.approx(600)

    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=5))
    lines, absent, expired, blocking, unjudged = preflight.session_readiness(run.ctx, now)
    assert _mine(blocking) == _mine(lines) and not _mine(expired)        # shorter than the expected run

    account.sessions[PROFILE] = cloud_double.Session(expires_at=now - timedelta(minutes=1))
    lines, absent, expired, blocking, unjudged = preflight.session_readiness(run.ctx, now)
    assert _mine(expired) == _mine(lines) and renew in _mine(expired)[0]
    assert preflight.session_minutes_left(run.ctx, now) == pytest.approx(-1)

    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=5), renews=True)
    lines, absent, expired, blocking, unjudged = preflight.session_readiness(run.ctx, now)
    assert _mine(lines) and not (_mine(blocking) or _mine(unjudged))  # a renewing token never blocks


def test_a_static_key_is_present_never_judged_and_never_shown(cloud, monkeypatch):
    secret = "not-a-real-key-0123"
    monkeypatch.setenv(cloud_double.KEY_ENV, secret)
    lines, absent, expired, blocking, unjudged = preflight.session_readiness(cloud().ctx)
    assert _mine(unjudged) and _mine(unjudged) == _mine(lines) and not _mine(absent)
    assert preflight.NOT_JUDGED in _mine(lines)[0] and cloud_double.KEY_ENV in _mine(lines)[0]
    assert not any(secret in ln for ln in lines)
    assert cloud_double.KEY_ENV_PREFIX in preflight.credential_environment_prefixes(
        None, [cloud_double.CloudDouble])

    other = cloud(lambda root: _runtime(root, credentials={"key_env": "DOUBLE_CLOUD_OTHER"}))
    assert _mine(preflight.session_readiness(other.ctx)[0]) == []    # the declared variable is unset
    monkeypatch.setenv("DOUBLE_CLOUD_OTHER", secret)
    assert _mine(preflight.session_readiness(other.ctx)[4])


# -------------------------------------------------------------- the credentials

def _model(**credentials: Any) -> cloud_double.CloudDoubleModel:
    data: dict[str, Any] = {"name": "c", "type_": cloud_double.CLOUD, "region": "double-east",
                            "default_machine_type": "medium", "credentials": credentials}
    return cloud_double.CloudDoubleModel(**data)


def test_declared_credentials_reach_the_model_and_unset_fields_are_left_out(cloud):
    model = _model(profile=PROFILE)
    assert type(model.credentials) is cloud_double.CloudDoubleCredentials
    assert model.credentials.profile == PROFILE and model.get_credentials() == {"profile": PROFILE}
    assert not _model().credentials and _model().get_credentials() == {}
    loaded = cloud(lambda root: _runtime(root, credentials={"profile": PROFILE})).ctx.runtime_builders[RUNTIME]
    assert loaded.model.get_credentials() == {"profile": PROFILE}


def test_an_unknown_key_inside_credentials_is_refused_where_it_stands():
    with pytest.raises(pydantic.ValidationError) as exc:
        _model(profle=PROFILE)
    assert [e["loc"] for e in exc.value.errors()] == [("credentials", "profle")]


# ------------------------------------------------------------------- the share

def _declare_share(root: Path) -> None:
    _edit(root, CFG, lambda doc: doc["storage_builders"].append(
        {"name": SHARE_BUILDER, "type": roots_testing.SHARE, "runtime": RUNTIME, "executable": "tofu"}))
    _edit(root, CFG, lambda doc: doc["os_builders"][0]["storage_types"].append("share"))
    _edit(root, STORAGES, lambda doc: doc["storages"].append(
        {"name": SHARE, "type": SHARE_BUILDER, "runtime": RUNTIME, "mount_point": "/mnt/share",
         "groups": ["pxgroup"]}))
    _edit(root, INSTANCES, lambda doc: doc["instances"][0]["storages"].append(
        {"name": SHARE, "mount_point": "/mnt/share"}))


def test_a_share_names_its_launch_variable_after_the_disks_in_declaration_order(cloud):
    run = cloud(_declare_share)
    token = launch_params.ENROLLMENT_TOKEN_VARIABLE
    assert launch_params.launch_variables(run.ctx) == ("group_gid", "disk", "share", token)
    assert ansible_launch.extra_vars(run.ctx) == launch_params.launch_variables(run.ctx)
    assert launch_params.launch_variables(cloud().ctx) == ("group_gid", "disk", token)   # the fixture: the disk's


def test_a_share_is_bound_at_launch_through_its_groups_access_point_and_baked_where_declared(cloud):
    run = cloud(_declare_share)
    summary = run.run(["base-image", "instance-image"], apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    root = "\n".join(p.read_text() for p in sorted((run.generated / "instance-image" / "aloft-roots").rglob("*.tf")))
    assert f'data.terraform_remote_state.aloft_share.outputs.storage_{SHARE}.share_id' in root
    assert f'data.terraform_remote_state.aloft_share.outputs.storage_{SHARE}.access_point_ids["pxgroup"]' in root
    builder = run.ctx.storage_builders[SHARE_BUILDER]
    assert builder.attachment_cardinality() == "many" and builder.is_posix() and not builder.is_zonal()
    base = "\n".join(p.read_text() for p in sorted((run.generated / "base-image" / "pckr-aloft").rglob("*.pkr.hcl")))
    for line in [*builder.base_image_prerequisites("alma-linux"), *builder.verify_commands("alma-linux")]:
        assert line in base, line


def test_a_shares_lookup_reads_its_own_share_and_leaves_another_configurations_alone(cloud):
    run = cloud(_declare_share)
    builder = run.ctx.storage_builders[SHARE_BUILDER]
    account = roots_testing.roots_account()
    assert builder.query_state()[SHARE]["present"] is False
    account.shares[SHARE] = {"tags": {}}
    assert builder.query_state()[SHARE]["present"] is True
    assert builder.retag_storage(next(s for s in run.ctx.storages if s.get_name() == SHARE), {"csis_config": "x"})
    account.shares[SHARE]["tags"] = {"csis_config": "another-configuration"}
    theirs = builder.query_state()[SHARE]
    assert theirs["present"] is False and theirs["elsewhere"] == "another-configuration"


# ------------------------------------------------------- the image-source catalog

def test_the_cloud_double_ships_its_own_catalog_part_and_is_no_stand_in():
    classes = {cloud_double.CLOUD: cloud_double.CloudDouble}
    assert stand_in_runtime_type(classes) is None
    entries = packaged_default_entries(classes)
    assert entries and {rt for e in entries for rt in e.runtime_types()} == {cloud_double.CLOUD}
    alma = next(e for e in entries if e.family == "alma-linux")
    assert alma.effective_family() == "rhel"
    block = alma.block(cloud_double.CLOUD)
    assert block is not None and block.name == cloud_double.BASE_IMAGE
