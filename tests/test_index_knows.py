# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""scripts/index-knows --installable: is a release installable now? (specification 015)

A stand-in `uv` on the PATH records its arguments and answers as each test
tells it; nothing here reaches an index. Held: the mode asks `uv pip install
--dry-run` afresh, with a scratch target and the release's index form, and
exits 0 when uv resolves, 1 with the resolver's reason when it does not, 2
when the index could not be reached; the three-argument form (is it
listed?) answers as before and asks no installer.
"""
from __future__ import annotations

import importlib.machinery
import importlib.util
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "scripts" / "index-knows"
UMBRELLA = "cs-image-system[all]==0.1.1"

STAND_IN = """#!{python}
import json, os, sys
with open(os.environ["UV_STUB_LOG"], "a") as log:
    target = sys.argv[sys.argv.index("--target") + 1] if "--target" in sys.argv else None
    log.write(json.dumps({{"argv": sys.argv[1:], "target_existed": bool(target) and os.path.isdir(target)}}) + "\\n")
sys.stderr.write(os.environ.get("UV_STUB_SAYS", ""))
sys.exit(int(os.environ.get("UV_STUB_RC", "0")))
"""

RESOLVER_NO = """Using CPython 3.13.0 interpreter at: /x/python
error: No solution found when resolving dependencies
  cause: Because there is no version of cs-image-system-tofu-roots==0.2.4 and cs-image-system[all]==0.1.1 depends on cs-image-system-tofu-roots==0.2.4, we can conclude that cs-image-system[all]==0.1.1 cannot be used.
