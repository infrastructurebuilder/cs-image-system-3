# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The version rule, as the comparison with a baseline applies it.

Held on records the test writes: an entry added to the surface keeps the
rule and is reported until it is recorded, which needs no new middle
number; an entry removed or changed while the middle number stands still is named,
with both forms of a change; a middle number above the baseline's asks for
the baseline to be re-recorded; and a baseline is not rewritten over a
broken rule.
"""
from __future__ import annotations

from pathlib import Path

import pytest

from cs_image_system.base.surface import record

LIB = "cs_image_system.base"
WAS = {"m:Thing": "class ()", "m:Thing.run": "method (self, a: 'int') -> 'str'", "m:Thing#size": "field int required",
       "m:LIMIT": "constant int 3", "m:Thing._hook": "hook method (self) -> 'None'"}


@pytest.fixture
def baseline(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    path = tmp_path / "surface-baseline.txt"
    path.write_text(record.render(LIB, 2, WAS))
    now = {"middle": 2, "entries": dict(WAS)}
    monkeypatch.setattr(record, "middle_of", lambda library: now["middle"])
    monkeypatch.setattr(record, "entries", lambda library: dict(now["entries"]))
    return path, now


def test_an_unchanged_surface_keeps_the_rule(baseline):
    path, _now = baseline
    assert record.read(path) == (2, WAS)
    assert record.problems(LIB, path) == []


def test_an_addition_is_recorded_under_the_same_middle_number_and_is_held_from_then_on(baseline):
    """An addition keeps the rule, but an addition the baseline does not
    hold could later be removed with nothing noticing: it is reported until
    recorded, it may be recorded without a new middle number, and once
    recorded, removing it is refused like any other entry."""
    path, now = baseline
    now["entries"]["m:Thing.more"] = "method (self) -> 'None'"
    [unrecorded] = record.problems(LIB, path)
    assert "m:Thing.more" in unrecorded and "surface-record" in unrecorded
    assert record.write(LIB, path) == [] and record.read(path) == (2, now["entries"])
    assert record.problems(LIB, path) == []
    del now["entries"]["m:Thing.more"]
    [removed] = record.problems(LIB, path)
    assert "m:Thing.more" in removed and "sdk-bump" in removed


def test_a_removed_entry_is_named(baseline):
    path, now = baseline
    del now["entries"]["m:LIMIT"]
    broken = record.problems(LIB, path)
    assert len(broken) == 1 and "m:LIMIT" in broken[0] and "removed" in broken[0]


@pytest.mark.parametrize("key, new", [
    ("m:Thing.run", "method (self, a: 'int', b: 'int') -> 'str'"),       # a parameter
    ("m:Thing.run", "method (self, a: 'int' = 1) -> 'str'"),             # a default
    ("m:Thing.run", "method (self, a: 'int') -> 'bytes'"),               # an annotation
    ("m:Thing#size", "field int optional"),                              # a model's field
    ("m:LIMIT", "constant int 4"),                                       # a constant's value
    ("m:Thing._hook", "hook method (self, more) -> 'None'"),             # a declared hook
])
def test_a_changed_entry_is_named_with_both_forms(baseline, key: str, new: str):
    path, now = baseline
    now["entries"][key] = new
    broken = record.problems(LIB, path)
    assert len(broken) == 1 and key in broken[0] and WAS[key] in broken[0] and new in broken[0]


def test_a_higher_middle_number_asks_for_the_baseline_to_be_re_recorded(baseline):
    path, now = baseline
    now["middle"] = 3
    del now["entries"]["m:LIMIT"]                    # allowed now: the line is new
    broken = record.problems(LIB, path)
    assert len(broken) == 1 and "surface-record" in broken[0]
    assert record.write(LIB, path) == [] and record.read(path) == (3, now["entries"])
    assert record.problems(LIB, path) == []


def test_a_baseline_is_not_rewritten_over_a_broken_rule(baseline):
    path, now = baseline
    before = path.read_text()
    del now["entries"]["m:LIMIT"]
    assert record.write(LIB, path) != [] and path.read_text() == before


def test_a_missing_baseline_is_a_problem_not_a_pass(tmp_path: Path):
    assert record.problems(LIB, tmp_path / "none.txt") != []


# ------------------------------------------------------------ a type parameter (specification 012)

def test_a_field_typed_by_a_type_parameter_is_recorded_as_its_default_and_the_parameter_as_a_typevar():
    """What a subclass that names no argument sees is what the baseline holds, so a base made generic
    keeps its entry byte for byte; the parameter itself is a declared entry of its own kind."""
    import dataclasses
    from typing import TypeVar

    from cs_image_system.base.models.cloud_builder import CloudBuilderModel
    from cs_image_system.base.models.credentials import CredentialsBase

    T = TypeVar("T", bound=CredentialsBase, default=CredentialsBase, covariant=True)
    evaluated = dataclasses.make_dataclass("Evaluated", [("credentials", T, dataclasses.field(default_factory=CredentialsBase))])
    entries = record._class_entries("m:Evaluated", evaluated, ())
    assert entries["m:Evaluated#credentials"] == "field cs_image_system.base.models.credentials.CredentialsBase optional"
    assert record._typevar(T) == ("typevar bound cs_image_system.base.models.credentials.CredentialsBase "
                                  "default cs_image_system.base.models.credentials.CredentialsBase covariant")
    written = record._class_entries("m:CloudBuilderModel", CloudBuilderModel, ())   # a string annotation
    assert written["m:CloudBuilderModel#credentials"] == "field CredentialsBase optional"

