# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""``just take <version>``, the recipe every starter's Justfile carries.

The walk of moving a tree onto a release was five boxes; it is one. These tests run the
recipe for real, with git and just, in a throwaway pair of repositories (a bare origin and a
clone), while the things that need the network or the index are stubs on PATH: ``uv`` (its
``tool install`` and ``tool dir --bin``), ``uvx``, and the installed tool, which lives in a
directory of its own as ``uv tool install`` would put it. A ``cs-image-system`` on PATH and
a ``CSIS`` that names it both answer wrongly, so a take that leaned on either would fail.
What is proved: the catch-up guard is the first act and really fast-forwards, every step
runs by the installed tool, nothing is committed while the release-owned files wait for a
patch, ``patched`` commits what was refreshed by hand, and a tree that is not clean, not on
develop, or handed a wrong version is refused before anything changes.
"""
from __future__ import annotations

import os
import shutil
import signal
import stat
import subprocess
import time
from pathlib import Path

import pytest
from harness import tool

REPO = Path(__file__).resolve().parents[1]
JUSTFILE = REPO / "docs" / "examples" / "_skeleton" / "Justfile"      # the skeleton: every starter carries it

tool("just")                                   # every case runs the skeleton's recipe in a git repository
tool("git")

CSIS_STUB = """#!/bin/sh
echo "csis $*" >> "$STUB_LOG"
case "$1" in
  --version) echo "cs-image-system ${STUB_VERSION:-0.1.6}" ;;
  --help) echo help ;;
  --root-dir) [ "$3" = validate ] && exit ${STUB_VALIDATE_RC:-0}
              [ "$3" = preflight ] && [ "${STUB_PREFLIGHT_RC:-0}" != 0 ] && { echo "$LOGIN_LINE"; exit $STUB_PREFLIGHT_RC; }
              if [ "$3" = run ]; then                  # the record: the emission of this version, committed
                [ "${STUB_RECORD_RC:-0}" = 0 ] || exit $STUB_RECORD_RC
                mkdir -p "$2/generated" && echo "${STUB_VERSION:-0.1.6}" > "$2/generated/emission"
                git -C "$2" add generated && git -C "$2" commit -q -m "$RECORD" || true
              fi
              exit 0 ;;
  init-config) case "$*" in
                 *--porcelain*) printf '%b' "${STUB_PORCELAIN:-}"; exit ${STUB_PORCELAIN_RC:-0} ;;
                 *--force*) for f in ${STUB_FORCE_WRITES:-}; do mkdir -p "$(dirname "$f")"; echo "# the release's" >> "$f"; done
                            echo "${STUB_VERSION:-0.1.6}" > .csis-version
                            exit ${STUB_FORCE_RC:-0} ;;
               esac ;;
esac
exit 0
"""
RECORD = "Record"                                      # the record's commit, as the stub makes it
LOGIN = "aws sso login --profile test"                  # the renewal a lapsed session's line names
# what PATH and CSIS offer: never the release, so a take that used either fails
DECOY_STUB = """#!/bin/sh
echo "decoy $*" >> "$STUB_LOG"
[ "$1" = --version ] && echo "cs-image-system 0.0.0"
exit 3
"""
# `tool install` fails its first STUB_INSTALL_FAILS tries (a release's packages become installable at
# different moments), or every try with STUB_INSTALL_RC, saying STUB_INSTALL_ERROR as uv says its reason
UV_STUB = """#!/bin/sh
if [ "$1" = tool ] && [ "$2" = install ]; then
  echo "$@" >> "$STUB_LOG"
  tries=$(( $(cat "$STUB_LOG.installs" 2>/dev/null || echo 0) + 1 )); echo "$tries" > "$STUB_LOG.installs"
  if [ "${STUB_INSTALL_RC:-0}" != 0 ] || [ "$tries" -le "${STUB_INSTALL_FAILS:-0}" ]; then
    echo "  Resolved 41 packages" >&2
    echo "  ${STUB_INSTALL_ERROR:-the stand-in could not resolve}" >&2
    exit ${STUB_INSTALL_RC:-1}
  fi
  exit 0
