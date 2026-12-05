# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The Justfile's contract.  Five reserved targets in lifecycle
order (`init`, `build`, `test`, `full-test`, `release`), listed first;
`build` wraps `uv build`; `full-test` checks its words, runs the bar,
then the legs (scripts/release.py's leg runner, whose verdicts
tests/test_full_test_legs.py holds); `release` probes, gates on the lighter
check or, with `--full`, on `full-test`, bumps, commits and tags, and
uploads nothing (its tag's push publishes); and the `preflight` command that gates
full-test's cloud-reading legs reads the credential caches without loading
the configuration.

Nothing here reads the Justfile's text. A recipe is named by
`just --summary` and judged by its printed plan (`just -n`, the evaluated
commands it would run), so a reworded comment never fails a test and a
changed command always does. A recipe that passes its words on as the
shell's own (`"$@"`) prints no words in its plan, so it is judged by what a
stand-in for the command it runs receives: `test-one` hands pytest each
word whole, a `-k` expression with spaces included, and so does every
variadic recipe of this Justfile and of the starters' (each one's
attributes and body as just parsed them, `just --dump`, say how)."""
from __future__ import annotations

import json
import os
import re
import subprocess
from pathlib import Path

import pytest
from harness import FIXTURE_CONFIG, tool

REPO = Path(__file__).resolve().parents[1]
STARTER = REPO / "docs" / "examples" / "_skeleton" / "Justfile"      # the starter Justfile the release ships
CONTRACT = ["init", "build", "test", "full-test", "release"]
RELEASE_SCRIPT = REPO / "scripts" / "release.py"       # the release family; the recipes wrap it

JUST = tool("just")                                       # the recipes are judged through `just` itself


def _just(*args: str, justfile: Path | None = None, check: bool = True) -> subprocess.CompletedProcess[str]:
    cmd = ["just"] if justfile is None else ["just", "-f", str(justfile), "-d", str(justfile.parent)]
    return subprocess.run([*cmd, *args], cwd=REPO, capture_output=True, text=True, check=check)


def _summary(justfile: Path | None = None) -> list[str]:
    """The recipe names, in file order (`[private]` ones excluded)."""
    return _just("--summary", "--unsorted", justfile=justfile).stdout.split()


def _plan(*args: str, justfile: Path | None = None) -> str:
    """The recipe's printed plan: what `just <recipe> <args>` would run, evaluated, run by nothing (just prints it on stderr)."""
    return _just("-n", *args, justfile=justfile).stderr


def _closure(name: str, justfile: Path | None = None, *args: str) -> str:
    """The plan of the recipe and of every recipe its plan invokes as `just <name>`
    (release chooses its gate in the body)."""
    names = set(_summary(justfile)) | {"config-guard"}
    seen: dict[str, str] = {}
    todo = [(name, args)]
    while todo:
        n, a = todo.pop()
        if n in seen or n not in names:
            continue
        seen[n] = _plan(n, *a, justfile=justfile)
        todo += [(d, ()) for d in re.findall(r"\bjust ([A-Za-z_][\w-]*)", seen[n])]
    return "\n".join(seen.values())


def test_the_five_contract_targets_come_first_in_lifecycle_order():
    assert _summary()[:5] == CONTRACT, _summary()[:8]
    out = _just("--list", "--unsorted").stdout                                   # what an operator sees from bare `just`
    shown = [ln.split()[0] for ln in out.splitlines() if ln.startswith("    ") and ln.split()]
    assert shown[:5] == CONTRACT, shown[:8]
    assert "default" not in shown                        # [private]


def test_build_wraps_uv_build_and_the_gates_hold():
    assert _plan("build").split() == ["uv", "build", "--all-packages"]
    bar = _plan("test")
    assert "pytest" in bar and "ruff" in bar and "pyright" in bar
    assert _plan("verify") == bar                                                # the alias
    # a configuration repository's own full-test copies its tree without its private files and provider cache
    starter = _closure("full-test", STARTER)
    for needle in ("--exclude=./_private", "--exclude=./.tofu-plugin-cache"):
        assert needle in starter, needle
    # the gate follows `--full` -- the lighter check by default, full-test (with the mod-test
    # evidence and a clean live checkout) with it -- so it is chosen in the body, never a static dependency
    release = _plan("release", "patch", "yes")
    assert not release.startswith(bar) and "scripts/release.py" in release        # the script chooses: a wrapper, no dependency
    # the full gate is the leg runner in-process now; tests/test_release_script.py runs it under the stubbed shell
    script = RELEASE_SCRIPT.read_text()
    for needle in ('["just", "test"]', "mod-tests.yaml", '"status", "--porcelain"', "bump-my-version",
                   '["uv", "lock"]', '"tag", "-a"'):
        assert needle in script, needle
    assert "uv version" not in script and "UV_PUBLISH_URL" not in script   # the tag is no longer the release


