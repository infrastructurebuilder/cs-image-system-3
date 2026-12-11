# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""scripts/isolated-run decides strictly and installs only what is declared.

The script runs one package's tests in an environment that holds only that
package and what it declares. Held here, against a stubbed shell and wheels
the test writes: a run passes only when tests were collected, none was
skipped and none failed; a step that cannot start means the tests did not
run, which is a failure; and the distributions installed from this
repository's build are exactly those the requirement reaches through
declared dependencies, with the extras asked for.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import sys
import zipfile
from pathlib import Path
from typing import Any

import pytest
from packaging.requirements import Requirement

REPO = Path(__file__).resolve().parents[1]


def _script() -> Any:
    loader = importlib.machinery.SourceFileLoader("isolated_run", str(REPO / "scripts" / "isolated-run"))
    spec = importlib.util.spec_from_loader("isolated_run", loader)
    assert spec is not None
    m = importlib.util.module_from_spec(spec)
    sys.modules["isolated_run"] = m          # its dataclasses look their module up by name
    loader.exec_module(m)
    return m


I = _script()


def _wheel(directory: Path, name: str, requires: list[str]) -> Path:
    directory.mkdir(parents=True, exist_ok=True)
    stem = name.replace("-", "_")
    path = directory / f"{stem}-1.0-py3-none-any.whl"
    with zipfile.ZipFile(path, "w") as z:
        z.writestr(f"{stem}-1.0.dist-info/METADATA",
                   "\n".join([f"Name: {name}", "Version: 1.0", *(f"Requires-Dist: {r}" for r in requires)]) + "\n")
    return path


def _junit(tests: int, skipped: int = 0, failures: int = 0, errors: int = 0) -> str:
    return (f'<testsuites><testsuite name="pytest" tests="{tests}" skipped="{skipped}" '
            f'failures="{failures}" errors="{errors}"/></testsuites>')


# ------------------------------------------------------------ the verdict

@pytest.mark.parametrize("counts, passes", [
    (I.Counts(collected=5, skipped=0, failed=0), True),
    (I.Counts(collected=0, skipped=0, failed=0), False),     # nothing collected
    (I.Counts(collected=5, skipped=1, failed=0), False),     # a skipped test did not run
    (I.Counts(collected=5, skipped=0, failed=1), False),
    (None, False),                                            # pytest never wrote a report
])
def test_a_run_passes_only_when_tests_ran_and_none_was_skipped_or_failed(counts, passes):
    assert I.verdict(counts)[0] is passes


def test_the_report_is_read_as_totals_and_an_error_counts_as_a_failure(tmp_path: Path):
    report = tmp_path / "junit.xml"
    assert I.read_counts(report) is None
    report.write_text(_junit(tests=7, skipped=2, failures=1, errors=1))
    assert I.read_counts(report) == I.Counts(collected=7, skipped=2, failed=2)


# ------------------------------------------------------------ what is installed

def test_the_closure_follows_declared_dependencies_and_the_extras_asked_for(tmp_path: Path):
    d = tmp_path / "wheels"
    _wheel(d, "pkg-plugin", ["pkg-kit==1.0", "thirdparty>=2", 'pkg-testkit[extra]==1.0 ; extra == "test"'])
    _wheel(d, "pkg-kit", ["pkg-contract>=1"])
    _wheel(d, "pkg-contract", [])
    _wheel(d, "pkg-testkit", ['pkg-engine==1.0', 'pytest>=8 ; extra == "extra"'])
    _wheel(d, "pkg-engine", ["pkg-kit==1.0"])
    _wheel(d, "pkg-other-plugin", ["pkg-kit==1.0"])            # built here, declared by nobody asked
    wheels = I.wheels_by_name(d)
    bare = I.closure(Requirement("pkg-plugin"), wheels)
    assert sorted(bare) == ["pkg-contract", "pkg-kit", "pkg-plugin"]
    with_tests = I.closure(Requirement("pkg-plugin[test]"), wheels)
    assert sorted(with_tests) == ["pkg-contract", "pkg-engine", "pkg-kit", "pkg-plugin", "pkg-testkit"]
    assert with_tests["pkg-testkit"] == {"", "extra"} and with_tests["pkg-plugin"] == {"", "test"}
    lines = I.install_lines(with_tests, wheels)
    assert all(" @ file://" in line for line in lines) and any(line.startswith("pkg-testkit[extra] @ ") for line in lines)


