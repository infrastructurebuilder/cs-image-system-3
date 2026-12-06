# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The words of OOPS_DEFAULTS -- ``default``, ``self``, ``none``, the
empty string and null -- mean "not set" wherever a value is read, so nothing
may be NAMED after one. Held three ways: where each configuration file is
read (the file, the entry and the word named), by every model class when it
is built (the backstop for objects made in code), and at the two kinds of
reference that would otherwise have read a written ``none`` as "use the
default" (a foreign key, a state backend). The fields that give ``none`` a
meaning of their own test for it by name and are held here too.
"""
from __future__ import annotations

import dataclasses
from pathlib import Path
from typing import Any

import pytest
import yaml

from cs_image_system.contract.constants import NONE, OOPS_DEFAULTS
from cs_image_system.engine.reserved_names import (
    ReservedNameError,
    is_reserved,
    refuse_reserved_names,
    reserved_name_problems,
)
from tests.harness import (
    DOCKER,
    DOCKER_BASE,
    DOCKER_IMAGE_BUILDER,
    DOCKER_INSTANCE,
    DOCKER_INSTANCE_BUILDER,
    DOCKER_STORAGE_BUILDER,
    FIXTURE_CONFIG,
    copy_config,
    load_context,
    stub_environment,
)


def _variants(word: str | None) -> list[str | None]:
    if word is None:
        return [None]
    if word == "":
        return ["", "   "]
    return [word, word.upper(), word.capitalize(), f"  {word} "]


VARIANTS = [v for w in OOPS_DEFAULTS for v in _variants(w)]
WORDS = [w for w in OOPS_DEFAULTS if w]          # the non-empty words, for the slow tests


def _edit_yaml(path: Path, fn) -> None:
    data = yaml.safe_load(path.read_text())
    fn(data)
    path.write_text(yaml.safe_dump(data, sort_keys=False))


# ------------------------------------------------------------- (e) the list itself

def test_the_reserved_words_are_all_still_there():
    """Losing a word would make it nameable again, silently."""
    assert {"default", "self", "none", "", None} <= set(OOPS_DEFAULTS)
    assert NONE == "none"


# ------------------------------------------------------- the read-time refusal, unit

@pytest.mark.parametrize("value", VARIANTS, ids=repr)
def test_a_reserved_name_is_found_at_any_depth_and_named_with_its_place(value):
    doc = {"images": [{"name": "fine", "runtimes": [{"name": value}]}]}
    assert is_reserved(value)
    problems = reserved_name_problems(doc, "images/x.yaml")
    assert problems == [f"images/x.yaml: images[0].runtimes[0].name: a name may not be "
                        f"{'empty (null)' if value is None else 'empty' if not value.strip() else repr(value)}"]


@pytest.mark.parametrize("value", VARIANTS, ids=repr)
def test_a_reserved_alias_is_refused_in_a_list_and_alone(value):
    listed = reserved_name_problems({"groups": [{"name": "g", "aliases": ["ok", value]}]}, "f")
    assert len(listed) == 1 and listed[0].startswith("f: groups[0].aliases[1]:")
    if isinstance(value, str):
        alone = reserved_name_problems({"groups": [{"name": "g", "aliases": value}]}, "f")
        assert len(alone) == 1 and "groups[0].aliases[0]" in alone[0]


def test_ordinary_names_numbers_and_words_inside_a_name_pass():
    doc = {"x": [{"name": "nonesuch"}, {"name": "default-vpc"}, {"name": "my-self"}, {"name": 5},
                 {"name": "ok", "aliases": ["none-of-these", "selfish"]}]}
    assert reserved_name_problems(doc, "f") == []
    refuse_reserved_names(doc, "f")                     # raises nothing


def test_every_problem_in_a_file_is_reported_at_once_with_the_reason():
    doc = {"storages": [{"name": "none"}, {"name": "ok", "aliases": ["self"]}, {"name": None}]}
    with pytest.raises(ReservedNameError) as e:
        refuse_reserved_names(doc, "storages/s.yaml")
    text = str(e.value)
    assert "storages[0].name:" in text and "'none'" in text
    assert "storages[1].aliases[0]:" in text and "'self'" in text
    assert "storages[2].name:" in text and "empty (null)" in text
    assert '"not set"' in text


def test_no_tree_the_system_ships_or_tests_names_anything_after_a_reserved_word():
    """The frozen fixture and the three starters: the rule changes nothing that loads today."""
    roots = [FIXTURE_CONFIG, *sorted((FIXTURE_CONFIG.parents[2] / "docs" / "examples").iterdir())]
    seen = 0
    for root in roots:
        for sub in ("cfg", "groups", "storages", "images", "instances"):
            for f in sorted((root / sub).glob("*.y*ml")) if (root / sub).is_dir() else []:
                assert reserved_name_problems(yaml.safe_load(f.read_text()), str(f)) == []
                seen += 1
    assert seen > 40


# ------------------------------------------- (b) the read-time refusal, through a load

# one declaration of every kind: (file under the tree, its list, the entry renamed: the first when None). The
# provider entries are the docker family's (spec 007), in the files that stay when the AWS family leaves.
KINDS = [
    ("cfg/executables.yml", "executables", None),
    ("cfg/group-builders.yml", "group_builders", None),
    ("cfg/group-builders.yml", "user_builders", None),
    ("cfg/image-builders.yml", "image_builders", DOCKER_IMAGE_BUILDER),
    ("cfg/instance-builders.yml", "instance_builders", DOCKER_INSTANCE_BUILDER),
    ("cfg/mod-builders.yml", "mod_builders", None),
    ("cfg/os-builders.yml", "os_builders", DOCKER_BASE),
    ("cfg/runtime-builders.yml", "runtime_builders", DOCKER),
    ("cfg/state-backends-3.yml", "state_backends", None),
    ("cfg/storage-builders.yml", "storage_builders", DOCKER_STORAGE_BUILDER),
    ("groups/group-tcmet.yaml", "groups", None),
    ("groups/users.yaml", "users", None),
    ("storages/container.yaml", "storages", None),
    ("images/image5.yaml", "images", None),
    ("instances/instances.yaml", "instances", DOCKER_INSTANCE),
]


def _index(path: Path, key: str, name: str | None) -> int:
    """Where the entry named ``name`` stands in the file's list (the first when None)."""
    if name is None:
        return 0
    return next(i for i, e in enumerate(yaml.safe_load(path.read_text())[key]) if e["name"] == name)


