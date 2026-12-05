# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The plugin contract is a package of protocols.

The contract (``cs_image_system.contract``) imports nothing from the core
and its kind modules import only what they declare; the core's base classes
and every built-in plugin's models and builders conform to the protocols,
member by member and signature by signature; the mapper dispatches on the
contract's surface rather than a table of the core's classes; a plugin's
``version`` is its own; and the terraform collector pulls the declared
state backends from the registry.
"""
from __future__ import annotations

import ast
from importlib.metadata import version as dist_version
from pathlib import Path

import pytest
from harness import FIXTURE_CONFIG, REPO, load_context

from cs_image_system.contract import (
    context,
    core,
    group,
    image,
    instance,
    modification,
    operating_system,
    runtime,
    state,
    storage,
    user,
)
from cs_image_system.contract.constants import VCT
from cs_image_system.contract.metadata import PluginMetadata
from cs_image_system.contract.testing import assert_conforms, conformance_problems

CONTRACT = REPO / "packages/contract/src/cs_image_system/contract"
LEAVES = {"constants", "model_config", "fields", "field_kinds", "lifecycle", "lifecycles", "assets", "executables",
          "names", "hcl", "session", "commands",
          # the vocabulary: constants and types a plugin reads, importing nothing from the package
          "lineage_vocabulary", "launch_vocabulary", "storage_vocabulary", "identity_vocabulary", "power_state",
          "secrets", "bootstrap", "errors",
          # the enrollment-kind registry a plugin fills when it loads
          "enrollment",
          # the modules declaration: one constant, importing nothing
          "modules"}
# what each non-leaf module may import from the package, beside the leaves
ALLOWED = {
    "core": set(),
    "metadata": {"core"},
    "testing": {"core", "runtime", "operating_system", "storage", "image", "instance", "modification", "group",
                "user", "state"},          # protocol_for: the protocol each classification is held to
    "state": {"core"},
    "context": {"core", "runtime", "operating_system", "storage", "image", "instance", "modification", "group",
                "user", "state"},          # the run context's protocol types the builder collections
    "hooks": {"context"},                  # a hook is handed the run context
    "image_sources": {"image"},            # the container reference is a rule over an ImageQuery
    "runtime": {"core", "image"},          # the provider-specific image's enums
    "operating_system": {"core"},
    "storage": {"core"},
    "image": {"core"},
    "instance": {"core"},
    "modification": {"core"},
    "group": {"core"},
    "user": {"core"},
}


def _imports(path: Path) -> list[tuple[str, int]]:
    """(module, level) for every import in the file."""
    out: list[tuple[str, int]] = []
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        if isinstance(node, ast.Import):
            out += [(a.name, 0) for a in node.names]
        elif isinstance(node, ast.ImportFrom):
            if node.module:
                out.append((node.module, node.level))
            else:                                   # `from . import x`: the names are the modules
                out += [(a.name, node.level) for a in node.names]
    return out


def test_the_contract_imports_nothing_from_the_core():
    """The direction: the kit and the engine depend on the contract, never
    the reverse. Every source under the package, every import, at any
    depth."""
    for source in sorted(CONTRACT.rglob("*.py")):
        for module, level in _imports(source):
            assert not (level == 0 and module.startswith(("cs_image_system.base", "cs_image_system.engine",
                                                            "cs_image_system.system",
                                                            "cs_image_system.hashicorp_utils"))), \
                f"{source.relative_to(REPO)} imports {module}"


def test_the_kit_imports_nothing_from_the_engine():
    """contract <- kit <- engine: no source of the kit (``base``) imports
    the engine, at any depth, lazily, under ``TYPE_CHECKING`` or not; the
    engine is the kit's consumer, never its dependency."""
    for source in sorted(_src("base").rglob("*.py")):
        for module, level in _imports(source):
            assert not (level == 0 and module.startswith("cs_image_system.engine")), \
                f"{source.relative_to(REPO)} imports {module}"


