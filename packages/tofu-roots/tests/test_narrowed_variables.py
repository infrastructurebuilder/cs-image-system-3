# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""A storage root names its module's variables class as the base's type argument (specification 012).

A root that names none keeps `ModuleVariables`; one that names its own gets it, and an unknown key under
`variables:` is refused at `('variables', '<key>')` either way, as the loader has always refused it.
"""
from __future__ import annotations

from dataclasses import field
from typing import Any

import pydantic
import pytest
from pydantic.dataclasses import dataclass

from cs_image_system.base.models.module_variables import ModuleVariables
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.tofu_roots.tofu_models import TofuStorageBuilderModelBase

BASE = {"name": "s", "type_": "t"}


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class KnobVariables(ModuleVariables):
    knob: int | None = None


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class KnobRoot(TofuStorageBuilderModelBase[KnobVariables]):
    """A root that names its module's own class."""
    variables: KnobVariables = field(default_factory=KnobVariables)


def _make(model: Any, **kwargs: Any) -> Any:
    """The model built from keyword data, as the loader builds it: typed loosely, since the point is
    what validation does with the data, not what the constructor's signature admits."""
    return model(**kwargs)


def _refused_at(model: Any, **kwargs: Any) -> list[tuple]:
    with pytest.raises(pydantic.ValidationError) as exc:
        model(**kwargs)
    return [(e["loc"], e["type"]) for e in exc.value.errors()]


def test_a_root_naming_no_argument_keeps_module_variables_and_refuses_an_unknown_key():
    assert type(_make(TofuStorageBuilderModelBase, **BASE).variables) is ModuleVariables
    assert _refused_at(TofuStorageBuilderModelBase, **BASE, variables={"bogus": 1}) == [
        (("variables", "bogus"), "unexpected_keyword_argument")]


def test_a_root_naming_its_own_class_gets_it_and_refuses_an_unknown_key_at_the_same_place():
    assert type(_make(KnobRoot, **BASE).variables) is KnobVariables
    assert _make(KnobRoot, **BASE, variables={"knob": 3}).variables.knob == 3
    assert _refused_at(KnobRoot, **BASE, variables={"bogus": 1}) == [
        (("variables", "bogus"), "unexpected_keyword_argument")]
