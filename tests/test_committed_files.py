# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""What a configuration tree commits and what it keeps out of git.

The emitted root ``.gitignore`` names every run-local file and the
lifecycle ignores name none; a run's commit drops run-local files an older
tree tracked and never stages them again; packer's manifest is one of them;
the identity builder's sanction list is another, and a copy under
``generated/`` is residue to the drift comparison. A tree the repository
ignores is left out of a run's commit with a warning naming it: with both
ignored nothing is committed, with neither both are, and files ignored
inside a tree that is not itself ignored are never staged and named by no
warning (unless git already tracks them). A starter's
``.gitignore`` ignores every dotfile unless the tree names it, proved with
git itself; the starters share that one file. The IDE's workspace file is
the repository's to ignore, not to track. Usernames are public: the
starters commit them in clear and the documentation says so.

history: bundle II items 1 and 6, III item 6, XII items 4, 15 and 24, XXI item 2;
specification 022.
"""
from __future__ import annotations

import logging
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from harness import REPO, FixtureRun
from starter_support import extras_a_starter_needs, starters_this_workspace_renders

from cs_image_system.contract.constants import RUN_LOCAL_FILENAMES
from cs_image_system.engine.meta_state import commit_meta_state

GOLDEN = REPO / "tests" / "fixtures" / "golden"
EXAMPLES = REPO / "docs" / "examples"
# the starters this workspace renders: those whose providers are installed here (spec 005, R11)
STARTERS = sorted(starters_this_workspace_renders())
SKELETON = EXAMPLES / "_skeleton"           # the .gitignore every starter carries
# every starter whose source declares the Okta plugin's words (read as written: no plugin needed)
TREES_WITH_OPA = sorted(p.name for p in EXAMPLES.iterdir()
                        if (p / "cfg").is_dir() and not p.name.startswith("_") and "okta" in extras_a_starter_needs(p.name))

IGNORED = [".gh_token", ".envrc", ".private_key.pem", ".private_key.json", ".age-identity-ci", ".DS_Store",
           ".tofu-plugin-cache/x", "generated/x/.terraform/y", "key.pem", "_private/x", "a.tfstate", "x.tfvars"]
TRACKED = [".gitignore", ".csis-version", ".githooks/pre-commit", ".github/workflows/ci.yml", ".age-identity",
           ".age-recipient", "generated/.gitignore", "generated/x/.terraform.lock.hcl",
           "generated/bootstrap/bootstrap.auto.tfvars", "cfg/_config.yml",
           "tfmodules/aws_instance/.csis-module"]      # the module stamps reach a commit


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout


def _check_ignore(root: Path, paths: list[str]) -> set[str]:
    res = subprocess.run(["git", "-C", str(root), "check-ignore", "--no-index", *paths],  # noqa: S603,S607
                         capture_output=True, text=True)
    return {line.strip() for line in res.stdout.splitlines() if line.strip()}


# ------------------------------------------------------------ run-local files

def test_the_root_ignore_names_the_run_local_files_and_lifecycle_ignores_do_not():
    root = (GOLDEN / "generated" / ".gitignore").read_text().split()
    for name in RUN_LOCAL_FILENAMES:
        assert name in root, name
    assert "final_execution.sh" not in root                                  # a record: committed
    for lc in ("identity", "storage", "release", "retention"):
        lines = (GOLDEN / "generated" / lc / ".gitignore").read_text().split()
        assert not any(n in lines for n in RUN_LOCAL_FILENAMES), lc


def test_a_run_commit_drops_tracked_run_local_files_and_never_stages_them(tmp_path):
    """The live configuration tracked both files; the strict query rewrites the
    report outside any run, so every preflight dirtied the checkout. One run's
    commit removes them from the index, leaves them on disk, and never stages
    them again; the records beside them stay tracked."""
    repo = tmp_path / "cfg"
    generated = repo / "generated"
    root_dir = generated / "identity" / "ws"
    root_dir.mkdir(parents=True)
    (repo / "meta-state").mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "config", "user.email", "t@example.org")
    _git(repo, "config", "user.name", "t")
    (repo / "meta-state" / "runs.yaml").write_text("runs: []\n")
    (generated / "final_execution.sh").write_text("#!/bin/sh\n")
    (root_dir / "main.tf").write_text("locals { v = 1 }\n")
    for name in RUN_LOCAL_FILENAMES:
        (generated / name).write_text('{"older": true}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "an older tree that tracked the run-local files")
    assert {f"generated/{n}" for n in RUN_LOCAL_FILENAMES} <= set(_git(repo, "ls-files").split())

    # the next run: fresh run-local content, one real change, the emitted ignore line
    for name in RUN_LOCAL_FILENAMES:
        (generated / name).write_text('{"run": "run1"}\n')
    (root_dir / "main.tf").write_text("locals { v = 2 }\n")
    (generated / ".gitignore").write_text("".join(f"{n}\n" for n in RUN_LOCAL_FILENAMES))
    sha = commit_meta_state(repo, generated, "run1", ["identity"], dry_run=True)
    assert sha
    changes = _git(repo, "show", "--name-status", "--format=", "HEAD").split("\n")
    for name in RUN_LOCAL_FILENAMES:
        assert f"D\tgenerated/{name}" in changes, changes
    assert "M\tgenerated/identity/ws/main.tf" in changes and "A\tgenerated/.gitignore" in changes
    tracked = _git(repo, "ls-files").split()
    assert not any(p.endswith(RUN_LOCAL_FILENAMES) for p in tracked)
    assert "generated/final_execution.sh" in tracked and "meta-state/runs.yaml" in tracked
    for name in RUN_LOCAL_FILENAMES:
        assert (generated / name).read_text() == '{"run": "run1"}\n'        # on disk, untouched
    assert _git(repo, "status", "--porcelain") == ""                         # clean: nothing dirty, nothing staged
    assert commit_meta_state(repo, generated, "run2", ["identity"], dry_run=True) is None


def test_a_run_commit_drops_tracked_run_local_files_when_only_the_records_changed(tmp_path):
    """The commit names the generated tree even when nothing in it was staged,
    so the run-local files an older tree tracked still leave the index."""
    repo = tmp_path / "cfg"
    generated = repo / "generated"
    generated.mkdir(parents=True)
    (repo / "meta-state").mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "config", "user.email", "t@example.org")
    _git(repo, "config", "user.name", "t")
    (repo / "meta-state" / "runs.yaml").write_text("runs: []\n")
    for name in RUN_LOCAL_FILENAMES:
        (generated / name).write_text('{"older": true}\n')
    _git(repo, "add", "-A")
    _git(repo, "commit", "-q", "-m", "an older tree that tracked the run-local files")
    (repo / "meta-state" / "runs.yaml").write_text("runs: [run1]\n")        # the records change, nothing else
    assert commit_meta_state(repo, generated, "run1", ["identity"], dry_run=True)
    tracked = _git(repo, "ls-files").split()
    assert not any(p.endswith(RUN_LOCAL_FILENAMES) for p in tracked), tracked
    for name in RUN_LOCAL_FILENAMES:
        assert (generated / name).read_text() == '{"older": true}\n'       # on disk, untouched


def test_packers_manifest_is_run_local(tmp_path, monkeypatch):
    from cs_image_system.contract.constants import PACKER_MANIFEST_FILENAME
    from cs_image_system.packer_plugin.packer_image_builder import MANIFEST_FILENAME
    assert MANIFEST_FILENAME == PACKER_MANIFEST_FILENAME == "manifest.json" and "manifest.json" in RUN_LOCAL_FILENAMES
    fixture_run = FixtureRun(tmp_path, monkeypatch)
    assert fixture_run.run(["identity"], apply=False).ok
    assert "manifest.json" in (fixture_run.generated / ".gitignore").read_text().splitlines()


def test_the_sanction_list_is_ignored_by_the_emission_and_is_not_drift(tmp_path, monkeypatch):
    from cs_image_system.contract.constants import DEFAULT_GITIGNORE_ENTRIES
    from cs_image_system.engine.commands.emission import normalise_emission
    # the list a runner's step writes beside a gated root's plan, by the name the core
    # knows it by (the gate's `--allow-destroy-from`, tofu-roots' runner): no plugin named
    name = "csis-sanctioned-removals.txt"
    assert name in DEFAULT_GITIGNORE_ENTRIES
    run = FixtureRun(tmp_path, monkeypatch)
    try:
        assert run.run(["identity"], apply=False).ok
        ignore = (run.generated / ".gitignore").read_text()
        assert name in ignore.splitlines()
        stray = run.generated / "identity" / "x" / name
        stray.parent.mkdir(parents=True)
        stray.write_text("module.group_g.oktapam_user_group_attachment.members[\"someone\"]\n")
        normalise_emission(run.generated)
        assert not stray.exists(), "a copy under generated/ is residue to the comparison"
    finally:
        run.restore_cwd()


# ------------------------------------------------------- a tree the repository ignores

def _ignored_tree_repo(tmp_path: Path, ignore_lines: list[str]) -> Path:
    """A configuration repository holding both trees, its ignore lines committed alone."""
    repo = tmp_path / "cfg"
    (repo / "generated" / "identity" / "ws").mkdir(parents=True)
    (repo / "meta-state").mkdir()
    subprocess.run(["git", "init", "-q", str(repo)], check=True)
    _git(repo, "config", "user.email", "t@example.org")
    _git(repo, "config", "user.name", "t")
    (repo / "meta-state" / "runs.yaml").write_text("runs: []\n")
    (repo / "generated" / "identity" / "ws" / "main.tf").write_text("locals { v = 1 }\n")
    (repo / ".gitignore").write_text("".join(f"{line}\n" for line in ignore_lines))
    _git(repo, "add", ".gitignore")
    _git(repo, "commit", "-q", "-m", "the ignore lines")
    return repo


def _ignored_tree_commit(repo: Path, caplog: pytest.LogCaptureFixture) -> tuple[str | None, list[str], set[str]]:
    """The run's commit: its sha, the paths the HEAD commit changed, and the trees a warning names."""
    with caplog.at_level(logging.WARNING, logger="cs_image_system.engine.meta_state"):
        sha = commit_meta_state(repo, repo / "generated", "run1", ["identity"], dry_run=True)
    held = _git(repo, "show", "--name-only", "--format=", "HEAD").split()
    warnings = [r.getMessage() for r in caplog.records
                if r.name == "cs_image_system.engine.meta_state" and r.levelno == logging.WARNING]
    named = {tree for tree in ("meta-state", "generated") if any(str(repo / tree) in w for w in warnings)}
    return sha, held, named


