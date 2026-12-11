# SPDX-FileCopyrightText: 2026 Mykel Alvis <mykelalvis@infrastructurebuilder.org>
#
# SPDX-License-Identifier: Apache-2.0

# cs-image-system -- the Justfile is the single entry point for the build
# lifecycle. The five contract targets come first, in lifecycle order (bare
# `just` lists them so): init -> build -> test -> full-test -> release.
# Everything after them is the DEVELOPER's: the bar's parts, the golden, the
# release, and `just cli ...` against the reference configuration for the
# system's own live proofs. The cycle recipes (the cloud cycle, the CI login
# proof, the OPA client) live in a configuration repository's own Justfile,
# which the release ships; a team runs them from its own repository.

# Bare `just` lists the recipes in file order: the contract first
[private]
default:
	@just --list --unsorted

# ------------------------------------------------------------- the contract

# The REFERENCE configuration is its own repository, checked out beside this one by
# default; CSIS_CONFIG_ROOT overrides. The tests never read it -- they own the frozen fixture
# under tests/fixtures/config/ -- so `just test` needs no live configuration at all; every
# recipe that drives one depends on config-guard. It stands alone: its own
# Justfile drives its cycles; the recipes here read it for the system's own proofs.
config_root := env("CSIS_CONFIG_ROOT", justfile_directory() + "/../cs-image-system-testconfig")
# the reference declares the Google Cloud and AWS families, which this venv does not hold: they are layered
# in from the index for each command (scripts/with-released-families)
live_cli := "uv run --no-sync python scripts/with-released-families cs-image-system --root-dir " + quote(config_root)
# The branch a release is cut on: ONE branch, named here, never a walk or feature branch. `main`:
# develop is where work is done and main is where releases live. Before a release main takes
# develop by fast-forward; the release commit and the tag land on main; develop takes main back
# by fast-forward. A failed release leaves its evidence on main alone. A maintenance branch
# `release/<major.minor>` is also accepted, for an old version's fix cut while develop is past
# it; the develop-is-an-ancestor check applies to main alone.
release_branch := "main"
# Provider plugin cache: a provider downloaded once is reused by every `tofu init`; with a root's
# kept .terraform.lock.hcl the init needs no network at all. The cache is not safe under concurrent
# `init`, so one tofu process runs at a time by construction: every invocation that may
# EXECUTE tofu passes `--locked`, which holds .tofu-plugin-cache/.lock and refuses a
# second holder with exit 75. A dry run starts tofu only to format, init without a backend and validate
# each root, and applies nothing; the suite's one real-tofu
# test uses a private cache and never contends.
export TF_PLUGIN_CACHE_DIR := justfile_directory() / ".tofu-plugin-cache"

# One-time setup: the toolchain and every workspace package (idempotent). Every extra but
# `gcloud`, `okta`, `aws` and `all`: the Google Cloud family, the Okta plugin and the AWS family
# are released from their own repositories, and this repository's tests pass without them
# (specs 005, 008 and 007)
init:
	@uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all
	@mkdir -p "$TF_PLUGIN_CACHE_DIR"
	@just hooks

# Package every workspace member (sdist + wheel) under dist/; no tests
build:
	@uv build --all-packages

# The fast suite, every check blocking: lint (ruff), type-check (pyright), the
# unit tests (the golden emission included), the core's own suite with no
# provider installed (`test-core`), the kit with nothing but what it declares
# (`test-kit-alone`), the two terraform libraries' own suites with nothing but
# themselves (`test-terraform-alone`) and the docker family's own suite in an
# environment that holds only that package (`test-docker-alone`). The local
# acceptance bar; `verify` is its alias.
[doc("The fast suite, all blocking: lint (ruff), type-check (pyright), the unit tests, then the core, the kit, the terraform libraries and the docker family each alone; `verify` is its alias")]
test: lint typecheck pytest test-core test-kit-alone test-terraform-alone test-docker-alone

# Everything `test` does, then full-test's legs, in one run of the leg runner (`release.py legs --bar`):
# the words are checked first, so an unknown one (`list` too) is refused (exit 2) before `test` runs; a
# failing `test` fails the run before any leg. WORDS: `without=<leg or prerequisite>`, repeatable;
# `just full-test-legs list` prints the legs and what each needs. The last line is the verdict:
# `passed (N legs ran)`, `passed WITH EXCLUSIONS (...)` (exit 0) or `FAILED (...)` (exit 1).
[doc("`test`, then the legs (`just full-test-legs list` names them); `without=<leg or prerequisite>` excludes by name; the last line is the verdict")]
[positional-arguments]
full-test *WORDS:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" legs --bar "$@" --config-root {{quote(config_root)}}

# Cut a release, run from develop. Until the operator declares 1.0 a release goes to TestPyPI
# alone (the standing decision): `pypi` is refused, naming it, before anything is asked, and
# the release uploads nothing itself -- it commits, tags and pushes, and the tag's push runs
# .github/workflows/publish.yml, which uploads every public project to TestPyPI by trusted
# publishing (no token anywhere). In order: the cheap probes first -- the words, the branch
# (develop, from which it moves to `release_branch` itself; `release_branch` with develop an
# ancestor; or a maintenance branch), a clean tree, TestPyPI itself (it answers, and no project
# holds the version), the tag, the remote -- then the advisory: when a path changed since the
# newest fully proven release (its tag's message says `fully proven: full-test`) is one only the
# full proof exercises, one line says a full proof is probably needed and why; it never refuses.
# Then from develop the checkout of `release_branch` and its fast-forward to develop,
# `uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all`, the
# venv's probes (the own versions, and the families and the Packer image builder released elsewhere
# asked of TestPyPI, the surfaces,
# docker), the gate; then what can change while the gate runs is asked AGAIN, in this order:
# origin fetched (a commit pushed there meanwhile refuses), the live configuration's preflight (with
# `--full`, or under `release-take`, whose take needs its sessions), the soonest-expiring session's
# minutes (with `--full`), then TestPyPI; then the bump, the lock, the families and the Packer image
# builder released elsewhere pinned exactly, the release's row in docs/CHANGES.md, the commit and the tag. TARGET is a
# part for bump-my-version (`patch`, `minor` and `major` open the next version as its first
# development release, 0.1.0 -> 0.1.1.dev1; `dev` is the next development release of the same
# version; `stage` finalises it, 0.1.1.dev2 -> 0.1.1) or an explicit version. WORDS, in any
# order: `--full` gates on the full proof a PyPI release used to run -- `full-test`, the live
# configuration's session probes and its modification-test evidence (committed there) -- and
# records it in the tag's message; without it the gate is the lighter check, `test` and
# `test-quickstart`, the quickstart page's own commands (it needs a container daemon). `yes` is the dry form: the probes, the
# advisory, the version, and every move and push it would make; nothing changed. A refusal
# before the bump returns the checkout to the branch it started on. After the tag: the families'
# ranges put back in a commit of their own, then `git push
# origin main v<version>` (main and its own tag by name, so no other local tag travels: GitHub
# starts no tag run when more than three tags are pushed at once), develop checked out,
# fast-forwarded to main and pushed, and the venv synced again (a maintenance branch: that
# branch and its tag pushed, develop untouched). A failed step there names itself, whether the
# tag is up, and `just release-finish <version>`. The family's logic is scripts/release.py (every step a function, tested with
# a stubbed shell); the recipes here hand it the branch and the live configuration's root.
[doc("From develop: probe, advise, gate (the lighter check, or `--full`'s full proof), bump, commit, tag v<version>, push main and develop; the tag's push publishes to TestPyPI; `yes` = dry")]
release target *words:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" release "{{target}}" {{words}} \
		--release-branch "{{release_branch}}" --config-root {{quote(config_root)}}

