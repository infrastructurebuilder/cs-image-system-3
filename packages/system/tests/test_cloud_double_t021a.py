# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The package steps of a bake that only a cloud-shaped runtime emits run
through the step runner, proven on the test kit's cloud double with no
provider installed (specification 007, research R6).

A docker bake installs no storage prerequisite (a docker volume declares
none) and bakes in no session agent (a docker session is ``exec``), so
the shared suite's case (``tests/test_bake_steps.py``) proves the OS
update there and this one proves the other two on the double the core
fixture declares: its base ``base-aloft-10`` bakes the prerequisites of
the storage types it declares (``bucket``, ``disk``) and the agent of the
runtime's session mechanism. A step that writes the package database
carries the runner's execute command; the settle, the in-bake
verification and the finalization read it and do not.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from cs_image_system.base import bake_steps
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import cloud_double, double
from cs_image_system.tofu_roots import testing as roots_testing

HERE = Path(__file__).resolve().parent
FIXTURE = HERE / "fixture"
IMAGE_BUILDER = "pckr-aloft"                 # the double's image builder in the core fixture


@pytest.fixture
def builds(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Every build block a bake of the core fixture emits, with both doubles registered."""
    root = kit.copy_fixture(FIXTURE, tmp_path, "config")
    run = kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, config_root=root,
                  stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
    try:
        summary = run.run(["base-image", "instance-image"], apply=False)
        assert summary.ok, summary.validation_errors or summary.error
        return {str(p.relative_to(run.generated)): p.read_text() for p in run.generated.rglob("*-build.pkr.hcl")}
    finally:
        run.restore_cwd()


def _provisioners(text: str) -> list[tuple[str, str]]:
    """(comment, block) for every shell provisioner, in order."""
    found = []
    for m in re.finditer(r'^[ \t]*provisioner "shell" \{\n(.*?)^[ \t]*\}\n', text, re.S | re.M):
        before = text[:m.start()].rstrip("\n").splitlines()
        comment = before[-1].strip() if before and before[-1].strip().startswith("#") else ""
        found.append((comment, m.group(1)))
    return found


def test_every_package_step_the_system_emits_runs_through_the_runner(builds: dict[str, str]):
    """The storage prerequisites and the session agent: each block carries
    the execute command. Verification and finalization read the package
    database, never write it, and are left as they were."""
    assert any(Path(p).parts[1] == IMAGE_BUILDER for p in builds), sorted(builds)
    line = bake_steps.execute_command_line("").strip()
    seen: set[str] = set()
    for path, text in builds.items():
        for comment, block in _provisioners(text):
            packages = re.search(r"\b(dnf|yum|apt-get|rpm --import|zypper)\b", block)
            if "the build machine settles" in comment or "in-bake verification" in comment \
                    or "runtime bake finalization" in comment:
                assert "execute_command" not in block, f"{path}: {comment}"
                continue
            if packages:
                assert line in block, f"{path}: a package step outside the runner: {comment or block[:120]}"
                seen.add(comment.split("(")[0].split("'")[0].strip("# ").split(" for ")[0])
    assert {"storage type", "debug session mechanism"} <= seen, seen
