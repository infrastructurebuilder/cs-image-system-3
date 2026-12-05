# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Credentials are a declared object, not an opaque mapping.

The gap this closes was measured twice before it was fixed: forbidding
unknown keys cannot reach inside a field typed as a plain
mapping, so `profile_nme: noaa` stayed silent and the profile silently
became None -- falling back to AWS_PROFILE, or to no profile at all.
"""
from __future__ import annotations

from dataclasses import field
from typing import Any

import pytest
from pydantic.dataclasses import dataclass

from cs_image_system.base.models.container_builder import ContainerBuilderModel
from cs_image_system.base.models.credentials import CredentialsBase
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.engine.loader import installed_registry
from cs_image_system.engine.orchestrator import PydanticConverter


def _aws_model():
    from cs_image_system.aws_runtime.aws_runtime_models import AwsCloudBuilderModel
    return AwsCloudBuilderModel


def _converter():
    """A converter over a registry of the call's own, the installed plugins
    loaded into it: what it structures is registered there and nowhere else."""
    return PydanticConverter(installed_registry())


def _base(name: str) -> dict:
    """One runtime entry; each test names its own."""
    return {"name": name, "type": "aws", "region": "us-east-2",
            "default_machine_type": "t3.micro"}


def _docker_model():
    from cs_image_system.docker_runtime.docker_runtime_models import DockerContainerBuilderModel
    return DockerContainerBuilderModel


def _docker(name: str) -> dict:
    """One docker runtime entry; each test names its own. Its credentials
    class is the general one: a docker daemon is reached by its address,
    with no credential field of its own."""
    return {"name": name, "type": "docker", "context": "csis-fixture-daemon",
            "state_configuration": "local-dev", "default_machine_type": "small"}


# aws-only (T040 carries it): AWS's own credentials class and its fields. The
# core rule, a declared field reaching the model as a mapping, is proven on the
# cloud double's own class (packages/system/tests/test_cloud_double_credentials_and_sessions.py).
def test_declared_credentials_reach_the_model_and_convert_to_a_mapping():
    m = _converter().structure({**_base("cred-a"), "credentials": {"profile_name": "noaa"}}, _aws_model())
    assert m.credentials.profile_name == "noaa"
    # every consumer wants a mapping (boto3 kwargs, the --profile flag)
    assert m.get_credentials() == {"profile_name": "noaa"}


def test_a_typo_inside_credentials_is_an_error_naming_its_path():
    """The whole point of the stage: this was silent, and its consequence --
    no profile -- surfaced far away as an auth failure."""
    with pytest.raises(Exception) as exc:
        _converter().structure({**_docker("cred-b"), "credentials": {"profile_nme": "noaa"}}, _docker_model())
    assert "profile_nme" in str(exc.value)
    assert "credentials" in str(exc.value)


# aws-only (T040 carries it): AWS's own optional fields. The core rule is proven
# on the cloud double's own class (packages/system/tests/test_cloud_double_credentials_and_sessions.py).
def test_unset_fields_are_omitted_rather_than_passed_as_none():
    """A client library must not receive aws_access_key_id=None."""
    m = _converter().structure({**_base("cred-c"), "credentials": {"profile_name": "noaa"}}, _aws_model())
    assert m.get_credentials() == {"profile_name": "noaa"}
    assert "aws_access_key_id" not in m.get_credentials()


def test_absent_credentials_are_falsy_so_the_old_question_still_answers():
    """`if self.credentials:` asked "did the operator declare any?" of a dict;
    a dataclass instance is always truthy, so the base defines __bool__."""
    m = _converter().structure(_docker("cred-d"), _docker_model())
    assert not m.credentials
    assert m.get_credentials() == {}
    assert not CredentialsBase()


# aws-only (T040 carries it): the AWS client configuration is AWS's own.
def test_the_aws_client_config_passes_the_declared_values_through():
    m = _converter().structure({**_base("cred-e"), "credentials": {"profile_name": "noaa"}}, _aws_model())
    cfg = m.self_to_aws_client_config()
    assert cfg["profile_name"] == "noaa"
    assert cfg["region_name"] == "us-east-2"


def test_a_runtime_needing_no_declaration_still_works():
    """A runtime that authenticates by ambient credentials declares
    nothing; the base class is the empty case, not a special case."""
    c = CredentialsBase()
    assert c.as_dict() == {} and not c


# ------------------------------------------------------------ the type argument (specification 012)

@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class RoleCredentials(CredentialsBase):
    role: str | None = None


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class RoleRuntime(ContainerBuilderModel[RoleCredentials]):
    """A runtime that names its own credentials class."""
    credentials: RoleCredentials = field(default_factory=RoleCredentials)


def _make(model: Any, **kwargs: Any) -> Any:
    """The model built from keyword data, as the loader builds it: typed loosely, since the point is
    what validation does with the data, not what the constructor's signature admits."""
    return model(**kwargs)


def _refused_at(model: Any, **kwargs: Any) -> list[tuple]:
    import pydantic
    with pytest.raises(pydantic.ValidationError) as exc:
        model(**kwargs)
    return [(e["loc"], e["type"]) for e in exc.value.errors()]


def test_a_runtime_naming_no_argument_keeps_the_general_class_and_refuses_an_unknown_key():
    base = {"name": "c", "type_": "t", "default_machine_type": "m"}
    assert type(_make(ContainerBuilderModel, **base).credentials) is CredentialsBase
    assert _refused_at(ContainerBuilderModel, **base, credentials={"bogus": 1}) == [
        (("credentials", "bogus"), "unexpected_keyword_argument")]


def test_a_runtime_naming_its_own_class_gets_it_and_refuses_an_unknown_key_at_the_same_place():
    base = {"name": "c", "type_": "t", "default_machine_type": "m"}
    assert type(_make(RoleRuntime, **base).credentials) is RoleCredentials
    assert _make(RoleRuntime, **base, credentials={"role": "r"}).credentials.role == "r"
    assert _refused_at(RoleRuntime, **base, credentials={"bogus": 1}) == [
        (("credentials", "bogus"), "unexpected_keyword_argument")]


def test_the_core_test_double_keeps_the_general_class():
    """The core's own runtime names no argument: an unparametrized subclass, as every plugin written against
    the published kit is (FR-002)."""
    from cs_image_system.system.testing.double import DoubleRuntimeModel
    assert type(_make(DoubleRuntimeModel, name="d", type_="test-double", default_machine_type="m").credentials) \
        is CredentialsBase


def test_through_the_loader_an_unknown_key_under_a_storage_roots_variables_names_the_field_and_the_key():
    """The edge case on the loader's field path: the converter a run uses refuses it, naming `variables` and the
    key, as it does under `credentials` (above)."""
    from cs_image_system.tf_docker_plugin.tf_docker_models import TofuDockerVolumeStorageBuilderModel
    with pytest.raises(Exception) as exc:
        _converter().structure({"name": "volume-a", "type": "tf-docker-volume", "variables": {"drivr": "local"}},
                               TofuDockerVolumeStorageBuilderModel)
    assert "variables" in str(exc.value) and "drivr" in str(exc.value)

