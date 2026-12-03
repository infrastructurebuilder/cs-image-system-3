# Research: Release gates that cannot report a pass they did not earn

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Redone 2026-12-01 against `develop` at `d6d99765` (release 0.1.14.dev1,
the release form of specification 013, constitution 1.3.0). The research
of 2026-11-21 described a release that uploaded itself and had
`release-finish`; it is in the history (`0e73dedc`), not repeated here.
Every finding below was read in the code or shown by a read-only command,
with file and line.

Each item is **read** (a fact of today's tree), **chosen** (this plan's
choice, the alternatives weighed) or **decided** (the operator's, dated).

## R1. Every way a check that did not run reads as a pass, today

**Read** (fifteen places; ten of 2026-11-21's eleven remain, some changed
shape, and five are new):

| # | Where | Condition | What it says | Exit |
| --- | --- | --- | --- | --- |
| 1 | `full-test-legs`, Justfile 196, 213-215 | `docker info` fails | `SKIPPED test-mods, test-posix-accounts, ... -- docker is not available` (legs 5-12) | 0 |
| 2 | Justfile 216-217 | no `cfg/_config.yml` at `config_root` | `SKIPPED the live-configuration legs` (legs 13-14) | 0 |
| 3 | Justfile 218, 230-231 | `just preflight` exits non-zero, **including a configuration that fails to load (exit 1)** | `SKIPPED the credential-gated legs ... -- a runtime session is absent or expired` | 0 |
| 4 | `test-podman-cycle` 507-515, `test-podman-desktop-cycle` 527-538 | no `CSIS_PODMAN_HOST`; `podman-machine-host` exits non-zero | `SKIPPED -- ...` | 0, even when docker answers |
| 5 | `just test`'s main pytest | 23 tests skipped on every run: 14 in `test_posix_containers.py`, 6 in `test_bake_steps_containers.py`, one each in `test_docker_bake_live.py`, `test_docker_cycle_live.py`, `test_docker_starter_live.py`, each gated by a variable only its leg sets | `s` in the run | 0 |
| 6 | the same five files inside their legs | 14 guard conditions (docker, packer, ansible-playbook, tofu, names held on the daemon); an all-skipped pytest exits 0 | the leg passes | 0 |
| 7 | 22 tool guards in the default run (`just` 16, `tofu` 5, `uv` 1), and one data guard (`tests/test_qualified_builder_words.py:138`) | the tool is absent | `s` | 0 |
| 8 | `fixture-live`, Justfile 736-741 | no docker | `SKIPPED test-mods`, then `fixture-live: passed` | 0 |
| 9 | ci.yml `live` 214-239; ci-from-scratch.yml `live` 73-98 | no `AWS_ROLE_ARN`; with one secret, an **empty** one reads the same (the `FAILED ... missing or EMPTY` branch can no longer be reached) | `live: SKIPPED` and a job summary; the job is green; `test-cloud-starters`, which needs no secret, is gated with it | green |
| 10 | publish.yml `starters` 188-201 | a final tag without `STARTER_PUSH_TOKEN` | `publish-starters: SKIPPED` | green |
| 11 | release.py 795-803 | `session-minutes-left` fails or prints nothing | `SESSIONS_OK` ("every runtime session ... is present") | refuses nothing |
| 12 | release.py 835-842, the `--full` gate's evidence | `meta-state/mod-tests.yaml` exists (it is committed in the reference) | test-mods skipped for want of docker still passes the gate; `commit_evidence` commits nothing | 0 |
| 13 | Justfile 443, 779-787 against 216-217 | no reference | leg 5 (`test-mods`) FAILS through `config-guard`, legs 13-14 SKIP: one prerequisite, two verdicts | mixed |
| 14 | ci-from-scratch.yml 142-148 | a tool the step cannot find | `[ -n "$src" ] && ln` quietly links nothing | green |
| 15 | `tests/test_qualified_builder_words.py:138` | the shared fixture loses a builder kind | `pytest.skip` | 0 (dormant today) |

`full-test-legs` runs 14 legs (Justfile 178-234): `dev-pin-resolves`,
`test-cloud-starters`, `test-quickstart`, `test-docker-live` (these four
fail without their prerequisite), then `test-mods`, `test-posix-accounts`,
`test-bake-steps`, `runner-image`, `test-docker-bake`,
`test-docker-cycle`, `test-podman-cycle`, `test-podman-desktop-cycle`
(docker), `dry run --all` and `state query --strict` (the reference and
`just preflight`). Ten can skip and pass.

The honest runs, for comparison: the isolated runs fail on any skip
(`scripts/isolated-run` 246-274 through `strict.verdict`,
`packages/system/src/cs_image_system/system/testing/strict.py` 23-33), as
do `test-cloud-starters` and `test-docker-live`.

Tests that pin today's `SKIPPED` behaviour (to change with it):
`test_justfile_contract.py:99`, `test_podman_machine_host.py:118`, `:123`,
`test_ci_runner.py:168`, `test_ci_workflow.py:98`,
`test_publish_commands_parse.py:136`,
`test_mod_tests.py::test_without_a_daemon_results_are_skipped_not_failed`.

## R2. The leg table: one source, run by the release family's script

**Chosen**: the legs move from bash in the Justfile into
[scripts/release.py](../../scripts/release.py) as one table (a leg's name,
its prerequisites, its command), run by a new subcommand `legs`, which
`full-test-legs` and `full-test` wrap. Each prerequisite (`docker`, the
`reference`, its `sessions`) is asked once, up front, before the first
leg; a leg whose prerequisite is missing fails unless the caller excluded
it by name (`without=<leg or prerequisite>`, repeatable). `legs list`
prints the table.

**Why**: the release family's script is already the tested one (a stubbed
shell, scratch remotes); bash in a recipe is tested by reading its text,
which Constitution IX forbids as a guard of behaviour; one table is one
source (Principle VIII) the documents can link to instead of listing legs.

