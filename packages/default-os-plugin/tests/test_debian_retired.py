# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A retired Debian version installs from Debian's archive (spec 014).

The Debian type answers ``package_sources_commands()``: for a version in
its record of retired versions, the lines that point apt at
``archive.debian.org`` and accept the archive's expired release dates; for
any other version, and for every other type, nothing. The lines are run
here, against a scratch directory standing for ``/etc/apt``, so what is
checked is what they leave on a target and that running them again
changes nothing.
"""
from __future__ import annotations

import logging
import subprocess
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from cs_image_system.default_os_plugin import debian_type
from cs_image_system.default_os_plugin.debian_type import DebianOsBuilderModel
from cs_image_system.default_os_plugin.ubuntu_os_type import UbuntuOsBuilderModel

ARCHIVE = "http://archive.debian.org/debian"
ARCHIVE_SECURITY = "http://archive.debian.org/debian-security"

#: version -> (codename, updates suite or None, security suite): research R2
ROWS = {
    "9":("stretch", None, "stretch/updates"),
    "10": ("buster", "buster-updates", "buster/updates"),
    "11": ("bullseye", "bullseye-updates", "bullseye-security"),
}


@pytest.fixture(autouse=True)
def _a_fresh_run(monkeypatch: pytest.MonkeyPatch) -> None:
    """Each test starts as a new process of the command line would: no
    version's retirement noted yet, whichever test asked for a retired
    version before it in this worker."""
    monkeypatch.setattr(debian_type, "_noted", set())


def _answer(model_cls: type, version: str) -> list[str]:
    """What a model of this type at this version answers: called on a
    stand-in carrying only the version, as the other OS-type tests do."""
    stand_in = SimpleNamespace(family_version=version, get_family_version=lambda: version)
    return model_cls.package_sources_commands(stand_in)


def _apt_tree(root: Path) -> Path:
    """A target's ``/etc/apt`` as a Debian cloud image ships it: its own
    sources list, a mirror list naming a regular host, a list naming some
    other host, and a list set aside by an earlier run."""
    apt = root / "etc" / "apt"
    (apt / "sources.list.d").mkdir(parents=True)
    (apt / "apt.conf.d").mkdir()
    (apt / "sources.list").write_text("deb http://deb.debian.org/debian bullseye main\n")
    (apt / "sources.list.d" / "debian.sources").write_text(
        "Types: deb\nURIs: http://cdn-aws.deb.debian.org/debian\nSuites: bullseye\nComponents: main\n")
    (apt / "sources.list.d" / "security.list").write_text(
        "deb http://security.debian.org/debian-security bullseye-security main\n")
    (apt / "sources.list.d" / "vendor.list").write_text("deb https://packages.example.invalid/apt stable main\n")
    (apt / "sources.list.d" / "old.list.csis-retired").write_text("deb http://deb.debian.org/debian bullseye main\n")
    return apt


def _run(lines: list[str], apt: Path) -> None:
    """Each line as a target's shell runs it, ``/etc/apt`` being the
    scratch tree and the privilege form left out (the test is the owner)."""
    for line in lines:
        script = line.replace("sudo ", "").replace("/etc/apt", str(apt))
        done = subprocess.run(["sh", "-c", script], capture_output=True, text=True)
        assert done.returncode == 0, (line, done.stderr)


def _snapshot(apt: Path) -> dict[str, bytes]:
    return {str(p.relative_to(apt)): p.read_bytes() for p in sorted(apt.rglob("*")) if p.is_file()}


def _deb_lines(path: Path) -> list[tuple[str, str]]:
    """The (URI, suite) of each ``deb`` line in a one-line-style list."""
    out = []
    for raw in path.read_text().splitlines():
        words = raw.split()
        if words and words[0] == "deb":
            out.append((words[1], words[2]))
    return out


@pytest.mark.parametrize("version", sorted(ROWS, key=int))
def test_a_retired_version_fetches_from_the_archive(tmp_path: Path, version: str) -> None:
    codename, updates, security = ROWS[version]
    apt = _apt_tree(tmp_path)
    _run(_answer(DebianOsBuilderModel, version), apt)

    expected = [(ARCHIVE, codename)]
    if updates:
        expected.append((ARCHIVE, updates))
    expected.append((ARCHIVE_SECURITY, security))
    assert _deb_lines(apt / "sources.list") == expected

    # the archive's release dates are past; apt reads them only so
    conf = "".join(p.read_text() for p in (apt / "apt.conf.d").iterdir())
    assert 'Acquire::Check-Valid-Until "false";' in conf

    # a list naming a regular host can no longer answer first; another
    # host's list stays; one set aside earlier is not set aside again
    names = sorted(p.name for p in (apt / "sources.list.d").iterdir())
    assert names == ["debian.sources.csis-retired", "old.list.csis-retired",
                     "security.list.csis-retired", "vendor.list"]


@pytest.mark.parametrize("version", sorted(ROWS, key=int))
def test_the_lines_are_safe_to_repeat(tmp_path: Path, version: str) -> None:
    apt = _apt_tree(tmp_path)
    lines = _answer(DebianOsBuilderModel, version)
    _run(lines, apt)
    once = _snapshot(apt)
    _run(lines, apt)
    assert _snapshot(apt) == once


def test_the_lines_run_on_a_target_with_no_list_directory_entries(tmp_path: Path) -> None:
    """A container's ``sources.list.d`` may be empty: the lines still pass."""
    apt = tmp_path / "etc" / "apt"
    (apt / "sources.list.d").mkdir(parents=True)
    (apt / "apt.conf.d").mkdir()
    _run(_answer(DebianOsBuilderModel, "11"), apt)
    assert _deb_lines(apt / "sources.list")[0] == (ARCHIVE, "bullseye")
    assert list((apt / "sources.list.d").iterdir()) == []