def _load_refused(root: Path, monkeypatch) -> str:
    stub_environment(monkeypatch)
    with pytest.raises(ReservedNameError) as e:
        load_context(root)
    return str(e.value)


@pytest.mark.parametrize("rel,key,name", KINDS, ids=[k for _, k, _ in KINDS])
def test_an_item_of_any_kind_named_none_is_refused_where_its_file_is_read(rel, key, name, tmp_path, monkeypatch):
    root = copy_config(tmp_path)
    i = _index(root / rel, key, name)
    _edit_yaml(root / rel, lambda d: d[key][i].__setitem__("name", "none"))
    text = _load_refused(root, monkeypatch)
    assert rel.split("/")[-1] in text and f"{key}[{i}].name:" in text and "'none'" in text, text


@pytest.mark.parametrize("word", WORDS)
def test_every_word_is_refused_as_a_name_and_as_an_alias_through_a_load(word, tmp_path, monkeypatch):
    root = copy_config(tmp_path / "name")
    _edit_yaml(root / "storages" / "container.yaml", lambda d: d["storages"][0].__setitem__("name", word.upper()))
    assert f"storages[0].name: a name may not be '{word.upper()}'" in _load_refused(root, monkeypatch)
    root = copy_config(tmp_path / "alias")
    _edit_yaml(root / "groups" / "group-tcmet.yaml", lambda d: d["groups"][0].__setitem__("aliases", [word]))
    assert f"groups[0].aliases[0]: an alias may not be '{word}'" in _load_refused(root, monkeypatch)


def test_an_overlay_naming_an_item_none_is_refused(tmp_path, monkeypatch):
    from cs_image_system.engine.config_loader import load_overlay
    overlay = tmp_path / "overlay.yaml"
    overlay.write_text(yaml.safe_dump({"instances": [{"name": "none", "image": "x"}]}))
    with pytest.raises(ReservedNameError, match=r"instances\[0\]\.name: a name may not be 'none'"):
        load_overlay(overlay)


# ---------------------------------------- (a) every model class, the backstop in code

#: the AWS family's packages, whose model classes the AWS-only case counts (spec 007)
AWS_MODULES = ("cs_image_system.aws_runtime", "cs_image_system.aws_tofu_ebs_instance_plugin",
               "cs_image_system.aws_state_plugin")


