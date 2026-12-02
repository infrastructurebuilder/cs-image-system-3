# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""``just publish-starters`` is repeatable (specification 003, FR-012, SC-006, research R12).

The recipe itself runs, through ``just``, from a scratch checkout tagged at the release, against
scratch bare remotes named by ``STARTER_REMOTE_BASE``; ``uv`` is a stand-in that answers the version,
the starter list, each starter's tree and the public-safe gate. Nothing reaches GitHub. A repository
already holding ``v<version>`` on this release's tree is ``done`` and left alone; one holding it on
another tree is refused by name before any push; the others are published; a second run changes
nothing. The watcher's template check reads the same base. Each test asserts exit codes, the refs the
remotes hold, and the names a line carries; never a sentence."""
from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path

import pytest
from harness import tool
from test_release_watch import W

VERSION = "1.2.3"
STARTERS = ("alpha", "beta", "gamma", "delta")

#: the `uv` the recipe calls: the version, the starters (CSIS_STUB_STARTERS), each starter's tree (one
#: named in CSIS_STUB_OTHER gets another tree), the family layering and the gate; every call is logged
FAKE_UV = r"""#!/usr/bin/env bash
echo "$*" >> "$CSIS_STUB_LOG"
case "$*" in
  *"bump-my-version show current_version"*) echo "$CSIS_STUB_VERSION" ;;
  *"with-released-families --print"*) echo "--with stub-family" ;;
  *"starter-tree --list"*) for n in $CSIS_STUB_STARTERS; do echo "$n o/starter-$n"; done ;;
  *"starter-tree "*)
    dest="${@: -1}"; version="${@: -2:1}"; name="${@: -3:1}"
    mkdir -p "$dest/cfg"
    echo "$name $version" > "$dest/README.md"
    echo "name: $name" > "$dest/cfg/_config.yml"
    case " ${CSIS_STUB_OTHER:-} " in *" $name "*) echo other > "$dest/OTHER" ;; esac ;;
  *"public-safe"*) ;;
  *) echo "uv stand-in: not answered: $*" >&2; exit 3 ;;
esac
"""


def _git(cwd: Path, *args: str) -> str:
    return subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True).stdout


class Rehearsal:
    """A scratch checkout at ``v<VERSION>`` holding this repository's Justfile, a ``uv`` stand-in, and one
    scratch bare remote per starter under ``remotes/o/``."""

    def __init__(self, tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
        self.tmp = tmp_path
        bin_dir = tmp_path / "bin"
        bin_dir.mkdir()
        (bin_dir / "uv").write_text(FAKE_UV)
        (bin_dir / "uv").chmod(0o755)
        (tmp_path / "home").mkdir()
        (tmp_path / "tmp").mkdir()
        self.log = tmp_path / "uv.log"
        self.base = f"{tmp_path / 'remotes'}/"
        for v in ("GITHUB_ACTIONS", "STARTER_PUSH_TOKEN", "STARTER_REMOTE_BASE", "CSIS_STUB_OTHER"):
            monkeypatch.delenv(v, raising=False)
        monkeypatch.setenv("HOME", str(tmp_path / "home"))
        monkeypatch.setenv("GIT_CONFIG_NOSYSTEM", "1")
        monkeypatch.setenv("TMPDIR", str(tmp_path / "tmp"))
        monkeypatch.setenv("PATH", f"{bin_dir}{os.pathsep}{os.environ['PATH']}")
        monkeypatch.setenv("CSIS_STUB_LOG", str(self.log))
        monkeypatch.setenv("CSIS_STUB_VERSION", VERSION)
        for n in STARTERS:
            _git(tmp_path, "init", "-q", "--bare", "-b", "main", str(self.remote(n)))
        self.system = tmp_path / "system"
        self.system.mkdir()
        shutil.copy(Path(__file__).resolve().parents[1] / "Justfile", self.system / "Justfile")
        _git(self.system, "init", "-q", "-b", "main")
        _git(self.system, "config", "user.name", "Release Rehearsal")
        _git(self.system, "config", "user.email", "rehearsal@example.invalid")
        _git(self.system, "add", "-A")
        _git(self.system, "commit", "-q", "-m", "release")
        _git(self.system, "tag", "-a", f"v{VERSION}", "-m", "release")

    def remote(self, name: str) -> Path:
        return self.tmp / "remotes" / "o" / f"starter-{name}.git"

    def refs(self, name: str) -> dict[str, str]:
        """The remote's refs: name -> sha."""
        out = _git(self.tmp, "ls-remote", str(self.remote(name)))
        return {ref: sha for sha, ref in (line.split("\t") for line in out.splitlines())}

    def publish(self, *starters: str, other: str = "", dry: bool = False) -> subprocess.CompletedProcess[str]:
        env = {**os.environ, "STARTER_REMOTE_BASE": self.base, "STARTER_PUSH_TOKEN": "stub-token",
               "CSIS_STUB_STARTERS": " ".join(starters), "CSIS_STUB_OTHER": other}
        return subprocess.run([tool("just"), "-f", str(self.system / "Justfile"), "-d", str(self.system), "publish-starters",
                               "yes" if dry else "no"], cwd=self.system, env=env, capture_output=True, text=True)


def _lines_naming(out: str, name: str) -> list[str]:
    return [line for line in out.splitlines() if f"o/starter-{name}" in line]