# ------------------------------------------------------------ the whole run, with a stubbed shell

class _Shell:
    """Answers each command by its first distinguishing words; writes the
    wheels on the build and the junit report on the pytest call."""

    def __init__(self, tmp_path: Path, *, junit: str | None, fail: str | None = None, stray: str | None = None):
        self.tmp_path, self.junit, self.fail, self.stray = tmp_path, junit, fail, stray
        self.calls: list[list[str]] = []

    def __call__(self, cmd, cwd):
        cmd = [str(c) for c in cmd]
        self.calls.append(cmd)
        step = " ".join(cmd[:3])
        if self.fail and self.fail in " ".join(cmd):
            return I.Done(1, "it broke")
        if step.startswith("uv build --all-packages"):
            out = Path(cmd[cmd.index("--out-dir") + 1])
            _wheel(out, "cs-image-system-thing-plugin", ["cs-image-system-kit==1.0", "thirdparty>=1"])
            _wheel(out, "cs-image-system-kit", [])
        if step.startswith("uv pip list"):
            names = ["cs-image-system-thing-plugin", "cs-image-system-kit", "thirdparty", *([self.stray] if self.stray else [])]
            return I.Done(0, "\n".join(f"{n}==1.0" for n in names))
        if "pytest" in cmd and self.junit is not None:
            next(Path(c.split("=", 1)[1]) for c in cmd if c.startswith("--junitxml=")).write_text(self.junit)
        return I.Done(0, "")


def _run(tmp_path: Path, shell: _Shell) -> tuple[int, list[str]]:
    said: list[str] = []
    root = tmp_path / "pkg"
    root.mkdir(exist_ok=True)
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    rc = I.run("thing", "cs-image-system-thing-plugin", root, [], copy_outside=False, shell=shell, say=said.append,
               work=work)
    return rc, said


def test_a_clean_run_passes_and_installs_each_workspace_distribution_from_its_wheel(tmp_path: Path):
    shell = _Shell(tmp_path, junit=_junit(tests=4))
    rc, said = _run(tmp_path, shell)
    assert rc == 0 and "passed" in said[-1]
    install = next(c for c in shell.calls if c[:3] == ["uv", "pip", "install"])
    ours = [a for a in install if a.startswith("cs-image-system-")]
    assert len(ours) == 2 and all(" @ file://" in a for a in ours)          # by file: nothing of ours from an index
    pytest_call = next(c for c in shell.calls if "pytest" in c)
    assert "pythonpath" not in " ".join(pytest_call) and "-c" in pytest_call  # the package's own settings alone


def test_the_declared_test_paths_are_handed_to_pytest_by_name(tmp_path: Path):
    """A suite's default paths are its settings' ``testpaths``. They are
    named on the command line and never left to pytest, which applies them
    only when started in its own root: a copy of the package would
    otherwise have every directory under it collected, the ones that need
    a daemon included."""
    root = tmp_path / "pkg"
    root.mkdir()
    (root / "pyproject.toml").write_text('[tool.pytest.ini_options]\ntestpaths = ["tests/unit", "tests/pipeline"]\n')
    shell = _Shell(tmp_path, junit=_junit(tests=4))
    rc, _said = _run(tmp_path, shell)
    assert rc == 0
    call = next(c for c in shell.calls if "pytest" in c)
    assert call[-2:] == [str(root / "tests/unit"), str(root / "tests/pipeline")]
    # paths asked for by name take their place
    shell = _Shell(tmp_path, junit=_junit(tests=4))
    said: list[str] = []
    assert I.run("thing", "cs-image-system-thing-plugin", root, ["tests/unit"], copy_outside=False, shell=shell,
                 say=said.append, work=tmp_path / "work") == 0
    assert next(c for c in shell.calls if "pytest" in c)[-1] == str(root / "tests/unit")


@pytest.mark.parametrize("junit", [_junit(tests=0), _junit(tests=4, skipped=1), _junit(tests=4, failures=1), None])
def test_no_tests_a_skip_a_failure_or_no_report_each_fail_the_run(tmp_path: Path, junit):
    rc, said = _run(tmp_path, _Shell(tmp_path, junit=junit))
    assert rc == 1 and "FAILED" in said[-1]


@pytest.mark.parametrize("step", ["uv build", "uv venv", "uv pip install"])
def test_a_step_that_does_not_succeed_means_the_tests_did_not_run(tmp_path: Path, step: str):
    shell = _Shell(tmp_path, junit=_junit(tests=4), fail=step)
    rc, said = _run(tmp_path, shell)
    assert rc == 1 and "did not run" in said[-1]
    assert not any("pytest" in c for c in shell.calls)