# The release walk's two repositories in one command: the live configuration (`config_root`) is
# asked first (configured, a git checkout, with a `take` recipe); then the release, as `release`
# runs it; then a wait until `cs-image-system[all]==<version>` installs from TestPyPI twice in a
# row (scripts/index-knows --installable, every thirty seconds, an hour at most: the tag's push
# publishes it, and an index lists a version before its installer can fetch it); then
# `just take <version>` there, the version read back from what the release cut, with `main`
# passed through when given (the take then pushes develop to main: main performs, an applying
# cycle, which the advisory names unless `--full`). A release that refuses or fails runs no take;
# a release that does not install from TestPyPI in time (the installer's reason named), or a
# take that stops, says so with the command that
# finishes it there. WORDS, in any order: `--full`, `main`, `yes` (the dry form: the release's,
# then the wait and the take it would run), any of them, or none.
[doc("The release (as `release` runs it), a wait until TestPyPI can install it, then `just take <version>` in the live configuration; `main`: the take pushes main too; `yes` = dry")]
release-take target *words:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" release-take "{{target}}" {{words}} \
		--release-branch "{{release_branch}}" --config-root {{quote(config_root)}}

# The ending of a release tagged v<version> here whose push after the tag failed (the release names
# this command): its branch and tag pushed by name, develop moved and pushed, the venv synced, each
# step skipped when already done, so it is safe to run again. Refused when there is no such tag.
[doc("Finish a release whose push after its tag failed: the pushes and the sync left, each skipped when done")]
release-finish version:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" finish "{{version}}" \
		--release-branch "{{release_branch}}" --config-root {{quote(config_root)}}

# Wait on the runs a release walk started and say one verdict line each, found by commit: here the
# tag's runs of CI and of Publish, main's, develop's and develop's "CI from scratch"; in the live
# configuration the take's develop and, when main was pushed, main. A green job is not proof its
# steps ran: for the tag's Publish run `cs-image-system[all]==<version>` must install from TestPyPI
# (every release goes there, and only there, until 1.0; listed but not yet installable is a verdict
# of its own, with the installer's reason) and, for a final version, every template repository must hold its
# tag (a `.dev` release pushes none); for the configuration's main the perform job's guard verdict
# is read, and what it baked. A run that never started is said five minutes after another of the
# release's runs in its repository started, with the `gh workflow run` command that starts it (Publish
# takes a dispatch on its tag); the newest run, pushed or dispatched, is the one judged. Exit 0 only
# when every verdict is good; sixty minutes at most (scripts/release-watch --timeout). The logic is
# scripts/release-watch.
[doc("Wait on the runs a release walk started (here and in the live configuration) and say one verdict each; exit 0 only when all are good")]
release-watch version:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release-watch" "{{version}}" \
		--root "{{justfile_directory()}}" --config-root {{quote(config_root)}}

# What a release needs and its gate only finds out twenty minutes in, asked first and in one
# line each, before anything changes: the venv is in step with the lock (`uv sync --all-extras
# --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check`), because every recipe
# runs `uv run --no-sync` and a venv behind the checkout answers with stale metadata; every package whose
# version the release does not move (the bump's `glob_exclude`: the contract, the kit and the two
# terraform libraries) is either not on TestPyPI or held there as this tree's build, file for file
# (scripts/own-versions-current), because an index never takes a second build under one version
# and would refuse the publish workflow's upload after the tag; everything released elsewhere (the
# AWS family, the Google Cloud family, the Okta plugin and, since specification 023, the Packer image
# builder) is named by a range in the tree, not by an exact pin a release left behind (--pinned), and
# has a TestPyPI release inside that range (scripts/with-released-families --check test, which asks
# about the image builder through a second list, though it does not layer it in); the SDK's surfaces;
# docker answers (the quickstart page's run and full-test's legs run in it). PROOF `full` (a release's
# `--full`) also asks that every runtime session of the live configuration is present (`just
# preflight`, the gate full-test itself uses: without it full-test's reference legs fail unless it is
# run `without=reference`, which a release cannot accept) and how many minutes the soonest-expiring session has left
# (scripts/session-minutes-left; refused when a token has already lapsed or when the probe's answer
# cannot be read, naming the probe and what it said; otherwise the minutes are said).
# `pypi` is refused (TestPyPI until 1.0). The dry form of `release` prints the same verdicts.
[private]
_release-probes proof="light":
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" probes "{{proof}}" \
		--config-root {{quote(config_root)}}

# Can INDEX (`test`, TestPyPI, the default) take an upload now? One line per endpoint (the upload endpoint and every
# project's page); exit 0 ready, 75 not ready. `wait` probes every minute until it is, two hours
# at most. The release asks it first (a version is never re-cut: a deleted version's files can
# never be uploaded again, on either index); the publish workflow uploads what is missing.
[doc("Can INDEX (test or pypi) take an upload now? exit 0 ready, 75 not; `wait` probes every minute, two hours at most")]
index-ready index="test" wait="no":
	@uv run --no-sync python scripts/publish-target-ready {{index}} {{ if wait == "wait" { "--wait 7200" } else { "" } }}

# release-take's wait alone (scripts/release.py wait-installable): until `cs-image-system[all]==<version>`
# installs from TestPyPI twice in a row (scripts/index-knows --installable, every thirty seconds, an
# hour at most), each new reason the installer gives said once; past the bound it fails (exit 1)
# naming the installer's last reason. The publish workflow's starters job runs it before the template
# repositories take a final release, whose own CI installs it the moment their push lands.
[doc("Wait until `cs-image-system[all]==VERSION` installs from TestPyPI twice in a row (an hour at most); the starters job's guard")]
wait-installable version:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" wait-installable "{{version}}"

# ------------------------------------------------------------ development

# full-test's legs alone, re-runnable after a session renewal without the acceptance tests again: one table in
# scripts/release.py (`LEGS`), run by `release.py legs`. `list` prints it: each leg's name, what it needs
# and its command. docker (`docker info`) and the reference configuration (configured at config_root,
# loading, every session present: `just preflight`) are asked once, before the first leg; one missing
# fails every leg that needs it, named, unless excluded by name: `without=<leg or prerequisite>`,
# repeatable. Nothing in the environment excludes a leg. The reference legs run over a private copy of
# the reference (never its .git, generated trees, _private or provider cache). No leg is skipped.
[doc("full-test's legs alone: `list` prints them; `without=<leg or prerequisite>` excludes by name; the last line is the verdict (exit 0 passed, 1 FAILED)")]
[positional-arguments]
full-test-legs *WORDS:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" legs "$@" --config-root {{quote(config_root)}}

