# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The leg runner: ``release.py legs``, which ``just full-test-legs`` and
``just full-test`` wrap (specification 003, research R2, R3, R5).

Through the release family's stubbed shell (tests/test_release_script.py's
``FakeShell``): the twelve legs of the data model run in order; each
prerequisite is asked once, before the first leg; a missing prerequisite
fails the legs that need it unless excluded by name; an exclusion is only a
word the caller wrote; the last line carries the counts and the names, and
the exit status is 0, 0 or 1 (contracts/full-test-verdict.md). Each test
asserts the commands run or not run, the exit status and the counts and
names a line carries; never a sentence."""
from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

import pytest
from test_release_script import FakeShell, R, _family, _sibling_repo

#: the data model's table, in run order, and the command each leg's call carries
LEGS = {
    "dev-pin-resolves": "dev-pin-resolves",
    "test-cloud-starters": "just test-cloud-starters",
    "test-quickstart": "just test-quickstart",
    "test-docker-live": "just test-docker-live",
    "test-mods": "just test-mods --strict",
    "test-posix-accounts": "just test-posix-accounts",
    "test-bake-steps": "just test-bake-steps",
    "runner-image": "just runner-image",
    "test-docker-bake": "just test-docker-bake",
    "test-docker-cycle": "just test-docker-cycle",
    "dry-run-all": "run --all",
    "state-query-strict": "state query --strict",
}
NEEDS = {"test-mods": {"docker", "reference"}, "dry-run-all": {"reference"}, "state-query-strict": {"reference"},
         **{n: {"docker"} for n in ("test-quickstart", "test-docker-live", "test-posix-accounts", "test-bake-steps",
                                    "runner-image", "test-docker-bake", "test-docker-cycle")}}
DOCKER = [n for n in LEGS if "docker" in NEEDS.get(n, ())]
REFERENCE = [n for n in LEGS if "reference" in NEEDS.get(n, ())]


class Shell(FakeShell):
    """The release family's stubbed shell, writing its calls into the same log the family says its lines to."""

    def __init__(self, log: list[str], answers=None):
        super().__init__(answers)
        self.log = log

    def __call__(self, cmd, **kw):
        self.log.append("$ " + " ".join(cmd))
        return super().__call__(cmd, **kw)


def _legs(tmp_path: Path, *words: str, answers=(), configured: bool = True, podman: bool = False, env=None,
          bar: bool = False):
    """Run ``legs`` with ``words``: (exit status, the log of said lines and calls, the shell)."""
    log: list[str] = []
    shell = Shell(log, list(answers))
    sibling = _sibling_repo(tmp_path, configured=configured)
    root = tmp_path / "system"
    root.mkdir()
    family = _family(root, shell, sibling, said=log, env=env)
    log.clear()                                         # the sibling's read is not the run's
    shell.calls.clear()
    try:
        code = family.legs(*words, podman=podman, bar=bar)
    except R.Refused as e:
        code = e.code
    return code, log, shell


def _ran(log: list[str]) -> list[str]:
    """The legs whose command the shell saw, in order."""
    calls = [line for line in log if line.startswith("$ ")]
    return [name for call in calls for name, needle in LEGS.items() if needle in call]


def _verdict(log: list[str]) -> tuple[str, list[int], set[str]]:
    """The last line's result word, its counts and the leg names it carries."""
    last = [line for line in log if not line.startswith("$ ")][-1]
    word = "FAILED" if "FAILED" in last else "EXCLUSIONS" if "EXCLUSIONS" in last else "passed"
    return word, [int(n) for n in re.findall(r"\b\d+\b", last)], {n for n in LEGS if re.search(rf"\b{n}\b", last)}


def _first_leg(log: list[str]) -> int:
    return next(i for i, line in enumerate(log) if line.startswith("$ ") and any(n in line for n in LEGS.values()))


# --------------------------------------------------------------------------- T004

def test_every_prerequisite_answering_runs_the_twelve_legs_in_order_and_passes(tmp_path: Path):
    code, log, shell = _legs(tmp_path)
    assert code == 0
    assert _ran(log) == list(LEGS)
    assert _verdict(log) == ("passed", [12], set())
    # each prerequisite asked once, before the first leg
    assert shell.count("docker info") == 1 and shell.count("just preflight") == 1
    first = _first_leg(log)
    assert log.index("$ docker info") < first and log.index("$ just preflight") < first