**Alternatives**: keep bash and add counters (the text-reading tests stay,
the exclusions are a second parser); a separate script (FR-016 forbids a
new release script).

## R3. The verdict and its exit (FR-002 to FR-004)

**Chosen** (D4, decided 2026-11-21): the last line is one of
`full-test: passed (N legs ran)`, `full-test: passed WITH EXCLUSIONS
(N ran, E excluded: <names>)`, or `full-test: FAILED (N ran, F failed:
<names>; E excluded)`; the first two exit 0, the third 1. A missing
prerequisite not excluded is a failure that names the legs it stops and
the prerequisite. An exclusion is only a name the caller wrote; nothing
in the environment makes one (FR-003).

## R4. The tests `just test` skips (R1 items 5 to 7, 15)

**Chosen**:

- The five container files move under `tests/containers/`, which the
  default collection leaves out (`norecursedirs`); their legs run them by
  path under the strict session, so an all-skipped leg fails. Their
  variables (`CSIS_CONTAINER_TESTS`, `CSIS_DOCKER_BAKE`,
  `CSIS_DOCKER_CYCLE`) go.
- The tool guards become a requirement: a tool the default run needs
  (`just`, `tofu`, `uv`) is installed by `just init` or is a documented
  prerequisite; a test that needs it fails with the install line instead
  of skipping (one shared helper). The data guard becomes an assertion.
- The default run then takes the strict session too (the root
  `pyproject.toml`'s pytest settings), so a future skip fails `just test`.

**Why**: `just test` is the lighter gate's first step (constitution
1.3.0), so its skips are a release's skips.

## R5. The reference's prerequisite (R1 items 2, 3, 13)

**Chosen**: one prerequisite, `reference`, asked once: a configuration at
`config_root` that loads, and `just preflight` exiting 0. Its three
failures are told apart in the line (no configuration; it does not load;
a session absent or expired, naming it) and all fail the legs that need
it unless `without=reference`. `test-mods` needs it too, so its verdict
matches the others' (item 13).

## R6. The Podman legs (R1 item 4)

**Decided** 2026-11-21 (D1): they leave `full-test` for a recipe of their
own, `just test-podman`, which no gate requires; inside it, a Podman that
is not there fails unless excluded by name, as any leg does. Each leg
has its own prerequisite (`podman-service`, `podman-desktop`;
data-model.md).

## R7. The Okta credentials in the dry run (the old D2)

**Read**: the reference declares Okta group and user builders
(`cs-image-system-testconfig/cfg/group-builders.yml` lines 11 and 47).
The plugin, now released from its own repository and layered in by
`scripts/with-released-families`, never plans in a dry run, with or
without credentials (its user builder 180-182, its read-only group
builder 135-137: "dry run, 'plan' not run at generation time"); missing
`OKTA_API_*` only warns at finalize (`okta_tf_workspace.py` 221-228),
while a missing team key fails the load (`_require_tfvar`, 193-208).
`just preflight` asks no Okta session.

**So** the old D2's premise ("the dry run plans less without
`OKTA_API_*`") no longer holds: requiring the variables would only
silence a warning. **Decided** 2026-12-01 (D2, the default): drop that
requirement; this repository's tooling names no Okta variable. Where the
credentials matter is a real run, in which the plugin skips its plan
with a warning when they are missing: the plugin's own unearned pass,
for its repository (a follow-up noted in specification 008).