# Format code with ruff
format:
	@uv run ruff format src packages tests

# Run linter (blocking) -- same command CI runs; then the licensing check: every file carries
# copyright and licence information (an SPDX header, or a REUSE.toml declaration)
[doc("The linter (ruff, blocking, as CI runs it), then the licensing check: an SPDX header or a REUSE.toml declaration on every file")]
lint:
	@uv run ruff check src packages tests scripts
	@uv run reuse lint

# Licence headers (REUSE): the SPDX two-liner, holder and licence, on every source file that lacks one.
# Never the fixtures (hashed modification content, the golden) nor prose: those are declared in
# REUSE.toml. Idempotent (--skip-existing); ends with the lint.
[doc("Add the SPDX header to every source file that lacks one (never the fixtures or prose: REUSE.toml declares those); then the lint")]
headers:
	#!/usr/bin/env bash
	set -euo pipefail
	H="Mykel Alvis <mykelalvis@infrastructurebuilder.org>"; Y=$(date +%Y)
	find src packages -name '*.py' -not -path '*/.venv/*' -not -path '*/tests/fixture/*' -not -path '*/tests/golden/*' -print0 | xargs -0 uv run reuse annotate --copyright "$H" --license Apache-2.0 --year "$Y" --skip-existing
	find packages -name '*.tf' -not -path '*/.venv/*' -not -path '*/tests/fixture/*' -not -path '*/tests/golden/*' -print0 | xargs -0 uv run reuse annotate --copyright "$H" --license Apache-2.0 --year "$Y" --skip-existing
	uv run reuse annotate --copyright "$H" --license Apache-2.0 --year "$Y" --skip-existing tests/*.py bin/*.sh .github/workflows/*.yml pyproject.toml packages/*/pyproject.toml
	uv run reuse annotate --copyright "$H" --license Apache-2.0 --year "$Y" --skip-existing --style python Justfile .githooks/pre-commit
	uv run reuse lint

# The licensing check over the live configuration (its REUSE.toml declares every file; no headers there)
reuse-live: config-guard
	@cd "{{config_root}}" && "{{justfile_directory()}}/.venv/bin/reuse" lint

# Fix linting issues automatically (safe fixes)
lint-fix:
	@uv run ruff check --fix src packages tests scripts

[doc("Fix linting issues automatically, unsafe fixes included; review the diff")]
lint-unsafe-fix:
	@uv run ruff check --fix --unsafe-fixes src packages tests scripts

# Type check with pyright (standard mode; see [tool.pyright] in pyproject.toml)
typecheck:
	@uv run pyright

# One file outside the workspace's include list, type-checked against the workspace: its settings, its
# venv and every package's sources, as `typecheck` checks the tree. For a scratch proof (specification 012
# checks a family's model rewritten in a new form this way, that family's repository untouched).
[doc("Type-check one file outside the workspace against the workspace's settings and packages")]
typecheck-path path:
	@uv run pyright {{quote(path)}}

# The unit tests alone (`test` runs them after lint and typecheck), spread over every core
# (pytest-xdist, `-n auto`): about six minutes where one at a time took twenty. `test-one`
# stays serial; add `-n auto` to it for a large selection.
pytest:
	@uv run pytest -n auto

# Move one of the SDK's two version lines: LINE is `kit` (cs-image-system-base) or `terraform`
# (cs-image-system-hashicorp-utils and cs-image-system-tofu-roots together); PART is `last` (any change that
# removes or alters nothing on a declared surface) or `middle` (a declared name or hook removed or altered).
# The member's own version and every exact pin on it move; the workspace's version, the contract, the other
# line and every range do not. After `middle`: move the ranges that name the line by hand, and run
# `just surface-record`.
[doc("Move one SDK version line: `kit` or `terraform`, by `last` or `middle`; ranges are yours to move after `middle`")]
sdk-bump line part:
	#!/usr/bin/env bash
	set -euo pipefail
	case "{{line}}" in kit|terraform) ;; *) echo "sdk-bump: '{{line}}' is not a version line; say kit or terraform" >&2; exit 2 ;; esac
	case "{{part}}" in last|middle) ;; *) echo "sdk-bump: '{{part}}' is not a part; say last or middle" >&2; exit 2 ;; esac
	uv run --no-sync bump-my-version bump --config-file ".bumpversion-{{line}}.toml" "{{part}}"
	uv lock
	echo "sdk-bump: the {{line}} line is now $(uv run --no-sync bump-my-version show --config-file ".bumpversion-{{line}}.toml" current_version)"
	if [ "{{part}}" = middle ]; then echo "sdk-bump: move every range that names this line, then run: just surface-record"; fi

# Does each SDK library keep its version rule? Its surface as a plugin sees it (every declared name, member,
# field and hook, with its shape) is compared with the baseline committed beside it
# (packages/<library>/surface-baseline.txt). An entry removed or changed while the middle number of the
# library's version is unchanged fails, naming the entry; so does a baseline of an earlier line, and an
# entry added and not yet recorded (`just surface-record` records it under the same middle). Silent when
# every library keeps to its baseline. The same comparison is a test in each library's own suite, and the
# release's probes run this recipe before anything is built.
[doc("Compare each SDK library's surface with its committed baseline; fails naming an entry removed or changed without a new middle number, or one added and not yet recorded")]
surface-check:
	#!/usr/bin/env bash
	set -uo pipefail
	status=0
	uv run --no-sync python -m cs_image_system.base.surface baseline cs_image_system.base packages/base/surface-baseline.txt || status=1
	uv run --no-sync python -m cs_image_system.base.surface baseline cs_image_system.hashicorp_utils packages/hashicorp-utils/surface-baseline.txt || status=1
	uv run --no-sync python -m cs_image_system.base.surface baseline cs_image_system.tofu_roots packages/tofu-roots/surface-baseline.txt || status=1
	exit $status

# Write each SDK library's baseline from its code: in the change that raises its middle number (`just
# sdk-bump <line> middle`), and in any change that adds to its surface, which keeps the middle number.
# Refused for a library whose middle number is still its baseline's while an entry would be removed or
# changed: that change needs the new middle number first. Read the diff.
[doc("Rewrite each SDK library's surface baseline (after `just sdk-bump <line> middle`, or after an addition); refused when an entry would change under the same middle number")]
surface-record:
	#!/usr/bin/env bash
	set -uo pipefail
	status=0
	uv run --no-sync python -m cs_image_system.base.surface record cs_image_system.base packages/base/surface-baseline.txt || status=1
	uv run --no-sync python -m cs_image_system.base.surface record cs_image_system.hashicorp_utils packages/hashicorp-utils/surface-baseline.txt || status=1
	uv run --no-sync python -m cs_image_system.base.surface record cs_image_system.tofu_roots packages/tofu-roots/surface-baseline.txt || status=1
	exit $status

