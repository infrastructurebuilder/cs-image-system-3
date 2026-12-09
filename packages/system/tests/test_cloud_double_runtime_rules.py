# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The core's runtime rules that only a cloud-shaped runtime shows, proven
on the test kit's cloud double with no provider installed (specification
007, research R6): the shared suite proved them through the AWS runtime,
whose own words stay there.

* **Network facts.** A load asks no cloud about networking: what a
  runtime's networking declaration resolves to is discovered ONLINE (a real
  run, ``validate --online``), recorded in ``meta-state/runtime-facts.yaml``
  and adopted OFFLINE by every load. A ``default`` network nothing records,
  a concrete one never checked, and facts gone stale are validation errors
  naming ``validate --online``; a failing online check is one line, which
  the runtime's plugin may classify with its exit code.
* **Sessions in preflight.** Over a loaded tree, an expired session exits 2;
  a static key is present and NOT JUDGED, never shown, never a green close;
  a credential set but EMPTY exits 2 by name; a tree that cannot load is no
  session verdict. The repository's ``scripts/session-minutes-left`` prints
  the minutes a loaded tree's session has left.
* **The login proof through a runtime's tunnel.** A standing POSIX machine
  is logged into as its group's proof user through the runtime's SSH proxy,
  and the verdict is recorded; a refused login names the client's output.

The core fixture declares the double (runtime ``aloft``, its machine
``aloft-one`` of the pxgroup-owned ``imgfile-aloft``) and no networking;
the network-facts cases declare it in their own copy, beside a second
double runtime (``aloft-west``) whose network is the account's ``default``.