## R8. The release's gate, its probes and what it asks again (FR-006 to FR-009)

**Read** (release.py):

- The words: `pypi` is refused first; `test` and `no` pass silently; any
  other word is refused by name, exit 2 (438-452). An exclusion word does
  not exist, so FR-006 holds today; only `NOT_A_TAKE_WORD` is tested.
- The order (973-1015): branch, clean tree, version, TestPyPI ready, tag,
  remote, `fetched_or_refuse` (the remote's branches; 504-523), the
  advisory, then the move to `main`, the sync, the probes, the gate,
  TestPyPI asked again (967), the bump, the families pinned, the evidence
  (`--full`), the record and tag, the ranges restored, the ending.
- After the gate only TestPyPI is asked again: not the remote, not the
  sessions, not docker. A light `release-take` asks the reference's
  sessions nowhere before the tag; the take's own `just preflight` finds
  a lapsed session after it.

**Chosen**:

- After the gate and before the bump: `fetched_or_refuse` again (the
  remote moved: stop, go back); with `--full`, the reference's
  preflight and the minutes left again; for `release-take`, the
  reference's preflight before the bump in either form (the take needs
  its sessions). A refusal there returns the checkout as any refusal
  before the bump does (`go_back`).
- `--full`'s evidence (R1 item 12): the gate passes only if the leg
  runner reports `test-mods` ran in this gate, not if a file exists.
- The minutes left (R1 item 11): under `--full`, an answer that cannot
  be read is a refusal naming the probe, not `SESSIONS_OK`.
- The words: a test for `NOT_A_RELEASE_WORD` and `NOT_A_PROBE_WORD`, and
  for `without=...` refused by `release` (FR-006).

## R9. The release's record (FR-008)

**Read**: the commit says only `release V`; the tag says `release V`
and, under `--full`, `fully proven: full-test` (141, 923). A light
release records nothing about its checks.

**Chosen**: the tag's message, the one record that travels with the
version, lists the gate: `gate: the lighter check: test, test-quickstart`
or `gate: the full proof: full-test (N legs ran, none excluded),
mod-tests evidence`, then `fully proven: full-test` as today (the
advisory reads that line). No second record.

## R10. After the tag (FR-013)

**Read**: a failed push after the tag prints `ENDING_FAILED` (232-233):
"... nothing is on TestPyPI until the tag is pushed; the rest, by hand:
<a `&&` chain>". Every step is idempotent, so the chain is safe to run
again; but it is not one command, and its sentence is false when the push
that failed was develop's (the tag has gone up and Publish has started).
`release-finish` and `just publish` are gone (OPERATIONS 2484).

**Chosen**: a subcommand `finish <version>` of the same script (no new
script, FR-016), wrapped as `just release-finish <version>`, which pushes
`main` and the tag by name, then moves and pushes `develop` and syncs,
each step skipped when already done; `ENDING_FAILED` names that one
command and says, from which step failed, whether the tag is already up.
A failure between the bump and the tag (pin, commit, tag) names the
commands that return the checkout, and runs none of them.

## R11. The watcher (FR-010, FR-011)

**Read** (scripts/release-watch): the expected runs are found by commit
(the tag's CI and Publish; `main`'s and `develop`'s CI; develop's CI from
scratch; the configuration's). A run not found stays pending until the
60-minute timeout, then `NEVER STARTED` with no remedy (106, 369-394). A
dispatched run is taken only when no push run exists; a rerun keeps its
run. `publish.yml` has no `workflow_dispatch`. No test covers a
dispatched run.

**Chosen**:

- A missing run settles as `NEVER STARTED` five minutes after another run
  of the release in the same repository has started, and prints the
  command that starts it: `gh workflow run <file> --ref <ref>`
  (`-f mode=record` for the configuration's `main`, whose dispatch is a
  dry run by default). Implementation note, 2026-12-01: "the same
  commit" would miss 0.1.10's case, since the release's `after release`
  commit carries `main`'s and `develop`'s runs and the tag commit only
  the tag's two.
- `publish.yml` gains `workflow_dispatch`, its jobs running only when the
  ref is a `v*` tag, so the remedy for a Publish run that never started is
  a dispatch (today it is deleting and pushing the tag again).
- The newest run for the commit and ref, push or dispatch, is the one
  judged (a later dispatch after a failed push counts); tested.

## R12. The starters (FR-012)

**Read**: `publish-starters` (Justfile 611-670) checks every repository
before any push, and one that already holds `v<version>` refuses all
(643-645): a part-way publish cannot be finished. The workflow's
`starters` job runs it only for a final version. The remote is hard-coded
(`https://github.com/$repo.git`, 638).

**Chosen**: a repository that already holds the tag is reported `done`
and left alone when its tagged tree is the tree this release builds; one
that holds the tag on another tree is refused by name; the others are
published. A repository holding the tag on this tree whose `main` is
behind it (a push that went up in part) has `main` moved forward to the
tag; the push is atomic from now on. The remote's base is a variable (`STARTER_REMOTE_BASE`,
default `https://github.com/`), so a rehearsal and the tests can point it
at scratch remotes.