def test_an_undeclared_distribution_of_this_repository_in_the_environment_fails_the_run(tmp_path: Path):
    shell = _Shell(tmp_path, junit=_junit(tests=4), stray="cs-image-system-neighbour-plugin")
    rc, said = _run(tmp_path, shell)
    assert rc == 1 and "cs-image-system-neighbour-plugin" in said[-1]
    assert not any("pytest" in c for c in shell.calls)


# ------------------------------------------------------------ a distribution of this repository's name built elsewhere

#: a distribution named as this repository's that the workspace does not build: one released from its own
#: repository, as the Packer image builder is (specification 023, D4)
ELSEWHERE = "cs-image-system-elsewhere-plugin"


class _ElsewhereShell(_Shell):
    """The thing plugin declares, under its ``test`` extra alone, a requirement on ``ELSEWHERE``."""

    def __call__(self, cmd, cwd):
        cmd = [str(c) for c in cmd]
        if " ".join(cmd[:3]).startswith("uv build --all-packages"):
            self.calls.append(cmd)
            out = Path(cmd[cmd.index("--out-dir") + 1])
            _wheel(out, "cs-image-system-thing-plugin",
                   ["cs-image-system-kit==1.0", "thirdparty>=1", f'{ELSEWHERE}>=0.2,<0.3 ; extra == "test"'])
            _wheel(out, "cs-image-system-kit", [])
            return I.Done(0, "")
        return super().__call__(cmd, cwd)


def _run_requiring(tmp_path: Path, shell: _Shell, requirement: str) -> tuple[int, list[str]]:
    said: list[str] = []
    root = tmp_path / "pkg"
    root.mkdir(exist_ok=True)
    work = tmp_path / "work"
    work.mkdir(exist_ok=True)
    rc = I.run("thing", requirement, root, [], copy_outside=False, shell=shell, say=said.append, work=work)
    return rc, said


def test_a_distribution_of_this_repositorys_name_the_build_does_not_hold_comes_from_the_index(tmp_path: Path):
    """D4: under an extra asked for, the requirement reaches a distribution of this repository's name that the
    workspace does not build. The install is given the one install form's index options, that distribution in
    the environment is declared (not a stray), and the run names it as from the index."""
    import shlex

    from cs_image_system import extras
    shell = _ElsewhereShell(tmp_path, junit=_junit(tests=4), stray=ELSEWHERE)     # the index installed it
    rc, said = _run_requiring(tmp_path, shell, "cs-image-system-thing-plugin[test]")
    assert rc == 0 and "passed" in said[-1]
    install = next(c for c in shell.calls if c[:3] == ["uv", "pip", "install"])
    form = shlex.split(extras.INDEX_OPTIONS)
    at = install.index(form[0])
    assert install[at:at + len(form)] == form
    ours = [a for a in install if a.startswith("cs-image-system-")]
    assert len(ours) == 2 and all(" @ file://" in a for a in ours)           # what the build holds, still by file
    assert any("from the index" in line and ELSEWHERE in line for line in said)


def test_the_same_distribution_under_an_extra_not_asked_for_names_no_index(tmp_path: Path):
    shell = _ElsewhereShell(tmp_path, junit=_junit(tests=4))
    rc, said = _run_requiring(tmp_path, shell, "cs-image-system-thing-plugin")
    assert rc == 0 and "passed" in said[-1]
    install = next(c for c in shell.calls if c[:3] == ["uv", "pip", "install"])
    assert "--index-url" not in install and "--extra-index-url" not in install
    assert not any("from the index" in line for line in said)


# ------------------------------------------------------------ the two ends of a provider's SDK range

def _sdk_wheels(directory: Path, built: str, spec: str = ">=0.2,<0.3") -> dict[str, Path]:
    directory.mkdir(parents=True, exist_ok=True)
    stem = "cs_image_system_base"
    kit = directory / f"{stem}-{built}-py3-none-any.whl"
    with zipfile.ZipFile(kit, "w") as z:
        z.writestr(f"{stem}-{built}.dist-info/METADATA", f"Name: cs-image-system-base\nVersion: {built}\n")
    _wheel(directory, "cs-image-system-thing-plugin", [f"cs-image-system-base{spec}", "thirdparty>=1"])
    return I.wheels_by_name(directory)


