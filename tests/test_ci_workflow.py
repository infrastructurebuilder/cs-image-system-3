# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

"""The CI workflow calls only `just` targets and splits into the
credential-free bar (with the parts proved alone and the quickstart page's
run, test-quickstart) and
the `live` job, which takes no cloud identity: the cloud starters with
their clouds stubbed, then the system's live proof over the FROZEN
FIXTURE, whose one runtime is docker. Nothing here uploads: a pushed `v*` tag is published by its
own workflow, publish.yml, which tests/test_publish_commands_parse.py holds.
Recording and performing
the reference configuration left this workflow for the configuration
repository's own, which the starter workflow's test pins
in tests/test_docs_examples.py.

The Justfile is the single entry point, so the workflow's own test is that
every command it runs is a Justfile target -- the targets are tested by their
own contract test -- plus the shape of each job: what it may touch, what it is
gated on, and that nothing here ever performs, commits or holds a
write-capable cloud credential.
"""
from __future__ import annotations

import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from harness import tool

REPO =Path(__file__).resolve().parents[1]
WORKFLOW = REPO / ".github" / "workflows" / "ci.yml"

# steps that are environment or transport plumbing rather than the system
_PLUMBING = ("Place the tools",)


def _workflow() -> dict:
    return yaml.safe_load(WORKFLOW.read_text())


def _plan(*args: str) -> str:
    """A recipe's printed plan (`just -n`, on stderr): what it would run, evaluated, run by nothing."""
    return subprocess.run(["just", "-n", *args], cwd=REPO, capture_output=True, text=True, check=True).stderr


def _run_steps(job: dict) -> list[tuple[str, str]]:
    return [(s.get("name", ""), s["run"]) for s in job["steps"] if "run" in s]


def test_every_command_is_a_just_target_and_nothing_performs_or_commits():
    wf = _workflow()
    assert set(wf["jobs"]) == {"verify", "core-alone", "terraform-alone", "docker-alone", "quickstart", "live"}, \
        "recording and performing live in the configuration repository (stage 64)"
    for job_name, job in wf["jobs"].items():
        for name, run in _run_steps(job):
            if name.startswith(_PLUMBING):
                continue
            assert re.match(r"^just [a-z][\w-]*", run.strip()), f"{job_name}/{name}: {run!r}"
    everything = yaml.safe_dump(wf)
    for forbidden in ("--no-dry-run", "--commit", "--migrate-state", "cloud-perform", "AWS_APPLY_ROLE_ARN",
                      "CSIS_CONFIG_PUSH_TOKEN", "cs-image-system-testconfig", "git push"):
        assert forbidden not in everything, forbidden
    assert not any((s.get("uses") or "").startswith("actions/checkout") and "repository" in (s.get("with") or {})
                   for job in wf["jobs"].values() for s in job["steps"]), "no second repository is checked out"


def test_verify_is_the_bar_and_needs_nothing():
    wf = _workflow()
    verify = wf["jobs"]["verify"]
    assert [run for _, run in _run_steps(verify)] == ["just init", "just verify", "just public-safe"]
    # the one secret it may name is the runner image's optional registry password, in
    # container.credentials -- absent on a fork's pull request, which then logs in with its own token
    steps_and_env = {k: v for k, v in verify.items() if k != "container"}
    assert "secrets." not in yaml.safe_dump(steps_and_env)
    assert verify["container"]["credentials"]["password"] == "${{ secrets.CSIS_RUNNER_IMAGE_PASSWORD || github.token }}"
    assert not any(s.get("continue-on-error") for s in verify["steps"])   # typecheck is blocking
    assert "if" not in verify                                             # every push and PR


