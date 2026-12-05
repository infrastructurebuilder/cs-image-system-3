# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The cloud double: a cloud-shaped runtime, its instance root and two
storage roots, all of which exist only inside a test run.

The container double (:mod:`~cs_image_system.system.testing.double`) has no
instance and no storage. This one has what only a cloud shows, so the
core's rules about them are proven with no provider installed (research
R6 of specification 007):

- the runtime :data:`CLOUD`, on the kit's ``CloudBuilderBase``: network
  facts discovered online and adopted offline, a session mechanism whose
  agent is baked and whose tunnel is an SSH proxy, instances read, relabelled
  and powered in place;
- the instance root :data:`ROOTS` and two storage roots on the neutral
  roots of ``tofu-roots``, so the archive, restore, wipe and destroy-
  whitelist ordering and the launch bindings are that library's own code:
  :data:`DISK`, zonal, single-attach and archivable (shaped like a block
  volume), and :data:`BUCKET`, regional, non-POSIX, with a data lifecycle
  (shaped like an object store).

What the provider would answer is an in-memory :class:`Account`, a fresh
one per test, read through :func:`account`. The roots' modules
(``tfmodules/test_cloud_*``) exist nowhere: the double's roots are emitted
and planned in stubbed runs only, and must never be applied.

Like the container double it is never an installed entry point. :func:`stub`
adds it to the plugins the loader replays for the length of one test; hand
it to the kit's run beside the container double's::

    kit.Run(tmp_path, monkeypatch, fixture=FIXTURE, stubs=(double.stub, cloud_double.stub))
"""
from __future__ import annotations

import sys
from collections.abc import Mapping
from dataclasses import dataclass as plain_dataclass
from dataclasses import field
from typing import Any

from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base import power_state as ps
from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.base.basic.builder_base_cloud import CloudBuilderBase
from cs_image_system.base.basic.builder_base_storage import CARDINALITY_SINGLE
from cs_image_system.base.models.cloud_builder import CloudBuilderModel, CloudNetworkingConfig
from cs_image_system.base.models.credentials import CredentialsBase
from cs_image_system.base.models.executable import ExecutableModel
from cs_image_system.base.models.instance import Instance
from cs_image_system.base.models.module_variables import ModuleVariables
from cs_image_system.base.models.provider_specific_image import ProviderSpecificImage
from cs_image_system.base.models.storage import (
    STORAGE_STATE_ACTIVE,
    STORAGE_STATE_ARCHIVED,
    STORAGE_STATE_DESTROYED,
    Storage,
)
from cs_image_system.contract.constants import DEFAULT, OOPS_DEFAULTS, VCT
from cs_image_system.contract.core import PluginArtifactProtocol
from cs_image_system.contract.fields import fk_field
from cs_image_system.contract.hcl import HclRaw, hcl_expr
from cs_image_system.contract.image import ImageQuery
from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.contract.names import super_safe_name
from cs_image_system.engine import loader
from cs_image_system.tofu_roots.tofu_instance_builder import TofuInstanceBuilderBase, TofuVersionChecker
from cs_image_system.tofu_roots.tofu_models import TofuInstanceBuilderModelBase, TofuStorageBuilderModelBase
from cs_image_system.tofu_roots.tofu_storage_builder import (
    TofuStorageBuilderBase,
    storage_groups,
    storage_public_read,
)

#: the ``type:`` word of the runtime, and the key of its image-source block
CLOUD = "test-cloud"
#: the ``type:`` words of its instance root and its two storage roots
ROOTS, DISK, BUCKET = "tofu-test-cloud", "test-cloud-disk", "test-cloud-bucket"
#: the namespace its registrations carry (the container double's)
NAMESPACE = "testing"
#: what its image query answers, whatever is asked
BASE_IMAGE = "test-cloud-base"
#: the one session mechanism it knows
SESSION = "double-session"
#: the command line its scripts call: a word no machine has
CLI = "double-cloud"
#: the provider its roots require: the builtin one, which names no cloud
BUILTIN = ("terraform", "terraform.io/builtin/terraform")


# ------------------------------------------------------------------ the account

@plain_dataclass
class Machine:
    """One machine the account holds under an instance's name."""
    id: str
    image: str
    state: str = "running"
    tags: dict[str, str] = field(default_factory=dict)


