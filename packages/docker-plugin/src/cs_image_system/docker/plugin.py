# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The docker plugin's wiring: the runtime class a run registers, and the
four records, one per part, each under a namespace of its own
(specification 018):

* ``docker-runtime``: the runtime ``docker``, the daemon with the container
  answers mixed in first, and the docker CLI's version check;
* ``docker-images``: the runtime's image provider, which does its image work;
* ``docker-instances``: the container root ``tofu-docker``;
* ``docker-storage``: the volume root ``tf-docker-volume``.

The runtime's inventory is joined here from the three parts' lists: each
part lists its own (the images, the containers, the volumes).
"""
from __future__ import annotations

import logging
from typing import Any

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.contract.core import PluginArtifactProtocol
from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker

from .images.provider import DockerImageProvider, images_of
from .instances.containers import DockerContainerAnswers, containers_of
from .instances.model import TOFU_DOCKER, TofuDockerInstanceBuilderModel
from .instances.root import TofuDockerInstanceBuilder
from .names import DOCKER_RUNTIME
from .runtime.daemon import DockerCLIVersionChecker, DockerDaemon
from .runtime.model import DockerContainerBuilderModel
from .storage.model import TF_DOCKER_VOLUME, TofuDockerVolumeStorageBuilderModel
from .storage.root import TofuDockerVolumeStorageBuilder, volumes_of

log = logging.getLogger(__name__)


class DockerContainerBuilder(DockerContainerAnswers, DockerDaemon, PluginArtifactProtocol):
    """A daemon speaking the Docker Engine API, as a runtime: the daemon,
    with the container answers first. Its image work is its image
    provider's, registered apart (``docker-images``)."""

    @classmethod
    def csis_name(cls) -> str:
        return DOCKER_RUNTIME

    def inventory(self) -> dict[str, Any]:
        """Every container, every labelled image in the store and every
        volume (read-only), and under ``owners`` the ``csis_config`` label
        each carries. An image is named by its whole id (``sha256:...``),
        the build id a bake records (``build_id_from_artifact``), so the core
        tells a released build from a leftover; a tag would not match it.
        Each part lists its own; the lists are joined here."""
        images = images_of(self)
        containers = containers_of(self)
        volumes = volumes_of(self)
        owners = {"instances": _owned(containers), "images": _owned(images), "disks": _owned(volumes), "buckets": {}}
        return {"instances": sorted(containers), "images": sorted(images), "disks": sorted(volumes), "buckets": [],
                "owners": owners}


def _owned(listed: dict[str, str]) -> dict[str, str]:
    """The names a configuration owns, with their owners."""
    return {name: owner for name, owner in listed.items() if owner}


class DockerRuntimePluginMetadata(AbstractPluginMetadata):
    """The runtime part: the daemon as the runtime ``docker``."""

    def __init__(self) -> None:
        super().__init__("1", "3.13",
                         {DOCKER_RUNTIME: [DockerContainerBuilderModel, DockerContainerBuilder,
                                           DockerCLIVersionChecker]},
                         {DockerContainerBuilderModel: DockerContainerBuilder},
                         _namespace="docker-runtime")


class DockerImagesPluginMetadata(AbstractPluginMetadata):
    """The images part: the image provider of the runtime ``docker``."""

    def __init__(self) -> None:
        super().__init__("1", "3.13", {DOCKER_RUNTIME: [DockerImageProvider]}, {}, _namespace="docker-images")


class DockerInstancesPluginMetadata(AbstractPluginMetadata):
    """The instances part: the container root ``tofu-docker``."""

    def __init__(self) -> None:
        super().__init__("1", "3.13",
                         {TOFU_DOCKER: [TofuDockerInstanceBuilderModel, TofuDockerInstanceBuilder, TofuVersionChecker]},
                         {TofuDockerInstanceBuilderModel: TofuDockerInstanceBuilder},
                         _namespace="docker-instances")


class DockerStoragePluginMetadata(AbstractPluginMetadata):
    """The storage part: the volume root ``tf-docker-volume``."""

    def __init__(self) -> None:
        super().__init__("1", "3.13",
                         {TF_DOCKER_VOLUME: [TofuDockerVolumeStorageBuilderModel, TofuDockerVolumeStorageBuilder]},
                         {TofuDockerVolumeStorageBuilderModel: TofuDockerVolumeStorageBuilder},
                         _namespace="docker-storage")


def initialize_runtime() -> DockerRuntimePluginMetadata:
    log.debug("Initializing the docker runtime")
    return DockerRuntimePluginMetadata()


def initialize_images() -> DockerImagesPluginMetadata:
    log.debug("Initializing the docker runtime's image provider")
    return DockerImagesPluginMetadata()


def initialize_instances() -> DockerInstancesPluginMetadata:
    log.debug("Initializing the docker container root")
    return DockerInstancesPluginMetadata()


def initialize_storage() -> DockerStoragePluginMetadata:
    log.debug("Initializing the docker volume root")
    return DockerStoragePluginMetadata()
