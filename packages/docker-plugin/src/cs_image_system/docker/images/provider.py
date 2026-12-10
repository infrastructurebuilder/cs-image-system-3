# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The docker runtime's image work, registered apart from the runtime as
its image provider: the vendor's image pulled and pinned by digest, the
images of ours in the daemon's store, their disposal, the tags that move
on them and the release tag, the naming rules, the Packer source and its
post-processor, and the runtime's part of the image-source catalog.

Images live in the daemon's own store; a build is its image id, its names
are tags, and what a label cannot say after the build (a parent bound
later, a release) is said by a tag that MOVES. The daemon is reached only
through the runtime the provider is bound to (:class:`~..names.DockerDaemonCall`).
"""
from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from typing import Any, cast

from cs_image_system.base.basic.builder_base_image_provider import ImageProviderBase
from cs_image_system.base.models.executable import ExecutableModel
from cs_image_system.base.models.os_builder_runtime_config import OSBuilderBaseImageBuilderSubconfig
from cs_image_system.base.models.provider_specific_image import ProviderSpecificImage
from cs_image_system.contract.image import ImageQuery
from cs_image_system.contract.image_sources import container_reference
from cs_image_system.contract.lineage_vocabulary import CONFIG_TAG, TAG_PREFIX

from ..names import (
    DOCKER_RUNTIME,
    DockerDaemonCall,
    full_id,
    is_digest_reference,
    is_image_id,
    movable_tag,
    parse_movable_tag,
    same_repository,
    short_id,
    tag_name,
    tag_problem,
)
from .packer_source import DOCKER_SOURCE, SOURCE_IMAGE_KEY, docker_source, docker_tag_post_processor
from .provider_specific_image import DockerProviderSpecificImage

#: the keys of the system's image-query vocabulary a daemon can answer: a
#: repository (`name`), a tag (`version`), a registry namespace (`publisher`),
#: a platform (`architecture`), and `native.image` verbatim
DOCKER_QUERY_KEYS: frozenset[str] = frozenset({"name", "version", "publisher", "architecture", "native"})
_PLATFORMS = {"x86_64": "linux/amd64", "amd64": "linux/amd64", "arm64": "linux/arm64", "aarch64": "linux/arm64"}

log = logging.getLogger(__name__)


def translate_image_query(query: ImageQuery) -> dict[str, Any]:
    """The system's query in the daemon's words: ``{"reference":
    "<repository>:<tag>", "platform": "<os/arch>" | None}``. A key the daemon
    cannot answer raises ValueError naming it (``validate`` refuses first)."""
    unsupported = sorted(k for k in query.keys() if k not in DOCKER_QUERY_KEYS)
    if unsupported:
        raise ValueError(f"a container daemon cannot translate image query key(s) {', '.join(unsupported)}")
    reference = container_reference(query)
    if not reference:
        raise ValueError("a container image query names a repository (`name`) or `native.image`")
    platform = _PLATFORMS.get(str(query.architecture)) if query.architecture else None
    return {"reference": reference, "platform": platform}


class DockerImageProvider(ImageProviderBase):
    """The image work of a daemon speaking the Docker Engine API, for the
    runtime it is bound to."""

    #: This runtime type's part of the release-owned image-source catalog: the
    #: `docker` blocks, shipped as this package's ``data/image-sources.yml``
    #: (the core reads the file); the local modification tests
    #: read their stand-in container from them.
    image_source_package = "cs_image_system.docker.images"

    @classmethod
    def csis_name(cls) -> str:
        return DOCKER_RUNTIME

    @classmethod
    def vendor_image_keys(cls) -> tuple[str, ...] | None:
        """A base's source names the vendor's image by its ``image`` key
        (``<name>@sha256:...``, the digest the query resolved)."""
        return (SOURCE_IMAGE_KEY,)

    def _daemon(self) -> DockerDaemonCall:
        """The runtime this provider is bound to, as the daemon's call."""
        return cast(DockerDaemonCall, self.runtime)

    def _name(self) -> str:
        return self._daemon().get_name()

    def provider_specific_image_class(self) -> type[ProviderSpecificImage]:
        return DockerProviderSpecificImage

    def prepare_provider_specific_image(self, psi: ProviderSpecificImage) -> None:
        """An image of this runtime knows the repository its builds are
        tagged into: the floating tag of a deferred one is read from it."""
        if isinstance(psi, DockerProviderSpecificImage):
            psi.repository = self._daemon().model.get_repository()

    def _inspect(self, reference: str) -> dict[str, Any] | None:
        res = self._daemon().docker_call("image", "inspect", reference, check=False)
        if res.returncode != 0:
            return None
        data = json.loads(res.stdout or "[]")
        return dict(data[0]) if data else None

    @staticmethod
    def _record(info: Mapping[str, Any]) -> dict[str, Any]:
        """The parts of an inspect answer the system keeps (serialisable)."""
        cfg = dict(info.get("Config") or {})
        return {"Id": info.get("Id"), "RepoTags": list(info.get("RepoTags") or []),
                "RepoDigests": list(info.get("RepoDigests") or []), "Created": info.get("Created"),
                "Architecture": info.get("Architecture"), "Os": info.get("Os"),
                "Labels": dict(cfg.get("Labels") or {}), "Size": info.get("Size")}

    # ------------------------------------------------------------- the image query
    def supported_query_keys(self) -> frozenset[str]:
        return DOCKER_QUERY_KEYS

    def translate_image_query(self, query: ImageQuery) -> dict[str, Any]:
        return translate_image_query(query)

    def _pull(self, reference: str, platform: str | None) -> dict[str, Any]:
        args = ["pull", "--quiet"]
        if platform:
            args += ["--platform", platform]
        self._daemon().docker_call(*args, reference, timeout=1800)
        info = self._inspect(reference)
        if info is None:
            raise RuntimeError(f"docker runtime {self._name()}: {reference} pulled but not inspectable")
        return info

    def _resolved(self, reference: str, info: Mapping[str, Any], publisher: str) -> tuple[str, str, Mapping[str, Any]]:
        """``(identifier, owner, record)``: the identifier is the digest
        reference ``<repository>@sha256:...`` (recorded, so a vendor moving
        a tag shows as a move), the owner the publisher."""
        digests = list(info.get("RepoDigests") or [])
        repo = reference.split("@", 1)[0].rsplit(":", 1)[0] if ("@" in reference or ":" in reference.rsplit("/", 1)[-1]) else reference
        chosen = next((d for d in digests if d.split("@", 1)[0] == repo), digests[0] if digests else None)
        identifier = chosen or str(info.get("Id"))
        return identifier, publisher, self._record(info)

    def query_provider_image(self, os_builder: OSBuilderBaseImageBuilderSubconfig) -> tuple[str, str, Mapping[str, Any]] | None:
        q = os_builder.image_query() if os_builder else ImageQuery()
        native = self.translate_image_query(q)
        reference = str(native["reference"])
        info = self._pull(reference, native.get("platform"))
        publisher = q.publisher[0] if q.publisher else "library"
        return self._resolved(reference, info, str(publisher))

    def query_provider_image_by_id(self, os_builder: OSBuilderBaseImageBuilderSubconfig,
                                   image_id: str) -> tuple[str, str, Mapping[str, Any]] | None:
        """The image an entry pins by ``image_id``: a digest reference
        (``<repository>@sha256:...``), pulled and inspected."""
        if not is_digest_reference(image_id):
            raise ValueError(f"docker runtime {self._name()}: image_id {image_id!r} is not a digest reference "
                             "(`<repository>@sha256:<digest>`); a tag moves, a digest does not")
        q = os_builder.image_query() if os_builder else ImageQuery()
        platform = _PLATFORMS.get(str(q.architecture)) if q.architecture else None
        info = self._pull(image_id, platform)
        publisher = q.publisher[0] if q.publisher else "library"
        return image_id, str(publisher), self._record(info)

    # ------------------------------------------------------- the images of ours
    def _our_images(self) -> list[dict[str, Any]]:
        """Every image in the store that carries a lineage series label."""
        res = self._daemon().docker_call("image", "ls", "--no-trunc", "--filter", f"label={TAG_PREFIX}series",
                                         "--format", "{{.ID}}")
        ids = sorted({ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()})
        out: list[dict[str, Any]] = []
        for iid in ids:
            info = self._inspect(iid)
            if info is not None:
                out.append(self._record(info))
        return out

    def _labels_with_movable(self, record: Mapping[str, Any]) -> dict[str, str]:
        """The image's labels with the movable tags' values on top."""
        labels = {str(k): str(v) for k, v in dict(record.get("Labels") or {}).items()}
        sid = short_id(str(record.get("Id") or ""))
        repo = self._daemon().model.get_repository()
        for ref in record.get("RepoTags") or []:
            r, _, tag = str(ref).rpartition(":")
            if not same_repository(r, repo):
                continue
            parsed = parse_movable_tag(tag)
            if parsed and parsed[0] == sid:
                labels[parsed[1]] = parsed[2]
        return labels

    def _display_name(self, record: Mapping[str, Any]) -> str:
        repo = self._daemon().model.get_repository()
        for ref in record.get("RepoTags") or []:
            r, _, tag = str(ref).rpartition(":")
            if same_repository(r, repo) and parse_movable_tag(tag) is None:
                return tag
        return short_id(str(record.get("Id") or ""))

    def query_images(self, series: list[str]) -> list[dict[str, Any]]:
        """Every image in the store labelled with ``csis_series`` (read-only),
        narrowed to the series asked about; its lineage facts are its labels
        as built, with what the movable tags say on top."""
        wanted = set(series or [])
        out: list[dict[str, Any]] = []
        for rec in self._our_images():
            labels = self._labels_with_movable(rec)
            if wanted and labels.get(f"{TAG_PREFIX}series") not in wanted:
                continue
            out.append({"image_id": full_id(str(rec.get("Id"))), "name": self._display_name(rec), "state": "available",
                        "created": str(rec.get("Created") or ""), "tags": labels})
        return out

    # ------------------------------------------------- disposal and tags
    def dispose_image(self, build_id: str) -> bool:
        """Remove one of OUR OWN builds from the store, every tag with it;
        refused while a container was created from it (the container is the
        operator's, and a running one would lose its image)."""
        daemon = self._daemon()
        res = daemon.docker_call("ps", "-a", "--filter", f"ancestor={build_id}", "--format", "{{.Names}}", check=False)
        users = [ln.strip() for ln in (res.stdout or "").splitlines() if ln.strip()]
        if users:
            raise RuntimeError(f"docker runtime {self._name()}: image {short_id(build_id)} is in use by "
                               f"container(s) {', '.join(sorted(users))}; decommission them first")
        res = daemon.docker_call("image", "rm", "--force", build_id, check=False)
        if res.returncode != 0:
            if "No such image" in (res.stderr or "") or "no such image" in (res.stderr or "").lower():
                log.warning(f"docker image {short_id(build_id)} not found on {self._name()}; nothing to remove")
                return False
            raise RuntimeError(f"docker runtime {self._name()}: image rm {short_id(build_id)} failed: "
                               f"{(res.stderr or '').strip()[-300:]}")
        log.info(f"docker image {short_id(build_id)} removed from {self._name()}")
        return True

    def _move_tags(self, image_id: str, new_tags: list[str], stale_prefixes: list[str]) -> None:
        """Put ``new_tags`` on the image (a tag moves off whatever held it),
        then untag the image's own older tags that begin a stale prefix. New
        first: untagging an image's last reference would remove it."""
        daemon = self._daemon()
        repo = daemon.model.get_repository()
        for tag in new_tags:
            daemon.docker_call("tag", image_id, f"{repo}:{tag}")
        info = self._inspect(image_id) or {}
        for ref in info.get("RepoTags") or []:
            r, _, tag = str(ref).rpartition(":")
            if same_repository(r, repo) and tag not in new_tags and any(tag.startswith(p) for p in stale_prefixes):
                daemon.docker_call("rmi", f"{repo}:{tag}", check=False)

    def retag_image(self, image_id: str, tags: dict[str, str]) -> bool:
        """A label is fixed when the image is built, so the lineage facts the
        core stamps after a bake (the parent bound, the fingerprint) are
        carried by MOVABLE TAGS: ``<repository>:<short id>--<key>--<value>``,
        one per key, the older one of the key untagged."""
        if not tags:
            return True
        sid = short_id(image_id)
        new = [movable_tag(image_id, k, str(v)) for k, v in sorted(tags.items())]
        stale = [f"{sid}--{tag_name(k)}--" for k in tags]
        self._move_tags(image_id, new, stale)
        log.info(f"docker image {sid} on {self._name()}: {sorted(tags)} moved onto it as tags")
        return True

    def release_commands(self, build_id: str, tags: dict[str, str]):
        """Mark a released build: the tag ``<repository>:<series>--<model>``
        moves onto it (reviewable, gated by config.apply_release)."""
        daemon = self._daemon()
        series = tag_name(str(tags.get("csis_series") or "build"))
        model = tag_name(str(tags.get("csis_release") or "release"))
        e = ExecutableModel(name="docker", type_="executable", binary=daemon.docker_binary())
        e.args = ["tag", build_id, f"{daemon.model.get_repository()}:{series}--{model}"]
        e.environment = dict(daemon.model.daemon_environment())
        return [e]

    def image_name_as_made(self, name: str) -> str:
        return tag_name(name)

    def image_name_problem(self, name: str) -> str | None:
        return tag_problem(name)

    # --------------------------------------------------------- the bake
    def packer_source_type(self) -> str:
        return DOCKER_SOURCE

    def packer_source_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                             self_subconfig: Any, psi: Any, tags: dict[str, str],
                             final_name: str, pinned: str | None) -> list[str]:
        return docker_source(self._daemon().model, image, runtime=runtime, source_type=source_type,
                             subconfig=subconfig, self_subconfig=self_subconfig, psi=psi, tags=tags,
                             final_name=final_name, pinned=pinned)

    def packer_post_processor_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                                     final_name: str) -> list[str]:
        prefix = subconfig.get_image_output_name() if subconfig is not None else None
        return docker_tag_post_processor(image, repository=self._daemon().model.get_repository(),
                                         source_type=source_type, final_name=final_name, prefix=prefix)

    def build_id_from_artifact(self, artifact_id: str) -> str:
        """The docker builder's manifest artifact_id is the committed image
        id (``sha256:...``), kept whole: a tag is a name, the id is the build."""
        a = (artifact_id or "").strip()
        return full_id(a) if is_image_id(a) else a


def images_of(daemon: DockerDaemonCall) -> dict[str, str]:
    """The images' part of the runtime's inventory: every labelled image in
    the store, by its whole id (the build id a bake records), with the
    configuration whose ``csis_config`` label it carries ("" for none)."""
    out: dict[str, str] = {}
    for rec in DockerImageProvider(cast(Any, daemon))._our_images():
        out[full_id(str(rec.get("Id")))] = str(dict(rec.get("Labels") or {}).get(CONFIG_TAG) or "")
    return out
