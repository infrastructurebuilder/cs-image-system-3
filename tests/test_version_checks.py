# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The version checks `validate` and every run make on the declared tools.

A checker is found by the executable's name, then its type, then the
generic default; the binary must exist and its version meet the
requirement; `validate` says once what it checked, and a provider without
an executable is information, never a warning apiece. The fixture declares
a checked requirement for every tool it names.

The core's lookup rule is proven on the docker family's checker and the
core's own (specification 007). The cases marked AWS-only prove the AWS
family's own checker of `aws-cli`, and go to the AWS family's repository.

history: bundle II item 5, III item 1.
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml
from harness import FIXTURE_CONFIG

CANNED = {
    # name, type, canned output, satisfied requirement, the version read
    "packer": ("packer", "1789674564,,version,1.14.3", ">=1.14, <1.15", "1.14.3"),
    "open-tofu-1": ("tofu", '{"terraform_version": "1.12.6", "platform": "darwin_amd64", "provider_selections": {}}', ">1,<2", "1.12.6"),
    "ansible-playbook": ("executable", "ansible-playbook [core 2.21.3]\n  config file = None", ">=2.16", "2.21.3"),
    "bash": ("executable", "GNU bash, version 5.3.15(1)-release (x86_64-apple-darwin23.6.0)", ">=5", "5.3.15"),
    "docker": ("executable", "Docker version 29.4.0, build 9d7ad9f", ">=24", "29.4.0"),
    "yq": ("executable", "yq (https://github.com/mikefarah/yq/) version v4.53.6", ">=4.5", "4.53.6"),
    "jq": ("executable", "jq-1.8.2", ">=1.7", "1.8.2"),
}
#: the AWS family's own tool, read by its own checker (AWS-only, specification 007; T040 carries it)
AWS_CANNED = {
    "aws-cli": ("executable", "aws-cli/2.36.33 Python/3.14.7 Darwin/24.6.0 source/x86_64", ">=2.32", "2.36.33"),
}


@pytest.fixture
def plugins():
    """The installed plugins in a registry of the test's own: where a
    checker is looked up, as a run looks it up in ``ctx.reg``."""
    from cs_image_system.engine.loader import installed_registry
    return installed_registry()


def _fake(tmp_path: Path, name: str, output: str) -> str:
    script = tmp_path / f"fake-{name}"
    body = "\n".join(output.splitlines())
    script.write_text("#!/bin/sh\ncat <<'CSIS_EOF'\n" + body + "\nCSIS_EOF\n")
    script.chmod(0o755)
    return str(script)


def _checker(plugins, name: str, type_: str) -> str:
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.engine.commands.validate import version_checker_for
    found = version_checker_for(ExecutableModel(name=name, type_=type_), plugins)
    assert found is not None, name
    return found.__name__


def test_a_checker_is_found_by_name_then_type_then_the_generic_default(plugins):
    found = {name: _checker(plugins, name, type_)
             for name, type_ in (("packer", "executable"), ("packer-1.9.4", "packer"), ("open-tofu-1", "tofu"),
                                 ("ansible-playbook", "executable"),
                                 ("bash", "executable"), ("jq", "executable"), ("docker", "executable"))}
    assert found == {"packer": "PackerVersionChecker", "packer-1.9.4": "PackerVersionChecker",
                     "open-tofu-1": "TofuVersionChecker",
                     "ansible-playbook": "AnsibleVersionChecker",
                     "bash": "BashVersionChecker", "jq": "GenericVersionChecker", "docker": "DockerCLIVersionChecker"}


# AWS-only (specification 007): the AWS family's own checker of `aws-cli`, found by the tool's name; T040
# carries it. The core rule (a name's own checker before the generic default) is proven above on docker's.
def test_the_aws_cli_is_found_by_name_before_the_generic_default(plugins):
    assert _checker(plugins, "aws-cli", "executable") == "AwsCLIVersionChecker"


def _reads_and_judges(plugins, tmp_path: Path, name: str, canned: tuple[str, str, str, str]) -> None:
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.engine.commands.validate import check_single_version
    type_, output, requirement, version = canned
    binary = _fake(tmp_path, name, output)
    checked: list[str] = []
    assert check_single_version(ExecutableModel(name=name, type_=type_, binary=binary, version=requirement), plugins, checked=checked) == []
    assert checked == [f"{name} {version} ok ({requirement})"]
    (error,) = check_single_version(ExecutableModel(name=name, type_=type_, binary=binary, version=f">{version}"), plugins)
    assert f"{name} {version}" in str(error) and f">{version}" in str(error)


@pytest.mark.parametrize("name", sorted(CANNED))
def test_each_checker_reads_its_tools_version_and_judges_the_requirement(plugins, tmp_path, name):
    _reads_and_judges(plugins, tmp_path, name, CANNED[name])


# AWS-only (specification 007): the AWS family's own checker reads `aws-cli`'s version; T040 carries it.
@pytest.mark.parametrize("name", sorted(AWS_CANNED))
def test_the_aws_checker_reads_its_tools_version_and_judges_the_requirement(plugins, tmp_path, name):
    _reads_and_judges(plugins, tmp_path, name, AWS_CANNED[name])