def _names_the_engine(path: Path) -> list[str]:
    """Every way a test file reaches the engine: an import of it at any
    depth (``from cs_image_system import engine`` included), and a string
    that names one of its modules (a patch target, an ``import_module``)."""
    hits: list[str] = []
    for node in ast.walk(ast.parse(path.read_text(), filename=str(path))):
        if isinstance(node, ast.Import):
            hits += [a.name for a in node.names if a.name.startswith("cs_image_system.engine")]
        elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
            if node.module.startswith("cs_image_system.engine"):
                hits.append(node.module)
            elif node.module == "cs_image_system":
                hits += [f"cs_image_system.{a.name}" for a in node.names if a.name == "engine"]
        elif isinstance(node, ast.Constant) and isinstance(node.value, str):
            if node.value.startswith("cs_image_system.engine"):
                hits.append(node.value)
    return hits


def test_the_kits_tests_import_nothing_of_the_engine():
    """The kit's own tests hold the kit alone: a test that needs a resolver
    reaches one through the kit's protocol (``TemplateResolverLike``), and
    a test of a whole load lives with the engine's tests. No file under
    ``packages/base/tests`` imports the engine, at any depth, or names one
    of its modules in a string."""
    sources = sorted((REPO / "packages/base/tests").rglob("*.py"))
    assert sources
    hits = {str(s.relative_to(REPO)): found for s in sources if (found := _names_the_engine(s))}
    assert hits == {}
    # the scan sees an import: the engine's own fixtures build the engine's resolver
    assert _names_the_engine(REPO / "packages/engine/tests/conftest.py") == ["cs_image_system.engine.orchestrator"]


def _packages_reached(src: Path) -> set[str]:
    """The ``cs_image_system.<package>`` names a source tree imports: every
    absolute import in every file, at any depth, lazy ones included."""
    reached: set[str] = set()
    for source in sorted(src.rglob("*.py")):
        for module, level in _imports(source):
            if level == 0 and module.startswith("cs_image_system."):
                reached.add(module.split(".")[1])
    return reached


def _src(package: str) -> Path:
    return REPO / "packages" / package / "src" / "cs_image_system"


def test_the_library_imports_only_the_contract():
    """hashicorp-utils is a leaf on the contract: nothing under its source
    imports the core (``base``), the CLI host (``system``), the terraform
    roots (``tofu_roots``) or any plugin package, at any depth, lazily or
    not. The run context it is handed is typed by its own protocol."""
    for source in sorted(_src("hashicorp-utils").rglob("*.py")):
        for module, level in _imports(source):
            if level == 0 and module.startswith("cs_image_system."):
                assert module.split(".")[1] in {"contract", "hashicorp_utils"}, \
                    f"{source.relative_to(REPO)} imports {module}"


#: Sources outside the core that still name the kit's context class or
#: import its module: each entry says why, and goes when the reason does.
#: None is left: a model that needs something of its run is handed it (the
#: Okta gateway selector takes the run's ``config:`` map, the docker image
#: is given its repository by the runtime builder that makes it).
KIT_CONTEXT_EXCEPTIONS: tuple[tuple[str, str], ...] = ()


def test_no_plugin_names_the_kits_context():
    """A plugin, the terraform library and the terraform roots know the run
    context as the contract's ``RunContextProtocol``: no source of theirs
    names ``RunContext``, and none imports
    ``cs_image_system.base.run_context``, beyond the committed exceptions
    (none today). An exception no hit matches any more is stale and goes."""
    import re
    names = re.compile(r"\bRunContext\b")
    packages = {p.name for p in (REPO / "packages").iterdir() if p.is_dir()} - {"base", "engine", "contract", "system"}
    hits: list[str] = []
    for package in sorted(packages):
        for source in sorted(_src(package).rglob("*.py")):
            rel = str(source.relative_to(REPO))
            text = source.read_text()
            imports = [m for m, level in _imports(source)
                       if level == 0 and m == "cs_image_system.base.run_context"]
            if names.search(text) or imports:
                hits.append(rel)
    excused = {path for path, _ in KIT_CONTEXT_EXCEPTIONS}
    assert sorted(set(hits) - excused) == [], sorted(set(hits) - excused)
    assert sorted(excused - set(hits)) == [], "stale exception(s)"


