# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Encrypted configuration values.

A value anywhere in the tree may be ENC[age:<base64>]; a field declared
EncryptedStr decrypts it at load with the identity in CSIS_CONFIG_IDENTITY,
element by element for collections, and hides the plaintext in reprs. The
frozen fixture's rosters are encrypted with its committed TEST identity and
the golden is byte-identical -- proven by tests/test_golden.py; these
tests pin the mechanism.
"""
from __future__ import annotations

import base64
import json
import os
import subprocess
import sys
from dataclasses import field
from pathlib import Path

import pyrage
import pytest
from harness import FIXTURE_CONFIG, FixtureRun, copy_config
from pydantic import ValidationError
from pydantic.dataclasses import dataclass

from cs_image_system.base.encryption import (
    _FORMS,
    IDENTITY_ENV,
    INLINE_MARKER_RE,
    MARKER_PREFIX,
    MARKER_RE,
    Decrypted,
    EncryptedStr,
    MissingIdentityError,
    decrypt_marker,
    encrypt_fields_in_text,
    encrypt_value,
    identities_from_env,
    is_marker,
    recipients_from_config,
    rotate_text,
)
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG


def _keypair():
    identity = pyrage.x25519.Identity.generate()
    return identity, str(identity.to_public())


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class _Model:
    email: EncryptedStr
    members: set[EncryptedStr] = field(default_factory=set)
    labels: dict[str, EncryptedStr] = field(default_factory=dict)
    plain: EncryptedStr = "untouched"


def test_marked_values_decrypt_element_by_element_and_hide_in_reprs(monkeypatch):
    k, pub = _keypair()
    monkeypatch.setenv(IDENTITY_ENV, str(k))
    m = _Model(email=encrypt_value("bob@example.com", [pub]),
               members={encrypt_value("alice", [pub]), "carol"},
               labels={"team": encrypt_value("coops", [pub]), "env": "test"})
    assert m.email == "bob@example.com" and isinstance(m.email, Decrypted)
    assert m.members == {"alice", "carol"} and m.labels == {"team": "coops", "env": "test"}
    assert repr(m.email) == "Decrypted('***')" and "bob@" not in repr(m)
    assert f"{m.email}" == "bob@example.com"                     # a str in every use
    assert m.plain == "untouched" and not isinstance(m.plain, Decrypted)


def test_a_marked_value_with_no_identity_is_refused_naming_the_variable(monkeypatch):
    _, pub = _keypair()
    monkeypatch.delenv(IDENTITY_ENV, raising=False)
    with pytest.raises(ValidationError, match=IDENTITY_ENV):
        _Model(email=encrypt_value("hidden@example.com", [pub]))
    with pytest.raises(MissingIdentityError):
        decrypt_marker(encrypt_value("x", [pub]))


def test_a_value_encrypted_to_someone_else_is_refused_without_the_plaintext(monkeypatch):
    mine, _ = _keypair()
    _, theirs = _keypair()
    monkeypatch.setenv(IDENTITY_ENV, str(mine))
    with pytest.raises(ValidationError) as ei:
        _Model(email=encrypt_value("hidden@example.com", [theirs]))
    assert "other recipients" in str(ei.value) and "hidden@" not in str(ei.value)


def test_the_identity_may_be_a_file_or_a_directory(monkeypatch, tmp_path):
    k, pub = _keypair()
    d = tmp_path / "age"; d.mkdir()
    (d / "me.age-identity").write_text(f"# public key: {pub}\n{str(k)}\n")
    marker = encrypt_value("v", [pub])
    monkeypatch.setenv(IDENTITY_ENV, str(d / "me.age-identity"))
    assert decrypt_marker(marker) == "v"
    monkeypatch.setenv(IDENTITY_ENV, str(d))
    assert decrypt_marker(marker) == "v"


def test_a_directory_tries_each_identity_and_counts_them_when_none_opens(monkeypatch, tmp_path):
    k, pub = _keypair()
    other, _ = _keypair()
    _, stranger = _keypair()
    d = tmp_path / "age"; d.mkdir()
    (d / "a.age-identity").write_text(f"{str(other)}\n")                # sorts first and does not open it
    (d / "me.age-identity").write_text(f"{str(k)}\n")
    monkeypatch.setenv(IDENTITY_ENV, str(d))
    assert decrypt_marker(encrypt_value("v", [pub])) == "v"
    with pytest.raises(ValueError) as ei:
        decrypt_marker(encrypt_value("v", [stranger]))
    assert not isinstance(ei.value, MissingIdentityError)
    assert IDENTITY_ENV in str(ei.value) and "2 tried" in str(ei.value)


def test_multiple_recipients_each_open_the_same_value(monkeypatch):
    a, pa = _keypair(); b, pb = _keypair(); c, _ = _keypair()
    marker = encrypt_value("shared", [pa, pb])
    assert is_marker(marker)
    for k in (a, b):
        monkeypatch.setenv(IDENTITY_ENV, str(k))
        assert decrypt_marker(marker) == "shared"
    monkeypatch.setenv(IDENTITY_ENV, str(c))
    with pytest.raises(ValueError, match="other recipients"):
        decrypt_marker(marker)


def _armored(marker: str) -> str:
    """``marker`` with its age file in age's ASCII armor (the text form the
    ``age`` tool writes with ``-a``): the armor's first line, the file in
    standard base64 in 64-column lines, the armor's last line; that text is
    the new marker's payload."""
    m = MARKER_RE.match(marker)
    assert m
    body = m.group(1)                                                   # the binary file, in standard base64
    text = ("-----BEGIN AGE ENCRYPTED FILE-----\n"
            + "".join(body[i:i + 64] + "\n" for i in range(0, len(body), 64))
            + "-----END AGE ENCRYPTED FILE-----\n")
    return MARKER_PREFIX + base64.b64encode(text.encode("ascii")).decode("ascii") + "]"


