# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The umbrella's extras, and the table that names them.

``uv tool install cs-image-system`` carries no runtime and no image
builder; each provider is an extra, and so is the Packer image builder
(``[packer]``, specification 023). ``cs_image_system.extras`` (the umbrella's one module) is the static table from a
``type:`` word to the extra that installs the plugin registering it,
written out so it answers when the plugin is absent. Three things hold it
honest: the table regenerated from the installed workspace's registry is
the same table for the extras whose plugins are installed here (every
registration carries its namespace): the docker family, built in this
workspace, and the Packer image builder, released from its own repository
and installed in this workspace's environment from the index by
``just init``, so regenerated like ``docker``; and for every extra where every
family is installed (``tests/cloud_starters/test_extras_table.py``);
the starters' ``Justfile`` maps the same words to the same extras in its
``extras`` recipe (the two tables are one); and ``validate`` on a tree
declaring a word whose plugin is not installed prints one configuration
line naming the extra -- proved by validating copies of the frozen
fixture that declare a runtime with ``type: gcloud`` and a state backend
with ``type: s3``: the Google Cloud family (spec 005) and the AWS family
(spec 007) are each released from its own repository and not installed
here (nor is the Okta identity plugin, spec 008); and the frozen fixture
as it is, whose image builders are Packer's, validated with the Packer
image builder left out of the run's discovery, as a bare install holds
none (spec 023).
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
from harness import REPO, copy_config, stub_environment, tool
from typer.testing import CliRunner

from cs_image_system import extras
from cs_image_system.base.registry import UnknownTypeError
from cs_image_system.contract.constants import VCT
from cs_image_system.engine.loader import installed_registry

SKELETON_JUSTFILE = REPO / "docs/examples/_skeleton/Justfile"
#: the extras whose plugins are released from a repository of their own and are not installed in this
#: workspace: their words stay in the table (so a tree that declares them is told which extra to install),
#: kept as each family registers them; nothing installed here can regenerate them, and
#: tests/cloud_starters/test_extras_table.py, which runs with every family layered in, holds them equal
ELSEWHERE = {"aws": "infrastructurebuilder/cs-image-system-aws",
             "gcloud": "infrastructurebuilder/cs-image-system-google-cloud",
             "okta": "infrastructurebuilder/cs-image-system-okta"}
runner = CliRunner()


# ------------------------------------------------------------ the table against the registry

def _installed_words() -> dict[tuple[str, str], str]:
    """What the installed workspace registers under the extras' namespaces,
    by the rule the table states: every ``type:`` word of a builder, its
    model or a state backend; the version checkers and the injected item
    models left out."""
    namespace_to_extra = {ns: extra for extra, namespaces in extras.EXTRAS.items() for ns in namespaces}
    out: dict[tuple[str, str], str] = {}
    for key in installed_registry().registration_keys():
        extra = namespace_to_extra.get(key.namespace)
        if extra is None or not extras.is_type_word_classification(key.classification.value):
            continue
        assert out.get((key.classification.value, key.name), extra) == extra, \
            f"{key.qualified} is registered under two extras"
        out[(key.classification.value, key.name)] = extra
    return out


def test_the_static_table_is_what_the_installed_plugins_register():
    """The table cannot drift: regenerated from the registry, it is equal."""
    regenerated = _installed_words()
    here = {k: extra for k, extra in extras.WORDS.items() if extra not in ELSEWHERE}
    assert regenerated == here, {
        "missing from WORDS": sorted(set(regenerated) - set(here)),
        "stale in WORDS": sorted(set(here) - set(regenerated)),
        "mapped elsewhere": sorted(k for k in regenerated if k in here and here[k] != regenerated[k]),
    }
    for extra in ELSEWHERE:                                   # kept, so an absent family is still named
        assert any(e == extra for e in extras.WORDS.values()), f"the table lost the words of [{extra}]"


def test_every_extras_namespace_is_an_installed_plugin_and_nothing_of_the_core_needs_one():
    namespaces = {k.namespace for k in installed_registry().registration_keys()}
    for extra, members in extras.EXTRAS.items():
        for ns in members:
            if extra in ELSEWHERE:
                assert ns not in namespaces, f"[{extra}] is released from {ELSEWHERE[extra]}, but {ns} is installed here"
            else:
                assert ns in namespaces, f"[{extra}] names {ns}, which no installed plugin registers as"
    # a word the bare install carries is never an extra's
    for key in installed_registry().registration_keys():
        if key.namespace not in {ns for members in extras.EXTRAS.values() for ns in members}:
            assert (key.classification.value, key.name) not in extras.WORDS, key.qualified
    assert list(extras.EXTRAS) == ["aws", "gcloud", "docker", "okta", "packer"] == list(extras.EXTRA_ORDER)


def test_extra_for_reads_the_bare_or_the_qualified_word():
    assert extras.extra_for("runtime_builder_model", "gcloud") == "gcloud"
    assert extras.extra_for("runtime_builder_model", "gcloud-runtime/gcloud") == "gcloud"
    assert extras.extra_for("state_backend_model", "s3") == "aws"
    assert extras.extra_for("group_builder_model", "okta-tf-ro") == "okta"
    assert extras.extra_for("instance_builder_model", "tofu-docker") == "docker"
    assert extras.extra_for("runtime_builder_model", "nonsense") is None
    assert extras.extra_for("os_builder_model", "rhel") is None, "the bare install carries the OS families"
    assert extras.extra_for("version_checker", "tofu") is None, "a checker is never a reason to install an extra"


def test_the_install_line_names_the_extras_in_order():
    assert extras.install_line([]) == "cs-image-system"
    assert extras.install_line(["okta", "aws"], "0.2.0") == "cs-image-system[aws,okta]==0.2.0"
    assert extras.install_line(extras.EXTRA_ORDER) == "cs-image-system[aws,gcloud,docker,okta,packer]"
    assert extras.words_by_extra()["docker"] == ["docker", "tf-docker-volume", "tofu-docker"]
    assert extras.words_by_extra()["packer"] == ["packer", "packer-docker", "packer-ebs", "packer-gce"]


def test_the_message_names_the_extra_or_the_words_that_are_registered():
    line = extras.unknown_type_message("runtime_builder_model", "gcloud", ["aws", "docker"])
    assert line.startswith("runtime type 'gcloud'")
    assert line.endswith(f"uv tool install {extras.INSTALL_OPTIONS} 'cs-image-system[gcloud]=={extras.installed_version()}'")
    assert extras.installed_version()                        # the release the reader has, never an unpinned install
    line = extras.unknown_type_message("state_backend_model", "nonsense", ["local", "s3"])
    assert line.startswith("state backend type 'nonsense'") and "no extra" in line and line.endswith("register local, s3")
    assert extras.unknown_type_message("group_builder_model", "x", []).endswith("register nothing")
    e = UnknownTypeError(VCT.RUNTIME_BUILDER_MODEL, "gcloud", ["docker", "aws"])
    assert str(e) == extras.unknown_type_message("runtime_builder_model", "gcloud", [])
    assert e.registered == ["aws", "docker"] and e.classification is VCT.RUNTIME_BUILDER_MODEL


# ------------------------------------------------------------- the Justfile's copy of the table

def justfile_case_mapping(justfile: Path = SKELETON_JUSTFILE) -> dict[str, str]:
    """word -> extra, parsed from the ``case`` of the ``extras`` recipe:
    one ``a|b|c) aws=aws ;;`` line per extra."""
    body = justfile.read_text()
    recipe = body.split("\nextras:\n", 1)[1].split("\n\n", 1)[0]
    out: dict[str, str] = {}
    for words, extra in re.findall(r"^\s+([a-z0-9|-]+)\)\s+([a-z]+)=\2 ;;$", recipe, flags=re.M):
        for word in words.split("|"):
            assert word not in out, f"the Justfile maps {word} twice"
            out[word] = extra
    assert out, "no case mapping found in the extras recipe"
    return out


def test_the_starters_justfile_maps_the_same_words_to_the_same_extras(tmp_path: Path):
    """The two tables are one: every word of WORDS, whatever its
    classification, maps to the same extra in the Justfile, and the
    Justfile names no word the table does not; run over the complete
    starter, the recipe prints every extra in EXTRA_ORDER."""
    flat: dict[str, str] = {}
    for (_classification, word), extra in extras.WORDS.items():
        assert flat.get(word, extra) == extra, f"{word} maps to two extras across classifications"
        flat[word] = extra
    assert justfile_case_mapping() == flat
    recipe = SKELETON_JUSTFILE.read_text().split("\nextras:\n", 1)[1].split("\n\n", 1)[0]
    assert "executables.yml) continue" in recipe, "the checkers' file is not read"
    assert "[private]\nextras:" in SKELETON_JUSTFILE.read_text()
    tree = tmp_path / "tree"                                               # the recipe's effect, in order
    shutil.copytree(REPO / "docs" / "examples" / "complete", tree)
    shutil.copy2(SKELETON_JUSTFILE, tree / "Justfile")
    done = subprocess.run([tool("just"), "-f", str(tree / "Justfile"), "extras"], capture_output=True, text=True, check=True)
    assert done.stdout.strip() == ",".join(extras.EXTRA_ORDER)


def test_take_and_every_workflow_install_the_umbrella_with_the_trees_extras():
    take = re.split(r"\ntake version[^\n]*:\n", SKELETON_JUSTFILE.read_text(), maxsplit=1)[1]   # the recipe's body, whatever its arguments
    assert 'extras=$(just extras)' in take
    assert '"cs-image-system${extras:+[$extras]}==$version"' in take
    workflows = sorted((REPO / "docs/examples").glob("*/.github/workflows/*.yml"))
    assert len(workflows) == 8, "five ci.yml and three OPA probes"
    for wf in workflows:
        text = wf.read_text()
        installs = text.count('uv tool install $indexes "cs-image-system${extras:+[$extras]}${pin}"')
        assert installs == text.count("extras=$(just extras)") == (3 if wf.name == "ci.yml" else 1), wf
        assert 'uv tool install $indexes "cs-image-system${pin}"' not in text, wf
    setup = (REPO / "docs/examples/_skeleton/CI_SETUP.md").read_text()
    assert "just extras" in setup and re.search(r"cs-image-system\[[a-z,]+\]", setup)      # the guide names the recipe and the install shape
    assert subprocess.run([tool("just"), "-f", str(SKELETON_JUSTFILE), "--show", "extras"], capture_output=True).returncode == 0


# -------------------------------------------------- validate names the extra of an absent plugin

GCLOUD_RUNTIME = """    - name: gcloud-east1
      type: gcloud
      project_id: my-project
      zone: us-east1-b
      region: us-east1
"""
#: the AWS family's state backend, as a tree that keeps another family's state in S3 declares it (spec 007,
#: research R8: the reference's Google Cloud roots keep theirs so)
S3_BACKEND = """  - name: s3-east1
    type: s3
    bucket: my-east1-tfstate-bucket
    key: statefiles/csia/
    region: us-east-1
"""


def _names_only_the_extra(output: str, extra: str) -> bool:
    """The validation's error list (its ` - ` lines) holds one error, and it names the extra installing
    the family (the log above it may quote the same words)."""
    errors = [line for line in output.splitlines() if line.startswith(" - ")]
    return len(errors) == 1 and f"cs-image-system[{extra}]" in errors[0]


@pytest.mark.parametrize(("file", "key", "declared", "extra", "namespace", "left_out"), [
    ("runtime-builders.yml", "runtime_builders", GCLOUD_RUNTIME, "gcloud", "gcloud-runtime", None),
    ("state-backends-3.yml", "state_backends", S3_BACKEND, "aws", "aws-state", None),
    (None, None, None, "packer", "packer", "cs-image-system-packer-plugin"),
], ids=["gcloud", "aws", "packer"])
def test_validate_names_the_missing_extra_in_one_line(tmp_path, monkeypatch, file, key, declared, extra, namespace,
                                                      left_out):
    """A copy of the fixture given a declaration of a family released elsewhere and not installed here (the
    Google Cloud family's runtime; the AWS family's `s3` backend, spec 007's edge case 1), or the fixture as
    it is with the Packer image builder left out of the run's discovery by its distribution name, as a bare
    install holds no image builder (spec 023), fails validation with one error, which names the extra that
    installs it, and no traceback."""
    stub_environment(monkeypatch)
    if left_out is not None:                     # installed here: this run's discovery leaves it out
        from cs_image_system.engine import loader
        usable, unusable = loader._discovery()
        kept = tuple(found for found in usable if found.distribution != left_out)
        assert len(kept) < len(usable), f"{left_out} is not installed here"
        monkeypatch.setattr(loader, "_discovery", lambda: (kept, unusable))
    assert namespace not in {k.namespace for k in installed_registry().registration_keys()}
    assert extra in extras.EXTRAS and namespace in extras.EXTRAS[extra]
    root = copy_config(tmp_path)
    if file is not None:
        path = root / "cfg" / file
        path.write_text(path.read_text().replace(f"{key}:\n", f"{key}:\n" + declared, 1))
    from cs_image_system.system.cli import app
    result = runner.invoke(app, ["--root-dir", str(root), "validate"], catch_exceptions=False, input="")
    assert result.exit_code == 1, result.output
    assert _names_only_the_extra(result.output, extra), result.output
    assert "Traceback" not in result.output and "UnknownTypeError" not in result.output


def test_the_aws_starter_says_which_extra_it_needs_while_the_family_is_absent(tmp_path, monkeypatch):
    """Spec 007, edge case 2: the default starter, `standard-aws`, is still offered with the AWS family
    absent; `init-config` writes its whole tree, and `validate` over it fails with one error, which names
    the extra it needs."""
    from cs_image_system.system.starters import render_sources
    stub_environment(monkeypatch)
    assert "aws-runtime" not in {k.namespace for k in installed_registry().registration_keys()}
    from cs_image_system.system.cli import app
    dest = tmp_path / "tree"
    written = runner.invoke(app, ["init-config", str(dest), "--from", "standard-aws"], catch_exceptions=False)
    assert written.exit_code == 0, written.output
    missing = [rel for rel in render_sources("standard-aws") if not (dest / rel).is_file()]
    assert not missing, missing
    result = runner.invoke(app, ["--root-dir", str(dest), "validate"], catch_exceptions=False, input="")
    assert result.exit_code == 1, result.output
    assert _names_only_the_extra(result.output, "aws"), result.output
    assert "Traceback" not in result.output and "UnknownTypeError" not in result.output


def test_a_word_no_extra_carries_is_unknown_with_the_registered_words_listed(tmp_path, monkeypatch):
    stub_environment(monkeypatch)
    root = copy_config(tmp_path)
    rb = root / "cfg" / "runtime-builders.yml"
    rb.write_text(rb.read_text().replace("      type: docker\n", "      type: nonsense\n", 1))
    from cs_image_system.system.cli import app
    result = runner.invoke(app, ["--root-dir", str(root), "validate"], catch_exceptions=False, input="")
    assert result.exit_code == 1, result.output
    assert "runtime type 'nonsense'" in result.output and "register docker" in result.output
    assert "Validation failed with 1 error(s)." in result.output


@pytest.mark.parametrize(("extra", "names"), [
    ("okta", ("cs-image-system-okta-opa-plugin",)),
    ("aws", ("cs-image-system-aws-runtime-plugin", "cs-image-system-aws-tofu-ebs-instance-plugin",
             "cs-image-system-aws-state-plugin")),
])
def test_a_family_released_elsewhere_is_taken_by_its_series_range(extra: str, names: tuple[str, ...]):
    """Spec 008, FR-007 (the Okta plugin); spec 007, FR-010 (the AWS family's
    three): a family released from its own repository is named by its extra
    and by `all` by the range of its line, never an exact pin a release here
    would move (`tests/test_package_metadata.py` holds that a bump leaves the
    range alone). A release's own commit and tag pin it exactly inside the
    range, at its newest TestPyPI release (specification 013, D1), and the
    commit after the tag puts the range back."""
    import tomllib

    from packaging.requirements import Requirement
    from packaging.specifiers import SpecifierSet
    from packaging.version import Version
    optional = tomllib.loads((REPO / "pyproject.toml").read_text())["project"]["optional-dependencies"]
    for name in names:
        for where in (extra, "all"):
            found = [Requirement(r) for r in optional[where] if Requirement(r).name == name]
            assert len(found) == 1, (where, name, optional[where])
            specs = list(found[0].specifier)
            released_pin = (len(specs) == 1 and specs[0].operator == "=="
                            and Version(specs[0].version) in SpecifierSet(">=0.2,<0.3"))
            assert str(found[0].specifier) == "<0.3,>=0.2" or released_pin, (where, name, optional[where])
