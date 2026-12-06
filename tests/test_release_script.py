# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The release family is scripts/release.py, run by three one-line recipes.

Against a fake shell that answers every command the family runs (uv,
bump-my-version, just, the probe scripts) and lets git through to a
temporary repository whose ``origin`` is a scratch bare repository (so the
pushes are real and local): the probes in their order and their one-line
verdicts; the dry form that prints every move and push it would make and
touches no ref and no file; the real form's order (the index, the move to
main from develop, the resync, the lighter check, the index again, the
bump, the lock, the commit, the tag, the pushes, develop's fast-forward,
the resync) and its closing line, from develop, main and a maintenance
branch; the return to the starting branch on a refusal before the bump; a
failed push named with what is left; ``release-take``'s release, its wait
until the whole release installs from TestPyPI, then the take in the live configuration,
and what it says when any of them stops; the release's row in
docs/CHANGES.md; the fetch probe, which refuses before anything changes
when origin holds commits a branch the ending pushes lacks, and the line
after it naming the local annotated tags origin lacks, which stay behind
(never a refusal); and the one reader of the sibling repository's working
tree.

Specification 013 (TestPyPI until 1.0): ``pypi`` is refused, naming the
standing decision, before anything changes; the release never uploads (the
tag's push publishes); ``--full`` runs the full proof and records it in its
tag's message; and the advisory says, before anything changes, when the
paths changed since the newest fully proven release probably need it.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import os
import re
import shlex
import subprocess
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "release.py"
CHANGES_HEAD = """# Changes

| Stage | Landed | Released in | Squash subject |
| --- | --- | --- | --- |
"""


def _load():
    loader = importlib.machinery.SourceFileLoader("release_script", str(SCRIPT))
    spec = importlib.util.spec_from_loader("release_script", loader)
    assert spec is not None
    m = importlib.util.module_from_spec(spec)
    sys.modules["release_script"] = m          # the dataclasses resolve their annotations through the module
    loader.exec_module(m)
    return m


R = _load()


@pytest.fixture(autouse=True)
def _a_git_identity(monkeypatch):
    """The script's own commits and tags reach the scratch repositories as real
    git calls; a machine with no configured identity (a CI runner) refuses them,
    so every test commits as a synthetic one."""
    for who in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{who}_NAME", "t")
        monkeypatch.setenv(f"GIT_{who}_EMAIL", "t@example.invalid")


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@example.invalid", *args],
                          cwd=cwd, capture_output=True, text=True, check=True).stdout.strip()


class FakeShell:
    """Answers each command by the first needle found in its text (a Done, or a callable that
    makes one), lets git through to the real repositories, and records every call."""

    def __init__(self, answers: list[tuple[str, object]] | None = None):
        self.answers = list(answers or [])
        self.calls: list[list[str]] = []
        self.cwds: list[Path | None] = []
        self.envs: list[dict[str, str] | None] = []

    def __call__(self, cmd: list[str], *, cwd: Path | None = None, capture: bool = True, env=None):
        self.calls.append(list(cmd))
        self.cwds.append(cwd)
        self.envs.append(dict(env) if env is not None else None)
        text = " ".join(cmd)
        if cmd[0] == "git":
            return R.run(cmd, cwd=cwd, capture=True, env=env)
        for needle, answer in self.answers:
            if needle in text:
                return answer(cmd) if callable(answer) else answer
        return R.Done(0)

    def texts(self) -> list[str]:
        return [" ".join(c) for c in self.calls]

    def first(self, needle: str) -> int:
        return next(i for i, t in enumerate(self.texts()) if needle in t)

    def count(self, needle: str) -> int:
        return sum(needle in t for t in self.texts())


def _identity(repo: Path) -> None:
    """The scratch repository's own author: the release's real commits there (the bump, the evidence)
    must not lean on the machine's identity, which a CI runner does not have."""
    _git(repo, "config", "user.name", "t")
    _git(repo, "config", "user.email", "t@example.invalid")


def _system_repo(tmp_path: Path, *, branch: str = "main", develop_ahead: bool = False, remote: bool = True) -> Path:
    """A system checkout: pyproject, two members (one private), the lock and the CHANGES page,
    committed on develop, with ``main`` and ``branch`` cut at that commit (``develop_ahead``: develop
    one commit further) and ``branch`` checked out. With ``remote`` its ``origin`` is a scratch bare
    repository holding every branch, so the release's pushes are real and local."""
    root = tmp_path / "system"
    (root / "packages" / "one").mkdir(parents=True)
    (root / "packages" / "two").mkdir(parents=True)
    (root / "docs").mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "x"\nversion = "0.1.0"\n')
    (root / "packages" / "one" / "pyproject.toml").write_text('[project]\nname = "x-one"\nversion = "0.1.0"\n')
    (root / "packages" / "two" / "pyproject.toml").write_text(
        '[project]\nname = "x-two"\nversion = "0.1.0"\nclassifiers = ["Private :: Do Not Upload"]\n')
    (root / "uv.lock").write_text("lock 0.1.0\n")
    (root / "docs" / "CHANGES.md").write_text(
        CHANGES_HEAD + '| <a id="s2"></a>§2 | 2000-01-02 | not yet | Stage 2: two |\n'
        + '| <a id="r0-1-0"></a>release 0.1.0 | 2000-01-01 | 0.1.0 | release 0.1.0 |\n'
        + '| <a id="s1"></a>§1 | 2000-01-01 | 0.1.0 | Stage 1: one |\n')
    _git(root, "init", "-q", "-b", "develop")
    _identity(root)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "one")
    for name in sorted({"main", branch} - {"develop"}):
        _git(root, "branch", name)
    if develop_ahead:
        (root / "a").write_text("2\n")
        _git(root, "add", "a")
        _git(root, "commit", "-q", "-m", "two")
    if remote:
        bare = tmp_path / "remote.git"
        _git(tmp_path, "init", "-q", "--bare", str(bare))
        (bare / "hooks").mkdir(exist_ok=True)
        _git(bare, "config", "core.hooksPath", str(bare / "hooks"))     # a hook a test plants is the one that runs
        _git(root, "remote", "add", "origin", str(bare))
        _git(root, "push", "-q", "origin", "--all")
    _git(root, "checkout", "-q", branch)
    return root


def _remote(root: Path) -> Path:
    return root.parent / "remote.git"


def _refs(repo: Path) -> str:
    """Every branch and tag of a repository and the object each names: what the dry form must leave as it
    was. The remote-tracking refs are left out: the fetch probe moves them, and that is all it may move."""
    return _git(repo, "for-each-ref", "--format=%(refname) %(objectname)", "refs/heads", "refs/tags")


def _head(repo: Path) -> str:
    return _git(repo, "rev-parse", "--abbrev-ref", "HEAD")


def _refuse_pushes_to(root: Path, ref: str) -> None:
    """A pre-receive hook in the scratch remote that refuses one ref: a push of it fails as a real one would."""
    hook = _remote(root) / "hooks" / "pre-receive"
    hook.write_text(f'#!/bin/sh\nwhile read old new ref; do [ "$ref" = "{ref}" ] && exit 1; done\nexit 0\n')
    hook.chmod(0o755)


def _sibling_repo(tmp_path: Path, *, configured: bool = True, evidence: bool = True) -> Path:
    root = tmp_path / "config"
    (root / "cfg").mkdir(parents=True)
    (root / "meta-state").mkdir()
    if configured:
        (root / "cfg" / "_config.yml").write_text("name: x\n")
    (root / "meta-state" / "lineage.yaml").write_text("{}\n")
    _git(root, "init", "-q", "-b", "develop")
    _identity(root)
    _git(root, "add", "-A")
    _git(root, "commit", "-q", "-m", "one")
    _git(root, "tag", "-a", "v0.1.0-before", "-m", "before")
    if evidence:
        (root / "meta-state" / "mod-tests.yaml").write_text("results: {}\n")
    return root


def _bump_writer(root: Path, new: str) -> Callable[[list[str]], object]:
    """A bump-my-version stand-in: every version line and the lock take the new version."""
    def bump(cmd: list[str]):
        for p in [root / "pyproject.toml", *root.glob("packages/*/pyproject.toml")]:
            p.write_text(p.read_text().replace('version = "0.1.0"', f'version = "{new}"'))
        (root / "uv.lock").write_text(f"lock {new}\n")
        return R.Done(0)
    return bump


def _family(root: Path, shell: FakeShell, sibling: Path | None = None, *, env: dict[str, str] | None = None,
            said: list[str] | None = None, slept: list[float] | None = None):
    tree = R.read_sibling(sibling or root / "no-config", run=shell)
    clock = [0.0]

    def sleep(seconds: float) -> None:                       # the wait's own clock, moved by its sleeps alone
        clock[0] += seconds
        if slept is not None:
            slept.append(seconds)
    return R.Family(root=root, sibling=tree, run=shell, env=env if env is not None else {},
                    say=(said if said is not None else []).append, today=lambda: "2001-02-03",
                    sleep=sleep, clock=lambda: clock[0])


def _current(root: Path) -> Callable[[list[str]], object]:
    """`bump-my-version show current_version`: the version line of the tree as it is now."""
    def show(cmd: list[str]):
        m = re.search(r'^version = "(.*)"$', (root / "pyproject.toml").read_text(), re.M)
        assert m
        return R.Done(0, m.group(1) + "\n")
    return show


def _answers(root: Path, *, new: str = "0.1.1.dev1", ready: int = 0):
    return [
        ("bump-my-version show current_version", _current(root)),
        ("bump-my-version show --increment", R.Done(0, f"{new}\n")),
        ("bump-my-version bump", _bump_writer(root, new)),
        ("publish-target-ready", R.Done(ready)),
    ]


#: what a release never runs: it uploads nothing and holds no token (the tag's push publishes)
NEVER_UPLOADS = ("publish-dist", "uv publish", "just build", "just publish")


SYNC = ["uv", "sync", "--all-extras", "--no-extra", "gcloud", "--no-extra", "okta", "--no-extra", "aws",
        "--no-extra", "all"]
MOVE = [["git", "checkout", "main"], ["git", "merge", "--ff-only", "develop"]]
ENDING_MAIN = [["git", "push", "origin", "main", "v0.1.1.dev1"], ["git", "checkout", "develop"],
               ["git", "merge", "--ff-only", "main"], ["git", "push", "origin", "develop"], SYNC]
ENDING_MAINT = [["git", "push", "origin", "release/0.1", "v0.1.1.dev1"], SYNC]
BACK = f"release: {R.BACK.format(branch='develop', cut='main')}"


def _moves(shell: FakeShell) -> list[list[str]]:
    """The branch moves, pushes and resyncs the shell saw, in order; every read and every other command left out."""
    keep = [*MOVE, *ENDING_MAIN, *ENDING_MAINT]
    return [c for c in shell.calls if c in keep]


def _would(cmds: list[list[str]]) -> list[str]:
    return [f"release: {R.WOULD.format(command=' '.join(c))}" for c in cmds]


def _would_lines(said: list[str]) -> list[str]:
    head = f"release: {R.WOULD.format(command='')}"
    return [line for line in said if line.startswith(head)]


def _dry_plan(said: list[str]) -> str:
    """The dry form's line that says what the release would do between the probes and the pushes."""
    return next(line for line in said if line.startswith("release: dry -- on "))


def _files(root: Path) -> dict[Path, str]:
    return {p: p.read_text() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}


# ------------------------------------------------------------ the sibling

def test_the_sibling_working_tree_is_read_through_one_function(tmp_path: Path, monkeypatch):
    root = _sibling_repo(tmp_path)
    (root / "cfg" / "image-builders.yml").write_text("x: 1\n")
    tree = R.read_sibling(root)
    assert tree.path == root and tree.configured and tree.branch == "develop" and tree.tags == ("v0.1.0-before",)
    assert tree.dirty == ("?? cfg/image-builders.yml", "?? meta-state/mod-tests.yaml")
    assert tree.dirty_apart_from("meta-state/mod-tests.yaml") == ("?? cfg/image-builders.yml",)
    assert tree.has("meta-state/mod-tests.yaml") and not tree.has("meta-state/releases.yaml")
    # the path: the argument, else CSIS_CONFIG_ROOT, else the reference configuration beside the repository
    monkeypatch.setenv("CSIS_CONFIG_ROOT", str(root))
    assert R.read_sibling().path == root
    monkeypatch.delenv("CSIS_CONFIG_ROOT")
    assert R.read_sibling().path == REPO.parent / "cs-image-system-testconfig"
    # not a git checkout, not configured: read without an error
    plain = tmp_path / "plain"
    plain.mkdir()
    bare = R.read_sibling(plain)
    assert bare.branch is None and not bare.configured and bare.dirty == () and bare.tags == ()
    assert R.read_sibling(tmp_path / "absent").branch is None