def _versions(*texts: str):
    from packaging.version import Version
    return lambda name: {Version(t) for t in texts}


class _Asks:
    """The installable ask (`index-knows --installable --no-deps`): answers each ask with one exit and what it
    said, and records the requirement asked."""

    def __init__(self, rc: int = 0, out: str = ""):
        self.rc, self.out = rc, out
        self.asked: list[str] = []

    def __call__(self, name: str, version) -> tuple[int, str]:
        self.asked.append(f"{name}=={version}")
        return self.rc, self.out


@pytest.mark.parametrize("held, built, end, version, from_index", [
    ((), "0.2.0", "low", "0.2.0", False),                       # nothing published: the build, at both ends
    ((), "0.2.0", "high", "0.2.0", False),
    (("0.2.0", "0.2.1"), "0.2.2", "low", "0.2.0", True),        # the oldest published one in the range
    (("0.2.0", "0.2.1"), "0.2.2", "high", "0.2.2", False),      # the build is newer than anything published
    (("0.2.0", "0.2.1"), "0.2.1", "high", "0.2.1", True),       # the build's version is published: from the index
    (("0.1.10", "0.3.0"), "0.2.0", "low", "0.2.0", False),      # published versions outside the range do not count
])
def test_each_end_is_the_lowest_or_highest_version_in_the_range_and_says_where_it_comes_from(
        tmp_path: Path, held, built: str, end: str, version: str, from_index: bool):
    wheels = _sdk_wheels(tmp_path / "wheels", built)
    asks = _Asks(0)
    [choice] = I.sdk_choices(Requirement("cs-image-system-thing-plugin"), wheels, end, _versions(*held), asks)
    assert (choice.name, str(choice.version), choice.from_index) == ("cs-image-system-base", version, from_index)
    assert (I.FROM_INDEX in choice.said()) is from_index and (I.FROM_BUILD in choice.said()) is not from_index
    # the installable ask is made only for a version the page lists, once
    assert asks.asked == ([f"cs-image-system-base=={version}"] if from_index else [])


# specification 015 (D2): a version the page lists comes from the index only when the installer can install it
@pytest.mark.parametrize("rc, from_index, line", [
    (0, True, None),                                 # listed and installable: from the index, as before
    (1, False, "NOT_YET_INSTALLABLE"),               # listed, not installable yet: this checkout's build, said
    (2, False, "INSTALLABLE_UNASKED"),               # TestPyPI could not be asked: the build, said
])
def test_a_listed_version_comes_from_the_index_only_when_it_is_installable(
        tmp_path: Path, rc: int, from_index: bool, line: str | None):
    wheels = _sdk_wheels(tmp_path / "wheels", "0.2.1")
    asks = _Asks(rc, "because cs-image-system-base==0.2.1 has no file yet")
    [choice] = I.sdk_choices(Requirement("cs-image-system-thing-plugin"), wheels, "high",
                             _versions("0.2.0", "0.2.1"), asks)
    assert asks.asked == ["cs-image-system-base==0.2.1"]
    assert (str(choice.version), choice.from_index) == ("0.2.1", from_index)
    assert (I.FROM_INDEX in choice.said()) is from_index and (I.FROM_BUILD in choice.said()) is not from_index
    for other in ("NOT_YET_INSTALLABLE", "INSTALLABLE_UNASKED"):
        assert (getattr(I, other) in choice.said()) is (other == line)
    if rc == 1:
        assert "cs-image-system-base==0.2.1" in choice.said(), "the line carries the installer's reason"


@pytest.mark.parametrize("rc", [1, 2])
def test_a_listed_end_that_does_not_install_and_is_not_this_build_refuses_the_run(tmp_path: Path, rc: int):
    """The low end listed (0.2.0) but not installable, or TestPyPI not asked: that is not the race (only the
    build's own version can be just published), so the run refuses after one ask, never testing another end."""
    wheels = _sdk_wheels(tmp_path / "wheels", "0.2.2")
    asks = _Asks(rc, "no file")
    with pytest.raises(ValueError, match="cs-image-system-base 0.2.0"):
        I.sdk_choices(Requirement("cs-image-system-thing-plugin"), wheels, "low", _versions("0.2.0", "0.2.1"), asks)
    assert asks.asked == ["cs-image-system-base==0.2.0"]
    rc_run, install = _sdk_run(tmp_path / "run", ("0.2.0", "0.2.1"), "0.2.2", "low", installable=rc)
    assert rc_run == 1 and install == [], "the run is refused before anything is installed"