def test_an_armored_value_is_refused_as_one_no_identity_opens(monkeypatch):
    k, pub = _keypair()
    monkeypatch.setenv(IDENTITY_ENV, str(k))
    armored = _armored(encrypt_value("v", [pub]))
    assert is_marker(armored)
    with pytest.raises(ValueError, match=IDENTITY_ENV) as ei:          # the right identity, the binary form only
        decrypt_marker(armored)
    assert not isinstance(ei.value, MissingIdentityError)


#: A key line the library cannot read: the prefix, and a payload that is no key.
_BAD_KEY_LINE = "AGE-SECRET-KEY-1QQQQ"


def test_a_key_the_library_cannot_read_in_the_variable_is_refused(monkeypatch):
    _, pub = _keypair()
    marker = encrypt_value("v", [pub])
    monkeypatch.setenv(IDENTITY_ENV, _BAD_KEY_LINE)
    with pytest.raises(ValueError) as ei:
        decrypt_marker(marker)
    assert not isinstance(ei.value, MissingIdentityError)              # a damaged key, not a missing one
    assert isinstance(ei.value.__cause__, pyrage.IdentityError)
    assert IDENTITY_ENV in str(ei.value)


def test_a_key_the_library_cannot_read_in_an_identity_file_is_refused_naming_the_file(monkeypatch, tmp_path):
    _, pub = _keypair()
    marker = encrypt_value("v", [pub])
    bad = tmp_path / "bad.age-identity"
    bad.write_text(f"# public key: {pub}\n{_BAD_KEY_LINE}\n")
    monkeypatch.setenv(IDENTITY_ENV, str(bad))
    with pytest.raises(ValueError) as ei:
        decrypt_marker(marker)
    assert not isinstance(ei.value, MissingIdentityError)
    assert isinstance(ei.value.__cause__, pyrage.IdentityError)
    assert str(bad) in str(ei.value)


#: An SSH public key line, well formed (the key type, then a 32-byte key), for a
#: synthetic holder: the kit never took one as a recipient.
_SSH_RECIPIENT = ("ssh-ed25519 "
                  + base64.b64encode(b"\x00\x00\x00\x0bssh-ed25519\x00\x00\x00\x20" + bytes(range(32))).decode("ascii")
                  + " one@example.invalid")


@pytest.mark.parametrize("recipient", [_SSH_RECIPIENT, "age1qqqq"], ids=["ssh-key", "damaged-age1"])
def test_a_recipient_the_library_cannot_read_is_refused_naming_it(recipient):
    with pytest.raises(ValueError) as ei:
        encrypt_value("x", [recipient])
    assert recipient in str(ei.value)


#: The all-zero X25519 key, a point of small order, in a well-formed ``age1…``.
_SMALL_ORDER_RECIPIENT = "age1qqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqqq5cu47z"