def test_the_reference_legs_run_over_one_private_copy_without_what_never_travels(tmp_path: Path):
    """A copy of the live tree, without its repository, generated trees, private files and provider cache,
    taken once for both reference legs and gone after the run."""
    sibling = _sibling_repo(tmp_path)
    for name in ("generated", "_private", ".tofu-plugin-cache"):
        (sibling / name).mkdir()
        (sibling / name / "x").write_text("x\n")
    seen: list[tuple[Path, list[str]]] = []

    def look(cmd: list[str]):
        copy = Path(cmd[cmd.index("--root-dir") + 1])
        seen.append((copy, sorted(p.name for p in copy.iterdir())))
        return R.Done(0)
    root = tmp_path / "system"
    root.mkdir()
    assert _family(root, FakeShell([("--root-dir", look)]), sibling).legs() == 0
    assert len(seen) == 2 and seen[0][0] == seen[1][0] and seen[0][0] != sibling
    assert seen[0][1] == ["cfg", "meta-state"]
    assert not seen[0][0].exists()


def test_list_prints_the_table_names_and_needs_and_runs_nothing(tmp_path: Path):
    code, log, shell = _legs(tmp_path, "list")
    assert code == 0 and shell.calls == []
    rows = [line for line in log if line.strip()]
    assert [row.split(":")[0].strip() for row in rows] == list(LEGS)
    for row in rows:
        name, rest = row.split(":", 1)
        needs = rest.split("--")[0]
        assert {n for n in ("docker", "reference") if n in needs} == NEEDS.get(name.strip(), set()), row
    assert not any("podman" in row for row in rows)                 # D1: the Podman legs are not in the table


def test_the_podman_legs_are_their_own_table(tmp_path: Path):
    code, log, shell = _legs(tmp_path, "list", podman=True)
    assert code == 0 and shell.calls == []
    assert [row.split(":")[0].strip() for row in log if row.strip()] == ["test-podman-cycle", "test-podman-desktop-cycle"]
    code, log, shell = _legs(tmp_path / "b", podman=True, env={"CSIS_PODMAN_HOST": "unix:///podman.sock"})
    assert code == 0 and shell.count("just test-podman-cycle") == 1 and shell.count("just test-podman-desktop-cycle") == 1
    assert shell.count("podman-machine-host") == 1 and shell.first("podman-machine-host") < shell.first("just test-podman")
    assert _verdict(log)[1] == [2] and shell.count("docker info") == 0 and shell.count("just test-mods") == 0


def test_a_podman_that_is_not_there_fails_its_leg_unless_excluded(tmp_path: Path):
    """No CSIS_PODMAN_HOST and no Podman Desktop machine answering: both legs fail, neither runs (R6);
    excluded by name, the run passes WITH EXCLUSIONS."""
    no_machine = [("podman-machine-host", R.Done(4, "", "no machine exists\n"))]
    code, log, shell = _legs(tmp_path / "a", podman=True, answers=no_machine)
    assert code == 1 and shell.count("just test-podman") == 0
    assert _verdict(log)[0] == "FAILED" and _verdict(log)[1] == [0, 2, 0]
    code, log, shell = _legs(tmp_path / "b", "without=podman-service", "without=podman-desktop", podman=True,
                             answers=no_machine)
    assert code == 0 and shell.calls == [] and _verdict(log)[:2] == ("EXCLUSIONS", [0, 2])


# --------------------------------------------------------------------------- the bar (full-test)

def test_full_test_runs_the_bar_first_then_the_legs(tmp_path: Path):
    code, log, shell = _legs(tmp_path, bar=True)
    assert code == 0 and shell.texts().index("just test") == 0 and shell.texts().count("just test") == 1
    assert _ran(log) == list(LEGS) and _verdict(log) == ("passed", [12], set())


def test_a_bar_that_fails_runs_no_leg_and_fails(tmp_path: Path):
    code, log, shell = _legs(tmp_path, bar=True, answers=[(r"just test", lambda cmd: R.Done(1 if cmd == ["just", "test"] else 0))])
    assert code == 1 and shell.texts() == ["just test"] and _ran(log) == []
    assert _verdict(log)[:2] == ("FAILED", [0, 1, 0])


