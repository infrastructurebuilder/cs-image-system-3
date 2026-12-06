# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What an instance root is emitted with, and when it is emitted at all.

The security group carries the configuration's tag; a root with nothing
declared but state recorded is emitted empty and the gate may let its group
go (a root that never existed is not emitted); an ephemeral instance that
neither stands nor launches is absent from a plan-only root; the instance root's `instances.auto.tfvars` is written by the instance-image lifecycle
alone, never under generated/release/ or generated/retention/.

The core's rules are proven on the docker family's instance root
(`tofu-docker`, on `docker-fixture`), which stays when the AWS family
leaves (specification 007). The cases marked AWS-only prove the AWS
instance root's own security group, and go to the AWS family's
repository with it.

history: bundle V item 5, XII items 31 and 32.
"""
from __future__ import annotations

from pathlib import Path

import yaml
from harness import (
    DOCKER,
    DOCKER_IMAGE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    FixtureRun,
    command_lines,
    docker_id,
    docker_manifest,
    tree,
)

from cs_image_system.contract.names import super_safe_name
from cs_image_system.tofu_roots.tofu_instance_builder import TofuInstanceBuilderBase

#: the docker container's label in its root (its module, its file, its variable)
LABEL = super_safe_name(DOCKER_INSTANCE)


def _aws_instance_builder(ctx):
    from cs_image_system.aws_tofu_ebs_instance_plugin.tf_instance_builder import TofuInstanceBuilder
    return next(b for b in ctx.instance_builders.values() if isinstance(b, TofuInstanceBuilder))


def _declare_ephemeral(root: Path, name: str) -> None:
    p = root / "instances" / "instances.yaml"
    d = yaml.safe_load(p.read_text())
    for i in d["instances"]:
        if i["name"] == name:
            i["ephemeral"] = True
    p.write_text(yaml.safe_dump(d, sort_keys=False))


# AWS-only (specification 007): the AWS root's own security group and its tag; T040 carries it.
def test_the_security_group_carries_the_configuration_tag(tmp_path, monkeypatch):
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        assert run.run(["instance-image"], apply=False).ok
        gb = _aws_instance_builder(run.ctx)
        tf = tree(run.generated / "instance-image" / gb.name / "instance-generation")
        root = next(v for k, v in tf.items() if k.endswith("-instance-generation.tf"))
        assert 'csis_config = "cs-image-action-test"' in root
    finally:
        run.restore_cwd()


# AWS-only (specification 007): the security group the AWS root lets go; T040 carries it. The core
# rule (an empty root is emitted while its state is recorded) is proven on docker below.
def test_a_root_with_nothing_declared_but_state_is_emitted_empty_and_lets_its_group_go(tmp_path, monkeypatch):
    """With `instances: []` after a decommission, no instance root was once
    emitted, and the security group stood in AWS and in the root's state with
    nothing to plan it."""
    probe = FixtureRun(tmp_path / "probe", monkeypatch)
    try:
        gb = _aws_instance_builder(probe.ctx)
        ws = gb.name
        mine = [i.get_name() for i in gb._instances]
    finally:
        probe.restore_cwd()
    run = FixtureRun(tmp_path / "run", monkeypatch, undeclare=[f"instance:{n}" for n in mine])
    try:
        ms = run.ctx.meta_state
        assert not _aws_instance_builder(run.ctx)._instances
        # no state recorded: a root that never existed is not emitted
        assert run.run(["instance-image"], apply=False).ok
        assert not (run.generated / "instance-image" / ws).exists()
        # the root's state is recorded: it is emitted, empty, and the gate may let the group go
        ms.record_state_locations({ws: {"backend": "local", "settings": {}}}, "r0")
        assert run.run(["instance-image"], apply=False).ok
        tf = tree(run.generated / "instance-image" / ws / "instance-generation")
        root = next(v for k, v in tf.items() if k.endswith("-instance-generation.tf"))
        assert 'resource "aws_security_group"' not in root
        assert not [k for k in tf if "instance-" in k and k.endswith(".tf") and "generation.tf" not in k]
        cmds = command_lines((run.generated / "instance-image" / "run-instance-image.sh").read_text())
        gate = next(c for c in cmds if "gate-plan" in c and f"{ws}/instance-generation" in c)
        assert "--allow-destroy aws_security_group.csis_instances" in gate, gate
    finally:
        run.restore_cwd()


def test_a_root_with_nothing_declared_but_state_is_emitted_empty_and_planned(tmp_path, monkeypatch):
    """The same rule on the docker root: with its last container undeclared
    and no state recorded, no root is emitted; with its state location
    recorded, the root is emitted with no container in it, and the run
    still plans it behind its gate, so whatever its state holds can go."""
    ws = DOCKER_INSTANCE_BUILDER
    run = FixtureRun(tmp_path, monkeypatch, undeclare=[f"instance:{DOCKER_INSTANCE}"])
    try:
        ms = run.ctx.meta_state
        builder = run.ctx.instance_builders[ws]
        assert isinstance(builder, TofuInstanceBuilderBase) and not builder._instances
        # no state recorded: a root that never existed is not emitted
        assert run.run(["instance-image"], apply=False).ok
        assert not (run.generated / "instance-image" / ws).exists()
        # the root's state is recorded: it is emitted, empty, and its gate plans it
        ms.record_state_locations({ws: {"backend": "local", "settings": {}}}, "r0")
        assert run.run(["instance-image"], apply=False).ok
        tf = tree(run.generated / "instance-image" / ws / "instance-generation")
        root = next(v for k, v in tf.items() if k.endswith("-instance-generation.tf"))
        assert f'module "instance_{LABEL}"' not in root and f"{LABEL}_image" not in root
        assert not [k for k in tf if "instance-" in k and k.endswith(".tf") and "generation.tf" not in k]
        cmds = command_lines((run.generated / "instance-image" / "run-instance-image.sh").read_text())
        assert any("gate-plan" in c and f"{ws}/instance-generation" in c for c in cmds), cmds
    finally:
        run.restore_cwd()


def test_an_ephemeral_that_neither_stands_nor_launches_is_absent_from_a_plan_only_root(tmp_path, monkeypatch):
    """An ephemeral instance this run does not launch and that does not stand is `count = 0` in a root that
    only plans; launched by the run, its toggle is back (spec 007: on docker's root, where spec 005 put it on
    AWS's and GCE carried it before)."""
    from harness import copy_config
    root = copy_config(tmp_path)
    _declare_ephemeral(root, DOCKER_INSTANCE)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    docker = run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation"
    try:
        run.ctx.config["apply_instances"] = []
        assert run.run(["instance-image"], apply=False).ok      # nothing applies instances: the docker root only plans
        tf = "\n".join(v for k, v in tree(docker).items() if LABEL in k)
        assert "count = 0" in tf, tf[:600]
        assert "var.ephemeral_present ? 1 : 0" not in tf
        run.ctx.config["apply_instances"] = [DOCKER]     # launched by this run: the toggle is back
        assert run.run(["instance-image"], apply=False, only=["none"]).ok
        tf2 = "\n".join(v for k, v in tree(docker).items() if LABEL in k)
        assert "count = var.ephemeral_present ? 1 : 0" in tf2, tf2[:600]
    finally:
        run.restore_cwd()


def test_release_and_retention_never_write_an_instance_roots_tfvars(tmp_path: Path, monkeypatch):
    from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
    from cs_image_system.contract.lifecycles import Lifecycle
    from cs_image_system.engine.release import RELEASE_LIFECYCLE
    from cs_image_system.engine.retention import RETENTION_LIFECYCLE
    run = FixtureRun(tmp_path, monkeypatch)
    ctx = None
    build = docker_id("container build 7")
    try:
        assert run.run(["instance-image"], apply=False).ok
        ctx = run.ctx
        docker_manifest(run, "instance-image", {DOCKER_IMAGE: build})
        ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
        ctx.image_builders[DOCKER_IMAGE_BUILDER].post_finalize_phase(ExecutionLifecyclePhase.IMAGE_GENERATION)
        ib = ctx.instance_builders[DOCKER_INSTANCE_BUILDER]
        for lc in (RELEASE_LIFECYCLE, RETENTION_LIFECYCLE):
            ctx.current_lifecycle = lc
            ib.pre_finalize_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
            assert list((run.generated / lc.name).rglob("*.tfvars")) == [], f"{lc.name} wrote an instance root's tfvars"
        ctx.current_lifecycle = Lifecycle.INSTANCE_IMAGE
        ib.pre_finalize_phase(ExecutionLifecyclePhase.INSTANCE_GENERATION)
        tfvars = (run.generated / "instance-image" / DOCKER_INSTANCE_BUILDER / "instance-generation"
                  / "instances.auto.tfvars")
        assert f'{LABEL}_image = "{build}"' in tfvars.read_text(), "the instance-image lifecycle still gets it"
    finally:
        if ctx is not None:        # a run that failed before binding it
            ctx.current_lifecycle = None
        run.restore_cwd()