History: moved from the shared suite's ``test_network_facts``,
``test_preflight_sessions``, ``test_preflight_refresh``,
``test_login_proof_posix`` and ``test_posix_identity`` (spec 007, T019).
"""
from __future__ import annotations

import contextlib
import importlib.machinery
import importlib.util
import io
from collections.abc import Callable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import pytest
import yaml
from typer.testing import CliRunner

from cs_image_system.base import network_facts
from cs_image_system.contract.session import LoadFailureReport
from cs_image_system.engine.commands import login_proof as lp
from cs_image_system.engine.commands.run_lifecycles import validate_only
from cs_image_system.system import testing as kit
from cs_image_system.system.cli import app
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
REPO = HERE.parents[2]
MINUTES_SCRIPT = REPO / "scripts" / "session-minutes-left"

RUNTIME, WEST, MACHINE = "aloft", "aloft-west", "aloft-one"
CFG = Path("cfg") / "cloud-double.yml"
FACTS = Path("meta-state") / "runtime-facts.yaml"
PROFILE = "double-profile"
#: the account's network a ``default`` declaration resolves to (a fresh account's)
DEFAULT_NETWORK = cloud_double.Account().default_network
#: ``aloft`` declares a concrete network, two subnets and a security group
NETWORKING = {"network": DEFAULT_NETWORK, "security_groups": ["sg-relay"],
              "subnets": [{"name": "a", "subnet_id": "subnet-a", "is_default": True,
                           "availability_zone": "double-east-a"},
                          {"name": "b", "subnet_id": "subnet-b", "availability_zone": "double-east-a"}]}
#: ``aloft-west`` declares the account's ``default`` network, one subnet and no security group
WEST_RUNTIME = {"name": WEST, "type": cloud_double.CLOUD, "is_default": False,
                "description": "A second cloud-shaped runtime whose network is the account's default",
                "region": "double-west", "state_configuration": "local-dev", "default_machine_type": "medium",
                "networking": {"network": "default",
                               "subnets": [{"name": "b", "subnet_id": "subnet-b", "is_default": True}]}}

# a fake key, its armour assembled here so the public-safe scan never sees a PEM header
_ARMOUR = "OPENSSH PRIVATE KEY-----"
PROOF_PEM = f"-----BEGIN {_ARMOUR}\nZmFrZQ==\n-----END {_ARMOUR}\n"
PROOF_USER = "unity_uniform"
SEES_THE_GROUP = f"uid=3202({PROOF_USER}) gid=3202({PROOF_USER}) groups=3202({PROOF_USER}),3101(pxgroup)\n"

Mutation = Callable[[Path], None]


# ------------------------------------------------------------------ helpers

def _edit(root: Path, rel: Path, fn: Callable[[Any], Any]) -> None:
    path = root / rel
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _runtime(root: Path, name: str = RUNTIME, **fields: Any) -> None:
    _edit(root, CFG, lambda doc: next(r for r in doc["runtime_builders"] if r["name"] == name).update(fields))


def _cloud_runtimes(root: Path) -> set[str]:
    """Every cloud double runtime the tree declares: the runtimes whose
    networking is discovered and recorded (the container double's is not)."""
    doc = yaml.safe_load((root / CFG).read_text())
    return {r["name"] for r in doc["runtime_builders"] if r.get("type") == cloud_double.CLOUD}


def _networked(root: Path) -> None:
    """``aloft`` declares a concrete network; ``aloft-west`` the default one."""
    _runtime(root, networking=NETWORKING)
    _edit(root, CFG, lambda doc: doc["runtime_builders"].append(dict(WEST_RUNTIME)))


def _derived_record(root: Path, checked_at: str = kit.FIXED_CHECKED_AT) -> dict[str, dict[str, Any]]:
    """The record a real run would have written for every cloud double
    runtime the tree declares, derived from the declarations alone: a
    ``default`` network resolves to the account's."""
    doc = yaml.safe_load((root / CFG).read_text())
    record: dict[str, dict[str, Any]] = {}
    for r in doc["runtime_builders"]:
        net = r.get("networking")
        if r.get("type") != cloud_double.CLOUD or not net:
            continue
        network = DEFAULT_NETWORK if net["network"] == "default" else net["network"]
        record[r["name"]] = {"network": network, "subnets": [s["subnet_id"] for s in net.get("subnets") or []],
                             "security_groups": list(net.get("security_groups") or []), "checked_at": checked_at}
    return record


def _record_facts(root: Path) -> Path:
    """Write :func:`_derived_record` as ``meta-state/runtime-facts.yaml``."""
    path = root / FACTS
    path.parent.mkdir(exist_ok=True)
    path.write_text(yaml.safe_dump({"runtimes": _derived_record(root)}))
    return path


def _networked_and_recorded(root: Path) -> None:
    _networked(root)
    _record_facts(root)


def _forbid_discovery(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    """Every online network check raises; the journal says which runtime was asked."""
    calls: list[str] = []

    def forbidden(self):
        calls.append(self.get_name())
        raise AssertionError(f"a load asked the account about {self.get_name()}'s network")
    monkeypatch.setattr(cloud_double.CloudDouble, "network_facts", forbidden)
    return calls


def _errors(ctx) -> list[str]:
    return validate_only(ctx)


def _set_network(root: Path, runtime: str, network: str) -> None:
    _edit(root, CFG, lambda doc: next(r for r in doc["runtime_builders"] if r["name"] == runtime)
          ["networking"].update(network=network))


def _cli(monkeypatch: pytest.MonkeyPatch, root: Path, *args: str, **env: str):
    for var in (cloud_double.KEY_ENV, "TF_VAR_NOS_KEY"):
        monkeypatch.delenv(var, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return CliRunner().invoke(app, ["--root-dir", str(root), *args])


@pytest.fixture
def cloud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(mutate=None, *, dry_run=True)``: a fresh copy of the core
    fixture, changed by ``mutate``, loaded with both doubles registered."""
    runs: list[kit.Run] = []

    def make(mutate: Mutation | None = None, *, dry_run: bool = True) -> kit.Run:
        root = kit.copy_fixture(FIXTURE, tmp_path, f"config-{len(runs)}")
        if mutate is not None:
            mutate(root)
        stubs = () if runs else (double.stub,                      # the doubles are registered once per test
                                 cloud_double.with_roots(roots_testing.cloud_roots))
        run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=stubs, config_root=root, dry_run=dry_run)
        runs.append(run)
        return run
    try:
        yield make
    finally:
        for run in runs:
            run.restore_cwd()


# ------------------------------------------------------ network facts: a load asks nothing

def test_loading_never_reaches_the_account(cloud, monkeypatch):
    run = cloud(_networked_and_recorded)
    calls = _forbid_discovery(monkeypatch)
    ctx = kit.load_context(run.config_root)
    assert calls == []
    # the record was adopted: the `default` network is the recorded one, the concrete one stays
    assert ctx.runtime_builders[WEST].model.networking.network == DEFAULT_NETWORK
    assert ctx.runtime_builders[RUNTIME].model.networking.network == NETWORKING["network"]
    assert ctx.network_facts_problems == []
    assert _errors(ctx) == []
    # a dry run asks nothing either, and leaves the record as it was
    summary = run.run("all", apply=False)
    assert summary.ok, summary.validation_errors or summary.error
    assert calls == []
    assert yaml.safe_load((run.config_root / FACTS).read_text())["runtimes"][WEST]["checked_at"] == \
        kit.FIXED_CHECKED_AT


def test_the_frozen_fixture_loads_with_no_record_and_writes_none(cloud, monkeypatch):
    """`preflight` loads the frozen fixture itself; a load never writes the record."""
    run = cloud(_networked)                                   # declared networking, nothing recorded
    _forbid_discovery(monkeypatch)
    kit.load_context(FIXTURE)
    assert not (FIXTURE / "meta-state").exists()
    ctx = kit.load_context(run.config_root)
    assert not (run.config_root / FACTS).exists()
    assert any("records nothing" in p for p in ctx.network_facts_problems), ctx.network_facts_problems


# ------------------------------- a `default` network with no record fails validate

def test_validate_names_the_online_flag_for_a_default_network_nothing_recorded(cloud, monkeypatch):
    run = cloud(_networked)
    _forbid_discovery(monkeypatch)
    errors = _errors(run.ctx)
    west = [e for e in errors if e.startswith(f"runtime '{WEST}'")]
    assert west, errors
    assert any("`default`" in e and "validate --online" in e for e in west), west
    # a runtime that declares a concrete network is unchecked too: its subnets were never checked
    assert any(e.startswith(f"runtime '{RUNTIME}'") and "subnet-a" in e and "validate --online" in e
               for e in errors), errors
    # the model itself still says `default`: nothing resolved it
    assert run.ctx.runtime_builders[WEST].model.networking.network == "default"


# ------------------------------------- discover writes the record; a later load adopts it

def test_discover_writes_the_record_and_the_next_offline_load_adopts_it(cloud, monkeypatch):
    run = cloud(_networked)
    ctx = run.ctx
    assert _errors(ctx)
    recorded = network_facts.discover(ctx)                   # ONLINE (the double's account answers)
    assert set(recorded) == _cloud_runtimes(run.config_root) == {RUNTIME, WEST}
    assert recorded[WEST]["network"] == DEFAULT_NETWORK and recorded[WEST]["security_groups"] == []
    assert recorded[RUNTIME]["security_groups"] == ["sg-relay"]
    on_disk = yaml.safe_load((run.config_root / FACTS).read_text())
    assert on_disk == {"runtimes": recorded}
    # small and public-safe: the ids the tree declares, never the account's inventory
    assert set(recorded[RUNTIME]) == {"network", "subnets", "security_groups", "checked_at"}
    assert network_facts.adopt(ctx) == [] and ctx.network_facts_problems == []
    # the next load asks nothing and adopts what was recorded
    _forbid_discovery(monkeypatch)
    again = kit.load_context(run.config_root)
    assert again.network_facts_problems == [] and _errors(again) == []
    assert again.runtime_builders[WEST].model.networking.network == DEFAULT_NETWORK


def test_validate_online_discovers_then_validates(cloud):
    run = cloud(_networked)
    assert validate_only(run.ctx)                                  # offline: the record is missing
    assert validate_only(run.ctx, online=True) == []               # online: discovered, recorded, adopted
    assert (run.config_root / FACTS).is_file()


class _Lapsed(Exception):
    """What the double's provider raises for a session that has lapsed."""


def _classify_lapsed(exc: BaseException) -> LoadFailureReport | None:
    if isinstance(exc, _Lapsed):
        return LoadFailureReport("environment", [f"the configuration cannot load: the double's session lapsed "
                                                 f"({type(exc).__name__}): {exc}"], code=2)
    return None


def test_a_failing_online_check_is_one_classified_line_with_its_exit_code(cloud, monkeypatch):
    """The plugin's online failure is the error's cause, its first line names
    the runtime; the plugin classifies a lapsed session into the one line a
    load-time failure gets, with its exit code."""
    run = cloud(_networked_and_recorded)

    def lapsed(self):
        raise _Lapsed(f"the login for {self.get_name()} has lapsed")
    monkeypatch.setattr(cloud_double.CloudDouble, "network_facts", lapsed)
    monkeypatch.setattr(cloud_double.CloudDouble, "classify_failure", classmethod(lambda cls, e: _classify_lapsed(e)))
    with pytest.raises(network_facts.NetworkFactsError) as exc:
        network_facts.discover(run.ctx)
    assert exc.value.runtime == RUNTIME and isinstance(exc.value.__cause__, _Lapsed)
    assert exc.value.lines[0].startswith(f"runtime '{RUNTIME}'")
    # the CLI prints those lines and exits with that code
    result = CliRunner().invoke(app, ["--root-dir", str(run.config_root), "validate", "--online"])
    assert result.exit_code == 2, result.output
    assert "_Lapsed" in result.output and "Traceback" not in result.output


# ------------------------------------------- a real run refreshes the record

def test_a_real_run_discovers_and_refreshes_checked_at(cloud):
    run = cloud(_networked_and_recorded, dry_run=False)
    before = yaml.safe_load((run.config_root / FACTS).read_text())
    assert before["runtimes"][WEST]["checked_at"] == kit.FIXED_CHECKED_AT
    summary = run.run("base-image", apply=False)                 # a REAL run: discovery happens before validation
    assert summary.ok, summary.validation_errors or summary.error
    after = yaml.safe_load((run.config_root / FACTS).read_text())
    assert after["runtimes"][WEST]["checked_at"] != kit.FIXED_CHECKED_AT
    assert after["runtimes"][RUNTIME]["checked_at"] != kit.FIXED_CHECKED_AT       # every cloud runtime's
    assert after["runtimes"][WEST]["network"] == DEFAULT_NETWORK
    assert after["runtimes"][RUNTIME]["subnets"] == before["runtimes"][RUNTIME]["subnets"]
    assert run.ctx.network_facts_problems == []


# ----------------------------------------------- stale facts are a validation error

def test_stale_facts_are_a_validation_error(cloud, monkeypatch):
    run = cloud(_networked_and_recorded)
    _forbid_discovery(monkeypatch)
    data = yaml.safe_load((run.config_root / FACTS).read_text())
    data["runtimes"][RUNTIME]["subnets"].remove("subnet-b")       # declared, never checked
    data["runtimes"][RUNTIME]["security_groups"] = []              # the declared security group neither
    (run.config_root / FACTS).write_text(yaml.safe_dump(data))
    errors = _errors(kit.load_context(run.config_root))
    stale = [e for e in errors if e.startswith(f"runtime '{RUNTIME}'")]
    assert len(stale) == 1, errors
    assert "stale" in stale[0] and "subnet-b" in stale[0] and "sg-relay" in stale[0]
    assert "validate --online" in stale[0]
    assert not [e for e in errors if e.startswith(f"runtime '{WEST}'")]       # covered: adopts silently


def test_a_network_that_changed_since_the_record_is_stale_too(cloud, monkeypatch):
    run = cloud(_networked_and_recorded)
    _forbid_discovery(monkeypatch)
    _set_network(run.config_root, RUNTIME, "net-other")                  # the record checked net-default
    errors = _errors(kit.load_context(run.config_root))
    assert any(e.startswith(f"runtime '{RUNTIME}'") and "stale" in e and "network net-other" in e
               and DEFAULT_NETWORK in e for e in errors), errors


def test_the_record_derived_from_the_tree_is_what_discovery_writes(cloud):
    """The record a test writes for a copy, derived from the tree, covers
    every cloud runtime the tree declares, and is what an online check of
    the double's account records (but when)."""
    run = cloud(_networked)
    written = yaml.safe_load(_record_facts(run.config_root).read_text())["runtimes"]
    assert set(written) == _cloud_runtimes(run.config_root) and {RUNTIME, WEST} <= set(written)
    discovered = network_facts.discover(run.ctx)

    def when_aside(record: dict[str, dict[str, Any]]) -> dict[str, dict[str, Any]]:
        return {name: {k: v for k, v in facts.items() if k != "checked_at"} for name, facts in record.items()}
    assert when_aside(discovered) == when_aside(written)


# ------------------------------------------------------------ preflight over a loaded tree

def test_preflight_loads_the_configuration_offline_and_exits_as_documented(cloud, monkeypatch):
    run = cloud(lambda root: (_networked(root), _runtime(root, credentials={"profile": PROFILE})))
    calls = _forbid_discovery(monkeypatch)
    root = run.config_root
    assert not (root / FACTS).exists()                       # preflight judges sessions, not the record
    account = cloud_double.account()
    now = datetime.now(timezone.utc)
    # the profile's session lapsed a minute ago: EXPIRED, exit 2, by runtime
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now - timedelta(minutes=1))
    result = _cli(monkeypatch, root, "preflight")
    assert result.exit_code == 2, result.output
    assert RUNTIME in result.output
    assert "EXPIRED" in result.output and calls == []
    # the profile renewed, and a static key for the other runtime: present, NOT JUDGED, exit 0,
    # never "every session present", the key never shown
    account.sessions[PROFILE] = cloud_double.Session(expires_at=now + timedelta(minutes=600))
    secret = "not-a-real-key-0123"
    result = _cli(monkeypatch, root, "preflight", **{cloud_double.KEY_ENV: secret})
    assert result.exit_code == 0, result.output
    assert "NOT JUDGED" in result.output and secret not in result.output
    assert "every session present" not in result.output
    # a credential set but EMPTY: exit 2, by name
    result = _cli(monkeypatch, root, "preflight", **{cloud_double.KEY_ENV: secret, "TF_VAR_NOS_KEY": ""})
    assert result.exit_code == 2 and "TF_VAR_NOS_KEY" in result.output and "EMPTY" in result.output, result.output
    assert calls == [] and not (root / FACTS).exists()
    # `preflight` loads: a tree that cannot load is the loader's one line, not a session verdict
    result = _cli(monkeypatch, root.parent / "nowhere", "preflight")
    assert result.exit_code != 0 and "preflight:" not in result.output


def test_preflight_never_closes_green_over_keys_it_cannot_judge(cloud, monkeypatch):
    """Over the frozen fixture: the double's runtime reads a static key whose
    lapse nothing can read; present, so exit 0, and the close is never green."""
    cloud()                                                   # the doubles registered
    result = _cli(monkeypatch, FIXTURE, "preflight", **{cloud_double.KEY_ENV: "not-a-real-key-0123"})
    assert result.exit_code == 0, result.output                       # present: exit 0, by the contract (no cloud call)
    assert "NOT JUDGED" in result.output, result.output
    assert "every session present" not in result.output, "a key it could not judge is never a green close"


def _minutes_script() -> Any:
    assert MINUTES_SCRIPT.is_file(), MINUTES_SCRIPT
    spec = importlib.util.spec_from_file_location(
        "session_minutes_left", MINUTES_SCRIPT,
        loader=importlib.machinery.SourceFileLoader("session_minutes_left", str(MINUTES_SCRIPT)))
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def test_the_minutes_script_prints_whole_minutes_or_nothing(cloud, tmp_path):
    """The session's token expires in 40 minutes, renewing or not: the
    script prints the whole minutes left; a tree that does not load prints
    nothing and exits 1; no tree at all exits 2."""
    m = _minutes_script()
    run = cloud(lambda root: _runtime(root, credentials={"profile": PROFILE}))
    cloud_double.account().sessions[PROFILE] = cloud_double.Session(
        expires_at=datetime.now(timezone.utc) + timedelta(minutes=40), renews=True)
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        assert m.main(["session-minutes-left", str(run.config_root)]) == 0
    assert out.getvalue().strip() in {"39", "40"}
    err = io.StringIO()
    with contextlib.redirect_stderr(err):
        assert m.main(["session-minutes-left", str(tmp_path / "nothing")]) == 1    # a tree that does not load: nothing, exit 1
    assert "did not load" in err.getvalue()
    assert m.main(["session-minutes-left"]) == 2


# ------------------------------------------- the login proof through the runtime's tunnel

def _proof_user(root: Path) -> None:
    """One member of pxgroup is its proof user."""
    users = root / "groups" / "users.yaml"
    old = f"- name: {PROOF_USER}\n  type: posix-users\n"
    assert old in users.read_text()
    users.write_text(users.read_text().replace(old, old + "  is_service_account: true\n"))   # textual


@pytest.fixture
def posix_world(cloud, monkeypatch):
    """The double's machine stands, running, launched under a hostname; the
    client is stubbed at ``run_ssh`` (the POSIX plugin's seam); the world
    says what the client answers and journals its calls."""
    return _standing_world(cloud, monkeypatch, _proof_user)


def _standing_world(cloud, monkeypatch, mutate):
    from cs_image_system.posix_identity_plugin import ssh_login
    run = cloud(mutate)
    cloud_double.account().machines[MACHINE] = [cloud_double.Machine(id="m-1", image="img-1")]
    ms = run.ctx.meta_state
    ms.record_launch_params(MACHINE, dict(ms.launch_params().get(MACHINE) or {})
                            | {"launched": True, "hostname": f"{MACHINE}-001"})
    run.ctx.config["apply_instances"] = True
    world: dict = {"ssh": (0, SEES_THE_GROUP), "calls": []}

    def fake_ssh(args, timeout=120):
        world["calls"].append(list(args))
        return world["ssh"]
    monkeypatch.setattr(ssh_login, "run_ssh", fake_ssh)
    monkeypatch.setenv(ssh_login.PROOF_KEY_ENV, PROOF_PEM)
    return run, world


def _a_second_machine_never_launched(root: Path) -> None:
    """The proof user, and beside the double's machine a second one on the
    same runtime that is declared and never launched."""
    _proof_user(root)
    path = root / "instances" / "cloud-double.yaml"
    doc = yaml.safe_load(path.read_text())
    doc["instances"].append({"name": "aloft-two", "image": "imgfile-aloft", "runtime": RUNTIME,
                             "type": "aloft-roots", "description": "declared, never launched"})
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def test_a_standing_posix_instance_is_logged_into_and_the_verdict_recorded(cloud, monkeypatch):
    run, w = _standing_world(cloud, monkeypatch, _a_second_machine_never_launched)
    assert {i.get_name() for i in run.ctx.instances} >= {MACHINE, "aloft-two"}
    assert lp.login_proof(run.ctx, runtime="here") == [], "a machine on another runtime is no target"
    records = lp.login_proof(run.ctx, runtime=RUNTIME)
    assert [r["instance"] for r in records] == [MACHINE], "launched, durable, on the runtime: only its machine"
    rec = records[0]
    assert rec["ok"] and not rec.get("skipped") and rec["hostname"] == f"{MACHINE}-001" and rec["group"] == "pxgroup"
    assert rec["as"] == "proof key", "the record says who the login was made as: the builder's answer"
    assert [c["name"] for c in rec["checks"]] == ["proof key", "tunnel", "login", "in its group"]
    assert f"logged in as {PROOF_USER}" in rec["checks"][2]["detail"]
    assert len(w["calls"]) == 1 and w["calls"][0][-2:] == [f"{PROOF_USER}@{MACHINE}", "id"]
    proxy = next(a for a in w["calls"][0] if a.startswith("ProxyCommand="))
    assert f"{cloud_double.CLI} session tunnel" in proxy and "m-1" in proxy, "through the runtime's session"
    assert rec["evidence"], "the client's answer is kept as evidence"
    assert run.ctx.meta_state.login_proofs()[-1]["instance"] == MACHINE


def test_a_stopped_machine_is_skipped_never_started_and_offers_no_tunnel(posix_world):
    run, w = posix_world
    account = cloud_double.account()
    account.machines[MACHINE][0].state = "stopped"
    records = lp.login_proof(run.ctx, [MACHINE])
    assert records[0]["skipped"] and not records[0]["ok"] and w["calls"] == []
    assert account.machines[MACHINE][0].state == "stopped"                     # never started
    rtb = run.ctx.runtime_builders[RUNTIME]
    assert rtb.ssh_proxy_command(MACHINE) is None
    with pytest.raises(RuntimeError):
        rtb.run_session_command(MACHINE, "true")


def test_a_refused_posix_login_names_the_client_output(posix_world):
    run, w = posix_world
    w["ssh"] = (255, "Permission denied (publickey)")
    with pytest.raises(lp.LoginProofFailed) as e:
        lp.login_proof(run.ctx, [MACHINE])
    rec = e.value.records[0]
    assert [c["ok"] for c in rec["checks"]] == [True, True, False]
    assert "Permission denied" in rec["checks"][-1]["detail"] and MACHINE in str(e.value)
    assert run.ctx.meta_state.login_proofs()[-1]["ok"] is False, "a failed proof is recorded too"
    # --record-only records the same verdict and raises nothing
    assert not lp.login_proof(run.ctx, [MACHINE], record_only=True)[0]["ok"]


def test_verify_login_proves_a_posix_machine_as_its_proof_user(posix_world):
    run, _ = posix_world
    rec = lp.prove_login(run.ctx, next(i for i in run.ctx.instances if i.get_name() == MACHINE))
    assert rec["ok"] and rec["as"] == "proof key" and rec["group"] == "pxgroup", rec
    assert [c["name"] for c in rec["checks"]] == ["proof key", "tunnel", "login", "in its group"]


# ------------------------------------------------ the bake user: the runtime's own, and what beats it

def _bake_user_from_the_runtime(root: Path) -> None:
    """The cloud base's entry names no user and the runtime names one."""
    path = root / "cfg" / "cloud-double.yml"
    doc = yaml.safe_load(path.read_text())
    base = next(o for o in doc["os_builders"] if o["name"] == "base-aloft-10")
    for entry in base["runtimes"]:
        entry.pop("ssh_username", None)
    next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME)["ssh_username"] = "runtime-user"
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def test_a_runtimes_ssh_username_is_the_bake_user_unless_the_os_builder_names_one(cloud):
    """A runtime's ``ssh_username`` is the bake user when neither the image's
    entry nor its OS builder's names one, and an OS builder's
    ``config_username`` beats it (the AWS runtime proved this before; spec
    007)."""
    from cs_image_system.base.bake_user import entry_for_runtime, resolve_for_entry

    def resolve(run: kit.Run) -> str:
        osb = run.ctx.os_builders[base]
        return resolve_for_entry(run.ctx, osb, entry_for_runtime(run.ctx, osb, RUNTIME), RUNTIME)
    run = cloud(_bake_user_from_the_runtime)
    base = "base-aloft-10"
    assert resolve(run) == "runtime-user"

    def config_username(root: Path) -> None:
        _bake_user_from_the_runtime(root)
        path = root / "cfg" / "cloud-double.yml"
        doc = yaml.safe_load(path.read_text())
        next(o for o in doc["os_builders"] if o["name"] == base)["config_username"] = "cloud-user"
        path.write_text(yaml.safe_dump(doc, sort_keys=False))
    run = cloud(config_username)
    assert resolve(run) == "cloud-user"