def test_the_runs_own_package_is_never_asked_whether_it_installs(tmp_path: Path):
    """The run's own package is always this checkout's build (``settle``), so asking the installer is waste."""
    wheels = _sdk_wheels(tmp_path / "wheels", "0.2.1")
    asks = _Asks(0)
    I.sdk_choices(Requirement("cs-image-system-thing-plugin"), wheels, "high", _versions("0.2.1"), asks,
                  own="cs-image-system-base")
    assert asks.asked == []
    asks = _Asks(0)
    rc, _ = _sdk_run(tmp_path / "run", ("0.2.1",), "0.2.1", "high", asks=asks, own="cs-image-system-base")
    assert rc == 0 and asks.asked == []


def test_the_installable_ask_is_index_knows_for_the_one_library_alone(monkeypatch):
    import subprocess

    from packaging.version import Version
    ran: list[list[str]] = []

    def fake(cmd, **kw):
        ran.append([str(c) for c in cmd])
        return subprocess.CompletedProcess(cmd, 1, "index-knows: not installable: x", "")
    monkeypatch.setattr(I.subprocess, "run", fake)
    rc, out = I.installable_now("cs-image-system-base", Version("0.2.1"))
    assert rc == 1 and "not installable" in out
    [cmd] = ran
    assert cmd[0] == sys.executable and Path(cmd[1]) == REPO / "scripts" / "index-knows"
    assert cmd[2:] == ["--installable", "--no-deps", "cs-image-system-base==0.2.1"]


def test_a_range_that_neither_the_index_nor_the_build_satisfies_is_an_error(tmp_path: Path):
    wheels = _sdk_wheels(tmp_path / "wheels", "0.3.0")
    with pytest.raises(ValueError, match="cs-image-system-base"):
        I.sdk_choices(Requirement("cs-image-system-thing-plugin"), wheels, "high", _versions("0.1.10"), _Asks(0))


def test_an_index_that_cannot_be_asked_fails_the_run_and_nothing_is_guessed(tmp_path: Path):
    def unasked(name: str):
        raise I.IndexUnasked(f"{name}: no route to the index")
    said: list[str] = []
    root = tmp_path / "pkg"
    root.mkdir()
    work = tmp_path / "work"
    work.mkdir()
    shell = _Shell(tmp_path, junit=_junit(tests=4))
    real_build = shell.__call__

    def with_sdk(cmd, cwd):
        done = real_build(cmd, cwd)
        if " ".join(str(c) for c in cmd[:3]).startswith("uv build --all-packages"):
            _sdk_wheels(Path(cmd[cmd.index("--out-dir") + 1]), "0.2.0")
        return done
    rc = I.run("thing", "cs-image-system-thing-plugin", root, [], copy_outside=False, sdk_end="low",
               published=unasked, shell=with_sdk, say=said.append, work=work, installable=_Asks(0))
    assert rc == 1 and "did not run" in said[-1] and "no route to the index" in said[-1]
    assert not any("pytest" in c for c in shell.calls)



def test_the_index_asked_is_testpypi_where_every_release_goes_until_1_0():
    """Specification 013 (T021): a version TestPyPI alone holds is published, so
    the run installs it from there and compares this tree's build with its files."""
    assert I.INDEX_SIMPLE.startswith("https://test.pypi.org/simple/")


def test_a_version_counts_as_published_only_once_the_installers_page_lists_its_file(monkeypatch):
    """The release's own pushes ran CI while the upload was landing: the JSON API listed the kit 0.2.2, the
    simple page uv installs from did not yet, and the install of `==0.2.2` failed. The versions and digests
    are read from that simple page, so a version it does not list yet is this repository's build."""
    files = [{"filename": "cs_image_system_base-0.2.1-py3-none-any.whl", "hashes": {"sha256": "a" * 64}},
             {"filename": "cs_image_system_base-0.2.1.tar.gz", "hashes": {"sha256": "b" * 64}},
             {"filename": "cs_image_system_base-0.2.2.tar.gz", "hashes": {"sha256": "c" * 64}},
             {"filename": "not-a-distribution.txt"}]
    monkeypatch.setattr(I, "_simple_files", lambda name: files)
    from packaging.version import Version
    assert I.published_versions("cs-image-system-base") == {Version("0.2.1"), Version("0.2.2")}
    assert I.published_digests("cs-image-system-base", Version("0.2.1")) == {
        "cs_image_system_base-0.2.1-py3-none-any.whl": "a" * 64, "cs_image_system_base-0.2.1.tar.gz": "b" * 64}
    monkeypatch.setattr(I, "_simple_files", lambda name: files[:2])          # 0.2.2 not on the page yet
    assert I.published_versions("cs-image-system-base") == {Version("0.2.1")}