def test_full_test_checks_its_words_then_runs_the_bar_then_the_legs(tmp_path: Path):
    """An unknown word (`list` and `check` too) is refused before the bar runs; a known one reaches the bar
    and then the legs; `full-test-legs list` prints the leg runner's table and runs nothing. A stand-in `just`
    on the PATH records what the recipe runs (the legs that would reach anything else are excluded)."""
    record = tmp_path / "ran"
    stub = tmp_path / "just"
    stub.write_text(f'#!/bin/sh\necho "$*" >> {record}\n')
    stub.chmod(0o755)
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"}
    for word in ("without=nope", "list", "check"):
        refused = subprocess.run([JUST, "full-test", word], cwd=REPO, capture_output=True, text=True, env=env)
        assert refused.returncode == 2 and not record.exists(), refused.stdout + refused.stderr
    words = ["without=docker", "without=reference", "without=dev-pin-resolves"]
    done = subprocess.run([JUST, "full-test", *words], cwd=REPO, capture_output=True, text=True, env=env)
    assert done.returncode == 0 and record.read_text().splitlines() == ["test", "test-cloud-starters"]
    listed = _just("full-test-legs", "list")
    assert len(listed.stdout.splitlines()) == 12
    assert _just("full-test-legs", "without=nope", check=False).returncode == 2


def test_fixture_live_without_docker_fails_unless_without_docker(tmp_path: Path):
    """`fixture-live` runs the modification tests when docker answers; without docker it fails unless
    `without=docker` (the leg runner's word) excludes them, and any other word is refused before anything
    runs, exit 2. Stand-ins: `docker` answers `info` as told, `uv` records the system's commands."""
    ran = tmp_path / "ran"
    (tmp_path / "uv").write_text(f'#!/bin/sh\necho "$*" >> "{ran}"\n')
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "TMPDIR": str(tmp_path)}

    def fixture_live(docker: int, *words: str) -> tuple[int, str]:
        (tmp_path / "docker").write_text(f"#!/bin/sh\nexit {docker}\n")
        for stub in ("uv", "docker"):
            (tmp_path / stub).chmod(0o755)
        ran.unlink(missing_ok=True)
        done = subprocess.run([JUST, "fixture-live", *words], cwd=REPO, capture_output=True, text=True, env=env)
        return done.returncode, ran.read_text() if ran.exists() else ""
    assert fixture_live(1, "without=nope") == (2, "")
    assert fixture_live(1, "without=docker", "x") == (2, "")
    code, commands = fixture_live(1)
    assert code == 1 and "validate --online" in commands and "test-mods" not in commands, commands
    code, commands = fixture_live(1, "without=docker")
    assert code == 0 and "validate --online" in commands and "test-mods" not in commands, commands
    code, commands = fixture_live(0)
    assert code == 0 and "test-mods --strict" in commands, commands


def test_the_release_uploads_nothing_and_its_tag_push_publishes():
    """Specification 013: the order -- every probe before the bump, the commit and the tag, the index
    asked again after the bar -- is scripts/release.py's and tests/test_release_script.py holds it
    against a stubbed shell; here, the recipes are wrappers over the script, the release holds no
    upload and no token (the tag's push publishes, by trusted publishing), and `publish` is not a
    recipe any longer (`release-finish` finishes the pushes after the tag, specification 003)."""
    body = _plan("release", "patch", "--full", "yes")
    assert "scripts/release.py" in body and 'release "patch" --full yes' in body and len(body.strip().splitlines()) == 1
    assert "--release-branch" in body and "--config-root" in body
    assert "publish" not in _summary()
    script = RELEASE_SCRIPT.read_text()
    assert "index-knows" in script and "--refuse-held" in script and "NOT_NOW = 75" in script
    for gone in ('"publish-dist"', "uv publish", "UV_PUBLISH_TOKEN", "TEST_PYPI_TOKEN", "PYPI_TOKEN", "--all-held"):
        assert gone not in script, gone
    assert "--check-url" not in script
    assert "index-ready" in _summary() and "--wait 7200" in _plan("index-ready", "test", "wait")
    probe = REPO / "scripts" / "index-knows"
    assert os.access(probe, os.X_OK) and "PEP 700" in probe.read_text()


