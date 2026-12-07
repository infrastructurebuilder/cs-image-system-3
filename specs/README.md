# Specifications

Work on this system is specified here with Spec Kit, under the
[constitution](../.specify/memory/constitution.md). A specification says
what changes and why, for a named user, and ends in an acceptance that a
command or a CI job can pass or fail. The existing system is not
specified here; its golden and its tests describe it.

Specifications draw from the system's founding requirements,
[GOALS.md](../GOALS.md); each names the requirement it advances, or
says it advances none and why (the constitution's Principle I).

Each specification is one directory: `spec.md` says what and why,
`plan.md` how, and `tasks.md` the steps, each ticked when it is done and
recorded with its evidence. A specification is **complete** only when
the constitution's definition of done holds (Development Workflow: every
task checked and recorded, `/speckit-converge` run after the last
implementation, its quickstart walked, its branch squash-merged, its
release published with every run it started green and taken by the
reference configuration, and its status line saying so); until then a
merged one is **merged**.

**Converged** is ✅ when the last `/speckit-converge` run on the
specification appended no task, and ❌ when it appended tasks or has
never been run. **Last converge check** is the date of that run, or
`never`. A ❌ whose appended tasks are all done still meets the
definition of done; the mark says only what the last run found.

| # | Spec | Converged | Serves | Ends in | State | Needs first | Branch | Tasks | Released in | Last converge check |
| ---: | --- | --- | --- | --- | --- | --- | --- | ---: | --- | --- |
| 1 | [001 A provider that stands alone (docker first)](001-standalone-docker-provider/spec.md) | ✅ | a plugin author; operators | the docker family's tests passing with only its declared dependencies installed | complete 2026-11-21: merged 2026-11-18, released in 0.1.11; its last converge appended T144 to T150, all done ([tasks](001-standalone-docker-provider/tasks.md)); the converge run of 2026-12-03 appended T151, done; a second run of 2026-12-03 appended nothing | nothing | `feature/001-standalone-docker-provider` | 151 | 0.1.11 | 2026-12-03 |
| 2 | [004 Kinds a plugin declares, not kinds it registers on import](004-kinds-in-metadata/spec.md) | ✅ | a plugin author; operators | every discovery order giving the same accepted plugins and registered kinds | complete 2026-11-21: merged 2026-11-18, released in 0.1.11; its last converge appended T038 to T043, all done ([tasks](004-kinds-in-metadata/tasks.md)); the converge run of 2026-12-03 appended T044-T045, done; a second run of 2026-12-03 appended T046-T047, done; a third run of 2026-12-03 appended nothing: converged | 001 | `feature/004-kinds-in-metadata` | 47 | 0.1.11 | 2026-12-03 |
| 3 | [005 The Google Cloud provider in a repository of its own](005-relocate-gcp-provider/spec.md) | ✅ | a plugin author; operators; an adopting team | the family's own repository passing its acceptance tests from a fresh clone, and this one passing without it | complete 2026-11-21: merged, released in 0.1.12, the family at 0.2.0 from its own repository; converged on the second run ([tasks](005-relocate-gcp-provider/tasks.md)) | nothing | `feature/005-prepare`, `feature/005-relocate-gcp-provider` | 82 | 0.1.12 | 2026-11-21 |
| 4 | [010 Every machine and every id recorded once, by an identity the system ships](010-posix-server-registry/spec.md) | ✅ | operators; an adopting team; a plugin author | a colliding id refused at validation across every identity, an undeclared id pooled and never drifting, and the core's registry tests passing with the Okta plugin absent | merged 2026-11-23 (`6bd23ee7`), released in 0.1.13.dev1 and taken by the reference (T046 recorded 2026-12-02); open: T003 (a look at an enrolled machine) and T047 (the reference's applying run), the operator's ([tasks](010-posix-server-registry/tasks.md)); the converge run of 2026-12-03 appended T065-T067, done; a second run of 2026-12-03 appended nothing | nothing | `feature/010-posix-server-registry` | 67 | 0.1.13.dev1 | 2026-12-03 |
| 5 | [008 The Okta identity plugin in a repository of its own](008-relocate-okta-plugin/spec.md) | ✅ | a plugin author; operators | the Okta plugin's own repository passing its acceptance tests from a fresh clone, and this one passing without it | **complete 2026-12-04**: merged 2026-11-23 (phases 1 to 3 inside 010's squash, 4 to 6 `770ef2d8`), carried by 0.1.13.dev1, the first release without the plugin (T057), which the reference took, and 0.1.14.dev1 after it, `config-drift` green each time (T058); two converge runs (2026-11-30, 2026-12-01) appended T061 to T071, all done; the plugin repository refreshed to today's releases on its `develop` (`3ff1f29`), no plugin release owed; T059, the quickstart walked whole, done 2026-12-04 ([tasks](008-relocate-okta-plugin/tasks.md)); **converged 2026-12-03** (a run with an independent review appended nothing) | 010 | `feature/008-relocate-okta-plugin` | 71 | 0.1.13.dev1 | 2026-12-03 |
| 6 | [013 Releases go to TestPyPI until 1.0](013-testpypi-until-1-0/spec.md) | ✅ | operators; an adopting team; a plugin author | a release proven in full and published to TestPyPI only, every consumer taking the system's packages from there and nothing else | merged 2026-11-24 (`509b8571`; the families' halves in their own repositories), released in 0.1.13.dev1 and taken by the reference; **closed by the operator 2026-11-28** ("close spec 013"): what it was for is in force (a release asked for PyPI is refused in all three repositories, and each tag's push publishes to TestPyPI alone), and the converge runs stop. Its eleventh converge (2026-11-27) appended T093, done and merged 2026-11-28 (`a6da9a2d`); 93 of 93 tasks closed. **Complete 2026-11-29**: 0.1.14.dev1 passed every run it started and the reference took it with its drift check green, which was all that remained; the runs between are in the records ([tasks](013-testpypi-until-1-0/tasks.md)) A twelfth converge, at the operator's word after the release (2026-11-29), appended nothing. | nothing | `feature/013-testpypi-until-1-0` | 93 | 0.1.13.dev1 | 2026-11-29 |
| 7 | [002 Fifteen minutes to a first dry run](002-first-dry-run/spec.md) | ✅ | an adopting team; operators new to the system | CI running the quickstart page's own commands on a clean machine, and a newcomer reaching a dry run in fifteen minutes | merged 2026-11-26 (`e6226c44`), the full proof passed; converged 2026-11-25, before the merge; its converge of 2026-11-28 (with one independent review) found the page, its runner and both workflows' jobs in place and seven smaller gaps, appended as T036 to T042 and done the same day (branch `feature/converge-002-phase-8`), T042 dropped by the operator; merged 2026-11-28 (`657178dd`); released in 0.1.14.dev1 2026-11-29, every run it started green, and taken by the reference the same day, its drift check green; 41 of 42 tasks closed, open: SC-002's walk ([tasks](002-first-dry-run/tasks.md)); the converge run of 2026-12-03 appended T043, done; a second run of 2026-12-03 appended nothing | 013 | `feature/002-first-dry-run` | 43 | 0.1.14.dev1 | 2026-12-03 |
| 8 | [003 Release gates that cannot report a pass they did not earn](003-currently-accurate-release-gates/spec.md) | ✅ | operators; those who install a release | a rehearsed release stopping when a required check did not run | complete 2026-12-02 ([tasks](003-currently-accurate-release-gates/tasks.md)): merged (`0022f0d6`), released in 0.1.15.dev1 with `--full`, every run passed, the reference took it; the converge run's ten tasks done; SC-007 amended; SC-008 not met at 0.1.15.dev1 (TestPyPI's page lag), **met at 0.1.16.dev1** after spec 015; the converge run of 2026-12-03 appended T057, done; a second run of 2026-12-03 appended T058-T059, done; a third run of 2026-12-03 appended nothing: converged | nothing | `feature/003-currently-accurate-release-gates` | 59 | 0.1.15.dev1 | 2026-12-03 |
| 9 | [006 A runtime written by its qualified word works as its bare word does](006-qualified-runtime-type/spec.md) | ✅ | operators; an adopting team | a configuration written with qualified runtime words validating with no image-source refusal the bare words do not also give | complete 2026-12-03 ([tasks](006-qualified-runtime-type/tasks.md), 60 of 60): merged (`0d26aee8`), released in 0.1.15.dev1 and taken by the reference, `config-drift` current; the Google Cloud family's whole run with the qualified words carried by its 0.2.2; the converge run of 2026-12-03 appended T059, done; a second run of 2026-12-03 appended T060, done; a third run of 2026-12-03 appended nothing: converged | nothing | `feature/006-qualified-runtime-type` (kept) | 60 | 0.1.15.dev1; Google Cloud 0.2.2 | 2026-12-03 |
| 10 | [007 The AWS provider family in a repository of its own](007-relocate-aws-provider/spec.md) | ❌ | a plugin author; operators; an adopting team | the AWS family's own repository passing its acceptance tests from a fresh clone, and this one passing without it | **complete**, 2026-12-07 (100 of 100 tasks, [tasks](007-relocate-aws-provider/tasks.md)): the AWS family built, tested and released from its own repository (0.2.0), and this one passing without it; phase 1 merged `4d51f5dc` and released in 0.1.18.dev1 with `--full`; phase 3 merged 2026-12-06 (`2e147543`, T083), released in 0.1.19.dev1 with `--full`, every run green (T084), taken by the reference with `config-drift` exit 0 (T086); the AWS identity moved to the family's repository (T087); the Okta plugin's instance suite on the family's published stubs (T088); the one converge run, 2026-12-06, by an independent reader, appended T093 to T100, all done; the quickstart walked to its end (T082, T086); SC-004's third release, the Google Cloud family's 0.2.4, carries the last links (T085). Tasks ready 2026-12-05; re-planned 2026-12-05; first planned 2026-11-21 ([plan](007-relocate-aws-provider/plan.md)) | 005; 008 (both complete) | `feature/007-relocate-aws-provider` (phase 1), then `feature/007-remove-aws-provider` (phase 3) | 100 | 0.1.18.dev1 (phase 1); 0.1.19.dev1 (phase 3) | 2026-12-06 |
| 11 | [009 Every builder written by its qualified word works as its bare word does](009-qualified-builder-words/spec.md) | ✅ | operators; an adopting team; a plugin author | the shared fixture with every builder word qualified emitting all of its files identical to the bare form's, and every root initialising | complete 2026-12-03 ([tasks](009-qualified-builder-words/tasks.md), 43 of 43): merged (`d6d99765`), released in 0.1.15.dev1 and taken by the reference, `config-drift` current; the Google Cloud family's run with all four words qualified carried by its 0.2.2; **converged 2026-12-03** (a run with an independent review appended nothing) | 006 (merged 2026-11-30) | `feature/009-qualified-builder-words` (kept) | 43 | 0.1.15.dev1; Google Cloud 0.2.2 | 2026-12-03 |
| 12 | [011 The engine declares its own plugin and modules, not the kit](011-engine-owns-its-entry-points/spec.md) | ✅ | a plugin author; operators; an adopting team | the kit installed alone declaring nothing outside itself, and every tree's take refreshing its bootstrap module with no hand edit | **complete 2026-11-29**: merged 2026-11-29 (`be8720a8`), converged the same day after its run's four tasks (T037 to T040) were done, and again on its second run, which appended nothing, released in 0.1.14.dev1 proven in full with every run green, and taken by the reference, three module stamps refreshed and its drift check green; 40 of 40 tasks closed ([tasks](011-engine-owns-its-entry-points/tasks.md)) | nothing | `feature/011-engine-owns-its-entry-points` | 40 | 0.1.14.dev1 | 2026-11-29 |
| 13 | [012 A provider narrows its own fields with no type-check exception](012-narrowed-fields-without-ignores/spec.md) | ✅ | a plugin author; maintainers | one variable-override exception left, the description's, deferred (SC-001 as deferred), with the type check at zero errors and a plugin built against the published kit passing unchanged | complete 2026-12-02 ([tasks](012-narrowed-fields-without-ignores/tasks.md), 44 of 44): merged 2026-11-29 (`70796cd8`), converged the same day after its run's five tasks were done, released in 0.1.15.dev1 and taken by the reference, `config-drift` current; the converge run of 2026-12-03 appended T043, done; a second run of 2026-12-03 appended T044, done; a third run of 2026-12-03 appended nothing: converged | nothing | `feature/012-narrowed-fields-without-ignores` (kept) | 44 | 0.1.15.dev1 | 2026-12-03 |
| 14 | [014 A retired Debian version installs from Debian's archive](014-debian-archive/spec.md) | ✅ | the operator who releases; an operator keeping an image on a retired Debian version; a configuration author | the reference configuration's full proof passing with its Debian 11 modification test run, and the release of 0.1.15.dev1 proceeding | complete 2026-12-02 ([tasks](014-debian-archive/tasks.md)): merged (`8e0c9f6a`), released in 0.1.15.dev1, its full proof passing every modification test, Debian 11's among them; the converge run's four tasks done; Debian 8 left out; the converge run of 2026-12-03 appended T032, done; a second run of 2026-12-03 appended T033, done; a third run of 2026-12-03 appended nothing: converged | nothing | `feature/014-debian-archive` | 33 | 0.1.15.dev1 | 2026-12-03 |
| 15 | [015 A release's walk waits until what it published can be installed](015-testpypi-race/spec.md) | ✅ | the operator who releases; whoever takes a release right after it is cut; CI on a release's own pushes | the next release's walk with no step done by hand: the take at its first try, every CI run on its pushes passing without a rerun (003's SC-008 met) | complete 2026-12-02 ([tasks](015-testpypi-race/tasks.md), 33 of 33): merged (`24e7dc14`), released in 0.1.16.dev1, whose walk needed no step by hand (003's SC-008 met); the second converge run appended T032-T033 (two document corrections), done; **converged 2026-12-03** (a run with an independent review appended nothing) | nothing | `feature/015-testpypi-race` | 33 | 0.1.16.dev1 | 2026-12-03 |
| 16 | [016 Each provider's OpenTofu and state packages carry its provider's name](016-rename-package-consistently/spec.md) | ✅ | a plugin author; an adopting team; operators | the system's `aws` and `gcloud` extras installing `aws-runtime`, `aws-tofu-ebs-instance`, `aws-state` and `gcloud-runtime`, `gcloud-tofu`, `gcloud-state`, the reference taking it with its records unchanged | **complete 2026-12-04** ([tasks](016-rename-package-consistently/tasks.md), 40 of 40): merged (`ed7a1e2e`), released in 0.1.17.dev1 (the Google Cloud half in its 0.2.3) and taken by the reference, `config-drift` current, converged; the Okta, reference and Google Cloud follow-ups done; tasks ready 2026-12-03 ([tasks](016-rename-package-consistently/tasks.md), 40), planned the same day, clarified the same day (four questions), widened the same day to the AWS family's two packages and the contract's two stale statements ([spec](016-rename-package-consistently/spec.md)) | nothing | `feature/016-rename-package-consistently` | 40 | 0.1.17.dev1 (the Google Cloud family 0.2.3) | 2026-12-04 |
| 17 | [017 GOALS.md states what the system is for, and nothing of how far it has got](017-goals-founding-requirements/spec.md) | ❌ | a plugin author; an adopting team; operators | `GOALS.md` keeping its founding body verbatim with no statement of progress, every requirement's progress stated once in `docs/DESIGN.md` §1 or "Known limits", and the constitution (1.4.0) requiring each specification to name the `GOALS.md` requirement it advances | **complete 2026-12-04** ([tasks](017-goals-founding-requirements/tasks.md), 21 of 21): merged (`d9d37dbe`), `GOALS.md` the founding body only, `docs/DESIGN.md` §1 sixteen rows, the constitution at 1.4.0; the converge run appended T020-T021, done; no release applies; tasks ready 2026-12-04 ([tasks](017-goals-founding-requirements/tasks.md), 19), planned, clarified and drafted the same day | nothing (built after 016's merge) | `feature/017-goals-founding-requirements` | 21 |  | 2026-12-04 |
| 18 | [018 The docker plugin registers storage, images and instances apart, and image work has a kind of its own](018-docker-plugin-by-concern/spec.md) | ❌ | a plugin author; operators and an adopting team | the installed docker plugin listing four registrations (`docker-runtime`, `docker-images`, `docker-instances`, `docker-storage`) with no image work left in its runtime, the goldens byte-identical, the former `tf-docker/...` words refused in one line, and the released AWS and Google Cloud families installing beside it unchanged | drafted, 2026-12-06, its four questions answered the same day ([spec](018-docker-plugin-by-concern/spec.md)) | 007 (its phase 3 merged: it changes the test double and the core fixture) | `feature/018-docker-plugin-by-concern` (not yet) |  |  | never |

## The order, and what stands beside the specifications

The first seven rows are in the order they were built and merged. The
operator's order of 2026-11-21 for what was then unbuilt was 008 first,
then 003, then 007, with 006 and 002 between them; 002 was built first
among those left once 013 had settled how a release is installed, and
the rest follow that order. 009 waits for 006,
whose word handling it extends; 011 and 012 have no place in that order
yet. The numbers are the order of writing, not of building. 014 was written on 2026-12-02 to unblock the release of
0.1.15.dev1 (003's T046), whose full proof a Debian 11 modification test
refused; it is built next, before 007.

Two families are released from repositories of their own and carry
their halves of 005, 008 and 013 there:
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud)
and
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta).
The reference configuration,
[cs-image-system-testconfig](https://github.com/infrastructurebuilder/cs-image-system-testconfig),
takes each release; a specification whose plan names a release is not
complete until it has. Work before Spec Kit was done in numbered stages,
recorded in [docs/CHANGES.md](../docs/CHANGES.md).

## Next to add: the model proof

The purpose of the system is an image that is correct for a given HPC
model and formally released (Constitution, Principle I). The first
specification for it is the next one to write. It was held back on
2026-11-16 because two things are not decided:

1. **What it runs on.** The chosen model is SECOFS, run through the
   Cloud-Sandbox workflow, and the intended proof was on one machine.
   Cloud-Sandbox's own instructions for SECOFS give two large nodes as
   the minimum for a cold start, because of memory at initialisation.
   The choices are: one very large high-memory machine; a small cluster,
   which the system cannot launch today; a first model that fits one
   machine, with SECOFS second; or the SECOFS build with a reduced run.
2. **What passing means.** Cloud-Sandbox ships public inputs for a
   SECOFS test case and no reference output to compare with. The choices
   are: the run completes and a modeller's sanity bounds hold; the output
   matches a reference a modeller supplies; or the run completes.

Already decided for it: the owning group is `secofs`; the acceptance is
automated first (CI's workload identity logs in and runs the check) and
then confirmed once by a modeller from the group; it serves modellers and
the operators who support them.

## Working on a specification

`/speckit-clarify` to settle open points, `/speckit-plan`,
`/speckit-tasks`, `/speckit-implement`, then `/speckit-converge`. One
feature branch per specification, `feature/<name>` from `develop`.