# The core's own suite where no provider can help it: the workspace's wheels
# are built, an empty environment outside the workspace gets
# `cs-image-system[packer]` (no docker, AWS, Google Cloud or Okta plugin),
# each distribution of this repository from its wheel, and the tests of the
# core's packages run there under the system package's pytest settings. The
# core is the contract, the kit, the engine, the command line and the
# always-installed plugins; its fixture bakes through Packer, so the run adds
# the Packer image builder by its extra, installed from the index by the
# extra's range (it is released from its own repository, specification 023)
# and said in the run's "from the index" line. Its fixture and golden are
# packages/system/tests/fixture and golden. A run fails when no test was
# collected, any was skipped, or any failed.
[doc("The core's own tests in an empty environment holding the core and the Packer image builder (its `packer` extra, from the index), no provider; a skipped test fails")]
test-core:
	@uv run --no-sync python scripts/isolated-run --subject core --require "cs-image-system[packer]" --root packages --pytest-config packages/system/pyproject.toml --tests contract/tests base/tests engine/tests system/tests ansible-plugin/tests bash-mod-plugin/tests default-os-plugin/tests local-state-plugin/tests posix-identity-plugin/tests

# The kit as a plugin author installs it: the workspace's wheels are built, an
# empty environment outside the workspace gets `cs-image-system-base` and only
# what it declares (the contract and the third-party libraries), and there every
# entry point the kit declares is loaded and held to the kit's own code: the base
# plugin and the terraform modules are the engine's, and the engine declares them
# (specification 011). A run fails when no test was collected, any was skipped,
# or any failed.
[doc("The kit in an empty environment holding only it and what it declares: every entry point it declares loads and is its own")]
test-kit-alone:
	@uv run --no-sync python scripts/isolated-run --subject "the kit alone" --require "cs-image-system-base" --root packages/base --tests tests/test_the_kit_declares_only_itself.py

# The two shared terraform libraries (the HCL and collector library, the OpenTofu roots) where nothing else of
# this repository can help them: the workspace's wheels are built, and an empty environment outside the
# workspace gets the roots library and only what it declares -- its sibling library, the kit and the contract --
# each from its wheel. Each library's own tests run there from its own directory, with its own pytest settings.
# Three runs: both libraries at the HIGH end of the kit range the roots library declares, and the roots library
# again at the LOW end. Each run says whether the kit came from the index or from this repository's build. A
# run fails when no test was collected, any was skipped, or any failed. It is what shows the two libraries can
# be taken out of this repository.
[doc("The two terraform libraries' own tests in an empty environment holding only them and what they declare, at both ends of the kit range; a skipped test fails")]
test-terraform-alone:
	@uv run --no-sync python scripts/isolated-run --subject "terraform libraries: the roots, high end" --require "cs-image-system-tofu-roots" --root packages/tofu-roots --sdk-end high
	@uv run --no-sync python scripts/isolated-run --subject "terraform libraries: the collectors, high end" --require "cs-image-system-tofu-roots" --root packages/hashicorp-utils --sdk-end high
	@uv run --no-sync python scripts/isolated-run --subject "terraform libraries: the roots, low end" --require "cs-image-system-tofu-roots" --root packages/tofu-roots --sdk-end low

# The docker family's own suite (packages/docker-plugin/tests) where nothing
# else of this repository can help it: the workspace's wheels are built, an
# empty environment outside the workspace gets the docker package and only what
# it declares (its dependencies and its `test` extra), each distribution this
# repository builds from its wheel, and the suite runs there with the package's
# own pytest settings. The Packer image builder, which the `test` extra names
# by a range, is released from its own repository (specification 023): the
# high-end runs install it from the index and name it in their "from the
# index" line; the low-end run installs no `[test]`, so never reaches it. Three runs, at
# the two ends of the SDK range the package declares (the kit `>=0.2.11,<0.3` and the
# two terraform libraries `>=0.2.3,<0.3`): at the HIGH end the whole suite, in
# place and again from a copy of the package's directory outside the
# workspace; at the LOW end the unit tests and the surface check, with the
# package and the SDK alone (no command line, no test kit: the engine pins
# the kit exactly, so a whole run belongs to the high end). Each run says, for
# each SDK library, whether it came from the index or from this repository's
# build. A run fails when no test was collected, any was skipped, or any
# failed. No container daemon is needed: the suite's runs are stubbed. The
# index is asked which SDK versions it holds.
[doc("The docker family's own tests in an empty environment holding only that package and what it declares, at both ends of its SDK range: in place, from a copy outside the workspace, and the unit tests at the low end; a skipped test fails")]
test-docker-alone:
	@uv run --no-sync python scripts/isolated-run --subject "docker, high end" --require "cs-image-system-docker-plugin[test]" --root packages/docker-plugin --sdk-end high
	@uv run --no-sync python scripts/isolated-run --subject "docker, high end, copy outside the workspace" --require "cs-image-system-docker-plugin[test]" --root packages/docker-plugin --sdk-end high --copy-outside
	@uv run --no-sync python scripts/isolated-run --subject "docker, low end" --require "cs-image-system-docker-plugin" --root packages/docker-plugin --sdk-end low --tests tests/unit

# The quickstart page's own commands (docs/QUICKSTART.md, specification 002), run as
# a newcomer runs them: every `sh` box in order, in one bash session, against this
# checkout's wheels (UV_OVERRIDE; with `--wheels DIR`, the files there), with a
# temporary uv tool directory, so your own installed command is never touched. A
# failing command is named; the page must have ten or fewer commands and its first
# pass must take 900 seconds or less. `--passes 2` runs it twice in one directory;
# `--page PATH` runs another copy; `--keep DIR` leaves the emitted tree there. Needs
# what the page's prerequisites name, a daemon that answers and the network.
[doc("The quickstart page's own commands, against this checkout's wheels (or `--wheels DIR`), in a temporary tool directory; `--passes 2` twice; fails naming the command")]
[positional-arguments]
test-quickstart *ARGS:
	@uv run --no-sync python scripts/quickstart run "$@"

# The quickstart's prerequisites at exactly the floors the page states, into DIR/bin,
# each download checked against its vendor's checksum (Linux x86_64: CI's clean machine)
[doc("The quickstart's prerequisites at exactly their stated floors, into DIR/bin (Linux x86_64, CI's clean machine)")]
quickstart-prepare dir:
	@uv run --no-sync python scripts/quickstart prepare --into {{ quote(dir) }}

# The page's prerequisites table, generated from the docker starter's
# cfg/executables.yml and uv's floor: written, or with `check` compared
[doc("Write the quickstart page's prerequisites table from the starter's executables and uv's floor; `check` compares instead")]
quickstart-table mode="":
	@uv run --no-sync python scripts/quickstart prerequisites {{ if mode == "check" { "--check" } else { "--write" } }}

