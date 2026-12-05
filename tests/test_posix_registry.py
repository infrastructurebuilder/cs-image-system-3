# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""One name, one machine, for a POSIX group (spec 010, story 4).

The POSIX identity keeps its server registry in the configuration's own
records (``meta-state/servers.yaml``); the core asks it what it asks
Okta's. An applying run registers each launched machine from the
runtime's own report of it; a launching run refuses a second machine
under a registered name, two entries under a launched one, and a registry
it cannot read. A dry run asks nothing and writes nothing.

Story 6 (aliases recorded in the entry, the names the state query
reports, ``verify login``'s registration check) is proven where those
behaviours always were: ``test_provider_aliases.py``,
``test_canonical_names.py``, ``test_alias_pool.py`` and
``test_login_proof.py``, re-hosted on this registry.

Over a fixture copy on the docker family (specification 007): its
subject is the fixture's container ``container-test`` (on
``docker-fixture``, by ``tofu-docker``), whose image ``imgfile-container``
is POSIX-owned (``pxgroup`` on ``posix-local``); the copy leaves out the
AWS family's instances and declares a second container of the same image,
``container-peer``. The runtime's report of the machine is stubbed:
nothing here reaches a network or a daemon. The world is defined here and
used by the other files that prove the registry's rules on docker
(``test_alias_pool``, ``test_canonical_names``, ``test_hostname_claims``,
``test_provider_aliases``).
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.base import launch_params as lp
from cs_image_system.contract.lifecycles import Lifecycle
from tests.harness import DOCKER_INSTANCE, FixtureRun, copy_config, declare_container
from tests.posix_world import GROUP, IDENTITY, MACHINE, answer_identity, seed_servers

# ------------------------------------------------------------ the docker world

#: the subject, its first canonical name, and a second container of the same POSIX-owned image
SUBJECT, HOSTNAME, PEER = DOCKER_INSTANCE, f"{DOCKER_INSTANCE}-001", "container-peer"
#: the AWS family's instances, which the docker world's copy leaves out
AWS_INSTANCES = {"test", "test2"}


def docker_copy(tmp_path: Path, ephemeral: bool = False) -> Path:
    """A fixture copy on docker alone: the AWS family's instances left out,
    ``PEER`` declared beside ``SUBJECT``, and ``SUBJECT`` ephemeral when
    asked."""
    root = copy_config(tmp_path)
    path = root / "instances" / "instances.yaml"
    data = yaml.safe_load(path.read_text())
    data["instances"] = [i for i in data["instances"] if i["name"] not in AWS_INSTANCES]
    if ephemeral:
        next(i for i in data["instances"] if i["name"] == SUBJECT)["ephemeral"] = True
    path.write_text(yaml.safe_dump(data, sort_keys=False))
    declare_container(root, PEER)
    return root


def docker_world(tmp_path: Path, monkeypatch, *, dry_run: bool = False, servers: Any = None,
                 answer: dict[str, str] | None = MACHINE, undeclare: list[str] | None = None,
                 ephemeral: bool = False) -> tuple[FixtureRun, list[str]]:
    """The run over ``docker_copy`` with applies on, and the list of
    instances the runtime was asked about. ``servers``: the entries to
    record first (``seed_servers``); ``answer``: the runtime's report of
    ``SUBJECT``'s machine; ``undeclare``: instances this run leaves out of
    the tree, as `--undeclare` does."""
    root = docker_copy(tmp_path, ephemeral)
    if servers is not None:
        seed_servers(root, servers)
    run = FixtureRun(tmp_path, monkeypatch, dry_run=dry_run, config_root=root, undeclare=undeclare)
    asked = answer_identity(run, monkeypatch, {SUBJECT: answer})
    run.ctx.config["apply_instances"] = True
    return run, asked


def launched(run: FixtureRun, launched_run: str = "run-before", hostname: str = HOSTNAME) -> None:
    """Record ``SUBJECT`` as launched under ``hostname`` in ``GROUP``."""
    ms = run.ctx.meta_state
    rec = dict(ms.launch_params().get(SUBJECT) or {})
    rec.update({"hostname": hostname, "group": GROUP, "launched": True, "launched_run": launched_run})
    ms.record_launch_params(SUBJECT, rec)


def entry(**over: Any) -> dict[str, Any]:
    """A registry entry for ``SUBJECT``'s machine, with ``over`` changed."""
    return {"id": "i-0abc", "hostname": HOSTNAME, "address": "10.0.0.5", "canonical_name": HOSTNAME,
            "alt_names": [], "instance_id": "i-0abc", "instance": SUBJECT, "registered_run": "run-before", **over}

# ------------------------------------------------------------ story 4: one name, one machine


@pytest.fixture
def cleanup():
    runs: list[FixtureRun] = []
    yield runs
    for run in runs:
        run.restore_cwd()