@plain_dataclass
class Account:
    """What the double's provider holds. ``volumes`` are keyed by id and
    carry the storage's ``name``; ``snapshots`` and ``buckets`` are keyed by
    name; a bucket reports a data lifecycle only when it has a ``rules`` key.
    ``retags`` and ``session`` journal what was done to it."""
    networks: dict[str, list[str]] = field(default_factory=lambda: {"net-default": ["subnet-a", "subnet-b"]})
    default_network: str = "net-default"
    security_groups: set[str] = field(default_factory=lambda: {"sg-relay"})
    machines: dict[str, list[Machine]] = field(default_factory=dict)
    volumes: dict[str, dict[str, Any]] = field(default_factory=dict)
    snapshots: dict[str, dict[str, Any]] = field(default_factory=dict)
    buckets: dict[str, dict[str, Any]] = field(default_factory=dict)
    images: list[dict[str, Any]] = field(default_factory=list)
    session: list[tuple[str, str]] = field(default_factory=list)
    retags: list[tuple[str, str, dict[str, str]]] = field(default_factory=list)


_ACCOUNT = Account()


def account() -> Account:
    """The account of the test that is running (the one :func:`stub` gave it)."""
    return _ACCOUNT


# ------------------------------------------------------------------ the runtime

@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class CloudDoubleNetworking(CloudNetworkingConfig):
    security_groups: list[str] = field(default_factory=list)


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class CloudDoubleModel(CloudBuilderModel[CredentialsBase]):
    """The runtime's declaration: a region, a zone, optional networking and
    an optional session mechanism with the profile its machines get."""
    type = CLOUD
    networking: CloudDoubleNetworking | None = None  # type: ignore[assignment]  # a tree may declare none
    zone: str | None = None
    session_mechanism: str | None = None
    session_instance_profile: str | None = None
    state_configuration: str = fk_field(target=VCT.STATE_BACKEND_MODEL, default=DEFAULT,
                                        metadata={"description": "The state manager this runtime's roots use",
                                                  "required": True})

    @classmethod
    def csis_name(cls) -> str:
        return CLOUD


class CloudDoubleImage(ProviderSpecificImage):
    @classmethod
    def csis_name(cls) -> str:
        return CLOUD

    def get_query_assets(self) -> dict[str, Any] | None:
        return {"image": str(self.identifier)} if self.is_resolved() else None


_POWER = {"pending": ps.STARTING, "running": ps.RUNNING, "stopping": ps.STOPPING,
          "stopped": ps.STOPPED, "terminated": ps.ABSENT}