# The docker family's tests that need the real thing: the modification tests
# of the family's fixture on the docker runtime's own stand-in, a throwaway
# container on the local daemon (packages/docker-plugin/tests/live). In no
# default path and no isolated run. Without a daemon that answers it FAILS,
# it never skips: where it is required (a leg of `full-test`), a missing
# daemon is a failure. Its pytest reads the package's own pyproject, not the
# root's, so the recipe names the strict session itself.
[doc("The docker family's tests that need a container daemon (packages/docker-plugin/tests/live): the modification tests on its own stand-in; fails, never skips, without a daemon")]
[positional-arguments]
test-docker-live *ARGS:
	@uv run pytest packages/docker-plugin/tests/live -p no:cacheprovider -p cs_image_system.system.testing.strict "$@"

# One file, or any pytest expression, for iterating on a single change.
# NOT the acceptance bar -- `just test` is, and a change is not done until
# that passes. This exists so proving one file does not cost a full suite.
# Each word reaches pytest whole ("$@"), so `-k "a or b"` is one expression.
[doc("One file, or any pytest expression, for iterating on one change; NOT the acceptance bar (`just test` is)")]
[positional-arguments]
test-one *ARGS:
	@uv run pytest "$@"

# Run every modification twice in a throwaway local container (apply +
# idempotence); needs docker. Results: <config_root>/meta-state/mod-tests.yaml
[doc("Run every modification twice in a throwaway container (apply + idempotence); needs docker; results in <config_root>/meta-state/mod-tests.yaml")]
[positional-arguments]
test-mods *ARGS: config-guard
	@{{live_cli}} test-mods "$@"

# The posix accounts script on AlmaLinux 10 and Debian 12, under
# docker -- run twice, against an equal and a differing pre-existing group, a
# member with no account yet, sudo through visudo. A leg of `full-test`. Its file is run by path (tests/containers is
# not in `just test`'s collection) under the strict session: a test that skips fails the leg.
[doc("The posix accounts script on AlmaLinux 10 and Debian 12 under docker, run twice, with pre-existing groups and sudo; a leg of full-test")]
[positional-arguments]
test-posix-accounts *ARGS:
	@uv run pytest tests/containers/test_posix_containers.py "$@"

# A bake's settle step and step runner on AlmaLinux 10 and Debian 12,
# under docker, with the package database REALLY held by another process (rpm's
# transaction lock, dpkg's frontend lock). A leg of `full-test`. Its file is run by path (tests/containers is
# not in `just test`'s collection) under the strict session: a test that skips fails the leg.
[doc("A bake's settle step and step runner on AlmaLinux 10 and Debian 12 under docker, the package database held by another process; a leg of full-test")]
[positional-arguments]
test-bake-steps *ARGS:
	@uv run pytest tests/containers/test_bake_steps_containers.py "$@"

# The docker runtime's cycle on the local daemon -- a tree of nothing
# but a docker runtime is written from the frozen fixture's pieces, its AlmaLinux
# 10 and Debian 12 base images and a posix-owned instance image are BAKED
# (packer's docker plugin, ansible through the daemon), the lineage and the
# tags are checked, and the images are disposed. Needs docker, packer with the
# docker and ansible plugins, and ansible-playbook; several minutes (pulls,
# two package updates, the mods). A leg of `full-test`. Its file is run by path (tests/containers is
# not in `just test`'s collection) under the strict session: a test that skips fails the leg.
[doc("The docker runtime bakes two base images and an instance image on the local daemon, from nothing to nothing; needs docker, packer and ansible; a leg of full-test")]
[positional-arguments]
test-docker-bake *ARGS:
	@DOCKER_HOST="$(just docker-host)" CSIS_DOCKER_KEEP_HOST=1 uv run pytest tests/containers/test_docker_bake_live.py "$@"

# The docker runtime's CHANGE CYCLE on the local daemon, from
# nothing to nothing -- the bake above, then two containers launched on one
# volume through tofu (kreuzwerker/docker), verified, their accounts reconciled;
# one stopped and left stopped by the next apply, then started; one upgraded to
# a new build (a new generation); both decommissioned, the volume destroyed, the
# images disposed. Needs what test-docker-bake needs plus tofu; several minutes
# more. A leg of `full-test`. Its file is run by path (tests/containers is
# not in `just test`'s collection) under the strict session: a test that skips fails the leg.
[doc("The docker runtime's change cycle on the local daemon: the bake, two containers launched through tofu, stopped, upgraded, decommissioned; a leg of full-test")]
[positional-arguments]
test-docker-cycle *ARGS:
	@DOCKER_HOST="$(just docker-host)" CSIS_DOCKER_KEEP_HOST=1 uv run pytest tests/containers/test_docker_cycle_live.py tests/containers/test_docker_starter_live.py "$@"

# The daemon the docker legs run against: DOCKER_HOST when the shell sets it, else the endpoint of
# the docker command's ACTIVE CONTEXT (`docker context inspect`), so packer, the tofu provider and
# the system all reach the daemon `docker` itself uses. The tofu docker provider and packer read
# DOCKER_HOST and otherwise take /var/run/docker.sock, which on a host with several engines
# (OrbStack, Docker Desktop, a Podman machine) may point at one that is not running; the context
# is the operator's choice (`docker context use orbstack`) and this recipe follows it.
[private]
docker-host:
	@if [ -n "${DOCKER_HOST:-}" ]; then printf '%s\n' "$DOCKER_HOST"; else docker context inspect --format '{{{{.Endpoints.docker.Host}}' 2>/dev/null || true; fi

# The cycle above against PODMAN'S API SERVICE instead of the
# environment's docker daemon. CSIS_PODMAN_HOST is the DOCKER_HOST URL of a running
# service (`podman system service`, a `podman machine`, or an ssh:// URL to a host
# that has one); unset, the recipe fails, said so (`just test-podman without=podman-service` excludes
# it). The leg refuses to
# pass on a daemon that does not say it is Podman. What differs from docker is what
# it fails on, and is recorded in docs/OPERATIONS.md, "Container hosts".
[doc("test-docker-cycle against Podman's API service at CSIS_PODMAN_HOST; unset, it fails; refuses a daemon that is not Podman")]
[positional-arguments]
test-podman-cycle *ARGS:
	#!/usr/bin/env bash
	set -euo pipefail
	if [ -z "${CSIS_PODMAN_HOST:-}" ]; then
		echo "test-podman-cycle: FAILED -- CSIS_PODMAN_HOST is not set (the DOCKER_HOST URL of a Podman API service, e.g. unix://\$XDG_RUNTIME_DIR/podman/podman.sock)"
		exit 1
	fi
	DOCKER_HOST="$CSIS_PODMAN_HOST" CSIS_DOCKER_KEEP_HOST=1 CSIS_PODMAN_CYCLE=1 \
		uv run pytest tests/containers/test_docker_cycle_live.py tests/containers/test_docker_starter_live.py "$@"

