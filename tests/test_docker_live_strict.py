# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""`just test-docker-live` runs under the strict session.

Its pytest reads packages/docker-plugin/pyproject.toml, not the root's, so the root's
`-p cs_image_system.system.testing.strict` does not reach it; the recipe names the plugin
itself. Proven without a daemon: a run that selects no test (collection only, every test
deselected) exits 5 in plain pytest and 1 under the strict session.
"""
from __future__ import annotations

import subprocess

from harness import REPO, tool


def test_the_docker_live_leg_fails_a_run_that_ran_no_test():
    done = subprocess.run([tool("just"), "test-docker-live", "--collect-only", "-q", "-k", "no_test_has_this_name"],
                          cwd=REPO, capture_output=True, text=True)
    assert done.returncode == 1, done.stdout + done.stderr