class CloudDouble(CloudBuilderBase[CloudDoubleModel], PluginArtifactProtocol):
    """The runtime's builder: every question is answered from the account."""

    @classmethod
    def csis_name(cls) -> str:
        return CLOUD

    @property
    def model(self) -> CloudDoubleModel:
        return self._model

    # images and bakes
    def provider_specific_image_class(self) -> type[ProviderSpecificImage]:
        return CloudDoubleImage

    def supported_query_keys(self) -> frozenset[str]:
        return frozenset({"name", "publisher"})

    def translate_image_query(self, query: ImageQuery) -> dict[str, Any]:
        return {"name": query.name, "publisher": list(query.publisher or [])}

    def query_provider_image(self, os_builder: Any) -> tuple[str, str, Mapping[str, Any]] | None:
        return BASE_IMAGE, "nobody", {}

    def query_images(self, series: list[str]) -> list[dict[str, Any]]:
        return [dict(i) for i in account().images]

    def retag_image(self, image_id: str, tags: dict[str, str]) -> bool:
        account().retags.append(("image", image_id, dict(tags)))
        return True

    def default_bake_user(self, family: str) -> str | None:
        return "cloud-user"

    def packer_source_type(self) -> str:
        return "null"

    def packer_source_blocks(self, image: Any, *, runtime: str, source_type: str, subconfig: Any,
                             self_subconfig: Any, psi: Any, tags: dict[str, str],
                             final_name: str, pinned: str | None) -> list[str]:
        return [f'source "{source_type}" "{image.get_name()}" {{', '  communicator = "none"', "}"]

    # network facts: checked against the account online, adopted offline
    def network_facts(self) -> dict[str, Any]:
        net = self.model.networking
        if net is None:
            return {}
        acct, me = account(), self.get_name()
        network = acct.default_network if net.network in OOPS_DEFAULTS else net.network
        if network not in acct.networks:
            raise ValueError(f"runtime {me}: network {network} is not in the account")
        subnets = [s.get_subnet_id() for s in net.subnets]
        for subnet in subnets:
            if subnet not in acct.networks[network]:
                raise ValueError(f"runtime {me}: subnet {subnet} is not in network {network}")
        for group in net.security_groups:
            if group not in acct.security_groups:
                raise ValueError(f"runtime {me}: security group {group} is not in the account")
        return self.recorded_network_facts(network, subnets, list(net.security_groups))

    def adopt_network_facts(self, facts: Mapping[str, Any]) -> list[str]:
        net = self.model.networking
        if net is None:
            return []
        declared = net.network
        if declared in OOPS_DEFAULTS and facts.get("network"):
            net.network = str(facts["network"])
        return self.network_coverage_problems(self.get_name(), facts, declared_network=declared,
                                              subnets=[s.get_subnet_id() for s in net.subnets],
                                              security_groups=list(net.security_groups))

    # machines: ours or unlabelled, never another configuration's
    def _named(self, name: str) -> Machine | None:
        lineage = self._get_context().services.lineage
        found = [m for m in account().machines.get(name, []) if lineage.ours_or_unlabelled(m.tags)]
        standing = [m for m in found if m.state != "terminated"]
        return (standing or found or [None])[0]

    def _running(self, name: str) -> Machine | None:
        machine = self._named(name)
        return machine if machine is not None and machine.state == "running" else None

    def instance_tags(self, instance_name: str) -> dict[str, str] | None:
        machine = self._named(instance_name)
        return None if machine is None else dict(machine.tags)

    def retag_instance(self, instance_name: str, tags: dict[str, str]) -> bool:
        machine = self._named(instance_name)
        if machine is None:
            return False
        machine.tags.update({k: str(v) for k, v in tags.items()})
        account().retags.append(("instance", machine.id, dict(tags)))
        return True

    def can_query_instance_boot_image(self) -> bool:
        return True

    def query_instance_boot_image(self, instance_name: str) -> str | None:
        machine = self._running(instance_name)
        return None if machine is None else machine.image

    def can_query_instance_power_state(self) -> bool:
        return True

    def query_instance_power_state(self, instance_name: str) -> str | None:
        machine = self._named(instance_name)
        return ps.ABSENT if machine is None else _POWER.get(machine.state, ps.UNKNOWN)

    # the session: an agent baked into the image, a tunnel for SSH
    def session_mechanism(self) -> str | None:
        mechanism = self.model.session_mechanism
        if mechanism and mechanism != SESSION:
            raise ValueError(f"runtime {self.get_name()}: unknown session mechanism {mechanism!r} "
                             f"(supported: {SESSION})")
        return mechanism or None

    def session_agent_commands(self, os_family: str | None = None) -> list[str]:
        if self.session_mechanism() is None:
            return []
        os_type = self._get_context().services.images.os_type_for_family(os_family)
        return [f"# session mechanism '{SESSION}' ({self.get_name()}): its agent",
                os_type.package_install_command([f"{SESSION}-agent"]),
                os_type.service_enable_command(f"{SESSION}-agent")]

    def session_verify_commands(self, os_family: str | None = None) -> list[str]:
        if self.session_mechanism() is None:
            return []
        return [f"# verify: the {SESSION} agent is baked", f"command -v {SESSION}-agent >/dev/null 2>&1"]

    def session_instance_profile(self) -> str | None:
        return self.model.session_instance_profile if self.session_mechanism() else None

    def ssh_proxy_command(self, instance_name: str) -> list[str] | None:
        machine = self._running(instance_name) if self.session_mechanism() else None
        if machine is None:
            return None
        return [CLI, "session", "tunnel", "--target", machine.id, "--port", "%p", "--region", self.model.get_region()]

    def run_session_command(self, instance_name: str, script: str, timeout: int = 300) -> tuple[int, str]:
        if self._running(instance_name) is None:
            state = ps.describe(self.query_instance_power_state(instance_name))
            raise RuntimeError(f"runtime {self.get_name()}: cannot run a command on {instance_name!r}: it is {state}")
        account().session.append((instance_name, script))
        return 0, ""


