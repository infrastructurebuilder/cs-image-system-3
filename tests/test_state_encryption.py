# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Every S3 state backend the fixture declares encrypts its state
objects server-side, and the emission says so in every partial backend
configuration (``encrypt = true``). The flag was accepted ``false`` for
a day and then flipped; a root initialised before the flip
re-initialises with ``-reconfigure`` (the real-run init carries it).

Both cases that read the S3 backend are AWS-only (specification 007,
T040 carries them to the AWS family's repository): the encrypt rule is
the S3 backend's own. The core's half, that a ``local`` backend's file
carries ``path`` alone, is proven here on the docker roots' ``local-dev``.
"""
from __future__ import annotations

import re

import yaml
from harness import FIXTURE_CONFIG, REPO

GOLDEN = REPO / "tests" / "fixtures" / "golden" / "generated"


def test_every_declared_s3_backend_encrypts():
    declared = 0
    for path in sorted((FIXTURE_CONFIG / "cfg").glob("state-backends*.yml")):
        for backend in yaml.safe_load(path.read_text())["state_backends"]:
            if backend.get("type") == "s3":
                declared += 1
                assert backend.get("encrypt") is True, f"{path.name}: {backend['name']} does not encrypt"
    assert declared >= 2


def test_every_emitted_backend_configuration_encrypts():
    """Every S3 backend configuration encrypts its state objects. A
    `local` backend is a file on disk with no such setting: its
    file carries `path` alone, and the rule does not apply to it."""
    files = sorted(GOLDEN.rglob("*.tfbackend.hcl"))
    assert len(files) >= 6, "the golden carries a partial backend configuration per terraform root"
    types: dict[str, int] = {}
    for path in files:
        text = path.read_text()
        header = re.match(r"# Backend '[^']+' \((?P<type>[^)]+)\)", text)
        assert header, path.relative_to(GOLDEN)
        kind = header.group("type")
        types[kind] = types.get(kind, 0) + 1
        if kind == "local":
            assert re.search(r"^path\s*=", text, flags=re.M) and "encrypt" not in text, path.relative_to(GOLDEN)
        else:
            assert re.search(r"^encrypt\s*=\s*true$", text, flags=re.M), path.relative_to(GOLDEN)
    assert types.get("s3", 0) >= 4 and types.get("local", 0) >= 2, types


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