def test_the_record_holds_exactly_the_versions_that_install_from_the_archive() -> None:
    """Debian 8's archive is signed by keys expired in its own keyring, so
    it is not in the record (it would need signature checking turned off)."""
    assert sorted(debian_type.retired_record(), key=int) == sorted(ROWS, key=int)


@pytest.mark.parametrize("version", ["8", "12", "13"])
def test_a_version_not_in_the_record_answers_nothing(version: str) -> None:
    assert _answer(DebianOsBuilderModel, version) == []


@pytest.mark.parametrize("version", ["11", "12", "20.04", "24.04"])
def test_ubuntu_answers_nothing(version: str) -> None:
    assert _answer(UbuntuOsBuilderModel, version) == []


def test_retiring_a_version_is_one_row(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """SC-003: the record extended by a row for 12, and nothing else
    changed, Debian 12 fetches from the archive and Debian 13 does not."""
    record: dict[str, Any] = dict(debian_type.retired_record())
    record["12"] = {"codename": "bookworm", "updates": "bookworm-updates", "security": "bookworm-security"}
    monkeypatch.setattr(debian_type, "retired_record", lambda: record)

    apt = _apt_tree(tmp_path)
    _run(_answer(DebianOsBuilderModel, "12"), apt)
    assert _deb_lines(apt / "sources.list") == [
        (ARCHIVE, "bookworm"), (ARCHIVE, "bookworm-updates"), (ARCHIVE_SECURITY, "bookworm-security")]
    assert _answer(DebianOsBuilderModel, "13") == []


def _notes(caplog: pytest.LogCaptureFixture) -> list[logging.LogRecord]:
    """What the Debian type said in this run, at any level."""
    return [r for r in caplog.records if r.name == debian_type.__name__]


def test_a_retired_version_is_noted_once_per_run(caplog: pytest.LogCaptureFixture) -> None:
    """FR-007: the first answer for a retired version in a run says so, at
    INFO; a second model of that version says nothing more; another
    retired version is noted on its own."""
    caplog.set_level(logging.INFO, logger=debian_type.__name__)
    first = _answer(DebianOsBuilderModel, "11")
    second = _answer(DebianOsBuilderModel, "11")
    assert first and second == first
    notes = _notes(caplog)
    assert [r.levelno for r in notes] == [logging.INFO]
    assert "11" in notes[0].getMessage().split()

    _answer(DebianOsBuilderModel, "10")
    assert [r.levelno for r in _notes(caplog)] == [logging.INFO, logging.INFO]


@pytest.mark.parametrize("version", ["12", "13"])
def test_a_current_version_is_not_noted(caplog: pytest.LogCaptureFixture, version: str) -> None:
    caplog.set_level(logging.DEBUG, logger=debian_type.__name__)
    _answer(DebianOsBuilderModel, version)
    assert _notes(caplog) == []


@pytest.mark.parametrize("version", sorted(ROWS, key=int))
def test_a_retired_version_is_never_refused(caplog: pytest.LogCaptureFixture, version: str) -> None:
    """The configuration's choice stands: the answer is given, nothing is
    raised, and nothing is said above INFO (no warning, no error)."""
    caplog.set_level(logging.DEBUG)
    assert _answer(DebianOsBuilderModel, version)
    assert [r for r in caplog.records if r.levelno > logging.INFO] == []
