# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The cloud double: a cloud-shaped runtime that exists only inside a test
run.

The container double (:mod:`~cs_image_system.system.testing.double`) has no
instance and no storage. This one has what only a cloud shows, so the
core's rules about them are proven with no provider installed (research
R6 of specification 007): the runtime :data:`CLOUD`, on the kit's
``CloudBuilderBase``, with network facts discovered online and adopted
offline, a session mechanism whose agent is baked and whose tunnel is an
SSH proxy, and instances read, relabelled and powered in place.

Its instance root and its two storage roots (a zonal, single-attach,
archivable disk and a regional, non-POSIX bucket with a data lifecycle)
are not here: they subclass the neutral roots of the Terraform library
``cs-image-system-tofu-roots``, which the core never imports, so they ship
with that library as test support (``cs_image_system.tofu_roots.testing``)
beside the bases whose archive, restore, wipe and destroy-whitelist
ordering they prove. This module takes them as an argument instead:
:func:`stub` registers the roots a ``roots`` function answers.

What the provider would answer about networks, machines, images and
sessions is an in-memory :class:`Account`, a fresh one per test, read
through :func:`account`; what it would answer about the storages is the
roots' own account, kept beside them.

Like the container double it is never an installed entry point. :func:`stub`
adds it to the plugins the loader replays for the length of one test; a
fixture that declares the roots hands the kit's run :func:`with_roots` of
the roots' function, beside the container double's stub (a test module may
import both, the kit and the Terraform library)::

    from cs_image_system.tofu_roots import testing as roots_testing

    kit.Run(tmp_path, monkeypatch, fixture=FIXTURE,
            stubs=(double.stub, cloud_double.with_roots(roots_testing.cloud_roots)))
"""
from __future__ import annotations

import os
import sys
from collections.abc import Callable, Mapping
from dataclasses import dataclass as plain_dataclass
from dataclasses import field
from datetime import datetime
from typing import Any

from pydantic.dataclasses import dataclass  # validation at construction

from cs_image_system.base import power_state as ps
from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
from cs_image_system.base.basic.builder_base_cloud import CloudBuilderBase
from cs_image_system.base.models.cloud_builder import CloudBuilderModel, CloudNetworkingConfig
from cs_image_system.base.models.credentials import CredentialsBase
from cs_image_system.base.models.provider_specific_image import ProviderSpecificImage
from cs_image_system.contract.constants import DEFAULT, OOPS_DEFAULTS, VCT
from cs_image_system.contract.core import PluginArtifactProtocol
from cs_image_system.contract.fields import fk_field
from cs_image_system.contract.image import ImageQuery
from cs_image_system.contract.model_config import CSIS_MODEL_CONFIG
from cs_image_system.contract.session import SessionStatus
from cs_image_system.engine import loader

#: the ``type:`` word of the runtime, and the key of its image-source block
CLOUD = "test-cloud"
#: the namespace its registrations carry (the container double's)
NAMESPACE = "testing"
#: what its image query answers, whatever is asked
BASE_IMAGE = "test-cloud-base"
#: the one session mechanism it knows
SESSION = "double-session"
#: the command line its scripts call: a word no machine has
CLI = "double-cloud"
#: the environment variable a static key is read from, unless the
#: credentials name another (``key_env``); and the prefix of every such name
KEY_ENV = "DOUBLE_CLOUD_KEY"
KEY_ENV_PREFIX = "DOUBLE_CLOUD_"
#: the command that renews a profile's session
RENEW = CLI + " login --profile {profile}"

#: what the roots of the double are: called with the test's ``monkeypatch``,
#: with which they ready their own state, they answer their word and their
#: metadata, which :func:`stub` registers in the group ``instance``
RootsStub = Callable[[Any], tuple[str, type[AbstractPluginMetadata]]]


# ------------------------------------------------------------------ the account

@plain_dataclass
class Machine:
    """One machine the account holds under an instance's name."""
    id: str
    image: str
    state: str = "running"
    tags: dict[str, str] = field(default_factory=dict)


@plain_dataclass
class Session:
    """A profile's session as the provider's login cache holds it: the
    fixed expiry of its token (None: none readable), and whether it renews
    itself (its expiry is then the current token's, advisory)."""
    expires_at: datetime | None = None
    renews: bool = False


