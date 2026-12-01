# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A local backend registered under a qualified word (specification 009,
SC-002) makes roots OpenTofu accepts: the collector labels the root's
backend and a consumer's remote-state data source with the kind's word, so
a full ``tofu init`` (never ``-backend=false``, which cannot see a wrong
backend type) succeeds offline, and the consumer validates. ``init`` is
given an empty ``-plugin-dir``, so a root that came to need a provider
download would fail here instead of reaching the network.

The core's isolated run (``just test-core``) fails on any skip, so this
case counts there: a machine without ``tofu`` fails the run."""
from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

import pytest

from cs_image_system.contract.state import BackendRegistration
from cs_image_system.hashicorp_utils.collector import TerraformCollector
from cs_image_system.local_state_plugin.local_state_models import LOCAL_KIND
from cs_image_system.system.testing.strict import tool

PRODUCER, CONSUMER = "producer", "consumer"


def _write_root(col: TerraformCollector, workspace: str, directory: Path) -> None:
    directory.mkdir()
    body = col.generate_terraform_block(workspace) + col.generate_remote_state_datasources(workspace)
    (directory / "main.tf").write_text("\n".join(body) + "\n")
    (directory / "root.tfbackend.hcl").write_text("\n".join(col.generate_backend_config(workspace)) + "\n")


def _tofu(directory: Path, env: dict[str, str], *args: str) -> subprocess.CompletedProcess[str]:
    tofu = tool("tofu", "brew install opentofu (other systems: https://opentofu.org/docs/intro/install/)")
    return subprocess.run([tofu, *args], cwd=directory, env=env, capture_output=True, text=True, timeout=120)


@pytest.mark.parametrize("word", ["local-state/local", "twin/local"])
def test_roots_of_a_qualified_local_backend_initialise_under_opentofu(word: str, tmp_path: Path):
    state_dir = tmp_path / "state"
    col = TerraformCollector(backends_enabled=True)
    col.register_backend(BackendRegistration(name="local-dev", type=word, kind=LOCAL_KIND,
                                             settings={"path": str(state_dir)}))
    col.set_backend(PRODUCER, "local-dev")
    col.set_backend(CONSUMER, "local-dev")
    col.reference_remote_state(CONSUMER, PRODUCER)
    record = col.backend_record(PRODUCER)
    assert record is not None and record["type"] == word   # the record keeps the registered word
    env = {"PATH": os.environ["PATH"], "HOME": str(tmp_path), "TF_IN_AUTOMATION": "1"}
    no_providers = tmp_path / "no-providers"   # empty: init may not download a provider
    no_providers.mkdir()

    for workspace in (PRODUCER, CONSUMER):
        root = tmp_path / workspace
        _write_root(col, workspace, root)
        init = _tofu(root, env, "init", "-input=false", "-no-color", f"-plugin-dir={no_providers}",
                     "-backend-config=root.tfbackend.hcl")
        assert init.returncode == 0, init.stdout + init.stderr
        kept = json.loads((root / ".terraform" / "terraform.tfstate").read_text())
        assert kept["backend"]["type"] == "local"
        assert kept["backend"]["config"]["path"] == f"{state_dir}/{workspace}.tfstate"

    # the consumer's remote-state data source names a backend OpenTofu knows
    validate = _tofu(tmp_path / CONSUMER, env, "validate", "-no-color")
    assert validate.returncode == 0, validate.stdout + validate.stderr