def test_the_evidence_commit_is_the_one_write_to_the_sibling(tmp_path: Path):
    root = _sibling_repo(tmp_path)
    R.commit_evidence(R.read_sibling(root), "0.1.1")
    assert _git(root, "log", "-1", "--format=%s") == "release 0.1.1: modification-test evidence"
    assert R.read_sibling(root).dirty == ()
    R.commit_evidence(R.read_sibling(root), "0.1.1")                       # nothing staged: no second commit
    assert _git(root, "rev-list", "--count", "HEAD") == "2"
    (root / "meta-state" / "mod-tests.yaml").unlink()
    _git(root, "commit", "-q", "-am", "gone")
    with pytest.raises(R.Refused):
        R.commit_evidence(R.read_sibling(root), "0.1.2")


# --------------------------------------------------------- the CHANGES row

def test_the_release_row_has_the_pages_shape():
    page = (REPO / "docs" / "CHANGES.md").read_text()
    rows = [ln for ln in page.splitlines() if '<a id="r' in ln]
    assert rows, "the page carries release rows"
    for row in rows:
        cells = [c.strip() for c in row.strip("|").split("|")]
        version, date = cells[2], cells[1]
        assert R.changes_row(version, date) == row.strip(), row


def test_the_release_row_goes_on_top_and_stamps_what_was_not_yet_released(tmp_path: Path):
    page = tmp_path / "CHANGES.md"
    page.write_text(CHANGES_HEAD + '| <a id="s2"></a>§2 | 2000-01-02 | not yet | Stage 2: two |\n'
                    + '| <a id="r0-1-0"></a>release 0.1.0 | 2000-01-01 | 0.1.0 | release 0.1.0 |\n')
    assert R.append_release_row(page, "0.1.1.dev1", "2001-02-03", stamp_unreleased=True)
    lines = page.read_text().splitlines()
    assert lines[4] == '| <a id="r0-1-1-dev1"></a>release 0.1.1.dev1 | 2001-02-03 | 0.1.1.dev1 | release 0.1.1.dev1 |'
    assert lines[5] == '| <a id="s2"></a>§2 | 2000-01-02 | 0.1.1.dev1 | Stage 2: two |'
    assert lines[6].endswith("| release 0.1.0 |") and len(lines) == 7
    # a maintenance branch's release contains none of develop's stages: the row alone
    page.write_text(CHANGES_HEAD + '| <a id="s2"></a>§2 | 2000-01-02 | not yet | Stage 2: two |\n')
    assert R.append_release_row(page, "0.0.2", "2001-02-03", stamp_unreleased=False)
    assert "| not yet |" in page.read_text() and page.read_text().count("release 0.0.2") == 2
    assert not R.append_release_row(tmp_path / "absent.md", "0.0.3", "2001-02-03", stamp_unreleased=True)
    page.write_text("# no table\n")
    with pytest.raises(R.Refused, match="no table"):
        R.append_release_row(page, "0.0.3", "2001-02-03", stamp_unreleased=True)


# ------------------------------------------------------------- the probes

OWN = "own-versions-current"
OWN_LINE = f"{OWN}: x-one 0.1.0 is not on testpypi"


def test_a_light_release_asks_the_venv_the_own_versions_testpypi_and_the_daemon_alone(tmp_path: Path):
    """The lighter check runs the quickstart page's run (test-quickstart),
    which needs the daemon, and nothing of the live configuration; the families released elsewhere
    are asked of TestPyPI."""
    root = _system_repo(tmp_path)
    shell = FakeShell([(OWN, R.Done(0, OWN_LINE + "\n"))])
    said: list[str] = []
    _family(root, shell, said=said).probes()
    assert said == [f"release: {R.VENV_OK}", OWN_LINE, "release: docker answers"]
    assert shell.count("docker info") == 1 and shell.count("just preflight") == 0
    assert shell.count("session-minutes-left") == 0
    assert shell.first("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check") < shell.first(OWN)
    assert shell.texts()[shell.first(OWN)].endswith(f"scripts/{OWN} test --root {root}")
    assert shell.count(ELSEWHERE) == 1 and shell.count("with-released-families --check pypi") == 0