# test-podman-cycle against PODMAN DESKTOP's machine on macOS. The address is
# not typed: scripts/podman-machine-host reads it from `podman machine` (the one machine,
# or the default of several; CSIS_PODMAN_MACHINE names one) and CSIS_PODMAN_HOST is set
# to it for the run. The leg never creates, starts or stops the machine (the power state
# is the operator's): with no podman, no machine, a stopped or an ambiguous one it
# fails, said so with the reason (`just test-podman without=podman-desktop` excludes it). A bare `docker` keeps answering from
# whatever else is running (OrbStack): only the leg's own calls are aimed at Podman.
# Podman 6 dropped Intel Macs: this leg proves Podman 5.8 there until June 2027.
[doc("test-podman-cycle against Podman Desktop's machine on macOS (its address read from `podman machine`); no machine, or a stopped one, fails")]
[positional-arguments]
test-podman-desktop-cycle *ARGS:
	#!/usr/bin/env bash
	set -uo pipefail
	why=$(mktemp "${TMPDIR:-/tmp}/csis-podman-host.XXXXXX")
	if host=$(uv run python scripts/podman-machine-host 2>"$why"); then
		rm -f "$why"
		echo "test-podman-desktop-cycle: Podman Desktop's machine at $host"
		CSIS_PODMAN_HOST="$host" just test-podman-cycle "$@"
	else
		echo "test-podman-desktop-cycle: FAILED -- $(cat "$why")"
		rm -f "$why"
		exit 1
	fi

# The two Podman legs, test-podman-cycle and test-podman-desktop-cycle, in no gate (decision D1): run by
# `release.py legs --podman` with full-test's verdict and exclusions (`list`, `without=<name>`). Each
# leg's Podman is a prerequisite asked first: `podman-service` (CSIS_PODMAN_HOST set) and `podman-desktop`
# (scripts/podman-machine-host finds a running machine); one not there fails its leg unless excluded.
[doc("The two Podman legs (test-podman-cycle, test-podman-desktop-cycle), in no gate; a Podman not there fails its leg unless `without=podman-service`/`without=podman-desktop`; the last line is the verdict")]
[positional-arguments]
test-podman *WORDS:
	@uv run --no-sync --project "{{justfile_directory()}}" python "{{justfile_directory()}}/scripts/release.py" legs --podman "$@"

# Build the CI runner image (ci/runner-image: AlmaLinux 10, every tool pinned) for
# amd64 and run its probe, which asks every tool its version from where cfg/executables.yml
# pins it. A leg of `full-test`; the Runner image workflow builds and publishes the same.
[doc("Build the CI runner image (ci/runner-image) for amd64 and run its probe: every pinned tool answers its version; a leg of full-test")]
runner-image tag="csis-ci:alma10-local":
	@docker build --platform linux/amd64 -t {{tag}} ci/runner-image
	@docker run --rm --platform linux/amd64 {{tag}} csis-ci-probe

# The credential sessions the reference configuration's runtimes need, read from the caches over the
# loaded configuration -- a load reaches no cloud, so no session is needed to ask (exit 0: every one
# present; 2: one absent or expired) -- full-test's gate
[doc("The runtime sessions the reference configuration needs, read from the credential caches (exit 0 all present, 2 one absent or expired); full-test's gate")]
preflight: config-guard
	@{{live_cli}} preflight

# Regenerate a golden (a pinned emission) after an INTENTIONAL emission
# change; read the rewritten files one by one before committing. SUITE is
# `shared` (tests/fixtures/golden, what the shared fixture emits; the default),
# `core` (packages/system/tests/golden, what the core emits with no provider)
# or `docker` (packages/docker-plugin/tests/golden, the docker family's own).
[doc("Regenerate a golden after an INTENTIONAL emission change: `shared` (tests/fixtures/golden, the default), `core` (the core's own) or `docker` (the docker family's own); read the diff before committing")]
golden-regen suite="shared":
	#!/usr/bin/env bash
	set -euo pipefail
	case "{{suite}}" in
		shared) uv run python tests/golden.py ;;
		core) uv run python packages/system/tests/regen_core_golden.py ;;
		docker) uv run python packages/docker-plugin/tests/regen_golden.py ;;
		*) echo "golden-regen: '{{suite}}' is not a golden; say shared, core or docker" >&2; exit 2 ;;
	esac

# Public-safe by construction: scan what a commit could publish -- tracked files and
# untracked files that are not ignored -- for material that must never be public (keys, tokens,
# PEM bodies, an age identity, plans and state by name; addresses and long tokens outside prose
# and tests). The allow list is the frozen fixture's cfg/_config.yml public_safe.allow. CI runs it.
[doc("Scan what a commit could publish (tracked and unignored files) for material that must never be public, under the fixture's allow list; CI runs it")]
[positional-arguments]
public-safe *ARGS:
	@uv run cs-image-system public-safe --tree . --config tests/fixtures/config/cfg/_config.yml "$@"

# Build a publishable tree: the TRACKED files of ROOT at HEAD (nothing ignored can enter),
# a USER exclusion list (PUBLISH_EXCLUDE="path/one path/two", default none), the public-safe gate over
# the result with the root's own allow list, the ignore policy checked line by line, then ONE commit on
# main (PUBLISH_MESSAGE, default "Initial public release"). Refuses a dirty root, a finding, a missing
# ignore line or an existing DEST. Never pushes: the remote is the operator's act.
[doc("Build a publishable tree of ROOT's tracked files at HEAD, gate it public-safe, and make ONE commit on main at DEST; never pushes")]
publish-tree root dest:
	#!/usr/bin/env bash
	set -euo pipefail
	root=$(cd "{{root}}" && pwd -P); dest="{{dest}}"
	[ ! -e "$dest" ] || { echo "publish-tree: $dest exists"; exit 1; }
	[ -z "$(git -C "$root" status --porcelain)" ] || { echo "publish-tree: $root is not clean -- commit or discard first"; exit 1; }
	mkdir -p "$dest"
	git -C "$root" archive --format=tar HEAD | tar -xf - -C "$dest"
	for p in ${PUBLISH_EXCLUDE:-}; do rm -rf "$dest/$p"; done
	cfg="$root/cfg/_config.yml"; [ -f "$cfg" ] || cfg="$root/tests/fixtures/config/cfg/_config.yml"
	uv run cs-image-system public-safe --tree "$dest" --config "$cfg"
	for p in .envrc .private_key.pem .private_key.json .public_key.json '*.pem' tfplan '*.tfstate' '*.tfstate.backup'; do
		grep -qxF -- "$p" "$dest/.gitignore" || { echo "publish-tree: .gitignore lacks $p"; exit 1; }
	done
	git -C "$dest" init -q -b main
	# the one commit carries the SOURCE repository's identity (git config reads its local values,
	# then the global ones): a fresh `git init` knows only the global identity, and the first
	# publication push was refused for exactly that
	name=$(git -C "$root" config user.name || true); email=$(git -C "$root" config user.email || true)
	[ -z "$name" ] || git -C "$dest" config user.name "$name"
	[ -z "$email" ] || git -C "$dest" config user.email "$email"
	git -C "$dest" add -A
	git -C "$dest" commit -q -m "${PUBLISH_MESSAGE:-Initial public release}"
	echo "publish-tree: $(git -C "$dest" ls-files | wc -l | tr -d ' ') files, one commit on main at $dest"