def test_live_proves_the_fixture_read_only_with_no_cloud_identity():
    wf = _workflow()
    on = wf.get("on") or wf.get(True) or {}                               # YAML 1.1 reads `on:` as True
    assert isinstance(on, dict) and "schedule" in on and "workflow_dispatch" in on
    live = wf["jobs"]["live"]
    assert live["needs"] == "verify"
    assert "pull_request" in live["if"]
    assert live["permissions"] == {"contents": "read", "packages": "read"}   # packages: the runner image's pull
    # the fixture declares no cloud runtime since the AWS family left (spec 007, research R10): no gate, no
    # federated identity, no profile shim; and its identity is POSIX (spec 008): no Okta credential either
    job = yaml.safe_dump({k: v for k, v in live.items() if k != "container"})
    for gone in ("AWS_ROLE_ARN", "AWS_REGION", "aws-actions/", "noaa", "~/.aws", "id-token",
                 "OKTA_API_PRIVATE_KEY", "TF_VAR_NOS_KEY", "TF_VAR_NOS_SECRET"):
        assert gone not in job, gone
    assert "secrets." not in job                                          # the image's optional password alone
    assert not any(s.get("id") == "gate" for s in live["steps"])
    # the fixture's identity is committed beside it: no identity secret here
    assert "CSIS_CONFIG_IDENTITY" not in yaml.safe_dump(live)
    # the starters that need every provider, with the families released elsewhere from the index (specs 005, 007)
    commands = [run for name, run in _run_steps(live) if not name.startswith(_PLUMBING)]
    assert commands == ["just init", "just test-cloud-starters", "just fixture-live"]
    proof = next(s for s in live["steps"] if "run" in s and s["run"].strip() == "just fixture-live")
    assert "env" not in proof                                             # no credential at all
    # the tools validate checks for come with the runner image, placed where
    # the fixture's executables.yml pins them; nothing installs them on the runner any more
    image = str((live.get("container") or {}).get("image", ""))
    assert image.startswith("${{ vars.CSIS_RUNNER_IMAGE || 'ghcr.io/infrastructurebuilder/csis-ci:alma10-")   # a variable's default
    assert not any("setup-" in (s.get("uses") or "") for s in live["steps"]), "a setup action installs a tool on the runner"
    assert not any("Place the tools" in s.get("name", "") for s in live["steps"])