@pytest.mark.parametrize(("rc", "code", "message"), [(1, 1, "UNBUMPED"), (2, 2, "UNASKED"), (127, 2, "UNASKED")])
def test_an_own_version_package_the_index_would_refuse_is_refused_before_the_gate(tmp_path: Path, rc: int, code: int,
                                                                                  message: str):
    """Exit 1 of scripts/own-versions-current is a package changed under a version the index holds; any
    other failure is "could not ask". Either way the release stops at the probes, light or full:
    no gate, no bump, no tag, the tree as it was."""
    for form, words in (("light", ()), ("full", ("--full",))):
        root = _system_repo(tmp_path / form)
        sibling = _sibling_repo(tmp_path / form)
        before = {p: p.read_text() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
        shell = FakeShell([(OWN, R.Done(rc, OWN_LINE + "\n", "uv: stderr\n")), *_answers(root)])
        said: list[str] = []
        with pytest.raises(R.Refused) as e:
            _family(root, shell, sibling, said=said).release("patch", *words)
        assert e.value.code == code and e.value.message == f"release: {getattr(R, message)}"
        assert OWN_LINE in said and ("uv: stderr" in said) == (rc != 1)
        for never in ("just test", "just full-test", "docker info", "bump-my-version bump", "uv lock", *NEVER_UPLOADS):
            assert shell.count(never) == 0, never
        assert {p: p.read_text() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts} == before
        assert _git(root, "status", "--porcelain") == "" and _git(root, "tag", "-l") == ""


ELSEWHERE = "with-released-families --check test"


@pytest.mark.parametrize(("rc", "code", "message"), [(1, 1, "ELSEWHERE_UNMET"), (2, 2, "ELSEWHERE_UNASKED")])
def test_a_family_released_elsewhere_that_testpypi_lacks_is_refused_before_the_gate(tmp_path: Path, rc: int,
                                                                                    code: int, message: str):
    """spec 005, spec 013: the umbrella names the families released elsewhere by a range; a release whose
    range TestPyPI cannot meet (exit 1), or whose index could not be asked (any other), stops at the
    probes, after the own versions and before the surfaces, light or full; TestPyPI is the index asked."""
    for form, words in (("light", ()), ("full", ("--full",))):
        root = _system_repo(tmp_path / form)
        sibling = _sibling_repo(tmp_path / form)
        line = "with-released-families: cs-image-system-x>=0.2,<0.3 -- NO release on the test index"
        shell = FakeShell([(ELSEWHERE, R.Done(rc, line + "\n")), *_answers(root)])
        said: list[str] = []
        with pytest.raises(R.Refused) as e:
            _family(root, shell, sibling, said=said).release("patch", *words)
        assert e.value.code == code and e.value.message == f"release: {getattr(R, message)}"
        assert line in said and shell.first(OWN) < shell.first(ELSEWHERE)
        for never in ("just surface-check", "just test", "docker info", "bump-my-version bump", *NEVER_UPLOADS):
            assert shell.count(never) == 0, never
        assert _git(root, "status", "--porcelain") == "" and _git(root, "tag", "-l") == ""


@pytest.mark.parametrize("full", [False, True])
def test_a_stale_venv_is_refused_light_or_full_in_one_line(tmp_path: Path, full: bool):
    root = _system_repo(tmp_path)
    with pytest.raises(R.Refused) as e:
        _family(root, FakeShell([("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check", R.Done(1))])).probes(full)
    assert e.value.code == 1 and "behind" in e.value.message and "just init" in e.value.message


def test_a_full_proof_without_docker_is_refused_first(tmp_path: Path):
    root = _system_repo(tmp_path)
    said: list[str] = []
    with pytest.raises(R.Refused) as e:
        _family(root, FakeShell([("docker info", R.Done(1))]), said=said).probes(True)
    assert said[0] == f"release: {R.VENV_OK}" and said[-1] != "release: docker answers"
    assert "docker" in e.value.message and "full-test" in e.value.message and "nothing was changed" in e.value.message


def test_a_full_proof_without_a_live_configuration_or_a_session_is_refused_by_name(tmp_path: Path):
    """The reference's three causes (no configuration; it does not load; a session absent or expired) reach
    the probes' refusal told apart, each exactly as full-test's prerequisite line tells it (`missing`),
    inside the probes' own refusal: a release accepts no without= word, and nothing was changed."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)
    session = "session: aws-main (aws, profile noaa): EXPIRED at 2001-02-03T00:00:00+00:00\n"
    causes = [(None, []), (sibling, [("just preflight", R.Done(1, "", "could not load cfg/_config.yml\n"))]),
              (sibling, [("just preflight", R.Done(2, session))])]
    refusals: list[str] = []
    for where, answers in causes:
        said: list[str] = []
        shell = FakeShell(answers)
        with pytest.raises(R.Refused) as e:
            _family(root, shell, where, said=said).probes(True)
        assert said[-1] == "release: docker answers" and shell.count("session-minutes-left") == 0
        why = _family(root, FakeShell(answers), where).missing("reference")
        assert why and e.value.code == 1 and e.value.message.startswith(f"release: {why} -- ")
        assert e.value.message.endswith("nothing was changed") and "without=" in e.value.message
        refusals.append(e.value.message)
    assert str(root / "no-config") in refusals[0]
    assert "could not load" in refusals[1] and "aws-main" in refusals[2]               # each cause, named
    assert len({line.replace(str(root / "no-config"), "<root>").replace(str(sibling), "<root>")
                for line in refusals}) == 3


def test_the_session_line_says_the_minutes_left_and_refuses_a_lapsed_token(tmp_path: Path):
    """Three branches of the one line (lapsed, under an hour, enough); the operator's decision is to
    SAY the minutes. A token already lapsed is a fact, not a margin -- preflight judges it too -- so that
    branch refuses (as an answer that cannot be read does: the test below). The full proof alone asks them."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)

    def line(minutes: str, rc: int = 0) -> str:
        said: list[str] = []
        shell = FakeShell([("session-minutes-left", R.Done(rc, minutes))])
        _family(root, shell, sibling, said=said).probes(True)
        assert shell.texts()[-1].endswith(f"session-minutes-left {sibling}")
        return said[-1]

    assert line("120\n").endswith("the soonest-expiring session has 120 minutes left")
    assert "halfway" in line("30\n") and "30 minutes left" in line("30\n")
    with pytest.raises(R.Refused, match="lapsed 5 minutes ago"):
        line("-5\n")


# ------------------------------------------------------------- the guards

def test_the_branch_guard_names_the_checkout_and_the_fast_forward(tmp_path: Path):
    feature = _system_repo(tmp_path / "f", branch="feature/x")
    with pytest.raises(R.Refused) as e:
        _family(feature, FakeShell()).branch_guard("release")
    assert "feature/x" in e.value.message and "main alone" in e.value.message and "nothing was changed" in e.value.message
    behind = _system_repo(tmp_path / "b", develop_ahead=True)
    with pytest.raises(R.Refused, match="--ff-only develop"):
        _family(behind, FakeShell()).branch_guard("release")
    said: list[str] = []
    maint = _system_repo(tmp_path / "m", branch="release/0.1", develop_ahead=True)
    assert _family(maint, FakeShell(), said=said).branch_guard("release") == "release/0.1"
    assert len(said) == 1 and "maintenance branch release/0.1" in said[0] and "develop is not checked" in said[0]


def test_the_version_plan_takes_a_part_or_a_version_and_refuses_the_rest(tmp_path: Path):
    root = _system_repo(tmp_path)
    fam = _family(root, FakeShell(_answers(root)))
    assert fam.version_plan("0.2.0", "0.1.0") == ("0.2.0", ["bump", "--new-version", "0.2.0"])
    assert fam.version_plan("patch", "0.1.0") == ("0.1.1.dev1", ["bump", "patch"])
    with pytest.raises(R.Refused, match="neither a version part"):
        _family(root, FakeShell([("bump-my-version show --increment", R.Done(1))])).version_plan("nope", "0.1.0")
    with pytest.raises(R.Refused, match="final version"):
        _family(root, FakeShell([("bump-my-version show --increment", R.Done(0, "0.1.0.final2\n"))])).version_plan("dev", "0.1.0")


def test_the_index_and_the_tag_are_asked_before_anything_changes_and_no_token_is(tmp_path: Path):
    """The index is asked (it never takes a version twice) and the tag; no token is asked for, since
    the release uploads nothing: the tag's push publishes, by trusted publishing."""
    root = _system_repo(tmp_path)
    for ready, needle, code in ((75, "cannot take an upload now", 75), (1, "never re-cut", 1), (3, "could not run", 2)):
        shell = FakeShell(_answers(root, ready=ready))
        with pytest.raises(R.Refused) as e:
            _family(root, shell).release("patch", "yes")
        assert needle in e.value.message and e.value.code == code
        assert shell.count("bump-my-version bump") == 0 and shell.count("uv sync") == 0
    assert _family(root, FakeShell(_answers(root)), env={}).release("patch", "yes") == 0      # no token anywhere
    _git(root, "tag", "v0.1.1.dev1")
    with pytest.raises(R.Refused, match="already tagged here"):
        _family(root, FakeShell(_answers(root))).release("patch", "yes")
    shell = FakeShell(_answers(root))
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch", "gitlab", "yes")
    assert e.value.code == 2 and "'gitlab'" in e.value.message and "--full" in e.value.message
    assert shell.calls == []                                                 # refused before anything is asked


@pytest.mark.parametrize(("command", "words"), [("release", ("pypi",)), ("release", ("--full", "pypi", "yes")),
                                                ("release_take", ("pypi", "main")), ("probes", ("pypi",))])
def test_pypi_is_refused_naming_the_standing_decision_with_nothing_changed(tmp_path: Path, command: str,
                                                                           words: tuple[str, ...]):
    """Specification 013, FR-001: until the operator declares 1.0 a release goes to TestPyPI alone; one
    asked for PyPI refuses, naming the standing decision, before it asks or changes anything."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    sibling = _sibling_repo(tmp_path)
    refs, remote, files = _refs(root), _refs(_remote(root)), _files(root)
    shell = FakeShell([TAKE_TREE, *_answers(root)])
    family = _family(root, shell, sibling)
    read = len(shell.calls)                                                  # the sibling's reading, at construction
    with pytest.raises(R.Refused) as e:
        if command == "probes":
            family.probes(*words)
        else:
            getattr(family, command)("patch", *words)
    assert e.value.code == 2 and e.value.message.endswith(R.STANDING) and "TestPyPI until 1.0" in R.STANDING
    assert shell.calls[read:] == []
    assert _head(root) == "develop" and _refs(root) == refs and _refs(_remote(root)) == remote and _files(root) == files
    assert _git(sibling, "status", "--porcelain") == "?? meta-state/mod-tests.yaml"           # the sibling as it was


# ----------------------------------------------------------- the dry form

def test_the_dry_form_prints_what_it_would_do_and_touches_nothing(tmp_path: Path):
    root = _system_repo(tmp_path)
    before = {p: p.read_text() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts}
    shell = FakeShell([(OWN, R.Done(0, OWN_LINE + "\n")), *_answers(root)])
    said: list[str] = []
    env: dict[str, str] = {}
    assert _family(root, shell, env=env, said=said).release("patch", "yes") == 0
    # the dry form answers "would this release go through": the own-version probe runs in it too
    assert shell.count(OWN) == 1 and shell.first("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check") < shell.first(OWN)
    plan = _dry_plan(said)
    assert said.index(OWN_LINE) < said.index(plan)
    assert plan.startswith("release: dry") and "on main, 0.1.0 would become 0.1.1.dev1:" in plan
    for needle in ("the probes above passed", "just test", "just test-quickstart", "the index again",
                   "bump-my-version bump patch", "uv lock", "commit 'release 0.1.1.dev1'", "docs/CHANGES.md",
                   "tag v0.1.1.dev1", "TestPyPI"):
        assert needle in plan, needle
    for never in ("just publish", "just full-test", "token"):
        assert never not in plan, never
    assert _would_lines(said) == _would([SYNC, *ENDING_MAIN]) and _moves(shell) == []
    # the order: the index, then the tag, then the venv probe; nothing after the dry line
    assert shell.first("publish-target-ready") < shell.first("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check")
    assert "--refuse-held" in shell.texts()[shell.first("publish-target-ready")]
    for never in ("just test", "bump-my-version bump", "uv lock", *NEVER_UPLOADS):
        assert shell.count(never) == 0, never
    assert env == {}                                                         # no token is looked for or set
    assert {p: p.read_text() for p in root.rglob("*") if p.is_file() and ".git" not in p.parts} == before
    assert _git(root, "status", "--porcelain") == "" and _git(root, "tag", "-l") == ""


def test_the_dry_form_of_a_full_release_names_full_test_and_its_record(tmp_path: Path):
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)
    said: list[str] = []
    fam = _family(root, FakeShell([MINUTES, *_answers(root)]), sibling, said=said)
    assert fam.release("stage", "--full", "yes") == 0
    plan = _dry_plan(said)
    assert "just full-test" in plan and "the index again" in plan and R.FULLY_PROVEN in plan
    assert "just publish" not in plan


# ---------------------------------------------------------- the real form

def test_the_real_form_runs_the_lighter_check_bumps_commits_tags_and_uploads_nothing(tmp_path: Path):
    """Specification 013: the default gate is the lighter check (the acceptance tests and the install
    check, after the probes); the release commits, tags and pushes, and the tag's push publishes:
    nothing is built or uploaded here and no token is asked for."""
    root = _system_repo(tmp_path)
    shell = FakeShell(_answers(root))
    said: list[str] = []
    fam = _family(root, shell, said=said)
    assert fam.release("patch") == 0
    t = shell.texts()
    order = [shell.first(n) for n in ("publish-target-ready", "uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check", OWN, ELSEWHERE,
                                      "just surface-check", "docker info", "just test", "just test-quickstart",
                                      "bump-my-version bump patch", "uv lock", "git tag -a", "git push")]
    assert order == sorted(order), t                                       # the probes and the gate before anything moves
    asks = [i for i, x in enumerate(t) if "publish-target-ready" in x]
    assert len(asks) == 2 and all("--refuse-held" in t[i] for i in asks)  # before anything, and again after the gate
    assert t.count("just test") == 1 and t.count("just test-quickstart") == 1
    assert shell.first("just test") < asks[1] < shell.first("bump-my-version bump")         # the index again after the bar
    for never in ("just full-test", "just preflight", "session-minutes-left", *NEVER_UPLOADS):
        assert shell.count(never) == 0, never
    assert _git(root, "log", "-1", "--format=%s") == "release 0.1.1.dev1" and _git(root, "tag", "-l") == "v0.1.1.dev1"
    assert R.FULLY_PROVEN not in _git(root, "tag", "-l", "--format=%(contents)", "v0.1.1.dev1")   # not fully proven
    assert _git(root, "status", "--porcelain") == ""
    committed = _git(root, "show", "--stat", "--format=", "HEAD")
    for name in ("pyproject.toml", "packages/one/pyproject.toml", "packages/two/pyproject.toml", "uv.lock", "docs/CHANGES.md"):
        assert name in committed, name
    page = (root / "docs" / "CHANGES.md").read_text().splitlines()
    assert page[4] == R.changes_row("0.1.1.dev1", "2001-02-03") and "| not yet |" not in "\n".join(page)
    pushed = fam.closing_line("main", "0.1.1.dev1")
    assert pushed == "; ".join(" ".join(c) for c in ENDING_MAIN[:-1])
    assert said[-1] == R.RELEASED.format(version="0.1.1.dev1", pushed=pushed, branch="develop")
    assert "trusted publishing" in R.RELEASED and "TestPyPI" in R.RELEASED                  # the push that publishes


def test_a_full_release_runs_full_test_the_session_probes_and_the_evidence_and_records_it(tmp_path: Path):
    """`--full` is what a PyPI release ran, against TestPyPI: the session probes, full-test through the leg
    runner (`just test`, then each leg once; the reference's prerequisite asked again by it), the
    modification-test evidence (written by test-mods, the live checkout otherwise clean, committed there),
    and the annotated tag's message carries the line the advisory measures from."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path, evidence=False)
    refused, shell = _refused_full(root, sibling, target="stage")           # test-mods ran and wrote nothing
    assert refused.code == 1 and "test-mods" in refused.message
    assert shell.texts().count("just test") == 1 and shell.count("just preflight") == 2
    assert shell.count("just test-mods --strict --force") == 1 and shell.count("just test-quickstart") == 1
    assert shell.count("session-minutes-left") == 1
    (sibling / "meta-state" / "mod-tests.yaml").write_text("results: {}\n")
    (sibling / "cfg" / "other.yml").write_text("x\n")
    refused, _ = _refused_full(root, sibling, target="stage")
    assert refused.code == 1 and "cfg/other.yml" in refused.message
    (sibling / "cfg" / "other.yml").unlink()
    said: list[str] = []
    shell = FakeShell([MINUTES, *_answers(root, new="0.1.1")])
    assert _family(root, shell, sibling, said=said).release("stage", "--full") == 0
    assert _git(sibling, "log", "-1", "--format=%s") == "release 0.1.1: modification-test evidence"
    assert _git(root, "tag", "-l") == "v0.1.1"
    assert R.FULLY_PROVEN in _git(root, "tag", "-l", "--format=%(contents)", "v0.1.1").splitlines()
    assert R.FULLY_PROVEN == "fully proven: full-test"
    for never in NEVER_UPLOADS:
        assert shell.count(never) == 0, never


def test_a_dirty_tree_is_refused_before_the_bar(tmp_path: Path):
    root = _system_repo(tmp_path)
    (root / "stray").write_text("x\n")
    shell = FakeShell(_answers(root))
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    assert "must be clean" in e.value.message and "?? stray" in e.value.message and "discard" in e.value.message
    assert shell.count("just test") == 0


def test_a_failed_bar_stops_the_release_with_its_own_exit_code(tmp_path: Path):
    root = _system_repo(tmp_path)
    shell = FakeShell([("just test", R.Done(3)), *_answers(root)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    assert e.value.code == 3 and e.value.message == "" and shell.count("publish-target-ready") == 1


# ------------------------------------------- the gate cannot pass unrun (specification 003, US1)

#: the soonest-expiring session's minutes, read: what a full proof's probes need to go on
MINUTES = ("session-minutes-left", R.Done(0, "120\n"))


def _then(*codes: int) -> Callable[[list[str]], object]:
    """An answer that changes between asks: the first ask gets ``codes[0]``, and so on; the last code stays."""
    asked: list[int] = []

    def answer(cmd: list[str]):
        asked.append(1)
        return R.Done(codes[min(len(asked), len(codes)) - 1])
    return answer


def _tagged_nothing(shell: FakeShell) -> None:
    for never in ("git tag -a", "git push", "bump-my-version bump", "uv lock", *NEVER_UPLOADS):
        assert shell.count(never) == 0, never


def _refused_full(root: Path, sibling: Path, *answers: tuple[str, object], target: str = "patch"):
    """A full release that its gate stops: the refusal, and the shell, which tagged and pushed nothing."""
    shell = FakeShell([*answers, MINUTES, *_answers(root)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell, sibling).release(target, "--full")
    _tagged_nothing(shell)
    return e.value, shell


def _gate_line(root: Path, tag: str) -> list[str]:
    """The names the tag message's `gate:` line carries."""
    lines = [ln for ln in _git(root, "tag", "-l", "--format=%(contents)", tag).splitlines() if ln.startswith("gate:")]
    assert len(lines) == 1, lines
    return re.findall(r"[\w.-]+", lines[0])


def test_a_full_release_whose_leg_runner_finds_docker_gone_stops_at_the_gate(tmp_path: Path):
    """SC-001's first half, US1 scenario 1: docker answered the probes and has stopped by the gate. The leg
    runner fails every leg docker stops, so the release stops at its gate naming them: nothing tagged,
    pushed or uploaded, and the checkout back on develop with main where it was."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    sibling = _sibling_repo(tmp_path)
    refs, remote, files = _refs(root), _refs(_remote(root)), _files(root)
    refused, shell = _refused_full(root, sibling, ("docker info", _then(0, 1)))
    stopped = [leg.name for leg in R.LEGS if "docker" in leg.needs]
    assert refused.code == 1 and all(name in refused.message for name in stopped), refused.message
    for name in stopped:                                                     # none of them ran
        assert shell.count(f"just {name}") == 0, name
    assert _head(root) == "develop" and _refs(root) == refs and _refs(_remote(root)) == remote and _files(root) == files


def test_the_full_gate_takes_its_evidence_from_test_mods_running_in_it_not_from_a_file(tmp_path: Path, monkeypatch):
    """Research R8 (R1 item 12): the reference holds `meta-state/mod-tests.yaml`, committed; that passes
    nothing. The gate passes only when the leg runner says test-mods ran in it; then the evidence that run
    wrote is the one committed there."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)
    _git(sibling, "add", "meta-state/mod-tests.yaml")
    _git(sibling, "commit", "-q", "-m", "the evidence of an earlier run")
    # test-mods fails: the file's presence passes nothing
    refused, shell = _refused_full(root, sibling, ("just test-mods", R.Done(1)))
    assert refused.code == 1 and "test-mods" in refused.message and shell.count("just test-mods") == 1
    # a run in which test-mods is not among the legs that ran: refused, naming it, though the file is there
    monkeypatch.setattr(R, "LEGS", tuple(leg for leg in R.LEGS if leg.name != "test-mods"))
    refused, shell = _refused_full(root, sibling)
    assert refused.code == 1 and "test-mods" in refused.message
    monkeypatch.undo()
    assert _git(sibling, "rev-list", "--count", "HEAD") == "2"               # nothing committed there either

    def mods(cmd: list[str]):                      # test-mods keeps an earlier pass unless told to re-test
        if "--force" in cmd:
            (sibling / "meta-state" / "mod-tests.yaml").write_text("results: {this: run}\n")
        return R.Done(0)
    shell = FakeShell([("just test-mods", mods), MINUTES, *_answers(root, new="0.1.1")])
    assert _family(root, shell, sibling).release("stage", "--full") == 0
    assert shell.count("just test-mods --strict --force") == 1
    assert _git(sibling, "log", "-1", "--format=%s") == "release 0.1.1: modification-test evidence"
    assert _git(sibling, "show", "HEAD:meta-state/mod-tests.yaml") == "results: {this: run}"


@pytest.mark.parametrize("word", ["without=docker", "without=reference", "without=test-mods", "nope", "--bar",
                                  "--podman"])
def test_no_release_command_takes_an_exclusion_or_a_word_it_does_not_know(tmp_path: Path, word: str):
    """FR-006: a release accepts no exclusion. `release`, `release-take` and the probes each refuse a word
    they do not know, by name, exit 2, before anything is asked or changed."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    sibling = _sibling_repo(tmp_path)
    refs, files = _refs(root), _files(root)
    shell = FakeShell([TAKE_TREE, MINUTES, *_answers(root)])
    family = _family(root, shell, sibling)
    read = len(shell.calls)
    for who, refusal, call in (("release", R.NOT_A_RELEASE_WORD, lambda: family.release("patch", "--full", word)),
                               ("release-take", R.NOT_A_TAKE_WORD, lambda: family.release_take("patch", "--full", word)),
                               ("release", R.NOT_A_PROBE_WORD, lambda: family.probes("full", word))):
        with pytest.raises(R.Refused) as e:
            call()
        assert e.value.code == 2 and e.value.message == f"{who}: " + refusal.format(word=word), who
    assert shell.calls[read:] == []
    assert _head(root) == "develop" and _refs(root) == refs and _files(root) == files
    assert R.main(["release", "patch", "--full", word, "--root", str(root), "--config-root", str(sibling)]) == 2
    assert R.main(["probes", "full", word, "--root", str(root), "--config-root", str(sibling)]) == 2


@pytest.mark.parametrize(("out", "rc"), [("", 1), ("", 0), ("soon\n", 0)])
def test_full_minutes_that_cannot_be_read_are_a_refusal_naming_the_probe(tmp_path: Path, out: str, rc: int):
    """Research R8 (R1 item 11): under the full proof, `session-minutes-left` failing or printing nothing
    it can read refuses, naming the probe, and never says SESSIONS_OK."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)
    said: list[str] = []
    with pytest.raises(R.Refused) as e:
        _family(root, FakeShell([("session-minutes-left", R.Done(rc, out))]), sibling, said=said).probes(True)
    assert e.value.code != 0 and "session-minutes-left" in e.value.message
    assert not any(R.SESSIONS_OK in line for line in said)


def test_the_tag_names_the_gate_that_ran(tmp_path: Path):
    """FR-008, research R9: the tag's message carries a `gate:` line naming the gate; the lighter check's
    two checks, or the full proof's full-test, its legs, none excluded and the evidence; under `--full`,
    `fully proven: full-test` as before."""
    root = _system_repo(tmp_path / "light")
    assert _family(root, FakeShell(_answers(root))).release("patch") == 0
    light = _gate_line(root, "v0.1.1.dev1")
    assert {"test", "test-quickstart"} <= set(light) and "full-test" not in light
    root = _system_repo(tmp_path / "full")
    sibling = _sibling_repo(tmp_path / "full")
    assert _family(root, FakeShell([MINUTES, *_answers(root, new="0.1.1")]), sibling).release("stage", "--full") == 0
    full = _gate_line(root, "v0.1.1")
    assert {"full-test", str(len(R.LEGS)), "none", "excluded", "mod-tests"} <= set(full), full
    assert {leg.name for leg in R.LEGS} <= set(full), full
    assert R.FULLY_PROVEN in _git(root, "tag", "-l", "--format=%(contents)", "v0.1.1").splitlines()


# ------------------- what can change in an hour, asked again after the gate (specification 003, US4)

SESSION_OUT = "session: aws-main (aws, profile noaa): EXPIRED at 2001-02-03T00:00:00+00:00\n"


def _on_ask(n: int, then: object) -> Callable[[list[str]], object]:
    """An answer that is ``Done(0)`` (with "120" for the minutes) until its ``n``th ask, then ``then``."""
    asked: list[int] = []

    def answer(cmd: list[str]):
        asked.append(1)
        return then if len(asked) >= n else R.Done(0, "120\n")
    return answer


def _stopped_after_the_gate(root: Path, shell: FakeShell, refused, refs: str, files: dict) -> None:
    """Stopped after the gate ran and before the bump: the checkout back on develop with main where it was,
    nothing bumped, tagged or pushed."""
    assert refused.code != 0 and refused.message.endswith("\n" + BACK), refused.message
    _tagged_nothing(shell)
    assert _head(root) == "develop" and _refs(root) == refs and _files(root) == files
    assert _git(_remote(root), "tag", "-l") == ""


def test_a_remote_that_moved_during_the_gate_stops_the_release_before_the_bump(tmp_path: Path):
    """US4 scenario 1, SC-005: a commit pushed to origin while the gate runs is found by the fetch after it."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    refs, files = _refs(root), _files(root)

    def gate(cmd: list[str]):                                    # someone else pushes develop during the gate
        _origin_ahead(root, "develop")
        return R.Done(0)
    shell = FakeShell([("just test-quickstart", gate), *_answers(root)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    fetches = [i for i, t in enumerate(shell.texts()) if t == "git fetch -q origin"]
    assert len(fetches) == 2 and fetches[1] > shell.first("just test-quickstart")
    assert e.value.message.startswith(f"release: {R.BEHIND_ORIGIN.format(remote='origin', branch='develop', count='1')}")
    _stopped_after_the_gate(root, shell, e.value, refs, files)


def test_a_full_release_asks_the_sessions_and_the_minutes_again_after_the_gate(tmp_path: Path):
    """US4 scenario 2, SC-001's second half: under `--full` the reference's preflight and the minutes are
    asked again between the gate and the bump; a session expired by then (preflight exit 2, naming it), or a
    token lapsed, stops the release there."""
    root = _system_repo(tmp_path / "ok")
    shell = FakeShell([MINUTES, *_answers(root, new="0.1.1")])
    assert _family(root, shell, _sibling_repo(tmp_path / "ok")).release("stage", "--full") == 0
    last_leg = max(i for i, t in enumerate(shell.texts()) if t.startswith("just test-mods"))
    for probe, asks in (("just preflight", 3), ("session-minutes-left", 2)):
        at = [i for i, t in enumerate(shell.texts()) if probe in t]
        assert len(at) == asks and last_leg < at[-1] < shell.first("bump-my-version bump"), probe
    for at, (answer, named) in enumerate(((("just preflight", _on_ask(3, R.Done(2, SESSION_OUT))), "aws-main"),
                                          (("session-minutes-left", _on_ask(2, R.Done(0, "-5\n"))), ""))):
        root = _system_repo(tmp_path / str(at), branch="develop", develop_ahead=True)
        sibling = _sibling_repo(tmp_path / str(at))
        refs, files = _refs(root), _files(root)
        refused, shell = _refused_full(root, sibling, answer)
        assert shell.count("just test-mods") == 1 and shell.count(answer[0]) == 3 - at       # stopped at that ask
        assert shell.count("publish-target-ready") == 1 and named in refused.message, refused.message
        _stopped_after_the_gate(root, shell, refused, refs, files)


def test_a_session_lapsing_during_the_gate_is_refused_with_its_renew_command(tmp_path: Path):
    """US1 scenario 2, FR-007 (T057): the refusal for a session that lapses during the gate names the session
    and how to renew it, because preflight's line for a lapsed session carries the plugin's `renew` and the
    release relays the `session:` lines; the minutes refusal points at `just preflight`, which then names it."""
    from datetime import datetime, timedelta, timezone

    from cs_image_system.engine.commands.preflight import SessionInfo
    renew = "aws sso login --profile noaa"
    now = datetime.now(timezone.utc)
    lapsed = SessionInfo("aws-main", "aws", "profile noaa", now - timedelta(minutes=5), renew=renew).line(now, 30)
    assert renew in lapsed
    root = _system_repo(tmp_path / "s", branch="develop", develop_ahead=True)
    refused, _ = _refused_full(root, _sibling_repo(tmp_path / "s"),
                               ("just preflight", _on_ask(3, R.Done(2, lapsed + "\n"))))
    assert "aws-main" in refused.message and renew in refused.message, refused.message
    root = _system_repo(tmp_path / "m", branch="develop", develop_ahead=True)
    refused, _ = _refused_full(root, _sibling_repo(tmp_path / "m"), ("session-minutes-left", _on_ask(2, R.Done(0, "-5\n"))))
    assert "just preflight" in refused.message, refused.message


def test_release_take_asks_the_references_preflight_before_the_bump_in_the_light_form(tmp_path: Path):
    """Research R8: the take needs the reference's sessions, so `release-take` asks its preflight after the
    gate and before the bump, light or full; a plain light release does not (the test of its real form)."""
    _, _, shell, _, fam = _take_world(tmp_path / "ok")
    assert fam.release_take("patch") == 0
    asks = [i for i, t in enumerate(shell.texts()) if t == "just preflight"]
    assert len(asks) == 1 and shell.first("just test-quickstart") < asks[0] < shell.first("bump-my-version bump")
    assert shell.count("session-minutes-left") == 0
    root, _, shell, _, fam = _take_world(tmp_path / "lapsed", ("just preflight", R.Done(2, SESSION_OUT)))
    refs, files = _refs(root), _files(root)
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch")
    assert "aws-main" in e.value.message and shell.count("just take") == 0
    _stopped_after_the_gate(root, shell, e.value, refs, files)


# --------------------------------------------------------- the advisory

def _proven(root: Path, tag: str) -> None:
    """A release tag at HEAD whose annotated message records a full proof, as `--full` writes it."""
    _git(root, "tag", "-a", tag, "-m", f"release {tag[1:]}", "-m", R.FULLY_PROVEN)


def _change(root: Path, rel: str) -> None:
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(path.read_text() + "x\n" if path.exists() else "x\n")
    _git(root, "add", rel)
    _git(root, "commit", "-q", "-m", f"change {rel}")
    _git(root, "push", "-q", "origin", "HEAD")


def _advice(said: list[str]) -> list[str]:
    head = "release: " + R.ADVISE.partition("{")[0]
    return [line for line in said if line.startswith(head)]


def test_the_advisory_matches_its_one_list():
    """The one constant: the runtimes' and identity plugins' sources, the release and take tooling (the
    families' overlay, the development pin's resolution and the sessions' minutes among it: the full proof
    alone runs each to its end), the starters' workflows, the contract and the SDK; a path elsewhere is not
    in it."""
    changed = ["packages/aws-runtime-plugin/src/x.py", "packages/posix-identity-plugin/pyproject.toml",
               "packages/docker-plugin/x.py", "scripts/release.py", "scripts/publish-dist", "scripts/release-watch",
               "scripts/with-released-families", "src/cs_image_system/extras.py", "scripts/dev-pin-resolves",
               "scripts/session-minutes-left",
               "docs/examples/_skeleton/Justfile", "docs/examples/complete/.github/workflows/ci.yml",
               "packages/contract/x.py", "packages/base/x.py", "packages/hashicorp-utils/x.py",
               "packages/tofu-roots/x.tf"]
    assert R.full_proof_paths(changed) == changed
    for elsewhere in ("docs/OPERATIONS.md", "packages/engine/x.py", "packages/packer-plugin/x.py", "scripts/isolated-run",
                      "docs/examples/complete/README.md", "tests/test_x.py", "packages/okta-opa-plugin/x.py"):
        assert R.full_proof_paths([elsewhere]) == [], elsewhere
    assert not any("okta" in entry for entry in R.FULL_PROOF_PATHS)          # spec 008 took it to its own repository


@pytest.mark.parametrize("dry", ["yes", "no"])
def test_the_advisory_names_a_listed_path_changed_since_the_newest_fully_proven_tag_and_never_refuses(
        tmp_path: Path, dry: str):
    """Measured from the newest tag whose message records a full proof, not from the newest tag; said
    before anything changes; the release goes on."""
    root = _system_repo(tmp_path)
    _proven(root, "v0.0.9")
    _change(root, "packages/contract/x.py")
    _git(root, "tag", "-a", "v0.1.0", "-m", "release 0.1.0")                 # newer, and not fully proven
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "origin", "develop")
    said: list[str] = []
    shell = FakeShell(_answers(root))
    assert _family(root, shell, said=said).release("patch", dry) == 0
    advice = _advice(said)
    assert len(advice) == 1 and "packages/contract/x.py" in advice[0] and "v0.0.9" in advice[0], said
    assert advice[0].endswith("; run with --full")
    assert said.index(advice[0]) < next(i for i, line in enumerate(said) if line.startswith("release: dry") or
                                        line == f"release: {R.VENV_OK}")    # before the move, the resync and the probes


def test_the_advisory_is_silent_when_nothing_listed_changed_and_under_full(tmp_path: Path):
    root = _system_repo(tmp_path)
    _proven(root, "v0.0.9")
    _change(root, "docs/OPERATIONS.md")
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "origin", "develop")
    said: list[str] = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch", "yes") == 0
    assert _advice(said) == []
    _change(root, "scripts/release.py")
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "origin", "develop")
    said = []
    assert _family(root, FakeShell([MINUTES, *_answers(root)]), _sibling_repo(tmp_path),
                   said=said).release("patch", "--full", "yes") == 0
    assert _advice(said) == []                                               # the full proof is what it would advise


def test_the_advisory_without_a_fully_proven_tag_measures_from_the_first_and_says_so(tmp_path: Path):
    root = _system_repo(tmp_path)
    said: list[str] = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch", "yes") == 0
    advice = _advice(said)
    assert len(advice) == 1 and advice[0].endswith("; run with --full")      # no tag at all: no measure, so advised
    assert R.NO_TAG in advice[0]
    # the advisory is never a refusal, and every placeholder in it is filled: not release-finish's refusal
    assert "{" not in advice[0] and "nothing was changed" not in advice[0] and "to finish" not in advice[0]
    _git(root, "tag", "-a", "v0.0.1", "-m", "release 0.0.1")
    _change(root, "packages/base/x.py")
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "origin", "develop")
    said = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch", "yes") == 0
    advice = _advice(said)
    assert len(advice) == 1 and "packages/base/x.py" in advice[0] and "v0.0.1" in advice[0]
    assert R.NEVER_PROVEN.partition("{")[0] in advice[0]


def test_release_take_into_an_applying_cycle_is_advised_a_full_proof(tmp_path: Path):
    """FR-002a: a take that pushes the reference's main starts an applying cycle there."""
    root, sibling, shell, said, fam = _take_world(tmp_path)
    _proven(root, "v0.0.9")
    assert fam.release_take("patch", "yes", "main") == 0
    advice = _advice(said)
    assert len(advice) == 1 and R.APPLYING in advice[0]
    said.clear()
    assert fam.release_take("patch", "yes") == 0 and _advice(said) == []


# ------------------------------------------------- the moves and the pushes

def test_from_develop_the_release_moves_to_main_cuts_pushes_and_comes_back(tmp_path: Path):
    """From develop: main checked out and fast-forwarded to develop, the venv synced before the probes,
    the release cut on main, main pushed with its tag, develop checked out, fast-forwarded and pushed,
    and the venv synced again as the last act. The remote is a scratch bare repository: the pushes are real."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    shell = FakeShell(_answers(root))
    said: list[str] = []
    fam = _family(root, shell, said=said)
    assert fam.release("patch") == 0
    assert _moves(shell) == [*MOVE, SYNC, *ENDING_MAIN]
    t = shell.texts()
    first_sync = t.index(" ".join(SYNC))
    assert t.index(" ".join(MOVE[1])) < first_sync < shell.first("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check") < shell.first(OWN)
    assert shell.first("git tag -a") < t.index(" ".join(ENDING_MAIN[0])) and t[-1] == " ".join(SYNC)
    head = _git(root, "rev-parse", "HEAD")
    assert _head(root) == "develop" and _git(root, "log", "-1", "--format=%s") == "release 0.1.1.dev1"
    for repo in (root, _remote(root)):
        assert _git(repo, "rev-parse", "main") == head == _git(repo, "rev-parse", "develop"), repo
        assert _git(repo, "tag", "-l") == "v0.1.1.dev1", repo
    assert said[-1] == R.RELEASED.format(version="0.1.1.dev1",
                                         pushed=fam.closing_line("main", "0.1.1.dev1"), branch="develop")


def test_from_main_the_release_pushes_main_with_its_tag_and_brings_develop_up(tmp_path: Path):
    root = _system_repo(tmp_path)
    shell = FakeShell(_answers(root))
    assert _family(root, shell).release("patch") == 0
    assert _moves(shell) == [SYNC, *ENDING_MAIN]                                # no move to make before the cut
    head = _git(root, "rev-parse", "HEAD")
    assert _head(root) == "develop"
    for repo in (root, _remote(root)):
        assert _git(repo, "rev-parse", "main") == head == _git(repo, "rev-parse", "develop"), repo
        assert _git(repo, "tag", "-l") == "v0.1.1.dev1", repo


def test_from_a_maintenance_branch_the_release_pushes_that_branch_and_leaves_develop(tmp_path: Path):
    root = _system_repo(tmp_path, branch="release/0.1", develop_ahead=True)
    remote = _remote(root)
    develop = [_git(repo, "rev-parse", "develop") for repo in (root, remote)]
    shell = FakeShell(_answers(root))
    said: list[str] = []
    fam = _family(root, shell, said=said)
    assert fam.release("patch") == 0
    assert _moves(shell) == [SYNC, *ENDING_MAINT] and _head(root) == "release/0.1"
    assert [_git(repo, "rev-parse", "develop") for repo in (root, remote)] == develop
    assert _git(remote, "rev-parse", "release/0.1") == _git(root, "rev-parse", "HEAD")
    assert _git(remote, "tag", "-l") == "v0.1.1.dev1"
    assert said[-1] == R.RELEASED.format(version="0.1.1.dev1",
                                         pushed=fam.closing_line("release/0.1", "0.1.1.dev1"), branch="release/0.1")
    assert fam.closing_line("release/0.1", "0.1.1.dev1") == " ".join(ENDING_MAINT[0])


@pytest.mark.parametrize(("branch", "pushes"), [
    ("main", [ENDING_MAIN[0], ENDING_MAIN[3]]),
    ("release/0.1", [ENDING_MAINT[0]]),
])
def test_the_push_names_the_branch_and_the_releases_own_tag_and_no_other(tmp_path: Path, branch: str,
                                                                        pushes: list[list[str]]):
    """GitHub starts no run for tags when more than three are pushed at once, so the release's tag goes up
    by name beside its branch: three annotated tags here that origin lacks stay here, and the release's
    own tag is the one origin receives."""
    root = _system_repo(tmp_path, branch=branch)
    for stray in ("s1-before", "s1-after", "checkpoint"):
        _git(root, "tag", "-a", stray, "-m", stray)
    shell = FakeShell(_answers(root))
    assert _family(root, shell).release("patch") == 0
    sent = [c for c in shell.calls if c[:2] == ["git", "push"]]
    assert sent == pushes and sent[0] == ["git", "push", "origin", branch, "v0.1.1.dev1"]
    assert not any("--follow-tags" in c or "--tags" in c for c in sent)
    assert _git(_remote(root), "tag", "-l") == "v0.1.1.dev1"
    assert _git(root, "tag", "-l").split() == ["checkpoint", "s1-after", "s1-before", "v0.1.1.dev1"]


def _second_ask_fails() -> Callable[[list[str]], object]:
    """publish-target-ready: ready when first asked, "not now" when asked again after the bar."""
    asked: list[int] = []

    def ready(cmd: list[str]):
        asked.append(1)
        return R.Done(0 if len(asked) == 1 else R.NOT_NOW)
    return ready


def _sync_fails(cmd: list[str]):
    return R.Done(4 if cmd == SYNC else 0)


@pytest.mark.parametrize(("where", "answer", "code", "said"), [
    ("the venv", ("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check", R.Done(1)), 1, None),
    ("the resync", ("uv sync", _sync_fails), 4, f"release: {R.SYNC_FAILED}"),
    ("a probe", (OWN, R.Done(1)), 1, f"release: {R.UNBUMPED}"),
    ("the bar", ("just test", R.Done(3)), 3, ""),
    ("the index again", ("publish-target-ready", _second_ask_fails()), R.NOT_NOW, None),
])
def test_a_refusal_before_the_bump_returns_to_develop_with_main_where_it_was(tmp_path: Path, where: str, answer,
                                                                              code: int, said: str | None):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    refs, remote, files = _refs(root), _refs(_remote(root)), _files(root)
    shell = FakeShell([answer, *_answers(root)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    assert e.value.code == code, where
    if said is not None:
        assert e.value.message == (said + "\n" if said else "") + BACK, where
    assert e.value.message.endswith("\n" + BACK) or e.value.message == BACK, where
    assert _moves(shell) == [*MOVE, SYNC, ["git", "checkout", "develop"]], where
    assert shell.count("bump-my-version bump") == 0
    assert _head(root) == "develop" and _refs(root) == refs and _refs(_remote(root)) == remote, where
    assert _files(root) == files and _git(root, "status", "--porcelain") == ""
    if where == "the venv":                                                    # the refusal names the checkout
        assert str(R.REPO) in e.value.message


def test_main_that_cannot_fast_forward_to_develop_is_refused_on_develop(tmp_path: Path):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    _git(root, "checkout", "-q", "main")
    (root / "b").write_text("main alone\n")
    _git(root, "add", "b")
    _git(root, "commit", "-q", "-m", "main's own")
    _git(root, "checkout", "-q", "develop")
    refs = _refs(root)
    for dry in ("no", "yes"):
        shell = FakeShell(_answers(root))
        with pytest.raises(R.Refused) as e:
            _family(root, shell).release("patch", dry)
        assert e.value.message == f"release: {R.NO_FAST_FORWARD.format(cut='main')}" and e.value.code == 1, dry
        assert _moves(shell) == [] and _head(root) == "develop" and _refs(root) == refs, dry


@pytest.mark.parametrize(("ref", "at"), [("refs/heads/main", 0), ("refs/heads/develop", 3)])
def test_a_failed_push_names_release_finish_which_finishes_the_rest_once(tmp_path: Path, ref: str, at: int):
    """The version is committed and tagged here, and reaches the index only by its tag's push. A push after
    the tag refused: nothing after it runs, and the refusal names the failed push, `just release-finish
    <version>` and whether the tag is up. `finish` then runs only the steps not yet done, and run again,
    none; it refuses a version with no local tag."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    _refuse_pushes_to(root, ref)
    shell = FakeShell(_answers(root))
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    version, remote = "0.1.1.dev1", _remote(root)
    assert e.value.code != 0 and " ".join(ENDING_MAIN[at]) in e.value.message
    assert R.FINISH.format(version=version) in e.value.message
    assert (R.TAG_UP in e.value.message, R.TAG_DOWN in e.value.message) == (at > 0, at == 0)
    assert _moves(shell) == [*MOVE, SYNC, *ENDING_MAIN[:at + 1]]
    assert _git(root, "tag", "-l") == f"v{version}" and _git(root, "log", "-1", "--format=%s") == f"release {version}"
    assert _head(root) == ("main" if at == 0 else "develop")
    assert (_git(remote, "tag", "-l") == f"v{version}") == (at > 0)                 # main and its tag went up first

    (remote / "hooks" / "pre-receive").unlink()                                      # the remote takes pushes again
    behind = FakeShell([("--check", R.Done(1))])                                     # and the venv is behind
    assert _family(root, behind).finish(version) == 0
    assert _moves(behind) == ENDING_MAIN[at:]                                        # the steps done are skipped
    head = _git(root, "rev-parse", "HEAD")
    assert _head(root) == "develop"
    for repo in (root, remote):
        assert _git(repo, "rev-parse", "main") == head == _git(repo, "rev-parse", "develop"), repo
        assert _git(repo, "tag", "-l") == f"v{version}", repo
    refs = _refs(remote)
    again = FakeShell()
    assert _family(root, again).finish(version) == 0
    assert _moves(again) == [] and _refs(remote) == refs                             # safe to run again

    untagged = FakeShell()
    with pytest.raises(R.Refused) as e:
        _family(root, untagged).finish("0.1.2.dev1")
    assert e.value.code != 0 and not any(c[:2] == ["git", "push"] for c in untagged.calls)
    assert "v0.1.2.dev1" in str(e.value) and "{" not in str(e.value)              # its own refusal, filled
    assert _moves(untagged) == [] and _refs(remote) == refs


def test_a_failed_push_with_an_unasked_origin_says_so_and_names_release_finish(tmp_path: Path):
    """The push after the tag refused, and origin then not answering `git ls-remote`: the refusal says
    whether the tag is up cannot be told, neither up nor down, and still names `just release-finish`."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    _refuse_pushes_to(root, "refs/heads/main")
    shell = _NoLsRemote(_answers(root))
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    assert e.value.code != 0 and R.TAG_UNKNOWN in e.value.message
    assert R.TAG_UP not in e.value.message and R.TAG_DOWN not in e.value.message
    assert R.FINISH.format(version="0.1.1.dev1") in e.value.message
    assert _moves(shell) == [*MOVE, SYNC, ENDING_MAIN[0]]


@pytest.mark.parametrize("branch", ["develop", "main"])
def test_a_failure_between_the_bump_and_the_tag_names_the_way_back_and_runs_none_of_it(tmp_path: Path, branch: str):
    """The bump wrote its files and failed: the refusal names the commands that return the checkout (the
    tree reset to the commit the bump started from; from develop, develop checked out and main put back),
    and runs none of them; run by hand, they return every ref and every file."""
    root = _system_repo(tmp_path, branch=branch, develop_ahead=branch == "develop")
    refs, files = _refs(root), _files(root)
    old = _git(root, "rev-parse", "main")
    base = _git(root, "rev-parse", "develop" if branch == "develop" else "HEAD")

    def bump(cmd: list[str]):
        _bump_writer(root, "0.1.1.dev1")(cmd)
        return R.Done(3)
    shell = FakeShell([("bump-my-version bump", bump), *_answers(root)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    back = [["git", "reset", "--hard", base]]
    if branch == "develop":
        back += [["git", "checkout", "develop"], ["git", "branch", "-f", "main", old]]
    assert e.value.code == 3 and _git(root, "tag", "-l") == ""
    for cmd in back:
        assert shlex.join(cmd) in e.value.message, cmd
        assert cmd not in shell.calls, cmd
    assert shell.count("git reset") == 0 and shell.count("git branch -f") == 0
    for cmd in back:
        _git(root, *cmd[1:])
    assert _head(root) == branch and _refs(root) == refs and _files(root) == files
    assert _git(root, "status", "--porcelain") == ""


@pytest.mark.parametrize(("branch", "lines"), [("develop", [*MOVE, SYNC, *ENDING_MAIN]), ("main", [SYNC, *ENDING_MAIN]),
                                               ("release/0.1", [SYNC, *ENDING_MAINT])])
def test_the_dry_form_names_every_move_and_push_and_changes_no_ref_and_no_file(tmp_path: Path, branch: str,
                                                                               lines: list[list[str]]):
    root = _system_repo(tmp_path, branch=branch, develop_ahead=branch != "main")
    refs, remote, files = _refs(root), _refs(_remote(root)), _files(root)
    shell = FakeShell(_answers(root))
    said: list[str] = []
    assert _family(root, shell, said=said).release("patch", "yes") == 0
    would = _would_lines(said)
    assert would == _would(lines)
    # in the real form's order: the move and the resync, the probes, what the release does, the pushes
    plan = _dry_plan(said)
    ending = len(lines) - (5 if branch != "release/0.1" else 2)
    assert said.index(would[ending - 1]) < said.index(f"release: {R.VENV_OK}") < said.index(plan) \
        < said.index(would[ending])
    assert f"on {'main' if branch == 'develop' else branch}," in plan
    assert _moves(shell) == [] and shell.count("bump-my-version bump") == 0 and shell.count("just test") == 0
    assert _head(root) == branch and _refs(root) == refs and _refs(_remote(root)) == remote
    assert _files(root) == files and _git(root, "status", "--porcelain") == ""


def test_the_dry_form_says_a_venv_behind_the_checkout_and_goes_on(tmp_path: Path):
    """The real form syncs the venv before it asks, so the dry form says it is behind rather than refusing."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    said: list[str] = []
    shell = FakeShell([("uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check", R.Done(1)), *_answers(root)])
    assert _family(root, shell, said=said).release("patch", "yes") == 0
    assert f"release: {R.VENV_WILL_SYNC}" in said and f"release: {R.VENV_OK}" not in said
    assert _moves(shell) == [] and _head(root) == "develop"


def test_a_checkout_with_no_remote_is_refused_before_anything_changes(tmp_path: Path):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True, remote=False)
    refs = _refs(root)
    for dry in ("yes", "no"):
        shell = FakeShell(_answers(root))
        with pytest.raises(R.Refused) as e:
            _family(root, shell).release("patch", dry)
        assert e.value.message == f"release: {R.NO_REMOTE.format(remote='origin')}", dry
        assert _moves(shell) == [] and _refs(root) == refs and _head(root) == "develop", dry


# ------------------------------------------------------- the fetch probe

def _origin_ahead(root: Path, branch: str) -> None:
    """Someone else's push: one commit on ``branch`` in the scratch remote that the checkout lacks."""
    other = root.parent / f"other-{branch.replace('/', '-')}"
    _git(root.parent, "clone", "-q", "-b", branch, str(_remote(root)), str(other))
    (other / "theirs").write_text(f"{branch}\n")
    _git(other, "add", "theirs")
    _git(other, "commit", "-q", "-m", "theirs")
    _git(other, "push", "-q", "origin", branch)


@pytest.mark.parametrize(("start", "ahead"), [("develop", "main"), ("develop", "develop"), ("main", "main"),
                                              ("main", "develop"), ("release/0.1", "release/0.1")])
@pytest.mark.parametrize("dry", ["no", "yes"])
def test_origin_holding_commits_a_pushed_branch_lacks_is_refused_before_anything_changes(tmp_path: Path, start: str,
                                                                                         ahead: str, dry: str):
    root = _system_repo(tmp_path, branch=start, develop_ahead=start != "main")
    _origin_ahead(root, ahead)
    refs, files = _refs(root), _files(root)
    shell = FakeShell(_answers(root))
    said: list[str] = []
    with pytest.raises(R.Refused) as e:
        _family(root, shell, said=said).release("patch", dry)
    assert e.value.message == f"release: {R.BEHIND_ORIGIN.format(remote='origin', branch=ahead, count='1')}"
    assert e.value.code == 1 and shell.count("git fetch -q origin") == 1
    for never in ("uv sync", "just test", "bump-my-version bump", "uv lock", "just build", "publish-dist",
                  "git push", "git checkout"):
        assert shell.count(never) == 0, never
    assert _moves(shell) == [] and _head(root) == start and _refs(root) == refs and _files(root) == files
    assert _git(root, "status", "--porcelain") == "" and not _would_lines(said)


def test_a_maintenance_release_asks_its_own_branch_alone(tmp_path: Path):
    """develop is never pushed by a maintenance release, so origin's develop ahead of it is no concern."""
    root = _system_repo(tmp_path, branch="release/0.1", develop_ahead=True)
    _origin_ahead(root, "develop")
    said: list[str] = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch") == 0
    assert f"release: {R.LEVEL_WITH_ORIGIN.format(remote='origin', branches='release/0.1')}" in said


def test_a_local_branch_ahead_of_origin_passes_and_is_pushed(tmp_path: Path):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    (root / "mine").write_text("not yet pushed\n")
    _git(root, "add", "mine")
    _git(root, "commit", "-q", "-m", "mine")
    said: list[str] = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch") == 0
    assert f"release: {R.LEVEL_WITH_ORIGIN.format(remote='origin', branches='main or develop')}" in said
    assert _git(_remote(root), "rev-parse", "develop") == _git(root, "rev-parse", "HEAD")


def test_the_dry_form_fetches_and_says_origin_holds_nothing_the_pushes_lack(tmp_path: Path):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    said: list[str] = []
    shell = FakeShell(_answers(root))
    assert _family(root, shell, said=said).release("patch", "yes") == 0
    level = f"release: {R.LEVEL_WITH_ORIGIN.format(remote='origin', branches='main or develop')}"
    assert shell.count("git fetch -q origin") == 1 and said.index(level) < said.index(_dry_plan(said))
    _git(root, "remote", "set-url", "origin", str(tmp_path / "gone.git"))
    with pytest.raises(R.Refused) as e:
        _family(root, FakeShell(_answers(root))).release("patch", "yes")
    assert e.value.message == f"release: {R.NO_FETCH.format(remote='origin')}"


@pytest.mark.parametrize("form", ["dry", "real"])
def test_the_local_annotated_tags_origin_lacks_are_named_as_staying_behind(tmp_path: Path, form: str):
    """Informational: the ending pushes the release's own tag alone, so a local annotated tag origin lacks
    stays here, and the probe names it before the cut; a tag origin holds and a lightweight one are not named."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    for stray in ("s1-before", "checkpoint", "pushed"):
        _git(root, "tag", "-a", stray, "-m", stray)
    _git(root, "tag", "light")
    _git(root, "push", "-q", "origin", "pushed")
    said: list[str] = []
    shell = FakeShell(_answers(root))
    assert _family(root, shell, said=said).release("patch", "yes" if form == "dry" else "no") == 0
    who = "release"
    behind = f"{who}: {R.TAGS_BEHIND.format(remote='origin', version='0.1.1.dev1', tags='checkpoint, s1-before')}"
    level = next(line for line in said if line.startswith(f"{who}: ") and "(fetched)" in line)
    assert said.index(level) < said.index(behind) and shell.count("git ls-remote --tags origin") == 1
    if form == "dry":
        assert said.index(behind) < said.index(_dry_plan(said))
    assert sorted(_git(_remote(root), "tag", "-l").split()) == (["pushed"] if form == "dry" else ["pushed", "v0.1.1.dev1"])


class _NoLsRemote(FakeShell):
    """origin answers the fetch but not ``git ls-remote``."""

    def __call__(self, cmd: list[str], **kw):
        if cmd[:2] == ["git", "ls-remote"]:
            self.calls.append(list(cmd))
            return R.Done(128, "", "fatal: unable to access origin\n")
        return super().__call__(cmd, **kw)


def test_no_tag_origin_lacks_says_none_and_an_unasked_origin_is_no_refusal(tmp_path: Path):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    said: list[str] = []
    assert _family(root, FakeShell(_answers(root)), said=said).release("patch", "yes") == 0
    assert f"release: {R.TAGS_BEHIND.format(remote='origin', version='0.1.1.dev1', tags='none')}" in said
    said = []
    shell = _NoLsRemote(_answers(root))
    assert _family(root, shell, said=said).release("patch", "yes") == 0
    unasked = R.TAGS_UNASKED.format(remote="origin", reason="fatal: unable to access origin", version="0.1.1.dev1")
    assert f"release: {unasked}" in said and said.index(f"release: {unasked}") < said.index(_dry_plan(said))


# ------------------------------------------------------------ release-take

TAKE_TREE = ("just --summary", R.Done(0, "init build test take record\n"))


def _take_world(tmp_path: Path, *answers, slept: list[float] | None = None):
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    sibling = _sibling_repo(tmp_path)
    shell = FakeShell([*answers, TAKE_TREE, *_answers(root)])
    said: list[str] = []
    return root, sibling, shell, said, _family(root, shell, sibling, said=said, slept=slept)


@pytest.mark.parametrize("words", [(), ("main",)])
def test_release_take_releases_then_takes_the_version_it_read_back_in_the_live_configuration(tmp_path: Path,
                                                                                             words: tuple[str, ...]):
    root, sibling, shell, said, fam = _take_world(tmp_path)
    assert fam.release_take("patch", *words) == 0
    take = ["just", "take", "0.1.1.dev1", *words]
    at = shell.calls.index(take)
    assert shell.cwds[at] == sibling and at == len(shell.calls) - 1                 # the last act, in the configuration
    assert shell.envs[at] == {**fam.env, "UV_REFRESH": "1"}                          # the index asked afresh
    assert "UV_REFRESH" not in fam.env                                              # by the take alone
    assert all(e is None or "UV_REFRESH" not in e for i, e in enumerate(shell.envs) if i != at)
    last_sync = max(i for i, t in enumerate(shell.texts()) if t == " ".join(SYNC))
    assert shell.first("git push origin develop") < last_sync < at                  # after the release's whole ending
    assert shell.first("just --summary") < shell.first("git fetch")                  # the configuration asked first
    reads = [i for i, t in enumerate(shell.texts()) if "show current_version" in t]
    assert reads[-1] > shell.first("git tag -a")                                     # read back after the cut
    main = R.TAKEN_MAIN if words else ""
    assert said[-1] == "release-take: " + R.TAKEN.format(version="0.1.1.dev1", root=sibling, main=main)
    assert _git(root, "tag", "-l") == "v0.1.1.dev1"


NOT_YET_TOFU = R.Done(1, "index-knows: not installable: Because there is no version of "
                         "cs-image-system-tofu-roots==0.2.4 and you require it, we can conclude that your "
                         "requirements are unsatisfiable.\n")
NOT_YET_KIT = R.Done(1, "index-knows: not installable: Because there is no version of cs-image-system-kit==0.2.5 "
                        "and you require it, we can conclude that your requirements are unsatisfiable.\n")
UNANSWERED = R.Done(2, "", "index-knows: cannot reach the index: error sending request for url "
                           "(https://test.pypi.org/simple/cs-image-system/)\n")
UV_REFUSED = R.Done(2, "", "index-knows: uv could not ask (exit 2): error: unexpected argument '--refresh' found\n")
YES = R.Done(0)


def _installable(*answers: object, cycle: bool = False) -> Callable[[list[str]], object]:
    """scripts/index-knows --installable: the answers in turn, then the last one from then on (``cycle``:
    the answers in turn again)."""
    asked: list[int] = []

    def knows(cmd: list[str]):
        asked.append(1)
        return answers[(len(asked) - 1) % len(answers) if cycle else min(len(asked), len(answers)) - 1]
    return knows


def _asks(shell) -> list[int]:
    return [i for i, c in enumerate(shell.calls) if "index-knows" in " ".join(c)]


def test_release_take_takes_only_after_two_installable_answers_in_a_row(tmp_path: Path):
    """The tag's push publishes, in CI; the take installs the umbrella with its extras from TestPyPI, so the
    wait asks scripts/index-knows --installable of the whole release (`cs-image-system[all]`) until it
    resolves twice in a row, one interval apart, and only then takes."""
    slept: list[float] = []
    root, sibling, shell, said, fam = _take_world(
        tmp_path, ("index-knows", _installable(NOT_YET_TOFU, YES, NOT_YET_TOFU, YES, YES)), slept=slept)
    assert fam.release_take("patch") == 0
    asks = _asks(shell)
    assert len(asks) == 5 and slept == [fam.index_interval] * 4
    for at in asks:
        cmd = shell.calls[at]
        assert cmd[cmd.index("--installable") + 1:] == ["cs-image-system[all]==0.1.1.dev1"]
    take = shell.calls.index(["just", "take", "0.1.1.dev1"])
    assert shell.first("git push origin main") < asks[0] and asks[-1] < take and shell.count("just take") == 1


def test_release_take_says_each_new_reason_it_waits_on_and_no_other(tmp_path: Path):
    """A line naming the package the installer's reason names, each time that reason changes (FR-003)."""
    root, sibling, shell, said, fam = _take_world(
        tmp_path, ("index-knows", _installable(NOT_YET_TOFU, NOT_YET_TOFU, NOT_YET_KIT, NOT_YET_KIT, YES, YES)))
    assert fam.release_take("patch") == 0
    tofu = [i for i, s in enumerate(said) if "cs-image-system-tofu-roots==0.2.4" in s]
    kit = [i for i, s in enumerate(said) if "cs-image-system-kit==0.2.5" in s]
    assert len(tofu) == 1 and len(kit) == 1 and tofu[0] < kit[0]
    assert all(s.startswith("release-take: ") for s in (said[tofu[0]], said[kit[0]]))
    assert len(_asks(shell)) == 6 and shell.count("just take") == 1


@pytest.mark.parametrize("answers", [(NOT_YET_KIT,), (YES, NOT_YET_KIT)], ids=["never", "yes-no-in-turn"])
def test_release_take_that_never_installs_twice_runs_no_take_and_says_why_and_how_to_finish(
        tmp_path: Path, answers: tuple[object, ...]):
    """At the bound, with the last answer no: refused (exit 1) with the installer's reason, the release
    done, and the one command that finishes the take; no take ran. Yes and no in turn never takes."""
    slept: list[float] = []
    root, sibling, shell, said, fam = _take_world(tmp_path, ("index-knows", _installable(*answers, cycle=True)),
                                                  slept=slept)
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch", "main")
    assert e.value.code == 1 and e.value.message == "release-take: " + R.NOT_INSTALLABLE.format(
        version="0.1.1.dev1", minutes=fam.index_wait_minutes, root=sibling,
        command="UV_REFRESH=1 just take 0.1.1.dev1 main", reason=NOT_YET_KIT.out.strip())
    assert "cs-image-system-kit==0.2.5" in e.value.message
    assert sum(slept) >= fam.index_wait_minutes * 60 and len(_asks(shell)) == len(slept) + 1
    assert shell.count("just take") == 0 and _git(_remote(root), "tag", "-l") == "v0.1.1.dev1"   # released and pushed


@pytest.mark.parametrize("unanswered", [UNANSWERED, UV_REFUSED], ids=["index-unreachable", "uv-refused"])
def test_release_take_counts_an_unanswered_testpypi_as_not_yet_and_says_so_at_the_bound(tmp_path: Path,
                                                                                         unanswered: Any):
    """index-knows exit 2 (the question could not be asked: TestPyPI unreachable, or uv refused it): not yet,
    within the same bound; the refusal carries index-knows' own error rather than naming a package (the Edge
    Case)."""
    slept: list[float] = []
    root, sibling, shell, said, fam = _take_world(tmp_path, ("index-knows", unanswered), slept=slept)
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch")
    assert e.value.code == 1 and e.value.message == "release-take: " + R.NOT_ANSWERED.format(
        version="0.1.1.dev1", minutes=fam.index_wait_minutes, root=sibling,
        command="UV_REFRESH=1 just take 0.1.1.dev1", reason=unanswered.err.strip())
    assert unanswered.err.strip() in e.value.message
    assert len(_asks(shell)) > 2 and sum(slept) >= fam.index_wait_minutes * 60
    assert shell.count("just take") == 0 and _git(_remote(root), "tag", "-l") == "v0.1.1.dev1"


def test_release_take_refusing_at_the_bound_keeps_the_resolvers_last_reason_over_a_late_unanswered_ask(
        tmp_path: Path):
    """The installer named a package; only the asks at the end go unanswered (exit 2). At the bound the refusal
    still names that package and the resolver's reason (FR-003), not "did not answer"."""
    slept: list[float] = []
    root, sibling, shell, said, fam = _take_world(
        tmp_path, ("index-knows", _installable(NOT_YET_KIT, NOT_YET_KIT, UNANSWERED)), slept=slept)
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch")
    assert e.value.code == 1 and e.value.message == "release-take: " + R.NOT_INSTALLABLE.format(
        version="0.1.1.dev1", minutes=fam.index_wait_minutes, root=sibling,
        command="UV_REFRESH=1 just take 0.1.1.dev1", reason=NOT_YET_KIT.out.strip())
    assert "cs-image-system-kit==0.2.5" in e.value.message and len(_asks(shell)) > 3
    assert shell.count("just take") == 0


def test_a_release_that_refuses_or_fails_runs_no_take(tmp_path: Path):
    root, _, shell, _, fam = _take_world(tmp_path / "a")
    (root / "stray").write_text("x\n")
    with pytest.raises(R.Refused, match="must be clean"):
        fam.release_take("patch")
    assert shell.count("just take") == 0
    _, _, shell, _, fam = _take_world(tmp_path / "b", ("just test", R.Done(3)))
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch")
    assert e.value.code == 3 and shell.count("just take") == 0


def test_a_take_that_stops_says_the_release_is_done_and_how_to_finish(tmp_path: Path):
    root, sibling, shell, _, fam = _take_world(tmp_path, ("just take", R.Done(1)))
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch", "main")
    assert e.value.code == 1 and e.value.message == "release-take: " + R.TAKE_STOPPED.format(
        version="0.1.1.dev1", root=sibling, rc=1, command="UV_REFRESH=1 just take 0.1.1.dev1 main")
    assert _git(_remote(root), "tag", "-l") == "v0.1.1.dev1"                         # the release itself went through


def test_the_dry_release_take_is_the_dry_release_then_the_take_it_would_run(tmp_path: Path):
    root, sibling, shell, said, fam = _take_world(tmp_path)
    refs, files = _refs(root), _files(root)
    assert fam.release_take("patch", "yes", "main") == 0
    assert _dry_plan(said) in said and said[-1] == "release-take: " + R.WOULD.format(
        command=f"cd {sibling} && UV_REFRESH=1 just take 0.1.1.dev1 main")
    assert "index-knows --installable cs-image-system[all]==0.1.1.dev1" in said[-2]  # the wait for TestPyPI, first
    assert shell.count("just take") == 0 and shell.count("bump-my-version bump") == 0 and _moves(shell) == []
    assert shell.count("index-knows") == 0
    assert _refs(root) == refs and _files(root) == files


def test_release_take_refuses_a_word_or_a_configuration_it_cannot_take_in_before_anything(tmp_path: Path):
    _, _, shell, _, fam = _take_world(tmp_path / "a")
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch", "mian")
    assert e.value.code == 2 and e.value.message == "release-take: " + R.NOT_A_TAKE_WORD.format(word="mian")
    root, sibling, shell, _, fam = _take_world(tmp_path / "b", ("just --summary", R.Done(0, "init build\n")))
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch")
    assert e.value.message.startswith("release-take: no live configuration to take")
    assert shell.count("git fetch") == 0 and shell.count("publish-target-ready") == 0
    unconfigured = _family(root, FakeShell([TAKE_TREE, *_answers(root)]), tmp_path / "nowhere")
    with pytest.raises(R.Refused, match="nothing was changed"):
        unconfigured.release_take("patch")


# ------------------------------------------------------------------ main

def test_main_runs_the_family_from_the_working_directory_and_prints_a_refusal(tmp_path: Path, capsys, monkeypatch):
    monkeypatch.delenv("CSIS_CONFIG_ROOT", raising=False)
    root = _system_repo(tmp_path / "f", branch="feature/x")
    monkeypatch.chdir(root)
    assert R.main(["release", "patch", "yes"]) == 1
    assert "this checkout is on 'feature/x'" in capsys.readouterr().out
    behind = _system_repo(tmp_path / "b", develop_ahead=True)
    assert R.main(["release", "patch", "--full", "yes", "--root", str(behind)]) == 1
    assert "--ff-only develop" in capsys.readouterr().out
    # past the guard on its own branch: whatever stops it next (no project here), it is not the branch
    assert R.main(["release", "patch", "yes", "--release-branch", "feature/x"]) != 0
    assert "nothing was changed" not in capsys.readouterr().out
    assert R.main(["release", "patch", "pypi", "yes"]) == 2                 # the standing decision, before the branch
    assert "TestPyPI until 1.0" in capsys.readouterr().out
    for bare in ("release", "finish"):                                      # each needs its version
        with pytest.raises(SystemExit):
            R.main([bare])
    assert R.main(["finish", "9.9.9"]) == 1                                 # no such tag here
    for flag in ("--full", "--podman", "--bar"):                            # finish takes no flag
        with pytest.raises(SystemExit) as stop:
            R.main(["finish", "9.9.9", flag])
        assert stop.value.code == 2, flag
    for gone in ("push", "publish", "release-finish"):                      # the release uploads nothing itself
        with pytest.raises(SystemExit):
            R.main([gone])


def _plan(*args: str) -> list[str]:
    """The commands `just -n` says the recipe would run, one per line."""
    r = subprocess.run(["just", "-n", *args], cwd=REPO, capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return [line for line in r.stderr.splitlines() if line.strip()]


def test_the_recipes_are_wrappers_over_the_script():
    """`just --summary` names the three recipes (and not `publish`: the
    release uploads nothing, its tag's push publishes), and each one's plan
    is the one command that runs the script with the recipe's arguments;
    `release`, `release-take` and `release-finish` pass the release branch
    and the configuration root, the probes the root alone."""
    if not os.access(SCRIPT, os.X_OK):
        pytest.fail("scripts/release.py is run as a script")
    summary = subprocess.run(["just", "--summary"], cwd=REPO, capture_output=True, text=True).stdout.split()
    assert {"release", "release-take", "release-finish"} <= set(summary) and "publish" not in summary
    script = f'python "{SCRIPT}" '
    for args, call in ((("release", "patch", "--full", "yes"),
                        'release "patch" --full yes --release-branch "main" --config-root '),
                       (("release", "patch"), 'release "patch" --release-branch "main" --config-root '),
                       (("release-take", "patch", "main"),
                        'release-take "patch" main --release-branch "main" --config-root '),
                       (("release-finish", "0.1.1"), 'finish "0.1.1" --release-branch "main" --config-root '),
                       (("_release-probes", "full"), 'probes "full" --config-root ')):
        plan = _plan(*args)
        assert len(plan) == 1, (args, plan)                                    # a wrapper, not a program
        line = " ".join(plan[0].split())                                       # no words: the line has a double space
        assert line.startswith("uv run --no-sync --project ") and script + call in line, (args, plan)


SURFACE_CHECK = "just surface-check"
SURFACE_LINE = "cs_image_system.base: cs_image_system.base.models.thing:Thing was removed from the surface"


def test_a_surface_changed_without_its_version_number_is_refused_before_the_gate(tmp_path: Path):
    """`just surface-check` failing is an entry of a declared surface removed or altered while the library's
    middle number stands still. The release stops at the probes, with the entry said: no gate, no bump, no
    tag, the tree as it was. Passing, the probe says nothing."""
    root = _system_repo(tmp_path)
    sibling = _sibling_repo(tmp_path)
    shell = FakeShell([(SURFACE_CHECK, R.Done(1, SURFACE_LINE + "\n")), (OWN, R.Done(0, OWN_LINE + "\n")), *_answers(root)])
    said: list[str] = []
    with pytest.raises(R.Refused) as e:
        _family(root, shell, sibling, said=said).release("patch")
    assert e.value.code == 1 and e.value.message == f"release: {R.SURFACE}" and SURFACE_LINE in said
    assert shell.first(OWN) < shell.first(SURFACE_CHECK)
    for never in ("just test", "bump-my-version bump", "uv lock", *NEVER_UPLOADS):
        assert shell.count(never) == 0, never
    assert _git(root, "status", "--porcelain") == "" and _git(root, "tag", "-l") == ""



def test_a_release_to_the_test_index_without_docker_is_refused_first(tmp_path: Path):
    """The test index's gate runs the quickstart page's run
    (test-quickstart), which needs the daemon: a release finds it missing
    before the bar, with nothing changed."""
    root = _system_repo(tmp_path)
    shell = FakeShell([("docker info", R.Done(1))])
    said: list[str] = []
    with pytest.raises(R.Refused) as e:
        _family(root, shell, said=said).probes()
    assert "docker" in e.value.message and "test-quickstart" in e.value.message
    assert "nothing was changed" in e.value.message and shell.count("just test") == 0


def test_a_release_pins_the_released_families_exactly_then_restores_their_ranges(tmp_path: Path):
    """Specification 013, D1: the release commit and its tag name each
    released-elsewhere name exactly at the newest TestPyPI release inside its
    range; the commit after the tag puts the ranges back, the tree's own
    between releases."""
    root = _system_repo(tmp_path)
    pyproject = root / "pyproject.toml"
    pyproject.write_text(pyproject.read_text() + '\n[project.optional-dependencies]\nfam = ["x-fam>=0.2,<0.3"]\n'
                         'all = ["x-fam>=0.2,<0.3"]\n')
    _git(root, "commit", "-qam", "a family released elsewhere")               # on main, checked out
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "-f", "origin", "develop", "main")
    shell = FakeShell([*_answers(root), ("with-released-families --newest test", R.Done(0, "x-fam==0.2.1\n"))])
    assert _family(root, shell).release("patch") == 0
    tagged = _git(root, "show", "v0.1.1.dev1:pyproject.toml")
    assert tagged.count('"x-fam==0.2.1"') == 2 and ">=0.2,<0.3" not in tagged
    assert _git(root, "show", "HEAD:pyproject.toml").count('"x-fam>=0.2,<0.3"') == 2
    assert _git(root, "log", "-2", "--format=%s").splitlines() == [
        "after release 0.1.1.dev1: the released families back on their ranges", "release 0.1.1.dev1"]
    assert shell.first("with-released-families --newest") < shell.first("git tag -a")     # pinned before the tag
    for never in NEVER_UPLOADS:
        assert shell.count(never) == 0, never


def _a_family_released_elsewhere(root: Path) -> None:
    """The system repository with one family released elsewhere, named by a range in two extras."""
    pyproject = root / "pyproject.toml"
    pyproject.write_text(pyproject.read_text() + '\n[project.optional-dependencies]\nfam = ["x-fam>=0.2,<0.3"]\n'
                         'all = ["x-fam>=0.2,<0.3"]\n')
    _git(root, "commit", "-qam", "a family released elsewhere")               # on main, checked out
    _git(root, "branch", "-f", "develop", "main")
    _git(root, "push", "-q", "-f", "origin", "develop", "main")


def test_a_failure_putting_the_ranges_back_names_what_is_left(tmp_path: Path):
    """After the tag and before any push: the lock that follows the ranges fails. The release is committed
    and tagged here and nothing is pushed, so the refusal says so and names the steps of the ranges left by
    hand, then `just release-finish <version>` for the ending, which finishes it once they are done."""
    root = _system_repo(tmp_path)
    _a_family_released_elsewhere(root)
    locks: list[int] = []

    def lock(_cmd: list[str]):                               # the bump's and the pin's locks pass; the third fails
        locks.append(1)
        return R.Done(1 if len(locks) == 3 else 0)
    shell = FakeShell([*_answers(root), ("with-released-families --newest test", R.Done(0, "x-fam==0.2.1\n")),
                       ("uv lock", lock)])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch")
    version = "0.1.1.dev1"
    left = [["uv", "lock"], ["git", "add", "pyproject.toml", "uv.lock"],
            ["git", "commit", "-q", "-m", f"after release {version}: the released families back on their ranges"]]
    assert e.value.code != 0 and e.value.message == "release: " + R.RESTORE_FAILED.format(
        version=version, failed="uv lock", rest=" && ".join(shlex.join(c) for c in left),
        finish=R.FINISH.format(version=version))
    assert " ".join(ENDING_MAIN[0]) not in e.value.message                       # the ending is release-finish's
    assert _git(root, "tag", "-l") == f"v{version}" and _git(root, "log", "-1", "--format=%s") == f"release {version}"
    assert _git(_remote(root), "tag", "-l") == ""                               # nothing was pushed
    assert (root / "pyproject.toml").read_text().count('"x-fam>=0.2,<0.3"') == 2     # the ranges are written,
    assert "pyproject.toml" in _git(root, "status", "--porcelain")                   # and not yet committed
    assert shell.count("git push") == 0

    for cmd in left[1:]:                                                              # the steps by hand (the
        _git(root, *cmd[1:])                                                          # lock is the stub's)
    finishing = FakeShell([("--check", R.Done(1))])                                 # the venv is behind
    assert _family(root, finishing).finish(version) == 0
    assert _moves(finishing) == ENDING_MAIN and _head(root) == "develop"
    assert _git(_remote(root), "tag", "-l") == f"v{version}"
    assert _git(_remote(root), "rev-parse", "develop") == _git(root, "rev-parse", "HEAD")


@pytest.mark.parametrize("dry", ["yes", "no"])
def test_a_tree_left_pinned_is_refused_before_anything_changes(tmp_path: Path, dry: str):
    """A release leaves an exact pin as it finds it, so a tree whose families were never put back on their
    ranges would ship the old family version again: refused by the probes, naming the pins, in the dry
    form too, with nothing bumped, tagged or pushed."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    refs, remote, files = _refs(root), _refs(_remote(root)), _files(root)
    shell = FakeShell([*_answers(root), ("with-released-families --pinned", R.Done(0, "x-fam==0.2.1\ny-fam==0.2.1\n"))])
    with pytest.raises(R.Refused) as e:
        _family(root, shell).release("patch", dry)
    assert e.value.code == 1 and R.ELSEWHERE_PINNED.format(pins="x-fam==0.2.1, y-fam==0.2.1") in e.value.message
    assert shell.count("with-released-families --check") == 0 and shell.count("bump-my-version bump") == 0
    assert shell.count("just test") == 0 and shell.count("git push") == 0
    assert (_refs(root), _refs(_remote(root)), _files(root)) == (refs, remote, files)
    assert _head(root) == "develop"


def test_a_pinned_probe_that_cannot_read_the_manifest_is_refused_as_that_and_not_as_the_index(tmp_path: Path):
    """`--pinned` asks no index: when it fails, its lines are said and the refusal names the manifest."""
    root = _system_repo(tmp_path, branch="develop", develop_ahead=True)
    said: list[str] = []
    shell = FakeShell([*_answers(root), ("with-released-families --pinned", R.Done(3, "", "tomllib: bad table\n"))])
    with pytest.raises(R.Refused) as e:
        _family(root, shell, said=said).release("patch", "yes")
    assert e.value.code == 2 and e.value.message == f"release: {R.ELSEWHERE_UNREAD}"
    assert "tomllib: bad table" in said and "TestPyPI" not in e.value.message
    assert shell.count("with-released-families --check") == 0


def test_the_newest_releases_that_cannot_be_read_have_their_lines_said_first(tmp_path: Path):
    """The pin step's refusal says "(above)": the script's own lines are said before it."""
    root = _system_repo(tmp_path)
    _a_family_released_elsewhere(root)
    said: list[str] = []
    line = "with-released-families: the test index could not be asked: x-fam: timed out"
    shell = FakeShell([*_answers(root), ("with-released-families --newest test", R.Done(2, "", line + "\n"))])
    with pytest.raises(R.Refused) as e:
        _family(root, shell, said=said).release("patch")
    assert e.value.code == 2 and "(above)" in e.value.message and line in said
    assert _git(root, "tag", "-l") == ""                                         # before the commit and the tag


def test_release_take_names_the_take_when_a_step_after_the_tag_fails(tmp_path: Path):
    """The release is committed and tagged and a push is refused: what is left is `release-finish`, and
    then the take, which `release-take` would have run next. A refusal before the tag adds nothing."""
    root, sibling, shell, _said, fam = _take_world(tmp_path)
    _refuse_pushes_to(root, "refs/heads/main")
    with pytest.raises(R.Refused) as e:
        fam.release_take("patch", "main")
    version = "0.1.1.dev1"
    first, _, last = e.value.message.partition("\n")
    assert first.startswith("release: ") and R.FINISH.format(version=version) in first   # as `release` says it
    assert last == "release-take: " + R.TAKE_LEFT.format(version=version, root=sibling,
                                                         command=R.take_line(version, True))
    assert not any(c[:2] == ["just", "take"] for c in shell.calls)

    early = tmp_path / "early"
    early.mkdir()
    root2, _sibling2, shell2, _said2, fam2 = _take_world(early, ("publish-target-ready", R.Done(75)))
    with pytest.raises(R.Refused) as e2:
        fam2.release_take("patch")
    assert "release-take:" not in e2.value.message and "by hand" not in e2.value.message
    assert _git(root2, "tag", "-l") == "" and fam2.cut_version == ""