# Publish the template repositories: for each starter, its repository
# (`scripts/starter-tree --list`) takes the starter's tree at this release -- its committed files,
# `.csis-version`, the generated README header, links out of the tree pointed at the tag -- as ONE
# commit `cs-image-system <version>` on main and the tag `v<version>`, after the public-safe gate with
# the starter's own allow list. A final version only (a template takes final releases alone, the
# ones a team starts from), from a clean checkout of its tag. Run again, it finishes a part-way publish:
# a repository already holding the tag on this release's tree is `done` and left alone; one holding it
# on another tree is refused by name before any push. The remotes are `$STARTER_REMOTE_BASE<repo>.git`
# (default `https://github.com/`; a rehearsal points it at scratch remotes; the token's header goes to
# GitHub alone). `yes` is the dry form: it
# builds every tree and shows what would change, and pushes nothing. The starters are every tree of
# docs/examples/ with a cfg/ (the one list, read by `scripts/starter-tree --list`); the push needs
# STARTER_PUSH_TOKEN (Contents and Workflows read/write on every template repository); the publish
# workflow's `starters` job (.github/workflows/publish.yml) runs it after the TestPyPI upload.
[doc("Publish every starter tree of docs/examples as its template repository at a final release's tag; `yes` = dry")]
publish-starters dry="no":
	#!/usr/bin/env bash
	set -euo pipefail
	version=$(uv run --no-sync bump-my-version show current_version)
	case "$version" in *.dev*) echo "publish-starters: $version is a development version -- the templates take a final release alone; nothing was published"; exit 1 ;; esac
	[ -z "$(git status --porcelain)" ] || { echo "publish-starters: the tree is not clean -- nothing was published"; exit 1; }
	if [ "{{dry}}" != "yes" ]; then
		git tag --points-at HEAD | grep -qx "v$version" || { echo "publish-starters: HEAD is not the tag v$version -- a template is published from its release's tag (its links point there); nothing was published"; exit 1; }
		[ -n "${STARTER_PUSH_TOKEN:-}" ] || { echo "publish-starters: STARTER_PUSH_TOKEN is not set -- the token that may push to the template repositories; nothing was published"; exit 2; }
	fi
	work=$(mktemp -d "${TMPDIR:-/tmp}/csis-starters.XXXXXX")
	# a template carries the modules of the plugins installed where it is written: the families released
	# from their own repositories (the Google Cloud family, the Okta plugin, the AWS family; specs 005,
	# 008 and 007) are not in this workspace's venv, so they are layered in from the index for the
	# writing alone (`families-with`)
	read -r -a with <<< "$(just families-with)"
	# every repository is read, and its tree built, gated and staged, before any is pushed: one that
	# already holds v<version> on this release's tree, with main at or past it, is done (its main behind the
	# tag -- a publish from before `--atomic` -- is moved there); one holding it on another tree refuses them all
	base="${STARTER_REMOTE_BASE:-https://github.com/}"; todo=()
	while read -r name repo; do
		clone="$work/$name.git"; held=""
		if ! git clone -q "$base$repo.git" "$clone" 2>/dev/null; then
			[ "{{dry}}" = "yes" ] || { echo "publish-starters: $repo cannot be read -- does it exist, public? nothing was published"; exit 1; }
			echo "publish-starters: dry -- $repo cannot be read yet (it does not exist, or is not public); showing its first commit"
			git init -q "$clone"
		else
			held=$(git -C "$clone" ls-remote --tags origin "refs/tags/v$version")
		fi
		uv run --no-sync "${with[@]}" python scripts/starter-tree "$name" "$version" "$work/$name.tree"
		uv run --no-sync cs-image-system public-safe --tree "$work/$name.tree" --config "$work/$name.tree/cfg/_config.yml"
		find "$clone" -mindepth 1 -maxdepth 1 ! -name .git -exec rm -rf {} +
		cp -a "$work/$name.tree/." "$clone/"
		git -C "$clone" checkout -q -B main
		git -C "$clone" add -A
		if [ -z "$held" ]; then todo+=("$name $repo"); continue; fi
		git -C "$clone" fetch -q origin "refs/tags/v$version:refs/tags/v$version"
		[ "$(git -C "$clone" write-tree)" = "$(git -C "$clone" rev-parse "v$version^{tree}")" ] || { echo "publish-starters: $repo holds v$version on another tree -- a version is published once; nothing was published"; exit 1; }
		git -C "$clone" merge-base --is-ancestor "v$version" HEAD 2>/dev/null || { todo+=("$name $repo main"); continue; }
		echo "publish-starters: $repo done (v$version on this release's tree)"
	done < <(uv run --no-sync python scripts/starter-tree --list)
	# the commit's identity: this checkout's (the operator's), or GitHub Actions' bot in CI
	name_id=$(git config user.name || true); email_id=$(git config user.email || true)
	if [ -n "${GITHUB_ACTIONS:-}" ] && [ -z "$email_id" ]; then
		name_id="github-actions[bot]"; email_id="41898282+github-actions[bot]@users.noreply.github.com"
	fi
	for entry in ${todo[@]+"${todo[@]}"}; do
		read -r name repo moved <<< "$entry"; clone="$work/$name.git"
		if [ "{{dry}}" = "yes" ]; then
			echo "publish-starters: dry -- $repo would take v$version: $(git -C "$clone" diff --cached --shortstat HEAD 2>/dev/null || echo "$(git -C "$clone" ls-files | wc -l | tr -d ' ') files, its first commit")"
			continue
		fi
		if [ -z "$moved" ]; then
			git -C "$clone" -c user.name="$name_id" -c user.email="$email_id" commit -q -m "cs-image-system $version" -m "Generated from docs/examples/$name of infrastructurebuilder/cs-image-system-3 at v$version; this repository takes no pull requests."
			git -C "$clone" -c user.name="$name_id" -c user.email="$email_id" tag -a "v$version" -m "cs-image-system $version"
		fi
		auth=$(printf 'x-access-token:%s' "$STARTER_PUSH_TOKEN" | base64 | tr -d '\n')
		git -C "$clone" -c "http.https://github.com/.extraheader=AUTHORIZATION: basic $auth" push -q origin "v$version^{commit}:refs/heads/main" "refs/tags/v$version" --atomic
		echo "publish-starters: $repo holds cs-image-system $version (main and v$version)"
	done
	rm -rf "$work"

# Install the plain pre-commit hook (.githooks/pre-commit) for this checkout; `init` does this.
hooks:
	@git config core.hooksPath .githooks && echo "hooks: core.hooksPath = .githooks"

# Alias of `test` (the contract's name for the blocking fast suite); kept
# because notes and habits say `just verify`.
[doc("Alias of `test`, the blocking fast suite; kept because notes and habits say `just verify`")]
verify: test

# Clean build artifacts and temporary files
clean:
	@rm -rf build/
	@rm -rf dist/
	@rm -rf *.egg-info/
	@rm -rf .pytest_cache/
	@rm -rf .mypy_cache/
	@rm -rf .ruff_cache/
	@rm -rf htmlcov/
	@rm -rf .coverage
	@find . -type d -name __pycache__ -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete

