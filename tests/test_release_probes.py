# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The probes a release asks first.

``just release ... --full`` runs ``full-test``, whose legs need docker answering and every runtime
session of the live configuration present; ``just release ...`` (the lighter check) runs the install
check, which needs docker answering too; and every recipe runs ``uv run --no-sync`` so a venv
behind the checkout answers with stale metadata. The release used to find all three out
twenty minutes in. ``_release-probes`` asks them first, one line each, and the dry form of
``release`` prints the same verdicts. The families released elsewhere are asked of TestPyPI, and
``pypi`` is refused (specification 013: TestPyPI until 1.0). Here docker and ``uv sync`` are stubs on PATH, and the live
configuration is the frozen fixture with a home directory that holds no AWS session. The recipe is a
wrapper over scripts/release.py, whose own order and session line
tests/test_release_script.py holds against a stubbed shell.
"""
from __future__ import annotations

import os
import shutil
import stat
import subprocess
from pathlib import Path

import pytest
from harness import FAMILY_STATES, NEVER_INSIDE, family_manifest, held_around, tool

REPO = Path(__file__).resolve().parents[1]
OWN = "own-versions-current"
ELSEWHERE = "with-released-families"

tool("just")                                   # every case runs a recipe through `just`


def _plan(*args: str) -> str:
    """A recipe's printed plan (`just -n`, on stderr): what it would run, evaluated, run by nothing."""
    return subprocess.run(["just", "-n", *args], cwd=REPO, capture_output=True, text=True, check=True).stderr


def _stub(bin_dir: Path, name: str, body: str) -> None:
    path = bin_dir / name
    path.write_text("#!/bin/sh\n" + body)
    path.chmod(path.stat().st_mode | stat.S_IXUSR)


def _uv_cache_dir() -> str:
    """The cache the real home's uv uses, asked once per case before the home is replaced."""
    return subprocess.run(["uv", "cache", "dir"], capture_output=True, text=True, check=True).stdout.strip()


