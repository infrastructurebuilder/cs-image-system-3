# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Shared harness for the tests that run the meta-workflow with every
provider this repository holds installed (the families released from
their own repositories are not; their own suites prove them).

Every such test runs the real pipeline over a private COPY of the frozen
fixture (``tests/fixtures/config``: owned by the tests, never a
live configuration) with all external touchpoints stubbed:

* no daemon and no cloud: every docker daemon call is answered
  in-process, and the test kit's cloud double reaches nothing; nothing in
  these tests can reach a daemon or a cloud;
* no tools: ``ExecutableModel.execute`` is journaled, never run;
* deterministic: the run timestamp and ``USER`` are pinned, so command
  lists never depend on the developer's shell.

The harness picks no default itself: a ``FixtureRun`` uses the frozen
fixture's own, and those are the docker family's (spec 007). The default
runtime is ``docker-fixture`` (``DOCKER``), the default image, instance
and storage builders ``pckr-docker``, ``tofu-docker`` and
``docker-volume``, the default state backend ``local-dev``; so a test
that names no runtime or builder runs on docker. The fixture declares
nothing of the AWS family, which is released from its own repository
with its own fixture and tests. A test that needs a second runtime of one type uses
``docker-fixture-2`` (``DOCKER_2``); one that needs a second state
backend, ``local-2`` (``LOCAL_2``).

