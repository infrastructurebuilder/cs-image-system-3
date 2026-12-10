# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The container instance builder model.

The shape of every tofu root: one terraform root per builder,
a state manager by reference (the runtime's, else the default), and the
runtime builder supplies the daemon's address through the environment of
every tofu process the root runs.
"""
from __future__ import annotations

from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.tofu_roots.tofu_models import TofuInstanceBuilderModelBase

TOFU_DOCKER: str = "tofu-docker"


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class TofuDockerInstanceBuilderModel(TofuInstanceBuilderModelBase):
    """An instance root on a docker runtime: one ``docker_container`` per
    instance through tfmodules/docker_container."""
    type = TOFU_DOCKER

    @classmethod
    def csis_name(cls) -> str:
        return TOFU_DOCKER