def test_a_missing_binary_an_unparsable_version_and_no_requirement(plugins, tmp_path, caplog):
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.engine.commands.validate import check_single_version
    (error,) = check_single_version(ExecutableModel(name="docker", type_="executable", binary="/nowhere/docker", version=">=24"), plugins)
    assert "/nowhere/docker" in str(error) and "executables.yml" in str(error)
    assert str(error).endswith("section 1.2)")                       # its remedy: where each tool comes from
    (error,) = check_single_version(ExecutableModel(name="jq", type_="executable", binary=_fake(tmp_path, "jq", "no numbers here"), version=">=1.7"), plugins)
    assert "jq" in str(error) and "version" in str(error)
    checked: list[str] = []
    caplog.clear()                                                    # the two refusals above logged their errors
    with caplog.at_level(logging.DEBUG):
        assert check_single_version(ExecutableModel(name="bash", type_="executable", binary=_fake(tmp_path, "bash", "GNU bash, version 5.3.15(1)-release")), plugins, checked=checked) == []
    assert checked == ["bash 5.3.15 (no requirement)"]
    assert not [r for r in caplog.records if r.levelno >= logging.WARNING]


def test_the_fixture_declares_a_checked_requirement_for_every_tool(plugins):
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.engine.commands.validate import version_checker_for
    entries = yaml.safe_load((FIXTURE_CONFIG / "cfg" / "executables.yml").read_text())["executables"]
    tools = ["aws-cli", "packer", "ansible-playbook", "bash", "docker", "open-tofu-1", "yq", "jq"]
    assert [e["name"] for e in entries if e["name"] in tools] == tools
    for e in entries:
        assert e.get("version"), f"{e['name']} declares no requirement"
        checker = version_checker_for(ExecutableModel(name=e["name"], type_=e.get("type", "executable")), plugins)
        assert checker is not None, e["name"]
    assert not [e for e in entries if e["name"] == "packer-1.9.4"]
    referenced = set()
    for path in (FIXTURE_CONFIG / "cfg").glob("*-builders.yml"):
        referenced |= set(re.findall(r"^\s+executable: ([\w.-]+)", path.read_text(), flags=re.M))
    assert referenced <= {e["name"] for e in entries}, referenced



def test_a_qualified_type_no_plugin_registers_a_checker_under_is_refused_naming_the_registered_form(plugins, tmp_path):
    """Specification 011, FR-006: the base plugin is the engine's, so its generic checker is `engine/executable`.
    The old form, `base/executable`, names nothing: it fails validation for that tool, and the line carries the
    form the bare word is registered under and the bare word. No alias is kept. A bare word keeps today's rule."""
    from cs_image_system.base.models.executable import ExecutableModel
    from cs_image_system.engine.commands.validate import check_single_version, version_checker_for
    jq = _fake(tmp_path, "jq", "jq-1.8.2")
    assert version_checker_for(ExecutableModel(name="jq", type_="engine/executable"), plugins) is not None
    assert check_single_version(ExecutableModel(name="jq", type_="engine/executable", binary=jq, version=">=1.7"),
                                plugins) == []
    (error,) = check_single_version(ExecutableModel(name="jq", type_="base/executable", binary=jq, version=">=1.7"),
                                    plugins)
    assert "base/executable" in str(error) and "engine/executable" in str(error)
    assert "jq" in str(error) and "'executable'" in str(error)
    assert check_single_version(ExecutableModel(name="jq", type_="executable", binary=jq, version=">=1.7"), plugins) == []
    (nobody,) = check_single_version(ExecutableModel(name="jq", type_="nobody/no-such-checker", binary=jq), plugins)
    assert "nobody/no-such-checker" in str(nobody) and "no-such-checker" in str(nobody)
    # a tool with a checker of its own is refused the same, and so is one whose binary is absent: the form is
    # judged before the name and the binary
    bash = _fake(tmp_path, "bash", "GNU bash, version 5.3.15(1)-release")
    (own,) = check_single_version(ExecutableModel(name="bash", type_="base/executable", binary=bash), plugins)
    assert "engine/executable" in str(own)
    (absent,) = check_single_version(ExecutableModel(name="jq", type_="base/executable", binary="/nowhere/jq"), plugins)
    assert "engine/executable" in str(absent)

def test_validate_says_what_it_cannot_check_once_as_information(caplog):
    """A provider without an executable is information, not a warning apiece
    (the tools themselves are version-checked)."""
    from cs_image_system.engine.commands.validate import check_existence_of_executable
    unspecified: list[str] = []
    with caplog.at_level(logging.DEBUG):
        providers = {"aws-east2-runtime": SimpleNamespace(model=SimpleNamespace(executable=None), type_="aws")}
        assert check_existence_of_executable({}, providers, unspecified=unspecified) == []   # type: ignore[arg-type]
    assert unspecified == ["aws-east2-runtime (aws)"]
    assert not [r.getMessage() for r in caplog.records if r.levelno >= logging.WARNING]