The harness is a composition. What names no provider is the published test
kit (``cs_image_system.system.testing``), which a provider's own suite uses
directly. What stands in for a provider is that provider's own stub
function, which its package ships (``cs_image_system.docker_runtime.testing``,
the terraform roots library's
``cs_image_system.tofu_roots.testing``). The fixture's identity is the
POSIX identity plugin's, which reaches no service and needs no stub.
"""
from __future__ import annotations

import os
import re
import shutil
from pathlib import Path
from typing import Any

from cs_image_system.docker_runtime import testing as docker_testing
from cs_image_system.hashicorp_utils.testing import BareRun, bare_run
from cs_image_system.system import testing as kit
from cs_image_system.system.testing import (
    FIXED_CHECKED_AT,
    FIXED_NOW,
    FIXED_RUN_ID,
    FIXED_TIMESTAMP,
    cli_context,
    cloud_double,
    command_lines,
    drive_lifecycles,
    load_context,
    module_path,
    modules_beside,
    modules_inside,
    os_type_for_family,
    tree,
)
from cs_image_system.tofu_roots import testing as roots_testing

__all__ = [
    "CLOUD_BASE",
    "CLOUD_IMAGE_BUILDER",
    "CLOUD_RUNTIME",
    "DOCKER",
    "DOCKER_2",
    "DOCKER_BASE",
    "DOCKER_CAPABILITIES",
    "DOCKER_CHAINED",
    "DOCKER_CONTEXTS",
    "DOCKER_DIGEST",
    "DOCKER_IMAGE",
    "DOCKER_IMAGE_BUILDER",
    "DOCKER_INSTANCE",
    "DOCKER_INSTANCE_BUILDER",
    "DOCKER_STORAGE",
    "DOCKER_STORAGE_BUILDER",
    "DOCKER_VOLUME_2",
    "IMAGE_2",
    "INSTANCE_2",
    "PCKR_DOCKER_2",
    "STORAGE_2",
    "TOFU_DOCKER_2",
    "FIXED_CHECKED_AT",
    "FIXED_NOW",
    "FIXED_RUN_ID",
    "FIXED_TIMESTAMP",
    "FIXTURE_CONFIG",
    "LOCAL_2",
    "REPO",
    "BareRun",
    "FixtureRun",
    "bare_run",
    "cli_context",
    "command_lines",
    "copy_config",
    "declare_cloud_double",
    "declare_container",
    "declare_docker_base",
    "declare_docker_image",
    "docker_binary",
    "docker_build",
    "docker_daemons",
    "docker_id",
    "docker_manifest",
    "drive_lifecycles",
    "equip_docker_2",
    "launched_container",
    "load_context",
    "module_path",
    "modules_beside",
    "modules_inside",
    "os_type_for_family",
    "plain",
    "record_network_facts",
    "stub_cloud_double",
    "stub_environment",
    "tool",
    "tree",
]

REPO = Path(__file__).resolve().parents[1]
FIXTURE_CONFIG = REPO / "tests" / "fixtures" / "config"     # frozen; the live tree is elsewhere
#: the fixture's default runtime, its second runtime of the same type, and its second state backend
DOCKER = "docker-fixture"
DOCKER_2 = "docker-fixture-2"
LOCAL_2 = "local-2"

# what the fixture's docker runtime (docker-fixture) "pulls" -- a digest reference no registry holds
DOCKER_DIGEST = docker_testing.DIGEST


def copy_config(tmp_path: Path, name: str = "config") -> Path:
    """A private copy of the frozen fixture, holding none of a run's output
    (the test kit's ``copy_fixture`` leaves it behind, specification 021).
    The transient apply_* flags are normalized to false -- a live run's
    TEMP flag flip must never leak into tests (found live, when the fixture
    was still the live tree); tests that want a flag on set ``ctx.config``
    (and the file, for apply-check) themselves. Copies start non-ephemeral
    (rule 58) and tests that want it declare it."""
    dst = kit.copy_fixture(FIXTURE_CONFIG, tmp_path, name)
    # The suite's instance subject (container-test) is declared in
    # the fixture itself; nothing is injected here.
    # The one meta-state file a copy starts with: the network
    # facts record a real run would have written, so an offline load adopts
    # what a run's discovery would have recorded and the emission stays put.
    record_network_facts(dst)
    return dst


def record_network_facts(root: Path, checked_at: str = FIXED_CHECKED_AT) -> Path:
    """Write ``<root>/meta-state/runtime-facts.yaml`` for the tree under
    ``root``, as a real run's discovery would have at ``checked_at``. No
    runtime of a family this workspace installs discovers its networking
    (a docker daemon's network is the daemon's), so the record names no
    runtime. A family released from its own repository records its own
    runtimes with its package's testing module (``record_runtime_facts``
    in the AWS family's runtime package, the Google Cloud family's
    alike). The path is returned."""
    import yaml
    del checked_at                     # no runtime here is checked; kept so callers keep one signature
    path = root / "meta-state" / "runtime-facts.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(yaml.safe_dump({"runtimes": {}}, sort_keys=True, default_flow_style=False))
    return path


def docker_binary() -> str:
    """The docker CLI the FIXTURE declares (``cfg/executables.yml``, entry
    ``docker``) when its binary exists on this machine, else ``docker``
    from PATH (the container legs read the declared executable
    instead of a literal; a CI runner's docker sits elsewhere)."""
    import yaml
    try:
        doc = yaml.safe_load((FIXTURE_CONFIG / "cfg" / "executables.yml").read_text()) or {}
        for exe in doc.get("executables") or []:
            if isinstance(exe, dict) and exe.get("name") == "docker" and exe.get("binary"):
                binary = str(exe["binary"])
                if Path(binary).is_file() or shutil.which(binary):
                    return binary
    except (OSError, yaml.YAMLError):
        pass
    return "docker"


#: the tools the default run needs, each with the line that installs it (`cs-image-system` is the workspace's own)
TOOLS = {
    "just": "brew install just (other systems: https://just.systems/man/en/packages.html)",
    "tofu": "brew install opentofu (other systems: https://opentofu.org/docs/intro/install/)",
    "uv": "curl -LsSf https://astral.sh/uv/install.sh | sh",
    "git": "brew install git (other systems: https://git-scm.com/downloads)",
    "cs-image-system": "just init (the workspace's venv carries the command; run the tests through `uv run`)",
}


def tool(name: str) -> str:
    """The path of a tool the default run needs. Absent, the test fails naming the tool and the line that
    installs it: a skipped test is a test that did not run (specification 003, research R4)."""
    from cs_image_system.system.testing.strict import tool as needs
    return needs(name, TOOLS[name])


def plain(value: Any) -> Any:
    """The plaintext of a fixture value that may be an ``ENC[age:...]`` marker,
    opened with the fixture's TEST identity -- for tests that
    address roster entries by name in the raw YAML."""
    return kit.plain(value, FIXTURE_CONFIG / kit.IDENTITY_FILE)


def stub_environment(monkeypatch) -> list[str]:
    """Install every stub; returns the command journal.

    The test kit installs the core's stubs (it also holds the installed
    plugins to the contract once, as shipped, before any hook is replaced:
    tests/conftest.py does this at session start for the root suite; a
    package's tests and `tests/golden.py` run without that conftest). Each
    provider's stubs follow: the fixture's docker runtime names a daemon
    that exists nowhere (context csis-fixture-daemon), and its pull, its
    image listing, its retagging and its session are answered by the docker
    package's own stub, so no test reaches a daemon or a cloud and the
    golden pins the emission."""
    retags: list[tuple[str, dict[str, str]]] = []
    journal = kit.stub_core(monkeypatch, FIXTURE_CONFIG / kit.IDENTITY_FILE, stubs=(
        lambda mp: docker_testing.stub(mp, retags),
        roots_testing.stub,
    ))
    stub_environment.retags = retags  # type: ignore[attr-defined]
    return journal


class FixtureRun:
    """One prepared config copy + context; ``run()`` drives lifecycles."""

    def __init__(self, tmp_path: Path, monkeypatch, dry_run: bool = True, config_root: Path | None = None,
                 overlays: list[Path] | None = None, undeclare: list[str] | None = None):
        self.journal = stub_environment(monkeypatch)
        self.retags: list[tuple[str, dict[str, str]]] = getattr(stub_environment, "retags", [])
        self.config_root = config_root or copy_config(tmp_path)
        self._cwd = os.getcwd()
        self.ctx = load_context(self.config_root, dry_run=dry_run, overlays=overlays, undeclare=undeclare)
        self.generated = self.config_root / "generated"
        self.meta_state = self.config_root / "meta-state"

    def run(self, lifecycles: list[str] | str = "all", *, apply: bool = True, commit: bool = False,
            state_query: bool = False, only: list[str] | None = None,
            force_bake: list[str] | None = None):
        summary = drive_lifecycles(self.ctx, lifecycles, apply=apply, commit=commit, state_query=state_query, only=only,
                         force_bake=force_bake)
        return summary

    def restore_cwd(self) -> None:
        os.chdir(self._cwd)


# ------------------------------------------------------------------ the docker world, and the cloud double
#
# What the frozen fixture does not declare, given to a test's own COPY (the
# golden never moves for it), and what a test seeds into a run once it is
# made: a second docker container, base or image; the second docker runtime
# equipped with its own builders, image, storage and container; the kit's
# cloud double beside docker; a docker build's lineage record and packer
# manifest; a launched container on an in-process daemon.

#: the fixture's docker builders and entries (all on ``DOCKER``)
DOCKER_IMAGE_BUILDER, DOCKER_INSTANCE_BUILDER, DOCKER_STORAGE_BUILDER = "pckr-docker", "tofu-docker", "docker-volume"
DOCKER_BASE, DOCKER_IMAGE, DOCKER_INSTANCE, DOCKER_STORAGE = (
    "rh10-container", "imgfile-container", "container-test", "container_data")
#: the fixture's image built from ``DOCKER_IMAGE``: the builder's second block bakes it
DOCKER_CHAINED = "imgfile-container-chained"
#: what ``equip_docker_2`` declares on ``DOCKER_2``
PCKR_DOCKER_2, TOFU_DOCKER_2, DOCKER_VOLUME_2 = "pckr-docker-2", "tofu-docker-2", "docker-volume-2"
IMAGE_2, INSTANCE_2, STORAGE_2 = "imgfile-container-2", "container-test-2", "container_data_2"
#: each fixture docker runtime's daemon address (its ``context``), as ``stub_daemon``'s ``others`` keys it
DOCKER_CONTEXTS = {DOCKER: "csis-fixture-daemon", DOCKER_2: "csis-fixture-daemon-2"}
#: the capability stamp of a build of the fixture's docker base (posix identity, docker volumes)
DOCKER_CAPABILITIES = {"identity_types": ["posix"], "storage_types": ["volume"]}
#: what ``declare_cloud_double`` declares: the cloud double's runtime, image builder and OS builder
CLOUD_RUNTIME, CLOUD_IMAGE_BUILDER, CLOUD_BASE = "aloft", "pckr-aloft", "base-aloft-10"

#: a full docker image id derived from a word (the same word, the same id)
docker_id = docker_testing.image_id


def _yaml_edit(path: Path, fn: Any) -> None:
    import yaml
    doc = yaml.safe_load(path.read_text())
    fn(doc)
    path.write_text(yaml.safe_dump(doc, sort_keys=False))


def _plugins_of(root: Path, rel: str, key: str, name: str) -> list[dict[str, Any]]:
    import yaml
    doc = yaml.safe_load((root / rel).read_text())
    entry = next(e for e in doc[key] if e["name"] == name)
    return [dict(p) for p in entry.get("required_plugins") or []]


def declare_container(root: Path, name: str, *, image: str = DOCKER_IMAGE, runtime: str = DOCKER,
                      builder: str = DOCKER_INSTANCE_BUILDER, storages: list[dict[str, Any]] | None = None,
                      **fields: Any) -> dict[str, Any]:
    """Declare in the copy at ``root`` one more docker container (an
    instance of ``image`` on ``runtime``'s instance root ``builder``),
    mounting ``storages`` (``[{name, mount_point}]``; none by default);
    ``fields`` are further instance fields. The entry is returned."""
    entry: dict[str, Any] = {"name": name, "image": image, "runtime": runtime, "type": builder,
                             "machine_type": "small", "description": f"a second container ({name})",
                             "storages": list(storages or []), **fields}
    _yaml_edit(root / "instances" / "instances.yaml", lambda doc: doc["instances"].append(entry))
    return entry


def declare_docker_base(root: Path, name: str, *, family: str = "debian", family_version: int = 12,
                        os_type: str = "debian", builder: str = DOCKER_IMAGE_BUILDER,
                        identity_types: tuple[str, ...] = ("posix",), storage_types: tuple[str, ...] = ("volume",),
                        **fields: Any) -> dict[str, Any]:
    """Declare in the copy at ``root`` one more docker OS builder (a base
    with one entry, ``docker-<name>``, on the image builder ``builder``; its
    vendor image comes from the docker catalog's block for ``family``);
    ``fields`` are further OS-builder fields (``update``, ``tests``,
    ``config_username`` ...). The entry is returned."""
    entry: dict[str, Any] = {"name": name, "identity_types": list(identity_types),
                             "storage_types": list(storage_types), "type": os_type, "family": family,
                             "family_version": family_version,
                             "runtimes": [{"name": f"docker-{name}", "image_builder": builder, "ssh_username": "root"}],
                             **fields}
    _yaml_edit(root / "cfg" / "os-builders.yml", lambda doc: doc["os_builders"].append(entry))
    return entry


def declare_docker_image(root: Path, name: str, *, source_image: str = DOCKER_BASE, group: str = "pxgroup",
                         builder: str = DOCKER_IMAGE_BUILDER, **fields: Any) -> dict[str, Any]:
    """Declare in the copy at ``root`` one more docker instance image, baked
    by ``builder`` from ``source_image`` (a base, or another image for a
    chain) and owned by ``group``; ``fields`` are further image fields
    (``modifications``, ``tests``, ``release``, ``parent_policy`` ...). The
    entry is returned."""
    entry: dict[str, Any] = {"name": name, "group": group, "source_image": source_image,
                             "description": f"a second docker image ({name})", "type": builder,
                             "runtimes": [{"image_builder": builder}], **fields}
    _yaml_edit(root / "images" / "image5.yaml", lambda doc: doc["images"].append(entry))
    return entry


def equip_docker_2(root: Path, *, image: bool = True, storage: bool = True, instance: bool = True) -> None:
    """Give ``DOCKER_2`` in the copy at ``root`` builders of its own: the
    image builder ``PCKR_DOCKER_2`` (the docker base ``rh10-container`` gains
    an entry on it), the instance root ``TOFU_DOCKER_2`` and the storage
    root ``DOCKER_VOLUME_2``, its roots on ``LOCAL_2`` (the runtime's
    backend); and, unless turned off, the image ``IMAGE_2`` baked only
    there, the volume ``STORAGE_2`` and the container ``INSTANCE_2`` of that
    image mounting it."""
    image_plugins = _plugins_of(root, "cfg/image-builders.yml", "image_builders", DOCKER_IMAGE_BUILDER)
    root_plugins = _plugins_of(root, "cfg/instance-builders.yml", "instance_builders", DOCKER_INSTANCE_BUILDER)
    _yaml_edit(root / "cfg" / "image-builders.yml", lambda doc: doc["image_builders"].append(
        {"name": PCKR_DOCKER_2, "type": "packer-docker", "runtime": DOCKER_2, "executable": "packer",
         "required_plugins": image_plugins}))
    _yaml_edit(root / "cfg" / "os-builders.yml", lambda doc: next(
        o for o in doc["os_builders"] if o["name"] == DOCKER_BASE)["runtimes"].append(
        {"name": "docker-rh10-2", "image_builder": PCKR_DOCKER_2, "ssh_username": "root"}))
    _yaml_edit(root / "cfg" / "instance-builders.yml", lambda doc: doc["instance_builders"].append(
        {"name": TOFU_DOCKER_2, "type": "tofu-docker", "runtime": DOCKER_2, "executable": "open-tofu-1",
         "required_plugins": root_plugins}))
    _yaml_edit(root / "cfg" / "storage-builders.yml", lambda doc: doc["storage_builders"].append(
        {"name": DOCKER_VOLUME_2, "type": "tf-docker-volume", "runtime": DOCKER_2, "executable": "open-tofu-1",
         "variables": {"tags": {"project": "MyProject"}}}))
    if image:
        declare_docker_image(root, IMAGE_2, builder=PCKR_DOCKER_2)
    if storage:
        _yaml_edit(root / "storages" / "container.yaml", lambda doc: doc["storages"].append(
            {"name": STORAGE_2, "type": DOCKER_VOLUME_2, "runtime": DOCKER_2, "mount_point": "/mnt/data",
             "groups": ["pxgroup"], "state": "active"}))
    if instance:
        declare_container(root, INSTANCE_2, image=IMAGE_2 if image else DOCKER_IMAGE, runtime=DOCKER_2,
                          builder=TOFU_DOCKER_2,
                          storages=[{"name": STORAGE_2, "mount_point": "/mnt/data"}] if storage else [])


def declare_cloud_double(root: Path) -> Path:
    """Declare the test kit's cloud double beside docker in the copy at
    ``root`` (``cfg/cloud-double.yml``): the runtime ``CLOUD_RUNTIME`` (type
    ``test-cloud``, no local stand-in), its image builder
    ``CLOUD_IMAGE_BUILDER`` and an OS builder ``CLOUD_BASE`` with an entry on
    it alone, so an OS builder stands on a runtime type that is not the
    stand-in. Register the double with ``stub_cloud_double`` BEFORE the run
    is made. The file is returned."""
    import yaml
    path = root / "cfg" / "cloud-double.yml"
    path.write_text(yaml.safe_dump({
        "runtime_builders": [{"name": CLOUD_RUNTIME, "type": cloud_double.CLOUD, "is_default": False,
                              "description": "the test kit's cloud double, beside docker", "region": "double-east",
                              "zone": "double-east-a", "state_configuration": "local-dev",
                              "default_machine_type": "medium", "default_image_builder": CLOUD_IMAGE_BUILDER}],
        "image_builders": [{"name": CLOUD_IMAGE_BUILDER, "type": "packer", "is_default": False,
                            "runtime": CLOUD_RUNTIME, "executable": "packer"}],
        "os_builders": [{"name": CLOUD_BASE, "is_default": False, "identity_types": ["posix"], "storage_types": [],
                         "type": "rhel", "family": "alma-linux", "family_version": 10,
                         "runtimes": [{"name": "aloft-10", "image_builder": CLOUD_IMAGE_BUILDER,
                                       "ssh_username": "cloud-user"}]}],
    }, sort_keys=False))
    return path


def stub_cloud_double(monkeypatch) -> None:
    """Register the test kit's cloud double (and tofu-roots' double roots)
    for the length of the test: call it before the run that loads a copy
    ``declare_cloud_double`` changed is made."""
    cloud_double.stub(monkeypatch, roots=roots_testing.cloud_roots)


def docker_daemons(monkeypatch) -> tuple[docker_testing.Daemon, docker_testing.Daemon]:
    """An in-process daemon for each fixture docker runtime (``DOCKER``'s,
    then ``DOCKER_2``'s), installed for the length of the test: every docker
    command line the runtime starts is answered by the daemon its runtime
    addresses. Call it after the run is made."""
    first, second = docker_testing.Daemon(), docker_testing.Daemon()
    docker_testing.stub_daemon(monkeypatch, first, others={DOCKER_CONTEXTS[DOCKER_2]: second})
    return first, second


def docker_build(series: str, build_id: str | None = None, *, runtime: str = DOCKER, parent: str = "vendor",
                 run: str = "r0", **over: Any) -> dict[str, Any]:
    """A lineage record of a docker build of ``series`` on ``runtime`` (its
    id derived from the series and runtime unless given), stamped with the
    docker base's capabilities, for ``meta_state.add_build``; ``over``
    changes any field."""
    bid = build_id or docker_id(f"build {series} {runtime} {run}")
    return {"build_id": bid, "series": series, "name": f"{series}-{runtime}-20260910-000000", "runtime": runtime,
            "parent": parent, "run": run, "chain": [], "mods": [], "local_mods": False, "update": None,
            "input_fingerprint": "0" * 64, "tests": {"assertions": 0, "in_bake": True},
            "capabilities": {k: list(v) for k, v in DOCKER_CAPABILITIES.items()}, **over}


def docker_manifest(run: FixtureRun, lifecycle: str, builds: dict[str, str], *, builder: str = DOCKER_IMAGE_BUILDER,
                    block: str = "block-000", run_uuid: str = "u1") -> Path:
    """Write the packer manifest a docker bake leaves in
    ``generated/<lifecycle>/<builder>/image-generation/<block>``: one build
    per ``{image name: image id}``, its artifact the committed image id as
    packer's docker builder reports it. The path is returned."""
    import json

    from cs_image_system.docker_runtime.docker_names import full_id
    d = run.generated / lifecycle / builder / "image-generation" / block
    d.mkdir(parents=True, exist_ok=True)
    path = d / "manifest.json"
    path.write_text(json.dumps({"last_run_uuid": run_uuid, "builds": [
        {"name": name, "packer_run_uuid": run_uuid, "artifact_id": full_id(bid)} for name, bid in builds.items()]}))
    return path


def launched_container(run: FixtureRun, daemon: docker_testing.Daemon, name: str = DOCKER_INSTANCE,
                       build_id: str | None = None, *, launched_run: str = "run-before", pin: bool = True,
                       **fields: Any) -> docker_testing.Container:
    """Seed ``name`` as a launched container: the daemon stands it, created
    from ``build_id`` (derived from the name unless given), with the
    configuration's id as its label, its launch record's hostname (else
    ``<name>-001``) and the mount points the instance declares; the
    meta-state records it launched (and, with ``pin``, bound to that
    build). ``fields`` are the container's (status, marker, mounts,
    session ...). The container is returned."""
    ms = run.ctx.meta_state
    build = build_id or docker_id(f"build {name}")
    record = dict(ms.launch_params().get(name) or {})
    hostname = str(record.get("hostname") or f"{name}-001")
    record.update({"launched": True, "launched_run": launched_run, "hostname": hostname, "build": build})
    ms.record_launch_params(name, record)
    if pin:
        ms.bind_instance(name, build, launched_run)
    declared = next((i for i in run.ctx.instances if i.get_name() == name), None)
    mounts = [str(getattr(m, "mount_point", None) or m["mount_point"]) for m in (declared.storages if declared else [])]
    labels = {str(k): str(v) for k, v in run.ctx.services.lineage.config_tags().items()}
    return daemon.launch(name, build, **{"hostname": hostname, "mounts": mounts, "labels": labels, **fields})


def private_plugin_cache(tmp_path: Path, roots: list[Path]) -> Path:
    """The suite's real-tofu test never shares the operator's provider
    cache -- `TF_PLUGIN_CACHE_DIR` is not safe under concurrent `init`, and a
    cycle that overlapped the bar failed on it. A private cache under the test's
    temporary directory, seeded by COPYING (never linking: tofu writes beside
    what it reads) the providers the roots require from the shared cache when
    one is there, so nothing is downloaded that need not be and nothing is
    written outside tmp_path."""
    private = tmp_path / "plugin-cache"
    private.mkdir(exist_ok=True)
    shared = os.environ.get("TF_PLUGIN_CACHE_DIR")
    if not shared or not Path(shared).is_dir():
        return private
    sources: set[str] = set()
    for r in roots:
        for tf in r.rglob("*.tf"):
            for src in re.findall(r'source\s*=\s*"([^"]+)"', tf.read_text()):
                if src.startswith((".", "/")) or ":" in src:      # a module path or URL
                    continue
                parts = src.split("/")
                if len(parts) == 2:
                    parts = ["registry.opentofu.org", *parts]
                if len(parts) == 3:
                    sources.add("/".join(parts))
    for src in sorted(sources):
        have = Path(shared) / src
        if have.is_dir() and not (private / src).exists():
            shutil.copytree(have, private / src)
    return private


#: The states the root manifest takes for the families released from their own repositories (specification
#: 013, D1): as the tree stands (ranges between releases; exact pins in a release's commit, where CI runs this
#: suite on the pushed tag), and pinned as a release pins them, at the release they are at today and at one
#: no test names. A test that reads those requirements runs in each, so the suite holds on a release's tag
#: before one is cut; what an index holds in such a test comes from the requirement itself (``held_around``),
#: never from a list of versions, since a release pins whatever is then the newest.
FAMILY_STATES = ("as the tree stands", "0.2.1", "0.2.42")

#: a release no requirement of a family takes, and one above every series
NEVER_INSIDE, ABOVE_EVERY_SERIES = "0.0.1", "99.0.0"


def family_manifest(tmp_path: Path, requirements: list[str], state: str) -> Path:
    """The root manifest in one of ``FAMILY_STATES``: the tree's own, or a copy in which every one of
    ``requirements`` (the released-elsewhere extras', as the tree names them) is an exact pin at ``state``."""
    from packaging.requirements import Requirement
    if state == FAMILY_STATES[0]:
        return REPO / "pyproject.toml"
    text = (REPO / "pyproject.toml").read_text()
    for req in sorted(set(requirements)):
        assert f'"{req}"' in text, req
        text = text.replace(f'"{req}"', f'"{Requirement(req).name}=={state}"')
    path = tmp_path / "pyproject.toml"
    path.write_text(text)
    return path


def held_around(requirement: str) -> set[str]:
    """What a stub index holds of one family for a test of ``requirement``: a release below everything, one
    above every series, and, read from the requirement's own specifier, each bound it names, a later release
    of a lower bound's series, and each version it pins exactly. So the newest release inside it is the
    range's newest between releases and the pin itself at a release's commit, whatever version that is."""
    from packaging.requirements import Requirement
    from packaging.version import Version
    held = {NEVER_INSIDE, ABOVE_EVERY_SERIES}
    for spec in Requirement(requirement).specifier:
        held.add(spec.version)
        if spec.operator in (">=", "~=", ">"):
            release = (*Version(spec.version).release, 0, 0)[:3]
            held.add(f"{release[0]}.{release[1]}.{release[2] + 3}")
    return held


def newest_inside(requirement: str) -> str:
    """The newest release of ``held_around(requirement)`` the requirement takes."""
    from packaging.requirements import Requirement
    from packaging.version import Version
    spec = Requirement(requirement).specifier
    return str(max(Version(v) for v in held_around(requirement) if spec.contains(Version(v))))
