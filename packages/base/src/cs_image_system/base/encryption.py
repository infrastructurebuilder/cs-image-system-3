# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Encrypted configuration values.

A value anywhere in the configuration may be the element-level marker

    ENC[age:<base64 of a standard age-encryption.org/v1 file>]

encrypted to every recipient listed in ``cfg/_config.yml`` under
``encryption.recipients`` (age X25519 public keys, ``age1…``). A field
declared :data:`EncryptedStr` decrypts such a value at load with the
identity the environment supplies in :data:`IDENTITY_ENV` -- the
``AGE-SECRET-KEY-1…`` string itself, the path of an identity file in the
age-keygen layout, such a file's content (its comment lines, then its key
line), or a directory of ``*.age-identity`` files, each tried until one
opens the value. An unmarked value passes through untouched; a marked
value with no identity is a load-time refusal naming the variable, never a
silent plaintext. A refusal of the variable's value never repeats a value
that could hold a key: it names a file or a directory, and a path that is
not there, and otherwise says what was wrong without the value. The type
composes: ``list[EncryptedStr]`` and ``set[EncryptedStr]`` decrypt each
element on its own, so a roster is encrypted entry by entry and a diff
shows which entry changed.

The decrypted value is a :class:`Decrypted` -- a ``str`` in every use, but
its ``repr`` hides the text so a model dump in a log or an error never
shows it. The base64 in a marker is a binary age file, the form the ``age``
tool reads and writes, so the tool and the loader interoperate: ``age -d -i
<identity file>`` opens the decoded base64, and a file the tool wrote, put in
a marker, loads. The tool's armored (text) form is refused, as a value no
identity opens.
"""
from __future__ import annotations

import base64
import os
import re
from functools import lru_cache
from pathlib import Path
from typing import Any, Iterable

import pyrage

from cs_image_system.contract.hcl import emitted

# The marker's shape, ``is_marker``, ``Decrypted`` and the field type
# ``EncryptedStr`` are the contract's (`contract.secrets`); this path keeps
# them, and installs the decoder below.
from cs_image_system.contract.secrets import (  # noqa: F401
    MARKER_PREFIX,
    MARKER_RE,
    Decrypted,
    EncryptedStr,
    is_marker,
    register_secret_decoder,
)

IDENTITY_ENV = "CSIS_CONFIG_IDENTITY"
#: The forms :data:`IDENTITY_ENV` takes, worded once for every refusal that lists them.
_FORMS = ("the AGE-SECRET-KEY-1 string, an identity file, an identity file's content, "
          "or a directory of *.age-identity files")
INLINE_MARKER_RE = re.compile(r"ENC\[age:([A-Za-z0-9+/=]+)\]")


class MissingIdentityError(ValueError):
    pass


class EncryptedKeyError(ValueError):
    """A marker used as a MAPPING KEY. Keys select, dedupe and name things --
    list entries are deduped by ``name``, concrete classes dispatch on
    ``type``, generated directories are named from both -- so a key must be
    readable without an identity."""


class InlineMarkerError(ValueError):
    """A marker EMBEDDED in a longer string. Only a whole value decrypts: a
    composite carries no single ciphertext, so the emission could not refer to
    one and would write the secret in clear."""


#: Declared here, before the PyYAML representer that consults them; the store
#: itself is populated by the walk further down. Shared by every run in the
#: process, as :data:`_OPENED` is: a key more only writes a value as ciphertext.
_OPENED_KEYS: dict[str, set[str]] = {}

#: Public by decision: "no declared-encrypted value other than a
#: USERNAME in clear". A username is emitted as a quoted literal in the identity
#: root's group module call and stands in the identity read-model, because it is the
#: join key between a roster and an access grant. Every other decrypted value
#: is refused in the emission and recorded as ciphertext.
PUBLIC_BY_DECISION_KEYS: frozenset[str] = frozenset({"name", "members", "admins"})


def _represent_decrypted(dumper, value):
    """PyYAML refuses a ``str`` subclass, so a decrypted value needs a
    representer. It writes what it READ: the ciphertext the value
    came from, so a record carries the same marker the configuration does and
    a rotation moves both together.

    A value that is public BY DECISION is the exception and is written in
    clear -- a username is the join key between a roster and an access grant,
    and a read-model whose rosters were ciphertext could not serve the purpose
    it exists for. The engine's public-safe check and the plaintext-set scan
    on every write remain the backstops."""
    marker = getattr(value, "marker", "")
    text = str(value)
    if marker and not (_OPENED_KEYS.get(text, set()) <= PUBLIC_BY_DECISION_KEYS):
        return dumper.represent_str(marker)
    return dumper.represent_str(text)


try:
    import yaml as _yaml
    for _dumper in (_yaml.SafeDumper, _yaml.Dumper):
        _dumper.add_representer(Decrypted, _represent_decrypted)
except ImportError:                                  # pragma: no cover
    pass


# ---------------------------------------------------------------- identities

def _parse_identity_text(text: str, source: str):
    for line in text.splitlines():
        line = line.strip()
        if line.startswith("AGE-SECRET-KEY-1"):
            try:
                return pyrage.x25519.Identity.from_str(line)
            except pyrage.IdentityError as exc:         # the library's own class is no ValueError
                raise ValueError(f"{source}: its AGE-SECRET-KEY-1 line is not a usable identity ({exc})") from exc
    raise MissingIdentityError(f"{source}: no AGE-SECRET-KEY-1 line")


def _key_given_the_wrong_way(value: str) -> MissingIdentityError:
    """The refusal of a value that holds a key the kit cannot read as given:
    each recognised mistake named with what to give instead, and never the
    value, nor any part of it."""
    assignment = f"{IDENTITY_ENV}=" in value or value.startswith("export ")
    after = value.partition("=")[2].lstrip() if assignment else ""
    mistakes = []
    if "age-secret-key-1" not in value.lower():       # AGE-SECRET-KEY-PQ-1..., from `age-keygen -pq`, say
        mistakes.append("it is not a kind of key the kit reads: give an X25519 key (AGE-SECRET-KEY-1...), "
                        "as age-keygen writes it without -pq")
    if assignment:
        mistakes.append(f"it is a whole assignment: give only what follows {IDENTITY_ENV}=")
    if value.startswith(("'", '"')) or after.startswith(("'", '"')):
        mistakes.append("it is in quotes: give the key without them")
    if "age-secret-key-1" in value.lower() and "AGE-SECRET-KEY-1" not in value:
        mistakes.append("its letters are not in capitals: give the key as age-keygen wrote it")
    if not mistakes:
        mistakes.append("it holds a key with other text: give the key alone")
    return MissingIdentityError(
        f"{IDENTITY_ENV} holds an age key the kit cannot read as given, so its value is not shown -- "
        f"{'; '.join(mistakes)}. {IDENTITY_ENV} takes {_FORMS}")


def _reads_as_path(value: str) -> bool:
    """Whether a refused value may be named: one line, holding no key in any
    letter case, and shaped as a path. Any other value could be part of a
    key, and is withheld."""
    return (len(value.splitlines()) == 1 and "age-secret-key-" not in value.lower()
            and ("/" in value or value.startswith(("~", "."))))


# shared by every run in the process: keyed by the environment's value, which every run in it reads alike
@lru_cache(maxsize=8)
def _identities_for(value: str) -> tuple:
    """The identities the environment value names -- the key itself, an
    identity file, an identity file's content, or a directory of identity
    files. Cached per value: a load decrypts many values with the same keys.
    A value it cannot use is refused without repeating any value that could
    hold a key: a file or a directory is named, any other value only when it
    reads as a path (:func:`_reads_as_path`)."""
    value = value.strip()
    if len(value.splitlines()) > 1:                   # an identity file's content: read as the file's text is
        return (_parse_identity_text(value, f"{IDENTITY_ENV} (an identity file's content)"),)
    if value.startswith("AGE-SECRET-KEY-1"):
        return (_parse_identity_text(value, IDENTITY_ENV),)
    path = Path(os.path.expanduser(value))
    try:
        is_dir, is_file = path.is_dir(), path.is_file()
    except OSError:                                   # a name too long to look up, say: its error would repeat it
        is_dir = is_file = False
    if is_dir:
        files = sorted(path.glob("*.age-identity"))
        if not files:
            raise MissingIdentityError(f"{IDENTITY_ENV}={value}: no *.age-identity files in that directory")
        return tuple(_parse_identity_text(f.read_text(), str(f)) for f in files)
    if is_file:
        return (_parse_identity_text(path.read_text(), str(path)),)
    if "age-secret-key-" in value.lower():            # after the paths: a file may be named for its key
        raise _key_given_the_wrong_way(value)
    shown = (f"{IDENTITY_ENV}={value!r}" if _reads_as_path(value)
             else f"{IDENTITY_ENV} (a value of {len(value)} characters, not shown)")
    relative = "" if value.startswith(("/", "~")) else " (a relative path is read from the current directory)"
    raise MissingIdentityError(f"{shown} is not an identity and names no readable file or directory{relative} -- "
                               f"{IDENTITY_ENV} takes {_FORMS}")


def identities_from_env(env: dict[str, str] | None = None) -> tuple:
    lookup = os.environ if env is None else env
    value = lookup.get(IDENTITY_ENV)
    if not value or not value.strip():                # a blank value is not set, never the current directory
        raise MissingIdentityError(
            f"an encrypted value is present but {IDENTITY_ENV} is not set -- export the age identity "
            f"({_FORMS})")
    return _identities_for(value)


# ---------------------------------------------------------------- values

#: The first line of a binary age-encryption.org/v1 file, the one form a marker
#: carries. The library would also open the armored (text) form; the kit does not.
_BINARY_HEADER = b"age-encryption.org/v1\n"


def _no_identity_opens(tried: int) -> ValueError:
    return ValueError(f"no identity in {IDENTITY_ENV} can decrypt this value "
                      f"({tried} tried; it was encrypted to other recipients)")


def decrypt_marker(marker: str, identities: Iterable | None = None) -> str:
    m = MARKER_RE.match(marker.strip())
    if not m:
        raise ValueError("not an ENC[age:...] marker")
    ids = tuple(identities) if identities is not None else identities_from_env()
    raw = base64.b64decode(m.group(1))
    if not raw.startswith(_BINARY_HEADER):      # armored, or no age file: refused as no identity opening it
        raise _no_identity_opens(len(ids))
    last: Exception | None = None
    for ident in ids:
        try:
            return pyrage.decrypt(raw, [ident]).decode("utf-8")
        except Exception as exc:                 # not a recipient of this value
            last = exc
    raise _no_identity_opens(len(ids)) from last


#: The X25519 public keys of small order, by u-coordinate mod p. The library
#: reads one as a recipient, then panics encrypting to it -- a BaseException,
#: past every ``except Exception``, with a line on stderr blaming the RNG.
_P = 2**255 - 19
_SMALL_ORDER = frozenset({
    0, 1, _P - 1,
    325606250916557431795983626356110631294008115727848805560023387167927233504,
    39382357235489614581723060781553021112529911719440698176882885853963445705823,
})
_BECH32 = "qpzry9x8gf2tvdw0s3jn54khce6mua7l"


def _small_order(recipient: str) -> bool:
    """Whether a recipient the library has read (its bech32 checks out) is a
    key of small order: its 32 bytes as X25519 reads them, top bit masked."""
    text = recipient.strip().lower()
    groups = text[text.rindex("1") + 1:-6]              # the key's 5-bit groups; the last six are the checksum
    n = 0
    for c in groups:
        n = n * 32 + _BECH32.index(c)
    key = (n >> (len(groups) * 5 - 256)).to_bytes(32, "big")
    return (int.from_bytes(key, "little") & ((1 << 255) - 1)) % _P in _SMALL_ORDER


def _parse_recipient(recipient: str):
    if "AGE-SECRET-KEY-" in recipient.upper():          # a secret key in the public slot: never repeated
        raise ValueError("a recipient in encryption.recipients is an AGE-SECRET-KEY-1 secret key, "
                         "not its age1... public key")
    try:
        key = pyrage.x25519.Recipient.from_str(recipient)
    except pyrage.RecipientError as exc:                # the library's own class is no ValueError
        raise ValueError(f"recipient {recipient}: not an age1... recipient ({exc})") from exc
    if _small_order(recipient):
        raise ValueError(f"recipient {recipient}: a key of small order, which no value can be encrypted to")
    return key


def encrypt_value(plaintext: str, recipients: Iterable[str]) -> str:
    keys = [_parse_recipient(r) for r in recipients]
    if not keys:
        raise ValueError("no recipients: declare encryption.recipients in cfg/_config.yml")
    return MARKER_PREFIX + base64.b64encode(pyrage.encrypt(plaintext.encode("utf-8"), keys)).decode("ascii") + "]"


# The decoder an ``EncryptedStr`` field opens a marker with.
register_secret_decoder(decrypt_marker)


# ---------------------------------------------------------------- the tree

def recipients_from_config(root: Path) -> list[str]:
    """``encryption.recipients`` from the raw ``cfg/_config.yml`` -- read as
    text, not through the loader, so encrypting needs no identity."""
    import yaml
    cfg = root / "cfg" / "_config.yml"
    data = yaml.safe_load(cfg.read_text()) or {}
    recipients = ((data.get("encryption") or {}).get("recipients")) or []
    if not recipients:
        raise ValueError(f"{cfg}: no encryption.recipients declared")
    return [str(r) for r in recipients]


_SCALAR_RE = r"^(?P<indent>\s*(?:- )?)(?P<key>{key}):\s*(?P<value>\S.*?)\s*(?P<comment>#.*)?$"   # `key:` or `- key:`
_LIST_HEAD_RE = r"^(?P<indent>\s*)(?P<key>{key}):\s*(?P<comment>#.*)?$"
_ITEM_RE = re.compile(r"^(?P<indent>\s*)-\s+(?P<value>\S.*?)\s*(?P<comment>#.*)?$")


def _unquote(v: str) -> str:
    if len(v) >= 2 and v[0] == v[-1] and v[0] in "\"'":
        return v[1:-1]
    return v


def encrypt_fields_in_text(text: str, field_names: Iterable[str], recipients: Iterable[str]) -> tuple[str, int]:
    """Encrypt, textually and in place, every scalar value of a mapping key
    named in ``field_names`` and every element of a block list under such a
    key. Comments, ordering and every other byte are preserved; a value that
    is already a marker, a template (``{{``), empty, or a nested block is left
    alone. Returns the new text and the count encrypted."""
    recipients = list(recipients)
    names = "|".join(re.escape(n) for n in field_names)
    scalar_re = re.compile(_SCALAR_RE.format(key=names))
    head_re = re.compile(_LIST_HEAD_RE.format(key=names))
    lines = text.splitlines(keepends=True)
    out: list[str] = []
    count = 0
    in_list_indent: int | None = None
    for line in lines:
        body = line.rstrip("\n")
        if body.lstrip().startswith("#") or not body.strip():
            out.append(line)
            continue
        if in_list_indent is not None:
            m = _ITEM_RE.match(body)
            if m and len(m.group("indent")) > in_list_indent:
                v = _unquote(m.group("value"))
                if not is_marker(v) and "{{" not in v and not v.startswith(("[", "{")):
                    body = f"{m.group('indent')}- {encrypt_value(v, recipients)}" + (f"  {m.group('comment')}" if m.group("comment") else "")
                    count += 1
                out.append(body + ("\n" if line.endswith("\n") else ""))
                continue
            in_list_indent = None
        m = scalar_re.match(body)
        if m:
            v = _unquote(m.group("value"))
            if not is_marker(v) and "{{" not in v and not v.startswith(("[", "{", "|", ">", "&", "*")):
                body = f"{m.group('indent')}{m.group('key')}: {encrypt_value(v, recipients)}" + (f"  {m.group('comment')}" if m.group("comment") else "")
                count += 1
            out.append(body + ("\n" if line.endswith("\n") else ""))
            continue
        m = head_re.match(body)
        if m:
            in_list_indent = len(m.group("indent"))
        out.append(line)
    return "".join(out), count


def decrypt_fields_in_text(text: str, field_names: Iterable[str],
                           identities: Iterable | None = None) -> tuple[str, int]:
    """The inverse of :func:`encrypt_fields_in_text`: replace every
    marker that is the value of a named key, or an element of a block list
    under one, with its plaintext. Comments, ordering and every other byte are
    preserved. Returns the new text and the count decrypted.

    For un-hiding a value whose encryption bought nothing -- a first name whose
    derived address named the person anyway -- without hand-editing a roster."""
    ids = list(identities) if identities is not None else list(identities_from_env())
    names = "|".join(re.escape(n) for n in field_names)
    scalar_re = re.compile(_SCALAR_RE.format(key=names))
    head_re = re.compile(_LIST_HEAD_RE.format(key=names))
    out: list[str] = []
    count = 0
    in_list_indent: int | None = None
    for line in text.splitlines(keepends=True):
        body = line.rstrip("\n")
        nl = "\n" if line.endswith("\n") else ""
        if body.lstrip().startswith("#") or not body.strip():
            out.append(line)
            continue
        if in_list_indent is not None:
            m = _ITEM_RE.match(body)
            if m and len(m.group("indent")) > in_list_indent:
                v = _unquote(m.group("value"))
                if is_marker(v):
                    plain = decrypt_marker(v, ids)
                    body = f"{m.group('indent')}- {plain}" + (f"  {m.group('comment')}" if m.group("comment") else "")
                    count += 1
                out.append(body + nl)
                continue
            in_list_indent = None
        m = scalar_re.match(body)
        if m:
            v = _unquote(m.group("value"))
            if is_marker(v):
                plain = decrypt_marker(v, ids)
                body = f"{m.group('indent')}{m.group('key')}: {plain}" + (f"  {m.group('comment')}" if m.group("comment") else "")
                count += 1
            out.append(body + nl)
            continue
        m = head_re.match(body)
        if m:
            in_list_indent = len(m.group("indent"))
        out.append(line)
    return "".join(out), count


def rotate_text(text: str, identities: Iterable, recipients: Iterable[str]) -> tuple[str, int]:
    """Re-encrypt every marker in ``text`` to ``recipients``; raises on the
    first marker the identities cannot open (nothing is returned partially)."""
    ids = tuple(identities)
    rec = list(recipients)
    count = 0

    def _sub(m: re.Match) -> str:
        nonlocal count
        plain = decrypt_marker(m.group(0), ids)
        count += 1
        return encrypt_value(plain, rec)

    return INLINE_MARKER_RE.sub(_sub, text), count


# ------------------------------------------------------------------ the tree

#: Keys whose values are read by the RAW readers -- the ones that run before
#: the loader, or without it, and several of which must work with no identity
#: at all. A marker at one of these is refused by name rather than silently
#: becoming a bogus profile name or an unreadable allow list.
#:
#: Each entry is a dotted path from a configuration document's root; a ``[]``
#: segment matches every element of a list.
EXEMPT_PATHS: tuple[str, ...] = (
    "encryption.recipients[]",          # recipients_from_config: encrypting must need no identity
    "public_safe.allow[]",              # allow_from_config: the gate must not depend on a load
    "runtime_builders[].name",          # bootstrap/facts.py reads the raw tree's runtime names: the interview runs before a load can
    "runtime_builders[].type",
    "runtime_builders[].profile",
    "runtime_builders[].credentials.profile_name",
    "config.preflight.expected_run_minutes",
    "config.apply_instances",           # cli apply-check reads cfg/_config.yml raw
    "config.apply_storage",
    "config.apply_identity",
)

#: Every list of declarations in a ``cfg/`` document is deduped by ``name``
#: and dispatched by ``type``; both must be readable without an identity.
EXEMPT_ENTRY_KEYS: frozenset[str] = frozenset({"name", "type"})


#: Every marker this process has opened, and what it opened to. The system
#: knows this by construction -- it did the decrypting -- so the emission guard
#: can search the committed output for those exact plaintexts instead of
#: guessing at shapes, CI can mask exactly them, and :func:`substitute_markers`
#: can materialise an emission without decrypting a second time. Never
#: written anywhere.
#:
#: Kept for the process, so every run in it shares it: a marker opens to one
#: plaintext whoever opens it, every run opens with the one identity the
#: process's environment names, and every reader takes a plaintext more as one
#: more value to hide (a stricter scan, a derived value marked, a record
#: written as ciphertext), never as one value fewer; what another run opened
#: can only tighten a run's guards. Kept shared by decision: a store per run
#: would move every reader (the emission check, the resolver's marking, the
#: YAML representer, which is registered for the whole process and knows no
#: run) into the safety path for no guard gained. The cost is that a
#: long-lived process, in practice the test suite, holds every plaintext it
#: ever opened until :func:`reset_decrypted_plaintexts` is called.
_OPENED: dict[str, str] = {}

def decrypted_plaintexts(include_public_by_decision: bool = False) -> set[str]:
    """The plaintexts opened in this process (every run's: the store is shared,
    above) -- what must not appear in a committed file.

    Values read ONLY under :data:`PUBLIC_BY_DECISION_KEYS` are left out: a
    username is emitted in clear by the stage-34 decision. Pass
    ``include_public_by_decision`` for the masking pass, where hiding a
    username from a log costs nothing."""
    if include_public_by_decision:
        return set(_OPENED.values())
    return {plain for plain in _OPENED.values()
            if not (_OPENED_KEYS.get(plain, set()) <= PUBLIC_BY_DECISION_KEYS)}


def opened_markers() -> dict[str, str]:
    """Marker -> plaintext, for everything opened so far."""
    return dict(_OPENED)


def reset_decrypted_plaintexts() -> None:
    _OPENED.clear()
    _OPENED_KEYS.clear()


def substitute_markers(text: str, identities: Iterable | None = None) -> str:
    """``text`` with every embedded marker replaced by its plaintext.

    This is what turns a committed emission into the private copy the tools
    run from, and what the lineage fingerprint hashes so a rotation -- which
    mints new ciphertext for the same plaintext -- does not move it. Markers
    already opened come from the map; any other is decrypted here."""
    def _sub(m: re.Match) -> str:
        marker = m.group(0)
        plain = _OPENED.get(marker)
        if plain is None:
            plain = decrypt_marker(marker, identities)
            _OPENED[marker] = plain
        return plain

    return INLINE_MARKER_RE.sub(_sub, text)


def mark_plaintexts(text: str) -> str:
    """``text`` with every decrypted value it contains put back as the
    ciphertext it came from -- the marker form of a DERIVED value.

    A value computed from an encrypted one is declared nowhere, so it has no
    ciphertext of its own: this builds one from the pieces, so an address
    derived from a hidden domain reaches the emission as
    ``blake.bravo@ENC[age:...]`` and `materialize` puts the address back
    together where the tools run. Values public by decision (a username) are
    left alone, and the longest match is taken first so a substring cannot
    pre-empt the value that contains it."""
    wanted = [(plain, marker) for marker, plain in _OPENED.items()
              if plain and not (_OPENED_KEYS.get(plain, set()) <= PUBLIC_BY_DECISION_KEYS)]
    for plain, marker in sorted(wanted, key=lambda pm: len(pm[0]), reverse=True):
        if plain in text:
            text = text.replace(plain, marker)
    return text


def like(original: Any, text: str) -> Any:
    """``text``, carrying ``original``'s ciphertext if it had one.

    For the places that reshape a value -- a strip, a case fold -- and would
    otherwise hand back a plain ``str`` and lose the marker."""
    marker = getattr(original, "marker", None)
    return Decrypted(text, marker=marker) if marker else text


# What an EMISSION writes for a value: the ciphertext it was read from when
# it carries one, else the value itself. The rule is the contract's
# (``contract.hcl.emitted``) so a library rendering HCL needs nothing from
# here to follow it; ``emit`` stays the name this package's callers use.
# The engine's materialization substitutes the plaintext into the private
# mirror the tools actually run from.
emit = emitted


def _path_str(path: tuple[Any, ...]) -> str:
    out = ""
    for part in path:
        out += f"[{part}]" if isinstance(part, int) else (f".{part}" if out else str(part))
    return out or "<root>"


def _exempt_pattern(path: tuple[Any, ...]) -> str:
    """``path`` as an EXEMPT_PATHS pattern: list indices collapse to ``[]``."""
    out = ""
    for part in path:
        if isinstance(part, int):
            out += "[]"
        else:
            out += f".{part}" if out else str(part)
    return out


def refuse_markers_at(doc: Any, source: str) -> None:
    """Refuse a marker where one may never stand. Needs NO identity:
    it is a structural check, so it still runs when nothing can be decrypted.

    Refused: any key in :data:`EXEMPT_PATHS`; the ``name`` or ``type`` of a
    declaration in any top-level list; a marker used as a mapping key.
    """
    def walk(node: Any, path: tuple[Any, ...], entry_depth: int | None) -> None:
        if isinstance(node, dict):
            for key, value in node.items():
                if is_marker(key):
                    raise EncryptedKeyError(
                        f"{source}: {_path_str(path)}: a mapping KEY may not be encrypted")
                here = path + (str(key),)
                if is_marker(value):
                    if _exempt_pattern(here) in EXEMPT_PATHS:
                        raise ValueError(
                            f"{source}: {_path_str(here)}: this value may not be encrypted -- it is read "
                            f"before the configuration loads, with no identity available")
                    if entry_depth is not None and len(here) == entry_depth and str(key) in EXEMPT_ENTRY_KEYS:
                        raise ValueError(
                            f"{source}: {_path_str(here)}: a declaration's '{key}' may not be encrypted -- "
                            f"it names and dispatches the entry")
                walk(value, here, entry_depth)
        elif isinstance(node, list):
            for idx, item in enumerate(node):
                here = path + (idx,)
                if is_marker(item) and _exempt_pattern(here) in EXEMPT_PATHS:
                    raise ValueError(
                        f"{source}: {_path_str(here)}: this value may not be encrypted -- it is read "
                        f"before the configuration loads, with no identity available")
                # a top-level list is a list of DECLARATIONS: its entries' name/type are keys
                depth = len(here) + 1 if len(path) == 1 else entry_depth
                walk(item, here, depth)

    walk(doc, (), None)


def decrypt_tree(data: Any, source: str = "<configuration>",
                 identities: Iterable | None = None,
                 collect: set[str] | None = None) -> Any:
    """``data`` with every whole-value marker replaced by its
    :class:`Decrypted`.

    Any value anywhere may be a marker -- not only the fields typed
    :data:`EncryptedStr` -- and the ``Decrypted`` remembers the ciphertext it
    came from, so the emission can write that back (:func:`emit`). Identities
    are resolved LAZILY, on the first marker seen, so a tree with no markers
    still loads with no :data:`IDENTITY_ENV` set. A marker as a mapping key or
    embedded inside a longer string is refused, naming its path; a refusal to
    decrypt names the path too, which a pydantic field name could not.

    ``collect``, when given, receives every plaintext produced -- the run's
    plaintext set, which the emission guard searches the committed output for.
    """
    ids: list = list(identities) if identities is not None else []
    resolved = identities is not None

    def opener() -> Iterable:
        nonlocal ids, resolved
        if not resolved:
            ids = list(identities_from_env())
            resolved = True
        return ids

    def walk(node: Any, path: tuple[Any, ...]) -> Any:
        if isinstance(node, dict):
            out = {}
            for key, value in node.items():
                if is_marker(key):
                    raise EncryptedKeyError(
                        f"{source}: {_path_str(path)}: a mapping KEY may not be encrypted")
                out[key] = walk(value, path + (str(key),))
            return out
        if isinstance(node, list):
            return [walk(v, path + (i,)) for i, v in enumerate(node)]
        if isinstance(node, tuple):
            return tuple(walk(v, path + (i,)) for i, v in enumerate(node))
        if isinstance(node, set):
            return {walk(v, path) for v in node}
        if isinstance(node, Decrypted):          # already opened: idempotent
            return node
        if isinstance(node, str):
            text = node.strip()
            if is_marker(text):
                try:
                    plain = decrypt_marker(text, opener())
                except MissingIdentityError as exc:
                    raise MissingIdentityError(f"{source}: {_path_str(path)}: {exc}") from exc
                except ValueError as exc:
                    raise ValueError(f"{source}: {_path_str(path)}: {exc}") from exc
                _OPENED[text] = plain
                key = next((p for p in reversed(path) if isinstance(p, str)), "")
                _OPENED_KEYS.setdefault(plain, set()).add(key)
                if collect is not None:
                    collect.add(plain)
                return Decrypted(plain, marker=text)
            if INLINE_MARKER_RE.search(node):
                raise InlineMarkerError(
                    f"{source}: {_path_str(path)}: an encrypted value is embedded in a longer string; "
                    f"make the marker the ENTIRE value (a composite carries no ciphertext, so the "
                    f"emission would write the secret in clear)")
        return node

    return walk(data, ())
