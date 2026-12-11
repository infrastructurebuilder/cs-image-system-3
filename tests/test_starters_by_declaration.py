# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Which starters this repository's tests render: the ones whose declared
`type:` words the installed plugins register, by the umbrella's extras
table, never a list kept by hand and never a skip. A starter that declares
a provider this repository no longer holds is tested where that provider
is installed (spec 005, research R11)."""
from __future__ import annotations

import starter_support as support

from cs_image_system.system import starters


def test_every_starter_renders_while_every_extra_is_installed(monkeypatch):
    every = {extra for name in starters.STARTERS for extra in support.extras_a_starter_needs(name)}
    monkeypatch.setattr(support, "installed_extras", lambda: every)
    assert support.starters_this_workspace_renders() == list(starters.STARTERS)


def test_a_starter_declaring_an_absent_extra_is_selected_out(monkeypatch):
    monkeypatch.setattr(support, "installed_extras", lambda: {"aws", "docker", "okta", "packer"})
    chosen = support.starters_this_workspace_renders()
    assert "standard-gce" not in chosen and "complete" not in chosen
    assert {"standard-aws", "standard-aws-posix", "standard-docker"} <= set(chosen)


def test_each_starter_needs_at_least_one_extra():
    for name in starters.STARTERS:
        assert support.extras_a_starter_needs(name), name     # every starter declares a provider


def test_a_word_is_read_with_its_classification(monkeypatch):
    """An executable's ``type: tofu`` names a version checker, not the AWS
    family's instance builder: a word maps to an extra only under the
    classification its plugin registers it for (spec 007, research R9)."""
    assert support.extras_a_starter_needs("standard-docker") == {"docker", "packer"}
    assert "aws" not in support.extras_a_starter_needs("standard-gce")
    monkeypatch.setattr(support, "installed_extras", lambda: {"docker", "packer"})
    assert "standard-docker" in support.starters_this_workspace_renders()


def test_the_aws_familys_starters_are_selected_out_here_and_rendered_with_the_families_layered_in():
    """Spec 007, T066: with the AWS family absent (released from its own
    repository, not installed by `just init`), the starters this workspace
    renders exclude the three that declare it and include its own docker
    starter; none of the three is skipped: each is rendered, validated and
    dry-run by tests/cloud_starters (`just test-cloud-starters`, T065)."""
    import ast

    assert "aws" not in support.installed_extras()
    chosen = set(support.starters_this_workspace_renders())
    absent = {"standard-aws", "standard-aws-posix", "complete"}
    assert "standard-docker" in chosen and not absent & chosen, sorted(chosen)
    named = {node.value for path in (support.REPO / "tests" / "cloud_starters").glob("test_*.py")
             for node in ast.walk(ast.parse(path.read_text()))
             if isinstance(node, ast.Constant) and isinstance(node.value, str)}
    assert absent <= named, sorted(absent - named)
