# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

from __future__ import annotations

import logging
from collections.abc import Mapping
from functools import cache
from importlib.resources import files
from typing import Any

import yaml
from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG

from .apt_type import AptOsBuilderModel

log = logging.getLogger(__name__)

DEBIAN_TYPE: str = "debian"
UBUNTU_TYPE: str = "ubuntu"

#: The record of retired Debian versions, shipped with this package: the
#: one place that says which versions fetch from Debian's archive.
RETIRED_RECORD_FILE = "debian-retired.yml"
ARCHIVE = "http://archive.debian.org/debian"
ARCHIVE_SECURITY = "http://archive.debian.org/debian-security"

#: The versions whose retirement this process has already noted: once per
#: process, and a run of the command line is one process. Nothing empties
#: it, so a process that holds several runs notes each version once only.
_noted: set[str] = set()


@cache
def retired_record() -> Mapping[str, Mapping[str, Any]]:
    """The retired versions and their archive suites, keyed by major
    version, read once from the package's data. A row without its codename
    or security suite is refused here, at the first read."""
    raw = yaml.safe_load((files(__package__) / "data" / RETIRED_RECORD_FILE).read_text()) or {}
    record: dict[str, Mapping[str, Any]] = {}
    for version, row in dict(raw).items():
        if not isinstance(row, Mapping) or not row.get("codename") or not row.get("security"):
            raise ValueError(f"{RETIRED_RECORD_FILE}: Debian {version} needs a codename and a security suite")
        record[str(version).strip()] = dict(row)
    return record


def archive_sources_commands(row: Mapping[str, Any]) -> list[str]:
    """The lines that point a target at the archive for one row of the
    record (research R3), each safe to repeat: the sources list written
    whole, every list naming a regular Debian host set aside once, and
    the archive's expired release dates accepted for this target only.
    No line carries a backslash: a bake's HCL quoting would read one."""
    suites = [(ARCHIVE, row["codename"])]
    if row.get("updates"):
        suites.append((ARCHIVE, row["updates"]))
    suites.append((ARCHIVE_SECURITY, row["security"]))
    echoes = " ".join(f"echo 'deb {uri} {suite} main';" for uri, suite in suites)
    return [
        f"{{ {echoes} }} | sudo tee /etc/apt/sources.list >/dev/null",
        "for f in /etc/apt/sources.list.d/*; do case \"$f\" in *.csis-retired) continue ;; esac; "
        "[ -f \"$f\" ] || continue; "
        "if grep -qF -e deb.debian.org -e security.debian.org \"$f\"; then sudo mv \"$f\" \"$f.csis-retired\"; fi; done",
        "echo 'Acquire::Check-Valid-Until \"false\";' | sudo tee /etc/apt/apt.conf.d/99csis-archive >/dev/null",
    ]


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class DebianOsBuilderModel(AptOsBuilderModel):
    """Some Debian OS/Source configuration data object."""
    type = DEBIAN_TYPE

    @classmethod
    def csis_name(cls) -> str:
        return DEBIAN_TYPE

    def package_sources_commands(self) -> list[str]:
        """A retired version (one in the record) fetches from Debian's
        archive; any other version keeps the target's own sources. The
        first answer for a retired version in a run notes it once: the
        choice is the configuration's to make, so it is never refused."""
        version = str(self.get_family_version()).strip().split(".")[0]
        row = retired_record().get(version)
        if row is None:
            return []
        if version not in _noted:
            _noted.add(version)
            log.info(f"Debian {version} ({row['codename']}) is retired: its packages come from "
                     "archive.debian.org and receive no further security fixes")
        return archive_sources_commands(row)
