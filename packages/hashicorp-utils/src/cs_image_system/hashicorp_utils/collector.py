# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Run-scoped collectors for terraform and packer configuration.

Plugins declare what they need ("provider Y at version X configured with
A/B/C"); the collectors dedupe per workspace (= builder name / HCL root dir),
merge version constraints, abort on unresolvable conflicts (per-workspace AND
run-wide), and generate in-memory HCL line lists. Nothing here writes files —
builders wrap the generated lines in Asset/AssetSet objects.

Each collector is one instance per run, kept beside the run context and
reached through ``terraform_collector(ctx)`` / ``packer_collector(ctx)``
(the accessors at the end of this module): made on the first ask, the same
object for every later ask on that context, and gone when the context is.
Registrations therefore persist for the duration of a run and can be
consumed across plugins (e.g. aws-tofu-ebs-instance referencing aws-state's
backend registrations) without any process-wide state. ``reset()`` stays
for a test that reuses one instance.

This library imports only the contract: the context it is handed is typed
by the small ``CollectorContext`` protocol below, never by the core's class.
"""
from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any, Callable, Mapping, Protocol

import hcl2
from hcl2 import Builder

from cs_image_system.contract.constants import DEFAULT, OOPS_DEFAULTS
from cs_image_system.contract.hcl import emitted
from cs_image_system.contract.names import super_safe_name as ssn

# where a workspace's state lives, a backend's registration and the kind
# that renders it are the contract's (`contract.state`); a state plugin
# imports nothing from this library. The names stay importable from here.
from cs_image_system.contract.state import (  # noqa: F401
    BackendKindProtocol as BackendKind,
)
from cs_image_system.contract.state import (  # noqa: F401
    BackendRegistration,
    BackendWithoutKind,
    StateLocation,
)

from .blocks import BlockSpec, DataSpec, Raw, render_blocks
from .blocks import hcl_value as _hcl_value
from .hashicorp import FO, QString, packer_variable
from .versions import HclConfigConflictError, assert_satisfiable

log = logging.getLogger(__name__)

# a value the emission must not carry in plaintext is emitted as the SAME
# ENC[age:...] ciphertext the configuration carries, and terraform decrypts
# it at plan time through one `data "external"` per root whose program is the
# system's own decrypt command, with the identity from CSIS_CONFIG_IDENTITY in
# the runner's environment. The committed emission is readable by anyone and
# decryptable only by a recipient; plans and state hold the plaintext, which is
# why they are never committed.
SENSITIVE_LABEL = "sensitive"
SENSITIVE_PROGRAM = ("cs-image-system", "decrypt", "--json")
EXTERNAL_PROVIDER = "external"


# --------------------------------------------------------------------------
# Declaration dataclasses
# --------------------------------------------------------------------------

@dataclass(frozen=True)
class ProviderRequirement:
    """One workspace's requirement on a terraform provider."""
    name: str
    source: str | None = None
    version: str | None = None
    requested_by: str | None = None


@dataclass
class ConfiguredTerraformProvider:
    """A provider requirement together with its provider-block configuration."""
    name: str
    source: str
    version: str
    config: dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderConfig:
    """Arguments for a ``provider "<name>" {}`` block."""
    name: str
    config: dict[str, Any] = field(default_factory=dict)
    alias: str | None = None


@dataclass
class TerraformVariable:
    name: str
    type: str = "string"
    default: Any | None = None
    description: str | None = None
    sensitive: bool = False


def render_backend_value(v: Any) -> str:
    """One backend-file value in HCL: bools lower-case, numbers bare,
    lists and maps (the s3 backend's ``assume_role``/``endpoints`` are
    object attributes) recursively, strings quoted and escaped. A
    decrypted setting is written as the ciphertext it was read from
    (it used to be written in clear, and only the plaintext guard caught
    it); ``materialize`` restores it in the private copy."""
    if isinstance(v, bool):
        return str(v).lower()
    if isinstance(v, (int, float)):
        return str(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(render_backend_value(x) for x in v) + "]"
    if isinstance(v, dict):
        inner = ", ".join(f"{k} = {render_backend_value(x)}" for k, x in v.items())
        return "{ " + inner + " }"
    text = str(emitted(v)).replace("\\", "\\\\").replace('"', '\\"')
    return f'"{text}"'


@dataclass(frozen=True)
class RemoteStateReference:
    """Consumer workspace's reference to a producer workspace's state."""
    producer_workspace: str
    backend_name: str | None = None   # None => the producer's backend / default
    label: str | None = None          # datasource label; default = producer name

    def datasource_label(self) -> str:
        return ssn(self.label or self.producer_workspace)


@dataclass(frozen=True)
class PackerPluginRequirement:
    name: str
    source: str | None = None
    version: str | None = None
    requested_by: str | None = None


@dataclass
class PackerVariableDecl:
    name: str
    type: str = "string"
    default: Any | None = None
    description: str | None = None
    env_var: str | None = None
    sensitive: bool = False


# Quoting policy is blocks.hcl_value (imported above as _hcl_value): one rule
# for resource specs and collector generators alike -- Raw passthrough,
# raw var./data./local./module./each./count. prefixes, list/dict recursion.

# --------------------------------------------------------------------------
# Terraform collector
# --------------------------------------------------------------------------

def _tool_word(reg: BackendRegistration) -> str:
    """The word OpenTofu reads for a backend, a root's ``backend "<word>"``
    label and a consumer's remote-state ``backend``: the backend kind's own
    ``type`` (``s3``, ``local``), never the registration's ``type``, which is
    the configuration's registered word and is qualified where two plugins
    register one bare word (specification 009, research R9). A registration
    whose kind declares no type keeps its own."""
    kind_type = getattr(reg.kind, "type", None)
    return str(kind_type) if kind_type else reg.type


class TerraformCollector:
    """Run-scoped collector of terraform requirements, keyed by workspace.

    ``backends_enabled`` is the run's ``config: use_state_backends`` flag,
    handed in by whoever makes the instance (the accessor reads it from the
    context); it gates every backend block, backend file, remote-state data
    source and location record, never the collision check."""

    def __init__(self, *, backends_enabled: bool = False) -> None:
        self._backends_enabled = bool(backends_enabled)
        self._init_state()

    def _init_state(self) -> None:
        self._providers: dict[str, list[ProviderRequirement]] = {}
        self._provider_configs: dict[str, list[ProviderConfig]] = {}
        self._variables: dict[str, dict[str, TerraformVariable]] = {}
        self._backends: dict[str, BackendRegistration] = {}
        self._workspace_backend: dict[str, str] = {}
        self._remote_refs: dict[str, list[RemoteStateReference]] = {}
        self._sensitive: dict[str, dict[str, str]] = {}   # workspace -> {key: ENC[age:...]}

    def reset(self) -> None:
        """Clear all registrations (fresh run / test isolation)."""
        self._init_state()

    # --- registration -----------------------------------------------------
    def require_provider(self, workspace: str, name: str,
                         source: str | None = None,
                         version: str | None = None,
                         requested_by: str | None = None) -> None:
        req = ProviderRequirement(name=name, source=source, version=version,
                                  requested_by=requested_by or workspace)
        reqs = self._providers.setdefault(workspace, [])
        if req not in reqs:
            reqs.append(req)

    def configure_provider(self, workspace: str, name: str,
                           config: dict[str, Any],
                           alias: str | None = None) -> None:
        """Record a provider block for the workspace.

        The alias defaults to the (sanitized) workspace name so that provider
        blocks from different builders never collide when aggregated into a
        single configuration. Module calls must therefore bind explicitly via
        ``providers = { <name> = <name>.<alias> }`` (see provider_bindings) --
        aggregation-readiness assumes all resources live in modules.
        """
        if alias is None:
            alias = ssn(workspace)
        cfgs = self._provider_configs.setdefault(workspace, [])
        for existing in cfgs:
            if existing.name == name and existing.alias == alias:
                if existing.config != config:
                    raise HclConfigConflictError(
                        f"Provider '{name}' (alias={alias}) configured twice with "
                        f"different arguments in workspace '{workspace}'"
                    )
                return
        cfgs.append(ProviderConfig(name=name, config=dict(config), alias=alias))

    def provider_bindings(self, workspace: str) -> dict[str, str]:
        """Module ``providers`` meta-argument bindings for the workspace:
        {provider name: "<name>.<alias>"} for each configured provider."""
        return {
            pc.name: f"{pc.name}.{pc.alias}"
            for pc in self._provider_configs.get(workspace, [])
            if pc.alias
        }

    def sensitive_ref(self, workspace: str, key: str, value: Any) -> Any:
        """The emission-side form of a value: a decrypted value (one
        carrying the ``marker`` it was read from) is registered under ``key``
        and referenced as ``local.sensitive["<key>"]``; any other value is
        returned as it is. Registering also requires the external provider the
        decrypting data source needs, so call it before the terraform block."""
        marker = getattr(value, "marker", "")
        if not marker:
            return value
        values = self._sensitive.setdefault(workspace, {})
        existing = values.get(key)
        if existing is not None and existing != marker:
            raise HclConfigConflictError(
                f"Sensitive value '{key}' registered twice with different ciphertexts "
                f"in workspace '{workspace}'")
        values[key] = marker
        self.require_provider(workspace, EXTERNAL_PROVIDER, source="hashicorp/external")
        return Raw(f'local.{SENSITIVE_LABEL}["{key}"]')

    def sensitive_values(self, workspace: str) -> dict[str, str]:
        """{key: ciphertext} registered for the workspace (insertion order)."""
        return dict(self._sensitive.get(workspace, {}))

    def declare_variable(self, workspace: str, variable: TerraformVariable) -> None:
        vars_ = self._variables.setdefault(workspace, {})
        existing = vars_.get(variable.name)
        if existing is not None:
            if existing != variable:
                raise HclConfigConflictError(
                    f"Variable '{variable.name}' redefined with different attributes "
                    f"in workspace '{workspace}'"
                )
            return
        vars_[variable.name] = variable

    def register_backend(self, registration: BackendRegistration) -> None:
        existing = self._backends.get(registration.name)
        if existing is not None:
            if existing != registration:
                raise HclConfigConflictError(
                    f"State backend '{registration.name}' registered twice with "
                    "different configurations"
                )
            return
        self._backends[registration.name] = registration

    def set_backend(self, workspace: str, backend_name: str = DEFAULT) -> None:
        """Bind a workspace to a backend. A workspace keeps its state in exactly
        one location: a second binding to a DIFFERENT backend is
        refused, naming the workspace and both backends; rebinding to the same
        one is a no-op (a builder may bind per phase)."""
        current = self._workspace_backend.get(workspace)
        if current is not None and current != backend_name:
            raise HclConfigConflictError(
                f"Workspace '{workspace}' is bound to state backend '{current}' and cannot be "
                f"rebound to '{backend_name}': a workspace keeps its state in exactly one location"
            )
        self._workspace_backend[workspace] = backend_name

    @staticmethod
    def effective_backend_name(*candidates: str | None) -> str:
        """The chain a workspace's backend resolves through: the first
        candidate outside the loader's absent sentinels (``default``, ``self``,
        empty, unset) -- the builder's own ``state_configuration``, then its
        runtime's -- else ``default``, the single backend marked ``is_default``."""
        for candidate in candidates:
            if candidate not in OOPS_DEFAULTS:
                return str(candidate)
        return DEFAULT

    def bind_workspace(self, workspace: str, *candidates: str | None) -> str:
        """``set_backend`` through the chain; returns the name bound."""
        name = self.effective_backend_name(*candidates)
        self.set_backend(workspace, name)
        return name

    def reference_remote_state(self, consumer_workspace: str,
                               producer_workspace: str,
                               backend_name: str | None = None,
                               label: str | None = None) -> None:
        ref = RemoteStateReference(producer_workspace=producer_workspace,
                                   backend_name=backend_name, label=label)
        refs = self._remote_refs.setdefault(consumer_workspace, [])
        if ref not in refs:
            refs.append(ref)

    # --- lookup / validation ----------------------------------------------
    def backends_enabled(self) -> bool:
        """Backend/remote-state emission is gated by the run's
        ``use_state_backends`` flag, fixed when the instance was made."""
        return self._backends_enabled

    def pull_declared_backends(self, models: Mapping[str, Any]) -> None:
        """The declared backends come from the state backend models, each
        answering ``to_backend_registration`` (the contract's
        ``StateBackendModelProtocol``); the accessor hands them here from
        the context's state backends when it makes the run's instance, so
        no state plugin and no part of the core imports this library for
        it. A registration already made under a model's name is kept; a
        model that answers nothing is skipped."""
        for name, model in sorted(models.items()):
            if name in self._backends:
                continue
            answer = getattr(model, "to_backend_registration", None)
            registration = answer() if callable(answer) else None
            if isinstance(registration, BackendRegistration):
                self.register_backend(registration)

    def resolve_backend(self, name_or_default: str | None) -> BackendRegistration | None:
        if name_or_default in (None, DEFAULT, ""):
            defaults = [b for b in self._backends.values() if b.is_default]
            if len(defaults) > 1:
                raise HclConfigConflictError(
                    f"Multiple default state backends registered: "
                    f"{sorted(b.name for b in defaults)}"
                )
            return defaults[0] if defaults else None
        found = self._backends.get(name_or_default)
        if found is None:
            # an alias binds too (it used to be registered and never read)
            found = next((b for b in self._backends.values() if name_or_default in b.aliases), None)
        return found

    def _workspace_backend_registration(self, workspace: str) -> BackendRegistration | None:
        if workspace not in self._workspace_backend:
            return None
        return self.resolve_backend(self._workspace_backend[workspace])

    def workspace_backend(self, workspace: str) -> BackendRegistration | None:
        """The backend a workspace is bound to (None when unbound or when
        backends are disabled) -- the state-isolation evidence consumers use."""
        if not self.backends_enabled():
            return None
        return self._workspace_backend_registration(workspace)

    def bound_workspaces(self) -> list[str]:
        return sorted(self._workspace_backend)

    def state_locations(self) -> dict[str, StateLocation]:
        """Every bound workspace's resolved location (unbound and unresolvable
        ones absent), whether or not backends are enabled: the collision rule
        is about the declaration, not the emission."""
        out: dict[str, StateLocation] = {}
        for workspace in self.bound_workspaces():
            reg = self._workspace_backend_registration(workspace)
            if reg is not None:
                out[workspace] = reg.state_location(workspace)
        return out

    @staticmethod
    def state_collisions(locations: dict[str, StateLocation]) -> list[str]:
        """One message per location that two or more workspaces would share:
        the same bucket and normalised prefix under two backend
        names, two workspace names that collapse under super_safe_name, or a
        doubled slash against a single one."""
        return [message for _names, message in TerraformCollector._shared_locations(locations)]

    @staticmethod
    def _shared_locations(locations: dict[str, StateLocation]) -> list[tuple[list[str], str]]:
        """Each location two or more workspaces would share: the workspaces,
        sorted, and the message that names them and the location."""
        by_location: dict[StateLocation, list[str]] = {}
        for workspace, location in locations.items():
            by_location.setdefault(location, []).append(workspace)
        return [(sorted(names), f"workspaces {', '.join(sorted(names))} would share the state object {location}")
                for location, names in sorted(by_location.items(), key=lambda kv: str(kv[0]))
                if len(names) > 1]

    def validate_state_locations(self) -> None:
        """Refuse the run when two bound workspaces resolve to one state object."""
        collisions = self.state_collisions(self.state_locations())
        if collisions:
            raise HclConfigConflictError("state location collision: " + "; ".join(collisions))

    def _assert_own_state_location(self, workspace: str) -> None:
        """Refuse a workspace whose state object another workspace would
        share. A collision between two OTHER workspaces is theirs: it stops
        their emission, and the run-wide check, not this workspace's."""
        collisions = [message for names, message in self._shared_locations(self.state_locations())
                      if workspace in names]
        if collisions:
            raise HclConfigConflictError("state location collision: " + "; ".join(collisions))

    def merged_providers(self, workspace: str) -> list[ConfiguredTerraformProvider]:
        """Per-workspace merge: one entry per provider name with intersected
        version constraint; abort on conflict or source disagreement."""
        merged: list[ConfiguredTerraformProvider] = []
        by_name: dict[str, list[ProviderRequirement]] = {}
        for req in self._providers.get(workspace, []):
            by_name.setdefault(req.name, []).append(req)
        for name, reqs in by_name.items():
            source = self._agree_source(name, reqs)
            version = assert_satisfiable(
                name, [(r.version, r.requested_by) for r in reqs])
            merged.append(ConfiguredTerraformProvider(
                name=name, source=source or "", version=version))
        return merged

    @staticmethod
    def _agree_source(name: str, reqs: list[ProviderRequirement]) -> str | None:
        sources = {r.source.lower(): r.source for r in reqs if r.source}
        if len(sources) > 1:
            raise HclConfigConflictError(
                f"Provider '{name}' requested with different sources: "
                f"{sorted(sources.values())} "
                f"(requested by {sorted({r.requested_by or '?' for r in reqs})})"
            )
        return next(iter(sources.values()), None)

    def validate_all(self) -> None:
        """Run-wide check: combined constraints for each provider name across
        ALL workspaces must be satisfiable (catches config drift early), and
        no two workspaces may resolve to one state object."""
        self._assert_agreement(None)
        self.validate_state_locations()

    def validate_for(self, workspace: str) -> None:
        """The check as one workspace owes it: only the providers IT
        declares are compared, against every other workspace that declares
        the same ones. A disagreement between two other workspaces over a
        provider this one does not use is theirs, and does not stop this
        one's emission: one provider's roots never fail for another
        provider's declarations."""
        self._assert_agreement({req.name for req in self._providers.get(workspace, [])})
        # the same for state locations: refused when ITS state object would be shared, not for two others'
        self._assert_own_state_location(workspace)

    def _assert_agreement(self, mine: set[str] | None) -> None:
        by_name: dict[str, list[ProviderRequirement]] = {}
        for reqs in self._providers.values():
            for req in reqs:
                if mine is None or req.name in mine:
                    by_name.setdefault(req.name, []).append(req)
        for name, reqs in by_name.items():
            self._agree_source(name, reqs)
            assert_satisfiable(name, [(r.version, r.requested_by) for r in reqs])

    # --- generation (in-memory only) ----------------------------------------
    def generate_terraform_block(self, workspace: str) -> list[str]:
        """``terraform { required_providers {...} [backend "..." {...}] }``"""
        self.validate_for(workspace)
        doc = Builder()
        tf = doc.block("terraform")
        provs = self.merged_providers(workspace)
        if provs:
            pblock = tf.block("required_providers")
            for p in provs:
                args: dict[str, Any] = {}
                if p.source:
                    args["source"] = QString(p.source, quoted=True)
                if p.version:
                    args["version"] = QString(p.version, quoted=True)
                pblock.block(p.name, labels=["="], **args)
        reg = self._workspace_backend_registration(workspace)
        if reg is not None and self.backends_enabled():
            # Partial configuration: the block is empty here; the settings live
            # in the workspace's .tfbackend.hcl file (generate_backend_config)
            # and are supplied via ``init -backend-config=<file>``. The label is
            # OpenTofu's word for the backend, its kind's type (_tool_word).
            tf.block("backend", labels=[f'"{_tool_word(reg)}"'])
        return hcl2.dumps(doc.build(), formatter_options=FO).splitlines()

    def generate_backend_config(self, workspace: str) -> list[str]:
        """Contents of the workspace's ``.tfbackend.hcl`` partial-config file:
        top-level ``key = value`` backend settings for
        ``init -backend-config=<file>``. Empty unless the workspace has a
        backend bound and backends are enabled."""
        reg = self._workspace_backend_registration(workspace)
        if reg is None or not self.backends_enabled():
            return []
        return self.render_backend_config(
            reg.backend_settings(workspace),
            f"# Backend '{reg.name}' ({reg.type}) partial configuration for workspace {workspace}")

    @staticmethod
    def render_backend_config(settings: dict[str, Any], comment: str) -> list[str]:
        lines = [comment]
        for k, v in settings.items():
            lines.append(f"{k} = {render_backend_value(v)}")
        return lines

    def backend_record(self, workspace: str) -> dict[str, Any] | None:
        """The record meta-state keeps of where a workspace's state lives:
        the backend's name and type over its file settings, enough
        to write that file again for a migration's previous location."""
        reg = self._workspace_backend_registration(workspace)
        if reg is None:
            return None
        return {"backend": reg.name, "type": reg.type, "location": str(reg.state_location(workspace)),
                **reg.backend_settings(workspace)}

    def generate_provider_blocks(self, workspace: str) -> list[str]:
        self.validate_for(workspace)
        lines: list[str] = []
        for pc in self._provider_configs.get(workspace, []):
            doc = Builder()
            args = {k: _hcl_value(v) for k, v in pc.config.items()}
            if pc.alias:
                args["alias"] = QString(pc.alias, quoted=True)
            doc.block("provider", labels=[f'"{ssn(pc.name)}"'], **args)
            lines.extend(hcl2.dumps(doc.build(), formatter_options=FO).splitlines())
        return lines

    def generate_variable_blocks(self, workspace: str) -> list[str]:
        self.validate_for(workspace)
        variables = self._variables.get(workspace, {})
        if not variables:
            return []
        doc = Builder()
        for v in variables.values():
            args: dict[str, Any] = {"type": v.type}
            if v.default is not None:
                args["default"] = (str(v.default).lower() if isinstance(v.default, bool)
                                   else _hcl_value(v.default))
            if v.description:
                args["description"] = QString(v.description, quoted=True)
            if v.sensitive:
                args["sensitive"] = True
            doc.block("variable", labels=[f'"{v.name}"'], **args)
        return hcl2.dumps(doc.build(), formatter_options=FO).splitlines()

    def generate_sensitive_blocks(self, workspace: str) -> list[str]:
        """``data "external" "sensitive" {...}`` and ``locals { sensitive = ... }``
        for the workspace's registered ciphertexts; empty when none.
        Bound to the workspace's configured external provider when it has one
        (the group root aliases it for the gid shim), the default otherwise."""
        values = self._sensitive.get(workspace)
        if not values:
            return []
        args: dict[str, Any] = {}
        binding = self.provider_bindings(workspace).get(EXTERNAL_PROVIDER)
        if binding:
            args["provider"] = Raw(binding)
        args["program"] = list(SENSITIVE_PROGRAM)
        args["query"] = {k: values[k] for k in sorted(values)}
        spec = DataSpec(
            EXTERNAL_PROVIDER, SENSITIVE_LABEL, args,
            comment=("Sensitive values (stage 34): the same ENC[age:...] ciphertext the "
                     "configuration carries, decrypted at plan time by the identity in "
                     "CSIS_CONFIG_IDENTITY; never committed in clear"))
        loc = BlockSpec(type="locals", label="", kind="locals", labels=[],
                        args={SENSITIVE_LABEL: Raw(f"sensitive(data.{EXTERNAL_PROVIDER}.{SENSITIVE_LABEL}.result)")})
        return render_blocks([spec, loc], separator="")

    def generate_remote_state_datasources(self, workspace: str) -> list[str]:
        """``data "terraform_remote_state" "<label>" { backend, config {...} }``
        per registered reference; empty unless backends are enabled."""
        self.validate_for(workspace)
        if not self.backends_enabled():
            return []
        lines: list[str] = []
        for ref in self._remote_refs.get(workspace, []):
            reg = (self.resolve_backend(ref.backend_name)
                   if ref.backend_name
                   else self._workspace_backend_registration(ref.producer_workspace)
                   or self.resolve_backend(None))
            if reg is None:
                raise HclConfigConflictError(
                    f"Workspace '{workspace}' references remote state of "
                    f"'{ref.producer_workspace}' but no backend is registered for it"
                )
            doc = Builder()
            ds = doc.block("data",
                           labels=['"terraform_remote_state"',
                                   f'"{ref.datasource_label()}"'],
                           backend=QString(_tool_word(reg), quoted=True))
            # whatever the producer's TYPE says a data source needs
            cargs: dict[str, Any] = {
                k: (QString(v, quoted=True) if isinstance(v, str) else v)
                for k, v in reg.remote_state_settings(ref.producer_workspace).items()
            }
            ds.block("config", labels=["="], **cargs)
            lines.extend(hcl2.dumps(doc.build(), formatter_options=FO).splitlines())
        return lines


# --------------------------------------------------------------------------
# Packer collector
# --------------------------------------------------------------------------

class PackerCollector:
    """Run-scoped collector of packer plugin requirements, keyed by workspace."""

    def __init__(self) -> None:
        self._init_state()

    def _init_state(self) -> None:
        self._plugins: dict[str, list[PackerPluginRequirement]] = {}
        self._variables: dict[str, dict[str, PackerVariableDecl]] = {}

    def reset(self) -> None:
        self._init_state()

    def require_plugin(self, workspace: str, name: str,
                       source: str | None = None,
                       version: str | None = None,
                       requested_by: str | None = None) -> None:
        req = PackerPluginRequirement(name=name, source=source, version=version,
                                      requested_by=requested_by or workspace)
        reqs = self._plugins.setdefault(workspace, [])
        if req not in reqs:
            reqs.append(req)

    def declare_variable(self, workspace: str, variable: PackerVariableDecl) -> None:
        vars_ = self._variables.setdefault(workspace, {})
        existing = vars_.get(variable.name)
        if existing is not None:
            if existing != variable:
                raise HclConfigConflictError(
                    f"Packer variable '{variable.name}' redefined with different "
                    f"attributes in workspace '{workspace}'"
                )
            return
        vars_[variable.name] = variable

    def merged_plugins(self, workspace: str) -> list[PackerPluginRequirement]:
        merged: list[PackerPluginRequirement] = []
        by_name: dict[str, list[PackerPluginRequirement]] = {}
        for req in self._plugins.get(workspace, []):
            by_name.setdefault(req.name, []).append(req)
        for name, reqs in by_name.items():
            sources = {r.source.lower(): r.source for r in reqs if r.source}
            if len(sources) > 1:
                raise HclConfigConflictError(
                    f"Packer plugin '{name}' requested with different sources: "
                    f"{sorted(sources.values())}"
                )
            version = assert_satisfiable(
                name, [(r.version, r.requested_by) for r in reqs])
            merged.append(PackerPluginRequirement(
                name=name, source=next(iter(sources.values()), None),
                version=version, requested_by=workspace))
        return merged

    def validate_all(self) -> None:
        self._assert_agreement(None)

    def validate_for(self, workspace: str) -> None:
        """As the terraform collector's: only the plugins this workspace
        requires are compared across workspaces."""
        self._assert_agreement({req.name for req in self._plugins.get(workspace, [])})

    def _assert_agreement(self, mine: set[str] | None) -> None:
        by_name: dict[str, list[PackerPluginRequirement]] = {}
        for reqs in self._plugins.values():
            for req in reqs:
                if mine is None or req.name in mine:
                    by_name.setdefault(req.name, []).append(req)
        for name, reqs in by_name.items():
            assert_satisfiable(name, [(r.version, r.requested_by) for r in reqs])

    def generate_packer_block(self, workspace: str) -> list[str]:
        """``packer { required_plugins { <name> { version, source } } }``"""
        self.validate_for(workspace)
        doc = Builder()
        packer = doc.block("packer")
        plugins = self.merged_plugins(workspace)
        if plugins:
            rp = packer.block("required_plugins")
            for p in plugins:
                args: dict[str, Any] = {}
                if p.version:
                    args["version"] = QString(p.version, quoted=True)
                if p.source:
                    args["source"] = QString(p.source, quoted=True)
                rp.block(p.name, labels=["="], **args)
        return hcl2.dumps(doc.build(), formatter_options=FO).splitlines()

    def generate_variable_blocks(self, workspace: str) -> list[str]:
        self.validate_for(workspace)
        variables = self._variables.get(workspace, {})
        if not variables:
            return []
        doc = Builder()
        for v in variables.values():
            packer_variable(doc, v.name, v.type, default=v.default,
                            description=v.description, env_var=v.env_var,
                            sensitive=v.sensitive)
        return hcl2.dumps(doc.build(), formatter_options=FO).splitlines()


# ------------------------------------------------- the per-run instances

class CollectorContext(Protocol):
    """What the accessors need of a run context: the global ``config:``
    map, the declared state backends (name -> a builder whose ``model``
    answers ``to_backend_registration``), and ``plugin_state``, the one
    slot per key a library keeps beside the context for the run. The
    contract's ``RunContextProtocol`` satisfies it (so the core's context
    does); so does a bare holder in a test."""

    @property
    def config(self) -> Mapping[str, Any]: ...

    @property
    def state_backends(self) -> Mapping[str, Any]: ...

    def plugin_state(self, key: str, factory: Callable[[], Any]) -> Any: ...


TERRAFORM_COLLECTOR_KEY = "hashicorp-utils/terraform-collector"
PACKER_COLLECTOR_KEY = "hashicorp-utils/packer-collector"


def terraform_collector(ctx: CollectorContext) -> TerraformCollector:
    """The run's terraform collector, kept beside the context
    (``ctx.plugin_state``): one per context, made on the first ask with the
    backend flag read from the tree's ``config: use_state_backends`` and
    the tree's declared state backends pulled in (every state backend
    model's ``to_backend_registration``). Every builder, hook and command
    that reads or writes the collector reaches it here, never by
    constructing one; a new context starts with no collector at all."""
    def make() -> TerraformCollector:
        col = TerraformCollector(backends_enabled=bool(ctx.config.get("use_state_backends", False)))
        col.pull_declared_backends({name: sb.model for name, sb in ctx.state_backends.items()})
        return col
    return ctx.plugin_state(TERRAFORM_COLLECTOR_KEY, make)


def packer_collector(ctx: CollectorContext) -> PackerCollector:
    """The run's packer collector, kept beside the context as the
    terraform one is: one per context, made on the first ask."""
    return ctx.plugin_state(PACKER_COLLECTOR_KEY, PackerCollector)
