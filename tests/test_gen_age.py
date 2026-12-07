# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The key maker, ``bin/gen_age.sh``: the files it writes, their modes and
lines, what it prints, what it refuses, and that the pair it makes opens a
value the kit encrypts to it (specification 019, FR-012; its data model,
"Key pair made by bin/gen_age.sh").

The script is a ``uv run --script`` with inline dependencies, and plain
Python too: these tests run it with the workspace's own interpreter, which
holds the library through the kit, so they need no index and no ephemeral
environment. Every run names a directory under the test's own ``tmp_path``.
"""
from __future__ import annotations

import stat
import subprocess
import sys
from pathlib import Path

import pytest
from harness import REPO

from cs_image_system.base.encryption import _identities_for, decrypt_marker, encrypt_value

GEN_AGE = REPO / "bin" / "gen_age.sh"


def _gen(*args: str) -> subprocess.CompletedProcess[str]:
    # umask 0: every mode a test reads comes from the script, none from the caller's umask
    return subprocess.run([sys.executable, str(GEN_AGE), *args], cwd=REPO, capture_output=True, text=True,
                          timeout=120, umask=0)


def _mode(path: Path) -> int:
    return stat.S_IMODE(path.stat().st_mode)


def _files(d: Path) -> dict[str, tuple[int, bytes]]:
    return {p.name: (_mode(p), p.read_bytes()) for p in sorted(d.iterdir())}


def test_a_new_holder_gets_its_pair_and_only_the_key_is_printed(tmp_path):
    k = tmp_path / "k"
    done = _gen("one", "--dir", str(k))
    assert done.returncode == 0, done.stderr
    assert len(done.stdout.splitlines()) == 1 and done.stdout.endswith("\n")
    key = done.stdout.strip()
    assert key.startswith("age1")
    assert _mode(k) == 0o700
    identity = k / "one.age-identity"
    assert _mode(identity) == 0o600
    created, holder, public, secret = identity.read_text().splitlines()
    assert created.startswith("# created: ")
    assert holder == "# holder: one" and public == f"# public key: {key}"
    assert secret.startswith("AGE-SECRET-KEY-1")
    recipient = k / "one.age-recipient"
    assert _mode(recipient) == 0o644 and recipient.read_text() == key + "\n"
    assert (k / "recipients.txt").read_text().splitlines() == [f"{key}  # one"]


def test_an_identity_is_never_replaced_without_force(tmp_path):
    k = tmp_path / "k"
    first = _gen("one", "--dir", str(k)).stdout.strip()
    before = _files(k)
    again = _gen("one", "--dir", str(k))
    assert again.returncode == 1 and again.stdout == ""
    assert _files(k) == before
    forced = _gen("one", "--dir", str(k), "--force")
    assert forced.returncode == 0, forced.stderr
    second = forced.stdout.strip()
    assert second.startswith("age1") and second != first
    assert f"# public key: {second}" in (k / "one.age-identity").read_text().splitlines()
    assert _mode(k / "one.age-identity") == 0o600
    assert (k / "one.age-recipient").read_text() == second + "\n"
    assert (k / "recipients.txt").read_text().splitlines() == [f"{first}  # one", f"{second}  # one"]


def test_a_label_names_the_holder_in_the_identity_and_the_recipients_list(tmp_path):
    k = tmp_path / "k"
    label = "Pat Trip <pat.trip@example.org>"                        # the script's own help example
    done = _gen("pat", "--label", label, "--dir", str(k))
    assert done.returncode == 0, done.stderr
    key = done.stdout.strip()
    assert f"# holder: {label}" in (k / "pat.age-identity").read_text().splitlines()
    assert (k / "recipients.txt").read_text().splitlines() == [f"{key}  # {label}"]


@pytest.mark.parametrize("holder", ["", "a/b", ".x"], ids=["empty", "slash", "dot"])
def test_a_holder_that_is_not_a_plain_name_is_refused(tmp_path, holder):
    k = tmp_path / "k"
    done = _gen(holder, "--dir", str(k))
    assert done.returncode == 2 and done.stdout == ""
    assert not k.exists()


def test_the_pair_opens_a_value_the_kit_encrypts_to_it(tmp_path):
    k = tmp_path / "k"
    key = _gen("one", "--dir", str(k)).stdout.strip()
    marker = encrypt_value("v", [key])
    assert decrypt_marker(marker, _identities_for(str(k / "one.age-identity"))) == "v"