def test_a_recipient_of_small_order_is_refused_before_the_library_encrypts(capfd):
    pyrage.x25519.Recipient.from_str(_SMALL_ORDER_RECIPIENT)            # the library reads it
    with pytest.raises(ValueError) as ei:
        encrypt_value("x", [_SMALL_ORDER_RECIPIENT])
    assert _SMALL_ORDER_RECIPIENT in str(ei.value)
    assert capfd.readouterr().err == ""                                  # no panic from the library


def test_a_secret_key_given_as_a_recipient_is_refused_without_repeating_it():
    k, _ = _keypair()
    with pytest.raises(ValueError) as ei:
        encrypt_value("x", [str(k)])
    assert "encryption.recipients" in str(ei.value)
    assert str(k) not in str(ei.value) and str(k)[16:] not in str(ei.value)


def test_no_recipients_is_refused_naming_where_they_are_declared():
    with pytest.raises(ValueError) as ei:
        encrypt_value("x", [])
    assert "encryption.recipients" in str(ei.value)


def test_encrypt_fields_in_text_is_textual_and_element_wise(monkeypatch):
    k, pub = _keypair()
    monkeypatch.setenv(IDENTITY_ENV, str(k))
    text = ("# keep this comment\n"
            "groups:\n"
            "  - name: x   # group name stays\n"
            "    members:\n"
            "      - alice\n"
            "      - 'bob'      # quoted\n"
            "    admins: []\n"
            "    description: \"{{ group.name }} group\"\n"
            "users:\n"
            "  - name: carol\n"
            "    email: carol@example.com\n")
    out, n = encrypt_fields_in_text(text, ["members", "email"], [pub])
    assert n == 3
    assert "# keep this comment" in out and "name: x   # group name stays" in out
    assert "admins: []" in out and "{{ group.name }}" in out          # flow list and template untouched
    assert "- alice" not in out and "carol@example.com" not in out
    markers = [l.split("- ", 1)[1].split("  #")[0] for l in out.splitlines() if l.strip().startswith("- ENC[")]
    assert [decrypt_marker(m) for m in markers] == ["alice", "bob"]
    assert "      # quoted" in out or "# quoted" in out                 # the trailing comment survives
    again, n2 = encrypt_fields_in_text(out, ["members", "email"], [pub])
    assert n2 == 0 and again == out                                     # already-marked values are left alone


def test_rotate_text_reencrypts_every_marker_to_the_new_recipients(monkeypatch):
    old, pold = _keypair(); new, pnew = _keypair()
    text = f"a: {encrypt_value('one', [pold])}\nb:\n  - {encrypt_value('two', [pold])}\n"
    out, n = rotate_text(text, [old], [pnew])
    assert n == 2
    monkeypatch.setenv(IDENTITY_ENV, str(new))
    vals = [decrypt_marker(t) for t in out.split() if t.startswith("ENC[")]
    assert vals == ["one", "two"]
    with pytest.raises(ValueError):                                     # the wrong identity opens nothing, returns nothing
        rotate_text(text, [new], [pnew])


def test_the_fixture_rosters_are_encrypted_and_load_to_the_same_people(tmp_path, monkeypatch):
    users = (FIXTURE_CONFIG / "groups" / "users.yaml").read_text()
    assert "ENC[age:" in users and "@" not in "".join(l for l in users.splitlines() if not l.strip().startswith("#"))
    run = FixtureRun(tmp_path, monkeypatch)                                  # stub_environment sets the fixture identity
    try:
        groups = {g.get_name(): g for g in run.ctx.groups}
        assert all(isinstance(m, Decrypted) for m in groups["stofs"].members)
        assert "avery.alpha" in groups["stofs"].members
        users_by_name = {u.get_name().lower(): u for u in run.ctx.users}   # names load to their safe form
        assert "blake.bravo" in users_by_name
        assert users_by_name["blake.bravo"].email == "Blake.Bravo@example.com"
        assert repr(users_by_name["blake.bravo"].email) == "Decrypted('***')"
    finally:
        run.restore_cwd()


