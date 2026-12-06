# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A ``local`` state backend is a file on disk with no encryption setting:
every partial backend configuration the emission writes for one carries
``path`` alone.

The S3 backend's own rule (every declared S3 backend encrypts its state
objects server-side, and the emission says ``encrypt = true`` in every
partial backend configuration) is the AWS family's, proven in its own
repository (specification 007). The core's half is proven here on the
docker roots' ``local-dev``.
"""
from __future__ import annotations

import re

from harness import REPO

GOLDEN = REPO / "tests" / "fixtures" / "golden" / "generated"


def test_every_emitted_local_backend_configuration_carries_its_path_alone():
    """The core's half of the rule above, on the docker roots' `local-dev`:
    a `local` backend is a file on disk, so its partial configuration
    carries `path` and no encryption setting, whatever other types the
    tree declares."""
    local = []
    for path in sorted(GOLDEN.rglob("*.tfbackend.hcl")):
        text = path.read_text()
        header = re.match(r"# Backend '[^']+' \((?P<type>[^)]+)\)", text)
        assert header, path.relative_to(GOLDEN)
        if header.group("type") == "local":
            local.append(path.relative_to(GOLDEN))
            assert re.search(r"^path\s*=", text, flags=re.M) and "encrypt" not in text, path.relative_to(GOLDEN)
    assert len(local) >= 2, local
