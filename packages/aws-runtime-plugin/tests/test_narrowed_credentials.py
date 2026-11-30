# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The AWS runtime declares its own credentials class: an absent `credentials:` gives an
`AwsCredentials`, and an unknown key under it is refused at `('credentials', '<key>')`
(specification 012; this held with a type-check exception before and holds without one after)."""
from __future__ import annotations

from typing import Any

import pydantic
import pytest

from cs_image_system.aws_runtime.aws_runtime_models import AwsCloudBuilderModel, AwsCredentials

BASE = {"name": "aws-a", "type_": "aws", "default_machine_type": "t3.micro", "region": "us-east-2"}


def _make(model: Any, **kwargs: Any) -> Any:
    """The model built from keyword data, as the loader builds it: typed loosely, since the point is
    what validation does with the data, not what the constructor's signature admits."""
    return model(**kwargs)


def _refused_at(model: Any, **kwargs: Any) -> list[tuple]:
    with pytest.raises(pydantic.ValidationError) as exc:
        model(**kwargs)
    return [(e["loc"], e["type"]) for e in exc.value.errors()]


def test_the_aws_runtime_defaults_to_its_own_credentials_and_refuses_an_unknown_key():
    assert type(_make(AwsCloudBuilderModel, **BASE).credentials) is AwsCredentials
    assert _make(AwsCloudBuilderModel, **BASE, credentials={"profile_name": "p"}).credentials.profile_name == "p"
    assert _refused_at(AwsCloudBuilderModel, **BASE, credentials={"bogus": 1}) == [
        (("credentials", "bogus"), "unexpected_keyword_argument")]
