# Implementation Plan: Release gates that cannot report a pass they did not earn

**Branch**: `feature/003-currently-accurate-release-gates` (to be created from `develop` when implementation starts) | **Date**: 2026-12-01 (redone; first planned 2026-11-21) | **Spec**: [spec.md](spec.md)

**Input**: Feature specification from `specs/003-currently-accurate-release-gates/spec.md`

**Users served**: operators (the person cutting a release); an adopting
team and a plugin author (they install what a release publishes).

## Summary

Fifteen places let a check that did not run read as a pass
([research.md](research.md) R1): `full-test-legs`' `SKIPPED` legs (no
docker, no reference, a session absent or a configuration that does not
load), the Podman legs, the 23 tests `just test` skips on every run and
the guards inside the legs, 22 tool guards, `fixture-live`, the CI `live`
gates and the starters' token gate that end green, the release's
`SESSIONS_OK` when the minutes cannot be read, and the `--full` gate's
evidence checked by a file's presence. Each becomes a failure unless the
caller excluded it by name, and a release accepts no exclusion.

The approach (R2 to R13):

1. The legs move from bash into [scripts/release.py](../../scripts/release.py)
   as one table run by a subcommand, with `without=` exclusions, the
   prerequisites asked once up front, and a three-count verdict whose
   last line distinguishes a complete pass from a pass with exclusions.
2. The container tests leave the default collection and run only in
   their legs under the strict session; the tool guards become
   requirements; the default run takes the strict session.
3. The release asks again, after the gate and before the bump, whether
   the remote moved and (with `--full`, and for a take) whether the
   sessions are alive; `--full`'s evidence is the leg runner's report
   that `test-mods` ran; the tag's message records the gate.
4. One command, `just release-finish <version>`, finishes a release
   after its tag from any step, safe to run again.
5. The watcher settles a missing run five minutes after a sibling
   started and prints `gh workflow run ... --ref ...`; Publish can be
   dispatched on a tag; the newest run for a commit is the one judged.
6. `publish-starters` finishes a part-way publish; its remote base is a
   variable for rehearsals.
7. The CI gates fail on a missing or empty secret in this repository and
   do not run in a fork.

The two fixes made after 0.1.10 stay, held by their tests (R14).

## Technical Context

**Language/Version**: Python 3.13 (the release family's script, the
watcher); bash in the Justfile's recipes; GitHub Actions YAML

**Primary Dependencies**: `just`; uv; pytest and the test kit's strict
session ([strict.py](../../packages/system/src/cs_image_system/system/testing/strict.py));
`gh` (the watcher); git; bump-my-version (unchanged)

**Storage**: N/A (the release's record is its tag's message)

**Testing**: pytest; the release family's stubbed shell over real
repositories with scratch bare remotes (`tests/test_release_script.py`);
the watcher's stubbed clock and `gh` (`tests/test_release_watch.py`); the
CI gate steps executed from the workflow files with their environment

**Target Platform**: your local machine (releases are cut there) and
GitHub Actions

**Project Type**: the release tooling of a compiler-like command line:
scripts, Justfile recipes and CI workflows

**Performance Goals**: a missing CI run reported within 5 minutes of a
sibling starting (SC-004, from 60); a missing prerequisite reported
before the first leg runs

**Constraints**: nothing is published, pushed or powered on or off by a
rehearsal (R15); releases are the operator's; the emission does not
move; no new release script (FR-016); the release tooling and its tests
grow only by the behaviours they add, each named (SC-007, amended
2026-12-01)

**Scale/Scope**: 14 legs (12 once the Podman legs leave, D1); 23 skipped
tests and 22 tool guards and one data guard in the default run; 14 guard
conditions inside the legs; 4 CI gates (two `live`, `starters`, the
tool placement); 4 commands of the release walk changed (`release`,
`release-take`, `release-watch`, `publish-starters`) and one added
(`release-finish`, a subcommand of the existing script)

No NEEDS CLARIFICATION remains: each unknown was read (R1, R7, R8, R10 to
R12) or is a decision below.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*
Constitution 1.3.0.