def _sdk_run(tmp_path: Path, held: tuple[str, ...], built: str, end: str, installable: int = 0,
             asks: _Asks | None = None, own: str | None = None, installs: list[Any] | None = None,
             seen: dict[str, Any] | None = None):
    """One SDK-end run under stubs. ``installs`` answers the install commands in turn (then they succeed);
    ``seen`` receives every install command and every line said."""
    root = tmp_path / "pkg"
    root.mkdir(parents=True)
    if own:
        (root / "pyproject.toml").write_text(f'[project]\nname = "{own}"\n')
    work = tmp_path / "work"
    work.mkdir()
    shell = _Shell(tmp_path, junit=_junit(tests=4))
    real = shell.__call__

    def with_sdk(cmd, cwd):
        done = real(cmd, cwd)
        step = " ".join(str(c) for c in cmd[:3])
        if step.startswith("uv pip install") and installs:
            return installs.pop(0)
        if step.startswith("uv build --all-packages"):
            (Path(cmd[cmd.index("--out-dir") + 1]) / "cs_image_system_kit-1.0-py3-none-any.whl").unlink()
            _sdk_wheels(Path(cmd[cmd.index("--out-dir") + 1]), built)
        if step.startswith("uv pip list"):       # what the SDK-pinning plugin's environment holds
            return I.Done(0, "\n".join(f"{n}==1.0" for n in ("cs-image-system-thing-plugin", "cs-image-system-base",
                                                              "thirdparty")))
        return done
    said: list[str] = []
    rc = I.run("thing", "cs-image-system-thing-plugin", root, [], copy_outside=False, sdk_end=end,
               published=_versions(*held), digests=lambda name, version: {}, shell=with_sdk, say=said.append,
               work=work, installable=asks or _Asks(installable, "no file yet"))
    install: list[str] = next((c for c in shell.calls if c[:3] == ["uv", "pip", "install"]), [])
    if seen is not None:
        seen["installs"] = [c for c in shell.calls if c[:3] == ["uv", "pip", "install"]]
        seen["said"] = said
    return rc, install


def test_a_published_sdk_version_is_installed_by_the_one_install_form(tmp_path: Path):
    """The low end is a version only an index holds: it is named by its pin, and the
    install reaches TestPyPI for it, PyPI first per name (no third-party name from TestPyPI)."""
    import shlex

    from cs_image_system import extras
    rc, install = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.2", "low")
    assert rc == 0 and "cs-image-system-base==0.2.0" in install
    form = shlex.split(extras.INDEX_OPTIONS)
    at = install.index(form[0])
    assert install[at:at + len(form)] == form


def test_the_index_form_is_the_one_install_forms(tmp_path: Path, monkeypatch):
    """Constitution VIII: the release's index form has one owner (``cs_image_system.extras.INDEX_OPTIONS``);
    whatever it says is what a pinned install uses."""
    import shlex

    from cs_image_system import extras
    form = "--index-url https://example.invalid/simple/ --index-strategy first-index"
    monkeypatch.setattr(extras, "INDEX_OPTIONS", form)
    rc, install = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.2", "low")
    words = shlex.split(form)
    at = install.index(words[0])
    assert rc == 0 and install[at:at + len(words)] == words
    assert "https://test.pypi.org/simple/" not in install


# specification 015 (T027): one installable yes, then the install, leaves a window; an install that cannot find
# the chosen version is the race's last window, handled as a listed version not yet installable
NO_VERSION = ("error: No solution found when resolving dependencies:\n  Because there is no version of "
              "cs-image-system-base=={v} and you require cs-image-system-base=={v}, we can conclude that your "
              "requirements are unsatisfiable.\n")
NO_FILE = ("error: Failed to download `cs-image-system-base=={v}`\n  Caused by: HTTP status client error (404 Not "
           "Found) for url (https://test-files.pythonhosted.org/packages/cs_image_system_base-{v}-py3-none-any.whl)\n")


