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
no larger after the feature (SC-007)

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
| VI. Layers and no interference | No package's code changes; the release tooling names no plugin's variables (R7 drops the old D2's Okta names) | Pass |
| VII. Budget, subtraction | Below; the release tooling's net growth is held at zero by moving 57 lines of bash into the leg table and removing text-reading tests | Pass, reasoned |
| VIII. One source per fact | The leg table is one source, printed by `just full-test-legs list`; the documents link to it | Pass |
| IX. Tests guard behaviour | The new tests assert exit codes, the commands run or not run, and the counts; the tests that read a recipe's or a workflow's text for `SKIPPED` become tests that run it | Pass |
| X. What a change makes false | R16 | Pass |
| Additional constraints (1.3.0: the lighter check, `--full`, the advisory that never refuses) | The lighter gate is not an exclusion (spec, Key Entities); a release with either gate refuses an exclusion; the advisory is unchanged | Pass |

**Re-check after design**: still passes. One cost is recorded under
Complexity Tracking.

### Budget (Principle VII)

Measured on `develop` at `d6d99765` on 2026-12-01 (R17; spec 004's
method). The "Today" column is re-measured when the work starts.

| Measure | Today | Expected | Reason for any growth |
| --- | --- | --- | --- |
| Workspace packages | 18 | 18 | none |
| Source lines | 51,405 | 0 | the work is in `scripts/`, the Justfile and the workflows |
| Test lines | 46,960 | −50 to +250 | the leg runner's verdicts and exclusions, the re-asks after the gate, the record, `finish`'s states, the watcher's settling and dispatched runs, the starters' resumption, the CI gates run; offset by the text-reading tests removed and the tool guards' skips gone |
| Tests | 2,653 | +10 to +25 | the same cases; the 23 container tests leave the default count (they run in their legs) |
| Release tooling (R17) | 4,782 | −80 to 0 | SC-007; the leg table (about +100 in `release.py`) replaces about 57 lines of bash and the Podman legs' recipes shrink; `finish` (about +40) and the watcher's settling (about +30); docstrings trimmed where they repeat the Justfile |
| Release tooling's tests (R17) | 5,062 lines, 237 tests | at most 5,062 lines; +5 to +15 tests | SC-007 holds the lines by removing the text assertions of `test_justfile_contract.py`, `test_ci_workflow.py`, `test_ci_runner.py`, `test_podman_machine_host.py`, `test_publish_commands_parse.py` |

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

**Structure Decision**: no package changes. The release family keeps its
one script, which gains the leg runner and `finish`; the Justfile keeps
its recipes as wrappers.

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
| Test lines may grow by up to 250 across the suite | Seven behaviours (the leg runner's verdicts, the re-asks, the record, `finish`, the watcher's settling, the starters' resumption, the CI gates) need cases under the stubbed shell | Leaving them untested would make the gates honest by assertion only; the release tooling's own tests are held at no growth by removing tests of wording |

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