fi
[ "$1" = tool ] && [ "$2" = dir ] && [ "$3" = --bin ] && { echo "$STUB_TOOL_BIN"; exit 0; }
exit 0
"""
UVX_STUB = """#!/bin/sh
echo "$@" >> "$STUB_LOG"
echo /nonexistent/previous/starters
"""


def _git(cwd: Path, *args: str) -> str:
    done = subprocess.run(["git", *args], cwd=cwd, capture_output=True, text=True, check=True,
                          env={**os.environ, "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                               "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid"})
    return done.stdout.strip()


class World:
    def __init__(self, tmp: Path):
        self.origin, self.tree, self.bin = tmp / "origin.git", tmp / "tree", tmp / "bin"
        self.log = tmp / "stub.log"
        self.scratch = tmp / "tmpdir"                       # the take's TMPDIR: what it leaves there is seen
        self.scratch.mkdir()
        subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(self.origin)], check=True)
        self.pushes = tmp / "pushes.log"                    # one line per ref a push updated
        hook = self.origin / "hooks" / "post-receive"
        hook.write_text(f"#!/bin/sh\nwhile read old new ref; do echo \"$ref\" >> '{self.pushes}'; done\n")
        hook.chmod(0o755)
        seed = tmp / "seed"
        seed.mkdir()
        _git(seed, "init", "-q", "-b", "main")
        shutil.copy2(JUSTFILE, seed / "Justfile")
        (seed / ".csis-version").write_text("0.1.5\n")
        (seed / "README.md").write_text("a tree\n")
        _git(seed, "add", "-A")
        _git(seed, "commit", "-q", "-m", "first")
        _git(seed, "remote", "add", "origin", str(self.origin))
        _git(seed, "push", "-q", "origin", "main")
        _git(seed, "push", "-q", "origin", "main:develop")
        subprocess.run(["git", "clone", "-q", "-b", "develop", str(self.origin), str(self.tree)], check=True)
        self.seeded = len(self.pushes.read_text().splitlines())
        self.toolbin = tmp / "tool-bin"                     # where `uv tool install` puts the release
        for where, name, body in ((self.bin, "cs-image-system", DECOY_STUB), (self.bin, "uv", UV_STUB),
                                  (self.bin, "uvx", UVX_STUB), (self.toolbin, "cs-image-system", CSIS_STUB)):
            where.mkdir(exist_ok=True)
            path = where / name
            path.write_text(body)
            path.chmod(path.stat().st_mode | stat.S_IXUSR)
        self.seed = seed

    def pushed(self, ref: str) -> int:
        """How many pushes updated REF since the world was made (the seed's own pushes left out)."""
        lines = self.pushes.read_text().splitlines() if self.pushes.exists() else []
        return lines[self.seeded:].count(ref)

    def calls(self, who: str) -> list[str]:
        """The argument lines the stub WHO (``csis``, the installed tool, or ``decoy``) was called with."""
        lines = self.log.read_text().splitlines() if self.log.exists() else []
        return [ln[len(who) + 1:] for ln in lines if ln.startswith(who + " ")]

    def environment(self, **env: str) -> dict[str, str]:
        environment = {k: v for k, v in os.environ.items() if k not in ("CSIS", "VIRTUAL_ENV")}
        environment.update({"PATH": f"{self.bin}:{os.environ['PATH']}", "STUB_LOG": str(self.log), "TMPDIR": str(self.scratch),
                            "STUB_TOOL_BIN": str(self.toolbin), "LOGIN_LINE": f"session: EXPIRED -- {LOGIN}", "RECORD": RECORD, "CSIS": str(self.bin / "cs-image-system"),
                            "GIT_AUTHOR_NAME": "t", "GIT_AUTHOR_EMAIL": "t@example.invalid",
                            "GIT_COMMITTER_NAME": "t", "GIT_COMMITTER_EMAIL": "t@example.invalid",
                            # the install's retry, shortened: one try, no wait, unless a case says otherwise
                            "TAKE_INSTALL_INTERVAL": "0", "TAKE_INSTALL_MINUTES": "0", **env})
        return environment

    def take(self, *args: str, **env: str) -> subprocess.CompletedProcess:
        return subprocess.run(["just", "take", *args], cwd=self.tree, capture_output=True, text=True,
                              env=self.environment(**env), timeout=300)


@pytest.fixture
def world(tmp_path: Path) -> World:
    return World(tmp_path)


def test_a_release_that_changed_nothing_the_tree_owns_is_taken_in_one_box(world: World):
    done = world.take("0.1.6")
    assert done.returncode == 0, done.stdout + done.stderr
    assert (world.tree / ".csis-version").read_text() == "0.1.6\n"
    assert _git(world.tree, "log", "-2", "--format=%s").splitlines() == [RECORD, "Take 0.1.6"]
    assert _git(world.origin, "rev-parse", "develop") == _git(world.tree, "rev-parse", "HEAD")  # develop was pushed
    assert _git(world.origin, "log", "-1", "--format=%s", "main") == "first"                  # main was not touched
    installed = world.log.read_text().splitlines()[0]
    # a final release is on TestPyPI too until 1.0 (specification 013): the one install form, every version
    assert installed.startswith("tool install --force --refresh --index-url https://test.pypi.org/simple/ "
                                "--extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match")
    assert installed.endswith(" cs-image-system==0.1.6")


def test_every_step_runs_by_the_installed_tool_whatever_csis_names(world: World):
    done = world.take("0.1.6")
    assert done.returncode == 0, done.stdout + done.stderr
    assert world.calls("decoy") == []                                               # neither CSIS nor PATH was asked
    steps = [c.split()[2] for c in world.calls("csis") if c.startswith("--root-dir")]
    assert steps == ["preflight", "validate", "run"]                                # the sessions, `just validate`, the record
    assert "--version" in world.calls("csis")


def test_a_development_release_is_installed_from_testpypi_with_the_index_strategy(world: World):
    done = world.take("0.1.7.dev1", STUB_VERSION="0.1.7.dev1")
    assert done.returncode == 0, done.stdout + done.stderr
    installed = world.log.read_text().splitlines()[0]
    assert "https://test.pypi.org/simple/" in installed and "--index-strategy unsafe-first-match" in installed
    assert "cs-image-system==0.1.7.dev1" in installed


def test_the_install_asks_the_index_afresh_for_a_release_uploaded_minutes_ago(world: World):
    """uv answers from index pages it cached, and a page cached before the release's upload does
    not list it: the take's install refreshes, for a final release and a development one, and its
    refusal does not blame a cache it did not use."""
    for version in ("0.1.6", "0.1.7.dev1"):
        done = world.take(version, STUB_VERSION=version)
        assert done.returncode == 0, done.stdout + done.stderr
    installs = [ln.split() for ln in world.log.read_text().splitlines() if ln.startswith("tool install")]
    assert len(installs) == 2 and all("--refresh" in args for args in installs)
    refused = world.take("0.1.8", STUB_INSTALL_RC="1")
    assert refused.returncode == 1 and "afresh" in refused.stdout


def _installs(world: World) -> int:
    return sum(1 for ln in world.log.read_text().splitlines() if ln.startswith("tool install"))


def test_an_install_the_index_cannot_give_yet_is_tried_again_and_the_take_goes_on(world: World):
    """A release's packages become installable at different moments (0.1.15.dev1): the take's
    install is tried again, every TAKE_INSTALL_INTERVAL seconds within TAKE_INSTALL_MINUTES, and
    once it succeeds the take goes on as before."""
    done = world.take("0.1.6", STUB_INSTALL_FAILS="2", TAKE_INSTALL_MINUTES="1")
    assert done.returncode == 0, done.stdout + done.stderr
    assert _installs(world) == 3
    assert (world.tree / ".csis-version").read_text() == "0.1.6\n"
    assert _git(world.tree, "log", "-2", "--format=%s").splitlines() == [RECORD, "Take 0.1.6"]
    assert world.pushed("refs/heads/develop") == 1


def test_an_install_that_never_succeeds_refuses_with_the_installers_reason_and_changes_nothing(world: World):
    reason = "Because cs-image-system-tofu-roots==0.0.0 was not found in the package registry"
    done = world.take("0.1.6", STUB_INSTALL_RC="1", STUB_INSTALL_ERROR=reason)
    assert done.returncode == 1
    assert reason in done.stdout + done.stderr                      # the installer's own line, kept and shown
    assert _installs(world) >= 1
    assert world.calls("csis") == []                                # nothing ran after the install
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert _git(world.tree, "status", "--porcelain") == ""
    assert world.pushed("refs/heads/develop") == 0
    assert list(world.scratch.iterdir()) == []                      # the installer's output was not left behind


def test_a_wait_says_once_what_it_waits_for_then_at_each_try_what_is_still_not_installable(world: World):
    reason = "Because cs-image-system-tofu-roots==0.1.6 was not found in the package registry"
    done = world.take("0.1.6", STUB_INSTALL_FAILS="3", STUB_INSTALL_ERROR=reason, TAKE_INSTALL_MINUTES="1")
    assert done.returncode == 0, done.stdout + done.stderr
    assert _installs(world) == 4
    lines = done.stdout.splitlines()
    assert sum("cs-image-system==0.1.6" in ln for ln in lines) == 1     # what it waits for, said once
    assert sum(reason in ln for ln in lines) == 2                        # each later try: uv's own line, what is still missing
    assert list(world.scratch.iterdir()) == []


@pytest.mark.parametrize("setting", ["TAKE_INSTALL_MINUTES", "TAKE_INSTALL_INTERVAL"])
def test_a_wait_setting_with_a_leading_zero_is_refused_before_anything_changes(world: World, setting: str):
    """bash reads 08 as octal and fails its arithmetic: the bound would never be reached."""
    done = world.take("0.1.6", **{setting: "08"})
    assert done.returncode == 2
    assert not world.log.exists() or _installs(world) == 0           # refused before the install
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert world.pushed("refs/heads/develop") == 0


def test_a_take_interrupted_while_it_waits_leaves_nothing_in_tmpdir_and_changes_nothing(world: World):
    take = subprocess.Popen(["just", "take", "0.1.6"], cwd=world.tree, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                            env=world.environment(STUB_INSTALL_RC="1", TAKE_INSTALL_INTERVAL="30", TAKE_INSTALL_MINUTES="5"),
                            start_new_session=True)
    try:
        deadline = time.monotonic() + 60
        while not (world.log.exists() and _installs(world) == 1):           # the first try failed: it waits
            assert time.monotonic() < deadline and take.poll() is None
            time.sleep(0.1)
        time.sleep(0.5)
        os.killpg(take.pid, signal.SIGINT)                                   # Ctrl-C at the terminal
        take.wait(timeout=30)
    finally:
        if take.poll() is None:
            os.killpg(take.pid, signal.SIGKILL)
            take.wait()
    assert take.returncode != 0
    assert list(world.scratch.iterdir()) == []
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert world.pushed("refs/heads/develop") == 0


def _stopped_on(done: subprocess.CompletedProcess) -> list[str]:
    """The entries a stopped take names: its indented lines."""
    return [ln.split(None, 2)[2] for ln in done.stdout.splitlines() if ln.startswith("take:   ")]


SAFE = "refresh Justfile\nrefresh tfmodules/m/\nadded CI_SETUP.md\n"
FORCE_WRITES = "Justfile tfmodules/m/main.tf tfmodules/other/.csis-module CI_SETUP.md README.md"


def test_a_release_whose_changes_are_all_safe_is_refreshed_committed_and_recorded_in_one_run(world: World):
    done = world.take("0.1.6", STUB_PORCELAIN=SAFE, STUB_FORCE_WRITES=FORCE_WRITES)
    assert done.returncode == 0, done.stdout + done.stderr
    assert _git(world.tree, "log", "-2", "--format=%s").splitlines() == [RECORD, "Take 0.1.6"]   # the subject alone
    assert _git(world.tree, "log", "-1", "--format=%b", "HEAD~1").splitlines() == [
        "refreshed: Justfile, tfmodules/m/", "added: CI_SETUP.md"]                    # the list, one line per class
    committed = set(_git(world.tree, "show", "--name-only", "--format=", "HEAD~1").splitlines())
    assert committed == {"Justfile", "tfmodules/m/main.tf", "CI_SETUP.md", ".csis-version"}
    assert (world.tree / "README.md").read_text() == "a tree\n"                   # --force touched it; not listed, so put back
    assert not (world.tree / "tfmodules" / "other").exists()
    assert _git(world.tree, "status", "--porcelain") == ""
    assert _git(world.origin, "rev-parse", "develop") == _git(world.tree, "rev-parse", "HEAD")
    assert world.pushed("refs/heads/develop") == 1 and world.pushed("refs/heads/main") == 0



def test_a_module_listed_alone_is_refreshed_committed_and_named_and_nothing_else_changes(world: World):
    """Specification 011: a module that moved to another plugin is listed alone, and its refresh rewrites
    only its stamp. The take keeps that path, commits it, names it, and puts back what it did not list."""
    done = world.take("0.1.6", STUB_PORCELAIN="refresh tfmodules/m/\n",
                      STUB_FORCE_WRITES="tfmodules/m/.csis-module README.md")
    assert done.returncode == 0, done.stdout + done.stderr
    assert "take: refresh tfmodules/m/" in done.stdout
    committed = set(_git(world.tree, "show", "--name-only", "--format=", "HEAD~1").splitlines())
    assert committed == {"tfmodules/m/.csis-module", ".csis-version"}
    assert (world.tree / "README.md").read_text() == "a tree\n"

def test_a_failed_record_leaves_the_take_commit_unpushed_and_names_the_finish(world: World):
    done = world.take("0.1.7.dev1", STUB_VERSION="0.1.7.dev1", STUB_RECORD_RC="1")
    assert done.returncode == 1
    assert _git(world.tree, "log", "-1", "--format=%s") == "Take 0.1.7.dev1"
    assert world.pushed("refs/heads/develop") == 0
    assert "just record" in done.stdout and "git push origin develop" in done.stdout


def test_anything_edited_stops_the_take_naming_it_alone_and_nothing_is_committed(world: World):
    for edited in (".gitignore", "tfmodules/m/"):
        done = world.take("0.1.6", STUB_PORCELAIN=f"refresh Justfile\nedited {edited}\nadded CI_SETUP.md\n",
                          STUB_PORCELAIN_RC="1", STUB_FORCE_WRITES=FORCE_WRITES)
        assert done.returncode == 1
        assert _stopped_on(done) == [edited]
        assert "just take 0.1.6 patched" in done.stdout
        assert not [c for c in world.calls("csis") if "--force" in c]                # nothing refreshed
        assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
        assert _git(world.tree, "status", "--porcelain") == ""
        assert _git(world.origin, "log", "-1", "--format=%s", "develop") == "first"


def test_a_listing_that_cannot_compare_stops_and_changes_nothing(world: World):
    done = world.take("0.1.7.dev1", STUB_VERSION="0.1.7.dev1", STUB_PORCELAIN_RC="2")
    assert done.returncode == 1
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n" and _git(world.tree, "status", "--porcelain") == ""


def test_patched_commits_what_was_refreshed_by_hand_without_listing_again(world: World):
    (world.tree / "Justfile").write_text((world.tree / "Justfile").read_text() + "\n# refreshed by hand\n")
    refused = world.take("0.1.6")
    assert refused.returncode == 1 and "patched" in refused.stdout                 # not clean: say patched
    done = world.take("0.1.6", "patched", STUB_PORCELAIN="edited Justfile\n", STUB_PORCELAIN_RC="1")
    assert done.returncode == 0, done.stdout + done.stderr                         # the listing would stop; patched skips it
    assert _git(world.tree, "log", "-1", "--format=%s", "HEAD~1") == "Take 0.1.6"
    assert "Justfile" in _git(world.tree, "show", "--name-only", "--format=", "HEAD~1").splitlines()


def test_the_catch_up_guard_fast_forwards_develop_from_main_first(world: World):
    (world.seed / "NOTES.md").write_text("main moved\n")
    _git(world.seed, "add", "-A")
    _git(world.seed, "commit", "-q", "-m", "main moves ahead")
    _git(world.seed, "push", "-q", "origin", "main")
    done = world.take("0.1.6")
    assert done.returncode == 0, done.stdout + done.stderr
    assert (world.tree / "NOTES.md").exists()                                      # develop took main before the commit
    assert _git(world.tree, "merge-base", "--is-ancestor", "origin/main", "HEAD") == ""


def test_a_diverged_develop_is_refused_and_nothing_changes(world: World):
    (world.tree / "LOCAL.md").write_text("develop only\n")
    _git(world.tree, "add", "-A")
    _git(world.tree, "commit", "-q", "-m", "local work")
    (world.seed / "NOTES.md").write_text("main moved\n")
    _git(world.seed, "add", "-A")
    _git(world.seed, "commit", "-q", "-m", "main moves ahead")
    _git(world.seed, "push", "-q", "origin", "main")
    done = world.take("0.1.6")
    assert done.returncode == 1 and "cannot fast-forward" in done.stdout
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"


def test_refusals_come_before_any_change(world: World):
    assert world.take("banana").returncode == 2
    assert world.take("0.1.6", "later").returncode == 2                              # an unknown argument
    assert world.take("0.1.6", "patched", "mian").returncode == 2
    assert world.take("0.1.6", STUB_VERSION="0.1.5").returncode == 1                  # the tool is not that release
    assert world.take("0.1.6", STUB_INSTALL_RC="1").returncode == 1                  # the index did not give it
    _git(world.tree, "checkout", "-q", "-b", "feature/x")
    off = world.take("0.1.6")
    assert off.returncode == 1 and "taken on develop" in off.stdout
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"


def test_a_failure_after_the_pin_is_written_puts_the_pin_back(world: World):
    """A Google 503 mid-take once left .csis-version changed and the tree
    dirty, and only `patched` got past the dirty tree. Now the same command runs again."""
    broken = world.take("0.1.6", STUB_VALIDATE_RC="1")
    assert broken.returncode == 1 and "just take 0.1.6" in broken.stdout and "just take 0.1.6 patched" not in broken.stdout
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert _git(world.tree, "status", "--porcelain") == ""                          # nothing half-done
    assert _git(world.origin, "log", "-1", "--format=%s", "develop") == "first"
    again = world.take("0.1.6")                                                      # the same command, the cloud answering now
    assert again.returncode == 0, again.stdout + again.stderr
    assert _git(world.tree, "log", "-1", "--format=%s", "HEAD~1") == "Take 0.1.6"
    patched = world.take("0.1.7", "patched", STUB_VERSION="0.1.7", STUB_VALIDATE_RC="1")
    assert patched.returncode == 1 and "just take 0.1.7 patched" in patched.stdout


def test_a_failure_after_the_refresh_puts_the_tree_and_the_pin_back_as_head_has_them(world: World):
    """`init-config --force` moves the tree's pin too, so the pin restored is HEAD's, not the tree's."""
    justfile = (world.tree / "Justfile").read_text()
    broken = world.take("0.1.6", STUB_PORCELAIN=SAFE, STUB_FORCE_WRITES=FORCE_WRITES, STUB_VALIDATE_RC="1")
    assert broken.returncode == 1
    assert [c for c in world.calls("csis") if "--force" in c]                       # the refresh ran first
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert (world.tree / "Justfile").read_text() == justfile and not (world.tree / "CI_SETUP.md").exists()
    assert _git(world.tree, "status", "--porcelain") == ""
    forced = world.take("0.1.6", STUB_PORCELAIN=SAFE, STUB_FORCE_WRITES=FORCE_WRITES, STUB_FORCE_RC="1")
    assert forced.returncode == 1
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n" and _git(world.tree, "status", "--porcelain") == ""


def test_main_pushes_main_after_develop_and_its_absence_never_does(world: World):
    done = world.take("0.1.6")
    assert done.returncode == 0, done.stdout + done.stderr
    assert _git(world.origin, "rev-parse", "main") == _git(world.seed, "rev-parse", "HEAD")      # main untouched
    (world.tree / "Justfile").write_text((world.tree / "Justfile").read_text() + "\n# refreshed by hand\n")
    both = world.take("0.1.7", "patched", "main", STUB_VERSION="0.1.7")
    assert both.returncode == 0, both.stdout + both.stderr
    head = _git(world.tree, "rev-parse", "HEAD")
    assert _git(world.origin, "rev-parse", "develop") == head and _git(world.origin, "rev-parse", "main") == head
    alone = world.take("0.1.8", "main", STUB_VERSION="0.1.8")
    assert alone.returncode == 0, alone.stdout + alone.stderr
    assert _git(world.origin, "rev-parse", "main") == _git(world.tree, "rev-parse", "HEAD")


def test_a_final_version_is_tagged_before_anything_and_a_development_one_is_not(world: World):
    before = _git(world.tree, "rev-parse", "HEAD")
    refused = world.take("0.1.6", STUB_INSTALL_RC="1")                              # the tag is the first act
    assert refused.returncode == 1
    assert _git(world.origin, "rev-parse", "v0.1.6-before^{commit}") == before
    assert _git(world.tree, "status", "--porcelain") == "" and _git(world.tree, "rev-parse", "HEAD") == before
    done = world.take("0.1.6")                                                      # found on HEAD: goes on
    assert done.returncode == 0, done.stdout + done.stderr
    assert _git(world.tree, "rev-parse", "HEAD~2") == before                        # before the Take and the record
    assert _git(world.tree, "cat-file", "-t", "v0.1.6-before") == "tag"            # annotated
    dev = world.take("0.1.7.dev1", STUB_VERSION="0.1.7.dev1")
    assert dev.returncode == 0, dev.stdout + dev.stderr
    assert _git(world.origin, "tag", "--list").splitlines() == ["v0.1.6-before"]


def test_a_before_tag_that_marks_another_commit_is_refused(world: World):
    _git(world.tree, "tag", "-a", "v0.1.6-before", "-m", "elsewhere", "HEAD")
    (world.tree / "LOCAL.md").write_text("develop moves\n")
    _git(world.tree, "add", "-A")
    _git(world.tree, "commit", "-q", "-m", "local work")
    head = _git(world.tree, "rev-parse", "HEAD")
    done = world.take("0.1.6")
    assert done.returncode == 1
    assert _git(world.tree, "rev-parse", "HEAD") == head and (world.tree / ".csis-version").read_text() == "0.1.5\n"
    assert _git(world.origin, "tag", "--list") == "" and world.log.exists() is False      # nothing installed, nothing pushed


def test_a_missing_session_refuses_naming_the_login_before_anything_changes(world: World):
    head = _git(world.tree, "rev-parse", "HEAD")
    done = world.take("0.1.7.dev1", STUB_VERSION="0.1.7.dev1", STUB_PREFLIGHT_RC="2")
    assert done.returncode == 1 and LOGIN in done.stdout
    assert (world.tree / ".csis-version").read_text() == "0.1.5\n" and _git(world.tree, "status", "--porcelain") == ""
    assert _git(world.tree, "rev-parse", "HEAD") == head and _git(world.origin, "rev-parse", "develop") == head
    assert [c for c in world.calls("csis") if "init-config" in c or "validate" in c] == []


def test_a_take_run_again_after_it_finished_says_so_and_changes_nothing(world: World):
    """The before-tag marks the commit before the take, so a second run of a finished final take
    would refuse at the tag; it stops before that, exit 0, with nothing installed, tagged or pushed."""
    done = world.take("0.1.6")
    assert done.returncode == 0, done.stdout + done.stderr
    head, log, pushes = _git(world.tree, "rev-parse", "HEAD"), world.log.read_text(), world.pushes.read_text()
    again = world.take("0.1.6")
    assert again.returncode == 0, again.stdout + again.stderr
    assert "already taken" in again.stdout
    assert _git(world.tree, "rev-parse", "HEAD") == head and _git(world.tree, "status", "--porcelain") == ""
    assert world.log.read_text() == log and world.pushes.read_text() == pushes      # nothing installed, nothing pushed
    unpushed = world.take("0.1.6", "main")                                          # asked for main, which lacks it
    assert unpushed.returncode == 1 and "git push origin develop:main" in unpushed.stdout
    assert world.pushes.read_text() == pushes