class CloudDoubleMetadata(AbstractPluginMetadata):
    """What the runtime registers: its model and its builder."""

    def __init__(self) -> None:
        super().__init__("1", "3.13", {CLOUD: [CloudDoubleModel, CloudDouble]}, {CloudDoubleModel: CloudDouble},
                         _namespace=NAMESPACE)


# ------------------------------------------------------------------ the roots

class _Builtin:
    """The provider every root of the double requires: the builtin one."""

    def _provider_name(self) -> str:
        return BUILTIN[0]

    def _provider_source(self) -> str:
        return BUILTIN[1]

    def _provider_config(self, rtb: Any) -> dict[str, Any] | None:
        return None


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class CloudDoubleRootModel(TofuInstanceBuilderModelBase):
    type = ROOTS

    @classmethod
    def csis_name(cls) -> str:
        return ROOTS


class CloudDoubleRoot(_Builtin, TofuInstanceBuilderBase[CloudDoubleRootModel]):
    """The instance root: one module call per machine; detaching a storage
    destroys its attachment."""

    @classmethod
    def csis_name(cls) -> str:
        return ROOTS

    def _module_dirname(self) -> str:
        return "test_cloud_machine"

    def _module_resource(self) -> str:
        return "terraform_data"

    def _attachment_address(self, instance_name: str, storage: str) -> str | None:
        return f"{self._module_address(instance_name)}.terraform_data.attachment"

    def _module_args(self, ctx: Any, rtb: Any, instance: Instance,
                     params: dict[str, Any] | None = None) -> dict[str, Any]:
        label = super_safe_name(instance.get_name())
        args: dict[str, Any] = {"name": instance.get_name()}
        pinned = ctx.services.lineage.pinned_instance_build(instance)
        psi = ctx.get_provider_specific_image(instance.image, rtb.get_name()) if rtb and instance.image else None
        if pinned:
            args["image_id"] = pinned
        elif psi is not None and psi.is_resolved():
            args["image_id"] = psi.identifier
        elif psi is not None:
            args["image_id"] = f"var.{self._image_var(label)}"
            args["image_name_pattern"] = f"{psi.deferred_name_pattern}*"
        if rtb:
            args["machine_type"] = getattr(instance, "machine_type", None) or rtb.get_default_machine_type()
            if rtb.model.networking is not None:
                args["subnet_id"] = rtb.model.networking.default_subnet_id
            zone = instance.availability_zone or rtb.model.zone
            if zone:
                args["zone"] = zone
            profile = rtb.session_instance_profile()
            if profile:
                args["session_profile"] = profile
        tags = {**(instance.get_tags() or {}), **ctx.services.lineage.config_tags()}
        if tags:
            args["tags"] = tags
        if params is not None:
            args.update(self._launch_args(ctx, label, params))
        return args

    def _launch_args(self, ctx: Any, label: str, params: dict[str, Any]) -> dict[str, Any]:
        variables = self._launch_template_variables(ctx, params, "")
        args: dict[str, Any] = {"user_data": HclRaw(f'templatefile("${{path.module}}/'
                                                    f'{self._user_data_template_name(label)}", '
                                                    f'{hcl_expr(variables, 2)})')}
        if variables.get("disk"):
            args["disks"] = variables["disk"]
        return args


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class DiskModel(TofuStorageBuilderModelBase[ModuleVariables]):
    type = DISK
    size: int = 10

    @classmethod
    def csis_name(cls) -> str:
        return DISK


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class BucketModel(TofuStorageBuilderModelBase[ModuleVariables]):
    type = BUCKET

    @classmethod
    def csis_name(cls) -> str:
        return BUCKET


