# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Pins the exact emission for the frozen fixture (see ``tests/golden.py``
and GOLDEN.md).

A failure here means the generated IaC or meta-state changed. If the change
is intended, run ``just golden-regen`` and review the fixture diff.
"""
from __future__ import annotations

import difflib

import pytest
from golden import GOLDEN, current_output
from harness import FixtureRun, copy_config, tree

from cs_image_system.system import testing as kit

#: base images that name an image builder and runtimes nothing declares: a load that read them would refuse the tree
INERT_BASE_IMAGES = """---
base_images:
  - name: never-read
    type: no-such-image-builder
    is_default: true
    runtimes:
      - runtime: no-such-runtime
      - runtime: no-such-runtime-either
"""


@pytest.fixture(scope="module")
def output(tmp_path_factory):
    mp = pytest.MonkeyPatch()
    try:
        yield current_output(tmp_path_factory.mktemp("golden"), mp)
    finally:
        mp.undo()


def test_output_matches_golden_tree(output):
    assert GOLDEN.is_dir(), "no golden tree; run `just golden-regen`"
    golden = tree(GOLDEN)
    problems: list[str] = []
    for rel in sorted(set(golden) | set(output)):
        if rel not in output:
            problems.append(f"missing from output: {rel}")
        elif rel not in golden:
            problems.append(f"new file not in golden: {rel}")
        elif golden[rel] != output[rel]:
            diff = "\n".join(difflib.unified_diff(
                golden[rel].splitlines(), output[rel].splitlines(),
                f"golden/{rel}", f"output/{rel}", lineterm="", n=2))
            problems.append(diff)
    assert not problems, "\n\n".join(problems) + "\n\n(run `just golden-regen` if intended)"


def test_a_base_images_file_is_read_by_no_load(output, tmp_path, monkeypatch):
    """``base_images/`` is registered as base-only and no load reads it: a
    copy of the fixture that holds such a file, naming a builder and
    runtimes nothing declares, loads and emits exactly what the fixture
    emits."""
    root = copy_config(tmp_path)
    (root / "base_images").mkdir()
    (root / "base_images" / "base-images1.yaml").write_text(INERT_BASE_IMAGES)
    run = FixtureRun(tmp_path, monkeypatch, config_root=root)
    try:
        summary = run.run("all", apply=True)
        assert summary.ok, summary.error
        assert kit.emitted(run.generated, run.meta_state) == output
    finally:
        run.restore_cwd()