def test_the_cli_encrypts_and_decrypts_against_the_configurations_recipients(tmp_path, monkeypatch):
    from typer.testing import CliRunner

    from cs_image_system.system.cli import app
    monkeypatch.setenv(IDENTITY_ENV, str(FIXTURE_CONFIG / ".age-identity"))
    r = CliRunner().invoke(app, ["--root-dir", str(FIXTURE_CONFIG), "encrypt", "s3cret"])
    assert r.exit_code == 0, r.output
    marker = r.output.strip()
    assert is_marker(marker)
    r = CliRunner().invoke(app, ["--root-dir", str(FIXTURE_CONFIG), "decrypt", marker])
    assert r.exit_code == 0 and r.output == "s3cret"
    # --file/--field over a copy: in place, then the same people load
    copy = tmp_path / "g.yaml"
    copy.write_text("groups:\n  - name: g\n    members:\n      - alice\n")
    r = CliRunner().invoke(app, ["--root-dir", str(FIXTURE_CONFIG), "encrypt", "--file", str(copy), "--field", "members"])
    assert r.exit_code == 0, r.output
    assert "- alice" not in copy.read_text() and "ENC[age:" in copy.read_text()


# ------------------------------------------------- no warning (specification 019, FR-002)
#
# Each runs in a fresh interpreter under Python's `-W error`, so a warning raised
# anywhere on the way -- importing the library or anything it depends on included --
# is an exception, and the process fails.

FIXTURE_ROSTER = FIXTURE_CONFIG / "groups" / "users.yaml"
FIXTURE_RECIPIENTS = recipients_from_config(FIXTURE_CONFIG)

_ROUND_TRIP = """
import sys
from cs_image_system.base.encryption import decrypt_marker, encrypt_value
assert decrypt_marker(encrypt_value("no warning", sys.argv[1:])) == "no warning"
"""

_LOAD_THE_ROSTER = """
import sys
from pathlib import Path
import yaml
from cs_image_system.base.encryption import decrypt_tree
opened = set()
decrypt_tree(yaml.safe_load(Path(sys.argv[1]).read_text()), sys.argv[1], collect=opened)
assert opened
"""

_ROTATE_THE_ROSTER = """
import sys
from pathlib import Path
from cs_image_system.base.encryption import identities_from_env, rotate_text
text = Path(sys.argv[1]).read_text()
out, count = rotate_text(text, identities_from_env(), sys.argv[2:])
assert count and out != text
"""


def _under_warnings_as_errors(args: list[str], stdin: str | None = None) -> subprocess.CompletedProcess[str]:
    env = {**os.environ, IDENTITY_ENV: str(FIXTURE_CONFIG / ".age-identity")}
    return subprocess.run([sys.executable, "-W", "error", *args], input=stdin, env=env,
                          capture_output=True, text=True, timeout=300)


@pytest.mark.parametrize("code, args", [
    (_ROUND_TRIP, FIXTURE_RECIPIENTS),                                  # (a) encrypt, then decrypt
    (_LOAD_THE_ROSTER, [str(FIXTURE_ROSTER)]),                          # (c) what a load and `materialize` do
    (_ROTATE_THE_ROSTER, [str(FIXTURE_ROSTER), *FIXTURE_RECIPIENTS]),   # (d) what `reencrypt` does
], ids=["round-trip", "decrypt-tree", "rotate-text"])
def test_encrypting_decrypting_and_rotating_raise_no_warning(code, args):
    done = _under_warnings_as_errors(["-c", code, *args])
    assert done.returncode == 0, done.stderr
    assert done.stderr == ""


def test_the_decrypt_command_a_generated_root_runs_raises_no_warning():
    # (b) through the entry point, as each generated root's `data "external"` runs it at plan time
    marker = encrypt_value("plan-time secret", FIXTURE_RECIPIENTS)
    done = _under_warnings_as_errors(["-c", "from cs_image_system.system.cli import app; app()", "decrypt", "--json"],
                                     stdin=json.dumps({"secret": marker, "plain": "as is"}))
    assert done.returncode == 0, done.stderr
    assert json.loads(done.stdout) == {"secret": "plan-time secret", "plain": "as is"}
    assert done.stderr == ""


# ---- a refused identity never repeats the key (specification 020)
#
# A refusal of CSIS_CONFIG_IDENTITY is asserted by its class, by what it never
# holds -- no run of 8 characters of a key's secret part, in any letter case --
# and by the names it carries (the variable, the forms); never by its sentences.
# Every key here is made for the test, or is the frozen fixture's public TEST key.

_KEY_PREFIX = "AGE-SECRET-KEY-1"


