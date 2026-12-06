# Glossary

*The house words, each in one paragraph, for the person meeting the
documents for the first time: what the word means here, what it does not
mean where a newcomer would guess wrong, and where to read more. Every
term links to the page and section that owns the concept; this page
defines, it never rules.*

Terms are alphabetical by their key word ("the bar" under B). Every
heading is a plain anchor, so a page can link a term as
`GLOSSARY.md#the-bar`.

### the bar

The bar is `just test`: lint (ruff), the type check (pyright, zero
errors) and the fast suite over the frozen fixture, the golden included,
every leg blocking. It is the local acceptance test for a change: a
change is not done until the bar passes, and the system's CI runs the
same recipe as its `verify` job. It is not `just full-test`, which adds
the slow legs (the modification tests under docker, a dry run and a
strict query over a copy of the reference) and is owed before "done"
and before a hand-made performing run (a release until 1.0 runs it only
when asked with `--full`; an interim one is gated by the lighter check);
and it is not `just test-one`, which runs
one file so that proving a single change does not cost a full suite.
There is no looser recipe by design: a test asserts that a `ci` recipe
with a non-blocking type check stays gone. Read
[OPERATIONS.md, "The acceptance tests: `just test`"](OPERATIONS.md#the-acceptance-tests-just-test)
and [README.md, "The Justfile contract"](../README.md#the-justfile-contract).

### box

A box is one pasteable command block in a walk: a fenced block whose
first line is a comment of the form `# <step> -- box N of M -- vN`, so a
person typing from the page always knows which step they are in, how
many blocks the step has, and whether the block has been rewritten since
they last read it (a rewrite bumps the version). A box ends with the one
command whose output must be checked; the next action starts a new box.
A box is not a recipe: a recipe is what the box runs, and a walk is
judged partly by how few boxes it needs. Read the frozen
[walk](../ATTIC/history/WALK-2026-10.md) for the form in use, and
[the walk](#the-walk) below.

### bundle (hygiene bundle)

A hygiene bundle was a stage that collected small, non-blocking
findings as they were found: each item its own commit on the bundle's
branch, the bundle landed as one squash when it closed. The word appears
in [the stage index](CHANGES.md) and in commit subjects. Bundles are
retired: no bundle is open and none is opened. A defect that blocks a
named user is fixed under a specification in
[specs/](../specs/README.md); any other waits until its code is next
changed (the [constitution](../.specify/memory/constitution.md),
"Development Workflow"). Read
[DAILY_DRIVER.md, "The daily habits"](DAILY_DRIVER.md#8-the-daily-habits)
for what happens to a new failure.

### contract

The contract is the package `cs-image-system-contract`
(`cs_image_system.contract`): the protocols, constants, field helpers and
lifecycle vocabulary a plugin is written against, carrying no
implementation and depending on nothing in the core. The core conforms
to it, never the reverse, and a test holds that direction; a class that
satisfies a protocol structurally is a first-class plugin. The word is
also used for two other agreements a newcomer meets early: the Justfile
contract (the five reserved recipe names every repository carries) and
the README contract (the four closing sections every package README ends
with); the page in hand makes clear which. Read
[DESIGN.md, "The plugin contract"](DESIGN.md#p-the-plugin-contract),
[packages/contract/README.md](../packages/contract/README.md) and
[PLUGINS.md](PLUGINS.md).

### dry run

A dry run is the default form of every run: it generates everything,
initialises every terraform root without a backend (providers and
validation only, the remote state never touched), computes and logs the
bake plans, and only enumerates what each runner script would execute.
Pins move nothing and records are not forgotten. `--no-dry-run` performs
the run instead. A dry run is not a no-op and not a test: it is the same
generation a real run makes, and its emission is what the record
commits; it is also not a `tofu plan`, which only a real run (or the
runner script it writes) performs. Read
[OPERATIONS.md, "Dry run and real run"](OPERATIONS.md#dry-run-and-real-run).

### emission

The emission is what a run writes under `generated/<lifecycle>/`: the
packer sources and build blocks, the terraform roots, the read-models and
each lifecycle's runner script. It is an honest intermediate
representation, meant to be read, committed and reviewed; a byte-identical
emission is the acceptance proof for a refactor, and the golden is one
emission pinned. The emission carries ciphertext only (`ENC[age:…]`
markers), never a decrypted value; execution runs through the private
mirror. It is not the records: `meta-state/` lives outside `generated/`
and survives every wipe. Read
[OPERATIONS.md, "Generation versus finalization"](OPERATIONS.md#generation-versus-finalization),
[GOLDEN.md](../GOLDEN.md) and
[CONFIGURATION.md, "What a run writes"](CONFIGURATION.md#13-what-a-run-writes).

### engine

The engine is the half of the core that only the system runs, the
package `cs-image-system-engine` (`cs_image_system.engine`): the
commands, the loader, the orchestrator and its template resolver, the
finalizer, the configuration loader, the meta-state store and the
public-safe scan, the state query, materialisation, releases and
retention, the bootstrap and the generators. The other half, the kit,
is what a plugin needs. The line between them is measured, not drawn:
it is the transitive closure of what the plugins import, which
`tests/import_closure.py` computes and `tests/test_import_closure.py`
holds, and no module of the kit imports the engine
(`tests/test_contract.py`). The engine is not the `system` package,
which is the CLI, and not the contract, which is the leaf everything is
written against; no plugin imports it. Read
[DESIGN.md, "The plugin contract"](DESIGN.md#p-the-plugin-contract) and
[the stage index](CHANGES.md#s113).

### kit

The kit is the half of the core a plugin needs, the package
`cs-image-system-base` (`cs_image_system.base`, the name it always
had, so no plugin changes an import): the base classes, the models,
the registry, the run context, lineage, launch parameters,
encryption, capabilities, the meta-state's ledger names and the
declaration vocabulary. The direction is contract, then kit, then
engine: the kit imports the contract and never the engine. The kit is
not the contract: the contract is what a plugin is written against,
the kit is what it imports beyond that. Read
[DESIGN.md, "The plugin contract"](DESIGN.md#p-the-plugin-contract) and
[the stage index](CHANGES.md#s113).

### the ledger

The ledger is an append-only record nothing is ever deleted from, and
the pages use the word for two files in `meta-state/`:
`instance-state.yaml`, which holds per instance name the open generation
and the history of closed generations and resize events in one ordered
list, and `aliases.txt`, the pool of memorable names a launch comments
out one by one (its git history is the ledger of who took what). A
ledger is read to adopt what stood before, never to invent it. It is not
the run journal (`runs.yaml`, bounded to the last two hundred runs) and
not the lineage record. Read
[OPERATIONS.md, "Instance generations"](OPERATIONS.md#instance-generations)
and
[OPERATIONS.md, "A pool of names, each spent once"](OPERATIONS.md#a-pool-of-names-each-spent-once).

### lifecycle

A lifecycle is one of the ordered stages a run drives: `identity`,
`storage`, `base-image`, `instance-image` (the four built-ins), then the
registered `release` and `retention`. Each regenerates only its own
`generated/<lifecycle>/`, writes its own runner script, and inside it the
runner walks phases with each builder's before and after hooks. A
lifecycle is not a storage's declared `lifecycle:` (its intended state
transitions) and not a machine's life (a generation); when a page says
"the lifecycle's apply flag" it means `apply_<lifecycle>` in
`cfg/_config.yml`. Read
[OPERATIONS.md, "Lifecycles"](OPERATIONS.md#lifecycles) and
[DESIGN.md, "Lifecycle decomposition"](DESIGN.md#a-lifecycle-decomposition-the-structural-core).

### lineage

Lineage is the record of every built image: its build id, series, parent,
input fingerprint, stamped capabilities and modifications, kept in
`meta-state/lineage.yaml` and carried on the cloud image as tags. The
fingerprint hashes what determines a build's content, so a bake is due
when it differs from the series head's; the YAML declares intent for
future builds, the lineage record is truth for existing ones. Lineage is
not the pin: lineage says what was built from what, a pin says which
build an instance or child image is bound to. Read
[packages/base/README.md, "Lineage"](../packages/base/README.md#lineage)
and
[DESIGN.md, "Image lifecycles"](DESIGN.md#f-image-lifecycles-group-type-capability-the-access-loop-and-lineage).

### live

"Live" means against the real accounts and tools rather than stubs. The
live configuration is the reference repository beside this one, with its
real `meta-state/`. A configuration repository's `live` CI job is the
read-only job that validates, dry runs and strictly queries against the
clouds it declares (and OPA, in a tree that declares Okta groups) with
federated read-only identities, and never plans against remote state.
This repository's own `live` job has no cloud to reach: its frozen
fixture declares docker alone and POSIX groups, so `just fixture-live`
(an online validation, a dry run of every lifecycle and the modification
tests under docker) needs no cloud identity and no Okta credential. Live
is not
performing: a live job changes nothing, and `perform` is the one job with
a write identity. Read
[OPERATIONS.md, "This repository: the `live` job"](OPERATIONS.md#this-repository-the-live-job)
and the opening of [OPERATIONS.md](OPERATIONS.md) for the two trees.

### materialise

To materialise a generated root is to copy it into the private mirror
(`_private/`, beside `generated/` at the same depth) with every
`ENC[age:…]` marker replaced by its plaintext, so that a deferred command
runs against readable code while the committed emission carries only
ciphertext. It happens incrementally before each deferred command of a
root, needs the identity in `CSIS_CONFIG_IDENTITY`, and copies only
`.terraform.lock.hcl` back. `cs-image-system materialize <dir>` does it
by hand for debugging emitted code. It is not decryption of the tree:
the tree on disk never changes. Read
[OPERATIONS.md, "Encrypted values"](OPERATIONS.md#encrypted-values) and
[CONFIGURATION.md, "Encrypted values"](CONFIGURATION.md#13-encrypted-values).

### meta-state

Meta-state is the directory `<config root>/meta-state/`: the committed,
human-readable, public-safe records a run leaves for the next one, the
identity and storage read-models, lineage, pins, launch parameters, the
run journal, verifications, releases, generations and the rest. It lives
outside `generated/`, survives every wipe, and a reality-claiming record
is written only when the lifecycle's apply flag was on, so a recorder
never claims reality no apply produced. It is not terraform state, which
lives in each root's backend. Read
[packages/engine/README.md, "Meta-state"](../packages/engine/README.md#meta-state)
and [OPERATIONS.md, "Where state lives"](OPERATIONS.md#where-state-lives).

### mirror

The mirror (the private mirror) is `_private/`, the materialised copy of
`generated/` that every deferred command runs through and that the
packer and terraform tools write into between runs. It is never
committed (`ensure_ignored` keeps it in `.gitignore`), `just
mirror-clean` removes it, and a CI job removes it last even on failure.
The pages also say that a CI policy "mirrors" a user policy, meaning it
is derived from it rule by rule; that is a different sense. Read
[OPERATIONS.md, "Encrypted values"](OPERATIONS.md#encrypted-values) and
[materialise](#materialise).

### modification

A modification (a mod) is a declared change baked into an image after
the OS: an ansible playbook, a script, a list of scripts, or an `ensure`
line, declared under an image's `modifications:` and carried out by a
mod builder. Each mod is hashed by content, so the hash is part of the
image's fingerprint and a changed comment re-bakes; the modification
tests (`just test-mods --strict`) apply each mod twice in a container,
once to apply and once to prove idempotence, before any bake. A mod is
not a base image's vendor source or update policy. Read
[CONFIGURATION.md, "The modification item"](CONFIGURATION.md#73-the-modification-item-inside-an-images-modifications)
and [OPERATIONS.md, "The modification tests"](OPERATIONS.md#the-modification-tests).

### namespace

A namespace is the word that tells one plugin's registrations from
another's: every class a plugin registers (a builder model a `type:`
names, a builder, a version checker, an injected item model) is keyed
in the registry by its classification, the plugin's namespace and the
class's canonical name, and has a qualified form, `<namespace>/<name>`
(`aws-tofu-ebs-instance/tofu`). A plugin inherits its namespace from its
distribution name with the `cs-image-system-` prefix and the `-plugin`
suffix dropped (`aws-runtime`, `okta-opa`, `contract-example`; the
plugin the engine loads first registers under `engine`), or names one in its metadata; a
plugin with neither is refused when it is discovered. A namespace is not
something a tree has to write: a bare `type:` word resolves while one
class answers to it, whatever plugins carry it, and the qualified form is
needed only where different installed plugins register different classes
under one word, which `validate` says in one line naming every form. It
is not a classification (the kind a class registers under) and not an
alias (an extra name a tree gives its own builder). Read
[the registry](../packages/base/README.md#the-registry) and
[CONFIGURATION.md, 1.2](CONFIGURATION.md#12-type-aliases-and-is_default).

### nested run

A nested run is a whole run that another run starts as one of its
deferred steps, under a different overlay set. There is one today: the
transient-storage teardown, with which the `retention` lifecycle destroys
a storage an overlay declared on an ephemeral runtime, by running `run
storage --only none` once more without the declaring overlay, so that
the storage is undeclared there and its destroy passes the gate. It is
not a second process: the running process loads the second configuration
beside the first and runs it in the same process, and the two runs share
nothing in memory. It is still a run of its own in the records: its own
run id, its own entry in `meta-state/runs.yaml`, its own summary. A
runner script executed by hand runs the same line as a process of its
own. Read
[OPERATIONS.md, "Generation versus finalization"](OPERATIONS.md#generation-versus-finalization).

### overlay

An overlay is a YAML file merged over the configuration tree for one
invocation, named with the global `--overlay <file>`; the tree on disk
never changes. It can override `config:` keys (typically an `apply_*`
list), update a declared entry key by key, add a transient entry, or
`undeclare: true` one so that the run treats it as if it had left the
YAML. The reference configuration carries no overlays: a transient
declaration is the run's, not the tree's. Read
[CONFIGURATION.md, "Overlays"](CONFIGURATION.md#12-overlays).

### perform

To perform is to change reality: a real run (`--no-dry-run`) of the
lifecycles with their apply flags on, scoped to one runtime. `just
cloud-perform <rt>` is the performing run of the cloud change cycle, and
the `perform` CI job of a configuration repository is where `main`
records, performs on the runtime `PERFORM_RUNTIME` names, and records
again, with the write identity for that one step. Everything else in CI
is read-only; a dispatch enumerates unless it asks to record. Read
[OPERATIONS.md, "A configuration repository: the `perform` job"](OPERATIONS.md#a-configuration-repository-the-perform-job)
and [OPERATIONS.md, "The cloud change cycle"](OPERATIONS.md#the-cloud-change-cycle).

### pin

A pin binds a consumer to one build: an instance to a build of its
image's series, a child image to a build of its parent's series on a
runtime (the pin key is `<image>@<runtime>`). A consumer binds once, to
the series head, and stays pinned; only `upgrade`, a `follow` policy,
disposal or decommission moves a pin, one edge at a time, and every move
is journaled in `meta-state/pins.yaml`. The word also names
`.csis-version`, the release pin a configuration repository carries so
CI installs the same release the team took. A pin is not lineage, which
records what was built. Read
[packages/base/README.md, "Lineage"](../packages/base/README.md#lineage)
and
[DESIGN.md, "pins as truth"](DESIGN.md#2e-rulings-type-level-prerequisites-pins-as-truth-admin-keys-n10n12).

### public-safe

Public-safe is the property that nothing committed to either repository
holds what must never be public, and the scanner that proves it: refused
file names (plans, state, tfvars, keys), hard rules everywhere (a token,
a key body, an identity), soft rules outside prose and tests (an
address, a long base64 string), and an allow list kept by decision with
the reason. It runs in the pre-commit hook, in a `--commit` run, as
`just public-safe` and in CI's `verify` job, and every meta-state write
passes it. Both repositories are public by design. A value is allowed by
decision, never by bypassing the hook. Read
[OPERATIONS.md, "Public-safe and the hook"](OPERATIONS.md#public-safe-and-the-hook).

### the record

The record is `just record`: a dry run of every lifecycle, unscoped, its
emission and meta-state committed in the configuration repository (the
operator pushes). It is what the `perform` job makes first and last, so
that a record exists whatever happens in between, and what a failed real
run leaves on disk for the next record to commit. "The records" without
the article is `meta-state/` as a whole, and "a record" is one entry in
it. The record is not the golden (the tests' pinned emission) and not a
real run: it performs nothing. Read the `record` recipe in a starter
tree's [Justfile](examples/_skeleton/Justfile) and
[OPERATIONS.md, "A configuration repository: the `perform` job"](OPERATIONS.md#a-configuration-repository-the-perform-job).

### the reference

The reference (the reference configuration, the live configuration) is
the real configuration repository checked out beside this one as
`cs-image-system-testconfig`: a team's repository like any other, with
its own Justfile, workflows and `meta-state/`, whose cycles run from its
own checkout. This repository reads it only for its own live proofs
(`just cli …`, the copy legs of `full-test`), never for `just test`. It is
not the frozen fixture, which the tests own and which no run commits
into. A change that touches the reference is committed and pushed on its
`develop` as part of the same piece of work; its `main` is what its CI
performs on. Read
[OPERATIONS.md, "The frozen fixture and the reference configuration"](OPERATIONS.md#the-frozen-fixture-and-the-reference-configuration).

### release

Two releases share the word. A release of the system is a version of
the `cs-image-system` packages cut and tagged `v<version>` (`just
release <part> [--full]`), published to TestPyPI by the tag's push
(every release goes there, and only there, until 1.0), which a
configuration repository then takes. A release of an image is the
`release` lifecycle: an image that declares `release: {model}` is marked the current released build for
that model once its post-bake tests have a passing record, and
`require_released_builds` makes `validate` refuse an unreleased pin. The
page in hand makes clear which; a starter's `just release <runtime>` is
the performing run that makes image releases. Read
[OPERATIONS.md, "Post-bake tests and releases"](OPERATIONS.md#post-bake-tests-and-releases),
[OPERATIONS.md, "`just build`, `just release`, `just publish-tree`"](OPERATIONS.md#just-build-just-release-just-publish-tree)
and
[OPERATIONS.md, "Releasing until 1.0"](OPERATIONS.md#releasing-until-10).

### retention

Retention is the closing lifecycle that disposes of builds the
declarations no longer keep: `retention: {keep: N}` on an image keeps the
newest N builds of a series per runtime, an ephemeral runtime keeps
nothing baked there, and the one deferred step, `dispose image
--retention`, recomputes the plan at execution and disposes through the
sanctioned path. A build an instance is pinned to or was launched from is
retention debt: kept and reported. Retention never touches a declared
storage. Read
[OPERATIONS.md, "Retention and disposal"](OPERATIONS.md#retention-and-disposal).

### runtime

A runtime is a place images are baked and instances launched: an AWS
account, region and VPC; a GCP project and zone; or a container host's
daemon. Declared in `cfg/runtime-builders.yml` with a `type` the runtime
plugin registers, a runtime carries its credentials, its network facts,
its retention and whether it is ephemeral; a run is scoped to one
(`--only-runtime`, `--apply-runtime`) and the cloud change cycle acts on
one. A runtime is not a cloud: one cloud may hold several runtimes. Read
[CONFIGURATION.md, "`cfg/runtime-builders.yml`"](CONFIGURATION.md#4-cfgruntime-buildersyml)
and [DAILY_DRIVER.md, "What you are driving"](DAILY_DRIVER.md#0-what-you-are-driving).

### stage

A stage was the unit of planned work: a numbered plan, executed on its
own feature branch and landed as one squash-merge whose message is the
record. The word and its numbers appear in
[the stage index](CHANGES.md) and in commit subjects. Stages are
retired: the unit of planned work is a specification, one directory
under [specs/](../specs/README.md) holding what changes and why, for a
named user, and the acceptance it ends in. The branch and squash-merge
rules are unchanged; read
[OPERATIONS.md, "Branches"](OPERATIONS.md#branches).

### starter

A starter is one of the template configuration trees under
`docs/examples/` (`standard-aws`, `standard-gce`, `standard-docker`,
`standard-aws-posix`, `complete`): a Justfile, workflows, hook, guides,
`tfmodules/` and example declarations, shipped inside the release and
written into a new configuration repository by `cs-image-system
init-config`. Each is also published as a template repository at a final
release's tag. The starters are the source the release is built from and
the tests hold the built wheel to them. A starter is not the reference,
which is a real repository that once came from one. Read
[DAILY_DRIVER.md, "The configuration repository, from scratch"](DAILY_DRIVER.md#19-the-configuration-repository-from-scratch)
and [OPERATIONS.md, "Installing a release"](OPERATIONS.md#installing-a-release).

### the strict query

The strict query is `state query --strict`: every plugin asks its
provider what the system manages (images by lineage tag, storages by
name, groups by gid, memberships by API) and the result is diffed against
`meta-state/`; in strict form any drift class but `stale` refuses, and a
provider that cannot answer (`unavailable:`) refuses too, because it
cannot vouch. Every run executes the plain query first and refuses on
hard drift; the strict query runs before any cycle step and as the
`live` job's and `perform` job's post-condition. The report is expected
empty apart from `unavailable:` lines: every line is actionable, none is
known benign. Read it whole, never its tail. Read
[OPERATIONS.md, "The state query"](OPERATIONS.md#the-state-query).

### the take

The take is `just take <version>` in a configuration repository: the
whole walk of moving that tree onto a release in one box. Its first act
is the catch-up guard; then the release is installed, the files the
release owns are listed against the previous release, and the recipe
stops if any changed, because refreshing them stays by hand
(`init-config --force`, read the diff, `just take <version> patched`).
With nothing to patch it writes `.csis-version`, runs `just init` and
`just validate`, commits "Take <version>" and pushes `develop`; pushing
`develop` to `main` is its own act, because `main` performs. The take is
not the release: the release is cut here, the take is a team's act in
its own repository. Read the `take` recipe in a starter tree's
[Justfile](examples/_skeleton/Justfile) and
[DAILY_DRIVER.md, "The release, and how it reaches you"](DAILY_DRIVER.md#11-the-release-and-how-it-reaches-you).

### verify

Verify is used in four places, each a proof. `just verify` is an alias
of the bar. The `verify` CI job is the no-secret job of either
repository: the bar and public-safe here, an install, a parsing Justfile
and public-safe in a configuration repository. `verify instance` (`just
cloud-verify`) is the post-bake proof on a launched machine, whose
verdict lands in `meta-state/verifications.yaml` and which a release
requires. `verify login` is the login proof as a client or as a
workload. The sense is always a check whose verdict is recorded, never a
change. Read
[OPERATIONS.md, "This repository: the `verify` job"](OPERATIONS.md#this-repository-the-verify-job)
and [DAILY_DRIVER.md, "What specifies, and what tests it"](DAILY_DRIVER.md#5-what-specifies-and-what-tests-it).

### the walk

A walk is a document executed by a person typing from it, box by box,
to prove that the page says enough: the daily driver was walked from
nothing to running and back to nothing, and a release is walked through
its recipes. Where the page says too little the walker records a
finding, and the findings become stages and bundle items; the walk's
page is then frozen under `ATTIC/history/` as evidence, not documentation.
A walk is not a test suite: it proves the words, the suite proves the
code. Read
[DAILY_DRIVER.md](DAILY_DRIVER.md) (the text that is walked) and the
frozen [walk](../ATTIC/history/WALK-2026-10.md).

### workload

A workload is a non-human identity that logs in: CI presents GitHub's
OIDC token to the team's workload connection in Okta Privileged Access
(through the Okta plugin's `workload` commands; the plugin is released
from [its own repository](https://github.com/infrastructurebuilder/cs-image-system-okta)),
which maps it to the team's one workload role, and the identity lifecycle
makes a CI policy per managed group that mirrors the user policy. The
connection and the role are made by hand once and named in the group
builder (`workload_connection`, `workload_role`); `just ci-login-proof`
proves the login as a workload and `just opa-workload-probe` proves a
connection before it is activated. A workload is not a user: it has no
home, no keys and no roster entry. Read
[OPERATIONS.md, "CI logs in through the policy the system manages"](OPERATIONS.md#ci-logs-in-through-the-policy-the-system-manages)
and
[OPERATIONS.md, "A configuration repository: the workload probe"](OPERATIONS.md#a-configuration-repository-the-workload-probe).
