# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The word OpenTofu reads for a backend is its kind's ``type``
(specification 009, research R9).

A registration's ``type`` is the configuration's registered word, which is
``<namespace>/<word>`` where two plugins register one bare word. A root's
``backend "<label>"`` and a consumer's remote-state ``backend`` carry the
kind's ``type`` instead; a kind that declares no type leaves the
registration's. The record of where a workspace's state lives keeps the
registration's word either way.
"""
from __future__ import annotations

from collections.abc import Mapping
from typing import Any

import pytest

from cs_image_system.contract.state import BackendRegistration, StateLocation
from cs_image_system.hashicorp_utils.collector import TerraformCollector

PRODUCER, CONSUMER = "producer", "consumer"


class _Kind:
    """A backend kind's renderings, enough for the backend block, the
    backend file, the remote-state data source and the record."""

    def location(self, settings: Mapping[str, Any], workspace: str) -> StateLocation:
        return StateLocation(type="stub", container=str(settings["dir"]), key=f"{workspace}.tfstate")

    def backend_settings(self, settings: Mapping[str, Any], workspace: str) -> dict[str, Any]:
        return {"path": f"{settings['dir']}/{workspace}.tfstate"}

    def remote_state_settings(self, settings: Mapping[str, Any], workspace: str) -> dict[str, Any]:
        return {"path": f"{settings['dir']}/{workspace}.tfstate"}


class _TypedKind(_Kind):
    type = "tool-word"


def _collector(registered: str, kind: _Kind) -> TerraformCollector:
    col = TerraformCollector(backends_enabled=True)
    col.register_backend(BackendRegistration(name="shelf", type=registered, kind=kind,
                                             settings={"dir": "/srv/state"}))
    col.set_backend(PRODUCER, "shelf")
    col.set_backend(CONSUMER, "shelf")
    col.reference_remote_state(CONSUMER, PRODUCER)
    return col


def _backend_label(col: TerraformCollector, workspace: str) -> str:
    [label] = [line.split('"')[1] for line in col.generate_terraform_block(workspace)
               if line.strip().startswith("backend ")]
    return label


def _remote_state_backend(col: TerraformCollector, workspace: str) -> str:
    [word] = [line.split('"')[1] for line in col.generate_remote_state_datasources(workspace)
              if line.strip().startswith("backend ")]
    return word


def _recorded_type(col: TerraformCollector, workspace: str) -> str:
    record = col.backend_record(workspace)
    assert record is not None
    return record["type"]


@pytest.mark.parametrize("registered", ["tool-word", "plugin/tool-word", "other-word"])
def test_a_typed_kind_gives_its_type_to_the_backend_label_and_remote_state(registered: str):
    col = _collector(registered, _TypedKind())
    assert _backend_label(col, PRODUCER) == "tool-word"
    assert _backend_label(col, CONSUMER) == "tool-word"
    assert _remote_state_backend(col, CONSUMER) == "tool-word"
    assert _recorded_type(col, PRODUCER) == registered


@pytest.mark.parametrize("registered", ["tool-word", "plugin/tool-word"])
def test_a_kind_with_no_type_keeps_the_registrations(registered: str):
    col = _collector(registered, _Kind())
    assert _backend_label(col, PRODUCER) == registered
    assert _backend_label(col, CONSUMER) == registered
    assert _remote_state_backend(col, CONSUMER) == registered
    assert _recorded_type(col, PRODUCER) == registered