def test_the_import_order_is_a_dag():
    """contract <- hashicorp_utils <- tofu_roots, contract <- base <-
    tofu_roots and contract <- base <- engine: the contract imports no
    other package; the library only the contract; the kit (``base``)
    neither the engine, nor the library, nor the roots, nor a plugin; the
    engine only the contract and the kit; the roots only the contract, the
    kit and the library. A plugin may import the contract, the kit, the
    library and the roots, never the engine; none of them imports a
    plugin."""
    core = {"contract", "base", "engine", "system", "hashicorp_utils", "tofu_roots"}
    plugins = {p.name for p in (REPO / "packages").glob("*/src/cs_image_system/*") if p.is_dir()} - core
    assert plugins, "no plugin package found"
    allowed = {
        "contract": {"contract"},
        "hashicorp-utils": {"contract", "hashicorp_utils"},
        "base": {"contract", "base"},
        "engine": {"contract", "base", "engine"},
        "tofu-roots": {"contract", "base", "hashicorp_utils", "tofu_roots"},
    }
    for package, may in allowed.items():
        reached = _packages_reached(_src(package))
        assert reached <= may, f"{package} imports {sorted(reached - may)}"
        assert not (reached & plugins), f"{package} imports the plugin(s) {sorted(reached & plugins)}"
    for package in sorted(p.parent.parent.parent.name for p in (REPO / "packages").glob("*/src/cs_image_system/*")
                          if p.is_dir() and p.name in plugins):
        assert "engine" not in _packages_reached(_src(package)), f"the plugin {package} imports the engine"


def test_a_kind_module_imports_only_the_kinds_it_declares():
    """One module per kind over a shared core: a kind module reaches ``core``
    and the leaves, and another kind only when ALLOWED says so."""
    modules = {p.stem for p in CONTRACT.glob("*.py")} - {"__init__"}
    assert modules == LEAVES | set(ALLOWED), modules ^ (LEAVES | set(ALLOWED))
    for name, allowed in ALLOWED.items():
        reached = set()
        for module, level in _imports(CONTRACT / f"{name}.py"):
            if level == 1:
                reached.add(module.split(".")[0])
            elif module.startswith("cs_image_system.contract."):
                reached.add(module.split(".")[2])
        extra = reached - LEAVES - allowed
        assert not extra, f"contract.{name} imports {sorted(extra)}"
    for leaf in LEAVES:
        for module, level in _imports(CONTRACT / f"{leaf}.py"):
            if level == 1 or module.startswith("cs_image_system.contract."):
                target = module.split(".")[0] if level == 1 else module.split(".")[2]
                assert target in LEAVES, f"a leaf, contract.{leaf}, imports contract.{target}"


# ------------------------------------------------------------------ conformance

MODEL = {"csis_name"}                       # a kind's base model names no type: the dispatch rule
ROOT = {"csis_name", "csis_classifier"}     # the builder model itself classifies nothing either