@plain_dataclass
class Account:
    """What the double's provider holds of the runtime: its networks,
    machines, images and the sessions of its login cache by profile (the
    storages are the roots' own account). ``retags`` and ``session``
    journal what was done to it."""
    networks: dict[str, list[str]] = field(default_factory=lambda: {"net-default": ["subnet-a", "subnet-b"]})
    default_network: str = "net-default"
    security_groups: set[str] = field(default_factory=lambda: {"sg-relay"})
    machines: dict[str, list[Machine]] = field(default_factory=dict)
    images: list[dict[str, Any]] = field(default_factory=list)
    sessions: dict[str, Session] = field(default_factory=dict)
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
class CloudDoubleCredentials(CredentialsBase):
    """What a tree may declare under the runtime's ``credentials:``: the
    login profile its session is read from, and the NAME of the
    environment variable a static key is read from (never a value)."""
    profile: str | None = None
    key_env: str | None = None


@dataclass(kw_only=True, config=CSIS_MODEL_CONFIG)
class CloudDoubleModel(CloudBuilderModel[CloudDoubleCredentials]):
    """The runtime's declaration: a region, a zone, optional credentials,
    optional networking and an optional session mechanism with the profile
    its machines get."""
    type = CLOUD
    credentials: CloudDoubleCredentials = field(default_factory=CloudDoubleCredentials)
    networking: CloudDoubleNetworking | None = None  # type: ignore[assignment]  # a tree may declare none
    zone: str | None = None
    session_mechanism: str | None = None
    session_instance_profile: str | None = None
    ssh_username: str | None = None                  # the runtime's bake user, a cloud runtime's last word before the family's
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

    # the session, asked of the class over the runtime's settings
    @classmethod
    def session_status(cls, settings: Mapping[str, Any], executables: Mapping[str, Any]) -> SessionStatus | None:
        """A declared ``credentials.profile`` is read from the account's
        login cache (:attr:`Account.sessions`): absent, or present with its
        expiry, renewing or not. With no profile, a static key in the
        environment (``credentials.key_env``, default :data:`KEY_ENV`) is
        present and has no expiry anyone can read: preflight cannot judge it.
        With neither, the runtime needs no session (None). No value is ever
        part of what is answered."""
        raw = settings.get("credentials") or {}
        creds: Mapping[str, Any] = raw if isinstance(raw, Mapping) else \
            {key: getattr(raw, key, None) for key in ("profile", "key_env")}
        profile, key_env = creds.get("profile"), str(creds.get("key_env") or KEY_ENV)
        if profile:
            renew, source = RENEW.format(profile=profile), f"profile {profile}"
            found = account().sessions.get(str(profile))
            if found is None:
                return SessionStatus(source, None, f"no session for profile {profile} in the login cache",
                                     present=False, renew=renew)
            note = "renews itself" if found.renews else "the login cache's token"
            return SessionStatus(source, found.expires_at, note, present=True, renews=found.renews, renew=renew)
        if os.environ.get(key_env):
            return SessionStatus(key_env, None, f"a static key read from {key_env}; when it lapses cannot be read",
                                 present=True)
        return None

    @classmethod
    def credential_environment_prefixes(cls) -> tuple[str, ...]:
        return (KEY_ENV_PREFIX,)

    @classmethod
    def image_source_entries(cls) -> list[Mapping[str, Any]]:
        """The runtime's own part of the image-source catalog: its blocks
        alone (the core fixture's tree says the same of alma-linux)."""
        return [{"family": "alma-linux", "is": "rhel",
                 "sources": {CLOUD: {"publisher": ["nobody"], "name": BASE_IMAGE}}},
                {"family": "debian",
                 "sources": {CLOUD: {"publisher": ["nobody"], "name": f"{BASE_IMAGE}-debian-{{version}}"}}}]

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


# ------------------------------------------------------------------ registering

def stub(monkeypatch: Any, acct: Account | None = None, *, roots: RootsStub | None = None) -> None:
    """Add the cloud double to the plugins every registry is loaded with,
    with a fresh account (or ``acct``), for the length of the test that owns
    ``monkeypatch``; and, given ``roots``, the roots it answers, in the
    group ``instance`` after the runtime."""
    monkeypatch.setattr(sys.modules[__name__], "_ACCOUNT", acct or Account())
    added = [loader.DiscoveredPlugin("runtime", CLOUD, None, CloudDoubleMetadata)]
    if roots is not None:
        word, metadata = roots(monkeypatch)
        added.append(loader.DiscoveredPlugin("instance", word, None, metadata))
    discovered = loader._discovered_plugins

    def with_the_cloud() -> tuple[loader.DiscoveredPlugin, ...]:
        return (*discovered(), *added)

    monkeypatch.setattr(loader, "_discovered_plugins", with_the_cloud)


def with_roots(roots: RootsStub) -> Callable[[Any], None]:
    """A stub function for the kit's run: :func:`stub` with ``roots``."""
    def stub_with_roots(monkeypatch: Any) -> None:
        stub(monkeypatch, roots=roots)
    return stub_with_roots