def _probes(tmp_path: Path, proof: str, *, docker_ok: bool = True, synced: bool = True, config: Path | None = None,
            own: int = 0, elsewhere: int = 0, pinned: str = "",
            preflight: tuple[int, str] | None = None) -> subprocess.CompletedProcess:
    """The recipe with docker, `uv sync`, scripts/own-versions-current (which would build and ask the
    index) and scripts/with-released-families (which would ask TestPyPI, and says the words it was
    given; its `--pinned` answers ``pinned``, never this tree's own pins, which a release's tag holds)
    stubbed; every other `uv` call is the real one. ``preflight`` (exit, output) stubs `just preflight`
    alone, every other `just` call being the real one: what a session's verdict is does not depend on
    the credentials of the machine the suite runs on."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    _stub(bin_dir, "docker", f"exit {0 if docker_ok else 1}\n")
    if preflight is not None:
        _stub(bin_dir, "just", f'[ "$1" = preflight ] && {{ printf "%s" "{preflight[1]}"; exit {preflight[0]}; }}\n'
                               f'exec "{shutil.which("just")}" "$@"\n')
    else:
        (bin_dir / "just").unlink(missing_ok=True)
    real_uv = shutil.which("uv")
    _stub(bin_dir, "uv", f'case "$*" in *{OWN}*) echo "{OWN}: stubbed"; exit {own};; '
                         f'*"{ELSEWHERE} --pinned"*) printf "%s" "{pinned}"; exit 0;; '
                         f'*"{ELSEWHERE} --check"*) echo "{ELSEWHERE}: stubbed: $*"; exit {elsewhere};; esac\n'
                         f'[ "$1" = sync ] && exit {0 if synced else 1}\nexec "{real_uv}" "$@"\n')
    home = tmp_path / "home"
    home.mkdir(exist_ok=True)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AWS_", "CSIS_CONFIG_ROOT", "VIRTUAL_ENV"))}
    # the empty home holds no AWS session, and must not hold an empty uv cache either: the live
    # configuration's load layers in the families released elsewhere (`uv run --with`), which an empty
    # cache downloads and builds afresh, minutes of the suite's time for nothing the case asks
    env.setdefault("UV_CACHE_DIR", _uv_cache_dir())
    env.update({"PATH": f"{bin_dir}:{os.environ['PATH']}", "HOME": str(home),
                "CSIS_CONFIG_ROOT": str(config or (REPO / "tests" / "fixtures" / "config"))})
    return subprocess.run(["just", "_release-probes", proof], cwd=REPO, capture_output=True, text=True, env=env, timeout=300)


def test_the_lighter_check_asks_the_venv_the_own_versions_testpypi_and_the_daemon(tmp_path: Path):
    """The lighter check runs the quickstart page's run (test-quickstart),
    which needs the daemon: it is asked before anything changes, and nothing of the live
    configuration is; the families released elsewhere are asked of
    TestPyPI."""
    done = _probes(tmp_path, "light")
    assert done.returncode == 0, done.stdout + done.stderr
    lines = done.stdout.strip().splitlines()
    assert len(lines) == 4 and lines[0].startswith("release:") and "in step" in lines[0] and lines[1].startswith(OWN)
    assert lines[2].startswith(ELSEWHERE) and lines[2].endswith("--check test") and lines[3] == "release: docker answers"
    refused = _probes(tmp_path, "light", docker_ok=False)
    assert refused.returncode == 1 and "test-quickstart" in refused.stdout and "nothing was changed" in refused.stdout


def test_a_tree_left_pinned_ends_the_probes_before_the_families_are_asked_of_testpypi(tmp_path: Path):
    """A family already pinned exactly is refused by name, with the remedy, before the families' check asks
    TestPyPI for them (`--check`); the own-versions probe, which asks TestPyPI too, has run by then."""
    done = _probes(tmp_path, "light", pinned="x-fam==0.2.1")
    assert done.returncode == 1 and "x-fam==0.2.1" in done.stdout and "nothing was changed" in done.stdout
    assert f"{OWN}: stubbed" in done.stdout                                  # the own-versions probe ran first
    assert f"{ELSEWHERE}: stubbed" not in done.stdout and "docker answers" not in done.stdout


@pytest.mark.parametrize(("own", "code"), [(1, 1), (2, 2)])
def test_an_own_version_refusal_ends_the_probes_with_its_code(tmp_path: Path, own: int, code: int):
    done = _probes(tmp_path, "full", own=own)
    lines = done.stdout.strip().splitlines()
    assert done.returncode == code and len(lines) == 3 and lines[1].startswith(OWN)
    assert lines[2].startswith("release:") and "nothing was changed" in lines[2]       # before docker is asked


@pytest.mark.parametrize(("elsewhere", "code"), [(1, 1), (2, 2)])
def test_a_family_released_elsewhere_that_testpypi_lacks_ends_the_probes_with_its_code(tmp_path: Path,
                                                                                        elsewhere: int, code: int):
    done = _probes(tmp_path, "light", elsewhere=elsewhere)
    lines = done.stdout.strip().splitlines()
    assert done.returncode == code and len(lines) == 4 and lines[2].startswith(ELSEWHERE)
    assert lines[3].startswith("release:") and "nothing was changed" in lines[3]       # before docker is asked


def test_a_stale_venv_is_refused_light_or_full_in_one_line(tmp_path: Path):
    for proof in ("light", "full"):
        done = _probes(tmp_path, proof, synced=False)
        assert done.returncode == 1
        assert "behind" in done.stdout and "just init" in done.stdout
        assert len(done.stdout.strip().splitlines()) <= 3


def test_a_full_proof_without_docker_is_refused_first(tmp_path: Path):
    done = _probes(tmp_path, "full", docker_ok=False)
    assert done.returncode == 1
    lines = done.stdout.strip().splitlines()
    assert len(lines) == 4 and "in step" in lines[0] and lines[1].startswith(OWN) and lines[2].startswith(ELSEWHERE)
    assert "docker" in lines[3] and "nothing was changed" in lines[3]


def test_a_full_proof_without_a_live_configuration_or_a_session_is_refused_by_name(tmp_path: Path):
    """The reference's three causes reach the recipe's last line told apart, after docker answered:
    no configuration (its root named), one that does not load, and a session absent or expired (the
    session named)."""
    none = _probes(tmp_path, "full", config=tmp_path / "no-such-config")
    broken = tmp_path / "broken-config"
    (broken / "cfg").mkdir(parents=True)
    (broken / "cfg" / "_config.yml").write_text("{ not: [ yaml\n")
    unloaded = _probes(tmp_path, "full", config=broken)
    session = _probes(tmp_path, "full",
                      preflight=(2, "session: aws-main (aws, profile p): EXPIRED at 2001-02-03T00:00:00+00:00"))
    for done in (none, unloaded, session):
        assert done.returncode == 1 and "docker answers" in done.stdout, done.stdout
        assert done.stdout.splitlines()[-1].endswith("nothing was changed")
    assert str(tmp_path / "no-such-config") in none.stdout.splitlines()[-1]
    assert "aws-main" in session.stdout.splitlines()[-1]
    last = [done.stdout.splitlines()[-1].replace(str(tmp_path / "no-such-config"), "<root>")
            .replace(str(broken), "<root>").replace(str(REPO / "tests" / "fixtures" / "config"), "<root>")
            for done in (none, unloaded, session)]
    assert len(set(last)) == 3, last                                       # three causes, three different lines


def test_pypi_is_refused_naming_the_standing_decision_before_anything_is_asked(tmp_path: Path):
    """Specification 013: TestPyPI until 1.0. The recipe asks nothing (no venv, no index, no daemon)."""
    done = _probes(tmp_path, "pypi")
    assert done.returncode == 2 and "TestPyPI until 1.0" in done.stdout
    assert OWN not in done.stdout and ELSEWHERE not in done.stdout and "docker" not in done.stdout


@pytest.mark.parametrize("recipe", [("release", "patch", "--full"), ("release-take", "patch"), ("_release-probes",)])
@pytest.mark.parametrize("word", ["without=docker", "nope"])
def test_no_release_recipe_takes_an_exclusion_or_a_word_it_does_not_know(tmp_path: Path, recipe: tuple[str, ...],
                                                                         word: str):
    """FR-006: `release`, `release-take` and the probes refuse a word they do not know, an exclusion among
    them, by name, exit 2, before anything is asked: docker and the probe scripts never run."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    asked = tmp_path / "asked"
    _stub(bin_dir, "docker", f'echo "docker $*" >> "{asked}"\n')
    real_uv = shutil.which("uv")
    _stub(bin_dir, "uv", f'case "$*" in *{OWN}*|*{ELSEWHERE}*|*"sync --all-extras"*) echo "uv $*" >> "{asked}";; esac\n'
                         f'exec "{real_uv}" "$@"\n')
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CSIS_CONFIG_ROOT", "VIRTUAL_ENV"))}
    env.update({"PATH": f"{bin_dir}:{os.environ['PATH']}", "CSIS_CONFIG_ROOT": str(tmp_path / "no-config")})
    done = subprocess.run(["just", *recipe, word], cwd=REPO, capture_output=True, text=True, env=env, timeout=300)
    lines = done.stdout.strip().splitlines()
    assert done.returncode == 2 and len(lines) == 1 and f"'{word}'" in lines[0], done.stdout + done.stderr
    assert not asked.exists(), asked.read_text()