def _core_pairs() -> list[tuple[type, type, set[str]]]:
    from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
    from cs_image_system.base.basic.builder_base import BuilderBase
    from cs_image_system.base.basic.builder_base_group import GroupBuilderBase
    from cs_image_system.base.basic.builder_base_image import ImageBuilderBase
    from cs_image_system.base.basic.builder_base_instance import InstanceBuilderBase
    from cs_image_system.base.basic.builder_base_mod import ModBuilderBase
    from cs_image_system.base.basic.builder_base_os import OsBuilderBase
    from cs_image_system.base.basic.builder_base_runtime import RuntimeBuilderBase
    from cs_image_system.base.basic.builder_base_state import StateBuilderBase
    from cs_image_system.base.basic.builder_base_storage import StorageBuilderBase
    from cs_image_system.base.basic.builder_base_user import UserBuilderBase
    from cs_image_system.base.models.builder_model import BuilderModel, NameTyped, RuntimeEnabledBuilderModel
    from cs_image_system.base.models.cloud_builder import CloudBuilderModel
    from cs_image_system.base.models.container_builder import ContainerBuilderModel
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.base.models.group import Group
    from cs_image_system.base.models.group_builder import GroupBuilderModel
    from cs_image_system.base.models.image import Image
    from cs_image_system.base.models.image_builder_model import ImageBuilderModel
    from cs_image_system.base.models.instance import Instance, StorageMapping
    from cs_image_system.base.models.instance_builder import InstanceBuilderModel
    from cs_image_system.base.models.mixins import ParentPropertyHolding, SelfInjectedName, SubItemOverride
    from cs_image_system.base.models.mod_builder import ModBuilderModel
    from cs_image_system.base.models.os_builder_model import OsBuilderModel
    from cs_image_system.base.models.os_builder_runtime_config import OSBuilderBaseImageBuilderSubconfig
    from cs_image_system.base.models.provider_specific_image import ProviderSpecificImage
    from cs_image_system.base.models.runtime import RuntimeBuilderModel
    from cs_image_system.base.models.state_builder import StateBuilderModel
    from cs_image_system.base.models.storage_builder import StorageBuilderModel
    from cs_image_system.base.models.user import User
    from cs_image_system.base.models.user_builder import UserBuilderModel
    return [
        (NameTyped, core.NameTypedProtocol, set()),
        (BuilderModel, core.BuilderModelProtocol, ROOT),
        (RuntimeEnabledBuilderModel, core.RuntimeEnabledBuilderModelProtocol, ROOT),
        (BuilderBase, core.BuilderProtocol, set()),
        (ExecutableModel, core.NameTypedProtocol, set()),
        (ProviderSpecificImage, core.NameTypedProtocol, set()),     # the accidental structural implementer, now deliberate
        (AbstractPluginMetadata, core.PluginMetadataProtocol, set()),
        (PluginMetadata, core.PluginMetadataProtocol, set()),
        (SelfInjectedName, core.SelfInjectedNameProtocol, set()),
        (SubItemOverride, core.SubItemOverrideProtocol, set()),
        (ParentPropertyHolding, core.ParentPropertyHoldingProtocol, set()),
        (User, core.ParentPropertyHoldingProtocol, set()), (Group, core.ParentPropertyHoldingProtocol, set()),
        (StorageMapping, core.ParentPropertyHoldingProtocol, set()),
        (OSBuilderBaseImageBuilderSubconfig, core.ParentPropertyHoldingProtocol, set()),
        (Image, core.SelfInjectedNameProtocol, set()), (Instance, core.SubItemOverrideProtocol, set()),
        (RuntimeBuilderModel, runtime.RuntimeBuilderModelProtocol, MODEL),
        (CloudBuilderModel, runtime.CloudBuilderModelProtocol, MODEL),
        (ContainerBuilderModel, runtime.ContainerBuilderModelProtocol, MODEL),      # the container runtime's
        (RuntimeBuilderBase, runtime.RuntimeBuilderProtocol, set()),
        (OsBuilderModel, operating_system.OsBuilderModelProtocol, MODEL),
        (OsBuilderBase, operating_system.OsBuilderProtocol, set()),
        (StorageBuilderModel, storage.StorageBuilderModelProtocol, MODEL),
        (StorageBuilderBase, storage.StorageBuilderProtocol, set()),
        (ImageBuilderModel, image.ImageBuilderModelProtocol, MODEL), (ImageBuilderBase, image.ImageBuilderProtocol, set()),
        (InstanceBuilderModel, instance.InstanceBuilderModelProtocol, MODEL),
        (InstanceBuilderBase, instance.InstanceBuilderProtocol, set()),
        (ModBuilderModel, modification.ModBuilderModelProtocol, MODEL),
        (ModBuilderBase, modification.ModBuilderProtocol, set()),
        (GroupBuilderModel, group.GroupBuilderModelProtocol, MODEL), (GroupBuilderBase, group.GroupBuilderProtocol, set()),
        (UserBuilderModel, user.UserBuilderModelProtocol, MODEL), (UserBuilderBase, user.UserBuilderProtocol, set()),
        (StateBuilderModel, state.StateBackendModelProtocol, MODEL), (StateBuilderBase, state.StateBuilderProtocol, set()),
    ] + _context_pairs()


def _context_pairs() -> list[tuple[type, type, set[str]]]:
    """The run context, the meta-state, the provider-specific image and the
    service adapters against the contract's context protocols."""
    from cs_image_system.base.models.provider_specific_image import ProviderSpecificImage
    from cs_image_system.base.run_context import RunContext
    from cs_image_system.engine.config_loader import SERVICE_PAIRS
    from cs_image_system.engine.meta_state import MetaState
    return [(RunContext, context.RunContextProtocol, set()), (MetaState, context.MetaStateProtocol, set()),
            (ProviderSpecificImage, image.ProviderSpecificImageProtocol, {"csis_name"})] + \
        [(cls, proto, set()) for cls, proto in SERVICE_PAIRS]


@pytest.mark.parametrize("triple", _core_pairs(), ids=lambda p: f"{p[0].__name__}:{p[1].__name__}")
def test_every_base_class_conforms_to_its_protocol(triple):
    cls, protocol, abstract = triple
    assert_conforms(cls, protocol, abstract=abstract)