"""
UNREACHABLE = """Using CPython 3.13.0 interpreter at: /x/python
error: Request failed after 3 retries in 11.0s
  cause: Failed to fetch: `https://test.pypi.org/simple/cs-image-system/`
  cause: error sending request for url (https://test.pypi.org/simple/cs-image-system/)
  cause: client error (Connect)
  cause: tcp connect error
"""
LISTED_NOT_FETCHABLE = """Using CPython 3.13.0 interpreter at: /x/python
error: Failed to fetch: `https://test-files.pythonhosted.org/packages/cs_image_system-0.1.1-py3-none-any.whl`
  cause: HTTP status client error (404 Not Found) for url (https://test-files.pythonhosted.org/packages/cs_image_system-0.1.1-py3-none-any.whl)
"""
CANNOT_PARSE = """error: Failed to parse: `cs-image-system[all]=0.1.1`
  cause: no such comparison operator "=", must be one of ~= == != <= >= < > ===
"""


def _ask(tmp_path: Path, *args: str, rc: int = 0, says: str = "") -> tuple[subprocess.CompletedProcess[str], list[dict[str, Any]]]:
    """Run the script with the stand-in `uv` first on the PATH; its answer and the calls it saw."""
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir(exist_ok=True)
    uv = bin_dir / "uv"
    uv.write_text(STAND_IN.format(python=sys.executable))
    uv.chmod(0o755)
    log = tmp_path / "uv.log"
    env = {**os.environ, "PATH": f"{bin_dir}{os.pathsep}{os.environ['PATH']}", "UV_STUB_LOG": str(log),
           "UV_STUB_RC": str(rc), "UV_STUB_SAYS": says}
    done = subprocess.run([sys.executable, str(SCRIPT), *args], env=env, capture_output=True, text=True,
                          cwd=tmp_path, timeout=60)
    calls = [json.loads(line) for line in log.read_text().splitlines()] if log.exists() else []
    return done, calls


def _after(argv: list[str], flag: str) -> str:
    return argv[argv.index(flag) + 1]


def test_installable_asks_uv_afresh_with_the_release_index_form_and_installs_nothing(tmp_path):
    done, calls = _ask(tmp_path, "--installable", UMBRELLA)
    assert done.returncode == 0, done.stderr
    assert len(calls) == 1
    argv = calls[0]["argv"]
    assert argv[:3] == ["pip", "install", "--dry-run"]
    assert {"--refresh", "--no-cache"} <= set(argv)
    assert _after(argv, "--color") == "never"                        # a reason free of escapes, whatever FORCE_COLOR says
    assert "--no-deps" not in argv
    assert _after(argv, "--index-url") == "https://test.pypi.org/simple/"
    assert _after(argv, "--extra-index-url") == "https://pypi.org/simple/"
    assert _after(argv, "--index-strategy") == "unsafe-first-match"
    assert Path(_after(argv, "--python")) == Path(sys.executable)
    target = Path(_after(argv, "--target"))
    assert calls[0]["target_existed"] and not target.exists()       # a scratch target, gone afterwards
    assert REPO not in target.parents and tmp_path not in target.parents
    assert argv[-1] == UMBRELLA


def test_installable_passes_no_deps_and_every_requirement_through(tmp_path):
    done, calls = _ask(tmp_path, "--installable", "--no-deps", "cs-image-system-kit==0.2.5", "cs-image-system-tofu-roots==0.2.4")
    assert done.returncode == 0, done.stderr
    argv = calls[0]["argv"]
    assert "--no-deps" in argv
    assert argv[-2:] == ["cs-image-system-kit==0.2.5", "cs-image-system-tofu-roots==0.2.4"]


def test_not_installable_exits_1_and_carries_the_resolvers_reason(tmp_path):
    done, calls = _ask(tmp_path, "--installable", UMBRELLA, rc=1, says=RESOLVER_NO)
    assert done.returncode == 1
    assert len(calls) == 1                                           # asked once: the caller decides when to ask again
    said = done.stdout + done.stderr
    assert "cs-image-system-tofu-roots==0.2.4" in said               # the package the resolver named
    assert "Using CPython" not in said                               # its reason, not uv's chatter


def test_not_installable_without_a_cause_line_carries_the_last_lines(tmp_path):
    done, _ = _ask(tmp_path, "--installable", UMBRELLA, rc=1, says="error: something odd\n  the-last-detail-line\n")
    assert done.returncode == 1
    assert "the-last-detail-line" in done.stdout + done.stderr


def test_a_listed_file_the_installer_cannot_fetch_yet_exits_1(tmp_path):
    done, _ = _ask(tmp_path, "--installable", UMBRELLA, rc=1, says=LISTED_NOT_FETCHABLE)
    assert done.returncode == 1
    assert "404" in done.stdout


def test_a_question_uv_refuses_is_an_error_not_a_wait(tmp_path):
    done, calls = _ask(tmp_path, "--installable", "cs-image-system[all]=0.1.1", rc=2, says=CANNOT_PARSE)
    assert done.returncode == 2                                      # never 1: callers wait on 1
    assert len(calls) == 1
    assert done.stdout == ""
    assert "comparison operator" in done.stderr


@pytest.mark.parametrize("rc", [1, 2])
def test_an_index_that_cannot_be_reached_exits_2(tmp_path, rc):
    done, calls = _ask(tmp_path, "--installable", UMBRELLA, rc=rc, says=UNREACHABLE)
    assert done.returncode == 2
    assert len(calls) == 1
    assert "test.pypi.org" in done.stderr


def test_installable_without_a_requirement_is_a_usage_error_and_asks_nothing(tmp_path):
    for args in (("--installable",), ("--installable", "--no-deps")):
        done, calls = _ask(tmp_path, *args)
        assert done.returncode == 2
        assert calls == []


def test_the_listed_form_answers_as_before_and_asks_no_installer(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location(
        "index_knows", SCRIPT, loader=importlib.machinery.SourceFileLoader("index_knows", str(SCRIPT)))
    assert spec and spec.loader
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    page = b'{"name":"cs-image-system","versions":["0.1.1"],"files":[]}'
    monkeypatch.setattr(m, "fetch", lambda url, project: page if project == "cs-image-system" else None)
    ran: list[Any] = []
    monkeypatch.setattr(subprocess, "run", lambda *a, **k: ran.append(a))
    assert m.main(["index-knows", "https://test.pypi.org/simple/", "cs-image-system", "0.1.1"]) == 0
    assert m.main(["index-knows", "https://test.pypi.org/simple/", "cs-image-system", "0.1.2"]) == 1
    assert m.main(["index-knows", "https://test.pypi.org/simple/", "never-seen", "0.1.0"]) == 1
    assert ran == []


def _load(name: str, path: Path) -> Any:
    loader = importlib.machinery.SourceFileLoader(name, str(path))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m                    # dataclasses resolve their annotations through the module
    loader.exec_module(m)
    return m


def test_installable_asks_with_the_one_install_forms_index_options(monkeypatch):
    """Constitution VIII: the release's index form has one owner (``cs_image_system.extras.INDEX_OPTIONS``);
    whatever it says is what the installable ask uses."""
    import shlex

    from cs_image_system import extras
    m = _load("index_knows_form", SCRIPT)
    form = "--index-url https://example.invalid/simple/ --index-strategy first-index"
    monkeypatch.setattr(extras, "INDEX_OPTIONS", form)
    ran: list[list[str]] = []

    def fake(cmd, **kw):
        ran.append([str(c) for c in cmd])
        return subprocess.CompletedProcess(cmd, 0, "", "")
    monkeypatch.setattr(m.subprocess, "run", fake)
    assert m.installable(False, [UMBRELLA]) == 0
    [argv] = ran
    words = shlex.split(form)
    at = argv.index(words[0])
    assert argv[at:at + len(words)] == words
    assert "https://test.pypi.org/simple/" not in argv


def test_the_take_and_the_watch_ask_about_the_same_release_requirement(tmp_path):
    """Constitution VIII: release-take's wait and release-watch's look ask index-knows whether one and the same
    requirement installs: the umbrella with every extra, at the release."""
    from packaging.requirements import Requirement
    release = _load("release_script_for_index_knows", REPO / "scripts" / "release.py")
    watch = _load("release_watch_for_index_knows", REPO / "scripts" / "release-watch")
    take = release.Family(root=tmp_path, sibling=None).knows_command("0.1.9")
    asked: list[list[str]] = []

    def run(cmd, **kw):
        asked.append([str(c) for c in cmd])
        return watch.Done(0)
    watch.Watch("0.1.9", tmp_path, tmp_path, run=run, gh="/bin/gh", say=[].append).index_reads()
    looks = [a for a in asked if "--installable" in a]
    assert looks, "the watch asked whether the release installs"
    took = take[take.index("--installable") + 1:]
    assert all(a[a.index("--installable") + 1:] == took for a in looks)
    [requirement] = took
    wanted = Requirement(requirement)
    assert (wanted.name, wanted.extras, str(wanted.specifier)) == ("cs-image-system", {"all"}, "==0.1.9")