def _tags(root: TofuStorageBuilderBase[Any], storage: Storage) -> dict[str, str]:
    return {**(root.model.variables.merged_tags(storage.tags) or {}),
            **root._get_context().services.lineage.config_tags()}


class DiskRoot(_Builtin, TofuStorageBuilderBase[DiskModel]):
    """A zonal, single-attach disk that is archived to a snapshot by name
    and restored from it."""

    @classmethod
    def csis_name(cls) -> str:
        return DISK

    @classmethod
    def capability_type(cls) -> str:
        return "disk"

    def is_zonal(self) -> bool:
        return True

    def attachment_cardinality(self) -> str:
        return CARDINALITY_SINGLE

    def supports_archive(self) -> bool:
        return True

    def base_image_prerequisites(self, os_family: str | None = None) -> list[str]:
        return [f"# storage type 'disk' ({self.get_name()}): nothing to bake"]

    def module_dirname(self) -> str:
        return "test_cloud_disk"

    def _archived(self, storage: Storage) -> bool:
        return self._get_context().meta_state.storage_state(storage.get_name()) == STORAGE_STATE_ARCHIVED

    def module_args(self, storage: Storage) -> dict[str, Any]:
        args: dict[str, Any] = {**self.model.variables.as_module_args(), "name": storage.get_name(),
                                "size": self.model.size}
        if self._archived(storage):
            args["snapshot_name"] = self.archive_name(storage)
        rtb = self._get_context().runtime_builders.get(self.model.get_runtime_provider())
        net = getattr(rtb.model, "networking", None) if rtb else None
        zone = (storage.availability_zone or (net.default_availability_zone if net else None)
                or (getattr(rtb.model, "zone", None) if rtb else None))
        if zone:
            args["zone"] = zone
        args["tags"] = _tags(self, storage)
        return args

    # launch: a block device, found by the volume id the root outputs
    def launch_mount(self, storage: Any, mapping: Any, index: int) -> dict[str, Any]:
        return {"device": f"/dev/vd{chr(ord('b') + index)}"}

    def launch_script_lines(self, mount: dict[str, Any], group: Any) -> list[str]:
        name = mount["storage"]
        return [*self.mount_header_lines(mount), f"DEV='{mount['device']}'",
                f'BYID="/dev/disk/by-id/double-${{disk["{name}"].volume_id}}"',
                *self.block_device_lines(mount), *self.group_subtree_lines(mount, group)]

    def launch_tasks(self, mount: dict[str, Any], group: Any) -> list[dict[str, Any]]:
        tasks = [self.mount_directory_task(mount), *self.block_device_tasks(mount, str(mount["device"]))]
        return tasks + ([self.group_subtree_task(mount, group)] if group else [])

    def launch_variables(self) -> tuple[str, ...]:
        return ("disk",)

    def launch_bindings(self, mount: dict[str, Any], group: Any, outputs: str) -> dict[str, Any]:
        return {"disk": {"volume_id": HclRaw(f"{outputs}.volume_id"), "device_name": mount["device"]}}

    # lookup: the archive while archived, else the volume of the storage's name
    def _lookup(self, storage: Storage) -> dict[str, Any] | None:
        acct = account()
        if self._archived(storage):
            snap = acct.snapshots.get(self.archive_name(storage))
            return None if snap is None else {"id": snap["id"], "state": "archived", "archive": snap["id"],
                                              "tags": dict(snap.get("tags") or {})}
        found = [v for v in acct.volumes.values() if v.get("name") == storage.get_name()]
        ours, elsewhere = self._owned(found, lambda v: v.get("tags") or {})
        if not ours:
            return self._elsewhere(elsewhere, "a disk") if elsewhere else None
        return {"id": ours[0]["id"], "state": "active", "tags": dict(ours[0].get("tags") or {})}

    def retag_storage(self, storage: Storage, tags: dict[str, str]) -> bool:
        found = self._lookup(storage)
        if not found or not found.get("present", True):
            return False
        volume = account().volumes.get(str(found["id"]))
        if volume is not None:                       # the disk itself carries the id from now on
            volume.setdefault("tags", {}).update({k: str(v) for k, v in tags.items()})
        account().retags.append(("storage", str(found["id"]), dict(tags)))
        return True

    # transitions: snapshot before the destroy, restore after the apply
    def transition_actions(self, storage: Storage, from_state: str | None, to_state: str) -> list[ExecutableModel]:
        name, snap, label = storage.get_name(), self.archive_name(storage), self.storage_label(storage)
        if from_state == STORAGE_STATE_ACTIVE and to_state == STORAGE_STATE_ARCHIVED:
            return [self._script(f"archive-{label}.sh",
                                 f"{CLI} snapshot exists --name {snap} && exit 0\n"
                                 f"{CLI} snapshot create --disk {name} --name {snap} --wait\n")]
        if from_state == STORAGE_STATE_ARCHIVED and to_state == STORAGE_STATE_DESTROYED:
            return [self._script(f"unarchive-{label}.sh", f"{CLI} snapshot delete --name {snap}\n")]
        return []

    def post_transition_actions(self, storage: Storage, from_state: str | None, to_state: str) -> list[ExecutableModel]:
        if from_state == STORAGE_STATE_ARCHIVED and to_state == STORAGE_STATE_ACTIVE:
            return [self._script(f"restore-{self.storage_label(storage)}.sh",
                                 f"{CLI} snapshot delete --name {self.archive_name(storage)}\n")]
        return []