| Principle | How this plan meets it | Result |
| --- | --- | --- |
| I. Purpose first | Serves operators (the release) and, through them, an adopting team and a plugin author; named in the spec | Pass |
| II. Acceptance is executable | Quickstart steps 1 to 9; every scenario is a command or a test under the stubbed shell; this feature makes "a gate that did not run reports failure" true of `full-test`, the release and CI | Pass |
| III. Nothing irreversible by default | The release refuses more and earlier: after the gate, before the bump, it asks the remote and the sessions again and returns the checkout on a refusal; a rehearsal publishes and pushes nothing | Pass |
| IV. The emission is the contract | No emission changes; no golden moves | Pass |
| V. Public by construction | No secret is written; a missing secret is named, never printed | Pass |
| VI. Layers and no interference | One package's code changes: the system package's test kit (`cs_image_system/system/testing/strict.py`) counts a skip at collection and gains `tool(name, install)`, which the 22 tool guards became (T021; the plugins' tests call it, so they import only the published kit); no runtime code changes; the release tooling names no plugin's variables (R7 drops the old D2's Okta names). *(2026-12-03: neither "One package's code changes" nor "no runtime code changes" stands unqualified any more: two packages changed, the system package (its test kit, and its CLI's `preflight` docstring, which is that command's help text) and the engine. T057 changed the engine package: `SessionInfo.line()` in `packages/engine/src/cs_image_system/engine/commands/preflight.py` names the plugin's `renew` command when a session is absent, lapsed or shorter than the expected run, so the release's refusal, which relays the `session:` lines, names the session and how to renew it (US1/AC2, FR-007); the system CLI's `preflight` docstring in `packages/system/src/cs_image_system/system/cli.py` says so. The engine reads only the plugin's own `renew` value, so the layers hold; its cost is under Budget.)* | Pass |
| VII. Budget, subtraction | Below; 57 lines of bash move into the leg table and text-reading tests go; the growth that remains is named in Complexity Tracking (SC-007 amended 2026-12-01: the release tooling +292 lines, its tests +1,159) | Pass, reasoned |
| VIII. One source per fact | The leg table is one source, printed by `just full-test-legs list`; the documents link to it | Pass |
| IX. Tests guard behaviour | The new tests assert exit codes, the commands run or not run, and the counts; the tests that read a recipe's or a workflow's text for `SKIPPED` become tests that run it | Pass |
| X. What a change makes false | R16 | Pass |
| Additional constraints (1.3.0: the lighter check, `--full`, the advisory that never refuses) | The lighter gate is not an exclusion (spec, Key Entities); a release with either gate refuses an exclusion; the advisory is unchanged | Pass |

**Re-check after design**: still passes. One cost was recorded under
Complexity Tracking at design; at the end (T042, T054) two rows name
the release tooling's growth and its tests', each behaviour with its
cost (SC-007 amended 2026-12-01).

### Budget (Principle VII)

Measured on `develop` at `d6d99765` on 2026-12-01 (R17; spec 004's
method), then re-measured when the work started (T002, at `49ef5d7a`,
2026-12-01): source lines are the `.py` files under `packages/*/src`
and `src`; test lines the `.py` files under `tests/` and
`packages/*/tests`; tests the collected count. R17 did not name its
eighteen test files, so the release tooling's tests are now these
eighteen, named so the "Actual" column reads the same set (plus any file
this feature adds for the release tooling): `tests/test_release_*.py`
(grace, lifecycle, on_main, probes, script, version, watch, whole),
`tests/test_publish_*.py` (commands_parse, dist, target, tree),
`test_ci_workflow.py`, `test_ci_runner.py`, `test_justfile_contract.py`,
`test_podman_machine_host.py`, `test_isolated_run.py`,
`test_with_released_families.py`; their tests are the collected count,
parametrized cases included.

| Measure | Today | Expected | Actual (T042, 2026-12-01) | Reason for any growth |
| --- | --- | --- | --- | --- |
| Workspace packages | 18 | 18 | 18 | none |
| Source lines | 51,408 | 0 | 51,432 (+24) | outside the range: the system package's test kit (`testing/strict.py`) counts a skip at collection and carries `tool()`, the helper the 22 tool guards became (T021), with its docstring |
| Test lines | 46,995 | −50 to +250 | 48,138 (+1,143) | outside the range: the release tooling's tests below (+1,159); the tool guards and the moved container files' gates went (−16 net elsewhere) |
| Tests | 2,653 (2,630 passed, 23 skipped) | +10 to +25 | 2,735 (+82): `just test` 2,712 passed, none skipped; the 23 container tests run in their legs | outside the range: the release tooling's 79 new cases (Complexity Tracking) and three in the system package's strict-session tests |
| Release tooling (R17) | 4,782 | −80 to 0 | 5,074 (+292): `release.py` 1,411 (+294), `release-watch` 545 (+41), Justfile 786 (−1), ci.yml 259 (−23), ci-from-scratch.yml 143 (−20), publish.yml 212 (−3) | outside the range; each behaviour's cost is in Complexity Tracking (SC-007 as amended) |
| Release tooling's tests (R17) | 5,114 lines, 316 tests (the eighteen above) | at most 5,114 lines; +5 to +15 tests | 6,273 lines (+1,159), 395 tests (+79): the eighteen 5,737 lines, 359 tests; new `test_full_test_legs.py` 315, `test_starter_publish.py` 199, `test_docker_live_strict.py` 22 (36 tests) | outside the range; each behaviour's cost is in Complexity Tracking (SC-007 as amended); the text assertions of `test_justfile_contract.py`, `test_ci_workflow.py`, `test_ci_runner.py`, `test_podman_machine_host.py`, `test_publish_commands_parse.py` were removed as planned, which did not offset the new cases |

*2026-12-03 (T057, T058)*: after the release, the converge run of
2026-12-03 found the release's refusal for a session lapsing during the
gate did not name how to renew it (US1/AC2, FR-007), and T057 changed
the engine package to make it do so. Its cost, from `git diff --stat`
against `640fdbd1`: `packages/engine/src/cs_image_system/engine/commands/preflight.py`
+25 −3 source lines (+22: `SessionInfo.line()` appends the plugin's
`renew` through `_with_renew()`, and `wants_renewal()` says when, each
with its docstring); `packages/system/src/cs_image_system/system/cli.py`
+2 −2 (0 net, the `preflight` command's docstring only); and its tests,
112 lines, 9 tests: a new file, `tests/test_preflight_renew_line.py`, 92
lines, 8 tests, and one case in `tests/test_release_script.py`, +20
lines, 1 test (`test_a_session_lapsing_during_the_gate_is_refused_with_its_renew_command`,
the release's refusal carrying the renewal command, US1/AC2). That file
is one of the eighteen above, so the release tooling's tests grew by
that one case after T042. The table above stays as measured at T042;
this is the engine change since.

### Statements this change makes false (Principle X)

[research.md](research.md) R16 lists them with their lines: README.md's
lifecycle rows; docs/OPERATIONS.md (the `full-test` leg list, replaced by
a link to `just full-test-legs list`; "A leg whose prerequisite is
absent reports `SKIPPED`"; `fixture-live`; "Nothing is left to finish by
hand", which `release-finish` changes; the CI gates); docs/DAILY_DRIVER.md
(its troubleshooting rows on `full-test: passed` above `SKIPPED` and on a
tag run that never started, and the release walk's steps); the Justfile's
comments; ci.yml's header; the scripts' docstrings; spec 001's research
R17 (a note); `specs/README.md` row 003. docs/INCIDENTS.md keeps its
history and gains a line per incident cured. Not changed (D3): the
starters' own workflows and `_skeleton/`.

## Decisions in this plan

**Decided** by the operator (2026-11-21 unless dated), each still
standing:

- **D1**: the Podman legs move to `just test-podman`, outside every gate.
- **D3**: the starters' own gates stay out of this feature.
- **D4**: a pass with exclusions exits 0, saying `passed WITH
  EXCLUSIONS`.
- **D5**: the order: this feature before specification 007 (008 is
  merged, so 007's phase releases pass the new gate).
- **D6** (taken 2026-11-30, the default): the release that carries this
  is the next one after the merge, on TestPyPI, cut with `--full`;
  SC-008 is measured on its walk (`just release-take ... --full`, then
  `just release-watch`).

**Asked again and taken 2026-12-01:**

- **D2. The Okta credentials in the dry run** (research R7). **Taken
  2026-12-01: the default; the release tooling names no Okta variable.**
  The decision of 2026-11-21 was that the `reference` prerequisite requires
  the `OKTA_API_*` variables set and not empty. Its premise no longer
  holds: the plugin, now released from its own repository, never plans
  in a dry run, so the variables would only silence a warning, and this
  repository's tooling would name a plugin it does not hold. The check
  belongs to the plugin: a real run with no Okta credentials skips its
  plan with a warning, which is the plugin's own unearned pass; that
  follow-up is noted in specification 008 for the plugin's repository.

**Chosen** by this plan (the operator may overturn any), one line each:

- R2: the legs as one table in `scripts/release.py`, run by `legs`.
- R3: the three-count verdict and its last line.
- R4: the container tests under `tests/containers/`, out of the default
  collection; the tool guards become requirements; the default run
  strict.
- R5: one `reference` prerequisite, its three failures told apart.
- R8: the re-asks after the gate; `--full`'s evidence from the leg
  runner; the minutes refused when unreadable.
- R9: the gate recorded in the tag's message.
- R10: `release.py finish`, wrapped as `just release-finish <version>`.
- R11: a missing run settled in five minutes with its `gh workflow run`;
  `publish.yml` dispatchable on a tag; the newest run judged.
- R12: `publish-starters` resumable; `STARTER_REMOTE_BASE`.
- R13: the CI gates fail on a missing or empty secret here, and do not
  run in a fork.

## Project Structure

### Documentation (this feature)

```text
specs/003-currently-accurate-release-gates/
├── spec.md
├── plan.md              # this file
├── research.md          # R1 to R17
├── data-model.md        # the legs, exclusions, verdicts, expected runs, the record
├── quickstart.md        # how to prove the feature
├── contracts/
│   ├── full-test-verdict.md   # full-test's words, its lines and its exit
│   ├── release.md             # the release's words, its re-asks, its record, release-finish, the watcher, the starters
│   └── ci-gate.md             # the CI gates
├── checklists/requirements.md
└── tasks.md             # /speckit-tasks
```

### Source Code (repository root)

```text
scripts/release.py                 # the leg table and runner (legs, list, without=); the re-asks after the gate;
                                   # --full's evidence from the runner; the minutes refused when unreadable;
                                   # the gate in the tag's message; finish; ENDING_FAILED names release-finish
scripts/release-watch              # a missing run settled in five minutes with its remedy; the newest run judged
scripts/podman-machine-host        # docstring only (D1)
Justfile                           # full-test and full-test-legs wrap `release.py legs`; test-podman (D1);
                                   # release-finish; the container legs run tests/containers under the strict
                                   # session; fixture-live fails without docker unless excluded; publish-starters
                                   # resumes and reads STARTER_REMOTE_BASE; the comments of Principle X
pyproject.toml                     # pytest's addopts take the strict session; norecursedirs gains containers
tests/containers/                  # the five container files, moved from tests/, their variables gone
tests/test_*.py                    # the tool guards become requirements; the new cases; text-reading tests removed
.github/workflows/ci.yml           # the live gate fails on a missing or empty secret here; test-cloud-starters ungated
.github/workflows/ci-from-scratch.yml   # the same; the tool placement fails loudly
.github/workflows/publish.yml      # workflow_dispatch on a v* tag; the starters' token gate fails on a final tag
docs/OPERATIONS.md, docs/DAILY_DRIVER.md, docs/CI_RUNNER.md, README.md   # Principle X
```

**Structure Decision**: one package change, in the system package's test
kit (`testing/strict.py`: a skip at collection counted; `tool()`, T021,
recorded in the module's docstring beside `verdict`);
no runtime package changes. The release family keeps its
one script, which gains the leg runner and `finish`; the Justfile keeps
its recipes as wrappers. *(2026-12-03: runtime code changed after all.
T057 changed the engine's code, `SessionInfo.line()` in
`packages/engine/src/cs_image_system/engine/commands/preflight.py`, so a
lapsed, absent or too-short session's line names the command that
renews it; and with it the system package's runtime text changed: the
docstring of the system CLI's `preflight` command in
`packages/system/src/cs_image_system/system/cli.py`, which is the help
text users see. So two packages changed in all: the system package (its
test kit and its CLI's help text) and the engine (its code). The reason is US1/AC2 and
FR-007, the cost is under Budget.)*

## Delivery order

1. The leg table and runner, its verdicts and exclusions; `full-test`
   and `full-test-legs` wrap it; `test-podman` (D1); `fixture-live`.
2. The container tests out of the default run; the tool guards; the
   default run strict.
3. The release: the re-asks after the gate, `--full`'s evidence, the
   minutes, the record, `finish`, the words' tests.
4. The watcher; `publish.yml`'s dispatch.
5. `publish-starters`' resumption.
6. The CI gates.
7. The documents of Principle X.

Each step ends with `just test` green before the next.

## Complexity Tracking

| Cost | Why needed | Simpler alternative rejected because |
| --- | --- | --- |
| The release tooling +292 lines (SC-007 amended 2026-12-01), each behaviour's cost from the diff against `49ef5d7a` (`release.py` by function; about) | **The leg runner, +153**: `Leg`, `Verdict`, the `LEGS` and `PODMAN_LEGS` tables and their words (+~73), `legs`, `run_legs`, `missing` with the reference's three causes, `full_test` (+99), less `probes`' own checks now asking `missing` (−19). **The `--full` gate and its record, +42**: the legs run in-process with `test-mods --force` (a review showed a cached pass could count as this gate's evidence), `minutes_or_refuse` refusing an unread answer, the tag's `gate:` line. **The re-asks before the bump, +23**: `before_bump`, the dry form's plan. **`finish` and the endings that name it, +49**: `finish`, `step_done`, `remote_refs`, `run_ending`, their refusals. **The command line, +10** (`legs`, `finish`, the words refused); **docstrings, +~17**. **The watcher's settling, +41** (`release-watch`: per repository, from the sibling's start time, its remedies, said once). **The Justfile, −1**: −57 lines of bash, plus `release-finish`, `test-podman`, `fixture-live`'s word and `publish-starters`' resumption (`done`, `main` moved forward, an atomic push, `STARTER_REMOTE_BASE`). **The workflows, −46**: the `SKIPPED` branches gone | Running `just full-test` as a subprocess and reading its text would bring back the verdict this feature removes; a second script is barred (FR-016); leaving `finish` out would leave the ending by hand (FR-013) |
| The release tooling's tests +1,159 lines, 79 cases | **The leg runner**: `test_full_test_legs.py` 315 (31 cases: verdicts, exclusions, each prerequisite's causes), `test_justfile_contract.py` +27 (`full-test` and `fixture-live` run under a stand-in `just`). **The gate, its record and the re-asks, and `finish`**: `test_release_script.py` +315, `test_release_probes.py` +43 (refusals, the evidence of this gate, the `gate:` line, the remote moving and the session lapsing after the gate, `finish`'s states, the endings naming it). **The watcher**: `test_release_watch.py` +143. **The starters**: `test_starter_publish.py` 199 (4 cases against bare remotes). **The CI gates**: `test_ci_workflow.py` +109 (the steps run from the files). **The strict leg**: `test_docker_live_strict.py` 22. Less the text assertions removed: `test_publish_commands_parse.py` −15, `test_ci_runner.py` −4; `test_podman_machine_host.py` +7 (a run replacing a read) | A behaviour asserted by its text is what Constitution IX forbids; fewer cases would leave a refusal untested |

## Definition of done (constitution 1.3.0)

`/speckit-tasks` ends the task list with these, each with a record:

1. `/speckit-converge` after the last implementation task, and every
   task it appends done.
2. The quickstart walked on the final code, each result recorded.
3. The squash-merge of `feature/003-currently-accurate-release-gates`
   into `develop`, the branch kept.
4. The release of D6 (`--full`), every run it starts passed (`just
   release-watch <version>`), the reference has taken it (`just take
   <version>`) with `just config-drift` green; SC-008 recorded from that
   walk.
5. `spec.md`'s status line and row 003 of `specs/README.md` say
   **complete**, with the date.