@pytest.mark.parametrize("words", [("list",), ("check",), ("without=nope",)])
def test_full_test_refuses_a_word_it_cannot_run_before_the_bar(tmp_path: Path, words: tuple[str, ...]):
    """`list` is full-test-legs' alone; `check` is no word at all: neither ends 0 with no verdict."""
    code, log, shell = _legs(tmp_path, *words, bar=True)
    assert code == 2 and shell.calls == []


def test_check_is_not_a_word_of_the_legs(tmp_path: Path):
    code, _, shell = _legs(tmp_path, "check")
    assert code == 2 and shell.calls == []


# --------------------------------------------------------------------------- T005

def test_docker_missing_fails_the_legs_it_stops_and_runs_none_of_them(tmp_path: Path):
    code, log, _ = _legs(tmp_path, answers=[("docker info", R.Done(1))])
    assert code == 1
    assert not set(_ran(log)) & set(DOCKER)
    assert _ran(log) == [n for n in LEGS if n not in DOCKER]
    word, counts, names = _verdict(log)
    assert word == "FAILED" and names == set(DOCKER) and counts == [len(LEGS) - len(DOCKER), len(DOCKER), 0]
    # said before the first leg: docker, and every leg it stops
    told = [line for line in log[:_first_leg(log)] if "docker" in line and all(n in line for n in DOCKER)]
    assert told, log


def test_without_docker_runs_the_others_and_passes_with_exclusions(tmp_path: Path):
    code, log, shell = _legs(tmp_path, "without=docker", answers=[("docker info", R.Done(1))])
    assert code == 0 and shell.count("docker info") == 0
    assert _ran(log) == [n for n in LEGS if n not in DOCKER]
    word, counts, names = _verdict(log)
    assert word == "EXCLUSIONS" and names == set(DOCKER) and counts == [len(LEGS) - len(DOCKER), len(DOCKER)]


def test_a_leg_by_name_is_excluded_alone(tmp_path: Path):
    code, log, shell = _legs(tmp_path, "without=test-mods", "without=runner-image")
    assert code == 0 and shell.count("docker info") == 1 and shell.count("just preflight") == 1
    assert _ran(log) == [n for n in LEGS if n not in ("test-mods", "runner-image")]
    assert _verdict(log) == ("EXCLUSIONS", [10, 2], {"test-mods", "runner-image"})


@pytest.mark.parametrize("leg", ["runner-image", "test-quickstart", "dev-pin-resolves"])
def test_a_leg_that_fails_is_named_and_the_rest_still_run(tmp_path: Path, leg: str):
    code, log, _ = _legs(tmp_path, answers=[(LEGS[leg], R.Done(1))])
    assert code == 1 and _ran(log) == list(LEGS)
    assert _verdict(log) == ("FAILED", [12, 1, 0], {leg})


@pytest.mark.parametrize("words", [("without=nope",), ("without=docker", "without=podman"), ("bogus",), ("without=",)])
def test_an_unknown_name_is_refused_before_anything_runs(tmp_path: Path, words: tuple[str, ...]):
    code, log, shell = _legs(tmp_path, *words)
    assert code == 2 and shell.calls == []


def test_nothing_in_the_environment_excludes_a_leg(tmp_path: Path, monkeypatch):
    hints = {"WITHOUT": "docker", "CSIS_WITHOUT": "docker", "FULL_TEST_WITHOUT": "docker", "CSIS_SKIP_DOCKER": "1",
             "SKIP": "docker,reference", "CI": "true"}
    for k, v in hints.items():
        monkeypatch.setenv(k, v)
    code, log, _ = _legs(tmp_path, answers=[("docker info", R.Done(1))], env=dict(hints))
    assert code == 1 and _verdict(log)[0] == "FAILED" and _verdict(log)[2] == set(DOCKER)


# --------------------------------------------------------------------------- T006

SESSION_OUT = "session: aws-main (aws, profile noaa): EXPIRED at 2001-02-03T00:00:00+00:00\n"