class BucketRoot(_Builtin, TofuStorageBuilderBase[BucketModel]):
    """A regional, non-POSIX bucket named for its storage, with a data
    lifecycle, wiped before it is destroyed."""

    LIFECYCLE_KEYS = ("transition_days", "tier", "expire_days")
    TIERS = ("cool", "cold")

    @classmethod
    def csis_name(cls) -> str:
        return BUCKET

    @classmethod
    def capability_type(cls) -> str:
        return "bucket"

    def is_posix(self) -> bool:
        return False

    def base_image_prerequisites(self, os_family: str | None = None) -> list[str]:
        os_type = self._get_context().services.images.os_type_for_family(os_family)
        return [f"# storage type 'bucket' ({self.get_name()}): the double's command line",
                f"command -v {CLI} >/dev/null 2>&1 || {os_type.package_install_command([CLI])}"]

    def verify_commands(self, os_family: str | None = None) -> list[str]:
        return [f"# verify: {CLI} is baked", f"command -v {CLI} >/dev/null 2>&1"]

    def module_dirname(self) -> str:
        return "test_cloud_bucket"

    def validate_lifecycle(self, storage: Storage) -> list[str]:
        spec, name = storage.lifecycle, storage.get_name()
        if not spec:
            return []
        if not isinstance(spec, dict):
            return [f"storage '{name}': lifecycle must be a map"]
        errors = [f"storage '{name}': unknown lifecycle keys {sorted(set(spec) - set(self.LIFECYCLE_KEYS))}"
                  ] if set(spec) - set(self.LIFECYCLE_KEYS) else []
        for key in ("transition_days", "expire_days"):
            value = spec.get(key)
            if value is not None and (not isinstance(value, int) or isinstance(value, bool) or value <= 0):
                errors.append(f"storage '{name}': lifecycle.{key} must be a positive int, got {value!r}")
        if spec.get("transition_days") and spec.get("tier") not in self.TIERS:
            errors.append(f"storage '{name}': lifecycle.tier must be one of {list(self.TIERS)}, "
                          f"got {spec.get('tier')!r}")
        return errors

    def module_args(self, storage: Storage) -> dict[str, Any]:
        args: dict[str, Any] = {**self.model.variables.as_module_args(), "bucket_name": storage.get_name()}
        spec = storage.lifecycle or {}
        if spec:
            args["lifecycle_rules"] = [{"id": "csis", "transition_days": int(spec.get("transition_days") or 0),
                                        "tier": str(spec.get("tier") or ""),
                                        "expire_days": int(spec.get("expire_days") or 0)}]
        if storage_groups(storage):
            args["group_prefixes"] = sorted(storage_groups(storage))
        if storage_public_read(storage):
            args["public_read"] = True
        args["tags"] = _tags(self, storage)
        return args

    def launch_script_lines(self, mount: dict[str, Any], group: Any) -> list[str]:
        return [*self.mount_header_lines(mount), f"# bucket {mount['storage']}: reached through {CLI}; no mount"]

    def launch_tasks(self, mount: dict[str, Any], group: Any) -> list[dict[str, Any]]:
        return [{"name": f"storage {mount['storage']} (bucket): no mount",
                 "ansible.builtin.debug": {"msg": "no mount"}}]

    def _lookup(self, storage: Storage) -> dict[str, Any] | None:
        bucket = account().buckets.get(storage.get_name())
        if bucket is None:
            return None
        tags = dict(bucket.get("tags") or {})
        lineage = self._get_context().services.lineage
        if lineage.belongs_to_another_configuration(tags):
            return self._elsewhere(lineage.owner_of(tags), "a bucket")
        found: dict[str, Any] = {"id": storage.get_name(), "state": "active", "tags": tags}
        if "rules" in bucket:
            found["lifecycle"] = {"rules": list(bucket["rules"])} if bucket["rules"] else {}
        return found

    def retag_storage(self, storage: Storage, tags: dict[str, str]) -> bool:
        found = self._lookup(storage)
        if not found or not found.get("present", True):
            return False
        bucket = account().buckets.get(storage.get_name())
        if bucket is not None:                       # the bucket itself carries the id from now on
            bucket.setdefault("tags", {}).update({k: str(v) for k, v in tags.items()})
        account().retags.append(("storage", storage.get_name(), dict(tags)))
        return True

    def transition_actions(self, storage: Storage, from_state: str | None, to_state: str) -> list[ExecutableModel]:
        if to_state != STORAGE_STATE_DESTROYED:
            return []
        wipe = ExecutableModel(name=CLI, type_="executable", binary=CLI)
        wipe.args = ["bucket", "wipe", storage.get_name()]
        wipe.working_directory = self.get_path_for_phase(ExecutionLifecyclePhase.STORAGE_GENERATION,
                                                         suffix=".tf").parent
        return [wipe]


