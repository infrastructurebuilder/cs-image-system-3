# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The cloud double's roots: an instance root and two storage roots on
this library's neutral bases, which exist only inside a test run.

The test kit's cloud double (``cs_image_system.system.testing.cloud_double``)
is a cloud-shaped runtime and nothing more; the kit imports nothing of this
library. Its roots are here, beside the bases they subclass, so the archive,
restore, wipe and destroy-whitelist ordering and the launch bindings that
the core's own suite proves through them are this library's own code
(research R6 of specification 007):

- the instance root :data:`ROOTS`, one module call per machine; detaching
  a storage destroys its attachment;
- :data:`DISK`, zonal, single-attach and archivable (shaped like a block
  volume), archived to a snapshot by name and restored from it;
- :data:`BUCKET`, regional, non-POSIX, with a data lifecycle (shaped like
  an object store), wiped before it is destroyed;
- :data:`SHARE`, regional, POSIX and many-attach (shaped like a network
  filesystem), mounted through its group's access point, which the
  instance root binds at launch under its own launch variable. The core
  fixture declares none: a test that needs a second kind of storage with a
  launch variable declares one in its copy.

What the provider would answer about the storages is an in-memory
:class:`RootsAccount`, a fresh one per test, read through
:func:`roots_account`; the runtime's part of the account (networks,
machines, images, sessions) is the kit's. The roots' modules
(``tfmodules/test_cloud_*``) exist nowhere: they are emitted and planned in
stubbed runs only, and must never be applied.