def test_an_applying_run_registers_the_machine_it_launched(tmp_path, monkeypatch, cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch)
    cleanup.append(run)
    launched(run, launched_run=str(run.ctx.run_id))
    lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)
    gb = run.ctx.group_builders[IDENTITY]
    assert gb.keeps_recorded_registry() and gb.can_query_servers()
    assert gb.registered_servers(GROUP) == [entry(registered_run=str(run.ctx.run_id))]


def test_a_machine_launched_before_the_registry_is_registered_by_the_first_applying_run(tmp_path, monkeypatch,
                                                                                         cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch)
    cleanup.append(run)
    launched(run, launched_run="run-before")
    lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)
    [own] = run.ctx.meta_state.registered_servers(IDENTITY, GROUP) or []
    assert own["id"] == "i-0abc" and own["hostname"] == HOSTNAME
    path = run.meta_state / "servers.yaml"
    before = path.read_text()
    lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)          # a second run changes nothing
    assert path.read_text() == before


def test_a_launch_that_never_came_up_registers_nothing(tmp_path, monkeypatch, cleanup):
    run, asked = docker_world(tmp_path, monkeypatch, answer=None)
    cleanup.append(run)
    launched(run)
    lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert asked == [SUBJECT] and run.ctx.meta_state.registered_servers(IDENTITY, GROUP) == []


def test_a_second_unlaunched_machine_under_a_registered_name_is_refused_naming_the_entry(tmp_path, monkeypatch,
                                                                                          cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch, servers=[entry()])
    cleanup.append(run)
    errors = lp.validate_claimed_hostnames(run.ctx, [Lifecycle.INSTANCE_IMAGE])
    assert len(errors) == 1 and f"instance '{SUBJECT}'" in errors[0] and "i-0abc at 10.0.0.5" in errors[0]


def test_two_entries_under_a_launched_name_are_refused_naming_both(tmp_path, monkeypatch, cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch, servers=[entry(), entry(id="i-0def", instance_id="i-0def",
                                                                               address="10.0.0.6")])
    cleanup.append(run)
    launched(run)
    errors = lp.validate_claimed_hostnames(run.ctx, [Lifecycle.INSTANCE_IMAGE])
    assert len(errors) == 1 and "i-0abc at 10.0.0.5" in errors[0] and "i-0def at 10.0.0.6" in errors[0]


def test_an_unreadable_registry_is_refused_as_unable_to_check(tmp_path, monkeypatch, cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch, servers="servers: [unclosed\n")
    cleanup.append(run)
    assert run.ctx.group_builders[IDENTITY].registered_servers(GROUP) is None
    errors = lp.validate_claimed_hostnames(run.ctx, [Lifecycle.INSTANCE_IMAGE])
    # every POSIX-owned instance is refused: the subject, and the second container of its image
    assert sorted(e.split("'")[1] for e in errors) == sorted([SUBJECT, PEER])
    assert all("could not check" in e for e in errors)


def test_a_dry_run_asks_nothing_and_writes_nothing(tmp_path, monkeypatch, cleanup):
    run, asked = docker_world(tmp_path, monkeypatch, dry_run=True, servers=[entry()])
    cleanup.append(run)
    launched(run)
    before = (run.meta_state / "servers.yaml").read_text()
    assert lp.validate_claimed_hostnames(run.ctx, [Lifecycle.INSTANCE_IMAGE]) == []
    lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert asked == []
    assert (run.meta_state / "servers.yaml").read_text() == before


# ------------------------------------------- story 5: a decommission leaves nothing behind