def test_an_ignored_tree_is_left_out_of_the_commit_and_a_warning_names_it(tmp_path, caplog):
    repo = _ignored_tree_repo(tmp_path, ["generated/"])
    sha, held, named = _ignored_tree_commit(repo, caplog)
    assert sha and "meta-state/runs.yaml" in held
    assert not any(p.startswith("generated/") for p in held), held
    assert named == {"generated"}


def test_two_ignored_trees_make_no_commit_and_a_warning_names_each(tmp_path, caplog):
    repo = _ignored_tree_repo(tmp_path, ["meta-state/", "generated/"])
    before = _git(repo, "rev-parse", "HEAD")
    sha, _, named = _ignored_tree_commit(repo, caplog)
    assert sha is None and _git(repo, "rev-parse", "HEAD") == before   # not an error: nothing to commit
    assert named == {"meta-state", "generated"}


def test_with_no_ignored_tree_both_are_committed_and_no_warning_names_either(tmp_path, caplog):
    repo = _ignored_tree_repo(tmp_path, [])
    sha, held, named = _ignored_tree_commit(repo, caplog)
    assert sha and {"meta-state/runs.yaml", "generated/identity/ws/main.tf"} <= set(held)
    assert named == set()


def test_a_not_ignored_tree_commits_none_of_the_files_ignored_inside_it_and_no_warning_names_it(tmp_path, caplog):
    repo = _ignored_tree_repo(tmp_path, ["generated/*"])   # the files inside, not the folder
    sha, held, named = _ignored_tree_commit(repo, caplog)
    assert sha and "meta-state/runs.yaml" in held
    assert not any(p.startswith("generated/") for p in held), held
    assert named == set()