def _loaded_models(ctx) -> dict[type, Any]:
    seen: dict[type, Any] = {}
    for instances in ctx.reg.instances.values():
        for inst in instances.values():
            model = getattr(inst, "model", inst)
            if dataclasses.is_dataclass(model) and hasattr(model, "name"):
                seen.setdefault(type(model), model)
    return seen


def test_every_named_model_class_refuses_every_word_as_a_name_and_an_alias(monkeypatch):
    """The classes are the ones the frozen fixture loads, taken from the
    registry, so a new model the fixture declares is covered without editing
    this test. A class whose name is DERIVED when left at its default (an
    image's per-runtime subconfig takes its image builder's name) passes if
    the name it ends with is not reserved."""
    stub_environment(monkeypatch)
    ctx = load_context(FIXTURE_CONFIG)
    models = _loaded_models(ctx)
    # a plugin may load its own subclass of a core item model (an identity
    # plugin's user with its profile fields): the base class's name counts
    names = {base.__name__ for cls in models for base in cls.__mro__}
    assert {"Group", "User", "Storage", "Image", "Instance"} <= names, names
    # 31 when this was written; 28 once the Okta builders left (spec 008); 22 with the AWS family's own classes
    # apart (spec 007), which the AWS-only case below counts
    ours = {cls: model for cls, model in models.items() if not cls.__module__.startswith(AWS_MODULES)}
    assert len(ours) >= 22, sorted(cls.__name__ for cls in ours)
    assert _accepted(ours) == []


# AWS-only (specification 007): the AWS family's own model classes (its runtime, its image and instance
# builders, its storages, its s3 backend) refuse every word too; T040 carries it.
def test_every_aws_model_class_refuses_every_word_as_a_name_and_an_alias(monkeypatch):
    stub_environment(monkeypatch)
    models = _loaded_models(load_context(FIXTURE_CONFIG))
    aws = {cls: model for cls, model in models.items() if cls.__module__.startswith(AWS_MODULES)}
    assert len(models) >= 28 and len(aws) >= 6, sorted(cls.__name__ for cls in aws)
    assert _accepted(aws) == []


def _accepted(models: dict[type, Any]) -> list[str]:
    """Every reserved word one of ``models``' classes takes as a name or an alias."""
    accepted: list[str] = []
    for cls, model in models.items():
        for value in VARIANTS:
            try:
                built = dataclasses.replace(model, name=value)
            except Exception:
                pass                                     # refused
            else:
                if is_reserved(built.name):
                    accepted.append(f"{cls.__name__} name={value!r} -> {built.name!r}")
            if not isinstance(value, str):
                continue
            try:
                built = dataclasses.replace(model, aliases={value})
            except Exception:
                pass
            else:
                accepted.append(f"{cls.__name__} alias={value!r}")
    return accepted


# --------------------- (c) a reference written `none` names nothing, and is refused

def _validation_errors(root: Path, monkeypatch) -> list[str]:
    """Every validation error, the registered validators' included: the
    state-location check is a hook plugin's, so `validate_only` (which
    loads the hook plugins) is the whole of what `validate` says."""
    from cs_image_system.engine.commands.run_lifecycles import validate_only
    stub_environment(monkeypatch)
    return [str(e) for e in validate_only(load_context(root))]


def test_a_foreign_key_written_none_is_refused_and_default_still_resolves(tmp_path, monkeypatch):
    """A foreign key resolves its default by equality with the field's own, so
    `none` was never the default; with the word in OOPS_DEFAULTS it must still
    be recorded as naming nothing rather than slip through as unset."""
    for word in ("none", "default"):
        root = copy_config(tmp_path / word)
        _edit_yaml(root / "instances" / "instances.yaml", lambda d, word=word: next(   # the docker container (spec 007)
            i for i in d["instances"] if i["name"] == DOCKER_INSTANCE).__setitem__("image", word))
        errors = [e for e in _validation_errors(root, monkeypatch) if "field 'image'" in e]
        if word == "none":
            assert len(errors) == 1 and "names 'none'" in errors[0], errors
            assert "`default`" in errors[0]
        else:
            assert errors == []


def test_a_state_backend_written_none_is_refused_not_put_on_the_default(tmp_path, monkeypatch):
    """`none` would read as unset in the backend chain, which would put the
    root's state on the DEFAULT backend -- the opposite of what it says."""
    root = copy_config(tmp_path)
    # a terraform root's builder that binds a backend by name (the POSIX group builder emits no root): the docker
    # volume's root (spec 007)
    _edit_yaml(root / "cfg" / "storage-builders.yml", lambda d: next(
        b for b in d["storage_builders"] if b["name"] == DOCKER_STORAGE_BUILDER).__setitem__("state_configuration", "none"))
    errors = [e for e in _validation_errors(root, monkeypatch) if "state backend 'none'" in e]
    assert len(errors) == 1 and "'no state backend'" in errors[0] and "`local`" in errors[0], errors