def test_a_protocol_listed_as_a_base_is_a_question_not_an_answer():
    """A class that names its protocol as a base and implements nothing
    conforms to nothing: the protocol's own stubs never count."""
    class Hollow(core.NameTypedProtocol):
        pass
    problems = conformance_problems(Hollow, core.NameTypedProtocol)
    assert {p.split(":")[0] for p in problems} == {"get_name", "get_type", "get_description", "get_aliases",
                                                    "get_classification", "global_id"}, problems


KIND_PROTOCOLS: dict[VCT, tuple[type, type]] = {
    VCT.RUNTIME_BUILDER_MODEL: (runtime.RuntimeBuilderModelProtocol, runtime.RuntimeBuilderProtocol),
    VCT.OS_BUILDER_MODEL: (operating_system.OsBuilderModelProtocol, operating_system.OsBuilderProtocol),
    VCT.STORAGE_BUILDER_MODEL: (storage.StorageBuilderModelProtocol, storage.StorageBuilderProtocol),
    VCT.IMAGE_BUILDER_MODEL: (image.ImageBuilderModelProtocol, image.ImageBuilderProtocol),
    VCT.INSTANCE_BUILDER_MODEL: (instance.InstanceBuilderModelProtocol, instance.InstanceBuilderProtocol),
    VCT.MOD_BUILDER_MODEL: (modification.ModBuilderModelProtocol, modification.ModBuilderProtocol),
    VCT.GROUP_BUILDER_MODEL: (group.GroupBuilderModelProtocol, group.GroupBuilderProtocol),
    VCT.USER_BUILDER_MODEL: (user.UserBuilderModelProtocol, user.UserBuilderProtocol),
    VCT.STATE_BACKEND_MODEL: (state.StateBackendModelProtocol, state.StateBuilderProtocol),
}


def test_every_built_in_plugin_conforms_to_its_kind():
    """Every built-in plugin's registered model and builder classes conform
    to the protocols of their kind; every shortfall is named at once."""
    from cs_image_system.base.registry import sanitize_classifier
    from cs_image_system.engine.loader import installed_registry
    reg = installed_registry()           # the installed plugins, in a registry of the test's own
    checked = 0
    problems: list[str] = []
    for model_cls, builder_cls in reg.builders.items():
        vct = sanitize_classifier(model_cls.csis_classifier())  # type: ignore[attr-defined]
        if vct not in KIND_PROTOCOLS:
            continue
        model_proto, builder_proto = KIND_PROTOCOLS[vct]
        for cls, proto in ((model_cls, model_proto), (builder_cls, builder_proto)):
            checked += 1
            problems += [f"{cls.__name__} vs {proto.__name__}: {p}" for p in conformance_problems(cls, proto)]
    assert checked >= 2 * 15, "fewer registered pairs than the fifteen plugins declare"
    assert not problems, "\n".join(problems)


def test_assert_conforms_names_every_shortfall():
    """The check is signature-level: a missing member, a missing parameter,
    a lost default, a property where a method is declared, each named."""
    class Short:
        def get_name(self) -> str:
            return "x"
        def get_type(self, extra) -> str:           # a required parameter the protocol lacks
            return "y"
        global_id = "not-a-property"                # a plain attribute stands for a read-only property

    problems = conformance_problems(Short, core.NameTypedProtocol)
    assert any(p.startswith("get_aliases: missing") for p in problems)
    assert any("get_type: adds the required parameter 'extra'" in p for p in problems)
    assert not any(p.startswith("global_id") for p in problems)
    with pytest.raises(AssertionError, match="does not conform to NameTypedProtocol"):
        assert_conforms(Short, core.NameTypedProtocol)

    class Whole:
        global_id = "x"                             # a plain attribute stands for a read-only property
        def get_name(self) -> str:
            return "x"
        def get_type(self) -> str:
            return "y"
        def get_description(self) -> str | None:
            return None
        def get_aliases(self) -> set[str]:
            return set()
        def get_classification(self) -> VCT:
            return VCT.UNCLASSIFIED
    assert conformance_problems(Whole, core.NameTypedProtocol) == []


# ------------------------------------------------------------------ the mapper's dispatch rule

