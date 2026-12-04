# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Each AWS storage root declares its module's own variables class: an absent `variables:` gives
it, and an unknown key under it is refused at `('variables', '<key>')` (specification 012). The
intermediate model passes the type parameter on, so this is the second level of narrowing."""
from __future__ import annotations

from typing import Any

import pydantic
import pytest

from cs_image_system.aws_tofu_ebs_instance_plugin.tf_storage_models import (
    EbsVariables,
    EfsVariables,
    S3Variables,
    TofuEbsStorageBuilderModel,
    TofuEfsStorageBuilderModel,
    TofuS3StorageBuilderModel,
)

CASES = [
    (TofuEbsStorageBuilderModel, EbsVariables, {"name": "ebs", "type_": "tf-aws-ebs"}),
    (TofuEfsStorageBuilderModel, EfsVariables, {"name": "efs", "type_": "tf-aws-efs"}),
    (TofuS3StorageBuilderModel, S3Variables, {"name": "s3", "type_": "tf-aws-s3", "bucket_name": "b"}),
]


def _make(model: Any, **kwargs: Any) -> Any:
    """The model built from keyword data, as the loader builds it: typed loosely, since the point is
    what validation does with the data, not what the constructor's signature admits."""
    return model(**kwargs)


def _refused_at(model: Any, **kwargs: Any) -> list[tuple]:
    with pytest.raises(pydantic.ValidationError) as exc:
        model(**kwargs)
    return [(e["loc"], e["type"]) for e in exc.value.errors()]


@pytest.mark.parametrize("model, variables, base", CASES, ids=["ebs", "efs", "s3"])
def test_each_storage_root_defaults_to_its_own_variables_and_refuses_an_unknown_key(model, variables, base):
    assert type(_make(model, **base).variables) is variables
    assert _refused_at(model, **base, variables={"bogus": 1}) == [
        (("variables", "bogus"), "unexpected_keyword_argument")]