@pytest.mark.parametrize("said_by_uv", [NO_VERSION, NO_FILE], ids=["no-version", "no-file"])
def test_an_install_that_cannot_find_the_builds_version_installs_this_build_instead(tmp_path: Path, said_by_uv):
    seen: dict[str, Any] = {}
    rc, _ = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.1", "high", installs=[I.Done(1, said_by_uv.format(v="0.2.1"))],
                     seen=seen)
    first, second = seen["installs"]
    assert "cs-image-system-base==0.2.1" in first
    assert rc == 0, seen["said"]
    assert "cs-image-system-base==0.2.1" not in second and "--index-url" not in second
    assert any(c.startswith("cs-image-system-base @ file:") for c in second)
    line = next(s for s in seen["said"] if "cs-image-system-base 0.2.1" in s and I.FROM_BUILD in s)
    assert I.NOT_YET_INSTALLABLE in line


@pytest.mark.parametrize("said_by_uv", [NO_VERSION, NO_FILE], ids=["no-version", "no-file"])
def test_an_install_that_cannot_find_another_version_refuses_the_run_by_name(tmp_path: Path, said_by_uv):
    seen: dict[str, Any] = {}
    rc, _ = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.2", "low", installs=[I.Done(1, said_by_uv.format(v="0.2.0"))],
                     seen=seen)
    assert rc == 1 and len(seen["installs"]) == 1
    assert "cs-image-system-base 0.2.0" in seen["said"][-1] and "did not run" in seen["said"][-1]


def test_an_install_that_fails_for_another_reason_fails_the_run_without_a_second_install(tmp_path: Path):
    seen: dict[str, Any] = {}
    other = "error: Because thirdparty>=1 depends on nothing-like-this==9 we can conclude it is unsatisfiable\n"
    rc, _ = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.1", "high", installs=[I.Done(1, other)], seen=seen)
    assert rc == 1 and len(seen["installs"]) == 1 and "did not run" in seen["said"][-1]


def test_the_builds_install_after_the_window_is_tried_once(tmp_path: Path):
    seen: dict[str, Any] = {}
    rc, _ = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.1", "high",
                     installs=[I.Done(1, NO_VERSION.format(v="0.2.1")), I.Done(1, "it broke")], seen=seen)
    assert rc == 1 and len(seen["installs"]) == 2 and "did not run" in seen["said"][-1]


def _two_sdk_pins(tmp_path: Path, versions: dict[str, str], built: dict[str, str]):
    """Two SDK libraries pinned from the index together (a release that publishes the kit line and the
    terraform line at once), with this repository's build of each."""
    from packaging.version import Version
    directory = tmp_path / "wheels"
    directory.mkdir(parents=True)
    for name, v in built.items():
        stem = name.replace("-", "_")
        with zipfile.ZipFile(directory / f"{stem}-{v}-py3-none-any.whl", "w") as z:
            z.writestr(f"{stem}-{v}.dist-info/METADATA", f"Name: {name}\nVersion: {v}\n")
    wheels = I.wheels_by_name(directory)
    chosen = [I.SdkChoice(name, Version(v), True) for name, v in sorted(versions.items())]
    return wheels, chosen


def _no_version(name: str, v: str) -> Any:
    """uv's resolver names only the first pin it cannot satisfy."""
    return I.Done(1, f"error: No solution found when resolving dependencies:\n  Because there is no version of "
                     f"{name}=={v} and you require {name}=={v}, we can conclude that your requirements are "
                     "unsatisfiable.\n")


def _install_two(tmp_path: Path, versions: dict[str, str], built: dict[str, str], answers: list[Any]):
    wheels, chosen = _two_sdk_pins(tmp_path, versions, built)
    found = {name: set() for name in wheels}
    calls: list[list[str]] = []

    def shell(cmd, cwd):
        calls.append(list(cmd))
        return answers.pop(0) if answers else I.Done(0)
    said: list[str] = []
    installed, chosen, refused = I.install_chosen(tmp_path / "python", found, wheels, chosen, shell=shell,
                                                  work=tmp_path, say=said.append, who="w", sdk_end="high")
    return installed, chosen, refused, calls, said


BASE, UTILS = "cs-image-system-base", "cs-image-system-hashicorp-utils"