def test_the_mapper_dispatches_on_the_contracts_surface_not_a_table():
    """A builder-model class that classifies itself and names no type of its
    own is a dispatch point (the nine kind bases); a concrete model, an item
    model (its `type` is a foreign key) and the configuration itself are
    structured as themselves."""
    from cs_image_system.base.models.base_image import BaseImage
    from cs_image_system.base.models.builder_model import BuilderModel, RuntimeEnabledBuilderModel
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.base.models.group import Group
    from cs_image_system.base.models.group_builder import GroupBuilderModel
    from cs_image_system.base.models.ia_config import IAConfig
    from cs_image_system.base.models.image import Image
    from cs_image_system.base.models.image_builder_model import ImageBuilderModel
    from cs_image_system.base.models.instance import Instance
    from cs_image_system.base.models.instance_builder import InstanceBuilderModel
    from cs_image_system.base.models.mod_builder import ModBuilderModel
    from cs_image_system.base.models.os_builder_model import OsBuilderModel
    from cs_image_system.base.models.os_builder_runtime_config import OSBuilderBaseImageBuilderSubconfig
    from cs_image_system.base.models.runtime import RuntimeBuilderModel
    from cs_image_system.base.models.state_builder import StateBuilderModel
    from cs_image_system.base.models.storage import Storage
    from cs_image_system.base.models.storage_builder import StorageBuilderModel
    from cs_image_system.base.models.user import User
    from cs_image_system.base.models.user_builder import UserBuilderModel
    from cs_image_system.engine.loader import installed_registry
    from cs_image_system.engine.orchestrator import PydanticConverter
    from cs_image_system.local_state_plugin.local_state_models import LocalStateBuilderModel
    conv = PydanticConverter(installed_registry())
    assert not hasattr(conv, "_base_vcts")
    from cs_image_system.base.models.cloud_builder import CloudBuilderModel
    from cs_image_system.base.models.container_builder import ContainerBuilderModel
    expected = {
        RuntimeBuilderModel: VCT.RUNTIME_BUILDER_MODEL, OsBuilderModel: VCT.OS_BUILDER_MODEL,
        # the two runtime kinds classify under their own value and dispatch under the runtime's (sanitised)
        CloudBuilderModel: VCT.RUNTIME_BUILDER_MODEL, ContainerBuilderModel: VCT.RUNTIME_BUILDER_MODEL,
        StorageBuilderModel: VCT.STORAGE_BUILDER_MODEL, ImageBuilderModel: VCT.IMAGE_BUILDER_MODEL,
        InstanceBuilderModel: VCT.INSTANCE_BUILDER_MODEL, ModBuilderModel: VCT.MOD_BUILDER_MODEL,
        GroupBuilderModel: VCT.GROUP_BUILDER_MODEL, UserBuilderModel: VCT.USER_BUILDER_MODEL,
        StateBuilderModel: VCT.STATE_BACKEND_MODEL,
    }
    for cls, vct in expected.items():
        assert conv._dispatch_vct(cls) == vct, cls
    for cls in (BuilderModel, RuntimeEnabledBuilderModel, LocalStateBuilderModel, Image, BaseImage, Instance, Group,
                User, Storage, ExecutableModel, OSBuilderBaseImageBuilderSubconfig, IAConfig, dict):
        assert conv._dispatch_vct(cls) is None, cls


# ------------------------------------------------------------------ the metadata's version

def test_a_plugins_version_is_its_own():
    """``AbstractPluginMetadata.version`` returned the metadata version
    (``"1"``) for every plugin; it is the version given, else the version of
    the distribution that ships the subclass."""
    from cs_image_system.base.basic.abstract_plugin_metadata import AbstractPluginMetadata
    from cs_image_system.local_state_plugin.main import LocalStateTypes
    md = LocalStateTypes()
    assert md.plugin_metadata_version == "1"
    assert md.version == dist_version("cs-image-system-local-state-plugin") != "1"
    assert str(md.requires_python) == ">=3.13"

    class Explicit(AbstractPluginMetadata):
        def __init__(self) -> None:
            super().__init__("1", ">=3.13", _version="7.7.7")
    assert Explicit().version == "7.7.7"
    record = PluginMetadata(version="2.0")
    assert record.version == "2.0" and str(record.requires_python) == ">=3.13"
    assert isinstance(record, core.PluginMetadataProtocol)


# ------------------------------------------------------------------ the state seam

