# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The provider-neutral terraform root: no root plugin depends on another
provider's root, and the docker root installs without the AWS one.

Three proofs. The import graph: no source file of the docker plugin imports a
module of the AWS family (released from its own repository, spec 007,
whose own suite proves the AWS root imports no other provider's runtime)
or its SDK; the neutral bases in tofu-roots import no provider plugin at
all. The declared dependencies: the docker pyproject names no AWS
package. The install: an environment synced from the lock for the docker
plugin alone holds no package of the AWS family and no boto3, and the
plugin imports, registers and constructs its builders there.

History: stage 120.
"""
from __future__ import annotations

import ast
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parents[1]
PACKAGES = REPO / "packages"

#: every module of the AWS family is under this prefix (its runtime, its OpenTofu root, its state backend)
AWS_FAMILY = "cs_image_system.aws_"
#: the AWS family's SDK
AWS_SDK = ("boto3", "botocore")


def _is_aws(mod: str) -> bool:
    return mod.startswith(AWS_FAMILY) or any(mod == x or mod.startswith(x + ".") for x in AWS_SDK)


def _imports(path: Path) -> set[str]:
    out: set[str] = set()
    for node in ast.walk(ast.parse(path.read_text())):
        if isinstance(node, ast.ImportFrom) and node.module:
            out.add(node.module)
        elif isinstance(node, ast.Import):
            out.update(a.name for a in node.names)
    return out


def _sources(package: str) -> list[Path]:
    return sorted((PACKAGES / package / "src").rglob("*.py"))


def test_the_docker_root_imports_nothing_of_aws():
    hits = [f"{f.relative_to(REPO)}: {mod}" for f in _sources("docker-plugin") for mod in _imports(f) if _is_aws(mod)]
    assert hits == []


def test_the_neutral_bases_import_no_provider_plugin():
    docker = {"cs_image_system.docker"}
    hits = [f"{f.name}: {m}" for f in _sources("tofu-roots")
            for m in _imports(f) if _is_aws(m) or any(m == x or m.startswith(x + ".") for x in docker)]
    assert hits == []


NEUTRAL_BASES = ("TofuInstanceBuilderBase", "TofuStorageBuilderBase",
                 "TofuInstanceBuilderModelBase", "TofuStorageBuilderModelBase")


def _root_text(package: str) -> str:
    sources = _sources(package)
    assert sources, f"no sources under packages/{package}/src"
    return "\n".join(f.read_text() for f in sources)


def test_every_root_subclasses_the_neutral_bases():
    """The docker root (the root that stays) builds every one of its
    builders and models on the four neutral bases."""
    text = _root_text("docker-plugin")
    for base in NEUTRAL_BASES:
        assert re.search(rf"\(\s*{base}\b", text), base
    assert "class TofuDockerInstanceBuilder(TofuInstanceBuilderBase[" in text


@pytest.mark.parametrize("package", ["docker-plugin"])
def test_the_docker_pyproject_names_no_aws_package(package: str):
    deps = tomllib.loads((PACKAGES / package / "pyproject.toml").read_text())["project"]["dependencies"]
    assert not [d for d in deps if "aws-tofu-ebs-instance" in d or "aws-runtime" in d or d.startswith("boto")], deps


def _registers_the_tofu_version_checker(module: str, initializer: str = "initialize") -> None:
    from cs_image_system.tofu_roots.tofu_instance_builder import TofuVersionChecker
    md = getattr(__import__(module, fromlist=[initializer]), initializer)()
    assert any(TofuVersionChecker in classes for classes in md.services.values()), module


def test_every_root_plugin_registers_the_tofu_version_checker():
    _registers_the_tofu_version_checker("cs_image_system.docker.plugin", "initialize_instances")


# that the registry takes the one checker from the two roots as one
# registration is proved in tests/test_registration_namespaces.py
# (test_the_same_class_under_two_namespaces_is_one_registration)


_ISOLATION = """
import importlib.metadata, importlib.util, sys
for absent in ("boto3", "botocore"):
    assert importlib.util.find_spec(absent) is None, absent + " is installed"
family = sorted(d.metadata["Name"] for d in importlib.metadata.distributions()
                if (d.metadata["Name"] or "").startswith("cs-image-system-aws-"))
assert not family, family
from cs_image_system.docker.plugin import initialize_instances, initialize_storage
from cs_image_system.tofu_roots.tofu_instance_builder import TofuInstanceBuilderBase, TofuVersionChecker
from cs_image_system.tofu_roots.tofu_storage_builder import TofuStorageBuilderBase
seen = set()
for md in (initialize_instances(), initialize_storage()):
    for classes in md.services.values():
        seen.update(classes)
    for model, builder in md.builders_for_models.items():
        assert issubclass(builder, (TofuInstanceBuilderBase, TofuStorageBuilderBase)), builder
assert TofuVersionChecker in seen
assert not any(m.startswith("cs_image_system.aws_") for m in sys.modules), \\
    sorted(m for m in sys.modules if "aws" in m)
print("isolated: ok")
"""


def test_the_docker_root_installs_and_registers_without_the_aws_root(tmp_path: Path):
    """An environment synced from the lock for the docker plugin alone (about
    half a minute from the cache): no package of the AWS family, no boto3;
    the plugin imports, registers and builds on the neutral bases."""
    env = {**os.environ, "UV_PROJECT_ENVIRONMENT": str(tmp_path / "venv")}
    sync = subprocess.run(["uv", "sync", "--frozen", "--no-dev", "--package", "cs-image-system-docker-plugin"],
                          cwd=REPO, env=env, capture_output=True, text=True)
    assert sync.returncode == 0, sync.stderr[-2000:]
    python = tmp_path / "venv" / ("Scripts/python.exe" if sys.platform == "win32" else "bin/python")
    run = subprocess.run([str(python), "-c", _ISOLATION], cwd=tmp_path, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout[-1000:] + run.stderr[-3000:]
    assert "isolated: ok" in run.stdout
