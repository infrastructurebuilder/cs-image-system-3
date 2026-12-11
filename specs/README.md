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
| 1 | [001 A provider that stands alone (docker first)](001-standalone-docker-provider/spec.md) | ✅ | a plugin author; operators | the docker family's tests passing with only its declared dependencies installed | [complete 2026-11-21](#001-a-provider-that-stands-alone-docker-first) | nothing | `feature/001-standalone-docker-provider` | 151 | 0.1.11 | 2026-12-03 |
| 2 | [004 Kinds a plugin declares, not kinds it registers on import](004-kinds-in-metadata/spec.md) | ✅ | a plugin author; operators | every discovery order giving the same accepted plugins and registered kinds | [complete 2026-11-21](#004-kinds-a-plugin-declares-not-kinds-it-registers-on-import) | 001 | `feature/004-kinds-in-metadata` | 47 | 0.1.11 | 2026-12-03 |
| 3 | [005 The Google Cloud provider in a repository of its own](005-relocate-gcp-provider/spec.md) | ✅ | a plugin author; operators; an adopting team | the family's own repository passing its acceptance tests from a fresh clone, and this one passing without it | [complete 2026-11-21](#005-the-google-cloud-provider-in-a-repository-of-its-own) | nothing | `feature/005-prepare`, `feature/005-relocate-gcp-provider` | 82 | 0.1.12 | 2026-11-21 |
| 4 | [010 Every machine and every id recorded once, by an identity the system ships](010-posix-server-registry/spec.md) | ✅ | operators; an adopting team; a plugin author | a colliding id refused at validation across every identity, an undeclared id pooled and never drifting, and the core's registry tests passing with the Okta plugin absent | [merged 2026-11-23](#010-every-machine-and-every-id-recorded-once-by-an-identity-the-system-ships) | nothing | `feature/010-posix-server-registry` | 67 | 0.1.13.dev1 | 2026-12-03 |
| 5 | [008 The Okta identity plugin in a repository of its own](008-relocate-okta-plugin/spec.md) | ✅ | a plugin author; operators | the Okta plugin's own repository passing its acceptance tests from a fresh clone, and this one passing without it | [complete 2026-12-04](#008-the-okta-identity-plugin-in-a-repository-of-its-own) | 010 | `feature/008-relocate-okta-plugin` | 71 | 0.1.13.dev1 | 2026-12-03 |
| 6 | [013 Releases go to TestPyPI until 1.0](013-testpypi-until-1-0/spec.md) | ✅ | operators; an adopting team; a plugin author | a release proven in full and published to TestPyPI only, every consumer taking the system's packages from there and nothing else | [complete 2026-11-29](#013-releases-go-to-testpypi-until-10) | nothing | `feature/013-testpypi-until-1-0` | 93 | 0.1.13.dev1 | 2026-11-29 |
| 7 | [002 Fifteen minutes to a first dry run](002-first-dry-run/spec.md) | ✅ | an adopting team; operators new to the system | CI running the quickstart page's own commands on a clean machine, and a newcomer reaching a dry run in fifteen minutes | [merged 2026-11-28](#002-fifteen-minutes-to-a-first-dry-run) | 013 | `feature/002-first-dry-run` | 43 | 0.1.14.dev1 | 2026-12-03 |
| 8 | [003 Release gates that cannot report a pass they did not earn](003-currently-accurate-release-gates/spec.md) | ✅ | operators; those who install a release | a rehearsed release stopping when a required check did not run | [complete 2026-12-02](#003-release-gates-that-cannot-report-a-pass-they-did-not-earn) | nothing | `feature/003-currently-accurate-release-gates` | 59 | 0.1.15.dev1 | 2026-12-03 |
| 9 | [006 A runtime written by its qualified word works as its bare word does](006-qualified-runtime-type/spec.md) | ✅ | operators; an adopting team | a configuration written with qualified runtime words validating with no image-source refusal the bare words do not also give | [complete 2026-12-03](#006-a-runtime-written-by-its-qualified-word-works-as-its-bare-word-does) | nothing | `feature/006-qualified-runtime-type` | 60 | 0.1.15.dev1; Google Cloud 0.2.2 | 2026-12-03 |
| 10 | [007 The AWS provider family in a repository of its own](007-relocate-aws-provider/spec.md) | ✅ | a plugin author; operators; an adopting team | the AWS family's own repository passing its acceptance tests from a fresh clone, and this one passing without it | [complete 2026-12-09](#007-the-aws-provider-family-in-a-repository-of-its-own) | 005; 008 | `feature/007-relocate-aws-provider`, `feature/007-remove-aws-provider`, `feature/007-third-converge`, `feature/007-fourth-converge` | 121 | 0.1.18.dev1; 0.1.19.dev1 | 2026-12-10 |
| 11 | [009 Every builder written by its qualified word works as its bare word does](009-qualified-builder-words/spec.md) | ✅ | operators; an adopting team; a plugin author | the shared fixture with every builder word qualified emitting all of its files identical to the bare form's, and every root initialising | [complete 2026-12-03](#009-every-builder-written-by-its-qualified-word-works-as-its-bare-word-does) | 006 | `feature/009-qualified-builder-words` | 43 | 0.1.15.dev1; Google Cloud 0.2.2 | 2026-12-03 |
| 12 | [011 The engine declares its own plugin and modules, not the kit](011-engine-owns-its-entry-points/spec.md) | ✅ | a plugin author; operators; an adopting team | the kit installed alone declaring nothing outside itself, and every tree's take refreshing its bootstrap module with no hand edit | [complete 2026-11-29](#011-the-engine-declares-its-own-plugin-and-modules-not-the-kit) | nothing | `feature/011-engine-owns-its-entry-points` | 40 | 0.1.14.dev1 | 2026-11-29 |
| 13 | [012 A provider narrows its own fields with no type-check exception](012-narrowed-fields-without-ignores/spec.md) | ✅ | a plugin author; maintainers | one variable-override exception left, the description's, deferred (SC-001 as deferred), with the type check at zero errors and a plugin built against the published kit passing unchanged | [complete 2026-12-02](#012-a-provider-narrows-its-own-fields-with-no-type-check-exception) | nothing | `feature/012-narrowed-fields-without-ignores` | 44 | 0.1.15.dev1 | 2026-12-03 |
| 14 | [014 A retired Debian version installs from Debian's archive](014-debian-archive/spec.md) | ✅ | the operator who releases; an operator keeping an image on a retired Debian version; a configuration author | the reference configuration's full proof passing with its Debian 11 modification test run, and the release of 0.1.15.dev1 proceeding | [complete 2026-12-02](#014-a-retired-debian-version-installs-from-debians-archive) | nothing | `feature/014-debian-archive` | 33 | 0.1.15.dev1 | 2026-12-03 |
| 15 | [015 A release's walk waits until what it published can be installed](015-testpypi-race/spec.md) | ✅ | the operator who releases; whoever takes a release right after it is cut; CI on a release's own pushes | the next release's walk with no step done by hand: the take at its first try, every CI run on its pushes passing without a rerun (003's SC-008 met) | [complete 2026-12-02](#015-a-releases-walk-waits-until-what-it-published-can-be-installed) | nothing | `feature/015-testpypi-race` | 33 | 0.1.16.dev1 | 2026-12-03 |
| 16 | [016 Each provider's OpenTofu and state packages carry its provider's name](016-rename-package-consistently/spec.md) | ✅ | a plugin author; an adopting team; operators | the system's `aws` and `gcloud` extras installing `aws-runtime`, `aws-tofu-ebs-instance`, `aws-state` and `gcloud-runtime`, `gcloud-tofu`, `gcloud-state`, the reference taking it with its records unchanged | [complete 2026-12-04](#016-each-providers-opentofu-and-state-packages-carry-its-providers-name) | nothing | `feature/016-rename-package-consistently` | 40 | 0.1.17.dev1; Google Cloud 0.2.3 | 2026-12-04 |
| 17 | [017 GOALS.md states what the system is for, and nothing of how far it has got](017-goals-founding-requirements/spec.md) | ✅ | a plugin author; an adopting team; operators | `GOALS.md` holding its founding body, the operator's own text, with no statement of progress, every requirement's progress stated once in `docs/DESIGN.md` §1 or "Known limits", and the constitution (1.4.0) requiring each specification to name the `GOALS.md` requirement it advances | [complete 2026-12-09](#017-goalsmd-states-what-the-system-is-for-and-nothing-of-how-far-it-has-got) | nothing | `feature/017-goals-founding-requirements`, `feature/017-second-converge` | 28 | 0.1.18.dev1; 0.1.22.dev1 | 2026-12-10 |
| 18 | [018 The docker plugin registers storage, images and instances apart, and image work has a kind of its own](018-docker-plugin-by-concern/spec.md) | ✅ | a plugin author; operators and an adopting team | the installed docker plugin listing four registrations (`docker-runtime`, `docker-images`, `docker-instances`, `docker-storage`) with no image work left in its runtime, the goldens byte-identical, the former `tf-docker/...` words refused in one line, and the released AWS and Google Cloud families installing beside it unchanged | [complete 2026-12-10](#018-the-docker-plugin-registers-storage-images-and-instances-apart-and-image-work-has-a-kind-of-its-own) | 007 | `feature/018-docker-plugin-by-concern` | 62 | 0.1.22.dev1 | 2026-12-10 |
| 19 | [019 Encrypted values are opened and written by a maintained library, and print no warning](019-replace-age-with-pyrage/spec.md) | ✅ | operators; an adopting team; a plugin author | encrypting and decrypting with a fresh install printing no warning, every committed value opening as before and every new one opening with the `age` tool and with the release before, the goldens byte-identical, and the reference taking the release with `config-drift` exit 0 | [complete 2026-12-07](#019-encrypted-values-are-opened-and-written-by-a-maintained-library-and-print-no-warning) | nothing | `feature/019-replace-age-with-pyrage` | 35 | 0.1.20.dev1 | 2026-12-10 |
| 20 | [020 A refused identity never repeats the key it was given](020-identity-refusal-without-secret/spec.md) | ✅ | operators; an adopting team | every wrong form of `CSIS_CONFIG_IDENTITY` that holds a key (quotes, an `export` line, the wrong letter case) refused with no part of the key in what `decrypt`, a load or a load under `--verbose` prints, each refusal still naming the variable and its forms; an identity file's content given as the value opening what its path opens; and the reference taking the release with `config-drift` exit 0 | [complete 2026-12-09](#020-a-refused-identity-never-repeats-the-key-it-was-given) | nothing | `feature/020-identity-refusal-without-secret` | 35 | 0.1.21.dev1 | 2026-12-10 |
| 21 | [021 A test's copy of a fixture leaves a run's private output behind](021-fixture-copy-leaves-private-out/spec.md) | ✅ | developers and agents who run `just test`; the operator who releases; a provider author whose tests copy a fixture with the system's test kit | `just test` passing with a verbose load's dump left in the frozen fixture's `_private/` (on 2026-12-08 it failed one test and stopped a release's full proof), a test proving the test kit's copy holds no `_private/`, and the goldens byte-identical | [complete 2026-12-08](#021-a-tests-copy-of-a-fixture-leaves-a-runs-private-output-behind) | nothing | `feature/021-fixture-copy-leaves-private-out` | 25 | 0.1.22.dev1 | 2026-12-10 |
| 22 | [022 The guide's sentence on a gitignored tree is true, and the skip it describes is tested](022-ignored-tree-statement/spec.md) | ✅ | the operator and an adopting team, who read the operations guide to learn what a `--commit` run commits; developers and agents who read the engine's source | a search of the documents, READMEs, source and tests finding 0 claims that this repository or a fixture ignores a `generated/` tree (2 today), the guide's `--commit` section describing a gitignored tree truly, and a test that proves the skip of an ignored tree and is seen to fail without it | [complete 2026-12-08](#022-the-guides-sentence-on-a-gitignored-tree-is-true-and-the-skip-it-describes-is-tested) | nothing | `feature/022-ignored-tree-statement` | 28 | 0.1.22.dev1 | 2026-12-10 |
| 23 | [023 The Packer image builder is installed from its own releases, and this repository holds no copy of it](023-packer-plugin-leaves/spec.md) | ❌ | operators and an adopting team who install the system and bake through Packer; a plugin author, the Packer image builder's owner; the operator who releases; developers and agents who change the core | an install of the first system release after the move with the `packer` extra holding the plugin from its own releases (0.2.0 or later), a bare install's `validate` naming that extra, 0 sources of it left in this repository, the acceptance tests passing with 0 skipped, that release adding 0 releases of the plugin to the index, and the reference configuration's drift check exiting 0 | [complete 2026-12-11](#023-the-packer-image-builder-is-installed-from-its-own-releases-and-this-repository-holds-no-copy-of-it) | cs-image-system-packer-plugin's specification 001 | `feature/023-packer-plugin-leaves` | 50 | 0.1.23.dev1 | 2026-12-11 |

## The order, and what stands beside the specifications

The first seven rows are in the order they were built and merged. The
operator's order of 2026-11-21 for what was then unbuilt was 008 first,
then 003, then 007, with 006 and 002 between them; 002 was built first
among those left once 013 had settled how a release is installed, and
the rest follow that order. 009 waits for 006,
whose word handling it extends; 011 and 012 have no place in that order
yet. The numbers are the order of writing, not of building. 014 was written on 2026-12-02 to unblock the release of
0.1.15.dev1 (003's T046), whose full proof a Debian 11 modification test
refused; it is built next, before 007. 020 was written on 2026-12-07
from 019's open review: a refusal that printed the key it was given,
which 019 had kept as it was. 021 was written on 2026-12-08, after a
run's output left in the frozen fixture's `_private/` failed a test
twice and stopped the first full proof of 0.1.21.dev1; it needs nothing
first. 022 was written on 2026-12-08 from 021's converge run, which
found the operations guide's example of a gitignored tree false; it
needs nothing first.

Two families are released from repositories of their own and carry
their halves of 005, 008 and 013 there:
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud)
and
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta).
The Packer image builder left this repository with
[023](023-packer-plugin-leaves/spec.md) and is released from its own,
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin),
whose specification 001 is the other side of that move; this
repository's suite still bakes through it, and `just init` installs it
from TestPyPI.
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

## Where each spec stands

Each specification's latest state, then what led there and its
evidence, oldest first. The State column links to its entry here.

### [001 A provider that stands alone (docker first)](001-standalone-docker-provider/spec.md)

- complete 2026-11-21
  - merged 2026-11-18, released in 0.1.11
  - its last converge appended T144 to T150, all done ([tasks](001-standalone-docker-provider/tasks.md))
  - the converge run of 2026-12-03 appended T151, done
  - a second run of 2026-12-03 appended nothing

### [004 Kinds a plugin declares, not kinds it registers on import](004-kinds-in-metadata/spec.md)

- complete 2026-11-21
  - merged 2026-11-18, released in 0.1.11
  - its last converge appended T038 to T043, all done ([tasks](004-kinds-in-metadata/tasks.md))
  - the converge run of 2026-12-03 appended T044-T045, done
  - a second run of 2026-12-03 appended T046-T047, done
  - a third run of 2026-12-03 appended nothing: converged

### [005 The Google Cloud provider in a repository of its own](005-relocate-gcp-provider/spec.md)

- complete 2026-11-21
  - merged, released in 0.1.12, the family at 0.2.0 from its own repository
  - converged on the second run ([tasks](005-relocate-gcp-provider/tasks.md))

### [010 Every machine and every id recorded once, by an identity the system ships](010-posix-server-registry/spec.md)

- merged 2026-11-23
  - merged 2026-11-23 (`6bd23ee7`), released in 0.1.13.dev1 and taken by the reference (T046 recorded 2026-12-02)
  - open: T003 (a look at an enrolled machine) and T047 (the reference's applying run), the operator's ([tasks](010-posix-server-registry/tasks.md))
  - the converge run of 2026-12-03 appended T065-T067, done
  - a second run of 2026-12-03 appended nothing
  - 2026-12-09, the operator's word: T003 moved to the Okta repository's specification 003 (not done here, checked with that record); T047 waits on the reference's reset and takes the release the reference holds then ([tasks](010-posix-server-registry/tasks.md))

### [008 The Okta identity plugin in a repository of its own](008-relocate-okta-plugin/spec.md)

- complete 2026-12-04
  - merged 2026-11-23 (phases 1 to 3 inside 010's squash, 4 to 6 `770ef2d8`), carried by 0.1.13.dev1, the first release without the plugin (T057), which the reference took, and 0.1.14.dev1 after it, `config-drift` green each time (T058)
  - two converge runs (2026-11-30, 2026-12-01) appended T061 to T071, all done
  - **converged 2026-12-03** (a run with an independent review appended nothing)
  - the plugin repository refreshed to today's releases on its `develop` (`3ff1f29`), no plugin release owed
  - T059, the quickstart walked whole, done 2026-12-04 ([tasks](008-relocate-okta-plugin/tasks.md))

### [013 Releases go to TestPyPI until 1.0](013-testpypi-until-1-0/spec.md)

- complete 2026-11-29
  - merged 2026-11-24 (`509b8571`; the families' halves in their own repositories), released in 0.1.13.dev1 and taken by the reference
  - the runs between are in the records ([tasks](013-testpypi-until-1-0/tasks.md))
  - Its eleventh converge (2026-11-27) appended T093, done and merged 2026-11-28 (`a6da9a2d`)
  - **closed by the operator 2026-11-28** ("close spec 013"): what it was for is in force (a release asked for PyPI is refused in all three repositories, and each tag's push publishes to TestPyPI alone), and the converge runs stop
  - 93 of 93 tasks closed
  - **Complete 2026-11-29**: 0.1.14.dev1 passed every run it started and the reference took it with its drift check green, which was all that remained
  - A twelfth converge, at the operator's word after the release (2026-11-29), appended nothing

### [002 Fifteen minutes to a first dry run](002-first-dry-run/spec.md)

- merged 2026-11-28
  - merged 2026-11-26 (`e6226c44`), the full proof passed
  - converged 2026-11-25, before the merge
  - its converge of 2026-11-28 (with one independent review) found the page, its runner and both workflows' jobs in place and seven smaller gaps, appended as T036 to T042 and done the same day (branch `feature/converge-002-phase-8`), T042 dropped by the operator
  - merged 2026-11-28 (`657178dd`)
  - released in 0.1.14.dev1 2026-11-29, every run it started green, and taken by the reference the same day, its drift check green
  - 41 of 42 tasks closed, open: SC-002's walk ([tasks](002-first-dry-run/tasks.md))
  - the converge run of 2026-12-03 appended T043, done
  - a second run of 2026-12-03 appended nothing

### [003 Release gates that cannot report a pass they did not earn](003-currently-accurate-release-gates/spec.md)

- complete 2026-12-02
  - merged (`0022f0d6`), released in 0.1.15.dev1 with `--full`, every run passed, the reference took it
  - the converge run's ten tasks done
  - SC-007 amended
  - SC-008 not met at 0.1.15.dev1 (TestPyPI's page lag), **met at 0.1.16.dev1** after spec 015
  - the converge run of 2026-12-03 appended T057, done
  - a second run of 2026-12-03 appended T058-T059, done
  - a third run of 2026-12-03 appended nothing: converged
  - [tasks](003-currently-accurate-release-gates/tasks.md)

### [006 A runtime written by its qualified word works as its bare word does](006-qualified-runtime-type/spec.md)

- complete 2026-12-03
  - merged (`0d26aee8`), released in 0.1.15.dev1 and taken by the reference, `config-drift` current
  - the Google Cloud family's whole run with the qualified words carried by its 0.2.2
  - the converge run of 2026-12-03 appended T059, done
  - a second run of 2026-12-03 appended T060, done
  - a third run of 2026-12-03 appended nothing: converged
  - [tasks](006-qualified-runtime-type/tasks.md), 60 of 60
  - its branch, `feature/006-qualified-runtime-type`, kept (moved from the table's Branch cell, 2026-12-11)

### [007 The AWS provider family in a repository of its own](007-relocate-aws-provider/spec.md)

- complete 2026-12-09
  - first planned 2026-11-21 ([plan](007-relocate-aws-provider/plan.md))
  - re-planned 2026-12-05
  - Tasks ready 2026-12-05
  - phase 1 merged `4d51f5dc` and released in 0.1.18.dev1 with `--full`
  - phase 3 merged 2026-12-06 (`2e147543`, T083), released in 0.1.19.dev1 with `--full`, every run green (T084), taken by the reference with `config-drift` exit 0 (T086)
  - the AWS identity moved to the family's repository (T087)
  - the Okta plugin's instance suite on the family's published stubs (T088)
  - the first converge run, 2026-12-06, by an independent reader, appended T093 to T100, all done
  - the quickstart walked to its end (T082, T086)
  - SC-004's third release, the Google Cloud family's 0.2.4, carries the last links (T085)
  - complete 2026-12-07 (100 of 100 tasks): the AWS family built, tested and released from its own repository (0.2.0), and this one passing without it
  - the second converge run, 2026-12-07, by an independent reader, found the core ask holding and appended T101 to T110 (the fixture's `aws-cli` entry and AWS image-source blocks, two proofs in the AWS family's repository, statements made false in four repositories, cases defined twice; none needs a release), done as below
  - T101 to T110 done in four repositories and merged, CI green on each: here `fdc996e3`, the AWS family's `88e9881`, the Google Cloud family's `fcc1772`, the reference's `develop` `7f3b14b`
  - complete, 2026-12-07: the definition of done shown again after the second converge round (the record "Done, second round")
  - the third converge run, 2026-12-08, by an independent reader, found the core ask holding and appended T111 to T115, so the definition of done waits on them: a test of the edge cases asserting prose (Constitution IX), the AWS family's own gate no longer reaching the high end of its ranges (FR-002), and three statements and leftover test data
  - none needs a release
  - [tasks](007-relocate-aws-provider/tasks.md)
  - T111 to T115 done on branches in three repositories (here `feature/007-third-converge`, the AWS family's `feature/007-t112`, the Google Cloud family's `feature/007-t113`), each `just test` passing, committed and pushed on those branches on the operator's word ("commit and push 007's branches")
  - the AWS family's release now upgrades its lock before its `full-test` (the operator's decision)
  - in progress (115 of 115 tasks) 2026-12-08: the merges and the definition of done wait for the operator's word
  - merged 2026-12-08: T111 to T115 merged in three repositories, CI green on each: here `5c773f0d`, the AWS family's `421c419`, the Google Cloud family's `236d963` (the record "T111-T115 merged"); `feature/007-third-converge` kept
  - complete 2026-12-09: the definition of done shown a third time (the record "Done, third round"), 115 of 115 tasks
  - the fourth converge run, 2026-12-09, by an independent reader, found the core ask holding and appended T116 to T121 ([tasks](007-relocate-aws-provider/tasks.md)), so the definition of done waits on them: the AWS starters' branches of the starter workflow's cases proven nowhere since phase 3 (FR-008, SC-005), the AWS family's release tests asserting the script's sentences (Constitution IX), ten Google Cloud family docstrings placing AWS cases here, a wrong test path in the AWS family's README and the "every provider" sentences here (Constitution X), and a test check T112 left matching nothing; the tasks are on `feature/007-fourth-converge`
  - in progress (115 of 121 tasks) 2026-12-09
  - T116 to T121 done on branches in three repositories, each named `feature/007-fourth-converge` (the AWS family's `f61bc9e`, the Google Cloud family's `704e9b2`, and here), each `just test` passing, committed and pushed on those branches on the operator's word; the merges and the definition of done wait for the operator's word
  - in progress (121 of 121 tasks) 2026-12-09
  - T116 to T121 merged in three repositories, CI green on each: here `310d72e7` (CI from scratch still running when this was written), the AWS family's `f75de71`, the Google Cloud family's `902237f` (the record "T116-T121 merged"); `feature/007-fourth-converge` kept in each; the definition of done not yet shown again since them
  - merged 2026-12-09
  - complete 2026-12-09: the definition of done shown a fourth time (the record "Done, fourth round"), 121 of 121 tasks; CI from scratch at `310d72e7` passed, every job
  - the fifth converge run, 2026-12-10, by an independent reader across this repository and the AWS and Google Cloud families', on the operator's word that it consider behaviour only and no wording, appended nothing: **converged** (it traced the AWS family's manifests, CI, release and low-end legs, spec 018's two test changes there and the kit's forwarding against AWS's own overrides, the core without the family, the starters layering the published family over this checkout's SDK, the extras' edge cases, the Okta plugin's suite on the family's stubs, and the reference's take)
  - it needed 005 and 008, both complete; its branches: `feature/007-relocate-aws-provider` for phase 1, `feature/007-remove-aws-provider` for phase 3, `feature/007-third-converge` and `feature/007-fourth-converge` for the third and fourth converge runs' tasks; 0.1.18.dev1 carried phase 1 and 0.1.19.dev1 phase 3 (moved from the table's cells, 2026-12-11)

### [009 Every builder written by its qualified word works as its bare word does](009-qualified-builder-words/spec.md)

- complete 2026-12-03
  - merged (`d6d99765`), released in 0.1.15.dev1 and taken by the reference, `config-drift` current
  - the Google Cloud family's run with all four words qualified carried by its 0.2.2
  - **converged 2026-12-03** (a run with an independent review appended nothing)
  - [tasks](009-qualified-builder-words/tasks.md), 43 of 43
  - it needed 006, merged 2026-11-30; its branch, `feature/009-qualified-builder-words`, kept (moved from the table's cells, 2026-12-11)

### [011 The engine declares its own plugin and modules, not the kit](011-engine-owns-its-entry-points/spec.md)

- complete 2026-11-29
  - merged 2026-11-29 (`be8720a8`), converged the same day after its run's four tasks (T037 to T040) were done, and again on its second run, which appended nothing, released in 0.1.14.dev1 proven in full with every run green, and taken by the reference, three module stamps refreshed and its drift check green
  - 40 of 40 tasks closed ([tasks](011-engine-owns-its-entry-points/tasks.md))

### [012 A provider narrows its own fields with no type-check exception](012-narrowed-fields-without-ignores/spec.md)

- complete 2026-12-02
  - merged 2026-11-29 (`70796cd8`), converged the same day after its run's five tasks were done, released in 0.1.15.dev1 and taken by the reference, `config-drift` current
  - the converge run of 2026-12-03 appended T043, done
  - a second run of 2026-12-03 appended T044, done
  - a third run of 2026-12-03 appended nothing: converged
  - [tasks](012-narrowed-fields-without-ignores/tasks.md), 44 of 44
  - its branch, `feature/012-narrowed-fields-without-ignores`, kept (moved from the table's Branch cell, 2026-12-11)

### [014 A retired Debian version installs from Debian's archive](014-debian-archive/spec.md)

- complete 2026-12-02
  - merged (`8e0c9f6a`), released in 0.1.15.dev1, its full proof passing every modification test, Debian 11's among them
  - the converge run's four tasks done
  - Debian 8 left out
  - the converge run of 2026-12-03 appended T032, done
  - a second run of 2026-12-03 appended T033, done
  - a third run of 2026-12-03 appended nothing: converged
  - [tasks](014-debian-archive/tasks.md)

### [015 A release's walk waits until what it published can be installed](015-testpypi-race/spec.md)

- complete 2026-12-02
  - merged (`24e7dc14`), released in 0.1.16.dev1, whose walk needed no step by hand (003's SC-008 met)
  - the second converge run appended T032-T033 (two document corrections), done
  - **converged 2026-12-03** (a run with an independent review appended nothing)
  - [tasks](015-testpypi-race/tasks.md), 33 of 33

### [016 Each provider's OpenTofu and state packages carry its provider's name](016-rename-package-consistently/spec.md)

- complete 2026-12-04
  - tasks ready 2026-12-03 ([tasks](016-rename-package-consistently/tasks.md), 40), planned the same day, clarified the same day (four questions), widened the same day to the AWS family's two packages and the contract's two stale statements ([spec](016-rename-package-consistently/spec.md))
  - merged (`ed7a1e2e`), released in 0.1.17.dev1 (the Google Cloud half in its 0.2.3) and taken by the reference, `config-drift` current, converged
  - the Okta, reference and Google Cloud follow-ups done
  - [tasks](016-rename-package-consistently/tasks.md), 40 of 40

### [017 GOALS.md states what the system is for, and nothing of how far it has got](017-goals-founding-requirements/spec.md)

- complete 2026-12-09
  - tasks ready 2026-12-04 (19), planned, clarified and drafted the same day
  - the first converge run appended T020-T021, done
  - complete 2026-12-04, merged (`d9d37dbe`), `GOALS.md` the founding body only, `docs/DESIGN.md` §1 sixteen rows, the constitution at 1.4.0
  - no release applies
  - the second converge run, 2026-12-07, by an independent reader, appended T022 to T028, so the definition of done waits on them
  - T022 is the operator's decision on the amendment of `GOALS.md`'s body after the merge (`62ab31ba`), T023 and T024 follow from it, T025 to T028 are the quickstart's boxes and wording
  - in progress (21 of 28 tasks) 2026-12-07
  - T022's decision (a), the operator's of 2026-12-07; the constitution's PATCH to 1.4.1, the operator's word of 2026-12-09
  - T022 to T028 done 2026-12-09 on `feature/017-second-converge`, not merged: the four statements say the body is the operator's own text, the constitution at 1.4.1, §1's rows widened and corrected, six citations corrected, the quickstart's boxes 2 and 4 at v2
  - in progress (28 of 28 tasks) 2026-12-09
  - T022 to T028 merged: `develop` `56a74f15`, the branch's CI green (CI and CI from scratch on `develop` still running when this was written; the record "T022-T028 merged"); `feature/017-second-converge` kept; the definition of done not yet shown again since them
  - merged 2026-12-09
  - complete 2026-12-09: the definition of done shown a second time (the record "Done, second round"), 28 of 28 tasks; CI and CI from scratch at `56a74f15` passed, every job; no release for this round, the record says why
  - the converge run of 2026-12-10, by an independent reader held to the spec's own requirements and the files its commits changed, appended nothing: converged
  - [tasks](017-goals-founding-requirements/tasks.md)
  - it needed nothing, and was built after 016's merge; `feature/017-second-converge` carried the second converge's tasks (moved from the table's cells, 2026-12-11)
  - first carried by 0.1.18.dev1 (the first round, `d9d37dbe`) and 0.1.22.dev1 (the second, `56a74f15`): the earliest tags containing each (found 2026-12-11, when the Released in cell was filled)

### [018 The docker plugin registers storage, images and instances apart, and image work has a kind of its own](018-docker-plugin-by-concern/spec.md)

- complete 2026-12-10
  - drafted 2026-12-06, its four questions answered the same day ([spec](018-docker-plugin-by-concern/spec.md)); its branch made that day
  - the branch brought up to `develop` 2026-12-09 (`d70a1e37`, `develop`'s README taken)
  - clarified 2026-12-09, three more questions answered ([spec](018-docker-plugin-by-concern/spec.md), Clarifications): a bake's build-container questions stay runtime questions, answered in the instances part; the parts' import rule is checked once at the merge, with no permanent test; the kit's runtime base forwards image questions to the image provider, so callers need not change
  - planned the same day ([plan](018-docker-plugin-by-concern/plan.md)): the contract's image-provider kind (0.5.8) and the kit's provider base and forwarding (0.2.11); the docker plugin one package of four parts, each its own entry point and namespace
  - its decisions D1 to D10 taken the same day, asked one at a time: the defaults, except D6 (each part lists its own for the inventory and the runtime joins them; the spec's US1 scenario 2 and Key Entities noted); the budget may grow past its ranges, on the operator's word, each growth's reason written
  - its tasks written the same day ([tasks](018-docker-plugin-by-concern/tasks.md)): 51, by user story (US1 13, US2 4, US3 6), the tests first in each; the release (`--full`), its take, the families' check and the AWS family's stale guard each on the operator's word
  - analysed the same day (`/speckit-analyze`: 3 critical, 2 medium, 7 low), and all twelve remedies applied on the operator's word ([tasks](018-docker-plugin-by-concern/tasks.md), Records, "Analysis fixes"): among them, a provider is usable only from the distribution that registers its runtime type (Constitution VI), and each class-level image answer is settled by itself; still 51 tasks
  - tasks ready 2026-12-09
  - implemented 2026-12-09 on its branch, uncommitted, T001 to T040 ([tasks](018-docker-plugin-by-concern/tasks.md), Records): Phases 4 to 6's tasks in isolated lanes of an ultracode workflow, then reviewed; the Terraform line moved 0.2.7 -> 0.2.8 on the operator's word (a corrected README changed hashicorp-utils' wheel); `just test` 2,895 passed with every isolated run, `just full-test` 12 legs passed; the quickstart's steps 1 to 6 walked
  - its first converge run 2026-12-09, read by me on the operator's word, appended T052 (the dated notes on the Terraform line's move), done
  - in progress (43 of 52 tasks) 2026-12-09
  - merged 2026-12-09, squash `38ef1755` on `develop`, the branch kept; `develop`'s CI and CI from scratch passed on it (T046); 46 of 52 tasks done, the release, its take, the families and the AWS family's guard to come
  - released in 0.1.22.dev1 2026-12-10 (`--full`; the contract 0.5.8, the kit 0.2.11, the Terraform line 0.2.8), every run it started passed (T047)
  - taken by the reference the same day (`360e75b`, record `2dccf48`), `config-drift` exit 0, `release-watch` exit 0 with six verdicts good (T048)
  - the AWS family's guard corrected to the plugin's new names, merged there as `9338200` (T050)
  - the families against the release (T049): the Google Cloud family passed unchanged; one AWS family test asked the kit's image-name defaults with no runtime and failed, and on the operator's word it was changed there (`3638072`), passing at both ends of its kit range; the spec's FR-012 and SC-005 carry the note
  - the definition of done shown (T051), 52 of 52 tasks
  - the second converge run 2026-12-10, by an independent reader, appended T053 (F1: a second distribution registering a `docker` runtime leaves docker's provider refused; accepted by the operator, the README and D7 say so, the fix waits in REMINDERS.md), done the same day: the converge condition met, 53 of 53 tasks
  - complete 2026-12-10
  - the third converge run 2026-12-10, by an independent reader, appended T054 (a code comment in the docker plugin's `images/packer_source.py` still says the runtime declares `vendor_image_keys`; the image provider does since 018; wording only) ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 9)
  - in progress (53 of 54 tasks) 2026-12-10
  - T054 done the same day (the comment now says the image provider declares the key; `just test` passed): the converge condition met, 54 of 54 tasks
  - complete 2026-12-10 (`0e271f57` on `develop`)
  - the fourth converge run 2026-12-10, by an independent reader, appended T055 and T056, both wording only ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 10): two docstrings in the kit's `image_sources.py` still say the runtime class answers the catalog (the image provider's class does for docker; the kit's wheel changes, so its line moves to 0.2.12 on the operator's word), and `discover()`'s collision list in `loader.py` and the guide's lack the exception for an image provider's own blocks
  - in progress (54 of 56 tasks) 2026-12-10
  - T055 and T056 done the same day, the kit moved 0.2.11 -> 0.2.12 on the operator's word (`just test` passed): the converge condition met, 56 of 56 tasks; the next release carries the kit 0.2.12
  - complete 2026-12-10 (`2fd66f49` on `develop`)
  - the fifth converge run 2026-12-10, by an independent reader, found T055 and T056's corrections accurate and appended T057 and T058, both wording only ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 11): `merge_entries`'s docstring in the kit lacks the same collision exception (the kit's 0.2.12 is unpublished: no further bump), and the contract's `image_sources.py` comment says the runtime class names `image_source_package` (the contract is published: a bump to 0.5.9 on the operator's word)
  - in progress (56 of 58 tasks) 2026-12-10
  - T057 and T058 done the same day, the contract moved 0.5.8 -> 0.5.9 on the operator's word (`just test` passed): the converge condition met, 58 of 58 tasks; the next release carries the contract 0.5.9 and the kit 0.2.12
  - complete 2026-12-10 (`536bb9f6` on `develop`)
  - the sixth converge run 2026-12-10, by an independent reader, found the code, T057-T058's corrections and the contract's 0.5.9 bump accurate and complete, and appended T059, wording only in a record ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 12): the T058 record names contract floors `>=0.5.8` that do not exist (the dependents declare `>=0.5,<0.6`)
  - in progress (58 of 59 tasks) 2026-12-10
  - T059 done the same day (the record corrected): the converge condition met, 59 of 59 tasks
  - complete 2026-12-10 (`3914399c` on `develop`)
  - the seventh converge run 2026-12-10, by an independent reader, found the code, T054-T059's corrections and every record true, and appended T060, wording only ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 13): the kit runtime base's comment on `image_source_package` calls it the package that ships the runtime's part, but docker's runtime leaves it None and its image provider names the package (the kit's 0.2.12 is unpublished: no further bump)
  - in progress (59 of 60 tasks) 2026-12-10
  - the eighth converge run 2026-12-10, with T060 still open, by an independent reader, found the code true to the spec and appended T061 and T062, both wording only ([tasks](018-docker-plugin-by-concern/tasks.md), Phase 14): a docker test's name says the runtime declares the vendor image key (its body reads the image provider's), and 018's design contract lists two `None` defaults among the refusals
  - in progress (59 of 62 tasks) 2026-12-10
  - T060, T061 and T062 done the same day (`just test` passed; no version moved): the converge condition met, 62 of 62 tasks
  - the ninth converge run 2026-12-10, by an independent reader, on the operator's word that it consider behaviour only and no wording at all, appended nothing: **converged** (it traced the forwarding, the kit's defaults, the joined inventory, `image_class_for` and its readers, discovery's provider rules, `load_failures`, the configuration words, the double and both ends of the kit range)
  - it needed 007's phase 3 merged, because it changes the test double and the core fixture (moved from the table's Needs first cell, 2026-12-11)

### [019 Encrypted values are opened and written by a maintained library, and print no warning](019-replace-age-with-pyrage/spec.md)

- complete 2026-12-07
  - Drafted the same day, its one question answered: two of the three `bin/` scripts retired, `gen_age.sh` carried ([spec](019-replace-age-with-pyrage/spec.md))
  - Planned the same day ([plan](019-replace-age-with-pyrage/plan.md)): the kit's four encryption functions on `pyrage`, its errors turned into today's `ValueError`s, armored values refused as today
  - `no-build-package` proves the prebuilt package in every `just init`
  - `pyrage-stubs` for the type check
  - the kit 0.2.8 to 0.2.9
  - seven decisions with defaults
  - Tasks ready the same day: 29 tasks
  - the operator took every decision's default and had SC-005 reworded
  - quickstart steps 1 to 6 walked
  - `just test` 2,776 passed with no warning, `just full-test` passed
  - merged to `develop` (`4fdbd1e9`), its CI and CI from scratch passed
  - the first converge run appended six tasks (T030-T035), four done, T030 after the release, T031 (the operator chose a one-line change to the AWS family's and the Okta plugin's dev group, an exception in FR-010) merged to their `develop`, its lint on the kit 0.2.9 passed at T028
  - released in 0.1.20.dev1 (the kit 0.2.9), taken by the reference with `config-drift` exit 0
  - the three families pass `just test` on the kit 0.2.9 (T028)
  - the published release encrypts and decrypts with no warning (T030)
  - the converge run of 2026-12-10, by an independent reader held to the spec's own requirements and the files its commits changed, appended nothing: converged
  - [tasks](019-replace-age-with-pyrage/tasks.md), 35 of 35 tasks, the definition of done met at T029
  - its branch, `feature/019-replace-age-with-pyrage`, pushed and kept after the merge (moved from the table's Branch cell, 2026-12-11)

### [020 A refused identity never repeats the key it was given](020-identity-refusal-without-secret/spec.md)

- complete 2026-12-09
  - Drafted 2026-12-07 from 019's open review, item (d), its one question answered: an identity file's content given as the value is accepted as a fourth form (FR-004) ([spec](020-identity-refusal-without-secret/spec.md))
  - Planned the same day ([plan](020-identity-refusal-without-secret/plan.md)): the kit's identity reader reads the value in a fixed order, names a refused value only when it reads as a path, and reads a value of more than one line as an identity file's content
  - the app shows no local variables in a traceback
  - the kit 0.2.9 to 0.2.10
  - the operator took the defaults of its five decisions
  - tasks ready, 2026-12-07 ([tasks](020-identity-refusal-without-secret/tasks.md), 27 tasks: the reader's and the command line's tests written first and seen to fail, the reader, the app's traceback setting, the fourth form, the documents, the kit 0.2.10, the proof, then the operator's steps)
  - committed on its branch (`a49e3461`) and pushed, its CI passed on all six jobs
  - `just test` 2,823 passed and `just full-test` passed, 12 legs, on the final code
  - one converge run with an independent reader appended T028 to T035, all done (the converge condition met)
  - squash-merged into `develop` as `b73fbc68` (2026-12-07), `develop`'s CI and CI from scratch passed on it
  - released in 0.1.21.dev1 (2026-12-08, `--full`, the kit 0.2.10) and taken by the reference the same day (`49eae3d`, record `135c13d`), `config-drift` exit 0, `release-watch` exit 0 with every verdict good
  - The families' walk (T026) accepted as CI runs it, on the operator's word: each family passes its `just test` on the kit 0.2.10 with no change of its own
  - the converge run of 2026-12-10, by an independent reader held to the spec's own requirements and the files its commits changed, appended nothing: converged
  - [tasks](020-identity-refusal-without-secret/tasks.md), 35 of 35 tasks, the definition of done met at T027
  - its branch, `feature/020-identity-refusal-without-secret`, pushed and kept after the merge (moved from the table's Branch cell, 2026-12-11)

### [021 A test's copy of a fixture leaves a run's private output behind](021-fixture-copy-leaves-private-out/spec.md)

- complete 2026-12-08
  - Specified, clarified, planned and given its tasks the same day ([plan](021-fixture-copy-leaves-private-out/plan.md), [spec](021-fixture-copy-leaves-private-out/spec.md))
  - The test kit's copy leaves out the engine's dry-run list (`_private`, the provider cache among them) plus `meta-state` and the state files, at any depth
  - `just test` passes with a verbose load's dump left in the frozen fixture's `_private/`
  - Converge's one run appended six tasks about comments and records, all done
  - `just test` and `just full-test` (12 legs) passed on the final code
  - the goldens unchanged
  - the branch's CI passed on every job
  - squash-merged into `develop` as `0083b77d`, `develop`'s CI and CI from scratch passed on it
  - no release of its own (Clarification "A"): the next system release carries it to the families, whose committed fixtures hold none of the newly left-out names
  - the converge run of 2026-12-10, by an independent reader held to the spec's own requirements and the files its commits changed, appended nothing: converged
  - [tasks](021-fixture-copy-leaves-private-out/tasks.md), 25 of 25 tasks, the definition of done met at T019
  - its branch, `feature/021-fixture-copy-leaves-private-out`, pushed and kept after the merge (moved from the table's Branch cell, 2026-12-11)
  - first carried by 0.1.22.dev1, the earliest tag containing `0083b77d` (found 2026-12-11, when the Released in cell was filled)

### [022 The guide's sentence on a gitignored tree is true, and the skip it describes is tested](022-ignored-tree-statement/spec.md)

- complete 2026-12-08
  - Specified, clarified, planned and given its tasks the same day ([plan](022-ignored-tree-statement/plan.md), [spec](022-ignored-tree-statement/spec.md))
  - D1 to D3 at their defaults
  - The guide's `--commit` paragraph and the engine's comment are true and the search finds 0 false claims (2 before)
  - four cases prove the skip and fail without it
  - case 4 found that a `--commit` run failed on a tree holding nothing git knows, and on the operator's answer (Q4) the commit now names only the trees git knows
  - the system package's README corrected where it said a gitignored tree leaves `meta_state_commit` null
  - Converge's one run appended eight tasks, all done
  - `just test` and `just full-test` (12 legs) passed on the final code, the goldens unchanged
  - the branch's CI passed on every job
  - squash-merged into `develop` as `be2325ae`, `develop`'s CI and CI from scratch passed on it
  - no release of its own (Clarification "A"): the next system release carries it, the fix of Q4 with it, to the families
  - the converge run of 2026-12-10, by an independent reader held to the spec's own requirements and the files its commits changed, appended nothing: converged
  - [tasks](022-ignored-tree-statement/tasks.md), 28 of 28 tasks, the definition of done met at T019
  - its branch, `feature/022-ignored-tree-statement`, pushed and kept after the merge (moved from the table's Branch cell, 2026-12-11)
  - first carried by 0.1.22.dev1, the earliest tag containing `be2325ae` (found 2026-12-11, when the Released in cell was filled)

### [023 The Packer image builder is installed from its own releases, and this repository holds no copy of it](023-packer-plugin-leaves/spec.md)

- complete 2026-12-11
  - drafted 2026-12-10
  - the operator's words: "the packer plugin leaving cs-image-system-3"; the other half of the move whose first half is [the plugin's own repository's specification 001](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/tree/develop/specs/001-relocate-packer-plugin), complete 2026-12-10 with 0.2.0 published
  - its two questions answered the same day ("1:b 2:a"): the plugin is installed through a `packer` extra (and `all`), a bare install carrying no image builder; this repository's suite keeps baking through Packer, with the plugin from the index by its range
  - `/speckit-clarify` the same day asked one more ("A"): the `docker` extra does not bring the Packer image builder; a docker tree that bakes installs `[docker,packer]`
  - clarified 2026-12-10
  - `/speckit-plan` the same day ([plan](023-packer-plugin-leaves/plan.md), [research](023-packer-plugin-leaves/research.md) R1-R11): the branch made from `develop` at `cb776580`; six decisions D1-D6, each asked on its own 2026-12-11 and each default taken; the release named, `0.1.23.dev1` with the full proof (D5)
  - planned 2026-12-10
  - it needs the plugin's own repository's specification 001, complete 2026-12-10 with 0.2.0 published; its branch, made from `develop`, is not pushed yet (moved from the table's cells, 2026-12-11)
  - its six decisions asked 2026-12-11, each default taken (D1-D6, the records of [tasks](023-packer-plugin-leaves/tasks.md))
  - `/speckit-tasks` 2026-12-11: 48 tasks ([tasks](023-packer-plugin-leaves/tasks.md)); writing them found that `isolated-run` would refuse the plugin installed from the index as an undeclared distribution of this repository, added to research R5 and the release contract and covered by T009-T010
  - `/speckit-analyze` 2026-12-11 with an independent reader and a refuter: 22 findings (one critical: statements made false missing from the plan; three high: a `full-test` leg that would fail after the release, a check that could not print 0, tests no task touched); A18 refuted; the remedies applied the same day on the operator's word, A8's order assertions kept as behaviour; applying them found the workspace holds 15 packages, not 16; still 48 tasks
  - a second `/speckit-analyze` the same day, again with an independent reader and a refuter: 29 findings, five refuted; one critical (more statements made false: `docs/DESCRIPTION.md`, the operations guide's list of families released elsewhere, two test docstrings, and `docs/DESIGN.md` §1's progress record) and two high (a documentation test counting 15 packages; quickstart step 6's bare-install check, which would name the `docker` extra, not `packer`); the remedies applied on the operator's word ("apply the remedies for 023"), T001 now two commits so the index's table fix is its own; still 48 tasks
  - a third `/speckit-analyze` the same day, again with an independent reader and a refuter: 15 findings, three refuted; one critical (more statements made false: `docs/WRITING_A_PROVIDER.md`, `docs/DESCRIPTION.md:235-241`, `docs/PLUGINS.md`, `README.md`'s **bare** mark, the docker plugin's README and four docstrings) and one high (T001 could not switch to `develop` with row 24 in the working tree); none of them brought in by the second round's remedies; the remedies applied on the operator's word ("apply the remedies for 023"); still 48 tasks
  - tasks ready 2026-12-11
  - `/speckit-implement` 2026-12-11 in the worktree `.claude/worktrees/023` (the plan committed `77737514` and the branch pushed first): T001-T036 done, each recorded in [tasks](023-packer-plugin-leaves/tasks.md); the first `just test` refused the kit's and the terraform libraries' READMEs changed under published versions, so the operator's "bump the two SDK lines" moved the kit to 0.2.13 and the terraform libraries to 0.2.9; then `just test` and `just full-test` (12 legs) passed
  - `/speckit-converge` 2026-12-11 with two independent readers and a refuter: the requirements reader found nothing over 43 keys; the statements reader found two statements the move made false, both upheld, appended as T049-T050 and done; `just test`, `just full-test` and the quickstart walk ran again and passed
  - in progress (40 of 50 tasks) 2026-12-11
  - committed `295d663b` and the branch pushed; its CI passed on every job; squash-merged into `develop` 2026-12-11 as `f235adf2`, the branch kept; `develop`'s CI and CI from scratch passed on it
  - the reference configuration's `extras` recipe taken from the skeleton (cs-image-system-testconfig `c92e6c1`); released in 0.1.23.dev1 (`80aaac33`, tag `v0.1.23.dev1`, the plugin pinned `==0.2.0` there and its range back in `e855b735`), with the kit at 0.2.13 and the terraform libraries at 0.2.9; taken by the reference (`1be5c09`), every run the release started passed, its drift check among them; quickstart step 6 walked