def test_the_fixture_live_recipe_is_read_only_over_a_copy():
    """`just fixture-live` is the live job's one command: a recipe the
    Justfile names, run with the fixture's own committed identity over the frozen
    fixture (and private copies of it); never the live configuration, never a real
    run. Its steps are the Justfile's own business: the plan is judged
    by what it exports and what it never does, not by its lines."""
    assert "fixture-live" in subprocess.run([tool("just"), "--summary"], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    plan = _plan("fixture-live")
    assert "tests/fixtures/config/.age-identity" in plan                                  # the fixture's identity, exported
    assert "--no-dry-run" not in plan and "--commit" not in plan and "cs-image-system-testconfig" not in plan


def test_nothing_here_uploads_or_names_an_index_token():
    """The tag's upload is publish.yml's, by trusted publishing: no job here
    publishes, and no index token or starter token is named here."""
    wf = _workflow()
    for job_name, job in wf["jobs"].items():
        assert not [run for _, run in _run_steps(job) if "publish" in run], job_name
    text = WORKFLOW.read_text()
    for gone in ("uv publish", "UV_PUBLISH_TOKEN", "TEST_PYPI_TOKEN", "PYPI_TOKEN", "STARTER_PUSH_TOKEN"):
        assert gone not in text, gone


def test_the_workload_probe_left_with_the_performing_workflow():
    """The probe presents a repository's OIDC token to the
    team's workload connection, and the repository that logs in as a workload
    is the configuration repository; the starter trees carry the probe."""
    assert not (REPO / ".github" / "workflows" / "opa-workload-probe.yml").exists()
    # the from-scratch path and the runner image's own workflow sit beside ci.yml
    assert sorted(p.name for p in (REPO / ".github" / "workflows").iterdir()) == ["ci-from-scratch.yml", "ci.yml", "publish.yml",
                                                                                "runner-image.yml"]


def test_the_quickstart_job_cannot_pass_without_running_the_page_twice_on_a_clean_path():
    """Specification 002, FR-011: the job runs on every change and fails when it could not run. So it carries
    no condition and tolerates no failure, on the job or on any step; it is triggered by every push and pull
    request, with no path filter; and its page step runs the page twice (a second run in the same directory
    works) with the PATH of a clean machine, the prerequisites and the base system alone."""
    wf = _workflow()
    triggers: dict = wf["on"] if "on" in wf else wf[True]    # YAML reads a bare `on` as true
    assert "push" in triggers and "pull_request" in triggers
    assert not triggers["push"] and not triggers["pull_request"], "a filter would let a change skip the page"
    job = wf["jobs"]["quickstart"]
    tolerant = [s.get("name", s.get("uses")) for s in job["steps"] if "if" in s or "continue-on-error" in s]
    assert "if" not in job and "continue-on-error" not in job and "needs" not in job and not tolerant, tolerant
    page = next(run for _, run in _run_steps(job) if run.startswith("just test-quickstart"))
    assert "--passes 2" in page and "--page-path /opt/quickstart/bin:/usr/bin:/bin" in page



THIS = "infrastructurebuilder/cs-image-system-3"


def _github_if(expression: str, github: dict[str, str], secrets: dict[str, str] | None = None) -> bool:
    """Run a job's `if:` (or a step's `${{ }}` value) as GitHub does, for the forms these workflows use:
    `github.<name>`, `secrets.<name>` (one not set reads as ''), quoted strings, `==`, `!=`, `&&`, `||`, `!`,
    parentheses, and `startsWith`/`contains` (string comparisons ignore case, as GitHub's do)."""
    expression = expression.strip().removeprefix("${{").removesuffix("}}")
    tokens = re.findall(r"'[^']*'|(?:github|secrets)\.\w+|startsWith|contains|==|!=|&&|\|\||!|[(),]", expression)
    assert "".join(tokens) == re.sub(r"\s+", "", expression), expression
    words = {"&&": " and ", "||": " or ", "!": " not ", "startsWith": "_starts", "contains": "_contains"}

    def word(t: str) -> str:
        if t.startswith(("github.", "secrets.")):
            context, name = t.split(".", 1)
            return repr((github[name] if context == "github" else (secrets or {}).get(name, "")).lower())
        return t.lower() if t.startswith("'") else words.get(t, t)
    return bool(eval("".join(map(word, tokens)), {"__builtins__": {}, "_starts": str.startswith,  # noqa: S307 -- the tokens above alone
                                                  "_contains": lambda a, b: b in a}))


def _run_step(tmp_path: Path, job: dict, step: dict, secrets: dict[str, str], path: str | None = None,
              **env: str) -> tuple[int, str]:
    """STEP of JOB run as the runner runs it (`bash --noprofile --norc -eo pipefail`), with the job's and the step's
    environment, each `${{ }}` value evaluated over SECRETS (a name not there is a secret not set); ENV overrides."""
    github = {"repository": THIS, "event_name": "push", "ref": "refs/tags/v0.1.9", "ref_name": "v0.1.9"}
    declared = {**job.get("env", {}), **step.get("env", {})}
    full = {k: (str(_github_if(v, github, secrets)).lower() if "${{" in str(v) else str(v)) for k, v in declared.items()}
    full.update(PATH=path or "/usr/bin:/bin", GITHUB_OUTPUT=str(tmp_path / "out"), GITHUB_STEP_SUMMARY=str(tmp_path / "sum"),
                **env)
    bash = shutil.which("bash") or "/bin/bash"
    proc = subprocess.run([bash, "--noprofile", "--norc", "-eo", "pipefail", "-c", step["run"]], env=full,
                          capture_output=True, text=True, check=False)
    return proc.returncode, proc.stdout + proc.stderr


def _jobs(workflow: str) -> dict:
    return yaml.safe_load((REPO / ".github" / "workflows" / workflow).read_text())["jobs"]


@pytest.mark.parametrize(("workflow", "job", "secret"), [("publish.yml", "starters", "STARTER_PUSH_TOKEN")])
def test_a_gate_fails_on_a_missing_or_empty_secret_naming_it(tmp_path, workflow, job, secret):
    """FR-005, contracts/ci-gate.md: where the job runs, a secret missing or empty fails its gate by name, and
    no step after it waits on the gate's word (a failed gate fails the job; nothing skips and reads green).
    The `live` jobs held such a gate on AWS_ROLE_ARN until the AWS family left (spec 007, research R10); they
    need no secret now and have none (test_live_runs_in_this_repository_alone_with_no_gate)."""
    body = _jobs(workflow)[job]
    gate = next(s for s in body["steps"] if s.get("id") == "gate")
    assert _run_step(tmp_path, body, gate, {secret: "arn-or-token"}) == (0, "")
    for absent in ({}, {secret: ""}):
        code, said = _run_step(tmp_path, body, gate, absent)
        assert code == 1 and secret in said, (absent, said)
    assert [s.get("name") for s in body["steps"] if "if" in s] == []
    assert not body.get("continue-on-error") and not gate.get("continue-on-error")


@pytest.mark.parametrize("workflow", ["ci.yml", "ci-from-scratch.yml"])
def test_live_runs_in_this_repository_alone_with_no_gate(workflow):
    """FR-005: a fork (or a pull request) never runs `live`, so it shows skipped, not green; in this repository it
    runs on every other trigger. Since the AWS family left (spec 007, research R10) the fixture declares no cloud
    runtime, so the job takes no cloud identity and has no gate: nothing in it names a secret (ci.yml's runner
    image password, in the container block, aside), no step is conditional or tolerated, and the starters run
    before the fixture's proof."""
    live = _jobs(workflow)["live"]

    def runs(event: str, repository: str = THIS) -> bool:
        return _github_if(live["if"], {"event_name": event, "repository": repository})
    assert all(runs(event) for event in ("push", "schedule", "workflow_dispatch"))
    assert not runs("pull_request") and not runs("push", "someone/fork")
    steps = live["steps"]
    assert "id-token" not in live["permissions"] and "env" not in live
    assert not any(s.get("id") == "gate" or (s.get("uses") or "").startswith("aws-actions/") for s in steps)
    assert "secrets." not in yaml.safe_dump(steps)
    assert [s.get("name") for s in steps if "if" in s or s.get("continue-on-error")] == []
    assert not live.get("continue-on-error")

    def at(found) -> int:
        return next(i for i, s in enumerate(steps) if found(s))
    assert at(lambda s: str(s.get("run", "")).strip() == "just test-cloud-starters") \
        < at(lambda s: str(s.get("run", "")).strip() == "just fixture-live")


def test_the_from_scratch_tool_placement_fails_naming_a_tool_it_cannot_find(tmp_path):
    """Research R1 item 14: each tool the fixture's executables.yml pins under /usr/local/bin is linked there from
    PATH; one PATH lacks fails the step, naming it, rather than linking nothing."""
    live = _jobs("ci-from-scratch.yml")["live"]
    step = next(s for s in live["steps"] if s.get("name", "").startswith("Place the tools"))
    pinned_dir = step["env"]["TOOLS_DIR"]
    executables = yaml.safe_load((REPO / "tests/fixtures/config/cfg/executables.yml").read_text())["executables"]
    pinned = sorted(Path(e["binary"]).name for e in executables if Path(e.get("binary", "")).parent == Path(pinned_dir))
    assert pinned

    def place(tools: list[str], where: Path) -> tuple[int, str, list[str]]:
        bin_dir, target = where / "bin", where / "pinned"
        bin_dir.mkdir(parents=True)
        target.mkdir()
        (bin_dir / "ln").symlink_to(shutil.which("ln") or "/bin/ln")
        for name, body in [("sudo", 'exec "$@"'), *((t, "exit 0") for t in tools)]:
            (bin_dir / name).write_text(f"#!/bin/sh\n{body}\n")
            (bin_dir / name).chmod(0o755)
        code, said = _run_step(where, live, step, {}, path=str(bin_dir), TOOLS_DIR=str(target))
        return code, said, sorted(p.name for p in target.iterdir())
    assert place(pinned, tmp_path / "all") == (0, "", pinned)
    for missing in pinned:
        code, said, _ = place([t for t in pinned if t != missing], tmp_path / missing)
        assert code == 1 and missing in said, (missing, said)


def test_publish_runs_on_a_pushed_or_dispatched_v_tag_of_this_repository_alone():
    """FR-010/011, research R11: a Publish run that never started is started by `gh workflow run publish.yml
    --ref v<version>`, so Publish takes a dispatch; each job runs only on a `v*` tag of this repository
    (the starters for a final version alone), whatever started it."""
    wf = yaml.safe_load((REPO / ".github" / "workflows" / "publish.yml").read_text())
    triggers: dict = wf["on"] if "on" in wf else wf[True]
    assert set(triggers) == {"push", "workflow_dispatch"} and triggers["push"] == {"tags": ["v*"]}
    this = THIS

    def runs(ref: str, event: str = "push", repository: str = this) -> set[str]:
        name = ref.rsplit("/", 1)[-1]
        github = {"ref": ref, "ref_name": name, "event_name": event, "repository": repository}
        return {job for job, body in wf["jobs"].items() if _github_if(body["if"], github)}
    every = set(wf["jobs"])
    for event in ("push", "workflow_dispatch"):
        assert runs("refs/tags/v0.1.9", event) == every
        assert runs("refs/tags/v0.1.9.dev2", event) == every - {"starters"}
    assert runs("refs/heads/develop", "workflow_dispatch") == set()          # a dispatch on a branch publishes nothing
    assert runs("refs/heads/v0.1.9", "workflow_dispatch") == set()           # nor on a branch named like a tag
    assert runs("refs/tags/v0.1.9", repository="someone/fork") == set()


def _release_script():
    """scripts/release.py as a module: the starters' wait is its `wait-installable`, the release-take's own wait."""
    import importlib.machinery
    import importlib.util
    import sys
    name = "release_script_for_ci_workflow"
    loader = importlib.machinery.SourceFileLoader(name, str(REPO / "scripts" / "release.py"))
    spec = importlib.util.spec_from_loader(name, loader)
    assert spec is not None
    m = importlib.util.module_from_spec(spec)
    sys.modules[name] = m                    # dataclasses resolve their annotations through the module
    loader.exec_module(m)
    return m


def _starters_wait(tmp_path: Path, answers: list[tuple[int, str]]) -> tuple[int, str, list[list[str]], list[float]]:
    """`release.py wait-installable 0.1.9` (the starters job's wait) with stand-ins: index-knows gives ANSWERS in
    turn (the last one again once they run out; exit 1 says on stdout, exit 2 on stderr), and each sleep moves a
    stand-in clock. Its exit, what it said, each ask's words and each sleep's seconds."""
    R = _release_script()
    asks: list[list[str]] = []
    sleeps: list[float] = []
    said: list[str] = []
    now = [0.0]

    def run(cmd: list[str], **_: object):
        asks.append([str(c) for c in cmd])
        code, text = answers[min(len(asks), len(answers)) - 1]
        return R.Done(code, f"{text}\n" if code != 2 else "", f"{text}\n" if code == 2 else "")

    def sleep(seconds: float) -> None:
        sleeps.append(seconds)
        now[0] += seconds
    family = R.Family(root=tmp_path, sibling=None, run=run, say=said.append, sleep=sleep, clock=lambda: now[0])
    try:
        code = family.wait_starters("0.1.9")
    except R.Refused as e:
        code = e.code
        said.append(e.message)
    return code, "\n".join(said), asks, sleeps


def test_the_starters_wait_until_the_release_installs_twice_in_a_row(tmp_path):
    """Specification 015, FR-001, Clarification Q1: a final release's templates are published only once
    `cs-image-system[all]==<version>` installs from TestPyPI twice in a row (one cache node can answer ahead of
    another), asked every 30 seconds, so the templates' own CI does not race the upload. A no between two yeses
    starts the count again. Nothing lets the publish run past a failed wait."""
    steps = _jobs("publish.yml")["starters"]["steps"]

    def at(found) -> int:
        return next(i for i, s in enumerate(steps) if found(s))
    wait = at(lambda s: str(s.get("run", "")).strip().startswith("just wait-installable"))
    publish = at(lambda s: str(s.get("run", "")).strip() == "just publish-starters")
    assert at(lambda s: (s.get("uses") or "").startswith("actions/checkout")) < wait
    assert at(lambda s: str(s.get("run", "")).strip() == "just init") < wait < publish
    for step in (steps[wait], steps[publish]):
        assert not step.get("continue-on-error") and "if" not in step, step

    no = (1, "index-knows: not installable: No solution found when resolving dependencies")
    code, said, asks, sleeps = _starters_wait(tmp_path, [no, (0, ""), no, (0, ""), (0, "")])
    assert code == 0, said
    assert len(asks) == 5 and sleeps == [30] * 4
    for ask in asks:
        assert ask[ask.index("--installable") + 1:] == ["cs-image-system[all]==0.1.9"], ask
        assert Path(ask[ask.index("--installable") - 1]).name == "index-knows", ask


def test_the_starters_step_waits_on_its_own_tags_version_through_release_py(tmp_path, monkeypatch):
    """The step runs the one wait (`just wait-installable`, release.py's, the release-take's own) for the version
    of the tag the job runs on; release.py's verdict is the step's exit."""
    job = _jobs("publish.yml")["starters"]
    step = next(s for s in job["steps"] if str(s.get("run", "")).strip().startswith("just wait-installable"))
    bin_dir = tmp_path / "bin"
    bin_dir.mkdir()
    for rc in (0, 1):
        (bin_dir / "just").write_text(f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{tmp_path}/just"\nexit {rc}\n')
        (bin_dir / "just").chmod(0o755)
        code, said = _run_step(tmp_path, job, step, {}, path=f"{bin_dir}:/usr/bin:/bin", GITHUB_REF_NAME="v0.1.9")
        assert code == rc, said
    assert (tmp_path / "just").read_text().splitlines() == ["wait-installable 0.1.9"] * 2
    assert re.search(r'scripts/release\.py"? wait-installable "?0\.1\.9"?', _plan("wait-installable", "0.1.9"))

    R = _release_script()
    waited: list[str] = []

    def refuse(self, version: str) -> int:
        waited.append(version)
        raise R.Refused("publish-starters: not yet", 1)
    monkeypatch.setattr(R.Family, "wait_starters", refuse)
    assert R.main(["wait-installable", "0.1.9", "--config-root", str(tmp_path / "none")]) == 1
    assert waited == ["0.1.9"]


KIT = "index-knows: not installable: Because there is no version of cs-image-system-kit==0.2.5 and you require it"
UNREACHABLE = "index-knows: cannot reach the index: error sending request for url (https://test.pypi.org/simple/)"


@pytest.mark.parametrize(("answers", "reason"), [([(1, KIT)], KIT),
                                                 ([(2, UNREACHABLE)], UNREACHABLE),
                                                 ([(1, KIT), (2, UNREACHABLE)], KIT)],
                         ids=["never-installs", "never-answers", "resolver-then-unreachable"])
def test_the_starters_wait_fails_after_an_hour_naming_the_reason(tmp_path, answers, reason):
    """FR-001, FR-003, the release-take's bound: an index that never installs the release (or cannot be asked)
    fails the wait after an hour, naming the installer's last reason -- kept over a later ask that could not be
    put, so the package that does not resolve is still named -- and the job stops before the templates."""
    code, said, asks, sleeps = _starters_wait(tmp_path, answers)
    assert code != 0
    assert reason in said.splitlines()[-1]
    if reason == KIT:
        assert "cs-image-system-kit==0.2.5" in said.splitlines()[-1]
    assert set(sleeps) == {30} and len(asks) == len(sleeps) + 1
    assert sum(sleeps) == 3600