def _secret_runs(key: str) -> set[str]:
    """Every run of 8 characters of the key's secret part (what follows the
    prefix every key shares), lower-cased."""
    secret = key[len(_KEY_PREFIX):].lower()
    return {secret[i:i + 8] for i in range(len(secret) - 7)}


def _holds_part_of(key: str, text: str) -> bool:
    low = text.lower()
    return any(run in low for run in _secret_runs(key))


def _messages(exc: BaseException) -> str:
    """The message of ``exc`` and of every exception chained to it."""
    out: list[str] = []
    seen: set[int] = set()
    e: BaseException | None = exc
    while e is not None and id(e) not in seen:
        seen.add(id(e))
        out.append(str(e))
        e = e.__cause__ or e.__context__
    return "\n".join(out)


def _wrong_values(key: str) -> list[str]:
    """The recognised mistakes of FR-002 and their variants, each holding the key."""
    return [f'"{key}"', f"'{key}'", f'" {key} "',
            f"export CSIS_CONFIG_IDENTITY={key}", f'export CSIS_CONFIG_IDENTITY="{key}"',
            f"CSIS_CONFIG_IDENTITY={key}", f"CSIS_CONFIG_IDENTITY='{key}'",
            key.lower(), key[:20].lower() + key[20:], f"mine: {key}"]


_WRONG_IDS = ["double-quotes", "single-quotes", "quotes-and-spaces", "export", "export-quoted",
              "assignment", "assignment-quoted", "lower-case", "mixed-case", "other-text"]


def _cli(args: list[str], identity_value: str, stdin: str | None = None,
         cwd: Path | None = None) -> subprocess.CompletedProcess[str]:
    """The command line through its entry point, with the identity set to ``identity_value``."""
    env = {**os.environ, IDENTITY_ENV: identity_value}
    return subprocess.run([sys.executable, "-c", "from cs_image_system.system.cli import app; app()", *args],
                          input=stdin, env=env, cwd=cwd, capture_output=True, text=True, timeout=300)


def test_the_leak_check_finds_a_key_in_either_case_and_not_the_shared_prefix():
    k, _ = _keypair()
    assert _holds_part_of(str(k), str(k)) and _holds_part_of(str(k), str(k).lower())
    assert not _holds_part_of(str(k), _KEY_PREFIX)


@pytest.mark.parametrize("which", range(len(_WRONG_IDS)), ids=_WRONG_IDS)
def test_a_key_given_the_wrong_way_is_refused_without_repeating_it(which):
    k, _ = _keypair()
    with pytest.raises(MissingIdentityError) as ei:
        identities_from_env({IDENTITY_ENV: _wrong_values(str(k))[which]})
    assert not _holds_part_of(str(k), _messages(ei.value))
    assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


@pytest.mark.parametrize("damage", ["trailing-comment", "checksum", "truncated"])
def test_a_key_the_library_cannot_read_is_refused_without_repeating_it(damage):
    k, _ = _keypair()
    key = str(k)
    value = {"trailing-comment": key + " # mine",
             "checksum": key[:-3] + ("Q" if key[-3] != "Q" else "P") + key[-2:],
             "truncated": key[:-10]}[damage]
    with pytest.raises(ValueError) as ei:
        identities_from_env({IDENTITY_ENV: value})
    assert not isinstance(ei.value, MissingIdentityError)              # the library's refusal, as today
    assert isinstance(ei.value.__cause__, pyrage.IdentityError)
    assert not _holds_part_of(key, _messages(ei.value))


