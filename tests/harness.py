# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""Shared harness for the tests that run the meta-workflow with every
provider installed.

Every such test runs the real pipeline over a private COPY of the frozen
fixture (``tests/fixtures/config``: owned by the tests, never a
live configuration) with all external touchpoints stubbed:

* no cloud: AWS networking discovery and vendor-AMI queries are
  replaced; nothing in these tests can read or write AWS;
* no tools: ``ExecutableModel.execute`` is journaled, never run;
* deterministic: the run timestamp and ``USER`` are pinned, so command
  lists never depend on the developer's shell.

The harness is a composition. What names no provider is the published test
kit (``cs_image_system.system.testing``), which a provider's own suite uses
directly. What stands in for a provider is that provider's own stub
function where its package ships one (docker, the terraform roots library);
the stubs for AWS are kept here, beside the frozen fixture that declares
all of them. The fixture's identity is the POSIX identity plugin's, which
reaches no service and needs no stub.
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
    command_lines,
    drive_lifecycles,
    load_context,
    module_path,
    modules_beside,
    modules_inside,
    os_type_for_family,
    passing_session,
    tree,
)
from cs_image_system.tofu_roots import testing as roots_testing

__all__ = [
    "DOCKER_DIGEST",
    "FIXED_CHECKED_AT",
    "FIXED_NOW",
    "FIXED_RUN_ID",
    "FIXED_TIMESTAMP",
    "FIXTURE_CONFIG",
    "REPO",
    "VENDOR_AMI",
    "VPCS",
    "BareRun",
    "FixtureRun",
    "bare_run",
    "cli_context",
    "command_lines",
    "copy_config",
    "docker_binary",
    "drive_lifecycles",
    "load_context",
    "module_path",
    "modules_beside",
    "modules_inside",
    "os_type_for_family",
    "plain",
    "record_network_facts",
    "stub_environment",
    "tool",
    "tree",
]

REPO = Path(__file__).resolve().parents[1]
FIXTURE_CONFIG = REPO / "tests" / "fixtures" / "config"     # frozen; the live tree is elsewhere

VPCS = ["vpc-0c78d0d63b7a100df", "vpc-0381e9f82c9ae68e7", "default"]
VENDOR_AMI = "ami-0feedfacecafebeef"
# what the fixture's docker runtime (docker-fixture) "pulls" -- a digest reference no registry holds
DOCKER_DIGEST = docker_testing.DIGEST


class _AnySecurityGroups(dict):
    """Stubbed account SG map: membership always true. Which security groups
    exist is a live-account fact; the fixture's configured ids are data, not
    values these tests should restate."""
    def __contains__(self, key: object) -> bool:
        return True


def copy_config(tmp_path: Path, name: str = "config") -> Path:
    """A private copy of the frozen fixture (without any generated output).
    The transient apply_* flags are normalized to false -- a live run's
    TEMP flag flip must never leak into tests (found live, when the fixture
    was still the live tree); tests that want a flag on set ``ctx.config``
    (and the file, for apply-check) themselves. Copies start non-ephemeral
    (rule 58) and tests that want it declare it."""
    dst = kit.copy_fixture(FIXTURE_CONFIG, tmp_path, name)
    # The suite's instance subjects (test, test2, container-test) are declared in
    # the fixture itself; nothing is injected here.
    # The one meta-state file a copy starts with: the network
    # facts record a real run would have written, saying exactly what the
    # harness's cloud stubs answer, so an offline load adopts the same
    # networks the stubs used to resolve at load and the emission stays put.
    record_network_facts(dst)
    return dst


def record_network_facts(root: Path, checked_at: str = FIXED_CHECKED_AT) -> Path:
    """Write ``<root>/meta-state/runtime-facts.yaml`` for the tree under
    ``root``, derived from its own ``cfg/*.yml`` (the ids are the tree's
    data, not literals restated here): every aws runtime's declared
    network (a `default` recorded as the literal ``default``, what the
    harness's stubs answer as the account's default), its declared subnet
    ids and its declared security groups -- as if a real run had
    checked them. The path is returned."""
    import yaml as _yaml

    from cs_image_system.contract.constants import OOPS_DEFAULTS
    runtimes: dict[str, dict] = {}
    for p in sorted((root / "cfg").glob("*.y*ml")):
        doc = _yaml.safe_load(p.read_text()) or {}
        for r in (doc.get("runtime_builders") or []) if isinstance(doc, dict) else []:
            if not isinstance(r, dict) or r.get("type") != "aws" or not r.get("name"):
                continue
            net = r.get("networking") or {}
            network = net.get("network")
            facts: dict = {"network": "default" if network in OOPS_DEFAULTS else str(network),
                           "subnets": [str(s.get("subnet_id")) for s in net.get("subnets") or []],
                           "security_groups": [str(sg) for sg in net.get("addl_security_groups") or []]}
            facts["checked_at"] = checked_at
            runtimes[str(r["name"])] = facts
    path = root / "meta-state" / "runtime-facts.yaml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(_yaml.safe_dump({"runtimes": runtimes}, sort_keys=True, default_flow_style=False))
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