# ------------------------------------------------------- the starter's .gitignore

@pytest.mark.parametrize("starter", STARTERS)
def test_a_starters_gitignore_ignores_every_dotfile_but_the_trees_own(tmp_path: Path, starter: str, rendered_starters: Path):
    root = tmp_path / starter
    shutil.copytree(rendered_starters / starter, root)
    subprocess.run(["git", "-C", str(root), "init", "-q"], check=True)  # noqa: S603,S607
    ignored = _check_ignore(root, IGNORED + TRACKED)
    assert ignored == set(IGNORED), f"{starter}: ignored={sorted(ignored)}"


def test_the_starters_share_one_gitignore(rendered_starters: Path):
    skeleton = (SKELETON / ".gitignore").read_text()
    assert skeleton.strip(), "the skeleton carries the one .gitignore"
    for s in STARTERS:
        assert (rendered_starters / s / ".gitignore").read_text() == skeleton, f"{s}: the release owns one .gitignore"


# ------------------------------------------------------- the repository's own

def test_the_ide_workspace_file_is_untracked_and_ignored():
    tracked = subprocess.run(["git", "ls-files", "*.code-workspace"], cwd=REPO, capture_output=True, text=True, check=True).stdout
    assert tracked.strip() == ""
    ignore = (REPO / ".gitignore").read_text().splitlines()
    assert "/*.code-workspace" in ignore and "packages/**/*.code-workspace" in ignore


# ------------------------------------------------------- what stays in clear

def test_the_starters_write_usernames_in_clear_and_say_why():
    for name in TREES_WITH_OPA:
        path = EXAMPLES / name / "groups" / "users.yaml"
        users = yaml.safe_load(path.read_text())["users"]
        assert users and all(not str(u["name"]).startswith("ENC[") for u in users), name
        assert "in clear" in path.read_text().lower(), name
    guide = (REPO / "docs" / "CONFIGURATION.md").read_text()
    assert "| `name` |" in guide, "CONFIGURATION documents the user's `name` field"
    assert "in clear" in (REPO / "docs" / "DAILY_DRIVER.md").read_text().lower()