## R13. The CI gates (FR-005)

**Chosen**:

- ci.yml and ci-from-scratch.yml `live`: in this repository (the job's
  `if:` names it), a missing **or empty** `AWS_ROLE_ARN` fails the gate,
  naming it; in a fork the job does not run (the job-level `if:`), which
  GitHub shows as skipped, not green. `test-cloud-starters` leaves the
  gate's shadow (it needs no secret).
- publish.yml `starters`: a final tag without `STARTER_PUSH_TOKEN` fails.
- ci-from-scratch.yml's tool placement: a tool it cannot find fails the
  step, naming it.

The gates are tested by running their steps from the workflow files with
an environment, as `tests/test_docs_examples.py` already does.

## R14. What must stay fixed (FR-014, FR-015)

**Read**: the tag is pushed by name (`git push origin <cut> v<version>`,
release.py 603-611); the take runs with `UV_REFRESH=1` (245). Both are
held by tests that stay.

## R15. A rehearsal

**Read**: no rehearsal mode exists. The release family's tests drive the
real script over real repositories whose `origin` is a scratch bare
repository, through `FakeShell` (`tests/test_release_script.py` 83-112),
with pre-receive hooks to refuse a push (167-171); the watcher's tests
stub the clock and `gh` (`tests/test_release_watch.py` 81-133).

**Chosen**: a rehearsal is that harness, extended: the remote moving
during the gate (a commit pushed to the scratch origin by the stubbed
gate), a session lapsing during the gate (the stubbed preflight answering
2 on its second ask), docker absent (the leg runner's prerequisite), the
starters with `STARTER_REMOTE_BASE` at scratch remotes. Nothing reaches a
real index or GitHub. The spec's assumption ("providing one is part of
this feature") is met by these tests, not by a new mode.

## R16. What the change makes false (FR-017)

The statements to correct, from today's tree: README.md:43;
docs/OPERATIONS.md 2007, 2484-2487, 3326-3327, 3727, 3755, 3783,
4713-4714 and the `full-test` leg list; docs/DAILY_DRIVER.md 460, 727,
993, 1285, 1324; the Justfile's comments 68-75, 500-504, 517-524 and on
`publish-starters`, `release-watch`; ci.yml 18-20; the scripts'
docstrings (release.py, release-watch, podman-machine-host); spec 001's
research R17 boundary (a note). docs/INCIDENTS.md 1140 and 1400 describe
past incidents and stay, each gaining a line that this feature cured it.
Not changed (D3): the starters' own workflows and `_skeleton/`.

## R17. Sizes (Principle VII; FR-016, SC-007)

**Read** at `d6d99765` (spec 004's method):

- Source lines (`packages/*/src`, `src`): 51,405 (this feature was to
  change none; 2026-12-01: it changed the system package's test kit,
  `testing/strict.py`, +20 lines: a skip at collection counted, and
  `tool()`, the helper the tool guards became; 2026-12-03: T057
  changed the engine package too, `SessionInfo.line()` in
  `packages/engine/src/cs_image_system/engine/commands/preflight.py`,
  +25 −3 lines, so a lapsed, absent or too-short session's line names
  the command that renews it (US1/AC2, FR-007), and the docstring of the
  system CLI's `preflight` command in
  `packages/system/src/cs_image_system/system/cli.py`, +2 −2; its tests
  are 112 lines, 9 tests: `tests/test_preflight_renew_line.py`, a new
  file, 92 lines, 8 tests, and `tests/test_release_script.py` +20 lines,
  1 test, the release's refusal carrying the renewal command (US1/AC2),
  so the release tooling's tests grew by that one case after T042).
- Test lines 46,960; tests 2,653 (2,630 passed, 23 skipped).
- Release tooling: the scripts the release uses 3,335 lines (release.py
  1,117, release-watch 504, isolated-run 451, own-versions-current 265,
  publish-target-ready 249, with-released-families 226, dev-pin-resolves
  175, index-knows 99, starter-tree 98, publish-dist 95,
  session-minutes-left 56); Justfile 787; ci.yml 282, ci-from-scratch.yml
  163, publish.yml 215; in all 4,782.
- The release tooling's tests: 18 files, 5,062 lines, 237 tests.