def test_publish_starters_refuses_what_is_not_a_final_release_and_sends_its_token_as_a_header():
    """A development version, a dirty tree, HEAD off the tag or no token (the real form)
    refuse, and the token only ever travels as a header. What a run does with the
    repositories (done, refused on another tree, published, every one read before the
    first push) is tests/test_starter_publish.py's, which runs the recipe."""
    body = _plan("publish-starters", "yes")
    for needle in ('*.dev*)', 'git status --porcelain', 'git tag --points-at HEAD', 'STARTER_PUSH_TOKEN'):
        assert needle in body, needle
    assert "pypi-" not in body and "$STARTER_PUSH_TOKEN\" | base64" in body, "the token only ever as a header"


def test_the_live_configuration_never_reaches_the_fast_suite_and_is_guarded_elsewhere():
    """`just test` needs no live configuration (the tests own the
    frozen fixture), and every recipe that drives one is guarded -- by
    config-guard in its dependency chain, or an inline check of
    cfg/_config.yml, or the script's own (release, and full-test-legs, whose
    missing `reference` fails its legs: tests/test_full_test_legs.py)."""
    live = "cs-image-system-testconfig"                       # config_root's default, evaluated into every plan that reads it
    for n in ("test", "init", "build"):
        assert live not in _closure(n), n
    drivers = {"cli", "test-mods", "preflight", "full-test-legs", "release"}
    for n in drivers:
        plan = _closure(n, None, *(("x",) if n == "cli" else ("patch", "test", "yes") if n == "release" else ()))
        assert live in plan, n
        if n in ("release", "full-test-legs"):                        # the guard is the script's (read_sibling)
            assert "cfg/_config.yml" in RELEASE_SCRIPT.read_text() and "nothing was changed" in RELEASE_SCRIPT.read_text()
            continue
        assert "exit 2" in plan and ("cfg/_config.yml" in plan or "just config-guard" in plan), n   # guarded
    # the cycle recipes live in a configuration repository's Justfile (the release ships it)
    assert not {"cloud-cycle", "cloud-perform", "cloud-launch", "ci-login-proof", "sft-install", "v2-dry-run",
                "config-drift", "runtime-unchanged"} & set(_summary()), _summary()
    guard = _plan("config-guard")
    assert "exit 2" in guard and "tests/fixtures/config" in guard
    # config-drift: the CLI's command, reached here as `just cli config-drift`; the normaliser is its module
    body = _plan("config-drift", justfile=STARTER)
    assert body.strip().endswith("config-drift")
    normaliser = (REPO / "packages" / "engine" / "src" / "cs_image_system" / "engine" / "commands" / "emission.py").read_text()
    for needle in ("<RUN>", "<STAMP>", "RUN_LOCAL_FILENAMES", ".terraform.lock.hcl", "archive"):
        assert needle in normaliser, needle
    assert "<ROOT>" not in body + normaliser and "s#--root-dir" not in body + normaliser   # an absolute path in the emission IS drift
    assert not re.search(r"cs-image-system .*--commit", body)   # it never records anything
    decommission = _plan("cloud-decommission", "rt1", "i1", justfile=STARTER)
    assert "--undeclare instance:i1" in decommission and "--overlay" not in decommission


# ------------------------------------------------------------- preflight