# ------------------------- (d) the fields that give `none` a meaning keep it, by name

@pytest.mark.parametrize("family", ["dnf", "apt"])
def test_the_update_policy_none_means_no_updates_by_name(family):
    """`update: {policy: none}` is a policy, read by name -- not "unset",
    which would be a different policy (`full` under `auto_update`)."""
    import types

    from cs_image_system.base.models.update_policy import POLICY_NONE, UpdatePolicy
    from cs_image_system.default_os_plugin.apt_type import AptOsBuilderModel
    from cs_image_system.default_os_plugin.dnf_type import DnfOsBuilderModel
    none = UpdatePolicy.from_config({"policy": "none"}, auto_update=True)
    assert none.policy == POLICY_NONE == NONE and none.validate("x") == []
    model = {"dnf": DnfOsBuilderModel, "apt": AptOsBuilderModel}[family]
    stub = types.SimpleNamespace(repo_setup_commands=lambda: [])
    assert model.commands_for_policy(stub, none) == []                                  # type: ignore[arg-type]
    assert model.commands_for_policy(stub, UpdatePolicy.from_config({"policy": "full"})) != []  # type: ignore[arg-type]


def test_only_none_is_an_explicitly_empty_bake_surface(tmp_path, monkeypatch):
    """`--only none` means "bake nothing", read by name -- not "no filter",
    which would bake everything that is due."""
    from tests.harness import FixtureRun
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        assert run.run(["instance-image"], apply=False, only=["none"]).ok
        assert run.ctx.only_images == set()
    finally:
        run.restore_cwd()

# ------------------- step 6: the `config:` key guard, switched on as written

def test_every_word_of_the_guard_is_refused_as_a_document_config_key():
    from cs_image_system.contract.constants import INVALID_CONFIG_KEYS
    from cs_image_system.engine.reserved_names import invalid_config_key_problems
    for word in INVALID_CONFIG_KEYS:
        for key in {word, word.upper(), f" {word} "}:
            problems = invalid_config_key_problems({"config": {key: 1, "ordinary": 2}}, "cfg/_config.yml")
            assert len(problems) == 1 and problems[0].startswith(f"cfg/_config.yml: config.{key}:") and "`config:` key" in problems[0], (key, problems)
    assert invalid_config_key_problems({"config": {"module_source_base": "x", "selfish": 1}}, "f") == []
    assert invalid_config_key_problems({"runtime_builders": []}, "f") == []           # no config: nothing to check
    problems = invalid_config_key_problems({"config": ["a"]}, "f")
    assert len(problems) == 1 and problems[0].startswith("f: config:") and "got list" in problems[0]


def test_a_config_key_from_the_guard_is_refused_where_its_file_is_read(tmp_path, monkeypatch):
    from cs_image_system.engine.reserved_names import InvalidConfigKeyError
    root = copy_config(tmp_path)
    _edit_yaml(root / "cfg" / "_config.yml", lambda d: d["config"].__setitem__("runtime", "x"))
    stub_environment(monkeypatch)
    with pytest.raises(InvalidConfigKeyError, match=r"_config\.yml: config\.runtime: 'runtime' may not be"):
        load_context(root)


def test_an_overlay_config_key_from_the_guard_is_refused(tmp_path):
    from cs_image_system.engine.config_loader import load_overlay
    from cs_image_system.engine.reserved_names import InvalidConfigKeyError
    overlay = tmp_path / "overlay.yaml"
    overlay.write_text(yaml.safe_dump({"config": {"self": 1}}))
    with pytest.raises(InvalidConfigKeyError, match=r"config\.self"):
        load_overlay(overlay)


def test_no_tree_the_system_ships_or_tests_uses_a_guarded_config_key():
    from cs_image_system.engine.reserved_names import invalid_config_key_problems
    roots = [FIXTURE_CONFIG, *sorted((FIXTURE_CONFIG.parents[2] / "docs" / "examples").iterdir())]
    for root in roots:
        for f in sorted((root / "cfg").glob("*.y*ml")):
            assert invalid_config_key_problems(yaml.safe_load(f.read_text()), str(f)) == []