# Remove virtual environment
clean-venv:
	@rm -rf .venv/
	@find . -name __pycache__ -exec rm -rf {} \;

# Clean everything
clean-all: clean clean-venv
	@rm -f uv.lock

# The system's live proof over the FROZEN FIXTURE (what this repository's CI `live` job runs; the
# reference configuration's own CI proves the live tree). With the fixture's committed TEST identity and
# no cloud session: the fixture declares no cloud runtime since the AWS family left for its own repository
# (spec 007, research R10), so nothing here asks a cloud. `validate --online` (each runtime's facts,
# recorded in the fixture's meta-state/runtime-facts.yaml for this run and removed again afterwards, since
# the frozen fixture carries no meta-state), then a headless dry run --all over a private copy (the record copied along; the installed
# modules written beside it, as the fixture's module_source_base expects) with the state query off (the
# fixture's declarations are synthetic; reality would read as drift), then the modification tests under
# docker over the copy. Without docker the modification tests fail the run unless `without=docker` (the
# leg runner's word) excludes them, which the last line says. Exit 0 when every leg that ran passed.
[doc("The live proof over the frozen fixture (CI's live job): validate --online, a headless dry run --all over a copy, the modification tests under docker (`without=docker` excludes them)")]
[positional-arguments]
fixture-live *WORDS:
	#!/usr/bin/env bash
	set -uo pipefail
	excluded=0
	for word in "$@"; do
		[ "$word" = without=docker ] && { excluded=1; continue; }
		echo "fixture-live: '$word' is not an argument of fixture-live: 'without=docker' -- nothing ran"; exit 2
	done
	export CSIS_CONFIG_IDENTITY="{{justfile_directory()}}/tests/fixtures/config/.age-identity"
	status=0
	had_meta_state=0; [ -d tests/fixtures/config/meta-state ] && had_meta_state=1
	echo "fixture-live: validate the frozen fixture online (validate --online records its runtimes' facts)"
	uv run cs-image-system --root-dir tests/fixtures/config validate --online || { echo "fixture-live: FAILED validate"; status=1; }
	copy=$(mktemp -d "${TMPDIR:-/tmp}/csis-fixture-live.XXXXXX")
	mkdir -p "$copy/x"
	cp -R tests/fixtures/config "$copy/x/config"
	uv run cs-image-system modules --write "$copy/x/tfmodules" || { echo "fixture-live: FAILED modules --write"; status=1; }
	# the fixture's docker runtime names a context that exists on no machine (csis-fixture-daemon); for the
	# dry run it is bound to THIS machine's daemon, the one the modification tests use, and removed again after
	made_context=0
	if docker info >/dev/null 2>&1 && ! docker context inspect csis-fixture-daemon >/dev/null 2>&1; then
		host="${DOCKER_HOST:-$(docker context inspect --format '{{{{.Endpoints.docker.Host}}' 2>/dev/null)}"
		docker context create csis-fixture-daemon --docker "host=$host" >/dev/null \
			&& { made_context=1; echo "fixture-live: docker context csis-fixture-daemon -> $host (for this run)"; } \
			|| echo "fixture-live: could not create the docker context csis-fixture-daemon; the docker roots will fail"
	fi
	echo "fixture-live: headless dry run --all over a private copy ($copy), state query off"
	uv run cs-image-system --root-dir "$copy/x/config" run --all --no-state-query || { echo "fixture-live: FAILED dry run --all"; status=1; }
	if [ "$excluded" -eq 1 ]; then
		echo "fixture-live: test-mods excluded (without=docker)"
	elif docker info >/dev/null 2>&1; then
		echo "fixture-live: modification tests under docker over the copy (test-mods --strict)"
		uv run cs-image-system --root-dir "$copy/x/config" test-mods --strict || { echo "fixture-live: FAILED test-mods"; status=1; }
	else
		echo "fixture-live: FAILED test-mods -- docker is not answering (docker info); \`without=docker\` excludes it"; status=1
	fi
	[ "$made_context" -eq 1 ] && docker context rm -f csis-fixture-daemon >/dev/null
	rm -rf "$copy"
	# the frozen fixture carries no meta-state: the record validate --online wrote goes again
	[ "$had_meta_state" -eq 0 ] && rm -rf tests/fixtures/config/meta-state
	if [ "$status" -ne 0 ]; then echo "fixture-live: FAILED"
	elif [ "$excluded" -eq 1 ]; then echo "fixture-live: passed WITH EXCLUSIONS (excluded: test-mods)"
	else echo "fixture-live: passed"; fi
	exit $status

# The `uv run` options that layer the families released from their own repositories (the Google
# Cloud family, the Okta plugin, the AWS family) in from the index for one command
# (scripts/with-released-families --print)
[private]
families-with:
	@uv run --no-sync python scripts/with-released-families --print

# The starters that need every provider, the AWS and Google Cloud families' among them (tests/cloud_starters:
# standard-aws, standard-aws-posix, standard-gce and complete, and the umbrella's table of `type:` words held
# equal to what every family registers; left out of the default collection; a
# `full-test` leg and a step of CI's `live` job, never `test`, whose runs hold no package of a family
# released elsewhere): each such family (the AWS family, the Google Cloud family, the Okta plugin) is
# released from its own repository and this workspace's venv does not hold it, so it is layered in from
# the index for this run alone (`families-with`, scripts/with-released-families), under the strict session
# (pyproject.toml's pytest settings), so a family that is absent fails instead of skipping (spec 005,
# research R11; spec 007, research R9). The index (or uv's cache); no cloud session: the starters'
# clouds are stubbed, as every starter test's are. A starter's runtimes name placeholder accounts,
# so an installed command could not validate one without a real account's `validate --online`.
[doc("The starters that need every provider (tests/cloud_starters), with the families released elsewhere from the index, strict; a full-test leg and CI live")]
test-cloud-starters:
	#!/usr/bin/env bash
	set -euo pipefail
	read -r -a with <<< "$(just families-with)"
	uv run --no-sync "${with[@]}" pytest tests/cloud_starters -q

# Run the CLI against the reference configuration, e.g. `just cli validate`, `just cli config-drift`,
# `just cli state query --strict`: the system's own live proofs. Its cycles run from ITS Justfile.
[doc("Run the CLI against the reference configuration (`just cli validate`, `just cli state query --strict`): the system's own live proofs")]
[positional-arguments]
cli *ARGS: config-guard
	@{{live_cli}} "$@"

# The reference configuration must be present for the recipes that read it -- never for `just test`
[private]
config-guard:
	#!/usr/bin/env bash
	if [ ! -f "{{config_root}}/cfg/_config.yml" ]; then
		echo "config-guard: no reference configuration at {{config_root}} (cfg/_config.yml is missing)." >&2
		echo "  clone it beside this repository: git clone git@github.com:infrastructurebuilder/cs-image-system-testconfig.git" >&2
		echo "  or point CSIS_CONFIG_ROOT at a checkout." >&2
		echo "  'just test' does not need it: the tests use the frozen fixture under tests/fixtures/config/." >&2
		exit 2
	fi