def test_the_collector_pulls_the_declared_backends_from_the_context(tmp_path, monkeypatch):
    """A state plugin's model no longer pushes its registration into the
    collector from ``finalize``, and the core hands nothing over either:
    the library's accessor makes the run's collector on the first ask and
    pulls every state backend model's ``to_backend_registration()`` from
    the context, so the three state plugins and the core import nothing
    from hashicorp-utils for it, and a collector reset after the load
    leaves nothing behind."""
    from harness import copy_config, stub_environment

    from cs_image_system.hashicorp_utils.collector import terraform_collector
    monkeypatch.setenv("CSIS_CONFIG_IDENTITY", str(FIXTURE_CONFIG / ".age-identity"))
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    ctx = load_context(root)
    col = terraform_collector(ctx)
    assert terraform_collector(ctx) is col, "one collector per run context"
    # the core's own backends, two of one type (spec 007: the s3 backends that showed a second type are AWS's)
    local = {n: b for n, b in col._backends.items() if b.type == "local"}
    assert {"local-dev", "local-2"} <= set(local), col._backends
    default = col.resolve_backend(None)
    assert default is not None and default.is_default
    assert default is local["local-dev"] and not local["local-2"].is_default, "the default is the declared one"
    col.reset()
    assert col.resolve_backend(None) is None, "a reset collector pulls nothing on its own"
    for name in ("local-state-plugin", "gcloud-state-plugin"):
        for source in (REPO / "packages" / name / "src").rglob("*.py"):
            assert "hashicorp_utils" not in source.read_text(), source.relative_to(REPO)


# AWS-only (specification 007): the AWS state plugin's s3 backends are pulled beside the core's `local`
# ones, and that plugin imports nothing of hashicorp-utils for it; T040 carries it.
def test_the_collector_pulls_the_s3_backends_beside_the_local_ones(tmp_path, monkeypatch):
    from harness import copy_config, stub_environment

    from cs_image_system.hashicorp_utils.collector import terraform_collector
    monkeypatch.setenv("CSIS_CONFIG_IDENTITY", str(FIXTURE_CONFIG / ".age-identity"))
    stub_environment(monkeypatch)
    col = terraform_collector(load_context(copy_config(tmp_path)))
    declared = {b.type for b in col._backends.values()}
    assert {"s3", "local"} <= declared, declared
    for source in (REPO / "packages" / "aws-state-plugin" / "src").rglob("*.py"):
        assert "hashicorp_utils" not in source.read_text(), source.relative_to(REPO)


def test_the_core_imports_nothing_of_the_terraform_libraries():
    """The two terraform libraries (the HCL and collector library, the
    OpenTofu roots) are built ON the core and never the other way: no source
    of the contract, the kit, the engine, the command line or the top-level
    package imports either, by any edge, top-level or function-local. It is
    what lets them be taken out of this repository without the core noticing."""
    libraries = ("cs_image_system.hashicorp_utils", "cs_image_system.tofu_roots")
    roots = [REPO / "packages" / p / "src" for p in ("contract", "base", "engine", "system")] + [REPO / "src"]
    reaching: list[str] = []
    for root in roots:
        for source in sorted(root.rglob("*.py")):
            for node in ast.walk(ast.parse(source.read_text())):
                modules = ([node.module] if isinstance(node, ast.ImportFrom) and node.module else
                           [a.name for a in node.names] if isinstance(node, ast.Import) else [])
                reaching += [f"{source.relative_to(REPO)}:{getattr(node, 'lineno', 0)}: {m}" for m in modules
                             if any(m == lib or m.startswith(lib + ".") for lib in libraries)]
            # nor by a module named in a string handed to an import call (the kit's surface check finds the
            # SDK's other libraries by the entry point each declares instead)
            for node in ast.walk(ast.parse(source.read_text())):
                if isinstance(node, ast.Call) and node.args and isinstance(node.args[0], ast.Constant) \
                        and isinstance(node.args[0].value, str):
                    called = node.func.attr if isinstance(node.func, ast.Attribute) else \
                        node.func.id if isinstance(node.func, ast.Name) else ""
                    named = node.args[0].value
                    if called in ("import_module", "__import__", "find_spec") and \
                            any(named == lib or named.startswith(lib + ".") for lib in libraries):
                        reaching.append(f"{source.relative_to(REPO)}:{node.lineno}: {called}({named!r})")
    assert reaching == [], "\n".join(reaching)