def test_a_decommission_retires_every_entry_under_the_name_and_says_how_many(tmp_path, monkeypatch, cleanup,
                                                                              caplog):
    other = entry(id="i-0zzz", instance_id="i-0zzz", hostname=f"{PEER}-001", canonical_name=f"{PEER}-001",
                  instance=PEER)
    run, _asked = docker_world(tmp_path, monkeypatch, undeclare=[f"instance:{SUBJECT}"],
                               servers=[entry(), entry(id="i-0def", instance_id="i-0def"), other])
    cleanup.append(run)
    launched(run)
    with caplog.at_level("INFO"):
        lp.forget_decommissioned(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert run.ctx.meta_state.registered_servers(IDENTITY, GROUP) == [other]
    assert SUBJECT not in run.ctx.meta_state.launch_params()
    [said] = [r.message for r in caplog.records if f"retired 2 registration(s) of '{HOSTNAME}'" in r.message]
    assert "i-0abc" in said and "i-0def" in said                       # each entry retired is named


def test_a_retirement_that_fails_is_said_with_its_remedy_and_the_decommission_stands(tmp_path, monkeypatch,
                                                                                    cleanup, caplog):
    run, _asked = docker_world(tmp_path, monkeypatch, undeclare=[f"instance:{SUBJECT}"], servers=[entry()])
    cleanup.append(run)
    launched(run)
    (run.meta_state / "servers.yaml").write_text("servers: [unclosed\n")      # unreadable from here on
    with caplog.at_level("INFO"):
        lp.forget_decommissioned(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert SUBJECT not in run.ctx.meta_state.launch_params()
    [said] = [r.message for r in caplog.records if "NOT retired" in r.message]
    assert HOSTNAME in said and "meta-state/servers.yaml" in said


def test_a_replacement_leaves_one_entry_the_new_machines(tmp_path, monkeypatch, cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch, servers=[entry(id="i-0old", instance_id="i-0old")],
                               answer={"instance_id": "i-0new", "provider_hostname": "ip-10-0-0-7",
                                       "address": "10.0.0.7"})
    cleanup.append(run)
    ctx, ms = run.ctx, run.ctx.meta_state
    launched(run)
    ms.open_generation(SUBJECT, kind="durable", run_id="r", how="observed",
                       launch_params={"hostname": HOSTNAME}, identity={"instance_id": "i-0old"})
    monkeypatch.setattr(lp, "will_replace", lambda c, i: True)
    instance = next(i for i in ctx.instances if i.get_name() == SUBJECT)
    params = lp.compute_launch_params(ctx, instance)
    assert params["hostname"] == f"{SUBJECT}-002" and params["group"] == GROUP
    ms.record_launch_params(SUBJECT, {**params, "launched": False})
    lp.mark_launched(ctx, Lifecycle.INSTANCE_IMAGE)
    lp.register_launched_servers(ctx, Lifecycle.INSTANCE_IMAGE)
    [own] = ms.registered_servers(IDENTITY, GROUP) or []
    assert own["id"] == "i-0new" and own["hostname"] == f"{SUBJECT}-002"


def test_an_ephemeral_teardown_retires_its_registration(tmp_path, monkeypatch, cleanup):
    run, _asked = docker_world(tmp_path, monkeypatch, ephemeral=True, servers=[entry()])
    cleanup.append(run)
    launched(run)
    lp.forget_ephemerals(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert run.ctx.meta_state.registered_servers(IDENTITY, GROUP) == []
    assert SUBJECT not in run.ctx.meta_state.launch_params()


def test_a_decommission_leaves_the_recorded_ids_as_they_were(tmp_path, monkeypatch, cleanup):
    from cs_image_system.engine.commands.run_lifecycles import settle_ids
    from cs_image_system.engine.commands.validate import check_posix_ids
    run, _asked = docker_world(tmp_path, monkeypatch, undeclare=[f"instance:{SUBJECT}"], servers=[entry()])
    cleanup.append(run)
    settle_ids(run.ctx, record=True)
    before = (run.meta_state / "ids.yaml").read_text()
    launched(run)
    lp.forget_decommissioned(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert run.ctx.meta_state.registered_servers(IDENTITY, GROUP) == []
    assert (run.meta_state / "ids.yaml").read_text() == before
    assert check_posix_ids(run.ctx) == []


# ------------------------------------------- convergence (T057): a stale entry is noted

def test_the_state_query_notes_an_entry_whose_machine_the_runtime_no_longer_reports(tmp_path, monkeypatch,
                                                                                     cleanup):
    from cs_image_system.engine import state_query as sq
    ghost = entry(id="i-0gone", instance_id="i-0gone", hostname="ghost-001", canonical_name="ghost-001",
                  instance="ghost")
    run, _asked = docker_world(tmp_path, monkeypatch, servers=[entry(), ghost], answer=None)
    cleanup.append(run)
    launched(run)
    notes = [n for n in sq.query_state(run.ctx).notes if "is stale" in n]
    assert len(notes) == 2
    assert any("i-0abc" in n and "reports no machine" in n for n in notes)
    assert any("i-0gone" in n and "no longer declared" in n for n in notes)


def test_a_registered_machine_the_runtime_reports_is_not_stale(tmp_path, monkeypatch, cleanup):
    from cs_image_system.engine import state_query as sq
    run, _asked = docker_world(tmp_path, monkeypatch, servers=[entry()])
    cleanup.append(run)
    launched(run)
    assert [n for n in sq.query_state(run.ctx).notes if "is stale" in n] == []


def test_a_runtime_that_cannot_report_its_machine_is_said_loudly_and_registers_nothing(tmp_path, monkeypatch,
                                                                                      cleanup, caplog):
    run, _asked = docker_world(tmp_path, monkeypatch)
    cleanup.append(run)
    for rtb in {type(b) for b in run.ctx.runtime_builders.values()}:
        monkeypatch.setattr(rtb, "can_query_instance_identity", lambda self: False)
    launched(run)
    with caplog.at_level("WARNING"):
        lp.register_launched_servers(run.ctx, Lifecycle.INSTANCE_IMAGE)
    assert run.ctx.meta_state.registered_servers(IDENTITY, GROUP) == []
    assert any("NOT registered" in r.message and r.levelname == "WARNING" for r in caplog.records)
