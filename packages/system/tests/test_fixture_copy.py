# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A test's copy of a fixture holds none of a run's output (specification 021).

A run against a fixture in place leaves output in it: a verbose load's
dump under ``_private/``, the provider cache, a local state backend's
state files. Every test works on the test kit's copy, so the copy
leaves that output behind, at any depth, and copies everything else as
before. Held over a fixture each test makes in its own temporary
directory, and over the package's committed fixture; nothing here writes
into a committed fixture.
"""
from __future__ import annotations

from fnmatch import fnmatch
from pathlib import Path

from cs_image_system.system.testing import copy_fixture

FIXTURE = Path(__file__).resolve().parent / "fixture"

#: what a copy never holds (specification 021's data model), written out
#: here rather than taken from the code under test
LEFT_OUT = ("generated", "meta-state", ".git", ".DS_Store",
            "_private", ".tofu-plugin-cache", "*.tfstate", "*.tfstate.*")

#: the files the copy keeps
KEPT = {"cfg/_config.yml", "images/kept.yml", "state/README.md"}

#: a run's output: each name specification 021 adds, at the top and one
#: level down, and a local state backend's own layout; then two names the
#: copy already left out before it
RUN_OUTPUT = (
    "_private/YAML_DUMP.yaml", "images/_private/x",
    ".tofu-plugin-cache/x", "images/.tofu-plugin-cache/x",
    "a.tfstate", "images/b.tfstate",
    "a.tfstate.backup", "images/c.tfstate.backup",
    "state/d.tfstate", "state/d.tfstate.backup",
    "meta-state/x.yaml", "generated/x.tf",
)


def _files(root: Path) -> set[str]:
    return {p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}


def _left_out(relative: str) -> bool:
    return any(fnmatch(part, name) for part in relative.split("/") for name in LEFT_OUT)


def test_a_copy_leaves_a_runs_output_behind_at_any_depth(tmp_path: Path):
    fixture = tmp_path / "fixture"
    for relative in (*KEPT, *RUN_OUTPUT):
        path = fixture / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("id: copy-test\n" if relative == "cfg/_config.yml" else "x\n")

    copy = copy_fixture(fixture, tmp_path / "out")

    assert _files(copy) == KEPT
    assert not [p for p in copy.rglob("_private")], "no _private directory, at any depth"


def test_a_clean_fixture_is_copied_file_for_file(tmp_path: Path):
    copy = copy_fixture(FIXTURE, tmp_path)

    # what lies in the fixture on this machine, less anything under a left-out name
    # (a run's output left there must not fail this case)
    expected = {relative for relative in _files(FIXTURE) if not _left_out(relative)}
    assert _files(copy) == expected
    rewritten = {"cfg/_config.yml", "cfg/runtime-builders.yml"}
    for relative in expected - rewritten:
        assert (copy / relative).read_bytes() == (FIXTURE / relative).read_bytes(), relative
