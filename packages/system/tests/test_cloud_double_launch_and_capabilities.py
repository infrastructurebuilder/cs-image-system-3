# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The launch and capability rules the shared suite proved through AWS that
only a cloud-shaped runtime and its storages can show, moved onto the test
kit's cloud double (specification 007, T021; research R6).

They come from ``tests/test_capabilities.py`` and
``tests/test_launch_playbook.py``; each case names the case it carries.
The docker family shows the rest of those files' rules in the shared
suite. What the double adds: a base image whose runtime may have no
session (docker's is always ``exec``), a baked session agent, a storage
type that declares base-image prerequisites, a block store (a device, a
volume found by the id its root outputs, the group's private subtree, an
attachment that a replace destroys) and a shared filesystem mounted
through an access point, whose launch variables are read in declaration
order.

The core fixture declares the double: the runtime ``aloft``, its base
``base-aloft-10`` (disk and bucket), the image ``imgfile-aloft`` of
``pxgroup`` (gid 3101) and the machine ``aloft-one`` mounting the disk
``aloft_data``. A case that needs more (the share, a second base) declares
it in its own copy.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.base import launch_params
from cs_image_system.engine import ansible_launch
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"

RUNTIME, IMAGE_BUILDER, ROOTS, DISK = "aloft", "pckr-aloft", "aloft-roots", "aloft-disk"
OS_BUILDER, CONTAINER_BASE, MACHINE, DATA = "base-aloft-10", "base-10", "aloft-one", "aloft_data"
SHARE_BUILDER, SHARE = "aloft-share", "aloft_share"
CFG = Path("cfg") / "cloud-double.yml"
STORAGES = Path("storages") / "cloud-double.yaml"
INSTANCES = Path("instances") / "cloud-double.yaml"
#: an unencrypted public key in OpenSSH's form (a literal in the emission)
LITERAL_KEY = "ssh-rsa AAAAB3NzaC1yc2EAAAADAQABAAABAQC override@rhel8"

Mutation = Callable[[Path], None]


# ------------------------------------------------------------------ helpers

def _edit(root: Path, rel: Path | str, fn: Callable[[Any], Any]) -> None:
    path = root / rel
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _runtime(root: Path, **fields: Any) -> None:
    def change(doc):
        entry = next(r for r in doc["runtime_builders"] if r["name"] == RUNTIME)
        for key, value in fields.items():
            if value is None:
                entry.pop(key, None)
            else:
                entry[key] = value
    _edit(root, CFG, change)


def _no_admin_keys(root: Path) -> None:
    _edit(root, Path("cfg") / "_config.yml", lambda doc: doc["config"].update(admin_public_keys=[]))


def _container_base_keeps_a_key(root: Path) -> None:
    """The container double's base, which has no session, keeps a key of
    its own, so only the cloud double's base stands on its session."""
    _edit(root, Path("cfg") / "os-builders.yml", lambda doc: next(
        o for o in doc["os_builders"] if o["name"] == CONTAINER_BASE).update(admin_public_keys=[LITERAL_KEY]))


def _declare_share(root: Path) -> None:
    """A shared filesystem beside the disk (tofu-roots' double share root),
    declared on the double's base and mounted by ``aloft-one`` too."""
    _edit(root, CFG, lambda doc: doc["storage_builders"].append(
        {"name": SHARE_BUILDER, "type": roots_testing.SHARE, "runtime": RUNTIME, "executable": "tofu"}))
    _edit(root, CFG, lambda doc: next(o for o in doc["os_builders"] if o["name"] == OS_BUILDER)
          ["storage_types"].append("share"))
    _edit(root, STORAGES, lambda doc: doc["storages"].append(
        {"name": SHARE, "type": SHARE_BUILDER, "runtime": RUNTIME, "mount_point": "/mnt/share",
         "groups": ["pxgroup"]}))
    _edit(root, INSTANCES, lambda doc: next(i for i in doc["instances"] if i["name"] == MACHINE)
          ["storages"].append({"name": SHARE, "mount_point": "/mnt/share"}))


def _text(directory: Path, pattern: str = "*") -> str:
    return "\n".join(p.read_text() for p in sorted(directory.rglob(pattern)) if p.is_file())


def _base_build(run: kit.Run) -> str:
    return _text(run.generated / "base-image" / IMAGE_BUILDER, "*build.pkr.hcl")


def _instance_root(run: kit.Run) -> dict[str, str]:
    return kit.tree(run.generated / "instance-image" / ROOTS / "instance-generation")


def _params(run: kit.Run) -> dict[str, dict]:
    return {i.get_name(): launch_params.compute_launch_params(run.ctx, i) for i in run.ctx.instances}


@pytest.fixture
def cloud(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    """``make(mutate=None, *, config_root=None)``: a fresh copy of the core
    fixture changed by ``mutate`` (or ``config_root`` loaded again), with
    both doubles registered."""
    runs: list[kit.Run] = []

    def make(mutate: Mutation | None = None, *, config_root: Path | None = None) -> kit.Run:
        root = config_root or kit.copy_fixture(FIXTURE, tmp_path, f"config-{len(runs)}")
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
        script_lines=lambda p: [f"# stub enrollment for {p['group']}",
                                f"printf '%s' '${{{token}}}' > /var/lib/stub/enrollment"],
        ansible_tasks=lambda p: [{"name": "stub enrollment token", "no_log": True,
                                  "ansible.builtin.copy": {"dest": "/var/lib/stub/enrollment",
                                                           "content": "{{ " + token + " }}"}}])
    metadata = PluginMetadata(namespace="stub-identity", enrollment_kinds=(kind,))
    loader.register_declared_kinds((loader.DiscoveredPlugin("other", "stub-identity", "stub-identity",
                                                            lambda: metadata),))


def _enrolling(monkeypatch) -> None:
    """The posix group builder issues the declared stub kind at launch."""
    from cs_image_system.posix_identity_plugin.posix_builders import PosixGroupBuilder
    _declare_stub_kind(monkeypatch)
    monkeypatch.setattr(PosixGroupBuilder, "launch_parameters",
                        lambda self, group: {"enrollment": STUB_KIND, "server_label": f"stub.group={group.get_name()}"})


# ------------------------------------------- from tests/test_capabilities.py

def test_no_key_and_no_session_is_a_dead_end(cloud):
    """With no admin key and no session mechanism on the runtime, a base
    image has no debug path: the run hard-fails (N9)."""
    def mutate(root):
        _no_admin_keys(root)
        _runtime(root, session_mechanism=None, session_instance_profile=None)
    summary = cloud(mutate).run(["base-image"], apply=False)
    assert not summary.ok
    assert any("N9" in e for e in summary.validation_errors)
    assert any(OS_BUILDER in e and "N9" in e for e in summary.validation_errors), summary.validation_errors


def test_session_mechanism_is_a_debug_path_and_bakes_the_agent(cloud):
    """With no admin key, the runtime's session mechanism is the base
    image's debug path: its agent is baked and enabled, the machine is
    given the session's profile, and the launch record names the session."""
    def mutate(root: Path):
        _no_admin_keys(root)
        _container_base_keeps_a_key(root)
        _runtime(root, session_mechanism=cloud_double.SESSION, session_instance_profile="csis-session")
    run = cloud(mutate)
    summary = run.run(["base-image", "instance-image"], apply=False)
    assert summary.ok, summary.validation_errors
    build = _base_build(run)
    agent = f"{cloud_double.SESSION}-agent"
    assert agent in build
    assert f"systemctl enable {agent}" in build
    rtb = run.ctx.runtime_builders[RUNTIME]
    for line in [*rtb.session_agent_commands("alma-linux"), *rtb.session_verify_commands("alma-linux")]:
        assert line in build, line                                      # baked, then verified
    container = _text(run.generated / "base-image" / "pckr", "*.pkr.hcl")      # the container double's base
    assert not any(line in container for line in rtb.session_agent_commands("alma-linux") if not line.startswith("#"))
    inst = _instance_root(run)
    assert 'session_profile = "csis-session"' in inst["aloft-roots-instance-generation-instance-aloft_one.tf"]
    lp = yaml.safe_load((run.meta_state / "launch-params.yaml").read_text())
    assert lp["instances"][MACHINE]["session"] == cloud_double.SESSION


def test_base_image_bakes_the_prerequisites_of_its_declared_storage_types_only(cloud):
    """The storage half of ``test_base_image_bakes_admin_user_and_declared_prerequisites_dormant``:
    every storage type a base declares bakes its plugin's prerequisites, and
    a base that does not declare a type bakes nothing of it."""
    def mutate(root):
        _edit(root, CFG, lambda doc: doc["os_builders"].append(
            {"name": "deb-aloft-12", "is_default": False, "identity_types": ["posix"], "storage_types": ["disk"],
             "type": "debian", "family": "debian", "family_version": 12,
             "runtimes": [{"name": "aloft-deb-12", "image_builder": IMAGE_BUILDER, "ssh_username": "admin"}]}))
    run = cloud(mutate)
    assert run.run(["base-image"], apply=False).ok
    build = _base_build(run)
    disk = run.ctx.storage_builders[DISK].base_image_prerequisites("alma-linux")
    # storage prerequisites for every declared type on the declaring base ...
    rhel = build.split('only   = ["null.base-aloft-10"]')
    rhel_section = "".join(s.split("provisioner")[0] for s in rhel[1:])
    assert "command -v double-cloud" in rhel_section and "install -y double-cloud" in rhel_section
    assert disk and all(line in rhel_section for line in disk)
    bucket = run.ctx.storage_builders["aloft-bucket"].base_image_prerequisites("alma-linux")
    assert bucket and all(line in rhel_section for line in bucket)
    # ... none on the container double's base, a runtime that declares no cloud storage type
    container = _text(run.generated / "base-image" / "pckr", "*.pkr.hcl")
    assert not any(line in container for line in bucket)
    # ... and nothing for the type deb-aloft-12 does not declare
    deb = build.split('only   = ["null.deb-aloft-12"]')
    assert len(deb) > 1, "the second base is baked"
    deb_section = "".join(s.split("provisioner")[0] for s in deb[1:])
    assert "double-cloud" not in deb_section
    assert all(line in deb_section for line in disk)
    # activation NEVER happens on a base image
    assert "groupadd -g" not in build and "identity activation" not in build


def test_launch_parameters_of_a_block_store_are_by_reference_and_recorded(cloud, monkeypatch):
    """The block-store half of
    ``test_launch_parameters_with_a_declared_enrollment_kind_are_by_reference_and_recorded``:
    on a posix group whose builder issues a declared kind, the gid is the
    builder's answer, the volume (found by the id its root outputs) and the
    credential are references, the device and the group's private subtree
    are in the template with the kind's lines before the completion marker,
    and the record carries the device, the kind and no credential."""
    _enrolling(monkeypatch)
    run = cloud()
    summary = run.run(["instance-image"], apply=False)
    assert summary.ok, summary.validation_errors
    inst = _instance_root(run)
    module = inst["aloft-roots-instance-generation-instance-aloft_one.tf"]
    assert 'templatefile("${path.module}/user-data-aloft_one.sh.tftpl"' in module
    assert '"group_gid" = 3101' in module and "outputs.group_gids" not in module
    assert "data.terraform_remote_state.aloft_disk.outputs.storage_aloft_data.volume_id" in module
    # (the module call's `var.enrollment_token` is the AWS root's own wiring,
    # `_enrollment_token_expression`; the neutral roots pass none: AWS-only)
    tpl = inst["user-data-aloft_one.sh.tftpl"]
    assert "DEV='/dev/vdb'" in tpl and "/mnt/data" in tpl
    assert "chgrp \"$GID\" '/mnt/data/pxgroup'" in tpl and "chmod 2770 '/mnt/data/pxgroup'" in tpl
    assert "# stub enrollment for pxgroup" in tpl
    assert tpl.index("printf '%s' '${enrollment_token}' > /var/lib/stub/enrollment") < tpl.index("launch-applied")
    root = inst["aloft-roots-instance-generation.tf"]
    assert 'variable "enrollment_token"' in root and "sensitive = true" in root
    lp = yaml.safe_load((run.meta_state / "launch-params.yaml").read_text())
    rec = lp["instances"][MACHINE]
    assert rec["group"] == "pxgroup" and rec["identity_type"] == "posix"
    assert rec["mounts"][0] == {"storage": DATA, "type": "disk", "builder": DISK,
                                "mount_point": "/mnt/data", "group": "pxgroup", "share_mode": "2770",
                                "public_read": False, "device": "/dev/vdb"}
    assert rec["enrollment"] == {"enrollment": STUB_KIND, "server_label": "stub.group=pxgroup"}
    assert rec["launched"] is False
    assert "token" not in yaml.safe_dump(rec)


def test_a_replace_after_launch_destroys_the_attachment_too(cloud):
    """The attachment half of ``test_launch_parameters_are_immutable_after_launch``:
    a launched machine's parameters are immutable; an explicit upgrade
    replaces it, and the attachment that binds the disk to the machine's id
    is whitelisted for destruction with it."""
    run = cloud()
    assert run.run(["instance-image"], apply=False).ok
    # simulate the apply that launched aloft-one
    ms = run.ctx.meta_state
    rec = dict(ms.launch_params()[MACHINE])
    rec["launched"] = True
    rec["launched_run"] = "2026_08_01t00_00_00"
    ms.record_launch_params(MACHINE, rec)
    # same parameters: fine
    assert run.run(["instance-image"], apply=False).ok
    # change the mount point -> hard failure
    _edit(run.config_root, INSTANCES, lambda doc: next(i for i in doc["instances"] if i["name"] == MACHINE)
          ["storages"][0].update(mount_point="/data"))
    run.restore_cwd()
    run2 = cloud(config_root=run.config_root)
    summary = run2.run(["instance-image"], apply=False)
    assert not summary.ok
    assert any("immutable" in e and f"'{MACHINE}'" in e for e in summary.validation_errors)
    # ... unless the instance is being replaced by an explicit upgrade
    run2.ctx.meta_state.move_pin("instance", MACHINE, "img-new", run2.ctx.run_id)
    assert run2.run(["instance-image"], apply=False).ok
    cmds = (run2.generated / "instance-image" / "run-instance-image.sh").read_text()
    assert "-replace=module.instance_aloft_one.terraform_data.this" in cmds
    assert "--allow-destroy module.instance_aloft_one.terraform_data.this" in cmds
    # the attachment binds the volume to the instance's id, so the replace
    # replaces it too
    assert "--allow-destroy module.instance_aloft_one.terraform_data.attachment" in cmds


# ----------------------------------------- from tests/test_launch_playbook.py

def test_the_playbook_mirrors_the_user_data_of_a_block_store_and_a_share(cloud):
    """The block-store and shared-filesystem branches of
    ``test_playbook_mirrors_user_data``: the device and the group's private
    subtree, and the share's access point, appear in both renderings; the
    gid travels by reference only."""
    run = cloud(_declare_share)
    summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
    assert summary.ok, summary.error or summary.validation_errors
    p = _params(run)[MACHINE]
    kinds = {m["type"] for m in p["mounts"]}
    assert kinds == {"disk", "share"} and p["group"] == "pxgroup"
    ud = launch_params.user_data_template(p, run.ctx)
    play = yaml.safe_load(ansible_launch.launch_playbook(p, MACHINE, run.ctx))[0]
    assert play["hosts"] == MACHINE and play["become"] is True
    names = " ".join(t["name"] for t in play["tasks"])
    for m in p["mounts"]:
        # every mount decision appears in both renderings
        assert m["mount_point"] in ud and m["mount_point"] in names
        if m["type"] == "disk":
            assert m["device"] in ud and m["device"] in names
            assert f"{m['mount_point']}/{p['group']}" in ud
            sub = next(t for t in play["tasks"] if t["name"].startswith("private subtree"))
            assert sub["ansible.builtin.file"]["group"] == "{{ group_gid }}"
        if m["type"] == "share":
            assert "access_point_id" in ud and any("access_point_id" in str(t) for t in play["tasks"])
    # runtime values by reference only (extra-vars), never literals
    text = ansible_launch.launch_playbook(p, MACHINE, run.ctx)
    assert "{{ group_gid }}" in text
    assert not any(v.isdigit() and len(v) >= 5 for v in text.replace("'", " ").split())


def test_a_declared_enrollment_kind_and_a_block_stores_private_subtree_reach_the_playbook(cloud, monkeypatch):
    """The block-store half of
    ``test_a_declared_enrollment_kind_is_rendered_into_both_launch_forms_by_reference``:
    the kind's task and the private subtree task both take their values by
    reference."""
    _enrolling(monkeypatch)
    run = cloud()
    summary = run.run(["identity", "storage", "base-image", "instance-image"], apply=False)
    assert summary.ok, summary.error or summary.validation_errors
    p = _params(run)[MACHINE]
    assert p["group"] == "pxgroup" and p["enrollment"]["enrollment"] == STUB_KIND
    ud = launch_params.user_data_template(p, run.ctx)
    assert "printf '%s' '${enrollment_token}' > /var/lib/stub/enrollment" in ud
    assert "/mnt/data/pxgroup" in ud
    text = ansible_launch.launch_playbook(p, MACHINE, run.ctx)
    play = yaml.safe_load(text)[0]
    tok = next(t for t in play["tasks"] if t["name"] == "stub enrollment token")
    assert tok["no_log"] is True and tok["ansible.builtin.copy"]["content"] == "{{ enrollment_token }}"
    sub = next(t for t in play["tasks"] if t["name"].startswith("private subtree"))
    assert sub["ansible.builtin.file"]["group"] == "{{ group_gid }}"
    assert not any(v.isdigit() and len(v) >= 5 for v in text.replace("'", " ").split())


def test_the_fixture_tree_lists_its_storage_variables_in_declaration_order(cloud):
    """The tree's storages that read values at launch (a block store and a
    shared filesystem) name their variables between the gid and the token,
    in declaration order."""
    run = cloud(_declare_share)
    names = launch_params.launch_variables(run.ctx)
    assert names[0] == "group_gid" and names[-1] == launch_params.ENROLLMENT_TOKEN_VARIABLE
    # the kinds that read values at launch, as the tree declares them
    declared = [v for b in run.ctx.storage_builders.values() for v in b.launch_variables()]
    assert declared and list(names[1:-1]) == declared
    assert declared == ["disk", "share"], "the copy: a block store and a shared filesystem, in that order"