def test_each_pin_an_install_cannot_find_in_turn_becomes_this_build(tmp_path: Path):
    """T027 / FR-005: the resolver names one missing pin per failure; with two libraries in the window
    together, each in turn is the build, said, and the install succeeds with no rerun."""
    versions = {BASE: "0.2.1", UTILS: "0.3.4"}
    installed, chosen, refused, calls, said = _install_two(
        tmp_path, versions, dict(versions), [_no_version(BASE, "0.2.1"), _no_version(UTILS, "0.3.4")])
    assert (installed.rc, refused, len(calls)) == (0, "", 3)
    assert not any(c.from_index for c in chosen)
    last = calls[-1]
    assert f"{BASE}==0.2.1" not in last and f"{UTILS}==0.3.4" not in last and "--index-url" not in last
    for name, v in versions.items():
        assert any(name in s and v in s and I.NOT_YET_INSTALLABLE in s and I.FROM_BUILD in s for s in said), said


def test_a_later_pin_an_install_cannot_find_that_is_not_the_build_refuses_by_name(tmp_path: Path):
    versions = {BASE: "0.2.1", UTILS: "0.3.3"}
    installed, chosen, refused, calls, said = _install_two(
        tmp_path, versions, {BASE: "0.2.1", UTILS: "0.3.4"},
        [_no_version(BASE, "0.2.1"), _no_version(UTILS, "0.3.3")])
    assert len(calls) == 2 and installed.rc == 1
    assert f"{UTILS} 0.3.3" in refused and I.NOT_YET_INSTALLABLE in refused


def test_a_run_from_this_repositorys_build_alone_names_no_index(tmp_path: Path):
    rc, install = _sdk_run(tmp_path, (), "0.2.0", "high")
    assert rc == 0 and "--index-url" not in install and "--extra-index-url" not in install


def test_a_listed_version_not_yet_installable_is_installed_from_this_build_with_no_index(tmp_path: Path):
    """The race of 0.1.15.dev1: the page listed the build's version before the installer could fetch it. The
    run installs this checkout's wheel by file, so the install names no pin and no index."""
    rc, install = _sdk_run(tmp_path, ("0.2.0", "0.2.1"), "0.2.1", "high", installable=1)
    assert rc == 0 and "cs-image-system-base==0.2.1" not in install and "--index-url" not in install
    assert any(c.startswith("cs-image-system-base @ file:") for c in install)


# ------------------------------------------------------------ the run's own package, and a changed SDK library

def test_the_runs_own_package_is_always_this_repositorys_build(tmp_path: Path):
    """spec 001, FR-026 and SC-011 (T144): a library tested in isolation is tested as THIS checkout built it,
    even when its version is published; the other SDK libraries still follow their range's end."""
    from packaging.version import Version
    wheels = _sdk_wheels(tmp_path / "wheels", "0.2.1")
    published = I.SdkChoice("cs-image-system-base", Version("0.2.1"), True)
    root = tmp_path / "base"
    root.mkdir()
    (root / "pyproject.toml").write_text('[project]\nname = "cs-image-system-base"\n')
    [own] = I.settle([published], wheels, I.own_distribution(root), lambda name, version: {})
    assert (own.from_index, own.own, str(own.version)) == (False, True, "0.2.1")
    assert I.FROM_BUILD in own.said() and "the run's own package" in own.said()
    [other] = I.settle([published], wheels, "cs-image-system-tofu-roots", lambda name, version: {})
    assert other == published, "another library at a published version still comes from the index"


def test_a_published_sdk_version_this_tree_changed_refuses_the_run_naming_the_bump(tmp_path: Path):
    """spec 001, FR-013 and its first edge case (T146): an SDK library taken from the index at the version this
    repository also builds must be this tree's build of it, file for file."""
    import hashlib

    from packaging.version import Version
    wheels = _sdk_wheels(tmp_path / "wheels", "0.2.1")
    wheel = wheels["cs-image-system-base"]
    ours = hashlib.sha256(wheel.read_bytes()).hexdigest()
    choice = I.SdkChoice("cs-image-system-base", Version("0.2.1"), True)
    assert I.settle([choice], wheels, None, lambda name, version: {wheel.name: ours}) == [choice]   # the same build
    assert I.settle([choice], wheels, None, lambda name, version: {}) == [choice]                   # nothing to compare
    with pytest.raises(ValueError, match="sdk-bump kit last"):
        I.settle([choice], wheels, None, lambda name, version: {wheel.name: "0" * 64})
    older = I.SdkChoice("cs-image-system-base", Version("0.2.0"), True)                        # another version: not ours
    assert I.settle([older], wheels, None, lambda name, version: {wheel.name: "0" * 64}) == [older]