class CloudDoubleRootsMetadata(AbstractPluginMetadata):
    """What the roots register: the instance root with the ``tofu`` version
    checker, and the two storage roots."""

    def __init__(self) -> None:
        super().__init__("1", "3.13",
                         {ROOTS: [CloudDoubleRootModel, CloudDoubleRoot, TofuVersionChecker],
                          DISK: [DiskModel, DiskRoot], BUCKET: [BucketModel, BucketRoot]},
                         {CloudDoubleRootModel: CloudDoubleRoot, DiskModel: DiskRoot, BucketModel: BucketRoot},
                         _namespace=NAMESPACE)


def stub(monkeypatch: Any, acct: Account | None = None) -> None:
    """Add the cloud double and its roots to the plugins every registry is
    loaded with, with a fresh account (or ``acct``), for the length of the
    test that owns ``monkeypatch``."""
    monkeypatch.setattr(sys.modules[__name__], "_ACCOUNT", acct or Account())
    discovered = loader._discovered_plugins

    def with_the_cloud() -> tuple[loader.DiscoveredPlugin, ...]:
        return (*discovered(),
                loader.DiscoveredPlugin("runtime", CLOUD, None, CloudDoubleMetadata),
                loader.DiscoveredPlugin("instance", ROOTS, None, CloudDoubleRootsMetadata))

    monkeypatch.setattr(loader, "_discovered_plugins", with_the_cloud)