def _preflight(monkeypatch, daemon: bool = False, **env: str):
    """`preflight` over the frozen fixture: it LOADS the configuration (the
    load reaches no cloud and needs no session -- the harness's identity
    and dummies open the tree) and reads the sessions from it.
    ``daemon`` makes the fixture's synthetic docker daemon (docker-fixture,
    a context that exists nowhere) answer its probe."""
    from harness import stub_environment
    from typer.testing import CliRunner

    from cs_image_system.docker_runtime import docker_runtime_builders
    from cs_image_system.system.cli import app
    stub_environment(monkeypatch)
    if daemon:
        monkeypatch.setattr(docker_runtime_builders, "probe_daemon", lambda binary, env, timeout=20: (True, "answers: engine stub"))
    for var in ("AWS_PROFILE", "AWS_ACCESS_KEY_ID"):
        monkeypatch.delenv(var, raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return CliRunner().invoke(app, ["--root-dir", str(FIXTURE_CONFIG), "preflight"])


#: what keeps the AWS family's sessions present while it is installed, so a docker case's verdict is docker's
#: alone (spec 007); inert once the family is gone
AWS_KEY = "AKIA-test"                         # given as AWS_ACCESS_KEY_ID


def test_preflight_reports_absent_sessions_and_exits_2(monkeypatch):
    # the synthetic daemons' sessions are the absent ones (spec 007: on docker, where the AWS lines showed it)
    result = _preflight(monkeypatch, AWS_ACCESS_KEY_ID=AWS_KEY)
    assert result.exit_code == 2, result.output
    assert "docker-fixture" in result.output
    # the synthetic daemon's line: the context exists nowhere, the CLI may be absent (a bare runner), or
    # a probe may time out; any of the three is "absent"
    assert any(w in result.output for w in ("does not answer", "is not an executable", "no answer within")), result.output
    assert "EXPIRED" in result.output and "renew" in result.output
    assert not (FIXTURE_CONFIG / "meta-state").exists()                     # the load wrote nothing into the frozen fixture


# AWS-only (specification 007): the AWS runtime's absent session and its own reason; T040 carries it.
def test_preflight_reports_the_absent_aws_session_with_its_reason(monkeypatch):
    # conftest: an empty AWS dir, no ADC -- every session absent
    result = _preflight(monkeypatch)
    assert result.exit_code == 2, result.output
    assert "aws-east2-runtime" in result.output and "docker-fixture" in result.output
    assert "not in" in result.output or "no SSO token" in result.output      # the aws line's reason
    assert "EXPIRED" in result.output and "renew" in result.output


def test_preflight_names_a_present_docker_daemon_by_its_answer(monkeypatch):
    """A docker runtime whose daemon answers is present in `preflight`'s
    output, its line carrying the daemon's own answer (the core's session
    report, read through the docker family's probe)."""
    result = _preflight(monkeypatch, daemon=True)
    assert "docker-fixture" in result.output and "engine stub" in result.output, result.output


# AWS-only (specification 007): AWS's static keys, its own words ("env keys"); T040 carries it. The core rule
# (a present session nobody can judge never makes the closing line green) is proven on the cloud double in
# packages/system/tests/test_cloud_double_preflight_and_os_types.py.
def test_preflight_passes_with_static_keys_and_an_adc(monkeypatch, tmp_path):
    adc = tmp_path / "adc.json"                  # present while the fixture declares a Google Cloud session; inert after
    adc.write_text(json.dumps({"type": "authorized_user"}))
    result = _preflight(monkeypatch, daemon=True, AWS_ACCESS_KEY_ID="AKIA-test", GOOGLE_APPLICATION_CREDENTIALS=str(adc))
    assert result.exit_code == 0, result.output
    assert "env keys" in result.output and "engine stub" in result.output
    # keys are present and NOT JUDGED, never "every session present"
    assert "every session present" not in result.output and "NOT JUDGED" in result.output


def test_preflight_fails_on_a_credential_that_is_set_but_empty(monkeypatch, tmp_path):
    """A secret set from a checkout missing its source file passed three
    green CI jobs that ran nothing -- the variable existed and its value was "".
    Set-but-empty is a failure, reported by NAME, never by value."""
    from cs_image_system.engine.commands.preflight import empty_environment_credentials
    from cs_image_system.engine.loader import installed_registry
    # OKTA_ is a prefix only the Okta identity plugin declares, and it is not installed here (spec 008); DOCKER_
    # is the docker runtime's (spec 007: in place of the AWS family's AWS_)
    assert empty_environment_credentials(installed_registry(),
                                         {"TF_VAR_X": "", "OKTA_API_TOKEN": "", "DOCKER_HOST": "h", "HOME": "",
                                          "DOCKER_CERT_PATH": ""}) == \
        ["DOCKER_CERT_PATH", "TF_VAR_X"]
    adc = tmp_path / "adc.json"                  # present while the fixture declares a Google Cloud session; inert after
    adc.write_text(json.dumps({"type": "authorized_user"}))
    secret = "/never-shown/docker-certs"         # a docker variable's value, never echoed
    result = _preflight(monkeypatch, daemon=True, GOOGLE_APPLICATION_CREDENTIALS=str(adc), DOCKER_CERT_PATH=secret,
                        TF_VAR_NOS_KEY="", AWS_ACCESS_KEY_ID=AWS_KEY)
    assert result.exit_code == 2, result.output
    assert "TF_VAR_NOS_KEY" in result.output and "EMPTY" in result.output and secret not in result.output
    assert AWS_KEY not in result.output


# AWS-only (specification 007): the AWS runtime declares the AWS_ prefix, so its empty secret is flagged; T040
# carries it.
def test_preflight_flags_an_empty_aws_secret_by_the_aws_prefix():
    from cs_image_system.engine.commands.preflight import empty_environment_credentials
    from cs_image_system.engine.loader import installed_registry
    assert empty_environment_credentials(installed_registry(),
                                         {"TF_VAR_X": "", "OKTA_API_TOKEN": "", "AWS_PROFILE": "p", "HOME": "",
                                          "AWS_SECRET_ACCESS_KEY": ""}) == \
        ["AWS_SECRET_ACCESS_KEY", "TF_VAR_X"]


def test_the_looser_ci_recipe_is_gone_and_the_tofu_executing_recipes_take_the_lock():
    assert "ci" not in _summary(), "`just ci` (pyright non-blocking) must not return: `just test` is the bar"
    starter = _summary(STARTER)
    for name, args in (("cloud-bake", ("rt",)), ("cloud-cycle", ("rt",)), ("cloud-launch", ("rt",)),
                       ("cloud-decommission", ("rt", "i")), ("run", ("base-image",)), ("release", ("rt",))):
        assert name in starter and "--locked" in _plan(name, *args, justfile=STARTER), name   # may execute the roots (the CLI's lock)
    for name in ("config-drift", "cloud-preflight", "dry", "record", "validate"):
        assert "--locked" not in _plan(name, justfile=STARTER), f"{name} never starts tofu and must not contend"
    for name in ("test", "pytest", "golden-regen", "full-test-legs", "fixture-live"):
        assert "--locked" not in _plan(name), f"{name} never starts tofu and must not contend"
    assert not (REPO / "scripts" / "with-tofu-lock").exists()


def test_the_performing_recipe_and_the_runtime_guard_hold_their_shape():
    """`cloud-perform` is the one recipe that executes a runtime's
    bakes, releases and retention from CI; it is scoped to the runtime, real,
    committed and locked. `runtime-unchanged` compares a runtime's emission
    across records with the same normaliser config-drift uses."""
    body = _plan("cloud-perform", "rt1", justfile=STARTER)
    for needle in ("--locked", "--no-dry-run", "run base-image instance-image release retention",
                   "--only-runtime rt1", "--commit"):
        assert needle in body, needle
    assert "--apply-runtime" not in body and "--all" not in body       # bakes, releases, retention: roots plan and gate only
    assert "state query --strict" in body.splitlines()[0]              # cloud-preflight runs first (its dependency)
    for name in _summary():
        if name not in ("cli", "test-one"):                              # these take arbitrary words
            assert "--migrate-state" not in _plan(name, *(["x"] * _arity(name))), f"{name}: a state migration is the operator's act through `just cli`, never a recipe's (stage 46)"
    for name in _summary(STARTER):
        assert "--migrate-state" not in _plan(name, *(["x"] * _arity(name, STARTER)), justfile=STARTER), name
    guard = _plan("runtime-unchanged", "rt1", "abc", justfile=STARTER)
    assert "runtime-unchanged rt1 --ref abc" in guard                   # the CLI's command
    assert "config-drift" in _plan("config-drift", justfile=STARTER)
    record = _plan("record", justfile=STARTER)
    assert record.strip().endswith("run --all --commit") and "--locked" not in record
    assert not (REPO / "scripts" / "normalise-emission").exists()
    text = (REPO / "packages" / "engine" / "src" / "cs_image_system" / "engine" / "commands" / "emission.py").read_text()
    assert "RUN_LOCAL_FILENAMES" in text and "[0-9]{8}[-_][0-9]{6}" in text


def _arity(name: str, justfile: Path | None = None) -> int:
    """How many positional words the recipe requires (from `just --show`'s header)."""
    header = _just("--show", name, justfile=justfile).stdout.splitlines()
    line = next(ln for ln in header if re.match(rf"^{re.escape(name)}\b", ln))
    params = line.split(":", 1)[0].split()[1:]
    return sum(1 for p in params if "=" not in p and not p.startswith("*"))   # `+X` needs one word, `*X` none


def test_test_one_hands_pytest_each_word_whole(tmp_path: Path):
    stub = tmp_path / "uv"                              # a stand-in for uv: one line per argument it received
    stub.write_text('#!/bin/sh\nfor a in "$@"; do printf \'<%s>\\n\' "$a"; done\n')
    stub.chmod(0o755)
    words = ["tests/test_x.py::test_y", "-k", "gh_ready or token", "-q", "-p", "no:cacheprovider"]
    done = subprocess.run(["just", "test-one", *words], cwd=REPO, capture_output=True, text=True, check=True,
                          env={**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}"})
    assert done.stdout.splitlines() == [f"<{w}>" for w in ["run", "pytest", *words]], done.stdout


# ------------------------------------------------------------- variadic recipes pass their words whole

# A variadic recipe whose words are a fixed list, none of which can hold a space, may expand them
# into its line; every other one takes `[positional-arguments]` and passes the shell's own words.
FIXED_WORDS = {
    ("root", "release"): "its words are `--full` and `yes`; scripts/release.py refuses any other",
    ("root", "release-take"): "its words are `--full`, `main` and `yes`; scripts/release.py refuses any other",
}
SPACED = ["--strict", "a b", "it's", "*"]                # a word with a space, a quote and a glob, each to arrive whole


def _dump(justfile: Path | None = None) -> dict:
    """The Justfile as just parsed it: each recipe's attributes, parameters and body fragments."""
    return json.loads(_just("--dump", "--dump-format", "json", justfile=justfile).stdout)


def _interpolates(fragment: object, name: str) -> bool:
    """Does the fragment expand the variable `name` into the line? (An `if`'s condition only tests it.)"""
    if not isinstance(fragment, list):
        return False
    if fragment[:1] == ["variable"]:
        return fragment[1] == name
    if fragment[:1] == ["if"]:
        return any(_interpolates(f, name) for f in fragment[2:])
    return any(_interpolates(f, name) for f in fragment)


def _strings(fragment: object) -> list[str]:
    """Every literal in the body, an `if`'s branches included (`dry` passes `"$@"` from one)."""
    if isinstance(fragment, str):
        return [fragment]
    return [s for f in fragment for s in _strings(f)] if isinstance(fragment, list) else []


@pytest.mark.parametrize("which", ["root", "starter"])
def test_every_variadic_recipe_passes_its_words_whole(which: str):
    """A variadic parameter expanded into a recipe's line is split by the shell again, so
    `-k "a or b"` arrives as three words; `[positional-arguments]` and `"$@"` keep each one."""
    recipes = _dump(None if which == "root" else STARTER)["recipes"]
    variadic = {n: r for n, r in recipes.items() if any(p["kind"] != "singular" for p in r["parameters"])}
    assert {n for w, n in FIXED_WORDS if w == which} <= set(variadic), "an allowed recipe that is gone leaves the list"
    checked = 0
    for name, recipe in variadic.items():
        if (which, name) in FIXED_WORDS:
            continue
        words = next(p["name"] for p in recipe["parameters"] if p["kind"] != "singular")
        fixed = sum(1 for p in recipe["parameters"] if p["kind"] == "singular")
        text = " ".join(_strings(recipe["body"]))
        assert "positional-arguments" in recipe["attributes"], name
        assert not _interpolates(recipe["body"], words), f"{name}: {words} expanded into the line"
        assert '"$@"' in text or f'"${{@:{fixed + 1}}}"' in text, name
        assert fixed == 0 or "shift" in text or '"${@:' in text, f"{name}: $@ holds the fixed parameters too"
        checked += 1
    assert checked >= 8, checked


def _stand_in(tmp_path: Path, name: str) -> Path:
    """A stand-in command: one `<word>` line per argument; asked `run python` (podman-machine-host), it names a host."""
    stub = tmp_path / name
    stub.write_text('#!/bin/sh\n[ "$1 $2" = "run python" ] && { echo unix:///stub.sock; exit 0; }\n'
                    'for a in "$@"; do printf \'<%s>\\n\' "$a"; done\n')
    stub.chmod(0o755)
    return stub


def _received(done: subprocess.CompletedProcess[str]) -> list[str]:
    return [ln[1:-1] for ln in done.stdout.splitlines() if ln.startswith("<") and ln.endswith(">")]


@pytest.mark.parametrize("recipe", ["cli", "test-mods", "public-safe", "test-posix-accounts", "test-bake-steps",
                                    "test-docker-bake", "test-docker-cycle", "test-podman-cycle",
                                    "test-podman-desktop-cycle"])
def test_the_root_recipes_hand_each_word_whole(tmp_path: Path, recipe: str):
    _stand_in(tmp_path, "uv")
    (tmp_path / "live" / "cfg").mkdir(parents=True)
    (tmp_path / "live" / "cfg" / "_config.yml").write_text("{}\n")           # config-guard's one question
    env = {**os.environ, "PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "CSIS_CONFIG_ROOT": str(tmp_path / "live"),
           "DOCKER_HOST": "unix:///stub.sock", "CSIS_PODMAN_HOST": "unix:///stub.sock"}
    done = subprocess.run(["just", recipe, *SPACED], cwd=REPO, capture_output=True, text=True, env=env)
    assert done.returncode == 0, done.stdout + done.stderr
    got = _received(done)
    assert got[-len(SPACED):] == SPACED, got
    if recipe == "cli":
        # the reference may declare a family released from its own repository: the wrapper layers it in
        assert got == ["run", "--no-sync", "python", "scripts/with-released-families", "cs-image-system", "--root-dir",
                       str(tmp_path / "live"), *SPACED], got


@pytest.mark.parametrize("recipe", ["cli", "state-query", "ci-login-proof", "test-mods", "public-safe", "bootstrap",
                                    "dry", "run"])
def test_the_starter_recipes_hand_each_word_whole(tmp_path: Path, recipe: str):
    stub = _stand_in(tmp_path, "cs-image-system")
    env = {k: v for k, v in os.environ.items() if k != "ACTIONS_ID_TOKEN_REQUEST_URL"}       # ci-login-proof as the client
    done = subprocess.run(["just", "-f", str(STARTER), recipe, *SPACED], cwd=STARTER.parent, capture_output=True,
                          text=True, env={**env, "CSIS": str(stub)})
    assert done.returncode == 0, done.stdout + done.stderr
    got = _received(done)
    expected = {"cli": [], "state-query": ["state", "query"], "ci-login-proof": ["verify", "login"],
                "test-mods": ["test-mods"], "bootstrap": ["bootstrap"], "dry": ["run"],
                "public-safe": ["public-safe", "--tree", str(STARTER.parent)]}
    if recipe == "run":
        assert got == ["--root-dir", str(STARTER.parent), "--locked", "--no-dry-run", "run", *SPACED, "--commit"], got
    else:
        assert got == ["--root-dir", str(STARTER.parent), *expected[recipe], *SPACED], got


def test_preflight_readiness_marks_presence():
    from cs_image_system.engine.commands.preflight import SessionInfo, _merge
    a = SessionInfo("r1", "aws", "profile p", None, "no SSO token cached", present=False)
    b = SessionInfo("r2", "aws", "profile p", None, "no SSO token cached", present=False)
    merged = _merge([a, b])
    assert len(merged) == 1 and merged[0].runtime == "r1, r2" and merged[0].present is False
    assert os.environ.get("CSIS_AWS_DIR")                     # the suite never reads the real caches
