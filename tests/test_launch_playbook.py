# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The launch-parameter ansible emitter says the same things as the
cloud-init user-data template, task for task.

* every mount decision appears in both renderings; runtime values travel
  by reference only (extra-vars), never literals; the inventory groups by
  owner and identity type; the emitter is a pure rendering (meta-state
  launch params are unchanged by it);
* a storage builder's script block and tasks are used as-is; launch
  variables are gathered in declaration order.

History: EXPLORE "Possible Other Infra-as-Code tools".

Vehicles (specification 007, T021): the fixture's docker container
(``container-test``, of ``imgfile-container``, ``pxgroup``, mounting the
volume ``container_data``). A block store's device and private subtree, a
shared filesystem's access point and a tree whose storages read values at
launch are proven on the test kit's cloud double in
``packages/system/tests/test_cloud_double_launch_and_capabilities.py``: a docker volume is
mounted by the platform and reads none. The cases marked AWS-only prove
the AWS storages' own words and go to the AWS family's repository (T040).
"""
from __future__ import annotations

from pathlib import Path
from types import SimpleNamespace
from typing import Any, cast

import yaml

from cs_image_system.base import launch_params
from cs_image_system.contract.lifecycles import Lifecycle
from cs_image_system.engine import ansible_launch
from tests.harness import DOCKER, DOCKER_INSTANCE, DOCKER_STORAGE, FixtureRun, copy_config


def _params(run: FixtureRun, runtime: str | None = None) -> dict[str, dict]:
    """Every instance's launch parameters; with ``runtime``, that runtime's alone."""
    ctx = run.ctx
    return {i.get_name(): launch_params.compute_launch_params(ctx, i) for i in ctx.instances
            if runtime is None or str(i.runtime) == runtime}


def _docker_params(run: FixtureRun) -> dict[str, dict]:
    params = _params(run, DOCKER)
    assert DOCKER_INSTANCE in params and params[DOCKER_INSTANCE]["group"], params
    return params


def test_playbook_mirrors_user_data(tmp_path, monkeypatch):
    """Every docker instance's mounts appear in both renderings; runtime
    values travel by reference only."""
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
        assert summary.ok, summary.error
        params = _docker_params(run)
        assert [m["storage"] for m in params[DOCKER_INSTANCE]["mounts"]] == [DOCKER_STORAGE]
        for name, p in params.items():
            ud = launch_params.user_data_template(p, run.ctx)
            play = yaml.safe_load(ansible_launch.launch_playbook(p, name, run.ctx))[0]
            assert play["hosts"] == name and play["become"] is True
            names = " ".join(t["name"] for t in play["tasks"])
            for m in p["mounts"]:
                # every mount decision appears in both renderings
                assert m["mount_point"] in ud and m["mount_point"] in names
                if m.get("group"):
                    assert f"{m['mount_point']}/{m['group']}" in ud
            if (p.get("enrollment") or {}).get("enrollment") == "sftd-token":
                assert "enrollment.token" in ud
                tok = next(t for t in play["tasks"] if "enrollment token" in t["name"])
                assert tok["no_log"] is True and "enrollment_token" in tok["ansible.builtin.copy"]["content"]
            # runtime values by reference only (extra-vars), never literals
            text = ansible_launch.launch_playbook(p, name, run.ctx)
            if (p.get("enrollment") or {}).get("enrollment") == "sftd-token":
                assert "{{ enrollment_token }}" in text
            assert not any(v.isdigit() and len(v) >= 5 for v in text.replace("'", " ").split())
    finally:
        run.restore_cwd()


def test_the_aws_storages_playbook_mirrors_user_data(tmp_path, monkeypatch):
    """AWS-only (specification 007, T040): the AWS storages' branches (an
    EBS device and its group subtree, EFS's access_point_id), over every
    instance of the fixture. The rule is proven on docker and the cloud
    double."""
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
        assert summary.ok, summary.error
        params = _params(run)
        assert params
        for name, p in params.items():
            ud = launch_params.user_data_template(p, run.ctx)
            play = yaml.safe_load(ansible_launch.launch_playbook(p, name, run.ctx))[0]
            assert play["hosts"] == name and play["become"] is True
            names = " ".join(t["name"] for t in play["tasks"])
            for m in p["mounts"]:
                # every mount decision appears in both renderings
                assert m["mount_point"] in ud and m["mount_point"] in names
                if m["type"] == "ebs":
                    assert m["device"] in ud and m["device"] in names
                    if p["group"]:
                        assert f"{m['mount_point']}/{p['group']}" in ud
                        sub = next(t for t in play["tasks"] if t["name"].startswith("private subtree"))
                        assert sub["ansible.builtin.file"]["group"] == "{{ group_gid }}"
                if m["type"] == "efs":
                    assert "access_point_id" in ud and any("access_point_id" in str(t) for t in play["tasks"])
            if (p.get("enrollment") or {}).get("enrollment") == "sftd-token":
                assert "enrollment.token" in ud
                tok = next(t for t in play["tasks"] if "enrollment token" in t["name"])
                assert tok["no_log"] is True and "enrollment_token" in tok["ansible.builtin.copy"]["content"]
            # runtime values by reference only (extra-vars), never literals
            text = ansible_launch.launch_playbook(p, name, run.ctx)
            if p["group"] and any(m["type"] == "ebs" for m in p["mounts"]):
                assert "{{ group_gid }}" in text
            if (p.get("enrollment") or {}).get("enrollment") == "sftd-token":
                assert "{{ enrollment_token }}" in text
            assert not any(v.isdigit() and len(v) >= 5 for v in text.replace("'", " ").split())
    finally:
        run.restore_cwd()


STUB_KIND = "stub-enrollment"


def _declare_stub_kind(monkeypatch) -> None:
    """A plugin's declared enrollment kind, registered the way the system
    registers one (``loader.register_declared_kinds``), in a registry of the
    test's own: its script lines and its tasks take the credential by
    reference."""
    from cs_image_system.contract import enrollment
    from cs_image_system.contract.enrollment import EnrollmentKind
    from cs_image_system.contract.metadata import PluginMetadata
    from cs_image_system.engine import loader
    token = launch_params.ENROLLMENT_TOKEN_VARIABLE
    monkeypatch.setattr(enrollment, "_KINDS", dict(enrollment._KINDS))
    kind = EnrollmentKind(
        STUB_KIND,
        script_lines=lambda p: [f"printf '%s' '${{{token}}}' > /var/lib/stub/enrollment"],
        ansible_tasks=lambda p: [{"name": "stub enrollment token", "no_log": True,
                                  "ansible.builtin.copy": {"dest": "/var/lib/stub/enrollment",
                                                           "content": "{{ " + token + " }}"}}])
    metadata = PluginMetadata(namespace="stub-identity", enrollment_kinds=(kind,))
    loader.register_declared_kinds((loader.DiscoveredPlugin("other", "stub-identity", "stub-identity",
                                                            lambda: metadata),))


def _posix_enrolling_run(tmp_path: Path, monkeypatch) -> FixtureRun:
    """The fixture, whose container-test is a machine of imgfile-container
    (pxgroup) mounting container_data (allowed to pxgroup), the posix group
    builder issuing the declared kind."""
    from cs_image_system.posix_identity_plugin.posix_builders import PosixGroupBuilder
    root = copy_config(tmp_path)
    _declare_stub_kind(monkeypatch)
    monkeypatch.setattr(PosixGroupBuilder, "launch_parameters",
                        lambda self, group: {"enrollment": STUB_KIND, "server_label": f"stub.group={group.get_name()}"})
    return FixtureRun(tmp_path, monkeypatch, config_root=root)


def test_a_declared_enrollment_kind_is_rendered_into_both_launch_forms_by_reference(tmp_path, monkeypatch):
    """The enrollment the group's builder issues is rendered by the plugin
    that declared its kind, in the user-data and in the playbook alike, the
    credential by reference only (an extra-var, never a literal). (A block
    store's private subtree task is proven on the cloud double: a docker
    volume has none.)"""
    run = _posix_enrolling_run(tmp_path, monkeypatch)
    try:
        summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
        assert summary.ok, summary.error
        p = _params(run)[DOCKER_INSTANCE]
        assert p["group"] == "pxgroup" and p["enrollment"]["enrollment"] == STUB_KIND
        ud = launch_params.user_data_template(p, run.ctx)
        assert "printf '%s' '${enrollment_token}' > /var/lib/stub/enrollment" in ud
        assert "/mnt/data/pxgroup" in ud
        text = ansible_launch.launch_playbook(p, DOCKER_INSTANCE, run.ctx)
        play = yaml.safe_load(text)[0]
        tok = next(t for t in play["tasks"] if t["name"] == "stub enrollment token")
        assert tok["no_log"] is True and tok["ansible.builtin.copy"]["content"] == "{{ enrollment_token }}"
        assert not any(v.isdigit() and len(v) >= 5 for v in text.replace("'", " ").split())
    finally:
        run.restore_cwd()


def test_inventory_groups_by_owner_and_identity_type(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        params = _docker_params(run)
        assert params[DOCKER_INSTANCE]["identity_type"] == "posix"
        inv = yaml.safe_load(ansible_launch.launch_inventory(params))
        assert set(inv["all"]["hosts"]) == set(params)
        for name, p in params.items():
            if p.get("group"):
                assert name in inv["all"]["children"][f"csis_{p['group']}"]["hosts"]
            if p.get("identity_type"):
                assert name in inv["all"]["children"][f"csis_{p['identity_type']}"]["hosts"]
    finally:
        run.restore_cwd()


def test_launch_params_are_unchanged_by_the_emitter(tmp_path, monkeypatch):
    """The emitter is a pure rendering: meta-state launch params are what
    the instance lifecycle recorded, byte for byte."""
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
        assert summary.ok, summary.error
        before = (run.meta_state / "launch-params.yaml").read_text()
        for name, p in _docker_params(run).items():
            ansible_launch.launch_playbook(p, name, run.ctx)
        assert (run.meta_state / "launch-params.yaml").read_text() == before
        assert Lifecycle.INSTANCE_IMAGE in run.ctx.generated_lifecycles
    finally:
        run.restore_cwd()


# ------------------------------------------- the storage's lines are used as-is

class _StubStorageBuilder:
    """A storage builder that answers the launch hooks with its own lines."""

    def __init__(self, variables=()):
        self.variables = tuple(variables)

    def launch_mount(self, storage, mapping, index):
        return {"slot": index}

    def launch_script_lines(self, mount, group):
        return [f"# stub block for {mount['storage']} at {mount['mount_point']} (group {group})", "stub-mount-line"]

    def launch_tasks(self, mount, group):
        return [{"name": f"stub task for {mount['storage']}", "ansible.builtin.debug": {"msg": group or ""}}]

    def launch_variables(self):
        return self.variables


def _ctx(**builders) -> Any:
    return cast(Any, SimpleNamespace(storage_builders=builders))


def _stub_params(builder="stub-b"):
    return {"hostname": "box-001", "image": "img", "build": "b1", "group": "g", "enrollment": {}, "session": None,
            "mounts": [{"storage": "s1", "type": "stub", "builder": builder, "mount_point": "/mnt/s1",
                        "group": "g", "share_mode": "2770", "public_read": False}]}


def test_a_storage_builders_script_block_and_tasks_are_used_as_is():
    ctx = _ctx(**{"stub-b": _StubStorageBuilder()})
    script = launch_params.user_data_template(_stub_params(), ctx)
    lines = script.splitlines()
    i = lines.index("# stub block for s1 at /mnt/s1 (group g)")
    assert lines[i + 1] == "stub-mount-line" and lines[i - 1] == 'GID="${group_gid}"'
    assert "mkdir -p '/mnt/s1'" not in script, "the core adds nothing to the storage's block"
    play = yaml.safe_load(ansible_launch.launch_playbook(_stub_params(), "box", ctx))[0]
    assert [t["name"] for t in play["tasks"]] == ["hostname box-001", "stub task for s1"]
    # no mark in the stub's block: the script mounts nothing it can verify
    assert launch_params.mounted_points(_stub_params(), ctx) == []
    # a mount whose builder is not configured renders the shared header alone
    ctx_none = _ctx()
    assert "# mount storage s1 (stub) at /mnt/s1\nmkdir -p '/mnt/s1'\n" in launch_params.user_data_template(_stub_params(), ctx_none)
    play = yaml.safe_load(ansible_launch.launch_playbook(_stub_params(), "box", ctx_none))[0]
    assert [t["name"] for t in play["tasks"]] == ["hostname box-001", "mount point /mnt/s1 for storage s1 (stub)"]


def test_launch_variables_are_gathered_in_declaration_order():
    ctx = _ctx(z=_StubStorageBuilder(("zeta",)), a=_StubStorageBuilder(("alpha", "zeta")), n=_StubStorageBuilder())
    token = launch_params.ENROLLMENT_TOKEN_VARIABLE
    assert launch_params.launch_variables(ctx) == ("group_gid", "zeta", "alpha", token)
    assert ansible_launch.extra_vars(ctx) == launch_params.launch_variables(ctx)
    assert launch_params.launch_variables(_ctx()) == ("group_gid", token)


def test_the_fixture_tree_lists_its_storage_variables_in_declaration_order(tmp_path, monkeypatch):
    """AWS-only (specification 007, T040): the AWS storages' launch variables
    (ebs, efs). The rule is proven on the cloud double (a disk and a share),
    in ``packages/system/tests/test_cloud_double_launch_and_capabilities.py``."""
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        names = launch_params.launch_variables(run.ctx)
        assert names[0] == "group_gid" and names[-1] == launch_params.ENROLLMENT_TOKEN_VARIABLE
        # the kinds that read values at launch, as the tree declares them
        declared = [v for b in run.ctx.storage_builders.values() for v in b.launch_variables()]
        assert declared and list(names[1:-1]) == declared
        assert set(declared) == {"ebs", "efs"}, "the frozen fixture: a block store and a shared filesystem"
    finally:
        run.restore_cwd()
