# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The launch script an instance starts with ends with the completion
marker, and the instance's declared ``userdata`` lines are its last act
before the marker, under ``set -e``, and a launch parameter.

The launch parameters and the template are the core's
(``cs_image_system.base.launch_params``); shown on the fixture's docker
container (``container-test``), whose instance root delivers the same
template (specification 007; these cases came from
``tests/test_aws_parity.py``, where they were shown on ``test2``).
"""
from __future__ import annotations

from pathlib import Path

import pytest

from tests.harness import DOCKER_INSTANCE, FixtureRun, copy_config


@pytest.fixture
def run(tmp_path: Path, monkeypatch):
    r = FixtureRun(tmp_path, monkeypatch, config_root=copy_config(tmp_path), dry_run=False)
    try:
        yield r
    finally:
        r.restore_cwd()


def test_user_data_ends_with_the_completion_marker(run):
    from cs_image_system.base.launch_params import compute_launch_params, user_data_template
    inst = next(i for i in run.ctx.instances if i.get_name() == DOCKER_INSTANCE)
    text = user_data_template(compute_launch_params(run.ctx, inst), run.ctx)
    assert text.rstrip().splitlines()[-1] == "date -u +%FT%TZ > /var/lib/csis/launch-applied"


def test_instance_userdata_runs_before_the_marker_and_is_a_launch_parameter(run):
    """The declared `userdata` lines are the last act before the completion
    marker, under `set -e` (a failing line = a failed startup), and
    they are part of the immutable launch parameters."""
    from cs_image_system.base.launch_params import compute_launch_params, user_data_template
    inst = next(i for i in run.ctx.instances if i.get_name() == DOCKER_INSTANCE)
    inst.userdata = "echo proof > /tmp/proof\nfalse"
    params = compute_launch_params(run.ctx, inst)
    assert params["userdata"] == "echo proof > /tmp/proof\nfalse"
    tail = user_data_template(params, run.ctx).rstrip().splitlines()[-5:]
    assert tail[0].startswith("# instance userdata") and tail[1:] == ["echo proof > /tmp/proof", "false",
                                                                     "mkdir -p /var/lib/csis", "date -u +%FT%TZ > /var/lib/csis/launch-applied"]
    inst.userdata = ""
    params = compute_launch_params(run.ctx, inst)
    assert "userdata" not in params and "userdata" not in user_data_template(params, run.ctx)