def test_a_path_that_names_nothing_is_named_in_its_refusal(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    for value in (str(tmp_path / "nowhere" / "me.age-identity"), "~/nowhere-020/me.age-identity", ".age-identiy"):
        with pytest.raises(MissingIdentityError) as ei:
            identities_from_env({IDENTITY_ENV: value})
        assert value in str(ei.value)
        assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


def test_any_other_refused_value_is_withheld(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(MissingIdentityError) as ei:
        identities_from_env({IDENTITY_ENV: "key.txt"})                  # no '/', and nothing of that name here
    assert "key.txt" not in str(ei.value)
    assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


def test_a_secret_part_without_its_prefix_and_a_name_too_long_are_withheld(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    k, _ = _keypair()
    for value in (str(k)[len(_KEY_PREFIX):], "Q" * 300):              # the second too long for a file's name
        with pytest.raises(MissingIdentityError) as ei:
            identities_from_env({IDENTITY_ENV: value})
        assert not _holds_part_of(str(k), _messages(ei.value)) and value[:8] not in _messages(ei.value)
        assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


@pytest.mark.parametrize("blank", [" ", "\t", "\n\n"], ids=["space", "tab", "blank-lines"])
def test_a_blank_value_is_not_set_and_never_the_current_directory(blank, tmp_path, monkeypatch):
    k, _ = _keypair()
    (tmp_path / "me.age-identity").write_text(f"{k}\n")                # an identity the current directory would offer
    monkeypatch.chdir(tmp_path)
    with pytest.raises(MissingIdentityError) as ei:
        identities_from_env({IDENTITY_ENV: blank})
    assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


#: The frozen fixture's public TEST key, for the command line's routes: the fixture's
#: markers and its configuration are encrypted to it.
_FIXTURE_KEY = next(line.strip() for line in (FIXTURE_CONFIG / ".age-identity").read_text().splitlines()
                    if line.startswith(_KEY_PREFIX))


@pytest.mark.parametrize("which", range(len(_WRONG_IDS)), ids=_WRONG_IDS)
def test_decrypt_refuses_a_key_given_the_wrong_way_without_printing_it(which, tmp_path):
    marker = encrypt_value("cli 020", FIXTURE_RECIPIENTS)
    done = _cli(["decrypt", marker], _wrong_values(_FIXTURE_KEY)[which], cwd=tmp_path)
    assert done.returncode == 1
    assert not _holds_part_of(_FIXTURE_KEY, done.stdout + done.stderr)
    assert IDENTITY_ENV in done.stderr


def test_a_generated_roots_decrypt_refuses_without_printing_the_key(tmp_path):
    marker = encrypt_value("cli 020", FIXTURE_RECIPIENTS)
    done = _cli(["decrypt", "--json"], f"export CSIS_CONFIG_IDENTITY={_FIXTURE_KEY}",
                stdin=json.dumps({"s": marker}), cwd=tmp_path)
    assert done.returncode == 1
    assert not _holds_part_of(_FIXTURE_KEY, done.stdout + done.stderr)
    assert IDENTITY_ENV in done.stderr


@pytest.mark.parametrize("verbose, code", [(False, 2), (True, 1)], ids=["load", "load-verbose"])
def test_a_load_refuses_a_quoted_key_without_printing_it(verbose, code, tmp_path):
    root = copy_config(tmp_path)                                        # a verbose load writes under the root's _private/
    args = ["--root-dir", str(root), *(["--verbose"] if verbose else []), "validate"]
    done = _cli(args, f'"{_FIXTURE_KEY}"', cwd=tmp_path)
    out = done.stdout + done.stderr
    assert done.returncode == code
    assert not _holds_part_of(_FIXTURE_KEY, out)                       # the traceback included, under --verbose
    assert IDENTITY_ENV in out


def test_reencrypt_refuses_a_quoted_key_without_printing_it(tmp_path):
    done = _cli(["--root-dir", str(copy_config(tmp_path)), "reencrypt", "--dry-run"], f'"{_FIXTURE_KEY}"', cwd=tmp_path)
    assert done.returncode == 1
    assert not _holds_part_of(_FIXTURE_KEY, done.stdout + done.stderr)
    assert IDENTITY_ENV in done.stderr


# ---- an identity file's content as the value: the fourth form (specification 020)

def _content(k, pub: str) -> str:
    """An identity file's content as age-keygen writes it: two comment lines, then the key."""
    return f"# created: 2026-12-07\n# public key: {pub}\n{k}\n"


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_an_identity_files_content_opens_values(newline):
    k, pub = _keypair()
    content = _content(k, pub).replace("\n", newline)
    assert decrypt_marker(encrypt_value("v", [pub]), identities_from_env({IDENTITY_ENV: content})) == "v"


def _opened(marker: str, identities) -> str:
    """What a marker gives: its plaintext, or the class of its refusal."""
    try:
        return "plaintext:" + decrypt_marker(marker, identities)
    except Exception as exc:                                            # the class is the result compared
        return "refused:" + type(exc).__name__


def test_the_content_opens_what_the_path_opens():
    path = FIXTURE_CONFIG / ".age-identity"
    by_path = identities_from_env({IDENTITY_ENV: str(path)})
    by_content = identities_from_env({IDENTITY_ENV: path.read_text()})
    markers = [m.group(0)
               for f in sorted(FIXTURE_CONFIG.rglob("*"))
               if f.is_file() and "_private" not in f.relative_to(FIXTURE_CONFIG).parts   # a run's output, never committed
               for m in INLINE_MARKER_RE.finditer(f.read_text(errors="replace"))]
    assert len(markers) >= 50                                           # 50 at specification 020, in 7 files
    for marker in markers:
        assert _opened(marker, by_content) == _opened(marker, by_path)


@pytest.mark.parametrize("newline", ["\n", "\r\n"], ids=["lf", "crlf"])
def test_content_whose_key_line_cannot_be_used_is_refused_as_a_files_text_is(newline):
    k, pub = _keypair()
    key = str(k)
    lower = _content(key.lower(), pub).replace("\n", newline)
    comments_only = f"# created: 2026-12-07{newline}# public key: {pub}{newline}"
    for content in (lower, comments_only):
        with pytest.raises(MissingIdentityError) as ei:
            identities_from_env({IDENTITY_ENV: content})
        assert not _holds_part_of(key, _messages(ei.value))
    damaged = _content(key[:-3] + ("Q" if key[-3] != "Q" else "P") + key[-2:], pub).replace("\n", newline)
    with pytest.raises(ValueError) as ei:
        identities_from_env({IDENTITY_ENV: damaged})
    assert not isinstance(ei.value, MissingIdentityError)              # the library's refusal, as a file's text gets
    assert not _holds_part_of(key, _messages(ei.value))


# ---- found at convergence (specification 020, T029, T030, T033, T034)

def test_a_file_or_directory_named_for_a_key_is_read_as_a_path(tmp_path):
    k, pub = _keypair()
    marker = encrypt_value("v", [pub])
    named_file = tmp_path / "ci-age-secret-key-1.age-identity"
    named_file.write_text(f"{k}\n")
    named_dir = tmp_path / "AGE-SECRET-KEY-store"
    named_dir.mkdir()
    (named_dir / "me.age-identity").write_text(f"{k}\n")
    for value in (str(named_file), str(named_dir)):
        assert decrypt_marker(marker, identities_from_env({IDENTITY_ENV: value})) == "v"


def test_a_key_of_a_kind_the_kit_does_not_read_is_refused_without_repeating_it():
    k, _ = _keypair()
    value = "AGE-SECRET-KEY-PQ-1" + str(k)[len(_KEY_PREFIX):]           # the shape of `age-keygen -pq`'s key
    with pytest.raises(MissingIdentityError) as ei:
        identities_from_env({IDENTITY_ENV: value})
    assert not _holds_part_of(str(k), _messages(ei.value))
    assert IDENTITY_ENV in str(ei.value) and _FORMS in str(ei.value)


def test_mask_refuses_a_quoted_key_without_printing_it(tmp_path):
    done = _cli(["--root-dir", str(copy_config(tmp_path)), "mask"], f'"{_FIXTURE_KEY}"', cwd=tmp_path)
    assert done.returncode == 1
    assert not _holds_part_of(_FIXTURE_KEY, done.stdout + done.stderr)
    assert IDENTITY_ENV in done.stderr


def test_materialize_refuses_a_quoted_key_without_printing_it(tmp_path):
    root = tmp_path / "root"
    (root / "generated").mkdir(parents=True)
    source = root / "generated" / "main.tf"
    source.write_text(f'secret = "{encrypt_value("cli 020", FIXTURE_RECIPIENTS)}"\n')
    done = _cli(["--root-dir", str(root), "materialize", str(source), str(tmp_path / "mirror" / "main.tf")],
                f'"{_FIXTURE_KEY}"', cwd=tmp_path)
    assert done.returncode == 1
    assert not _holds_part_of(_FIXTURE_KEY, done.stdout + done.stderr)
    assert IDENTITY_ENV in done.stderr


def test_a_load_meeting_a_damaged_key_line_prints_no_part_of_it(tmp_path):
    key = _FIXTURE_KEY
    damaged = key[:-3] + ("Q" if key[-3] != "Q" else "P") + key[-2:]
    content = f"# created: 2026-12-07\n{damaged}\n"
    done = _cli(["--root-dir", str(copy_config(tmp_path)), "validate"], content, cwd=tmp_path)
    assert done.returncode == 1                                         # the library's refusal: unclassified, a traceback
    assert not _holds_part_of(key, done.stdout + done.stderr)
