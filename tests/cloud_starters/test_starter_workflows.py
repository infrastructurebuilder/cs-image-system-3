# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The starter workflow's cases over the starters that take a write
identity: every starter but the docker one, each of which declares a family
released from its own repository, so ``tests/test_docs_examples.py``
renders only the docker starter and its cases run that branch alone.

Here, with the families installed (``just test-cloud-starters``), each of
those starters is rendered, and ``tests/test_docs_examples.py``'s own
checks run over it: the performing job's shape (the write identity taken
only when recording and just before the performing step,
``just ci-login-proof`` run before the read-only identity is taken back,
the OPA probe workflow with every starter that has OPA), and its gates
(none configured skips, a half-configured read side fails, a record
request names the write identity it lacks). The checks read the rendered
workflows and run their gate steps in bash; nothing reaches a cloud.
"""
from __future__ import annotations

from pathlib import Path

import pytest
from test_docs_examples import OWN_STANDARD, check_the_gates, check_the_perform_job

from cs_image_system.system.starters import STARTERS

#: every starter whose workflow takes a write identity
WRITING = [name for name in STARTERS if name != OWN_STANDARD]


@pytest.mark.parametrize("name", WRITING)
def test_the_perform_job_of_a_starter_with_a_write_identity(rendered_starters: Path, name: str):
    check_the_perform_job(rendered_starters, name)


@pytest.mark.parametrize("name", WRITING)
def test_the_gates_of_a_starter_with_a_write_identity(tmp_path: Path, rendered_starters: Path, name: str):
    check_the_gates(tmp_path, rendered_starters, name)