@pytest.mark.parametrize("state", FAMILY_STATES)
@pytest.mark.parametrize("lacking", ["cs-image-system-okta-opa-plugin", "cs-image-system-aws-runtime-plugin",
                                     "cs-image-system-aws-tofu-ebs-instance-plugin",
                                     "cs-image-system-aws-state-plugin", "cs-image-system-packer-plugin"])
def test_a_release_refuses_when_no_published_release_of_a_family_meets_its_range(tmp_path: Path, state: str,
                                                                                 lacking: str):
    """Spec 008, T048 (the Okta plugin); spec 007, T068 (the AWS family's
    three; spec 023, the Packer image builder): the released-elsewhere
    probe reads every released-elsewhere extra, the image builder's among
    them, and asks TestPyPI for each range, so an index that holds every
    other family's releases but none of ``lacking`` inside its range
    refuses the release (exit 1), naming it; with one inside it, it passes.
    In each state the tree takes (ranges between releases, exact pins at a
    release's commit, where CI runs this on the tag)."""
    import importlib.machinery
    import importlib.util

    from packaging.version import Version
    loader = importlib.machinery.SourceFileLoader("with_released_families", str(REPO / "scripts" / ELSEWHERE))
    spec = importlib.util.spec_from_loader("with_released_families", loader)
    assert spec is not None
    script = importlib.util.module_from_spec(spec)
    loader.exec_module(script)
    manifest = family_manifest(tmp_path, script.probed_requirements(), state)
    # what the index holds of each family comes from its own requirement, whatever version a release pinned
    held = {script.Requirement(r).name: {Version(v) for v in held_around(r)}
            for r in script.probed_requirements(manifest)}
    assert lacking in held, sorted(held)
    asked: set[str] = set()

    def index(missing: set[Version]):
        def answer(which: str, name: str) -> set[Version]:
            asked.add(which)
            return missing if name == lacking else held[name]
        return answer
    said: list[str] = []
    assert script.check("test", asked=index({Version(NEVER_INSIDE)}), say=said.append, pyproject=manifest) == 1
    assert any(lacking in line and "NO release" in line for line in said)
    assert script.check("test", asked=index(held[lacking]), say=lambda _line: None, pyproject=manifest) == 0
    assert asked == {"test"}                                     # TestPyPI alone, where the families release
