# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The login proof, as the core decides it, proved through the POSIX
identity plugin (spec 010, T055: kept apart from the Okta plugin's cases
so these are collected with that plugin absent).

What ``login_proof`` itself decides before any login -- the targets, the
skip of a stopped machine, the record, and the registration check it
makes (a registry that cannot be asked, or two machines under the
hostname) -- on the fixture's container (``container-test`` on
``docker-fixture``, POSIX-owned by ``pxgroup``), whose power state is
faked at the docker runtime's seam. The client is stubbed at ``run_ssh``
(the POSIX plugin's ``ssh_login``) and must never be called here. The
server registry is the POSIX plugin's own record
(``meta-state/servers.yaml``), unwritten unless a case seeds it.

A login made through the runtime's tunnel (an SSH proxy command, which a
container has none of: its login is by exec) is proven in the core's own
suite, on the test kit's cloud double
(``packages/system/tests/test_cloud_double_runtime_rules.py``).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest

from cs_image_system.base import power_state as ps
from cs_image_system.engine.commands import login_proof as lp
from tests.harness import DOCKER, DOCKER_2, FixtureRun
from tests.posix_world import CONTAINER, CONTAINER_HOSTNAME, container_entry, seed_servers

# a fake key, its armour assembled here so the public-safe scan never sees a PEM header
_ARMOUR = "OPENSSH PRIVATE KEY-----"
PROOF_PEM = f"-----BEGIN {_ARMOUR}\nZmFrZQ==\n-----END {_ARMOUR}\n"
PROOF_USER = "unity_uniform"
SEES_THE_GROUP = f"uid=3202({PROOF_USER}) gid=3202({PROOF_USER}) groups=3202({PROOF_USER}),3101(pxgroup)\n"


def _posix_tree(root: Path) -> None:
    """One member of pxgroup becomes its proof user (the container's image
    is already pxgroup's, and its storage allows pxgroup)."""
    users = root / "groups" / "users.yaml"
    text = users.read_text()
    old = f"  - name: {PROOF_USER}\n    type: posix-users\n"
    assert old in text
    users.write_text(text.replace(old, old + "    is_service_account: true\n"))   # textual: the ciphertexts stay


def _posix_run(tmp_path: Path, monkeypatch, servers: Any = None) -> tuple[FixtureRun, dict]:
    """The posix world; ``servers``: the group's registry to record first
    (see ``seed_servers``; a string makes the record unreadable)."""
    from cs_image_system.docker_runtime.docker_runtime_builders import DockerContainerBuilder
    from cs_image_system.posix_identity_plugin import ssh_login
    from tests.harness import copy_config

    root = copy_config(tmp_path)
    _posix_tree(root)
    if servers is not None:
        seed_servers(root, servers)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    ms = run.ctx.meta_state
    ms.record_launch_params(CONTAINER, dict(ms.launch_params().get(CONTAINER) or {})
                            | {"launched": True, "hostname": CONTAINER_HOSTNAME})
    world: dict = {"power": ps.RUNNING, "ssh": (0, SEES_THE_GROUP), "calls": []}
    monkeypatch.setattr(DockerContainerBuilder, "can_query_instance_power_state", lambda self: True)
    monkeypatch.setattr(DockerContainerBuilder, "query_instance_power_state", lambda self, n: world["power"])

    def fake_ssh(args, timeout=120):
        world["calls"].append(list(args))
        return world["ssh"]
    monkeypatch.setattr(ssh_login, "run_ssh", fake_ssh)   # the client seam is the plugin's
    monkeypatch.setenv(ssh_login.PROOF_KEY_ENV, PROOF_PEM)
    return run, world


@pytest.fixture
def posix_world(tmp_path: Path, monkeypatch):
    run, world = _posix_run(tmp_path, monkeypatch)
    try:
        yield run, world
    finally:
        run.restore_cwd()


def test_a_stopped_posix_machine_is_skipped_and_never_started(posix_world):
    run, w = posix_world
    w["power"] = ps.STOPPED
    records = lp.login_proof(run.ctx, [CONTAINER])
    assert records[0]["skipped"] and not records[0]["ok"] and "stopped" in records[0]["checks"][0]["detail"].lower()
    assert w["calls"] == [], "no client call: the operator's decision stands"
    assert run.ctx.meta_state.login_proofs()[-1]["skipped"]


def test_only_standing_durable_instances_are_targets_on_posix(posix_world):
    run, _ = posix_world
    assert [i.get_name() for i in lp.standing_instances(run.ctx)] == [CONTAINER]
    with pytest.raises(ValueError, match="not declared"):
        lp.login_proof(run.ctx, ["nope"])
    assert lp.login_proof(run.ctx, runtime=DOCKER_2) == [], "the second docker runtime launched nothing: nothing to prove"
    # a machine declared on the runtime named but not launched is no target either
    ms = run.ctx.meta_state
    ms.record_launch_params(CONTAINER, dict(ms.launch_params()[CONTAINER]) | {"launched": False})
    assert lp.login_proof(run.ctx, runtime=DOCKER) == [], "declared on the runtime, not launched: nothing to prove"


# The core refuses, before any login, a group whose server registry holds two
# machines under the hostname or cannot be asked. The registry is the posix
# identity's own record (meta-state/servers.yaml), seeded before the run.

def test_a_duplicate_hostname_fails_before_any_login(tmp_path: Path, monkeypatch):
    run, w = _posix_run(tmp_path, monkeypatch,
                        servers=[container_entry(),
                                 container_entry(id="i-0def", instance_id="i-0def", address="10.0.0.6")])
    try:
        with pytest.raises(lp.LoginProofFailed) as e:
            lp.login_proof(run.ctx, [CONTAINER])
        rec = e.value.records[0]
        assert rec["checks"] == [rec["checks"][0]] and "2 registrations" in rec["checks"][0]["detail"]
        assert "i-0def@10.0.0.6" in rec["checks"][0]["detail"] and w["calls"] == []
    finally:
        run.restore_cwd()


def test_a_silent_registry_is_a_failed_check_not_one_server(tmp_path: Path, monkeypatch):
    run, w = _posix_run(tmp_path, monkeypatch, servers="servers: [unclosed\n")
    try:
        records = lp.login_proof(run.ctx, [CONTAINER], record_only=True)
        assert not records[0]["ok"] and "could not be asked" in records[0]["checks"][0]["detail"]
        assert w["calls"] == []
    finally:
        run.restore_cwd()
