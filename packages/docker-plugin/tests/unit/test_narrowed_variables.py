# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The docker volume declares its module's own variables class, and the docker runtime declares
no credentials class of its own (specification 012)."""
from __future__ import annotations

from typing import Any

import pydantic
import pytest

from cs_image_system.base.models.credentials import CredentialsBase
from cs_image_system.tf_docker_plugin.tf_docker_models import DockerVolumeVariables, TofuDockerVolumeStorageBuilderModel

BASE = {"name": "vol", "type_": "tf-docker-volume"}


def _make(model: Any, **kwargs: Any) -> Any:
    """The model built from keyword data, as the loader builds it: typed loosely, since the point is
    what validation does with the data, not what the constructor's signature admits."""
    return model(**kwargs)


def _refused_at(model: Any, **kwargs: Any) -> list[tuple]:
    with pytest.raises(pydantic.ValidationError) as exc:
        model(**kwargs)
    return [(e["loc"], e["type"]) for e in exc.value.errors()]


def test_the_docker_volume_defaults_to_its_own_variables_and_refuses_an_unknown_key():
    assert type(_make(TofuDockerVolumeStorageBuilderModel, **BASE).variables) is DockerVolumeVariables
    assert _refused_at(TofuDockerVolumeStorageBuilderModel, **BASE, variables={"bogus": 1}) == [
        (("variables", "bogus"), "unexpected_keyword_argument")]


def test_the_docker_runtime_keeps_the_general_credentials_class():
    import dataclasses

    from cs_image_system.docker_runtime.docker_runtime_models import DockerContainerBuilderModel
    (credentials,) = [f for f in dataclasses.fields(DockerContainerBuilderModel) if f.name == "credentials"]
    factory = credentials.default_factory
    assert callable(factory) and type(factory()) is CredentialsBase


def test_the_docker_runtime_refuses_an_unknown_key_under_its_credentials():
    from cs_image_system.docker_runtime.docker_runtime_models import DockerContainerBuilderModel
    assert _refused_at(DockerContainerBuilderModel, name="d", type_="docker", default_machine_type="m",
                       credentials={"bogus": 1}) == [(("credentials", "bogus"), "unexpected_keyword_argument")]