@pytest.mark.parametrize("case", ["no configuration", "does not load", "session"])
def test_the_reference_failures_are_told_apart_and_fail_its_legs(tmp_path: Path, case: str):
    answers = {"does not load": [("just preflight", R.Done(1, "", "could not load cfg/_config.yml\n"))],
               "session": [("just preflight", R.Done(2, SESSION_OUT))]}.get(case, [])
    code, log, shell = _legs(tmp_path, answers=answers, configured=case != "no configuration")
    assert code == 1
    assert not set(_ran(log)) & set(REFERENCE)
    word, counts, names = _verdict(log)
    assert word == "FAILED" and names == set(REFERENCE) and counts == [len(LEGS) - len(REFERENCE), len(REFERENCE), 0]
    assert shell.count("just preflight") == (0 if case == "no configuration" else 1)
    told = [line for line in log[:_first_leg(log)] if all(n in line for n in REFERENCE)]
    assert len(told) == 1, log
    if case == "no configuration":
        assert str(tmp_path / "config") in told[0]
    if case == "session":
        assert "aws-main" in told[0]                                   # the session, named


def test_the_three_reference_failures_say_three_different_things(tmp_path: Path):
    lines = []
    for i, (answers, configured) in enumerate([([], False),
                                               ([("just preflight", R.Done(1, "", "no load\n"))], True),
                                               ([("just preflight", R.Done(2, SESSION_OUT))], True)]):
        _, log, _ = _legs(tmp_path / str(i), answers=answers, configured=configured)
        told = [line for line in log[:_first_leg(log)] if all(n in line for n in REFERENCE)]
        lines.append(told[0].replace(str(tmp_path / str(i)), "<root>"))
    assert len(set(lines)) == 3, lines


def test_a_preflight_exit_2_that_names_no_session_is_a_load_failure(tmp_path: Path):
    """Preflight exits 2 for a configuration that does not load (an absent age identity, no runtimes
    declared) as well as for a session: with no `session:` line it is told as the load failure (R5)."""
    told = []
    for i, rc in enumerate((1, 2)):
        _, log, _ = _legs(tmp_path / str(i), answers=[("just preflight", R.Done(rc, "", "no identity\n"))])
        told.append(next(line for line in log[:_first_leg(log)] if all(n in line for n in REFERENCE))
                    .replace(str(tmp_path / str(i)), "<root>"))
    assert told[1].replace("exit 2", "exit 1") == told[0]


def test_without_reference_asks_no_session_and_passes_with_exclusions(tmp_path: Path):
    code, log, shell = _legs(tmp_path, "without=reference", answers=[("just preflight", R.Done(2, SESSION_OUT))],
                             configured=False)
    assert code == 0 and shell.count("just preflight") == 0
    assert _ran(log) == [n for n in LEGS if n not in REFERENCE]
    assert _verdict(log) == ("EXCLUSIONS", [len(LEGS) - len(REFERENCE), len(REFERENCE)], set(REFERENCE))


def test_the_modification_tests_verdict_is_kept_for_the_gate(tmp_path: Path):
    """US1 reads whether test-mods ran in this run from the runner, not from a file's presence."""
    log: list[str] = []
    shell = Shell(log)
    root = tmp_path / "system"
    root.mkdir()
    family = _family(root, shell, _sibling_repo(tmp_path), said=log)
    ran = family.run_legs(R.LEGS, "full-test", set())
    assert ran.ran.get("test-mods") == 0 and ran.code == 0
    stopped = _family(root, Shell([], [("docker info", R.Done(1))]), _sibling_repo(tmp_path / "b"), said=[])
    assert "test-mods" not in stopped.run_legs(R.LEGS, "full-test", set()).ran


@pytest.mark.parametrize("skips, code", [(True, 1), (False, 0)])
def test_a_leg_run_under_the_repository_settings_fails_on_a_skip(tmp_path: Path, skips: bool, code: int):
    """A container leg runs its files by path under the root pyproject's settings; those settings, not the
    leg table, make a run that skipped anything fail (research R4)."""
    body = "import pytest\ndef test_runs(): pass\ndef test_maybe():\n    if %s: pytest.skip('no daemon')\n" % skips
    (tmp_path / "test_leg.py").write_text(body)
    run = subprocess.run([sys.executable, "-m", "pytest", "-c", str(Path(__file__).resolve().parents[1] / "pyproject.toml"),
                          "-p", "no:cacheprovider", "-q", str(tmp_path / "test_leg.py")],
                         cwd=tmp_path, capture_output=True, text=True, timeout=120)
    assert run.returncode == code, run.stdout + run.stderr