def test_a_partial_publish_is_completed_by_running_it_again(tmp_path, monkeypatch):
    """SC-006: two published, then the run again: those two `done`, untouched; the third published;
    a third run reports all three `done` and moves no ref."""
    r = Rehearsal(tmp_path, monkeypatch)
    first = r.publish("alpha", "beta")
    assert first.returncode == 0, first.stdout + first.stderr
    gated = [line for line in r.log.read_text().splitlines() if "public-safe" in line]
    assert sorted(Path(line.split("--tree ")[1].split()[0]).name for line in gated) == ["alpha.tree", "beta.tree"]
    held = {n: r.refs(n) for n in ("alpha", "beta")}
    assert all(f"refs/tags/v{VERSION}" in refs and "refs/heads/main" in refs for refs in held.values())
    assert r.refs("gamma") == {}

    again = r.publish("alpha", "beta", "gamma")
    assert again.returncode == 0, again.stdout + again.stderr
    for n in ("alpha", "beta"):
        assert r.refs(n) == held[n], n
        assert any("done" in line.split() for line in _lines_naming(again.stdout, n)), again.stdout
    gamma = r.refs("gamma")
    assert {f"refs/tags/v{VERSION}", "refs/heads/main"} <= set(gamma)
    assert not any("done" in line.split() for line in _lines_naming(again.stdout, "gamma"))

    before = {n: r.refs(n) for n in ("alpha", "beta", "gamma")}
    third = r.publish("alpha", "beta", "gamma")
    assert third.returncode == 0, third.stdout + third.stderr
    assert {n: r.refs(n) for n in ("alpha", "beta", "gamma")} == before
    for n in ("alpha", "beta", "gamma"):
        assert any("done" in line.split() for line in _lines_naming(third.stdout, n)), third.stdout


def test_a_tag_on_another_tree_is_refused_by_name_before_any_push(tmp_path, monkeypatch):
    """A repository holding v<version> on a tree this release does not build is refused by name; the
    two on this release's tree are `done`; delta, listed before the refused one and holding nothing,
    is not pushed (every repository is read before the first push); exit 1."""
    r = Rehearsal(tmp_path, monkeypatch)
    seeded = r.publish("alpha", "beta", "gamma", other="gamma")
    assert seeded.returncode == 0, seeded.stdout + seeded.stderr
    before = {n: r.refs(n) for n in STARTERS}
    order = ("alpha", "delta", "beta", "gamma")                              # the one to publish comes first

    refused = r.publish(*order)
    assert refused.returncode == 1, refused.stdout + refused.stderr
    assert {n: r.refs(n) for n in STARTERS} == before                        # nothing pushed, delta included
    assert r.refs("delta") == {}
    gamma = _lines_naming(refused.stdout, "gamma")
    assert gamma and gamma[-1] == refused.stdout.splitlines()[-1], refused.stdout   # the refusal ends the run
    assert not any("done" in line.split() for line in gamma), refused.stdout
    for n in ("alpha", "beta"):
        assert any("done" in line.split() for line in _lines_naming(refused.stdout, n)), refused.stdout

    dry = r.publish(*order, dry=True)                                        # the dry form refuses it too
    assert dry.returncode == 1 and _lines_naming(dry.stdout, "gamma"), dry.stdout + dry.stderr
    assert {n: r.refs(n) for n in STARTERS} == before


def test_a_tag_whose_main_was_refused_has_its_main_moved_on_the_next_run(tmp_path, monkeypatch):
    """A repository whose tag went up while its `main` stayed behind (a publish before `--atomic`) is
    not `done`: the run moves `main` to the tag's commit, a fast-forward; the run after it is `done`."""
    r = Rehearsal(tmp_path, monkeypatch)
    seed = tmp_path / "seed"                                                 # the previous release's main
    _git(tmp_path, "init", "-q", "-b", "main", str(seed))
    (seed / "README.md").write_text("previous\n")
    _git(seed, "add", "-A")
    _git(seed, "-c", "user.name=Seed", "-c", "user.email=seed@example.invalid", "commit", "-q", "-m", "previous")
    _git(seed, "push", "-q", str(r.remote("alpha")), "main")
    previous = _git(seed, "rev-parse", "HEAD").strip()
    assert r.publish("alpha").returncode == 0
    tagged = _git(r.remote("alpha"), "rev-parse", f"v{VERSION}^{{commit}}").strip()
    _git(r.remote("alpha"), "update-ref", "refs/heads/main", previous)      # the tag up, main refused

    again = r.publish("alpha")
    assert again.returncode == 0, again.stdout + again.stderr
    assert r.refs("alpha")["refs/heads/main"] == tagged
    assert not any("done" in line.split() for line in _lines_naming(again.stdout, "alpha")), again.stdout
    third = r.publish("alpha")
    assert third.returncode == 0 and any("done" in line.split() for line in _lines_naming(third.stdout, "alpha"))
    assert r.refs("alpha")["refs/heads/main"] == tagged


def test_the_watcher_reads_the_templates_at_the_same_base(tmp_path, monkeypatch):
    """`release-watch`'s template check asks STARTER_REMOTE_BASE's remotes: it names the one lacking
    the tag, then passes once every one holds it."""
    r = Rehearsal(tmp_path, monkeypatch)
    monkeypatch.setenv("STARTER_REMOTE_BASE", r.base)
    listing = "".join(f"{n} o/starter-{n}\n" for n in ("alpha", "beta"))

    def run(cmd, **kw):
        return W.Done(0, listing) if "--list" in cmd else W.run(cmd, **kw)

    watch = W.Watch(VERSION, r.system, r.system, run=run, gh="/bin/gh", say=lambda _: None)
    assert r.publish("alpha").returncode == 0
    good, line = watch.templates_read()
    assert not good and "o/starter-beta" in line and "o/starter-alpha" not in line
    assert r.publish("alpha", "beta").returncode == 0
    good, line = watch.templates_read()
    assert good and "(2)" in line                                            # the count of repositories