Nothing here is an entry point, and this module cannot register itself:
registering is the engine's loader's, which this library does not import.
:func:`cloud_roots` readies a fresh account and answers the word and the
metadata to register; the kit's cloud double registers them when it is
handed that function (``cloud_double.with_roots(cloud_roots)``). It is
reached through :mod:`cs_image_system.tofu_roots.testing`. Nothing in a run
imports it.
"""
from __future__ import annotations

import sys
from dataclasses import dataclass as plain_dataclass
from dataclasses import field
from typing import Any

from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.base.basic.builder_base_storage import CARDINALITY_SINGLE
from cs_image_system.base.models.executable import ExecutableModel
from cs_image_system.base.models.instance import Instance
from cs_image_system.base.models.module_variables import ModuleVariables
from cs_image_system.base.models.storage import (
    STORAGE_STATE_ACTIVE,
    STORAGE_STATE_ARCHIVED,
    STORAGE_STATE_DESTROYED,
    Storage,
)
from cs_image_system.contract.hcl import HclRaw, hcl_expr
from cs_image_system.contract.lifecycle import ExecutionLifecyclePhase
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.contract.names import super_safe_name

from .tofu_instance_builder import TofuInstanceBuilderBase, TofuVersionChecker
from .tofu_models import TofuInstanceBuilderModelBase, TofuStorageBuilderModelBase
from .tofu_storage_builder import TofuStorageBuilderBase, storage_groups, storage_public_read

#: the ``type:`` words of the instance root and its storage roots
ROOTS, DISK, BUCKET, SHARE = "tofu-test-cloud", "test-cloud-disk", "test-cloud-bucket", "test-cloud-share"
#: the namespace their registrations carry (the kit's doubles')
NAMESPACE = "testing"
#: the command line the storages' scripts call: the cloud double's, a word no machine has
CLI = "double-cloud"
#: the provider every root requires: the builtin one, which names no cloud
BUILTIN = ("terraform", "terraform.io/builtin/terraform")


# ------------------------------------------------------------------ the account

@plain_dataclass
class RootsAccount:
    """What the double's provider holds of the storages. ``volumes`` are
    keyed by id and carry the storage's ``name``; ``snapshots``,
    ``buckets`` and ``shares`` are keyed by name; a bucket reports a data
    lifecycle only when it has a ``rules`` key. ``retags`` journals what
    was relabelled."""
    volumes: dict[str, dict[str, Any]] = field(default_factory=dict)
    snapshots: dict[str, dict[str, Any]] = field(default_factory=dict)
    buckets: dict[str, dict[str, Any]] = field(default_factory=dict)
    shares: dict[str, dict[str, Any]] = field(default_factory=dict)
    retags: list[tuple[str, str, dict[str, str]]] = field(default_factory=list)


_ACCOUNT = RootsAccount()


def roots_account() -> RootsAccount:
    """The storages' account of the test that is running (the one
    :func:`cloud_roots` gave it)."""
    return _ACCOUNT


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


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class ShareModel(TofuStorageBuilderModelBase[ModuleVariables]):
    type = SHARE

    @classmethod
    def csis_name(cls) -> str:
        return SHARE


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
        acct = roots_account()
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
        volume = roots_account().volumes.get(str(found["id"]))
        if volume is not None:                       # the disk itself carries the id from now on
            volume.setdefault("tags", {}).update({k: str(v) for k, v in tags.items()})
        roots_account().retags.append(("storage", str(found["id"]), dict(tags)))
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
        bucket = roots_account().buckets.get(storage.get_name())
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
        bucket = roots_account().buckets.get(storage.get_name())
        if bucket is not None:                       # the bucket itself carries the id from now on
            bucket.setdefault("tags", {}).update({k: str(v) for k, v in tags.items()})
        roots_account().retags.append(("storage", storage.get_name(), dict(tags)))
        return True

    def transition_actions(self, storage: Storage, from_state: str | None, to_state: str) -> list[ExecutableModel]:
        if to_state != STORAGE_STATE_DESTROYED:
            return []
        wipe = ExecutableModel(name=CLI, type_="executable", binary=CLI)
        wipe.args = ["bucket", "wipe", storage.get_name()]
        wipe.working_directory = self.get_path_for_phase(ExecutionLifecyclePhase.STORAGE_GENERATION,
                                                         suffix=".tf").parent
        return [wipe]


class ShareRoot(_Builtin, TofuStorageBuilderBase[ShareModel]):
    """A regional, POSIX, many-attach shared filesystem named for its
    storage, mounted through the group's access point (the public-read one
    without a group): the share's id and the access point are bound at
    launch under the launch variable ``share``."""

    @classmethod
    def csis_name(cls) -> str:
        return SHARE

    @classmethod
    def capability_type(cls) -> str:
        return "share"

    def base_image_prerequisites(self, os_family: str | None = None) -> list[str]:
        os_type = self._get_context().services.images.os_type_for_family(os_family)
        return [f"# storage type 'share' ({self.get_name()}): the share's mount helper",
                f"command -v mount.{SHARE} >/dev/null 2>&1 || {os_type.package_install_command([f'{SHARE}-utils'])}"]

    def verify_commands(self, os_family: str | None = None) -> list[str]:
        return ["# verify: the share's mount helper is baked", f"command -v mount.{SHARE} >/dev/null 2>&1"]

    def module_dirname(self) -> str:
        return "test_cloud_share"

    def module_args(self, storage: Storage) -> dict[str, Any]:
        args: dict[str, Any] = {**self.model.variables.as_module_args(), "name": storage.get_name()}
        if storage_groups(storage):
            args["group_access_points"] = sorted(storage_groups(storage))
        if storage_public_read(storage):
            args["public_read"] = True
        args["tags"] = _tags(self, storage)
        return args

    # launch: through the group's access point, both ids by reference as share["<storage>"]
    def launch_script_lines(self, mount: dict[str, Any], group: Any) -> list[str]:
        name, mp = mount["storage"], mount["mount_point"]
        return [*self.mount_header_lines(mount),
                f'SHARE_ID="${{share["{name}"].share_id}}"',
                f'SHARE_AP="${{share["{name}"].access_point_id}}"',
                *self.fstab_mount_lines(mount, f"$SHARE_ID:/ {mp} {SHARE} _netdev,accesspoint=$SHARE_AP,nofail 0 0")]

    def launch_tasks(self, mount: dict[str, Any], group: Any) -> list[dict[str, Any]]:
        name, mp = mount["storage"], mount["mount_point"]
        return [self.mount_directory_task(mount),
                {"name": f"mount share {name} at {mp}",
                 "ansible.posix.mount": {"path": mp, "fstype": SHARE,
                                         "src": "{{ share['" + name + "'].share_id }}:/",
                                         "opts": "_netdev,accesspoint={{ share['" + name + "'].access_point_id }},nofail",
                                         "state": "mounted"}}]

    def launch_variables(self) -> tuple[str, ...]:
        return ("share",)

    def launch_bindings(self, mount: dict[str, Any], group: Any, outputs: str) -> dict[str, Any]:
        access_point = (f'{outputs}.access_point_ids["{group}"]' if group and not mount.get("public_read")
                        else f"{outputs}.public_read_access_point_id")
        return {"share": {"share_id": HclRaw(f"{outputs}.share_id"), "access_point_id": HclRaw(access_point)}}

    # lookup: the share of the storage's name, never another configuration's
    def _lookup(self, storage: Storage) -> dict[str, Any] | None:
        share = roots_account().shares.get(storage.get_name())
        if share is None:
            return None
        tags = dict(share.get("tags") or {})
        lineage = self._get_context().services.lineage
        if lineage.belongs_to_another_configuration(tags):
            return self._elsewhere(lineage.owner_of(tags), "a share")
        return {"id": storage.get_name(), "state": "active", "tags": tags}

    def retag_storage(self, storage: Storage, tags: dict[str, str]) -> bool:
        found = self._lookup(storage)
        if not found or not found.get("present", True):
            return False
        roots_account().shares[storage.get_name()].setdefault("tags", {}).update(
            {k: str(v) for k, v in tags.items()})
        roots_account().retags.append(("storage", storage.get_name(), dict(tags)))
        return True


class CloudDoubleRootsMetadata(AbstractPluginMetadata):
    """What the roots register: the instance root with the ``tofu`` version
    checker, and the three storage roots."""

    def __init__(self) -> None:
        super().__init__("1", "3.13",
                         {ROOTS: [CloudDoubleRootModel, CloudDoubleRoot, TofuVersionChecker],
                          DISK: [DiskModel, DiskRoot], BUCKET: [BucketModel, BucketRoot],
                          SHARE: [ShareModel, ShareRoot]},
                         {CloudDoubleRootModel: CloudDoubleRoot, DiskModel: DiskRoot, BucketModel: BucketRoot,
                          ShareModel: ShareRoot},
                         _namespace=NAMESPACE)


def cloud_roots(monkeypatch: Any, acct: RootsAccount | None = None) -> tuple[str, type[AbstractPluginMetadata]]:
    """Give the test that owns ``monkeypatch`` a fresh storages' account
    (or ``acct``) and answer what to register for the roots: their word,
    under which the loader lists them in the group ``instance``, and their
    metadata. Hand it to the kit's cloud double, which registers them."""
    monkeypatch.setattr(sys.modules[__name__], "_ACCOUNT", acct or RootsAccount())
    return ROOTS, CloudDoubleRootsMetadata