def _clouds(monkeypatch, retags: list[tuple[str, dict[str, str]]]) -> None:
    """The AWS stubs."""
    # The cloud discovery stubs: a LOAD never calls them --
    # the copy's meta-state/runtime-facts.yaml (record_network_facts) says
    # what they would answer -- but a real run's `discover` and a test's
    # `validate --online` do, and must get the same answers.
    from cs_image_system.aws_runtime import aws_utils
    monkeypatch.setattr(aws_utils, "get_vpc_map_and_default_vpc_id",
                        lambda session_config: ({v: {"subnets": []} for v in VPCS}, "default",
                                                _AnySecurityGroups()))
    from cs_image_system.aws_runtime.aws_runtime_builders import AwsCloudBuilder
    monkeypatch.setattr(AwsCloudBuilder, "query_provider_image",
                        lambda self, osb: (VENDOR_AMI, "amazon", {}))
    # The read-only state-query hooks would reach AWS: answer "nothing
    # of ours exists" by default. Tests of the query itself re-patch these
    # AFTER constructing their FixtureRun.
    monkeypatch.setattr(AwsCloudBuilder, "query_images", lambda self, series: [])
    # zero-drift-report: post-bake retagging would reach EC2; journal it.
    monkeypatch.setattr(AwsCloudBuilder, "retag_image",
                        lambda self, image_id, tags: retags.append((image_id, dict(tags))) or True)
    # the post-bake suite runs over the session command; the stub
    # answers PASS for every assertion the script carries (tests that need a
    # failing or dead session override this per test)
    monkeypatch.setattr(AwsCloudBuilder, "run_session_command",
                        passing_session(AwsCloudBuilder.run_session_command))


class _NoMachines:
    """An EC2 client that knows no machine: ``describe_instances`` finds
    nothing, and any other call is refused as unreachable (the code asking
    treats it as a provider that could not answer)."""

    def describe_instances(self, **kwargs: Any) -> dict[str, Any]:
        return {"Reservations": []}

    def __getattr__(self, name: str) -> Any:
        raise RuntimeError(f"EC2 is not reachable from the tests ({name})")


def _no_network(monkeypatch) -> None:
    """The lowest seam to AWS's machines, answered in-process, so a call no
    other stub answers never reaches a network (spec 010, R13: six tests
    reached the AWS login endpoint through it). A test's own EC2 fake,
    installed before its run is built, stands."""
    from cs_image_system.aws_runtime import aws_utils
    if getattr(aws_utils.ec2_client, "__module__", "") == aws_utils.__name__:
        monkeypatch.setattr(aws_utils, "ec2_client", lambda session_config: _NoMachines())


def stub_environment(monkeypatch) -> list[str]:
    """Install every stub; returns the command journal.

    The test kit installs the core's stubs (it also holds the installed
    plugins to the contract once, as shipped, before any hook is replaced:
    tests/conftest.py does this at session start for the root suite; a
    package's tests and `tests/golden.py` run without that conftest). Each
    provider's stubs follow: the fixture's docker runtime names a daemon
    that exists nowhere (context csis-fixture-daemon), and its pull, its
    image listing, its retagging and its session are answered by the docker
    package's own stub as the clouds' are answered here, so no test reaches
    a daemon and the golden pins the docker emission."""
    retags: list[tuple[str, dict[str, str]]] = []
    journal = kit.stub_core(monkeypatch, FIXTURE_CONFIG / kit.IDENTITY_FILE, stubs=(
        lambda mp: _clouds(mp, retags),
        lambda mp: docker_testing.stub(mp, retags),
        roots_testing.stub,
        _no_network,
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
