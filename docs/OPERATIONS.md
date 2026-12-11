# Operations

How to run cs-image-system and how to work on it. The first half describes
a run and the operator's cycles; the second half the developer's bar, CI,
and the rules. The [Justfile](../Justfile) and the CLI
([cli.py](../packages/system/src/cs_image_system/system/cli.py)) are the
authority; when this text and they disagree, they win. The operator's
half has been walked from nothing, step by step, against a released
system, so every recipe in it is one that has run. The stage index is
[CHANGES.md](CHANGES.md); the incidents are [INCIDENTS.md](INCIDENTS.md);
the vocabulary is [GLOSSARY.md](GLOSSARY.md).

Two trees matter everywhere below:

- **The live configuration** is its own repository,
  `cs-image-system-testconfig`, checked out beside this one. The Justfile
  reaches it at `../cs-image-system-testconfig`; `CSIS_CONFIG_ROOT`
  overrides. It stands alone: its `module_source_base` is its own
  `tfmodules`, a directory `init-config` writes into it from the release,
  so nothing in it reaches into this checkout. The side-by-side layout
  serves this repository's own proofs (`just cli ...`, `full-test`'s copy
  legs), not the configuration.
- **The frozen fixture** under
  [tests/fixtures/config/](../tests/fixtures/config/README.md) is owned by
  the tests. Nothing under `tests/` reads the live tree
  (`tests/test_fixture_independence.py` enforces it), and no run ever
  commits into the fixture. Its people are synthetic personas on example
  domains.

**Contents**

- [1. What a run is](#1-what-a-run-is)
  - [The command](#the-command)
  - [Lifecycles](#lifecycles)
  - [Phases and hooks](#phases-and-hooks)
  - [Generation versus finalization](#generation-versus-finalization)
  - [Dry run and real run](#dry-run-and-real-run)
  - [The runner scripts](#the-runner-scripts)
  - [The apply gate](#the-apply-gate)
  - [Scoping a run](#scoping-a-run)
  - [Transient declarations](#transient-declarations)
  - [When an image bakes](#when-an-image-bakes)
  - [How an image is named](#how-an-image-is-named)
  - [Where a vendor image comes from](#where-a-vendor-image-comes-from)
  - [When a bake fails](#when-a-bake-fails)
  - [Parent and image policies](#parent-and-image-policies)
  - [The power state belongs to the operator](#the-power-state-belongs-to-the-operator)
  - [A canonical hostname is claimed once](#a-canonical-hostname-is-claimed-once)
  - [What a machine answers to](#what-a-machine-answers-to)
  - [Instance generations](#instance-generations)
  - [CI logs in through the policy the system manages](#ci-logs-in-through-the-policy-the-system-manages)
  - [A model image, end to end: the second release](#a-model-image-end-to-end-the-second-release)
  - [Resizing a durable instance in place](#resizing-a-durable-instance-in-place)
  - [Replacing a durable instance: decommission and redeclare](#replacing-a-durable-instance-decommission-and-redeclare)
  - [A pool of names, each spent once](#a-pool-of-names-each-spent-once)
  - [Ephemeral instances](#ephemeral-instances)
  - [Post-bake tests and releases](#post-bake-tests-and-releases)
  - [Retention and disposal](#retention-and-disposal)
  - [Storages](#storages)
  - [`--commit`](#--commit)
  - [Meta-state (`<config root>/meta-state/`)](#meta-state-config-rootmeta-state)
  - [Ids are recorded once](#ids-are-recorded-once)
  - [Where state lives](#where-state-lives)
  - [Run outputs and exit codes](#run-outputs-and-exit-codes)
  - [The state query](#the-state-query)
- [2. The developer workflow](#2-the-developer-workflow)
  - [Setting up](#setting-up)
  - [The acceptance tests: `just test`](#the-acceptance-tests-just-test)
  - [`just full-test`](#just-full-test)
  - [The golden](#the-golden)
  - [What a run's log shows of the commands it ran](#what-a-runs-log-shows-of-the-commands-it-ran)
  - [`config-drift` and `fixture-live`](#config-drift-and-fixture-live)
  - [Public-safe and the hook](#public-safe-and-the-hook)
  - [The frozen fixture and the reference configuration](#the-frozen-fixture-and-the-reference-configuration)
  - [Branches](#branches)
  - [`just build`, `just release`, `just publish-tree`](#just-build-just-release-just-publish-tree)
  - [Releasing until 1.0](#releasing-until-10)
  - [Installing a release](#installing-a-release)
  - [The modification tests](#the-modification-tests)
  - [Writing a plugin](#writing-a-plugin)
  - [Recipe catalogue](#recipe-catalogue)
- [3. CI](#3-ci)
  - [The bootstrap: what CI needs, as terraform from an interview](#the-bootstrap-what-ci-needs-as-terraform-from-an-interview)
  - [This repository: the `verify` job](#this-repository-the-verify-job)
  - [This repository: the `live` job](#this-repository-the-live-job)
  - [This repository: the Publish workflow](#this-repository-the-publish-workflow)
  - [A configuration repository: the `verify` job](#a-configuration-repository-the-verify-job)
  - [A configuration repository: the `live` job](#a-configuration-repository-the-live-job)
  - [A configuration repository: the `perform` job](#a-configuration-repository-the-perform-job)
  - [A configuration repository: the workload probe](#a-configuration-repository-the-workload-probe)
  - [The AWS profile shim](#the-aws-profile-shim)
  - [Repository secrets](#repository-secrets)
- [4. The operator's cycles](#4-the-operators-cycles)
  - [Credentials contract](#credentials-contract)
  - [Encrypted values](#encrypted-values)
  - [`just cloud-preflight`](#just-cloud-preflight)
  - [The cloud change cycle](#the-cloud-change-cycle)
  - [GCE cost discipline](#gce-cost-discipline)
  - [Other CLI commands](#other-cli-commands)
  - [The gid shim](#the-gid-shim)
  - [Instance access and sizing](#instance-access-and-sizing)
  - [IAP sessions on GCE (`session_mechanism: iap`)](#iap-sessions-on-gce-session_mechanism-iap)
  - [Procedures](#procedures)
- [5. Rules](#5-rules)
  - [Identity](#identity)
  - [Applies](#applies)
  - [Network](#network)
  - [Secrets and publicness](#secrets-and-publicness)
  - [Configuration and tests](#configuration-and-tests)
  - [Container hosts](#container-hosts)
  - [Podman as the daemon](#podman-as-the-daemon)
  - [Cost](#cost)
- [6. Where things are](#6-where-things-are)

## 1. What a run is

### The command

```sh
cs-image-system --root-dir <config root> [--dry-run | --no-dry-run] \
    [--overlay <file>]... [--undeclare <kind>:<name>]... \
    run [identity] [storage] [base-image] [instance-image] [release] [retention] | --all \
    [--apply | --no-apply] [--commit | --no-commit] [--state-query | --no-state-query] \
    [--only <image>]... [--only-runtime <rt>] [--apply-runtime <rt>] \
    [--force-bake <image>]... [--allow-unscoped-bakes] [--allow-unpinned]
```

`just cli run …` runs the same command against the live configuration.
Nothing in a run waits on a terminal; every run is headless.

### Lifecycles

A run drives **lifecycles**, always in this order whatever order they are
named:

| Lifecycle | Generates | Its runner script applies |
| --- | --- | --- |
| `identity` | the identity roots: user lookups, OPA groups, policies, memberships, enrollment tokens | `apply_identity` |
| `storage` | one terraform root per storage builder | `apply_storage` |
| `base-image` | packer sources and build blocks for base images | bakes (no flag; see the bake rules) |
| `instance-image` | packer blocks for instance images, then the instance roots | bakes; `apply_instances` |
| `release` | the release read-model; one deferred `release --declared` step when an image declares `release:` | the declared-release step in any real run; the cloud-side marking of current releases under `apply_release` |
| `retention` | one deferred `dispose image --retention` step | runs last |

The four built-ins are an enum; `release` and `retention` are registered
lifecycles (`LifecycleSpec`, positioned `after` an existing one). A
plugin may register more. `--all` (or the name `all`) selects every
lifecycle, registered ones included.

Each requested lifecycle is wiped and regenerated under
`generated/<lifecycle>/`; every other directory is untouched, so a run of
`storage` alone leaves yesterday's `base-image` emission where it was.

### Phases and hooks

Inside a lifecycle the runner walks that lifecycle's **phases**: the
built-ins claim the five generation phases (user, group, storage, image,
instance) plus resolution before each. For every phase the runner fires
each builder's before hook, the phase's generation function, then each
builder's after hook. The phase enum (`ExecutionLifecyclePhase`) carries
more members than the built-ins use (`pre-`/`post-` variants, test,
commit, execution, verify, cleanup): they are extension points a
registered lifecycle may claim, and the runner script orders every
lifecycle's deferred commands by the enum's position.

Every builder emits files under `generated/<lifecycle>/` plus commands
split into **run-now** (`fmt`, `init`, `validate`) and **deferred**
(packer builds, `tofu plan`, the gate, `tofu apply`). The deferred
commands become the lifecycle's runner script.

### Generation versus finalization

Generation writes the emission and the read-models. Finalization is the
apply step: for each REQUESTED lifecycle, `generated/<lc>/run-<lc>.sh`
runs **iff it exists**. A lifecycle that deferred nothing leaves no
script and is a no-op (`no-script` in the summary). A script left behind
by an earlier run of an UNREQUESTED lifecycle is skipped loudly
(`stale-script-skipped`), never executed, because bare-bash execution
bypasses the builders' hooks and would change reality with no lineage or
meta-state record. `--no-apply` skips finalization entirely.

Under `--no-dry-run` a lifecycle generated in this run is executed
in-process with its builders' pre- and post-finalize hooks around each
phase; that is where packer manifests become image ids and instance
variables. The committed script is the faithful record of what
finalization executes.

The deferred steps that are the system's own commands (`cs-image-system
gate-plan`, `apply-check`, `prune-attachments`, `release --declared`, the
`state-migration`, `verify`, `dispose`, `unmount` and `identity-attributes`
steps) are executed by the running process **in that process**, over the
configuration it loaded at its start: a run loads the configuration once,
not once more per step. The `--root-dir`, `--no-dry-run` and `--overlay`
arguments such a line carries describe that very configuration and are
parsed and ignored in process. The committed script keeps the same lines
so a hand run of `run-<lc>.sh` still works; there, each `cs-image-system`
line is a process of its own and loads the configuration once per step,
as it always did. A command's own output (the gate's `Plan passes the
apply gate.`, `released: ...`) prints as it did; what differs is that it
is no longer a captured child's output.

One deferred step is a whole run of its own: the transient-storage
teardown in the closing phase of a run that declared a storage through an
overlay on an ephemeral runtime (`run storage --only none
--no-state-query --no-commit`). It is a nested run under a *different*
overlay set (the overlays that declared the transient storages are left
out, so the storages undeclare and destroy through the gate), and a
different overlay set is a different configuration, which the loaded one
cannot stand in for. The running process executes it **in that process**
too: it loads a second configuration from the line's own `--root-dir`,
`--no-dry-run` and `--overlay` arguments (for this one line they are
read, not ignored) and runs the storage lifecycle over it. So no deferred
step of a run starts another `cs-image-system` process. What to expect of
the nested run:

- **It is a run of its own, as the child process was.** It has its own
  start time and so its own run id, its own entry in
  `meta-state/runs.yaml` (written when it ends, before the outer run's),
  its transitions recorded in `meta-state/storage-state.yaml` under its
  own id, and its own `generated/run-summary.json`, which the outer
  run's replaces when the outer run ends. It regenerates
  `generated/storage/` without the transient storage, and reports the
  outer run's other runner scripts as `stale-script-skipped`, because it
  did not request those lifecycles.
- **The two runs share nothing in memory.** The outer run still declares
  the storage after the nested run destroyed it; what it loaded, what it
  queued and the directory it works in are as they were.
- **Its log lines are the outer run's log**, as they happen and at the
  outer run's level (`--verbose` on the outer run shows the nested run's
  DEBUG lines too). A child's output was shown only afterwards, as a
  captured tail.
- **What it prints on standard output goes to standard error**: its
  summary and its `Run ... completed` line. The outer run's standard
  output carries one summary, the outer run's own.
- **Its failure is the outer run's failure.** A nested run that ends
  nonzero fails the outer run's `retention` lifecycle, as a child that
  exited nonzero did. Ctrl-C during it interrupts both runs, and each is
  journalled as interrupted in the lifecycle it was in.

A process that has no in-process runner (an embedding of the base
package without the CLI) still starts each of these steps, the nested run
included, as a process of its own.

### Dry run and real run

The global `--dry-run` is **on by default**. A dry run generates
everything, initialises every terraform root with `init -backend=false`
(providers and validation only; the remote state, which holds decrypted
values, is never touched), and the apply step only *enumerates* what each
runner script would execute. Bake plans are computed and logged; pins
move nothing; records are not forgotten. `--no-dry-run` performs it.

A real run's `init` is `init -reconfigure -backend-config=<file>` when a
backend is registered for the root: the state is remote, so there is
nothing to migrate.

### The runner scripts

`generated/<lifecycle>/run-<lifecycle>.sh` is self-contained:

- it `cd`s to its own directory and defines `CSIS_ROOT` as the
  configuration root **relative to the script**; every root-based
  argument (`--root-dir`, `--overlay`) is rendered as `"$CSIS_ROOT"` or
  `"$CSIS_ROOT/<rel>"`, so a committed script names no machine's absolute
  path and runs from any clone;
- it performs its own `init -input=false -reconfigure [-backend-config=…]`
  before each plan, so a fresh clone with no `.terraform/` can run it;
- it runs under `set -euo pipefail`; the first failure stops it.

The scripts are the record of what changed reality. Nothing changes a
recorded resource by hand.

### The apply gate

Every terraform root's deferred sequence is:

```text
rm -f tfplan
tofu init -input=false -reconfigure [-backend-config=<root>.tfbackend.hcl]                                                    (a migrating root instead: state-migration begin, then init -migrate-state -force-copy)
cs-image-system prune-attachments --builder <group builder> ...                                                                 (identity roots only, every run: it asks the state, and after its own backup removes from it an unmanaged group's module and the attachments OPA no longer holds)
tofu plan -input=false -out=tfplan [-replace=…] [-var=…]
cs-image-system gate-plan --planfile tfplan --tofu <tofu> [--allow-destroy <addr>]... [--require-unmounted <inst>:<storage>]...
cs-image-system state-migration finish --workspace <root> ...                                                                   (a migrating root only, after the gate)
cs-image-system apply-check --lifecycle <key> --root <root> --root-alias <runtime> [--overlay <file>]... [--apply-runtime <rt>]   (only when an apply is emitted)
tofu apply -input=false tfplan                                                                                                   (only when an apply is emitted)
```

- `rm -f tfplan` first, and `gate-plan` refuses a planfile older than the
  root's newest `*.tf` (exit 3, `STALE PLANFILE`): a failed plan can never
  hand the gate a previous sequence's file.
- `gate-plan` fails (exit 3, `DESTROY NOT WHITELISTED`) unless every
  planned destroy is whitelisted by `--allow-destroy`. The only
  whitelisted destroys are operation-driven: an instance replacement from
  `upgrade instance` or a `follow` policy, together with the replaced
  instance's volume attachments (they bind the volume to the instance's
  id, so the instance cannot be replaced while they stand), an instance
  that was decommissioned (removed from the YAML, or undeclared for the
  invocation), a storage whose requested state is `destroyed` or
  `archived` or that is no longer declared, and an attachment whose
  detach was unmounted first. `--require-unmounted` refuses (exit 3,
  `DETACH NOT UNMOUNTED`) without a successful receipt.
- `apply-check` re-reads `cfg/_config.yml` (and the run's overlays) at
  EXECUTION time and exits 3 when the flag is off *now*, so a script
  generated under yesterday's flags cannot apply under today's. A
  vanished overlay is a refusal.
- `apply` runs the very plan file the gate passed.
- A deferred command that exits non-zero or raises is logged as
  `[<lifecycle>/<phase>] command failed` or `command returned <rc>`,
  marks the lifecycle's apply `failed` in the summary and the journal,
  and the run exits 1; later lifecycles are not attempted.
- The deferred system-CLI steps verify as they go: `verify instance`
  (the runtime's checks, the booted image against the pin or the series,
  the declared post-bake tests; a failed one stops the runner unless
  `--record-only`), `verify assert` (the last verdict must be ok),
  `unmount storage` (a receipt, and a raise on failure), `release
  --declared` (each target re-evaluated at execution), `dispose image
  --retention` (recomputed at execution; debt logged),
  `prune-attachments` and the state backup (an uninitialised root, a
  failed pull or a location with no state stops the runner before any
  `state rm`), `state-migration begin` (the new location must be empty
  or hold this lineage) and `finish`.
- After a real apply, and never in a dry run, the lifecycle's after-apply
  hooks run in order, each gated on its lifecycle's apply flag:
  `record_storage_transitions` (requested states become authoritative
  for the roots that applied), `mark_launched` (the `launched` marker; a
  generation opens `inferred`; a replaced machine's old registration is
  retired), `forget_decommissioned` (pin, launch parameters and
  registration of an undeclared instance whose root applied; generation
  closed `decommission`), `forget_ephemerals` (generation closed
  `ephemeral`; a `teardown` policy's failed verdict raises here),
  `record_detachments`, `register_provider_aliases`,
  `reconcile_generations` (the provider's instance id confirms, adopts
  or replaces the open generation) and `reconcile_workload_access` (the
  CI login policy per managed group; a failure is an ERROR, never
  fatal). Every outcome is a log line and a meta-state write.

Applies are opt-in per lifecycle in `cfg/_config.yml`:

```yaml
config:
  apply_identity: false    # identity roots (OPA groups/policies/membership)
  apply_storage: false     # storage roots
  apply_instances: false   # instance roots (launches machines)
  apply_release: false     # the release lifecycle's artifact marking
```

Each flag is `true` (every root of the lifecycle applies), `false`, or a
**list of root names and/or runtime names** that scopes the apply to
those roots; the other roots of the lifecycle still plan and gate:

```yaml
config:
  apply_storage: [gcp-pd]            # by storage builder name
  apply_instances: [gcloud-east1]    # by runtime: the tofu-gce root only
```

`run --apply-runtime <rt>` sets `apply_storage` and `apply_instances` to
`[<rt>]` for the run and the generated `apply-check` carries
`--apply-runtime <rt>`. Bakes have no apply flag: the bake selector is the
bake control.

### Scoping a run

- `--only <image>` (repeatable) restricts the BAKE surface to the named
  images: sources, build blocks and bake scripts exist for nothing else.
  Unknown names fail loudly, and first: the name check is the first
  thing the run does, so a refused run has generated, written and
  recorded nothing -- no `generated/run-summary.json`, no journal entry
  in `meta-state/runs.yaml`, no on-summary notification. The refusal is
  printed (the summary on standard output, `Run <id> FAILED: --only
  names unknown image(s): ...` naming the known names too) and the exit
  code is 1; correct the name and run again. `--only none` bakes
  nothing: the terraform roots alone, for a launch or teardown that must
  not re-bake.
- `--only-runtime <rt>` generates and plans **no other runtime's** storage
  or instance root (their plans can only fail or waste time). Alone, it
  makes the bake surface every image baked on that runtime. Beside
  `--only` it **narrows**: the bake surface is the named images on that
  runtime and nothing else, and a name it cannot honour -- not baked on
  that runtime, written `@` another runtime, or `none` beside names -- is
  refused before anything is generated (exit 2), every such name listed
  at once. The pair narrows rather than unions, so a run naming two
  images bakes those two and no other due image of the runtime
  ([INCIDENTS.md](INCIDENTS.md#a-run-naming-images-also-planned-every-due-image-of-the-runtime)).
  A list-valued
  `apply_*` flag alone is not such a scope: under it every root still
  plans and gates.
- `--apply-runtime <rt>` lets that runtime's storage and instance roots
  apply **and implies `--only-runtime <rt>`** unless `--only` or
  `--only-runtime` is given; the bake plan then reads
  `skip: outside the apply scope` for the other runtimes.
- The run's **apply scope** is the set of runtimes named by
  `--apply-runtime` and by list-valued `apply_*` flags (a root name counts
  as its runtime; `true` means the whole lifecycle, no scope; a pure bake
  run has no scope). When the scope is a proper subset and the bake plan
  would still bake outside it, a `--no-dry-run` run **refuses before any
  bake**, naming the images and the way out (`--allow-unscoped-bakes`, or
  an explicit `--only`/`--only-runtime`); a dry run warns. Bakes are
  additive and never gated by apply flags; this is a scope check.
- The terraform roots are never filtered by `--only`: every non-destroyed
  instance exists in its runtime's root because that is what the
  declarative configuration says. Decommission by editing the YAML (or
  `--undeclare`).
- `--base-only` (global; on `build-all` and `generate`) selects the
  base-image lifecycle alone, the same as `run base-image`.
- `--force-bake <image>` (repeatable; `all` = the run's whole surface)
  bakes even when current.

Baking a few named images on one runtime, with only that runtime's roots
planned, is the two flags together (the dry form first, as always):

```sh
just cli --locked --dry-run run base-image instance-image \
  --only basic-rh-10-posix --only imgfile-posix-proof --only-runtime aws-east2-runtime
just cli --locked --no-dry-run run base-image instance-image \
  --only basic-rh-10-posix --only imgfile-posix-proof --only-runtime aws-east2-runtime --commit
```

The bake plan then says `bake:` for the two series and `skip: not
selected (--only)` for everything else. The per-runtime spelling
`--only <image>@aws-east2-runtime` alone bakes the same two but plans
every runtime's roots.

### Transient declarations

`--overlay <file>` (global, repeatable) merges a file over the
configuration tree for that invocation only: its `config:` keys override
`cfg/_config.yml`, its `instances:`/`storages:` entries update the
same-named declaration key by key or add one, and an entry
`{name: X, undeclare: true}` removes the tree's declaration for that
invocation. The tree on disk is never changed; the run summary records the
overlay paths; the generated `apply-check` carries `--overlay <file>` so
the script re-reads the same overlay at execution, and a vanished overlay
refuses. `--undeclare <kind>:<name>` (global, repeatable) is the undeclare
form as a flag, e.g. `--undeclare instance:gce-test`: the instance
decommissions through the gate exactly as if its entry had left the YAML.

The live configuration carries **no overlays**: an overlay does nothing
unless an invocation names it, a missing one is a refusal, and no recipe
names one. The overlays the tests use live in the frozen fixture
(`tests/fixtures/config/overlays/`); the overlays of past live proofs are
kept as evidence under [history/overlays/](../ATTIC/history/overlays/README.md).

### When an image bakes

A run bakes an image on a runtime only for one of these reasons, and the
bake plan (logged, and in `run-summary.json`) names it per
`<series>@<runtime>`:

- no build of the series on that runtime yet;
- its **inputs changed**: the recorded `input_fingerprint` of the series
  head differs from the one the tree computes now. The fingerprint covers
  the series, the parent image's own fingerprint (its content on that
  runtime, computed from the tree, never the parent's build id: on an
  ephemeral runtime retention disposes the base build every cycle, so a
  fingerprint over the build id would make the plan and the record
  disagree and the child re-bake every cycle;
  [INCIDENTS.md](INCIDENTS.md#a-follow-image-re-baked-every-cycle-on-the-ephemeral-runtime)),
  the capability stamp, every
  modification's content hash, the in-bake tests and the bake disk size;
  for base images also the declared vendor source, the admin user and
  keys, and the update policy. It excludes machine type, preemptible, IAP,
  ssh username, run ids and timestamps, and which BUILD of the parent the
  bake is from: that is the pin's business, and a moved pin is the next
  reason. Vendor-family *movement* is excluded too: the declared reference
  is hashed, not what it resolves to today. A build adopted with `state
  import` records only the first 16 characters of the fingerprint (its
  tag's) and counts as current when they match, so an adopted series is
  not re-baked on every run;
- its **parent moved** under `parent_policy: follow` (the pin behind the
  parent series' head, the condition the state query reports as `stale`):
  judged before the fingerprint, so a parent re-baked from identical
  inputs (a `refresh_days` refresh) is still followed; a parent that bakes
  in the same run counts as a move (`parent … re-bakes this run`);
- `update.refresh_days` on the OS builder is due: the head is at least
  that many days old (package updates are invisible to the fingerprint);
- `--force-bake` named it.

Otherwise the plan says `skip: current (build …)` and the image leaves no
bake surface: a second `run --all` on a converged tree bakes nothing.

After a change to the fingerprint recipe itself,
`lineage restamp --runtime <rt> [--series <s>]... [--commit]` records the
tree's current fingerprint on each series head whose recorded one predates
the change (the previous value kept under `fingerprint_restamped`) and
re-tags the cloud image, so unchanged images are not re-baked once.
The fingerprint it records is the one the code RUNNING computes, so the
committing form (`--no-dry-run ... --commit`) is held to the tree's pin
as a committing run is ([`--commit`](#--commit)): made by anything but
the release `.csis-version` names, installed from an index, it is refused
before it computes or writes anything (`lineage restamp --commit:
REFUSED unpinned`), because the pinned release may not agree with the
fingerprints unreleased code records and would then bake those images
again. `--allow-unpinned`, or `CSIS_ALLOW_UNPINNED=1`, goes on and says
so in one line. The dry form, which only reports the plan, is not held.

### How an image is named

A tree can say what its builds are called. Every build of
an image on a runtime is named `<prefix>-<timestamp>`: the timestamp is
the run's in the tree's `dateformat`, and the prefix is the image's
`output_image_name` on that runtime when one is declared (its own
`runtimes[]` entry; for a base image the OS builder's entry, else the OS
builder itself; CONFIGURATION 5.5 has the precedence and the rules), else
the default shape: `<image>-<image builder>`, and for
a base image `<OS builder>-<runtime>`. The packer source writes the full
name (`ami_name`; on GCE `image_name` after GCE's rules), and the deferred
image lookup finds a build that has not happened yet by `<prefix>*`: an
instance root's `ami_name_pattern` when no pin stands, and an instance
image's parent lookup. Nothing else reads the name: lineage, pins,
release, retention, disposal and the state query go by the `csis_series`
tag and the recorded build ids, which is why a declared name changes no
record and re-bakes nothing by itself. `validate` refuses a prefix that
carries the run's timestamp, two prefixes on one runtime of which one
begins the other as the runtime makes them, and a full name the runtime
cannot take, and prints one line per image and runtime with the prefix
and whether it was declared. A declaration renames every future build on
that runtime; on a guarded runtime the packer source moves, so the record
that lands it needs the operator's own `just record` before `main` moves
(DAILY_DRIVER, `runtime-unchanged`).

### Where a vendor image comes from

A base image's vendor source is resolved through the
image-source catalog (CONFIGURATION 5a): the release's catalog for every
family the plugins serve, the tree's `cfg/image-sources*.yml` landing on it
by family and version, the OS builder's own `query` and its runtime entry's
landing on that, key by key, all in the system's query vocabulary, and the
runtime translating the result to its own words last. `validate` refuses an
unknown key, an entry with no source for its runtime's type, and a key the
runtime cannot translate, naming the entry each time, and prints one line
per entry with the query in both vocabularies, so what will be asked is on
screen before anything runs. The fingerprint hashes the effective query,
so a source that moves in the catalog re-bakes the base, as a moved
declaration does. A tree whose records predate the catalog sees every
base's fingerprint move once, and `lineage restamp` re-stamps its
standing builds without a bake ([CHANGES.md](CHANGES.md#s106)). What a
family IS (`is:` in the catalog) is what the bake user, the
session agent, the in-bake tests and the modification tests' stand-in
container read: `alma-linux` is baked as `rhel` and tested on
`almalinux:<version>`.

The vendor image's own package sources are kept, with one exception: a
Debian version that Debian has retired (one in the record the default
OS plugin ships,
[`debian-retired.yml`](../packages/default-os-plugin/src/cs_image_system/default_os_plugin/data/debian-retired.yml),
which alone says which versions those are) has moved its packages to
`archive.debian.org`, so every bake whose chain root is such a version
points the build machine at the archive in the settle step, after the
wait for the machine's own first boot and before the runtime's settle
commands and every later package command, and the modification tests'
stand-in does the same before its preparation for ansible. An image
baked before that rule is mended at its next bake; one INFO line per
version says the version is retired and receives no further security
fixes. What is written, and why each line is there:
[CONFIGURATION 5.6](CONFIGURATION.md#56-a-retired-debian-version).

### When a bake fails

A packer build that fails stops its lifecycle: the run ends `Apply
failed for lifecycle <lifecycle>` and exits 1, and nothing after the
failed command runs. The builds that completed before it are kept
anyway. Packer writes a build into its block's manifest only
after the build -- its in-bake tests included -- succeeded, so after the
failure every builder records what its manifests hold, exactly as a
successful phase would. A warning names them:

```text
<image builder>: the phase failed; recorded the <n> build(s) that completed before it did: <image> -> <build id>, ...
```

The failed series gets no build and stays due, so the next run bakes it
again; nothing is left foreign. Each bake first removes the manifests
earlier runs left in its block directories -- the private mirror keeps
what the tools wrote between runs, and a failed block writes no new
manifest -- so an old run's artifacts can never be recorded as this
run's.

A failed run does not commit: its records are in `meta-state/` on disk,
and `just record` (in CI, the `perform` job's closing record) commits
them, as after any run.

The completed builds are recorded because an image that stands in the
cloud unrecorded is `foreign` to the state query, and a `foreign` line
refuses every strict preflight until it is dealt with
([INCIDENTS.md](INCIDENTS.md#orphan-amis-from-failed-and-unrequested-bakes)).
The way out for an image that does stand unrecorded (baked by hand, or
by a run that died before recording) is `state import` ("The state
query"), which adopts it; an adopted build of today's inputs then
counts as current and is not baked again.

### Parent and image policies

An instance image declares `parent_policy: pinned` (default: it bakes from
its pinned parent build until an explicit `upgrade image`) or `follow` (a
newer parent head re-bakes it in the same run and moves the pin, logged as
`op: follow`; the pin moves when the bake is recorded, never in a dry
run). An instance declares `image_policy: pinned` (default) or `follow` (a
newer image head plans the gated replacement; the pin moves after the
apply). A pinned child whose parent head has moved is reported by the
state query as `stale`: informational, never hard.

### The power state belongs to the operator

An instance is CREATED running -- that is what applying the IaC means --
and after that the system never forces it back to running. If you switch a
machine off, nothing here switches it on again behind your back, and
nothing calls it drifted for being off. Its pinned build, its mounts and
its registration in its group's server registry are all still true; they
simply cannot be re-read while it is off, and the state report says so in
those words:

    note: instances/coops-model: STOPPED (switched off; not drift); its
    pinned build ami-078... mounts and registration all still stand and
    are simply not readable while it is off

That line is a `note`, a third category beside `drift` and `unavailable`.
It is deliberately none of the others: `unavailable` means a provider
could not answer, and reporting your own decision as a failure to answer
would be the records lying about a stopped machine
([INCIDENTS.md](INCIDENTS.md#a-stopped-machine-was-reported-as-the-provider-could-not-answer)).
A builder that cannot be asked at all (its plugin has no lookup) is
`unavailable` too, as `<kind>/<builder>: cannot be queried (...)`, never
left out of the report in silence, because a storage nobody can ask (a
Filestore, say) could otherwise never read as missing.

**"Cannot answer" is not "stopped."** The runtime hook
`query_instance_power_state` returns the system's own vocabulary --
`running`, `stopped`, `suspended`, `starting`, `stopping`, `absent`,
`unknown` -- or `None`, which means only that this runtime could not find
out. Nothing infers a state from `None`. Each cloud's spellings are mapped
inside its plugin, which matters more than it sounds: GCE's `TERMINATED`
means STOPPED and the machine can be started again, while EC2's
`terminated` means the machine is gone. No caller reads a provider's word.

**Starting a machine is a bounded exception.** Only work that NEEDS a
running machine may start one -- verification and the post-bake tests; a
bake does not -- and when it does, it says so:

    coops-model is STOPPED (switched off; not drift); STARTING it because
    verifying instance coops-model. It will be stopped again when that is done.
    ...
    coops-model: work finished (verifying instance coops-model); stopping it
    again, which is how it was found.

It waits for the machine to be genuinely reachable rather than trusting
the provider's `running`, and it puts the machine back whether the work
passed, failed or raised. If the restore itself fails you get an ERROR
naming the machine and saying it is now running and must be stopped by
hand -- the one case where you are left with something to do.

If a machine is off and its runtime cannot start it, the work is SKIPPED,
not failed, and nothing is recorded: no verdict was reached. A skipped
verification does not overwrite the last real one.

**On a docker runtime** the same rule is a property of how the container
is declared, not of a hook alone. The instance root declares the container
with `must_run = false`, so an apply that finds it stopped leaves it
stopped, and with the restart policy `unless-stopped`, so a daemon that
restarts brings back what was running and nothing else. The runtime's
power vocabulary is mapped inside its plugin as the clouds' are: `running`
is running; `exited` and `created` are stopped; `paused` is suspended;
`restarting` is starting; `removing` is stopping; absent is absent. The
note for a stopped container is the same `note: ... STOPPED (switched off;
not drift)`, and a run that finds one says `waits for a run that finds it
running` for the things only a running container can answer (the launch
marker, the mounts, the accounts). Verification may start it and stops it
again, as above.

### A canonical hostname is claimed once

The name an instance is given at boot (`hostnamectl set-hostname`) is the
name it is registered under in its group's **server registry**: one entry
per machine, saying which machine answers to which names. Which registry
that is depends on the identity that owns the instance's image:

- **An Okta group's machine** enrolls in OPA under that name (its sftd
  agent does it at boot), and `sft ssh <name>` resolves against OPA's
  registry. OPA keeps the registry; the system reads it and retires
  entries from it through the OPA API.
- **A POSIX group's machine** has no outside service that knows it, so
  the POSIX group builder keeps its registry in the configuration's own
  records, `meta-state/servers.yaml`, one entry per machine (`id`,
  `hostname`, `address`, `canonical_name`, `alt_names`, `instance_id`,
  `instance`, `registered_run`). An applying run registers each launched
  machine of a POSIX group there, from the runtime's own report of the
  machine (its provider id and address), under the hostname it booted
  with. A machine launched before this registry existed is registered by
  the first applying run that finds it launched, with no relaunch; a
  launch that never came up (the runtime reports no machine) registers
  nothing. A machine whose runtime cannot say which machine it is (it
  cannot report a provider id) is not registered either, and no id is
  invented for it: the run says so at WARNING (`Instance <n>: its
  runtime cannot say which machine it is, so it is NOT registered ...`),
  and its hostname is not claimed, so a second machine under that name
  would not be refused. Every runtime the system ships reports its
  machines. The log says each registration
  (`Instance <n>: registered as '<h>' (<id>) in group '<g>''s
  registry`), and the record is committed with the rest of meta-state
  ([Ids are recorded once](#ids-are-recorded-once) describes it beside
  the id record).

The rules below are the core's, asked through the same registry questions
of either builder, so they hold for a POSIX group exactly as for an Okta
one. They keep one name meaning one machine:

**The registration goes with the machine.** A decommission drops the
instance's pin and launch parameters and retires its registration too --
the third record of the same launch, and the one that would otherwise
outlive the machine and leave several entries answering to one name, only
one of them live
([INCIDENTS.md](INCIDENTS.md#three-registrations-of-one-hostname-in-opa-one-live)).
A replacement retires the old machine's registration when the new machine
launches, and an ephemeral instance's teardown retires its registration as
a decommission does (for an Okta group too: a torn-down ephemeral
machine's OPA entry is retired). The log says how many went:
`Instance <n>: retired <k> registration(s) of '<h>' in group '<g>' (<ids>)`,
naming each entry retired. A retirement that fails is an ERROR naming the hostname, never a silent
skip: the forget still happens, but the log says the registration was NOT
retired and what to do about it:

```text
Instance <n>: its registration as '<h>' was NOT retired (<error>); a stale registration will answer to that name until you <remedy>
```

The remedy is `deregister it by hand` for OPA's registry (the path is at
the end of this section) and `remove its entry from
meta-state/servers.yaml (group '<g>') by hand` for a registry kept in the
records: delete that machine's entry from the group's list and commit the
file. The ids of the machine's users and groups are not touched by any of
this; they stay recorded ([Ids are recorded once](#ids-are-recorded-once)).

**A run that can launch refuses a claimed name.** Before the instance-image
lifecycle applies, every declared instance's hostname is checked against
its group's registry. An unlaunched instance whose name is already
registered is refused, naming the record; a launched one with more than one
registration is refused too, because a login by name cannot choose between
them. The check runs ONLY when a launch is actually possible -- the
lifecycle requested, `apply_instances` on, and not a dry run -- so a dry
run never asks the registry (not OPA, and not the recorded one either) and
cannot refuse on its silence
([INCIDENTS.md](INCIDENTS.md#a-dry-run-asked-the-hostname-registry)).
And a registry that cannot be asked is a refusal saying the claim *could
not be checked*: silence is not a free name (the same rule the power-state
query follows). For OPA that is an unreachable service, which is exactly
when a duplicate would otherwise slip through; for a recorded registry it
is a `meta-state/servers.yaml` that cannot be read, which is refused the
same way rather than read as empty.

**A name the machine cannot take is refused at validate.** RFC 1123 caps a
hostname label at 63 characters of letters, digits and hyphens, not
starting or ending with one; Okta documents no limit of its own. Without
the check the failure is silent -- the boot line ends in `|| true`, so an
invalid name would leave the machine under the hyperscaler's name
(`ip-10-26-34-156`); an Okta group's machine would enroll in OPA as that,
and `sft ssh` would find nothing while every step reported success
([INCIDENTS.md](INCIDENTS.md#an-invalid-hostname-failed-silently-at-boot)).

**The canonical name carries the generation**: a new
machine is named `<declared>-NNN`, the declared name plus its generation
zero-padded to three digits -- `coops-model-001`, `coops-model-054`,
`coops-model-256`; the pad is a minimum width, so generation 1000 renders
`-1000`. An ephemeral instance counts on its own counter, so a standing
machine's number never moves because a throwaway was spun up under the same
name. The number is decided ONCE, at render time -- the durable count plus
one when this run launches a new machine (never launched, decommissioned,
or being replaced by an `upgrade` or a follow) -- and the ledger opens
exactly that generation after the apply.

**A machine that stands keeps the name it booted with.** Nothing renames a
running machine: the name changes only inside a replacement, which is
exactly when immutability lets it change. That also grandfathers a machine
launched by an older tree, before the suffix existed -- `coops-model`,
adopted as generation 1, stays `coops-model` until its first sanctioned
replacement, and then becomes `coops-model-002`.

The bare declared name comes back as an alias of the new machine (next
section): on an Okta group's machine an `AltNames` entry, so `sft ssh
coops-model` keeps working; on a POSIX group's machine a name in its
registry entry's `alt_names`. It points at the machine that stands once
the previous generation's registration is retired, and the suffixed
canonical name works regardless. The state report notes a machine whose
registered name is not the one its generation booted with -- the silent
`hostnamectl ... || true` failure, made visible.

To deregister by hand from OPA's registry, servers live under the
RESOURCE GROUP:
`/v1/teams/<team>/resource_groups/<rg>/projects/<project>/servers/<id>`
(`DELETE` answers 204). The team-level `/projects/...` path answers
`401 Missing capability`, and the printed name `coops_rg_login` is not the
project id. To retire an entry by hand from a registry kept in the
records, edit `meta-state/servers.yaml`: under `servers`, the group
builder's name, then the group's name, delete the list item whose
`hostname` is the stale name, and commit the file. Nothing else reads a
copy of it, so the next run sees the name as free.

### What a machine answers to

A machine answers to the names its registry entry carries: its hostname
(the canonical name it booted with) and its aliases. How a person reaches
it by one of those names depends on the identity, as the registry does
([A canonical hostname is claimed once](#a-canonical-hostname-is-claimed-once)).

**An Okta group's machine.** `sft ssh` resolves a name against the OPA
registry in a fixed order: the server id or canonical name, then the
**cloud instance id**, then the hostname, then `AltNames`, then the
address. Two of those come for free -- sftd reads the instance id from
IMDS at enrollment, so `sft ssh i-0169f82844f4cc08d` and `sft ssh
10.26.34.156` both reach `coops-model` with nothing configured. The one
name that does NOT resolve is the provider's own hostname,
`ip-10-26-34-156`, because the launch script overwrites it with the
declared name before sftd enrolls.

**A POSIX group's machine.** Nothing on it resolves names: a person logs
in with ssh through the runtime's session tunnel, by instance id
([DAILY_DRIVER.md, section 3.1](DAILY_DRIVER.md#31-a-group-and-its-access)).
Its registry entry in
`meta-state/servers.yaml` is still where its names are claimed, so the
same rules keep two machines from taking one name, and the entry records
the names the machine answers to, for a person and for the state query.

**The system gives the lost names back after launch**: an applies-on
instance-image run finds each launched instance's provider hostname from
the runtime (with the bare declared name and the pool alias, the names a
generation suffix or the boot script took away), checks each label against
every name the group's registry already answers to (hostnames, canonical
names, alt names) and every name the configuration declares, and gives the
free ones to the machine. The two kinds of registry differ only in where
the names are written:

- **OPA's registry**: as an `AltNames` entry in `/etc/sft/sftd.yaml` on
  the machine, over the runtime's session command, restarting sftd only
  when the block actually changed. That needs the machine RUNNING.
- **A registry kept in the records**: into the machine's entry, as its
  `alt_names`. Nothing runs on the machine, so its power state is not
  asked and a machine launched this run is not waited for: the run
  registers it first, then records its aliases.

The log says which alias went on, or why it did not:

```text
Instance coops-model: now also answers to ['ip-10-26-34-156'] (the identity agent restarted)
Instance pxbox: now also answers to ['ip-10-26-34-157', 'pxbox'] (recorded in group 'pxgroup''s registry)
Instance coops-model: alias 'ip-10-26-34-156' SKIPPED -- already claimed by 772d4058… (the registry would resolve it to that record, or refuse as ambiguous)
```

A collision is always skipped, for either registry, because a registry
ranks a record's hostname above another record's alt names: a colliding
alias would resolve to a dead machine, or make the name ambiguous and
refuse -- worse for both than no alias. An Okta group's machine that is
off is left off (an alias is not worth starting one for); the alias goes
on at the next run that finds it running. A registry that could not be
asked (OPA silent, or `meta-state/servers.yaml` unreadable) skips every
alias that run: silence is not a free name.

A machine the registry does not list is passed over the same way. The
system finds a machine's own record by its cloud instance id (the one
sftd enrolled with, or the one the run registered it under); that record
is what the names are judged beside (the aliases it already carries are
kept, every other record's names are claims). A running machine with no
such record is not registered -- on OPA, its first boot did not finish,
or it enrolled somewhere else; in the records, its registration did not
happen (the log said why) -- so nothing is written, and the log says so
in one INFO line:

```text
Instance coops-model: not listed in its group's server registry (group 'coops'; it has not enrolled); its provider alias waits for a run that finds it listed
```

The aliases go on at the next applies-on run that finds the record.
`state query` shows whether it is there: the machine's
`reality.instances` entry has no `registered_as` until it is. An Okta
group's machine launched by THIS run is different: the run waits for it,
bounded (five minutes for the machine to answer, five more for its record
to appear), because sftd enrolls a minute or more after boot; when the
wait runs out the log says `not enrolled within 300s of its launch; no
alias this run` at WARNING.

The state report shows what each machine answers to under `reality.instances`
(`instance_id`, `provider_hostname`, `registered_as`, `alt_names`) and notes
a running machine whose alias is not yet there. Nothing about aliases is
written to the launch parameters -- they are discovered after boot, and the
registry entry is the record: OPA's, or the machine's entry in
`meta-state/servers.yaml`.

**When `sft ssh` fails, `sft resolve` first.** A name that resolves with an
old `LastSeen` is a machine that is switched off, and `sft` reports that no
more helpfully than an unknown name; `state query` says "STOPPED (switched
off; not drift)" in words.

### Instance generations

A generation is one machine. It opens when a machine comes into being and
closes when THAT machine is destroyed; storage uses the same word for the
same thing. `meta-state/instance-state.yaml` holds, per
instance name, two counters (`durable`, `ephemeral`), the open generation --
its number, kind, the run that opened it, the provider's instance id once
seen, and a SNAPSHOT of the launch parameters it booted with -- and a
history nothing is ever deleted from. `launch-params.yaml` keeps holding
what the current machine booted with; the two files divide exactly as
`storage.yaml` and `storage-state.yaml` do, and the counter is never in the
launch-params record (it would read as a changed launch parameter and refuse
the very replacement that bumped it).

**A container's identity is its id.** On a docker runtime the provider's
identity for the machine is the container id the daemon reports, read by
`docker container inspect` after the apply, and the canonical hostname is
`<name>-NNN` as on the clouds. A container that is re-created (an upgrade, a
`-replace`) is a new generation with a new id; one that is only stopped and
started is the same generation. A container of another configuration, or
one that carries none of this configuration's labels, is never taken for
yours: a name that another configuration holds reads as absent here.

**The machine decides.** A launch that applied opens a generation marked
`inferred`. After the apply the system asks the provider which machine
bears the name: the same id confirms it (`observed`); a DIFFERENT id means
the machine you knew is gone and another stands -- the generation closes as
`replaced-out-of-band` and the next opens, with a warning saying nothing in
this system did it. A sanctioned replacement (`upgrade`, a follow) closes
the generation as `replaced` and opens the next in the same run. A
decommission closes it as `decommission`, an ephemeral teardown as
`ephemeral` -- an ephemeral machine existed, booted and enrolled, and its
generation is the record that lets the teardown deregister it honestly.

**What is not a new generation**: a reboot; a stop and start (a stopped
machine is the same machine); a mount detach; a resize applied in place;
an image pin that moved but was not applied; and an identity query that
returned nothing -- "cannot read the id" is never "the id changed", and a
stopped instance may well fail the query.

**A resize is the same machine.** The machine type is a launch parameter
(`machine_type` in the record and in the generation's snapshot, the
instance's own or the runtime's default), and the one that may change in
place: a launched instance whose declaration names another type passes
`validate`, and the next applying run has the provider stop the machine,
change its type and start it again -- the same instance id, so the same
generation. The record keeps the type the machine RUNS on until that apply
(a dry run changes nothing but the emission), and then the record and the
open generation's snapshot take the new type and the ledger's history
gains a `resized` event (`from`, `to`, `run`) beside the closed
generations. A record written before the key existed adopts it on the
first run that sees it; any other launch-parameter change riding along
with the type is refused as before. To replace the machine instead --
a new id, a new generation, the old root volume gone -- decommission and
redeclare, or `upgrade`; a resize never does that.

**What stood before the ledger is adopted, not invented.** A machine that
was already launched when this record began becomes generation 1 marked
`adopted` -- the first generation of the RECORD, not of the name. Its
predecessors are visible only in `pins.yaml.upgrades`. The state report
shows each launched machine's generation beside its provider identity under
`reality.instances`.


### CI logs in through the policy the system manages

Verifying an instance through SSM proves the box is healthy; it says
nothing about access. CI logs in the way a scientist does -- `sft ssh`,
a short-lived OPA certificate, no static key -- and that login depends
on the policy the system manages, so the proof is of the policy.

CI is a **workload**: the GitHub Actions run presents GitHub's own OIDC
token to the team's **workload connection**, which maps it to the team's
one **workload role**. Both are the operator's, made by hand once in the
OPA console and named on the okta-tf group builder
(`workload_connection`, `workload_role`); the checklist with the values,
the impersonation cases (what a name pin trusts) and the relocation order
(what to edit, in which order, when the repository moves) are in the
CI setup guide every starter tree carries,
[CI_SETUP.md, section 3.5](examples/_skeleton/CI_SETUP.md#35-okta-and-okta-privileged-access).
`just sft-install` puts Okta's client on an apt runner; `just
opa-workload-probe` (the dispatch-only `OPA workload probe` workflow,
`cs-image-system workload probe`) presents a run's token to the
connection and reports the client's verdict, masking both tokens -- the
test to run against a draft connection before activating it -- and, with
the token it was issued, whether the ROLE reaches a standing machine of a
managed group (`role <name>: granted` / `not granted`): the one proof of
the role's branch pin, read once from `main` and once from another
branch.

What grants the role reach is **one CI login policy per managed group**,
`<group>_v1_security_policy_ci`, kept beside the user policy the terraform
module emits. The Terraform provider cannot name a workload role as a
principal (okta/oktapam 0.7.1 accepts only groups), so the policy travels
through the OPA API, after the identity lifecycle's apply and under the
same `apply_identity` gate: it is DERIVED from the standing user policy
record on every reconcile -- same resource group, the rule verbatim,
admin-level forced off, the role as the only principal -- created, updated
or left alone, and the outcome recorded under the group in
`meta-state/identity.yaml` beside what the configuration expects. That
derivation is what makes "mirrors the user policy" structural: a rule
change in the module propagates on the next identity run. A group released
from management is left as it stands, like its user policy; the identity
lifecycle never destroys.

The state query reads all three objects. An absent role is drift that
names the checklist (the operator's object); an absent or diverged CI
policy is drift that names the apply (the system's object); a connection
that is present but still a draft is a `note`, because activating it is
the operator's act. None of it is HARD: the validator refuses a run on
hard drift, and the run that repairs these is the identity apply itself.
A strict state query still fails on them. A silent OPA says nothing, as
everywhere else.

**The proof itself** is `cs-image-system verify login [<instance>...]
[--runtime <rt>]` (`just ci-login-proof`, and the `sft` leg of
`cloud-verify`). Both `verify login` and the `workload` commands are the
okta-opa plugin's: it mounts them on the command line through the command
entry-point group ([PLUGINS.md](PLUGINS.md#what-a-plugin-adds-to-the-command-line)),
so they exist when that plugin is installed and are absent from a tree
without it; the driver behind `verify login` (which instances are
targets, the skips, the record) is the core's, and every identity
plugin's checks run through it. For each standing instance -- launched, not ephemeral --
of a group whose builder names the workload objects it checks, in order:
the machine is RUNNING (a stopped one is skipped and never started,
because the power state is the operator's); exactly one server answers
to the canonical hostname in the group's registry (a second one would
make `sft ssh` reach an arbitrary machine, and a registry that cannot be
asked is not one server: both are refused before any login is tried --
the core's check, made for every group whose builder keeps a registry, a
POSIX group's included); the client resolves the
name; `id` runs over `sft ssh`. Each verdict, with the Unix account the
login landed in, goes to `meta-state/login-proofs.yaml`. With `OPA_TOKEN` in the environment the
login is the workload's (`cs-image-system workload token` mints it from
the Actions run's OIDC token; the recipe does this itself inside a job); run by
hand without one, the enrolled client logs in as you and the record says
`as: client`. As the workload the client has no `~/.config/ScaleFT` of
its own, so `verify login` lays the group builder's `team` and
`api_host` over the client's environment (`SFT_TEAM`, `OPA_ADDR`) for
`resolve` and `ssh` alike, the environment's own values winning when set.
A job need not export either: a client with neither name set fails `sft
resolve --quiet` with exit 1 and no message, which is why the token mint
and the login both take their names from the configuration. In CI the
`perform` job runs it on `main` after the performing step, under the
read-only role, and the closing record commits the verdicts. What must
turn it red: the group's CI policy deactivated or absent, the role's
condition not matching the run, a machine that never enrolled, a
duplicate hostname -- and deactivating one group's policy fails that
group's proof alone.


### A model image, end to end: the second release

Taking a model image from one released build to the next is a
procedure. It takes one durable instance (`coops-model`, a
`c5n.4xlarge` that stands 24/7 and owns the single-attachment `mnt_data`
volume) from one released build to the next in four steps, all from the
code repository, all but the edits through `just`:

1. **The change.** A modification on the image (here an ansible playbook
   under the configuration's `playbooks/`), the proof of it in the
   image's `tests:` and `tests.post_bake`, `just cli validate`, then
   `just test-mods --strict` (the bundle runs twice in an AlmaLinux 10
   container: apply and idempotence). Commit the configuration.
2. **The build.** `just cli --no-dry-run run base-image instance-image
   release retention --only-runtime aws-east2-runtime --commit`. The
   change makes the bake due (`--force-bake <image>` bakes an unchanged
   one). `release` does NOT release the build yet: it wants the
   post-bake record, which only a launched machine can produce.
3. **The upgrade.** `just cloud-upgrade aws-east2-runtime coops-model`
   (`to=<build>` for other than the series head) runs, as one gated
   sequence, the steps that are never done by hand
   ([INCIDENTS.md](INCIDENTS.md#the-first-live-replacement-four-traps-in-one-afternoon)):
   - *the pin*: `upgrade instance` moves it to the series head and leaves
     the pending-replacement marker; the strict state query now reports
     the booted image behind the pin as a `note`, not drift;
   - *the replace*: `cloud-launch`. The plan carries `-replace` for the
     instance and the gate whitelists it AND its volume attachments (the
     attachment binds the volume to the instance's id). The new machine
     boots as `coops-model-002`; generation 1 closes as replaced and 2
     opens on the new instance id; the replaced
     machine's registration under the old name is retired by the launch
     that replaced it. The data volume is detached and re-attached; the
     root disk is lost. About ten minutes down;
   - *the proof*: `cloud-verify`: the booted image, both mounts, the
     post-bake assertions, recorded for the new build;
   - *the release*: `run release --only-runtime aws-east2-runtime
     --commit` records the build as the model's current release; the
     previous release stays in the ledger;
   - *the names*: one more `cloud-launch` (no changes) gives the machine
     back its bare name and `ip-…` label as AltNames; a machine launched
     in the same run gets them in that run, after it answers and enrolls;
   - *the record*: `just record`, the full dry generation committed. The
     launches regenerate the instance lifecycle alone, so the release
     read-model the release run moved is in the committed emission only
     after it; without this step `config-drift` on `main` fails until a
     record is made by hand.

   `config.require_released_builds` stays `true` the whole way. It is
   never switched off for the middle steps, although an instance pinned
   to an unreleased build would otherwise make every run refuse, and for
   a durable instance whose volume allows one attachment no proof
   instance can mount what the post-bake spec requires, so the proof can
   only run on the instance itself: the release grace (above, under
   `release`) admits the series head while its own proof is under way
   and refuses the moment the proof fails; nothing is edited by hand
   ([INCIDENTS.md](INCIDENTS.md#the-release-flag-had-to-be-switched-off-by-hand-mid-release)).
4. **The login.** `just ci-login-proof coops-model` logs in by name.

**The standing cost** of the model node, from the on-demand price this
account cannot query (no `pricing:GetProducts`): a `c5n.4xlarge` at about
$0.86 an hour, some $620 a month while it stands, plus the 100 GiB `gp3`
volume and the EFS filesystem. Switching it off (the operator's act;
nothing switches it back on) stops the instance charge and keeps the
volume's.


### Resizing a durable instance in place

The one launch parameter that may change on a standing machine is its
type ("A resize is the same machine" above). The procedure, with
`coops-model` going from `c5n.4xlarge` to `t3.xlarge` as the example:

1. Read the machine first, so there is something to compare against:
   `just preflight`, `just state-query --strict`, and over `sft ssh` the
   instance id and type from the metadata endpoint (IMDSv2: a token
   first), a digest of a file on each mount, `df -h` of the mounts.
2. The one edit: `machine_type:` in `instances/`. `just validate` passes
   (the type is excluded from the immutability comparison), `just record`
   commits the dry generation -- the instance `.tf` moves in exactly one
   place, `instance_type`; the launch record keeps the type the machine
   RUNS on.
3. `just cloud-launch <rt> yes` to see the command list (no
   `--allow-destroy`: nothing is destroyed), then `just cloud-launch <rt>`.
   The log shows `Plan: 0 to add, 1 to change, 0 to destroy` and one
   `~ instance_type` on the `aws_instance`; the provider stops the
   machine, changes it and starts it (a minute); then `resized in place
   <from> -> <to> (the same machine; its generation stands, the event is
   in the history)`.
4. The proof: the same instance id and the new type from the metadata
   endpoint, the mounts back with the same digests (the EBS device letter
   may move across the restart -- `nvme0n1` became `nvme1n1`; the fstab
   mounts by id, so nothing cares), the record at the new type, the open
   generation's snapshot at the new type with a `resized` event in the
   history, `just state-query --strict` green, `just ci-login-proof
   <name>` green (the registration survives a stop/start). `just record`,
   push.

Anything running on the machine stops for the minutes the resize takes;
nothing on its disks is touched. The old type's cost stops with it.

### Replacing a durable instance: decommission and redeclare

The sanctioned replacement that needs no code and no new build, for when
the machine itself must go (a different machine type class, a damaged
root volume, the "is it really rebuilt from nothing?" question): the
declared storages persist, everything else about the machine is new.
The procedure, with `coops-model-003` becoming `coops-model-004` as the
example:

1. Read the machine (as in the resize, step 1) and the records: the pin,
   the open generation's number and id, the pool's next free name.
   Confirm nothing outside the declared mounts is wanted: the root
   volume goes with the machine.
2. `just cloud-decommission <rt> <name> yes` (the `gate-plan` line
   carries `--allow-destroy module.instance_<name>`), then `just
   cloud-decommission <rt> <name>`: `Plan: 0 to add, 0 to change, 2 to
   destroy` (the instance and its volume attachment); the generation
   closes `decommission`, the registration is retired, the pin and the
   launch record are dropped. The EFS filesystem and the EBS volume stand
   (`aws efs describe-file-systems`, `aws ec2 describe-volumes`:
   `available`). Push `develop` only (see "The cloud change cycle").
3. Nothing to edit: the declaration never left the tree (the decommission
   was `--undeclare` for one invocation). `just validate`, `just record`:
   the instance module is re-emitted, the pin first-binds to the series
   head again -- with `require_released_builds` true, the newest RELEASED
   build, the same one unless something was released in between (then
   stop and decide: the old build is a release-grace question) -- and the
   hostname is the next generation's.
4. `just cloud-launch <rt> yes` ("would take alias `x` from the pool for
   `<name>-NNN` (dry run; nothing drawn)"), then `just cloud-launch <rt>`:
   `2 to add`; the generation opens inferred, the alias is drawn, and
   once the machine answers the id confirms it (`observed`); the names
   are written in the same run when `sftd` is up in time, otherwise one
   more `cloud-launch` writes them. `just cloud-verify <rt> <name>`,
   `just ci-login-proof <name>`, `just record`, push `develop`, then
   `main`.
5. The proof: a NEW id from the metadata endpoint, the same mounts with
   the same digests (a declared storage persists), the ledger with the
   new generation open and the old one closed `decommission`, the pool's
   line commented out with the draw, and every name (`<name>`, the alias,
   `<name>-NNN`) resolving to the one registration.

A first launch attempt can die at `tofu init` downloading a provider
(`hashicorp/aws` from GitHub, "giving up after 3 attempt(s)"); that is
environmental -- retry. The retry draws the same alias again: a draw
whose run aborted before the launch record existed goes back to the pool
at the run's end.

### A pool of names, each spent once

`meta-state/aliases.txt` in the configuration is a pool of memorable,
pre-approved names, hand-written in advance, one per line. When a NEW
machine of a durable instance is about to be launched -- never launched
before, or a pending or follow replacement -- the run that can launch it
takes the first line that is not commented out, records it as the
machine's `alias` in its launch parameters, and comments that line out
IN PLACE with what took it and when:

```text
# bright-otter  -- instance coops-model as coops-model-003 <ISO time> run <run id>
```

The name is therefore spent exactly once, permanently, and the file is
both the supply and the ledger: `git log -p meta-state/aliases.txt` is
the history of who was called what. The name reaches the machine through
the alias pass ([What a machine answers to](#what-a-machine-answers-to)):
it becomes an alias beside the bare declared name and the `ip-…` label --
on an Okta group's machine an `AltNames` entry, so `sft ssh bright-otter`
reaches that machine and no other; on a POSIX group's machine a name in
its registry entry's `alt_names`, claimed against every other machine of
the group -- and the state report lists it among what the machine answers
to.

**The division of bytes.** The directory's README says nothing here is
edited by hand, and this file is the one exception, stated as a division
rather than a file: **a human only ever APPENDS lines; the system only
ever comments out lines that are already there.** Neither writer touches
what the other wrote, so two checkouts that both draw merge trivially.

**What holds:**

- **The burn is the claim, and it comes first.** The line is rewritten at
  generation, before the apply. A run that dies in between costs one name
  out of a list one appended line refills -- the cheap direction to fail
  in, against two machines answering to one name.
- **A dry run draws nothing** and logs the name it would take. A run
  whose instance roots may not apply draws nothing either. Ephemeral
  instances draw nothing: a proof machine that comes and goes each cycle
  would drain the pool for nobody.
- **Two drawers at once.** The draw re-reads the file under an exclusive
  lock (`aliases.txt.lock`) and writes it temp-then-replace. Across
  checkouts only the push settles it: push the burn promptly, and treat a
  rejected push on this file as "someone else took that name" -- re-read,
  draw again, never force.
- **Spent is spent.** A decommission returns nothing; the pool only ever
  shrinks, and the operator refills it by appending. One exception, which
  is not a return: a name is drawn at generation and GIVEN only when the
  apply launches the machine and the launch record carries it. A run that
  aborts between the two (a `tofu init` that cannot download a provider,
  a failed plan) has drawn a name for a machine that never came to exist,
  and the run's end puts that line back as it was -- the pool file shows
  no trace, and the retry draws the same name again, so the pool never
  names a machine that never was.
- **Running out is a warning, not a failure.** `validate` reports how many
  names remain; an empty pool means the launch proceeds without an alias
  and says so.
- **Not the canonical name.** The alias is a name beside the canonical
  one, which stays `<declared>-NNN`; a person can still guess it.

`validate` refuses a free line that is not a legal hostname label (RFC
1123, at most 63 characters), that repeats another free line, or that is
a name the configuration already gives an instance -- a typo to fix, not
a surprise at launch. Optional by construction: no file, no aliases, no
error.

### Ephemeral instances

`instances[].ephemeral: true` declares an instance that exists to be
verified. Its root's sequence is launch → `verify instance <name>` (on
GCE: the serial console until the startup scripts finish with no failure
line, the booted image against the expected build, the kernel's clean
mounts against the declared data disks; on AWS: over SSM, reading
`/var/lib/csis/launch-applied`, the mounts under `/mnt` and the AMI) → a
second plan with `-var=ephemeral_present=false` → gate → apply-check →
apply. The verdict is recorded in `meta-state/verifications.yaml`; after a
real run the launch record and pin are forgotten and the machine's
registration is retired, as a decommission's is ([A canonical hostname is
claimed once](#a-canonical-hostname-is-claimed-once)). A failed verification
stops the runner with the instance STANDING for inspection and the run
fails; the state query reports it until it is decommissioned.

Failure policy: `on_failure: keep` (default) leaves a failed ephemeral
standing and fails the run; `teardown` records the verdict
(`verify instance --record-only`), tears it down anyway, forgets the
launch record, and only then fails the run (`verify assert`), so the
records never describe an instance that no longer exists.
`teardown_after: <duration>` (`30m`, `2h`, `1d`) keeps it now and lets a
run after the due time tear it down without re-verifying. Runtimes carry
defaults; instances override.

`userdata:` lines on an instance run as the last act of its startup
script under the same `set -e`, before the completion marker; they are
launch parameters (immutable after launch). A failing line is a failed
startup, which `verify instance` reports; `userdata: "false"` on an
ephemeral instance is the sanctioned way to exercise the failure policy.

### Post-bake tests and releases

An image may declare `tests.post_bake`: the in-bake vocabulary (`files`,
`packages`, `commands`, `services_enabled`, `users`) plus `mounts`
(absolute mount points that must be mounted). `verify instance` runs the
suite on the launched instance over the runtime's session command as one
more check and records the result per BUILD in
`meta-state/image-tests.yaml`; a build never launched has no record.

`release <image> [--build <id>] [--model <m>] [--note …] [--runtime <rt>]`
marks a build released for a model in `meta-state/releases.yaml`. It
refuses a build whose image declares post-bake tests but has no passing
record (`config.require_image_tests`, default on) and a build with a
failed mod test on record (a missing one is tolerated unless
`config.require_mod_tests` is true). `config.require_released_builds:
true` lets an instance pin only to a released build of its image, with
one grace: the head of the image's series on its runtime, verified in
bake, is admitted while its own proof is under way -- the instance is a
pending replacement onto it, or stands on it (the open generation booted
with that build) with no FAILED post-bake record. The grace ends when the
release is recorded or the proof fails, and the refusal names what is
missing. It exists for the durable instance that can only be proved on
itself (`cloud-upgrade`).

An image may declare `release: {model: <m>}`: the `release` lifecycle,
ordered between `instance-image` and `retention`, emits one deferred step
(`release --declared`) that releases each runtime's series head whose
post-bake tests PASSED and which is not yet the model's current release.
The step recomputes its targets at execution and runs in any real run;
the cloud-side marking of every current release (the runtime's release
tags) is deferred separately and applies only under `apply_release`.
This exists because on an ephemeral runtime the operator has no moment
between the verification and the closing phase to release by hand.

A RELEASED build is kept by decision: retention and an ephemeral runtime's
disposal report it as debt instead of disposing it, `empty --runtime`
counts it as declared, and only an explicit `dispose image <id>` removes
it.

### Retention and disposal

`images[].retention: {keep: N}` (or a runtime's `retention_keep`) keeps the
newest N builds of a series per runtime; `runtime_builders[].ephemeral:
true` keeps nothing baked there. The closing `retention` lifecycle's one
deferred step, `dispose image --retention`, recomputes the plan at
execution (after this run's bakes and ephemeral teardowns) and disposes
through the sanctioned path. A build an instance is pinned to or was
launched from is retention debt: kept and reported. Declared storages are
never touched by retention.

`dispose image <build-id>... | --runtime <rt> --all [--commit]` is the
sanctioned removal of a RECORDED image: the cloud image is deleted through
the runtime's `dispose_image` hook (GCE deletes the image; AWS deregisters
the AMI and its snapshots), the lineage record is dropped and any image
pin at that build is removed (logged as `op: dispose`, so the next child
bake first-binds to the series head again). It refuses an unrecorded
build (adopt it with `state import` or leave it; never delete blind), a
build an instance is pinned to or was launched from (decommission first),
and a runtime that cannot dispose. Under `--dry-run` it prints the plan.

Cheaper bakes: a GCE runtime with `bake_preemptible: true` bakes on a
preemptible build VM; a preempted bake re-runs. The Justfile exports
`TF_PLUGIN_CACHE_DIR` (`.tofu-plugin-cache/`, gitignored) so every
`tofu init` reuses downloaded providers; with a root's kept
`.terraform.lock.hcl` the init needs no network. Runs started outside
`just` need the variable in their environment to benefit. The cache is
not safe under concurrent `init`, so one tofu process runs at a time by
construction: every recipe of a configuration repository's Justfile
that may execute the roots (`run`, `release`, `cloud-bake`, `cloud-cycle`,
`cloud-stand`, `cloud-launch`, `cloud-decommission`, `cloud-upgrade`,
`cloud-perform`) passes `--locked` to the command, which holds
`.tofu-plugin-cache/.lock` for the command and refuses with exit 75 and
the holder's pid while another has it. Dry runs enumerate and never
start tofu, so `record`, `config-drift`, `cloud-preflight` and the bar
take no lock; the suite's one real-tofu test uses a private cache under its
temporary directory, seeded by copying the providers it needs, and never
contends with an operator's run.

### Storages

**A storage exists exactly as long as it is declared.** An entry under
`storages/` means "this exists": the storage lifecycle creates and keeps
it. Deleting the entry is its demise: the next storage run plans the
whitelisted destroy of the undeclared storage (its root is still emitted;
a bucket is wiped first) and records the tombstone with action
`undeclared`. A tombstone keeps history, not the name: a re-declared name
is a new *generation* (`generation: 2` in `storage-state.yaml`, action
`regenerate`). `state: destroyed` remains as a staging device; `archived`
is explicit. A single-attach storage attached by several instances is a
configuration error naming the multi-host builders on that runtime.

**Detaching.** Removing a storage from a launched instance's `storages:`
is the one in-place launch-parameter change allowed. The instance root
first runs `unmount storage --instance … --storage … --mount-point …` ON
the instance through the runtime's session mechanism (GCE: IAP-tunnelled
ssh; AWS: SSM) and writes a receipt into the workspace
(`unmount-receipts/<instance>__<storage>.json`); `gate-plan
--require-unmounted <instance>:<storage>` refuses the plan without a
successful receipt. `unmount storage --confirm …` records the operator's
word instead. Where the attachment is a resource (AWS) its destroy is
whitelisted as the detach; on GCE it is an in-place update. The launch
record drops the mount only after the apply. Adding a mount back is a
replacement.

**Moving a mount is a replacement.** A launched instance whose
`storages:` entry names a DIFFERENT storage at the same mount point (or
the same storage at another mount point) is refused by immutability: only
a removal is an in-place change. The way is decommission, edit,
redeclare (the worked example: the coops model moving from
`efs-storage` to a second, empty EFS filesystem `efs-scratch` at the
same `/mnt/efs`). The ORDER matters twice. The decommission goes
first, so the instance is unlaunched when the mount edit is validated.
And the storage root applies BEFORE the instance launch (`just run
storage`, with `apply_storage` true, after the two edits): the instance
root reads the filesystem and access-point ids from the storage root's
state (`data "terraform_remote_state"`), so a launch against an unapplied
storage fails at plan naming a missing output -- loudly, not wrongly, but
a wasted apply. The storage left behind keeps its data: nothing mounts it,
it is still declared, and a declared storage is never destroyed by a
cycle; its retirement is the deliberate act of deleting its entry, which
destroys the filesystem and everything on it in one gated run. The proof
that a machine mounts exactly what its declaration names is one line on
the new machine: the mount point exists on the NEW filesystem id and the
file that was on the old one is absent (`ls: cannot access ...: No such
file or directory`) while the old filesystem still shows its bytes on the
account. Its mirror image -- the SAME storage persisting across a
destroy-and-recreate of the machine -- is "Replacing a durable
instance" above: a declared
storage comes back to the next generation with its data because the
declaration still names it, not because anything remembered the machine.

**Archiving.** `state: archived` on a storage whose builder can archive
(GCE pd and AWS EBS; S3, EFS, GCS and Filestore refuse it at validation)
snapshots it as `csis-<name>-archive` (a GCE snapshot name, or the Name
tag of an EBS snapshot) before the whitelisted destroy of the live
resource; the record keeps the archive name and the state query expects
the disk absent and the snapshot present. Declaring it `active` again
creates the disk *from* that snapshot (on EBS the module resolves the
snapshot by its Name tag at plan time) and deletes the snapshot after the
apply; `destroyed` from `archived` deletes the archive. The storage must
be unattached first. The EBS scripts use the runtime's `--region` and
`--profile` with credentials from the environment; the S3 wipe passes
`--profile` alone.

**Data lifecycles.** A storage may declare a `lifecycle:` its builder
realizes on the resource: S3 `{transition_days, storage_class,
expire_days, prefix}` becomes one bucket lifecycle rule (`STANDARD_IA`,
`ONEZONE_IA`, `INTELLIGENT_TIERING`, `GLACIER_IR`, `GLACIER`,
`DEEP_ARCHIVE`; `storage_class` needs `transition_days`; at least one of
`transition_days`/`expire_days`); EFS `{ia_days, archive_days}` becomes
the filesystem's lifecycle policies (`AFTER_N_DAYS`; only on a filesystem
the module creates). EBS, pd, GCS and Filestore refuse the key. The state
query marks an active storage whose declared lifecycle the resource does
not carry yet as `stale` (run `storage`).

**Builder `variables:`.** A storage builder may declare inputs to its
module call: on EBS `volume_type`, `encrypted`, `tags`; on EFS
`performance_mode`, `encrypted`, `tags`; on S3 `force_destroy`, `tags`;
on the GCP builders `tags` (emitted as labels). The set is typed per
provider from the module's `variables.tf`, so a misspelt key is refused
at load. Precedence: what the builder computes from the item (name,
groups, lifecycle, the restore snapshot, placement) wins; declared
variables win over module defaults; `tags` merge with the item's over the
builder's. Sizing knobs stay builder fields (`size`, `disk_type`, `tier`,
`capacity_gb`, `location`). `parameters` is retired and refused with the
replacement named. On EBS `volume_type` and `size` force REPLACEMENT:
declare what exists unless an archive/restore cycle is intended.

**Transient storages.** A storage declared through an overlay on an
ephemeral runtime is destroyed by the same run's closing phase: the
`retention` lifecycle runs `run storage --only none --no-state-query
--no-commit` once more without the declaring overlay (config-only
overlays and `--apply-runtime` carry over), so it is undeclared there and
goes through the gate. That second run is nested in the first and runs
in the same process, over a configuration it loads for itself
([what to expect of it](#generation-versus-finalization)).

### `--commit`

`--commit` makes the run's single meta-state commit in the configuration
repository after the run. It stages `meta-state/` and the run's
`generated/` tree **by pathspec** and commits exactly those paths, so
whatever an operator had staged by hand is never swept into a
`cs-image-system run` commit. Before the index is touched:

- files matching `tfplan`, `*.tfplan`, `*.tfstate`, `*.tfstate.*`,
  `*.tfvars`, `*.tfvars.json`, `.envrc`, `*.pem`, `.private_key.*`,
  `.public_key.json` are never staged, whatever the ignore policy says
  (the run warns and excludes them by pathspec at any depth): plans and
  state hold decrypted values;
- every file about to be staged passes the public-safe scanner with the
  configuration's allow list; one finding refuses the whole commit.

A configuration repository whose ignore rules cover `meta-state/` or the
run's `generated/` tree (a `.gitignore` line `generated/`, say) has that
tree left out of the commit, with a warning that names it; when both are
covered, nothing is committed, and that is not an error. The starters
commit both trees, so this arises only where a repository chose to
ignore one. Files the repository ignores inside a tree it does not
ignore (a line `generated/*`, say) are never staged unless git already
tracks them, and no warning names them. A root outside a git repository
skips the commit.
The message is templated (`cs-image-system run <id>: <lifecycles>`, or
`dry-run generation` for a dry run). Every run stamps its id into the
emission, so a bare `git status` after a run says only that a run
happened.

**A committing run is held to the tree's pin.** A configuration tree
names the release it runs in the one-line file `.csis-version` at its
root; the tree's CI installs exactly that release from the index and, in
its `live` job, compares the committed emission with the one it generates
itself (`config-drift`). A recording made by anything else can therefore
be judged BEHIND there, a failure that appears only after the push. So
before a `--commit` run generates anything it reads `.csis-version` and
refuses, with exit 2 and nothing changed, when either is true:

- the version running is not the pinned version;
- any `cs-image-system*` distribution in the running environment was
  installed from somewhere other than an index (a development checkout,
  an editable install, a local directory, an archive or a repository
  reference), **whatever its version says**. A checkout whose version
  string equals the pin still holds commits no release carries, and a
  comparison of versions alone cannot see that. The installer's own
  record tells the two apart: an install from a path or URL carries
  `direct_url.json` in its dist-info, and an install from an index
  carries none.

The refusal begins `run --commit: REFUSED unpinned`, names the pinned
version, the running version and, for a checkout, its path, and gives
both ways out (`uv tool install` and `just take` put the release at
`~/.local/bin/cs-image-system`):

```sh
CSIS="$HOME/.local/bin/cs-image-system" just record   # with the pinned release
just take <version>                                   # if the tree should move: it records by the release
CSIS_ALLOW_UNPINNED=1 just record                     # or go on, with what is running
```

`--allow-unpinned` on the `run` command is the same word as
`CSIS_ALLOW_UNPINNED=1` in the environment; the variable exists so that
any recipe of the tree's `Justfile` can be allowed past the pin without
editing a release-owned file. A run that was allowed past prints one
line beginning `run --commit: ALLOWED unpinned`, which says what was
running, and goes on; expect the tree's CI to say BEHIND at
`config-drift` if the emission differs from the pinned release's, and
record again with the pinned release before `main` moves. What is not
checked: a tree without `.csis-version` (the frozen fixture has none), a
run without `--commit` (a dry run, `just dry`, `config-drift` itself),
and the pinned release from an index, which is what an install of
`cs-image-system==<version>` in the one install form
([Releasing until 1.0](#releasing-until-10)), `just take` and the tree's
CI all produce.

Two commands are held this way, and one that also takes `--commit` is
deliberately not:

| Command | Held to the pin? | Why |
| --- | --- | --- |
| `run ... --commit` (dry or real) | yes, before it generates | it commits an emission the tree's CI compares with the pinned release's |
| `--no-dry-run lineage restamp ... --commit` | yes, before it computes or writes anything; its lines begin `lineage restamp --commit:` | it records, as each build's current fingerprint, the one the code running computes, and the pinned release may not compute the same: its next run would read those builds as changed and bake them again |
| `lineage restamp` under the default dry run, or without `--commit` | no | the dry form reports a plan and writes nothing; without `--commit` nothing is committed |
| `dispose image ... --commit` | no | a disposal records what was removed (the lineage record dropped, the pins at it released), and that does not depend on the version of the code that removed it |

### Meta-state (`<config root>/meta-state/`)

Committed, human-readable, public-safe: every write passes the scanner's
hard rules and is refused otherwise. It lives outside `generated/` and
survives every wipe. Reality-claiming records (storage transitions, the
`launched` marker, release marks, post-apply pin binds) are written only
when the lifecycle's apply flag was on for the run: a recorder never
claims reality that no apply produced. The one exception is
`state import`, which records reality the query just observed. Reads are
lazy and cached; writes are atomic per file.

| File | Holds | Written by |
| --- | --- | --- |
| `identity.yaml` | the identity read-model: `run`; `groups` (per group: `builder`, `identity_type`, `gid_policy`, `managed`, `is_root`, `members`, `admins`, and under `workload` the outcome of the CI login policy's reconcile); `users`; `user_builders`. Structural facts only: gids travel by terraform reference | identity lifecycle; the workload reconcile after a real identity apply |
| `ids.yaml` | every user's and group's one id: `ids` (per kind, `group` and `user`, per name: `id`, `identity`, `external`, `how` -- `declared`, `pooled` or `read` -- and `recorded_run`; a user's private group is recorded on the user), `defers` (the POSIX names that take an external namesake's id, and whose), `pools` (per identity: `min`, `max`, `how`) and `retired` (per kind, the names no longer declared, with the id each keeps). A recorded id never changes; see [Ids are recorded once](#ids-are-recorded-once) | an applying run and a dry run with `--commit` (`just record`), after validation; a plain dry run, `validate` and `config-drift` only read it |
| `storage.yaml` | the storage read-model: per storage `builder`, `type`, `plugin`, `attachment_cardinality`, `allowed_groups`, `public_read`, `share_mode`, `posix`, `requested_state` vs `current_state`, `generation`, `attachments`, declared `lifecycle` | storage lifecycle, and after a real storage apply |
| `storage-state.yaml` | the authoritative storage state machine: per storage `state`, `generation`, `facts` and a transition `history` (`from`, `to`, `run`, `generation`, `action`); a destroyed-to-active transition increments the generation | after a real storage apply |
| `lineage.yaml` | every built artifact: `build_id`, `series`, `runtime`, `name`, `parent`, `input_fingerprint` (and `fingerprint_restamped` after a restamp), `run`, stamped `capabilities`, `mods` (name, type, operation, idempotent, content hash, run), `local_mods`, `tests` (`in_bake`, `assertions`), `update`, `chain`; an adopted build carries `imported: true`; a disposal removes the record | after packer builds (manifests); `state import`; `lineage restamp`; `dispose image` |
| `pins.yaml` | `instances` (instance → build) and `images` (`<image>@<runtime>` → parent build), `upgrades` (every move: `kind`, `name`, `from`, `to`, `run`, `op` -- bind, upgrade, follow, dispose, decommission) and `pending_replacements` | first bind, `upgrade`, follow, decommission, dispose |
| `launch-params.yaml` | per instance the recorded launch parameters (mounts, group, enrollment kind, session, machine type), `user_data_sha256`, `run`, the `launched` marker and `launched_run` | instance-image lifecycle; the marker after a real instance apply |
| `runs.yaml` | the run journal (bounded to the last 200 runs; git history is the full record): `run`, `requested`, `dry_run`, `ok`, per-lifecycle `apply` status, `error` | every run |
| `verifications.yaml` | instance verification verdicts, ephemeral and durable (last 500) | `verify instance` |
| `instance-state.yaml` | per name, the durable and ephemeral `generation` counters, `current` (the open generation: `number`, `kind`, `how` -- `observed`, `inferred` or `adopted` -- `opened_run`, `opened_at`, `instance_id`, `provider_hostname`, a `launch_params` snapshot) and an append-only `history` -- closed generations (with `why`, `closed_run`, `closed_at`) and `resized` events (`event: resized`, `from`, `to`, `run`, `at`, on the generation they happened to) in ONE list, in order; nothing is ever deleted from it | `mark_launched` after a real instance apply, the after-apply observation, decommission and the forgets |
| `servers.yaml` | the server registries kept in the records (today the POSIX group builder's): `servers`, per group builder, per group, one entry per machine -- `id`, `hostname`, `address`, `canonical_name`, `alt_names`, `instance_id`, `instance`, `registered_run`. An Okta group's registry is OPA's and is not here; see [A canonical hostname is claimed once](#a-canonical-hostname-is-claimed-once) | an applying instance-image run: the registration of each launched machine, then its aliases; the retirements of a decommission, a replacement and an ephemeral teardown. A dry run never writes it; the state query and `verify login` read it |
| `login-proofs.yaml` | every login proof (last 500): `instance`, `runtime`, `hostname`, `group`, `run`, `as` (client or workload), `time`, `ok`, `skipped`, `checks`, `evidence` | `verify login`, `just ci-login-proof`, the CI job |
| `runtime-facts.yaml` | per runtime (`runtimes.<name>`) what its account answered the networking declaration with: `network` (the VPC id or network name a `default` resolved to), `subnets` and, on AWS, `security_groups` (the declared ids that were checked -- never the account's inventory), `checked_at`. Every load adopts it offline: a `default` network becomes the recorded one, and a declaration the record does not cover (nothing recorded, a subnet or security group never checked, a network that changed since) is a validation error naming `validate --online` | `validate --online` and every real run, before validation; a dry run, `validate`, `config-drift` and `state query` only read it |
| `aliases.txt` | not a record but a pool of memorable names, one free name per line: a person appends lines, a launch that can run comments the first free one out as `# <name>  -- instance <i> as <hostname> <time> run <run>`; absent means no aliases and no error | the run that launches a new durable machine |
| `image-tests.yaml` | the latest post-bake test result per build: `ok`, `run`, `instance`, `runtime`, `time`, `checks` | `verify instance` for images with `tests.post_bake` |
| `releases.yaml` | `releases` (every release ever made: `image`, `build_id`, `model`, `run`, `note`, `name`, `capabilities`) and `current` (per model, the current released build of each series) | `release` |
| `mod-tests.yaml` | modification test results keyed by the mod's content hash (apply + idempotence), so an unchanged mod is not re-tested | `test-mods` |
| `state-locations.yaml` | `workspaces` (per root: the backend's name, `type`, `location`, the settings its `.tfbackend.hcl` carried, `run`) and `migrations` (every performed move: `workspace`, `from`, `to`, `run`, `at`, `serial`, `backup`); the record, not the emission, is what the move guard compares against | every run that generates a terraform root, dry runs included, after generation; `state-migration finish` |

Files under `generated/` are not meta-state: `run-summary.json`,
`state-report.json`, `identity/attributes-plan.json`,
`release/releases.yaml` (a read-model of the current releases) and the
runner scripts. The unmount receipts live in the root's workspace, not in
`meta-state/`.

### Ids are recorded once

Every user and group a configuration declares has exactly one numeric
id, a uid or a gid, and that id is the same on every machine and never
changes once it is recorded. This section is the rule an operator meets;
the fields that shape it are the POSIX builders' `id_pool`
([CONFIGURATION.md, 9.2](CONFIGURATION.md#92-group-builders) and
[9.3](CONFIGURATION.md#93-user-builders)).

**Why an id never moves.** Storage is owned by number, not by name. A
group's `2770` subtree on a shared volume, a user's files in a home or on
a mount: the filesystem stores the uid and gid, and every machine maps
the number back to a name through its own accounts. If a name's id
changed, every file it already owns would belong to whatever account
holds the old number on each machine -- another person, another group or
nobody -- on every machine and every volume that holds them, and no run
could find and fix them all. Two names on one id are the same failure
from the other side: on the machine they are one account. So once an id
is in use, every machine must agree on it for good, and the system keeps
the agreement in a record rather than recomputing it from the tree each
run.

**The two records.** Both live in the configuration's `meta-state/`,
are committed like every other record, and pass the public-safe scan
(they hold ids, names, hostnames and addresses, nothing secret):

| Record | Holds | Written by |
| --- | --- | --- |
| `meta-state/ids.yaml` | every user's and group's id, with the identity it belongs to and how it was made concrete (`declared`, `pooled`, `read` from an external identity, or `restored`: a retired name taken back); the POSIX names that take an external namesake's id (`defers`); every identity's pool; and the names no longer declared, with the ids they keep (`retired`) | the core, after validation, in an applying run and in a dry run with `--commit` (`just record`) |
| `meta-state/servers.yaml` | the server registry the POSIX group builder keeps: per group, one entry per machine launched for it | the core, after an applying instance-image run: the registration, the aliases and the retirements ([A canonical hostname is claimed once](#a-canonical-hostname-is-claimed-once)) |

The rest of this section is about `ids.yaml`. Its columns are in
[the meta-state table](#meta-state-config-rootmeta-state).

**When ids are recorded.** An applying run records the ids, and so does a
dry run with `--commit`, which is what `just record` is: the operator's
deliberate record of the tree. A plain dry run (`just dry`,
`config-drift`) records nothing; it resolves every id the same way and
shows the ones it would give, one line each in the log:

```text
ids: group pxgroup takes id 3000 from posix-local's pool (recorded by an applying run or `--commit`)
```

The same line without the parenthesis is a recording run's. `validate`
resolves and checks the ids the same way and records nothing either.
Validation and dry runs read ids and pools from the records and the
configuration only, never from a network. A tree in use before the record existed has
ids in use but none recorded; its first recording run records every id as
it stands, changing none.

**How a name's id is decided**, in this order:

1. **A recorded id stands.** A later declaration of another id for that
   name is refused (`recorded with id <a>, and ... declares <b>; a
   recorded id does not change`), and so is an external identity that
   later reports another one. Neither a reordering of the tree, a new
   name, a pool change nor a provider's later report moves it.
2. **An external identity's id is that identity's.** An external
   identity is one whose ids come from a service outside the system
   (Okta's, once its plugin reports the ids it holds: the Okta
   repository's specification 002; no shipped plugin reports any yet);
   its ids are read by an applying run or the
   record step and recorded, and until then a name it holds is an id to
   come, held against the pools and checked when it is read. The POSIX
   identity is the final fallback: a POSIX user or group whose name an
   external identity holds takes that identity's id -- it is the same
   account on the machine, not a collision, and nothing is drawn from the
   POSIX pool -- and a POSIX declaration of a different id is refused,
   saying which id it must be. Nothing else defers: two external
   identities that disagree (one name with two ids, or one id with two
   names) are a configuration error naming both.
3. **A declared id** (`gid:` on a group, `uid:` on a user) is taken as
   declared, provided it is at least 1024 (below that are the system's
   own accounts), no other name of its kind holds, declares or once held
   it, and it does not lie inside another identity's pool.
4. **Otherwise the id is drawn from the builder's pool**: the lowest id
   of its `id_pool` (default `3000` to `59999`) that no name holds,
   declares or once held, across every identity and both kinds, so a user
   and its private group draw one id between them. A pool with no free
   id left is refused, naming the pool and its bounds.

**A removed name keeps its id.** A user or group taken out of the tree
moves, at the next recording run, to `retired` with its id. That id is
never given to another name, because storage may still be owned by it; a
declaration that takes it is refused (`id <n> is recorded for <name>,
which no builder declares now; an id once held is never another name's`).
The one reuse is a restore: the same name, declared again, takes its id
back. A decommissioned machine changes nothing here: the ids of its users
and groups stay recorded.

**The pools.** Every identity that gives ids has one pool: the POSIX
builders' `id_pool`, and an external identity's as its service notes it
(read and recorded under `pools`, like its ids). The POSIX builders count
as one identity, so they may share a pool, and one pass draws for all of
them. The pools are kept
apart so that two identities can never draw the same id:

- two identities' pools never overlap;
- a pool is never moved over an id another identity has recorded;
- a declared id not yet recorded never lies inside another identity's
  pool (unless it is the POSIX fallback's id of rule 2).

A recorded id is never refused for where it lies: a pool narrowed so
that an id it once gave now lies outside it keeps the id, and `validate`
says so as a note, not an error.

**What validation refuses, and what it only notes.** Each refusal names
what disagrees -- the id, the names and the identities, or the two pools
-- and, where there is a choice, what can change; nothing is emitted
until it is fixed.

| `validate` refuses | `validate` notes and goes on |
| --- | --- |
| one name with two ids (two declarations, or a declaration and a recorded or external id); two names of one kind on one id, a user's private group among them; a recorded id declared differently; a retired id taken by another name; a POSIX declaration that differs from its external namesake's id; a POSIX name recorded with one id that an external identity later holds with another (one of the names must change); two external identities that disagree; an id below 1024; two pools that overlap; a pool over another identity's recorded id; a declared id inside another identity's pool; a pool with no free id left | a recorded id that lies outside its own identity's pool: `note: <kind> <name>: its recorded id <n> lies outside <pool>; kept, since a recorded id never moves` |

The machine applies the same rule on the spot: the accounts script adopts
an account or group that already stands with its id and stops, naming
both ids, on one that stands with another (the POSIX identity plugin's
[README](../packages/posix-identity-plugin/README.md) has its messages).

### Where state lives

Every terraform root keeps its state in exactly one *location*: the tuple
(backend type, container, key), the key normalised (repeated slashes
collapsed, leading and trailing ones stripped, case kept). A root's
location is readable from its `.tfbackend.hcl` beside the root -- for
`s3` the `bucket`, `key`, `region` and the profile; for `local` the `path`;
for `gcs` the `bucket` and `prefix` -- and every lifecycle runner's header
lists them (`# state: workspace <ws> -> s3://…`, `local://…`, `gcs://…`).
A `local` state file never travels with the repository (it is ignored and
never staged), so a real run from another checkout plans against an empty
state and nothing in the system refuses that; keep such roots to one
machine or move them with `--migrate-state`. The
whole mechanism is gated by `use_state_backends` in `cfg/_config.yml`:
off, no backend block, no backend file and no remote-state datasource is
emitted, and none of what follows applies. Off is refused by `validate`
whenever a root would read another's outputs (an instance root reads the
storage and identity roots, a storage root with group gids reads the
identity root), because those references are written either way and
would name data sources the root never declares. In
practice every tree that launches anything runs with it on.

Three backend types exist: `s3` -- a bucket, `s3://<bucket>/<key>`
-- `local` -- a file on disk, `local://<directory>/<root>.tfstate`, the
directory relative to the configuration root, needing no credentials -- and
`gcs` -- a Google Cloud Storage bucket, `gcs://<bucket>/<prefix>/<root>/default.tfstate`,
declared in the fixture and in the live tree (commented out) and bound to
nothing, since the reference keeps its GCE roots on S3 for now (its
choice, not a rule of the system). A
type is a plugin (a model and a kind that renders the location, the backend
file and a consumer's data source; the S3 plugin's README has the recipe),
and the collector names no field of any type. The fixture's identity roots
use `local` and its storage roots a second S3 bucket, so its roots read
each other's state across types and buckets; the live configuration keeps
every root on its default S3 backend, which is that configuration's
choice: a tree declares its managers and may spread its roots over
several.

The backend a root uses resolves through a chain: its own
`state_configuration` when it names a backend, else its runtime's, else
the one backend marked `is_default`. `validate` (and every run, before
anything is emitted) resolves every root's location from the declarations
and refuses two roots that would share one state object -- the same bucket
and normalised prefix under two backend names, two root names that
collapse under the state-file naming, a `//` against a `/` -- naming both
roots and the object. A consumer root reading a producer's state across
backends (an instance root reading a storage root's, a storage root
reading the identity root's) emits a `terraform_remote_state` datasource
carrying the producer's bucket, key and region, whichever backend it is
in.

Both the check and the record are the tofu-roots hook plugin's, installed
through the run hooks whenever the package is present: the core itself
knows no state backend. Every run records each generated root's resolved
location in `meta-state/state-locations.yaml` (the record, not the
emission, is the memory: `generated/` can be pruned or regenerated). A later run whose
resolution differs from the record is refused while the records show live
resources in that root -- a storage not destroyed, a group or user the
identity read-model attributes to the root after an applied identity run,
an instance pinned to a build -- because the new location is empty, so the
next plan would create everything again and strand the old state. The
refusal names the root, both locations, what stands in it and both ways
out. A root with nothing deployed moves freely, with one INFO line.

**Moving a root's state** is an operation, never an override:

```sh
just cli --no-dry-run run storage --migrate-state aws-efs
```

`--migrate-state <root>` (repeatable) makes that root's runner, in order:
`state-migration begin` (the previous location from the record is written
beside the root as `<root>.tfbackend.previous.hcl`; the new location must
be empty -- one that holds state of another lineage is a collision and is
refused; the old state is pulled to `<root>.backup-<run>.tfstate`, which is
kept and never deleted by the operation; the root is left initialised
against the previous location), then `init -input=false -migrate-state
-force-copy -backend-config=<root>.tfbackend.hcl` (tofu copies the state;
every normal run emits `-reconfigure`, which means "do NOT migrate", so
this cannot be done by hand under the system's own flags), then
`plan -detailed-exitcode` (the move is accepted only when the plan at the
new location reports no changes: a change stops the runner there), the
gate, and `state-migration finish`, which records the move in meta-state
(from, to, when, the state serial, the backup) and moves the root's
location record. A move that already happened (the new location holds the
same lineage) is recognised and recorded without copying. A dry run
refuses the flag; CI never migrates (its records are dry and no recipe
carries the flag). Giving resources up is a different act: correct the
records through the state query's import and forget paths, never rebind
past the guard.

### Run outputs and exit codes

A run ends with `generated/run-summary.json`: `run_id`, `requested`,
`dry_run`, `ok`, `validation_errors`, per-lifecycle results, `apply`
(per lifecycle: `executed`, `dry-run`, `no-script`, `failed`,
`not-attempted`, `stale-script-skipped`), `meta_state_commit`, `error`,
`state` (the pre-run state query's counts), `overlays`, `undeclared`,
`bake_plan`, `state_bindings` (per lifecycle, each terraform root and
the state file it binds to: the state-isolation evidence the tofu-roots
hook plugin answers; every lifecycle is named, bound to nothing where no
plugin answers). The pre-run state query writes `generated/state-report.json`.
Both are **run-local**: the emitted `generated/.gitignore` names them, a
`--commit` run never stages them, and a run whose configuration
repository tracked them from an older tree removes them from the index
(the files stay on disk). `generated/final_execution.sh` and
`meta-state/runs.yaml` are records and are committed.

Every command exits 0 on success. The classes are: 1, the operation
failed or was refused; 2, usage (a missing argument, nothing selected, a
name the command does not know); 3, a gate refused; 4, a write that is
switched off; 75, "not now" (`EX_TEMPFAIL`: try again later, nothing
changed).

| Command | Exit | Meaning |
| --- | --- | --- |
| `run` | 1 | any failure (validation, generation, apply, hard drift, a runtime's online networking check refused -- a lapsed session included, since a real run checks the networking before it validates); a configuration that fails to LOAD exits 1 too, as `Error reading config file : <e>` followed by the traceback |
| `run` | 2 | no or unknown lifecycle; unknown `--apply-runtime`/`--only-runtime`; an `--only` name that `--only-runtime` cannot honour (not baked on that runtime, written `@` another, or `none` beside names) |
| `validate` | 1 | any rule fails; generates nothing |
| `preflight` | 2 | a session absent or expired (the configuration loads without it -- a load reaches no cloud -- but a run, `validate --online` and the deferred steps cannot use it), no runtimes, or a credential-shaped environment variable (`TF_VAR_*`, `CSIS_*`, plus every prefix the installed runtimes and identity plugins declare: `AWS_*`, `GOOGLE_*`, `CLOUDSDK_*`, `DOCKER_*`, `OKTA_*`) that is set but EMPTY -- reported by name, never by value. A configuration that fails to load is the loader's one line and exit code, before any session verdict |
| `validate --online` | 2 | a runtime's online networking check could not run: a lapsed session (the same one line a load-time failure used to get, with the renew command); 1 when the check itself refuses the declaration (a subnet outside the VPC) or any rule fails afterwards |
| `preflight --strict` | 1 | a session expires within `config.preflight.expected_run_minutes` (default 30) |
| `state query` | 1 | hard drift |
| `state query --strict` | 1 | hard drift; any drift class but `stale`; a session expiring within the window. An `unavailable:` line (a provider that could not answer) is reported but does not, alone, exit 1: read the report for it |
| `gate-plan` | 3 | destroy not whitelisted, stale or missing planfile, detach not unmounted; 2 with no plan input |
| `apply-check` | 3 | the flag is off now, no `cfg/_config.yml` found, or an overlay is gone |
| `public-safe` | 1 | a finding; 2 when `--staged` is used outside a git repository |
| `mask`, `materialize` | 1 | the identity cannot open a marker, a file does not parse or a marker is malformed; `mask` ends with exit 1 naming the file for every per-file failure, a missing identity included, so a masking pass never passes silently |
| `verify login` (the okta-opa plugin's command) | 1 | the login proof failed (registration count, resolve, login); 2 with no standing instance |
| `forget instance` | 2 | the instance is still declared |
| `workload describe --env` (the okta-opa plugin's command) | 2 | the builder names no workload connection or role |
| `workload token` (the okta-opa plugin's command) | 1 | the connection issued nothing; 2 outside an Actions job, or with a connection or role name it cannot find |
| `state-migration`, `prune-attachments` | 1 | the step failed (a pull, a list or a removal); the runner stops; 2 on a wrong action, a step without its inputs, or an unknown builder |
| `run --migrate-state` under a dry run | 2 | a move needs `--no-dry-run` |
| `--locked` (global) | 75 | another command holds the tofu lock (`.tofu-plugin-cache/.lock`); the holder's pid is named; 2 without `TF_PLUGIN_CACHE_DIR` in the environment |
| `empty --runtime` | 1 | a leftover or drift; 2 when the runtime cannot answer |
| `test-mods` | 1 | a failed or non-idempotent mod; tests that could not run because no local stand-in is installed or its daemon did not answer (unless `--allow-not-run`); two installed stand-ins with none named (`--stand-in`); with `--strict`, any skip at all |
| `release` | 1 | refused (evidence missing); 2 with no image and no `--declared` |
| `dispose`, `upgrade`, `verify`, `unmount`, `lineage *`, `decrypt`, `reencrypt`, `runtime describe` | 1 | refused or failed |
| `config-drift` | 1 | the committed emission is BEHIND the declarations (the diff is printed); 2 when nothing is committed under `generated/` or the dry run itself fails |
| `runtime-unchanged` | 1 | the runtime's emission changed since the ref (the diff is printed); 0 when only the vendor's newest image moved under a base not yet baked; 2 for an unknown runtime |
| `init-config` | 1 | a release-owned file differs and `--force` was not given; 2 for an unknown starter |
| `identity-attributes` | 4 | attribute writes are disabled (`--apply`); 3 on an invalid plan or a provider conflict |
| `test`, `cleanup` | 2 | retired names; the message names the replacement |
| `scripts/publish-target-ready`, `just index-ready` | 75 | the index cannot take an upload now (an endpoint or a project page down) -- nothing changed, try again later; `publish-target-ready` exits 2 for a target it has no checker for and, with `--refuse-held`, 1 when a project already holds the version |

### The state query

`state query [--strict] [--json]` asks every plugin for its provider's
view of what the system manages (images by lineage tags, storages by
name, groups by gid, memberships and enrollment tokens by API, and each
managed group's resource group and policies against what the identity
module makes) and diffs it against meta-state. It touches nothing and writes
`generated/state-report.json`. Every `run` executes it first
(`--no-state-query` keeps the existing report) and refuses on `[HARD]`
drift. Drift classes:

| Class | Meaning | Hard when |
| --- | --- | --- |
| `missing` | recorded but not found | the record claims liveness: an active storage, a managed group, an enrollment token, a pin to a build lineage does not record |
| `stale` | a pin behind its series head; an active storage lacking its declared lifecycle | never (a policy state, not drift) |
| `changed` | an image's lineage tags disagree with its record; an instance booted a different image; a standing ephemeral (the line says whether `teardown_after` has elapsed or what the policy expects) | never |
| `foreign` | exists, carries our tags, not in the records (e.g. AMIs from failed bakes) | never |
| `unavailable:` | a provider could not answer; no claim is made | never |

The report is expected EMPTY apart from `unavailable:` lines: every line
is actionable, none is "known benign". A run re-tags its own builds after
every bake so lineage tags stay resolved. `changed` on an image means the
tags disagree with the record; the record is the truth (written after the
bake), so `lineage relabel --runtime <rt> [--build <id>]...` re-tags
every recorded build whose real tags differ through the runtime's retag
hook (AWS `create-tags`, GCE `setLabels`), with no meta-state change.
`restamp` fixes the record side, `relabel` the tag side. `relabel`
(without `--build`) also gives the configuration's id, `csis_config`,
to every declared storage and every launched machine on the runtime
that stands without it -- the volumes, filesystems, buckets, disks,
shares and machines made by an older tree, before everything the
system makes carried the id -- through each
storage builder's retag hook and the runtime's; a thing that already
carries another configuration's id is never touched.

An enrollment token deleted out of band is HARD drift, and because the
oktapam provider ERRORS on refresh rather than planning a recreate, the
message names the repair: `tofu state rm` the token, then a gated
identity apply.

**A group's OPA objects rewritten in place** are `changed` drift.
Another configuration that holds the same objects in its own tofu state
can rewrite them keeping their ids -- the resource group's delegated
admin, the policies' rule name and descriptions -- and a query that read
only the CI policy would see no more than that it no longer mirrors the
user policy
([INCIDENTS.md](INCIDENTS.md#the-reference-trees-identity-objects-were-rewritten-by-another-configuration)).
So the query reads each managed group's resource group
(`<g>_rg`) and its user and admin policies back from OPA and compares
them with what `tfmodules/okta_opa_module` makes for that group: the
descriptions, the delegated admin (the group's own `<g>_admin`), each
policy's principal, rule name, ssh privilege, gateway conditions and
server labels (`sftd.tx.group=<g>`, `system.os_type=linux`, compared
whole, so an added label counts). A difference is `changed` and names
each field (`delegated_admins: ['admin_admin'] != ['basic_admin']`); an
absent object is `missing`; neither is hard, because the identity apply
that repairs them is the run a hard drift would refuse. A test holds the
expectations to the module's text. If another configuration manages the
same objects, the identity apply puts them back and that configuration's
next apply undoes it again: that side must let go first, with `tofu
state rm` there and never a destroy. The query does not plan: CI's read
role holds no state object, by design.

A managed group the identity provider could not be ASKED about -- a
lapsed or unsourced key pair (`HTTP 401`), no network -- is an
`unavailable:` line naming the group and the error, never a `missing`
group: the provider made no claim. Only an answered absence (a 404) is
`missing … [HARD]`. The strict query refuses either way (only `stale` is
tolerated), but for the stated reason, and a plain run warns and goes on
as it does for an unreachable cloud.

`state import [--no-images] [--no-storages]` adopts *foreign* artifacts
into meta-state. It writes meta-state only, never the cloud, OPA or tofu
state; importing into tofu state stays a deliberate human step. An
adopted image's lineage record is built from its tags (`imported:
true`): series, run, parent and the first 16 characters of the input
fingerprint, with no mods and no in-bake record. It counts as current
when that prefix matches the tree's fingerprint today, so adopting a
build of today's inputs stops it being baked again; it is not covered
by the release grace, which needs the in-bake record, so a durable
instance is upgraded onto a baked build, not an adopted one.
Adopting is also the way out for an image that stands unrecorded for
any other reason ("When a bake fails").

**Sessions.** `state query`, every run, `preflight` and `just
cloud-preflight` print one `session:` line per credential source, naming
every runtime and state backend that uses it. The core reads no credential
cache itself: each runtime plugin and each state-backend plugin answers
the contract's session hook (`session_status`) with what it read, a fixed
expiry when one is readable, whether the credential renews itself, and
the command that renews it; the core prints and judges the answer. Never
a credential value. The AWS runtime reads an SSO profile's token expiry
from `~/.aws/sso/cache` (static keys and non-SSO profiles have no
readable expiry and are present but NOT JUDGED); the GCP runtime reads
whether Application Default Credentials exist; the docker runtime asks
its daemon `docker version`; the `s3` and `gcs` backends reach the same
reading through their runtime's class, so a backend's bucket credentials
are preflighted too. A session that is expired or expires within
`config.preflight.expected_run_minutes` (default 30) is flagged; the
strict query refuses on it and a run warns. Loading the configuration
needs no session at all: a load reaches no cloud (the runtimes'
networking facts come from `meta-state/runtime-facts.yaml`), so
`validate`, a dry run, `config-drift` and `preflight` itself work on an
expired session, and what refuses on one is what actually calls the
provider -- a real run (its networking check runs before validation),
`validate --online`, the state query and the deferred steps. The
`preflight` command loads the tree and reads the sessions from the
loaded builders, so it needs the age identity (`.envrc`) like every
other command and prints the loader's one line when the tree does not
load. An `sso-session` profile (the live
`noaa`) holds a one-hour access token and a refresh token. While the
access token has not lapsed the AWS plugin reports it present and
self-renewing (it asks the cloud nothing); once it has lapsed the plugin
makes ONE read-only call (`aws sts get-caller-identity --profile <p>`),
which refreshes the cache when the refresh token still works and says so
when it does not: a lapsed token the CLI cannot refresh is EXPIRED, exit
2, with the login command, because a token that answers `Token has
expired and refresh failed` is not one that "refreshes itself", and
`preflight` must never say so of it. A session that lapses mid-run is
environmental, not a defect: it costs the legs that were running, and
the repair is the renew command the session line names (for the AWS
profile, `aws sso login --profile <p>`) then `just full-test-legs`
(the legs alone, without the acceptance tests again).

**Plugins that share bare words.** `preflight` (and so `just
preflight`) also reads the installed plugins' registrations. When two
installed plugins register the same bare word under one classification
for different classes -- the case in which a tree that writes the word
bare is refused as ambiguous, naming both qualified forms -- it prints,
before the session lines, one warning line for the pair in each
classification they share words under, naming each plugin's namespace
with its distribution (the namespace alone when no installed entry
point names one), the words they share and the classification, and what
to do: uninstall one, or reinstall the environment. The warning does not
change the exit code: using such a word is refused already, by
`validate` and by every run, and a tree that writes none of the shared
words, or writes them qualified, is not stopped by it. One class that
several plugins register (the `tofu` version checker) is not ambiguous
and is not warned of, so a normal install prints no such line. The
usual cause is an environment upgraded in place across a release that
renamed a package ([Installing a release](#installing-a-release)).
The check keeps no list of old names: it holds for any two plugins.

## 2. The developer workflow

### Setting up

`just init` runs `uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all` and installs the pre-commit hook
(`git config core.hooksPath .githooks`). It is idempotent. Python is run
as `uv run python`; the CLI as `uv run cs-image-system` (what every recipe
does). The Justfile here is the DEVELOPER's:
the contract, the bar's parts, the golden, the release, and `just cli ...`
against the reference configuration for the system's own live proofs. The
cycle recipes (`cloud-*`, `ci-login-proof`, `sft-install`) belong to a
configuration repository's own Justfile, which the release ships and
`cs-image-system init-config` writes; the reference configuration has one
and its cycles run from there (section 4).

### The acceptance tests: `just test`

`just test` runs the local acceptance tests, every check blocking: `lint`
(ruff over `src`, `packages` and `tests`: pyflakes with no rule ignored,
bugbear, import sorting and a complexity ceiling, the measured maximum,
which only falls; and the REUSE lint), `typecheck` (pyright, standard
mode, 0 errors), `pytest` (the unit tests, the golden emission included),
then four runs that each install one part alone, each distribution
this repository builds from the workspace's built wheels (the Packer
image builder, which `test-core` and `test-docker-alone`'s high end
reach, comes from the index by its range, released from its own
repository), in an empty environment outside the workspace, so a
dependency the workspace happens to supply cannot hide a missing
declaration: `test-core` (the core's own suite with no provider plugin
installed), `test-kit-alone` (the kit as a plugin author installs it),
`test-terraform-alone` (the two shared terraform libraries) and
`test-docker-alone` (the docker family's own suite). Each of the four
fails when no test was collected, any was skipped, or any failed.
`just verify` is its alias. It needs no live configuration and no
credentials: the tests own the frozen fixture and export its TEST
identity themselves. There is no looser recipe: the contract test
asserts that a `ci` recipe with a non-blocking type-check stays gone.

The tests run over private copies of the fixture with every cloud and
tool execution stubbed. The fixture's identity is POSIX, so no test here
loads the Okta plugin or needs its credentials; the Okta plugin's own
tests run in its repository.

**What it needs on your local machine.** No cloud, no credentials and no
container daemon, but four tools on the `PATH`, which `just init` does
not install: `just` (the recipes; some tests run recipes themselves),
`uv` (the workspace's venv, and every `uv run` the recipes make),
OpenTofu as `tofu` (a few tests run a real `tofu init`, for example the
local state backend's) and `git` (tests that read this checkout or make
throwaway repositories). A test that needs one of them and does not find
it fails, naming the tool and the line that installs it, rather than
skipping, because a skipped test is a test that did not run. Those
install lines live in one place, `TOOLS` in
[tests/harness.py](../tests/harness.py): on your local machine with
Homebrew, `brew install just opentofu git`, and
`curl -LsSf https://astral.sh/uv/install.sh | sh` for `uv`; on other
systems, the install pages each line names.

**How long it takes, and why it runs in parallel.** The `pytest` step
spreads the tests over every core of your local machine (pytest-xdist,
`-n auto`), so the whole of `just test` takes about ten minutes where one
test at a time took about thirty; the four isolated runs still run one
after another. The strict session counts a skip from every worker, so a
parallel run fails on a skip exactly as a serial one does. `just
test-one` stays serial; add `-n auto` to it for a large selection. The
tests' own git commands never sign a commit or a tag, whatever your
global `commit.gpgsign` says: many signing requests at once fail now and
then, and a scratch repository's history proves nothing about signing
([tests/conftest.py](../tests/conftest.py)).

### `just full-test`

Everything `test` does (the acceptance tests), then the slow and
external legs, in one run of the leg runner (`scripts/release.py legs
--bar`). Its words are checked first, so an unknown one is refused
(exit 2) before anything runs; a failing `just test` fails the run
before any leg starts. `just full-test-legs` runs the legs alone, for a
re-run after a session renewal without the acceptance tests again.

The legs are one table in `scripts/release.py` (`LEGS`), and the table
is the one place they are written down: `just full-test-legs list`
prints each leg in run order, what it needs and its command, so this
page does not repeat it; read the list there for which legs run and in
what order. The legs that read the reference configuration run over a
private copy of it, never the checkout itself: its `.git`, `generated/`,
`_private/` and `.tofu-plugin-cache/` are not copied; the copy's
`tofu init`s use this repository's own provider cache, so the
gigabytes of the configuration's are never copied; and it carries its
own `tfmodules/`, so nothing is copied beside it. A configuration repository's own
`full-test` copies it the same way. The two Podman legs are in no gate:
`just test-podman` runs them, with the same verdict and exclusions
([Podman as the daemon](#podman-as-the-daemon)).

Each leg needs nothing, or one or both of two prerequisites: `docker`
(`docker info` answers) and `reference` (the reference configuration is
configured at `config_root`, it loads, and `just preflight` finds every
runtime session present). Each prerequisite is asked once, before the
first leg, and said on its own line. One that is missing fails every
leg that needs it, and the line names those legs and why: for the
reference, whether there is no configuration, it does not load, or a
session is absent or expired (naming the session). No leg is skipped,
and nothing in the environment excludes one. To run without a leg or a
prerequisite on purpose, name it: `just full-test without=reference`
or `just full-test-legs without=test-docker-cycle` (repeatable; an
unknown name is refused, exit 2, before anything runs). The legs that
run pytest do so under the strict session, so a test that skips fails
its leg.

The last line is the verdict, and the exit status follows it:

| Last line | Exit |
| --- | --- |
| `full-test: passed (N legs ran)` | 0 |
| `full-test: passed WITH EXCLUSIONS (N ran, E excluded: <names>)` | 0 |
| `full-test: FAILED (N ran, F failed: <names>; E excluded)` | 1 |

A pass with exclusions says so on its last line, so it can never be
read as a full pass; a release refuses any `without=` word, so a
release's gate never has one.

Identity credentials are not a leg's prerequisite, so no leg fails or is
excluded for want of them; what their absence does is the identity
plugin's. When the configuration the live legs read declares Okta
groups, the Okta plugin (layered in from the index for those legs)
refuses the load with exit 2, naming the remedy, while
`TF_VAR_<team>_key` or `_secret` is unset, so the leg fails rather than
passing on less; without `OKTA_API_*` it only warns and skips the plan
of its read-only user root (the plugin's own behaviour, noted for its
repository in specification 008). Set both in the configuration's
`.envrc` before the run. Run it before declaring a phase done. A
release runs it only when asked with `--full`: an interim release is
gated by the lighter check, and says beforehand when the full proof is
probably needed ([Releasing until 1.0](#releasing-until-10)).

### The golden

[GOLDEN.md](../GOLDEN.md) describes it in full. `tests/fixtures/golden/`
is exactly what `run --all` emits over the frozen fixture plus three
meta-state files (`identity.yaml`, `storage.yaml`, `launch-params.yaml`);
`tests/test_golden.py` regenerates the emission in memory and reports
a removed file, an added file, and a unified diff per changed file.

A byte-identical golden is the acceptance proof for a refactor. When a
change is meant to move the emission, run `just golden-regen`
(`uv run python tests/golden.py`), **read the diff**, and say in the commit
message that the move is intended. Regenerating to make a test pass is
how a defect becomes the expected output. Two traps: provisioned content
(playbooks, scripts) is hashed, so a comment change there moves
`content_hash` and `csis_fingerprint` and would re-bake images; a copy of
the configuration needs the modules beside it (`cs-image-system modules
--write <copy>/../tfmodules` writes them from the installed plugins).

### What a run's log shows of the commands it ran

Every command the running process spawns in place of a script line
(`tofu init`/`plan`/`apply`, a packer build) has
its captured output in the log: the last 40 lines of stdout and of stderr
at INFO under the command's name, the whole of it at DEBUG, colour codes
stripped. That is where tofu's `Plan: 0 to add, 1 to change, 0 to
destroy` and `Apply complete!` are read during an applying run, so the
apply's verdict is readable in the log and not only a failure's
([INCIDENTS.md](INCIDENTS.md#the-applys-verdict-could-not-be-read-in-the-log));
`tofu show tfplan` in the root is still a way to read the plan
afterwards, since the runner leaves the plan file behind. The deferred
steps that are the system's own commands (`gate-plan`, `apply-check`,
`prune-attachments`, `release --declared`, ...) run in the process
itself, so their output is not captured and tailed: a verdict line such
as `Plan passes the apply gate.` or `released: ...` prints where it is
produced, on the run's own stdout or stderr, ahead of the step that
follows it. The nested teardown run is one of those steps: it runs in
the process itself, so its log lines are in the run's log whole and as
they happen, the commands IT spawns (its `tofu init`/`plan`/`apply`) are
captured and tailed in the same way, and what it prints on stdout (its
summary, its gate verdicts) is sent to stderr. A script run by hand
(`run-*.sh`) shows everything.

### `config-drift` and `fixture-live`

Is the committed emission current with the declarations? `cs-image-system
config-drift` (`just config-drift` in a configuration repository and
`just cli config-drift` here) runs a headless dry `run --all` in a
process of its own over a private copy of the configuration and compares
it with the `generated/` tree committed at its HEAD. The copy leaves out
`.git`, `generated/`, `_private/` and the provider cache
(`.tofu-plugin-cache`, or wherever `TF_PLUGIN_CACHE_DIR` points inside
the tree): the copy's run reads the original's cache through that
variable, because copying it (gigabytes) can fill a disk. The run takes
minutes, nearly all of it a `tofu init` per root, so the command says on
stderr what it is doing as it goes -- the copy with its size and time,
each lifecycle as it starts, each root's `init`, the comparison, the
total -- and never looks stuck. Tool residue (`.terraform`,
`.terraform.lock.hcl`, `tfplan`, `temp_assets`), the run-local files
(`run-summary.json`, `state-report.json`, `generated/release/release`,
`generated/retention/retention`), run ids and the run's date stamp in
image names are normalised, and the runner scripts lose the two lines
per root that only an APPLYING run emits (`apply-check` and `tofu apply`;
an applying run commits the script it executed, and those lines are a
function of the invocation, not of the configuration, so an applying
run's commit never fails the next `config-drift` as "BEHIND"); nothing
else legitimately differs, so a machine's absolute
path appearing in the emission IS drift. Exit 0 when
current, 1 with the diff when the committed emission is BEHIND the
declarations, 2 when nothing is committed under `generated/` or the dry
run itself fails. A dry run's `init` skips the backend, so no state
access is needed. `cs-image-system runtime-unchanged <rt> [--ref REF]`
is the same comparison for one runtime's emission directories across
records (what CI's guard uses), and it reads the vendor's newest image
moving under a base with no build yet the same way: named, and exit 0,
because a vendor move alone gives the guard nothing to apply
([INCIDENTS.md](INCIDENTS.md#the-vendors-newest-image-moved-under-a-base-this-tree-had-not-baked)).
A diff too long to show whole is never read as a vendor move, by either
command.

`just fixture-live` is the system's own live proof and what
this repository's CI `live` job runs: with no cloud session (the frozen
fixture declares no cloud runtime since the AWS family moved to its own
repository, as the Google Cloud family had before it, so `validate
--online` asks no cloud; it declares no OPA team either, since its groups
became POSIX ones when the Okta plugin moved to its own repository) and the
fixture's committed TEST identity, `validate --online` over the fixture, a headless
dry `run --all --no-state-query` over a private copy with the installed
modules written beside it (`cs-image-system modules --write`; the state
query is off because the fixture's declarations are
synthetic and reality would read as drift), then `test-mods --strict`
over the copy under docker. Without docker the modification tests fail
the run, said so; `just fixture-live without=docker` (its one word,
the leg runner's) excludes them on purpose, and the last line then says
`fixture-live: passed WITH EXCLUSIONS (excluded: test-mods)` rather than
`fixture-live: passed`. Exit 0 when every part that ran passed, 1
otherwise; any other word is refused, exit 2, before anything runs.

### Public-safe and the hook

Both repositories are public by design, so one scanner
([public_safe.py](../packages/engine/src/cs_image_system/engine/public_safe.py))
sits wherever a commit happens and reads bytes (a zipped `tfplan` is
opened and its members scanned):

- **refused by name** at any depth: `tfplan`, `*.tfplan`, `*.tfstate`,
  `*.tfstate.*`, `*.tfvars`, `*.tfvars.json`, `.envrc`, `*.pem`,
  `.private_key.*`, `.public_key.json`;
- **hard rules**, everywhere including prose and tests: a JWT, a PEM
  private-key body, an AWS access key, a GCP service-account file, a Slack
  or GitHub token, an age identity, a `TF_VAR_*=` assignment with a
  literal value;
- **soft rules**, skipped in `*.md`, `docs/` and Python test modules: an
  email address (example domains excepted) and a long mixed-case base64
  string;
- **public by structure**, blanked before the rules run: `ENC[age:…]`
  ciphertext, age public keys, lock-file hashes, SSH public keys,
  scp-style git URLs.

Everything else accepted as public is listed **by decision, with the
reason**, in `cfg/_config.yml` `public_safe.allow`: a substring, or
`path:<glob>` for a file accepted whole (the fixture's TEST identity).
A finding names the path, the rule and the first characters of the value,
never the value.

Where it runs: a `--commit` run scans every file it is about to stage;
the plain [.githooks/pre-commit](../.githooks/pre-commit) runs
`public-safe --staged` on every hand commit in both repositories (`just
hooks` installs it here, `just init` (or `just hooks`) in a configuration
repository, whose Justfile the release ships; the hook
finds `cs-image-system` on `PATH` or in either checkout's `.venv`); `just
public-safe` scans this checkout (tracked files plus untracked files that
are not ignored, with the fixture's allow list) and CI's `verify` job
runs it; a configuration repository's `just public-safe` scans its tree with its
own allow list, and runs before any publication. Allow a value by
decision, never by bypassing the hook.

### The frozen fixture and the reference configuration

Every recipe that reads the reference configuration (`cli`, `test-mods`,
`preflight`, `reuse-live`, `full-test-legs`) depends on the private
`config-guard` recipe, which exits 2 with the clone command when
`<config_root>/cfg/_config.yml` is missing. `just test` never needs it.
The reference configuration stands alone: its own `Justfile`,
workflows, hook, `.gitignore`, `tfmodules/` and `.csis-version` come
from the release through `init-config`, its
`module_source_base` is its own `tfmodules`, and its cycles run from its
checkout (`cd ../cs-image-system-testconfig && just cloud-cycle
gcloud-east1`, with `CSIS` in its `.envrc` pointing at this checkout's
venv while the system is developed). `just cli ...` here reads it for the
system's own proofs and nothing more.

Either way the command is then this checkout, a development install, and
the reference pins a release in `.csis-version`: every committing run
there (`just record`, the `cloud-*` recipes that run, `just cli run ...
--commit`), and a committing `lineage restamp`, is refused before it
does anything unless it is told to go on
(`CSIS_ALLOW_UNPINNED=1 just record`; [`--commit`](#--commit)). That is
deliberate. A record made by this checkout is a statement about
unreleased code, and the reference's CI, which installs the pin, judges
it BEHIND whenever the emission moved since that release. Use the
variable for a proof that needs the checkout's code and say so in the
commit that follows; make the record that `main` will carry with the
pinned release (`CSIS="$HOME/.local/bin/cs-image-system" just record`).

The fixture's groups and users are POSIX ones (the `posix-local` and
`posix-users` builders), each group with a literal gid, so its emission
has no identity root and loads without the Okta plugin; the Okta
plugin's instance suite has its own fixture and golden in its own
repository. The fixture carries no `meta-state/` and no generated output; its instance
subjects (`container-test` on docker; the AWS subjects `test` and
`test2` are the AWS family's fixture's, and the GCE subject `gce-test`
the Google Cloud family's, each in its family's own repository) are
declared in its own
`instances/instances.yaml`; its rosters are encrypted entry by entry to
the fixture's own committed TEST identity (`.age-identity`, public key
`.age-recipient`), which the harness exports as `CSIS_CONFIG_IDENTITY`.
`tests/test_fixture_personas.py` pins that a real roster cannot return;
the fixture's allow list names no real domain. Never put a real name in
the fixture, the golden or a test.

A change that touches the reference configuration is committed and
pushed on that repository's `develop` branch as part of the same piece
of work; its `main` is what its own CI performs on.

### Branches

Every piece of work happens on its own feature branch
(`git flow feature start <name>` with git-flow-next, or
`git checkout -b feature/<name>` from `develop`) and finishes with a
**squash-merge** into `develop`; the feature branch is **kept** and
pushed, never deleted:

```sh
git flow feature finish <name> --squash --keep --push --squash-message "<summary>"
git diff develop feature/<name>    # must be empty
```

The squash keeps `develop` readable as one commit per piece of work; the
kept branch preserves the step-by-step history. Never commit directly to
`develop` or `main`; never force-push a shared branch. A
documentation-only change skips the bar but not the tests that read the
documents, which run alone for such a change (`just test-one
tests/test_docs_contract.py ...`; say so). Four tests are about the
documents: `tests/test_docs_contract.py` reads
[DAILY_DRIVER.md](DAILY_DRIVER.md), the root `README.md`,
[PLUGINS.md](PLUGINS.md), every package `README.md` and every starter's
`CI_SETUP.md` (the README contract, every relative link);
`tests/test_docs_examples.py` reads every starter as a team holds it
(rendered from `docs/examples/_skeleton/` and the starter's own directory,
the installed plugins' modules under `tfmodules/`), its `README.md` and
`CI_SETUP.md` included, and holds the built wheel equal to the source;
`tests/test_docs_image_sources.py` reads every runtime plugin's
`README.md` image-query table and the contract README against the
code; `tests/test_ci_runner.py` reads [CI_RUNNER.md](CI_RUNNER.md)'s
tool table against the runner image's Dockerfile and probe and the
starters' `executables.yml`. Others pin a phrase or a count in this
page, [CONFIGURATION.md](CONFIGURATION.md) and the daily driver
(`tests/test_container_runtime.py`, `test_output_image_name.py`,
`test_release_on_main.py`, `test_bootstrap_coverage.py`,
`test_committed_files.py`, `test_dev_pin_install.py`), so a change to
one of those three pages runs them too; `grep -l '<page>.md' tests/*.py`
names the set.

<a id="just-build-just-release-just-publish-just-publish-tree"></a>

### `just build`, `just release`, `just publish-tree`

`just build` packages the system and every workspace member (sdist +
wheel: forty-four files) under `dist/`; no tests. The builds are
reproducible -- two builds of one tree are byte-identical -- which is what
lets the release compare a package it does not bump with the files the
index already holds (step 3), and lets the publish workflow skip a file
the index already has instead of uploading it again.

`just release <target> [--full] [yes]` cuts a release and pushes it; it
uploads nothing itself. The push of its tag runs the publish workflow,
which publishes the release to TestPyPI, the one index every release
goes to until 1.0 ([Releasing until 1.0](#releasing-until-10) says why,
and what the words below choose). Run it from `develop`: it moves to
`main` itself, and ends back on `develop` with both branches and the tag
pushed. `<target>` is a part for `bump-my-version` -- `patch`,
`minor` or `major` open the next version as its first development
release (`0.1.0` → `0.1.1.dev1`), `dev` is the next development release
of the same version (`0.1.1.dev1` → `0.1.1.dev2`), `stage` finalises it
(`0.1.1.dev2` → `0.1.1`) -- or an explicit version; until 1.0 only the
third number moves, so `patch`, `dev`, `stage` or a version that moves
the third number. There is no index argument: `pypi` among the words is
refused, naming the standing decision, before anything is asked, and
`test` is accepted and changes nothing. `--full` puts the full proof in
place of the lighter check (step 3). The words come in any order. `yes`
is the dry form: the probes, the advisory, the version, and one line
`release: dry -- would run: <command>` for every branch move, push and resync the real form would
make, in its order (read from the refs: the dry form checks nothing out,
so from `develop` it still refuses a `main` that cannot fast-forward);
nothing is changed, no ref and no file. A venv behind the checkout is
said in the dry form rather than refused, since the real form syncs it
before it asks. The family's logic
is `scripts/release.py` (every step a function, held by
`tests/test_release_script.py` against a stubbed shell); the
recipes (`release`, `release-take` and the private `_release-probes`)
hand it the release branch and the live configuration's root,
and the configuration's working tree is read in one place there
(`read_sibling`: its path, whether it is configured, its branch, its
dirty files, its tags). The real form, in
order:

1. the probes, before anything changes: the checkout is on `develop`
   (the release moves to `main` itself, step 2), or on `main`
   (every release, development or final, is cut there, so a version can
   never be cut from a working branch; the Justfile's `release_branch`
   names it once) with `develop` an ancestor of it, so a release never
   leaves landed work behind; or the checkout is on a maintenance branch
   `release/<major.minor>`, an old version's fix cut while `develop` is
   past it, which skips the ancestor check; any other branch is refused
   by name; the working tree is clean (the refusal names the remedy; the
   IDE's workspace file is untracked, so the editor rewriting it cannot
   dirty the tree); TestPyPI can take an upload and
   holds the version for no project (`scripts/publish-target-ready`,
   below; a version is never re-cut, because a deleted version's files
   can never be uploaded again); no token is asked for, since the
   release uploads nothing and the publish workflow needs none; no
   `v<version>` tag exists here (the local record of a version that was
   cut, deleted from the index or not); `dev` on a final version is
   refused (open the next version with `patch` first); the checkout has
   the remote `origin` the release will push to; and, after `git fetch
   origin`, origin holds no commit that a branch the ending pushes lacks
   (`main` and `develop`, or the maintenance branch alone): one that
   does would refuse that push after the commit and the tag, leaving a
   release cut here that nothing publishes. The refusal names the
   branch, the count and the remedy (`git checkout <branch> && git merge
   --ff-only origin/<branch>`, or a reconciliation when that cannot
   fast-forward), and changes nothing but the remote-tracking refs the
   fetch moved. A local branch AHEAD of origin passes: the ending pushes
   it. The dry form fetches and says the same, one line either way
   (`release: origin holds no commit the local main or develop lacks
   (fetched)`). Then one more line, in both forms and never a refusal,
   names the local annotated tags origin lacks (`git ls-remote --tags
   origin`): `release: local annotated tags origin lacks stay behind
   (the ending pushes v<version> alone): s113-before, checkpoint`, or
   `... alone): none`. They stay behind because the ending pushes the
   release's own tag by name (step 6: pushed together with it, more
   than three tags at once would start no tag run on GitHub); the line
   is there so you see them before the cut, and push or delete the
   ones that matter yourself. When `ls-remote` fails the line says so
   and the release goes on. Last, without `--full`, the advisory, in
   both forms and never a refusal: when a path that only the full proof
   exercises changed since the newest fully proven release, or the take
   will push the reference's `main` (`release-take ... main`), one line
   `release: a full proof is probably needed: <reasons>; run with
   --full` says so, and the release goes on with the lighter check
   ([Releasing until 1.0](#releasing-until-10) says which paths);
2. from `develop`, the move: `git checkout main` and `git merge
   --ff-only develop`. A `main` that cannot fast-forward (it holds
   commits `develop` does not) is refused before the checkout, on
   `develop`; then `uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all`, from every starting branch,
   because a branch switch rewrites the files the two branches differ in
   and the venv falls behind the checkout (the venv probe refused a
   release once, right after a switch to `main` by hand). From here to
   the bump (step 4), a refusal or a failure -- a probe, the gate, the
   index asked again -- checks `develop` out again, puts `main`'s ref
   back where it was, and says so (`the checkout is back on develop, and
   main is where it was`);
3. the probes (`release.py probes`, behind the private recipe
   `_release-probes`, one line each, before
   anything changes; the dry form prints the same verdicts): the venv is
   in step with the lock (`uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all --check`, because every
   recipe runs `uv run --no-sync` and a venv behind the checkout answers
   with stale metadata; after the resync it passes, and a refusal names
   the checkout whose venv is behind, for a run whose venv is another
   checkout's); then every package whose version the release
   does not move -- the manifests the bump's `glob_exclude` names, the
   contract, the kit and the two terraform libraries, private ones
   skipped -- is either not on TestPyPI
   (the publish workflow uploads it fresh) or held there as exactly this
   tree's build
   (`scripts/own-versions-current`: the package built as `just build`
   builds it, into a temporary directory, each file's sha256 compared
   with the index's JSON API, `<host>/pypi/<name>/<version>/json`). It
   exists because an index never takes a second build under a version
   it holds, so a package changed without its own bump is otherwise
   refused at the publish workflow's upload, after the tag -- as the contract's
   `0.4.0` was, docstrings changed and the version not bumped; the
   reproducible builds are what let the probe foresee it in seconds.
   A difference is refused (exit 1), naming the package, the version,
   the index and the manifest to bump; an index that cannot be asked
   is refused too (exit 2), never guessed. Neither the JSON API nor
   the probe can see a file deleted from the index, whose name the
   index refuses forever, so a version whose files were deleted needs
   its own bump all the same. Then every family released from its own
   repository (the AWS family, the Google Cloud family, the Okta identity
   plugin) and the Packer image builder, released from its own as well, is
   named by a range in the tree, never by an exact pin a release left
   behind (`scripts/with-released-families --pinned` names any: step 4
   leaves an exact pin as it finds it, so such a tree would ship the old
   family version again; put the range back in `pyproject.toml`, `uv
   lock`, commit), and has a
   TestPyPI release inside the range its extra names
   (`scripts/with-released-families --check test`), since step 4 pins
   the newest one; the SDK's surfaces (`just surface-check`); and docker
   answers (the quickstart page's run in the lighter check and
   `full-test`'s legs both need it). Under `--full` also every runtime
   session of the live configuration is present (`just preflight`; a
   `full-test` without them fails its reference legs, and a release
   accepts no `without=` word to exclude them), said with the minutes the soonest-expiring session has left
   (`scripts/session-minutes-left`, which reads each plugin's own expiry
   -- for an SSO profile the cached access token's `expiresAt` -- even
   where the session renews itself, because the CLI's refresh can fail
   on a lapsed token). A
   `--full` release takes about an hour, start to commit, and an SSO login
   lasts one, so under an hour left the line says to log in again from
   a second terminal about halfway (a running run picks the new token
   up). Said, not refused on; a token that has already lapsed (which
   `preflight` judges too) is refused, naming `aws sso login`, and so is
   an answer the probe cannot read (named, never guessed). A refusal
   names its remedy and changes nothing;
   then the gate: by default the lighter check, the acceptance tests
   (`just test`) and the quickstart page's own commands (`just
   test-quickstart`, which needs a container daemon); under `--full` the
   full proof: `full-test` run by the leg runner inside the release
   (`just test`, then every leg, with no exclusion possible, so a leg
   whose prerequisite is missing fails the gate), with its `test-mods`
   leg run with `--force` in this gate, so the modification-test
   evidence at `<config_root>/meta-state/mod-tests.yaml` (written in the
   LIVE configuration) is this gate's own and never a file left there
   or an earlier run's cached pass; and a live checkout clean apart from
   it. Then, since the gate takes twenty minutes to an hour, what can
   change meanwhile is asked again while a refusal still leaves a clean
   tree: origin fetched again (a branch the ending pushes that moved is
   refused); under `--full`, and for `release-take` in either form, the
   reference's prerequisite again (`just preflight`); under `--full` the
   sessions' minutes again; and TestPyPI again. The dry form's plan
   names each of these steps;
4. `bump-my-version bump <part>` (or `--new-version`): every `version =`
   line and every `== <version>` pin between the packages, and the
   release named in the first install command of the quickstart page and
   of each cloud starter's README, in one move
   (`[tool.bumpversion]` in the root `pyproject.toml`); then `uv lock`;
   then each family released elsewhere, and the Packer image builder,
   pinned exactly in the root's extras at its newest TestPyPI release
   inside the extra's range
   (`scripts/with-released-families --newest test`, said in one line),
   and `uv lock` again, so the released umbrella names every one of the
   system's names exactly ([Releasing until 1.0](#releasing-until-10)
   says why that matters). A failure from here on leaves the checkout
   on `main` (or the maintenance branch) with the bump uncommitted, to
   discard (`git checkout -- pyproject.toml packages/*/pyproject.toml
   uv.lock`) once the cause is read; nothing has been pushed or
   published;
5. under `--full`, the mod-test evidence committed in the live repository
   (`release <v>: modification-test evidence`); then the release's row
   at the top of [CHANGES.md](CHANGES.md) (its `#r<version>` anchor,
   dots as dashes, the date, the version and the commit's subject; on
   `main` every stage row still "not yet" released takes the version,
   since the tag contains it -- a maintenance branch's release stamps
   none), and `pyproject.toml`, `packages/*/pyproject.toml`, `uv.lock`
   and `docs/CHANGES.md` committed here (`release <v>`) and the
   annotated tag `v<version>`, whose message carries a `gate:` line
   naming what the gate ran (`gate: the lighter check: just test, just
   test-quickstart`, or, under `--full`, the full proof with the count
   and names of the legs that ran and none excluded) and, under
   `--full`, the line `fully proven: full-test` (the line the advisory
   measures from); then the families' ranges put back in the root's extras, the
   tree's own between releases, in a commit of their own (`after
   release <v>: the released families back on their ranges`). The
   release is committed and tagged by then and nothing is pushed, so a
   step that fails here (the lock, the commit) stops with what a failed
   push says: the version and its tag stand, nothing is on TestPyPI, and
   the steps of this restore that are left are named, to run by hand,
   then `just release-finish <version>`, which does the ending;
6. the ending, the recipe's own: `git push origin main v<version>`,
   `main` and the release's own tag by name, so no other local tag
   travels with them (GitHub starts no run for tags when more than
   three are pushed at once); the tag's push starts the publish
   workflow, which uploads every public project to TestPyPI
   ([This repository: the Publish workflow](#this-repository-the-publish-workflow));
   then `git
   checkout develop`, `git merge --ff-only main` and `git push origin
   develop`, so `develop` takes `main` back; and last `uv sync
   --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all` again, since the switch and the moved lock left the venv
   behind once more. From a maintenance branch the ending is `git push
   origin release/<major.minor> v<version>` and the resync; `develop`
   is not touched. The push of the tag is what publishes: a release
   committed and tagged here and not pushed has published nothing, and
   pushing it is the continuation.

The closing line says the version is committed, tagged and pushed, what
was pushed (the commands, in order), the branch the checkout ends on,
with its venv synced, and that the tag's push publishes it to TestPyPI
(`just release-watch <version>` waits on that). A failed step of the
ending -- a push the remote refused, say -- stops there and exits
non-zero: the version is committed and tagged locally, and the line names
the command that failed, says whether the tag is up on origin (so
Publish has started), not up (so nothing is on TestPyPI yet), or that
origin could not be asked, and names `just release-finish <version>`.
Once the cause is fixed, that one command finishes the release
(**Finishing a release**, below).

**The release branch.** `develop` is where work is done and
`main` is where releases live. `main` is always `develop` plus release
commits and moves only by fast-forward: before a release `main` takes
`develop` (the release's own `git checkout main && git merge --ff-only
develop`), the release commit and the tag land on `main`, and `develop`
takes `main` back the same way, so both carry the release and both
histories stay linear. `develop` may be ahead of `main` for as long as
it likes and is behind it only between the release commit and the
fast-forward back. If a stage landed on `develop` during a release the
fast-forward back refuses, and the release's last lines name it; the
fallback is one merge commit of `main` into `develop`, never a rebase of
pushed commits. A failed release leaves its evidence on `main` alone:
an uncommitted bump in `main`'s checkout when a step after the bump
failed (step 4); a refusal before the bump leaves nothing, since it returns to `develop`
with `main` where it was. `git flow release` is not used (its finish makes a merge
commit and a back-merge). A maintenance branch `release/<major.minor>`
is accepted by both recipes for the day a tree needs a fix to an old
version without taking the work since (0.1.5 cut from 0.1.4 plus one
fix while `develop` is past it); the index refuses a re-cut and
`bump-my-version` takes an explicit version, so nothing else is built
for it until one is needed. A tree older than 0.1.6 cut its releases on
`develop` and left `main` unused ([CHANGES.md](CHANGES.md#s107)).

**Finishing a release: `just release-finish`.** A release whose ending
failed after its tag (a refused push, a lost network, a failed restore
of the ranges done by hand) is finished by `just release-finish
<version>` (`release.py finish`): it pushes the release branch and the
tag `v<version>` by name, checks out `develop`, fast-forwards it to the
release branch and pushes it, and syncs the venv again (from a
maintenance branch: that branch and its tag, `develop` untouched). Each
step is skipped when it is already done, so it is safe to run again; it
refuses, changing nothing, when there is no tag `v<version>` here or
neither `main` nor a `release/<major.minor>` branch holds it, and it
takes no other word. Its last line says how many steps it ran, how
many were already done, and the branch the checkout is on.

The release uploads nothing itself, so there is no part-way upload for
it to resume: `just publish`, which an earlier release finished a
stopped upload with, is gone. A publish run that stopped part-way (an
outage, a limit) is run again (`GH_PAGER=cat gh run rerun <run>
--failed`), and uploads only what TestPyPI does not hold yet; a Publish
run that never started is started on the tag with `GH_PAGER=cat gh
workflow run publish.yml --ref v<version>` (Publish takes a dispatch on
a `v*` tag; `just release-watch` names that command when the run is
missing) ([Releasing until 1.0](#releasing-until-10)). A rerun is for
an outage or a limit, and only seldom for the minutes after an upload:
what the publish workflow uploads is listed by TestPyPI before the
installer can fetch it, and each step that installs what a release
just published deals with that its own way. The release-take asks
whether the whole release installs (`scripts/index-knows
--installable`) and waits for two yeses in a row before it runs the
take. After a final release, the publish workflow's `starters` job
waits the same way (`just wait-installable <version>`) before `just
publish-starters` pushes, so the template repositories' CI, whose
"Install the released system" installs the release the moment that
push lands, starts only after TestPyPI has served the whole release
twice. This repository's isolated runs ask once whether a listed SDK
library installs and, when it is this checkout's own version and does
not yet, test this checkout's build instead and say so; when the
install then cannot find a version that yes named (a cache behind the
one asked), they do the same, said, so CI on a release's own pushes
needs no rerun for the race. A take on a tree with the take of the
first release after specification 015 tries its install again until it
succeeds or ten minutes pass. Three places can still meet the race: a
take on a tree still on the take before that one; seldom, a template
repository's "Install the released system", which installs once with
no retry, when its runner asks a TestPyPI cache still behind the one
the `starters` job asked; and, as seldom, the same step in the CI that
runs on a take's own push (the reference configuration's, or an
adopter's right after `just take`), whose runner may ask a cache behind
the one the take installed from. That failure names a package not
found or no version of it; a rerun of the failed job is the answer
there, as it is for an outage
([CI_SETUP.md, 3.9](examples/_skeleton/CI_SETUP.md#39-when-it-fails),
[INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)).

**The whole walk: `just release-take` and `just release-watch`.** A
release is taken by the live configuration (`config_root`: the
reference configuration beside this repository, or
`CSIS_CONFIG_ROOT`), and its CI runs for twenty to thirty minutes
after the pushes, so the walk is two commands, and a login halfway
through a `--full` release:

```sh
# release walk -- box 1 of 2 -- v2
# about an hour with --full, twenty minutes or more without; halfway
# through a --full release, from a second terminal: aws sso login
just release-take <part|version>      # [--full] [main] [yes]
```

```sh
# release walk -- box 2 of 2 -- v2
# twenty to thirty minutes: the runs the pushes started, one verdict each
just release-watch <version>
```

If box 1 ends naming `just release-finish <version>` (a push after the
tag failed), fix the cause the line gives, run that command, and then
box 2. If box 2 says `NEVER STARTED` for a run, run the `gh workflow
run ...` command its line ends with (with `GH_PAGER=cat` before it),
then box 2 again: it judges the newest run.

`just release-take <part|version> [--full] [main] [yes]` is a separate
recipe, the operator's decision: `release` alone still serves a
configuration that takes a release at its own pace. Its logic is
`release.py release-take`, in this order:

1. the live configuration is asked first, before anything changes
   here: it is configured (`cfg/_config.yml`), a git checkout, and its
   `Justfile` has a `take` recipe (`just --summary` there); otherwise
   it refuses naming which, with nothing changed;
2. the release, exactly as `just release <part|version> [--full]` runs
   it, probes, advisory, gate, tag, pushes and resync included; with
   `main` and without `--full`, the advisory also names the applying
   cycle the take will start in the reference;
3. the version read back from the tree the release left (`bump-my-version
   show current_version`, and the tag `v<version>` here), never
   recomputed from the part;
4. a wait until the whole release can be installed from TestPyPI:
   `scripts/index-knows --installable
   'cs-image-system[all]==<version>'`, asked every thirty seconds, an
   hour at most, until it answers yes twice in a row. The tag's push
   publishes the release, many projects uploaded one after another, and
   TestPyPI lists each new version a little before the installer can
   fetch it, so a listing proves nothing about the take's install. The
   umbrella with every extra pins every package the release published
   and every family it pins, so when the installer, asked afresh with no
   cache, resolves it, the take's install will too; two answers in a
   row, because one of TestPyPI's caches can answer ahead of another.
   While it waits the wait says each new reason the installer gives
   (the package it cannot fetch yet), and an ask TestPyPI did not answer
   counts as not yet;
5. `just take <version>` in the live configuration, with `main` passed
   through when given (the take then pushes `develop` to `main`, and
   `main` performs), and `UV_REFRESH=1` in that one command's
   environment, so its install asks the index afresh whatever recipe
   the tree's own release carries; nothing else the release runs gets
   it. The take's own order is the one
   [DAILY_DRIVER.md](DAILY_DRIVER.md), section 1.9, gives: the
   before-tag, the install, the sessions, the refresh of what is safe,
   the pin, init, validate, the commit, the record and one push. A take
   across a release that renamed a package may leave the old package
   beside the new one in an environment upgraded in place; [Installing
   a release](#installing-a-release) says how to tell and what to do
   (reinstall it, or uninstall the old names).

A release that refuses or fails runs no take, and says what the release
says. When the step that failed came after the release's own commit and
tag (the commit that puts the families' ranges back, or a push), the
release's line names the commands that are left, and a second line,
`release-take: the take did not run either: ...`, names the take to run
in the configuration once they are done and the release installs from
TestPyPI. A release TestPyPI cannot install within the hour runs no
take either: the release is done and pushed (it never runs again), and
the line gives the installer's last reason (or, when TestPyPI never
answered, says so), says to see how the publish run went (`just
release-watch <version>`) and, once the release installs, names the
take to run there. A take that
stops (a file the release changed and you edited, a lapsed session) leaves the release done -- it is never run again -- and
the closing line names the command that finishes the take there (`cd
<config_root> && UV_REFRESH=1 just take <version> [main]`, with
`patched` after a refresh by hand, as the take's own lines say); the
exit code is the take's. `yes` is the dry form: the release's dry form,
every line of it, then the wait and `release-take: dry -- would run: cd
<config_root> && UV_REFRESH=1 just take <version> [main]`; nothing is
changed in either repository.

`just release-watch <version>` (`scripts/release-watch`) waits on the
runs the walk started, found by commit and never by time, and prints
one verdict line each, so the walk ends on a recipe's closing line and
not on a person polling GitHub. Here there are two commits: the tag's,
on which the tag's runs of CI and of Publish (the publish workflow) are
found, and the next, which puts the released families back on their
ranges and is what the release pushed as `main` and `develop`, on
which `main`'s and `develop`'s runs of CI and `develop`'s run of "CI
from scratch" are found. In the live configuration it is
the commit the take pushed (the `Take <version>` commit on `develop`,
or the record committed right after it): its run of CI on `develop`
and, when `origin/main` holds that commit, on `main`. Each run is asked
every thirty seconds (`gh run list --commit <sha>`, with
`GH_PAGER=cat`; `gh` from `PATH`, else `/usr/local/opt/gh/bin/gh`)
until it completes, sixty minutes at most (`--timeout`), and the
verdict is `passed`, `FAILED -- <conclusion>`, `NEVER STARTED` (no run
of that workflow on that branch for the commit) or `STILL RUNNING`.
The run judged is the newest of its workflow on its branch or tag for
the commit, whether a push or a manual dispatch started it, so a run
started by hand after a failure is the one read. A run that is not
there is settled as `NEVER STARTED` five minutes after another of the
release's runs in the same repository started (that run's start time,
as `gh` reports it), not at the timeout; the line is said once, at that
moment, and ends with the command that starts the missing run,
`gh workflow run <file> --ref <ref>`, to be run with `GH_PAGER=cat`
before it (with `-f mode=record` for the configuration's `main`,
whose dispatch is otherwise dry; for the tag's Publish run, `publish.yml --ref
v<version>`). It is still looked for while the others run. Only in a
repository where nothing of the release started does the watch wait
for its timeout before saying so.
`gh` is asked first, without the network: when it cannot be started,
or `gh auth token --no-refresh` (which reads the token `gh` stored at
its login and asks no server) exits non-zero, the watch refuses at
once with the reason (exit 2) -- `gh auth login` is the remedy for the
second. The token that command prints is discarded, never shown. A
`gh` too old for `--no-refresh` is not asked for its token (without
the flag it may refresh over the network); its first look decides. A
look `gh` refuses for want of a login (its exit 4, or its `gh auth
login` advice) refuses the watch at once in the same way, since
waiting never answers it. Any other look `gh` does not answer while
waiting (a network timeout, say) is no news: one line says so and the next interval looks again; only when no
look is answered by the timeout does the watch end on the reason (exit
2). So a network that is down when the watch starts is ridden out like
one that fails halfway.
A green job is not proof that its steps ran, so two runs are read
further:

- **the tag's Publish run**: TestPyPI, where every release goes until
  1.0, must be able to install the whole release,
  `cs-image-system[all]==<version>` (`scripts/index-knows
  --installable`, the release-take's own question, step 4 above), and,
  for a final version, every template repository
  (`scripts/starter-tree --list`) must hold the tag `v<version>` (`git
  ls-remote --tags`, as `just publish-starters` asks); a development
  release (`.dev`) pushes none, so they are not read for one. A green
  run whose release does not install is not good: when the installer
  says no, the watch asks too whether TestPyPI lists `cs-image-system
  <version>` at all, and a release that is listed but not yet
  installable is a verdict of its own (`BUT testpypi lists ... and
  cannot install ... yet: <reason>`), the installer's reason in it;
  watched again a few minutes later it is usually good, since TestPyPI
  catches up within minutes of the upload;
- **the configuration's `main` run**: the `perform` job's log
  (`gh run view <run> --job <job> --log`) must carry the guard's
  verdict -- its `runtime-unchanged:` lines, none `CHANGED`, or the line
  that no runtime is guarded; none at all means its steps did not run
  -- and the bake plan of the performing step (`bake plan: <key>: bake:
  ...`) is said as what was baked, or `baked nothing`.

Exit 0 only when every verdict is good; a configuration with no `Take
<version>` commit on `develop` is a verdict too, not good. When the
configuration's `main` run passed, the closing line names the last
step, which only follows the run: `develop` fast-forwarded to the
records CI committed on `main` (`git fetch origin`, then `git checkout
develop && git merge --ff-only origin/main && git push origin develop`
there).

**When the walk goes wrong.** Three steps of a walk can fail in a way
that says little about the cause. A tree or a checkout that does not
carry the fixes yet meets them as described here; the fixed versions
are said after each. Each has a row in
[DAILY_DRIVER.md](DAILY_DRIVER.md), section 6, too, and an entry in
[INCIDENTS.md](INCIDENTS.md) telling what 0.1.10's walk met:
[the take](INCIDENTS.md#the-take-could-not-install-a-version-the-index-listed),
[the tag's run](INCIDENTS.md#the-tags-ci-run-never-started) and
[the watch](INCIDENTS.md#the-release-watch-ended-on-one-look-gh-did-not-answer);
the take met the index again on 0.1.15.dev1's walk, with CI on the
release's pushes
([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)).

- **The take cannot install the version it was just given.** Minutes
  after the release, `just take <version>` stops on `take:
  cs-image-system[<extras>]==<version> could not be installed from the
  index (a development release is on TestPyPI, a final one on PyPI) --
  nothing was changed`, though the index lists the version (the line
  is an older recipe's, from before every release went to TestPyPI;
  only a tree that has not taken 0.1.11 prints it). uv
  answered from the index page it cached before the upload, which does
  not list the new version yet. In the live configuration, run the take
  again with uv told to ask the index afresh: `UV_REFRESH=1 just take
  <version>` (with `main` or `patched` when the first take had them).
  The take is the tree's own `Justfile` recipe, and the take of 0.1.11
  is the one that brings the fixed recipe in, so that take still runs
  the old one. `just release-take` run from a checkout of this
  repository from stage 139 on (released in 0.1.11) sets
  `UV_REFRESH=1` for the take itself, whatever the tree's recipe; a
  `just take` run by hand in a tree that has not taken 0.1.11 still
  needs it written out, as above. A tree that has taken
  0.1.11 installs with `--refresh` itself, and its line then says
  `asked afresh (no cached page)`: the cache is not the cause, and the
  version is not on the index asked, a package it pins could not be
  fetched yet, or the index did not answer. Its output is thrown away,
  so ask the installer yourself, from this repository's root, and read
  its reason: `uv run --no-sync python scripts/index-knows --installable
  'cs-image-system[all]==<version>'` (exit 0: it installs now, so take
  again; 1: its line names the package not served yet, so wait a few
  minutes and ask again; 2: TestPyPI did not answer). `just
  release-take` from a checkout of this repository from specification
  015 on runs the take only once that question answers yes twice in a
  row (step 4 above), so this is met only by a take run by hand in the
  first minutes after a release. A tree that has taken the first
  release after specification 015 tries its install again itself,
  every thirty seconds for up to ten minutes (`TAKE_INSTALL_INTERVAL`
  and `TAKE_INSTALL_MINUTES`, in seconds and minutes, change both),
  saying the installer's last line each time, and when it gives up its
  refusal ends with the installer's last lines, `take: uv: ...`, the
  reason; nothing was changed, and the same command can be run again
  ([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)).
- **The tag's CI run never starts.** `just release-watch <version>`
  waits on `system tag v<version> (CI)` and says `NEVER STARTED -- no
  run of CI on v<version> for <sha> within 5 minutes; start it: ...`
  five minutes after another of the release's runs here started (a
  watch from before specification 003 said it only at its sixty-minute
  timeout, with no command); `GH_PAGER=cat gh run list --commit <sha>`
  shows the runs of `main` and `develop` and none for the tag. The
  release pushed more than three tags at once (its own and other local
  annotated tags origin lacked, which `--follow-tags` carried), and for
  such a push GitHub creates no tag event, so neither CI's tag run nor
  the publish workflow (TestPyPI, and for a final version the template
  repositories) ran, and nothing of the version is published. Start
  each from your local machine with the command its line names: CI's
  tag run with `GH_PAGER=cat gh workflow run ci.yml --ref v<version>`,
  and Publish with `GH_PAGER=cat gh workflow run publish.yml --ref
  v<version>` (Publish takes a dispatch on a `v*` tag; a tree from
  before specification 003 takes none, and there the tag is pushed
  again on its own instead: `git push origin :refs/tags/v<version>`,
  then `git push origin v<version>`, nothing having been published
  under it yet). Then run the watch again; it finds the new runs by
  the tag's commit and judges the newest.
  A checkout of this repository from stage 139 on (released in 0.1.11)
  pushes the release's branch and its own tag by name, so no other tag
  travels with it, and its probes name the local tags that stay behind.
- **The watch ends halfway with `gh could not be asked`.** A line from
  `gh` (`TLS handshake timeout`, say), then ``release-watch: gh could
  not be asked (above) -- `gh auth status` says why``, exit 2: one look
  `gh` could not make, a network blip, and nothing wrong with the runs.
  Run `just release-watch <version>` again; it finds the runs by commit,
  so it takes up where it stopped. A checkout from stage 139 on treats
  a look `gh` does not answer as no news, says so in one line and looks
  again at its next interval; only when no look is answered until the
  timeout does it end on the reason, and it says to run it again.

**The index is asked first.** `scripts/publish-target-ready
<test|pypi>` (and `just index-ready [test|pypi]`, the probe alone, one
line per endpoint) reads the target's `[[tool.uv.index]]` entry and
asks two things of it: the upload endpoint (`publish-url`) answers
below 500 to a request that uploads nothing, and the simple index
answers for EVERY project a release uploads -- the root project and each
published `packages/*` member -- with 200, or 404 for a project
it has never seen. It still takes `pypi` as a target, for a look at
PyPI; nothing uploads there until 1.0. With `--version` it also says
which projects already hold that version: none (a fresh release), all,
or some (a partial upload, which a rerun of the publish run completes).
Exit 0 is ready; **75 is "not
now"**, the code `--locked` uses for "try again later": the index's
condition, not the release's, with nothing changed; 2 is a target it
has no checker for, which is refused by name, never passed (a new
publish target owes its checker in the change that adds it). The pages it
reads are cached, so a count taken minutes after an upload can lag it,
and it says so. What it cannot check is that TestPyPI will accept the publish
workflow's trusted publisher: only an upload says that, and a publisher
TestPyPI does not recognise fails the publish run with
`invalid-publisher`, and a project new to the index is refused there
with `Non-user identities cannot create new projects`
([Releasing until 1.0](#releasing-until-10)). `just
index-ready test wait` probes every minute until the index is ready,
two hours at most, one line per attempt, for the night the index's
upload endpoint and most project pages answer 503 for hours while one
page still answers 200; asking one page alone would let a release run
its whole gate before the upload failed
([INCIDENTS.md](INCIDENTS.md#testpypi-was-down-and-a-release-found-it-only-at-the-upload)).
`release` asks before its other probes and again after the gate.

**The upload is the publish workflow's.** The publish workflow
([This repository: the Publish workflow](#this-repository-the-publish-workflow))
uploads in the order `scripts/publish-dist` keeps -- one project at a
time, its sdist and wheel together, in dependency order: the contract
first, then the kit, then each project after the ones it depends on
(ties by name), and `cs-image-system` last -- so an upload that is cut
off leaves only complete projects, and
the top-level package appears only when everything it needs is there
(an upload that sends the top-level package before its dependencies
leaves `pip install cs-image-system==<version>` unable to resolve until
the rest arrive). The endpoints are the `[[tool.uv.index]]` entries in
the root `pyproject.toml` -- `testpypi` uploads to
`https://test.pypi.org/legacy/` and is checked against
`https://test.pypi.org/simple/`; `pypi` names
`https://upload.pypi.org/legacy/`, which nothing uploads to until 1.0
-- both `explicit`, so neither takes part in resolving the workspace
except for the names `[tool.uv.sources]` sends to `testpypi` (the
families released elsewhere and the Packer image builder). A file
TestPyPI already holds is skipped
(`uv publish --index` checks the index it publishes to), so a rerun
after a partial failure uploads what is missing and nothing twice. No
token is involved anywhere: the upload is by trusted publishing.

The workspace's version lives in the `version =` line of the root and of
every package that releases with it (the two private ones included), and
in every `== <version>` pin between them (the root's dependencies, its
extras and its dev group alike), and `bump-my-version` is the one thing
that changes them (`uv version` bumps the lines but never a pin, so it
is not used). Three things keep versions of their own, which the
workspace's bump leaves alone: the contract, which every package names
by the range of its series and the umbrella alone pins exactly
(`cs-image-system-contract==<its version>`, moved with the contract's
own version and held by `tests/test_contract_version.py`, so a release
names every one of the system's names exactly); the kit; and the two
terraform libraries, which move together. The kit's line and the terraform libraries' line are
moved with `just sdk-bump <kit|terraform> <last|middle>`, which also
moves every exact pin on that line. Removing or altering anything on a
library's declared surface takes `middle`; anything else takes `last`
([WRITING_A_PROVIDER.md](WRITING_A_PROVIDER.md#how-it-depends-on-the-sdk)).
A release is refused while `just surface-check` fails. The scheme is
`MAJOR.MINOR.PATCH[.devN]`; every version goes to TestPyPI, and only
there, until 1.0, and only its third number moves meanwhile
([Releasing until 1.0](#releasing-until-10)), so an increment must be
cheap: `just release dev` is one. `tests/test_package_metadata.py` bumps a copy of the tree and
asserts nothing of the old version is left.

### Releasing until 1.0

This section is the one place the documents say where a release goes
until 1.0, how it is proven, how it is published and how it is
installed; the others link here.

**TestPyPI only; PyPI is refused.** Until the operator declares 1.0,
every release of this repository (the system, the contract, the kit
and the terraform libraries, and every plugin it publishes), of the Okta
identity plugin
([cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta)),
of the Google Cloud family
([cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud))
and of the AWS family
([cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws))
goes to TestPyPI, PyPI's practice twin, and only there. That is the
operator's standing decision (specification 013): there will be many
interim releases, and they are not to flood PyPI. PyPI keeps the
versions it had: the system and its plugins 0.1.12, the kit and the
terraform libraries 0.2.1, the contract 0.5.0, the Okta plugin and the
Google Cloud family 0.2.1 (the AWS family's runtime plugin, released
from here then, 0.1.12, and its two renamed packages nothing). Each repository's release refuses `pypi`,
naming the decision: this repository's before it asks or changes
anything, a family's right after its recipe's `init` (the venv synced
to the lock) and before it asks an index or changes a file:

```text
release: PyPI is refused by the standing decision, TestPyPI until 1.0 (the operator's to lift): a release goes to TestPyPI alone, published by its tag's push -- nothing was changed
```

Meanwhile versions move only their third number (0.1.13, 0.1.14, and
their `.devN` releases between): a release asks for `patch`, `dev`,
`stage` or an explicit version of that shape, never `minor` or `major`,
until the operator says otherwise. Semantic versioning's promise about
the middle number waits for 1.0 too.

**The commands.**

| Command | What it does |
| --- | --- |
| `just release <part\|version>` | the advisory, said first; then the lighter check, the bump, the families pinned, the commit and the tag, the families' ranges back in a commit of their own, then the pushes; uploads nothing |
| `just release <part\|version> --full` | the same without the advisory, and with the full proof in place of the lighter check (no exclusion possible); the tag's message carries its `gate:` line and `fully proven: full-test` |
| `just release <part\|version> [--full] yes` | the dry form: the advisory (without `--full`), the probes, the version and every move and push it would make; nothing changes |
| `just release <...> pypi` | refused (above); nothing changes |
| `just release-take <part\|version> [--full] [main] [yes]` | the release, a wait until the whole release installs from TestPyPI, then `just take <version>` in the reference configuration |
| `just release-finish <version>` | finishes a release whose ending failed after its tag: the pushes, `develop`'s move and the sync that are left, each skipped when done |
| `just release-watch <version>` | waits on the tag's CI and Publish runs, TestPyPI, the template repositories (for a final version) and the reference configuration's runs; one verdict each; a missing run said five minutes after another of the release's runs started, with the command that starts it |

The steps in order are under
["`just build`, `just release`, `just publish-tree`"](#just-build-just-release-just-publish-tree).

**The lighter check, and `--full`.** Interim releases have to stay
cheap, so a release is gated by default on the lighter check: the
acceptance tests (`just test`), the [quickstart page](QUICKSTART.md)'s
own commands against this tree's wheels (`just test-quickstart`: what a
newcomer runs must reach a dry run) and the probes (the venv in step with the lock,
the packages the release does not bump fresh on TestPyPI or held there
as this tree's build, the families released elsewhere and the Packer
image builder on TestPyPI inside their extras' ranges, the SDK's
surfaces, docker). `--full`, on
any release, gates on the full proof a PyPI release used to run
instead: `full-test` with no exclusion possible (a leg whose
prerequisite is missing fails the gate), the reference configuration's
session probes (`just preflight`, and the minutes the soonest-expiring
session has left, refused when they cannot be read), the
modification-test evidence written by this gate's own `test-mods` run
and committed in the reference configuration, and a reference checkout
clean apart from it. Every release records its gate in its annotated
tag's message, a `gate:` line naming what ran (for `--full`, the count
and names of the legs that ran, none excluded); a `--full` release adds
the line `fully proven: full-test`.

**The advisory.** Before anything changes, a release without `--full`
says when it probably needs the full proof, and why. It reads the paths
changed since the newest release tag whose message carries `fully
proven: full-test` (with none, since the first release tag, and it says
so) and names those only the full proof exercises: the runtime plugins
(`packages/*-runtime-plugin/`, `packages/docker-plugin/`), the POSIX
identity plugin, the release and take tooling (`scripts/release.py`,
`scripts/publish-dist`, `scripts/release-watch`, the skeleton's
`Justfile`, and the three scripts the full proof alone runs to their
end: `scripts/with-released-families`, which layers the families
released elsewhere under every live command, with the index options it
runs with, kept in `src/cs_image_system/extras.py`,
`scripts/dev-pin-resolves` and `scripts/session-minutes-left`), the
starters' workflows
(`docs/examples/*/.github/`), the
contract and the SDK (`packages/contract/`, `packages/base/`,
`packages/hashicorp-utils/`, `packages/tofu-roots/`); the list is
`FULL_PROOF_PATHS` in [scripts/release.py](../scripts/release.py). A
`release-take ... main`, which starts an applying cycle in the
reference, is named too. One line says it:

```text
release: a full proof is probably needed: <reasons>; run with --full
```

It never refuses: the release goes on with the lighter check, and the
choice stays yours. Because it measures from the newest FULLY proven
release, it keeps saying so on every release until one runs `--full`.

**The released families and the Packer image builder are pinned
exactly.** In its `release <v>` commit and its tag, a release pins each
family released elsewhere, and the Packer image builder, in the root's
extras (`aws`, `gcloud`, `okta`, `packer`, `all`) at its newest TestPyPI
release inside the extra's range (`scripts/with-released-families
--newest test`); right after the tag the ranges come back in a commit
of their own (`after release <v>: the released families back on their
ranges`), the tree's own between releases. With the core and the
contract pinned with `==` as well, the released umbrella names every
one of the system's names exactly, which is what makes the install form
below safe.

**The tag's push publishes, by trusted publishing.** The release
uploads nothing and needs no token: it commits, tags and pushes, and
the push of the tag `v<version>` runs
[.github/workflows/publish.yml](../.github/workflows/publish.yml) (the
workflow named "Publish"). It builds the tree at the tag, checks that
the tag names the version in it, runs the
[quickstart page](QUICKSTART.md)'s own commands against the files it
built, on a clean machine, and only once they reach a dry run uploads
every public project to TestPyPI by **trusted publishing**. A page
that fails there leaves the tag pushed and nothing on the index: a
failure of the machine or the network is run again (`GH_PAGER=cat gh
run rerun <run> --failed`), and a failure of the page or the packages
is cured by the next patch release, since the release refuses a
version already tagged. The trust works so: TestPyPI has been told to
accept
uploads for each project from one GitHub repository, one workflow file
and one GitHub environment, and the job proves it is them with a
short-lived token GitHub issues to it, so no upload token is stored
anywhere to leak, expire or rotate. Then, for a final version, it
pushes the template repositories
([This repository: the Publish workflow](#this-repository-the-publish-workflow)).
The trust, set up 2026-11-24:

| Where | What is set up |
| --- | --- |
| TestPyPI, on each of the public projects | a GitHub trusted publisher: owner `infrastructurebuilder`, repository `cs-image-system-3`, workflow `publish.yml`, environment `testpypi` |
| GitHub, this repository | the environment `testpypi`, its deployment rule restricted to tags matching `v*`, so only a release tag can use it; it holds no secret |

The public projects are `cs-image-system`, the umbrella,
and the `packages/*` members whose `pyproject.toml` does not
carry the classifier `Private :: Do Not Upload` --
`cs-image-system-ansible-plugin`, `-base`,
`-bash-mod-plugin`, `-contract`, `-default-os-plugin`,
`-docker-plugin`, `-engine`, `-hashicorp-utils`,
`-local-state-plugin`, `-posix-identity-plugin`,
`-system` and `-tofu-roots`. The AWS family's three projects
(`-aws-runtime-plugin`, `-aws-state-plugin`,
`-aws-tofu-ebs-instance-plugin`) were published from here until the
family moved to its own repository (spec 007); they keep this
repository's publisher beside the AWS family's own unless an Owner
removes it, and are published from
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws)
alone now. The Packer image builder's project (`-packer-plugin`) was
published from here too until specification 023 removed its package;
it is published from
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin)
now, and the project trusts that repository's publisher beside this
one's. This repository's publisher stays on it until an Owner removes
it (owed: a setting made in TestPyPI's own pages), and nothing here
uploads to the project any more, since this repository no longer
builds the package. A publisher is added by an Owner of the project on
TestPyPI: the project's **Manage**, **Publishing**, **Add a new
publisher**, the **GitHub** tab, the four values above. A publish run
that fails with `invalid-publisher` names the claim TestPyPI did not
recognise; compare it with the four values.

**A project new to the index is created with a token, not by the
publish run.** A pending publisher does not create it here. The
publish job makes one trusted-publishing exchange for all its uploads;
TestPyPI matches that exchange to the existing projects' publisher
(the same repository, workflow and environment), and only a pending
publisher may create a project, so the new project's upload is refused
with `400 Non-user identities cannot create new projects`. TestPyPI
also holds only one pending publisher per configuration until its
project exists. (The Google Cloud family's 0.2.3 found this on
2026-12-04, when its two renamed packages were first released.) So a
new project's first files, from the release's own build, are uploaded
with an Owner's TestPyPI token, typed for that one upload and stored
nowhere (`uv publish --index testpypi --token <token> <its files>`);
that upload creates the project. The Owner then adds its publisher
(**Add a new publisher**, the four values above), and if the tag's
publish run stopped on the project, its failed job is rerun (`GH_PAGER=cat
gh run rerun <run> --failed`), which skips every file the index
already holds. `cs-image-system-aws-tofu-ebs-instance-plugin` and
`cs-image-system-aws-state-plugin` were created this way at their first
release ([specification 016](../specs/016-rename-package-consistently/tasks.md),
T035), and got their publisher then. The repository secrets `TEST_PYPI_TOKEN` and
`PYPI_TOKEN` are read by no workflow any longer; they may be deleted
once the first release has published through `publish.yml`. The Okta
identity plugin, the Google Cloud family, the AWS family and the Packer image
builder publish their own projects
the same way, each from its own repository, and each documents its
setup in its own `docs/RELEASING.md`
([the Okta plugin's](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/RELEASING.md),
[the AWS family's](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/RELEASING.md),
[the Packer image builder's](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/docs/RELEASING.md)).

**A fork publishes under names of its own.** A fork builds and tests
everything as it is; CI needs no index secret. It cannot publish under
these projects' names, which belong to this project's owners on
TestPyPI, so every job of `publish.yml` runs only in this repository
(the `if: github.repository == 'infrastructurebuilder/cs-image-system-3'`
line of each job), and a fork's tag push publishes nothing. To publish
from a fork:

1. choose new distribution names for the projects it publishes (each
   `[project] name`, and the `==` pins and extras that name them); a
   plugin's distribution name decides its namespace, so the qualified
   form of its words changes with it;
2. change the repository in each `if:` line of `publish.yml` to the
   fork's `<owner>/<repository>`;
3. on TestPyPI, from the fork's own account: every name is new to the
   index, and TestPyPI holds one pending publisher per configuration,
   so the publish run cannot create them all. At the first release
   (step 5), upload each project's first files with that account's
   token, as above for a project new to the index; that creates each
   project, with that account as its owner. Then give each project its
   trusted publisher (the fork's owner and repository, `publish.yml`,
   `testpypi`) and rerun the publish run's failed job;
4. in the fork on GitHub, create the environment `testpypi`
   (**Settings**, **Environments**, **New environment**), restricted to
   tags matching `v*`;
5. release as above, `just release <part|version>`, which pushes the
   tag that publishes.

**The one install form, for every version.** A release is installed
with TestPyPI named, PyPI as the extra index, uv's first-match strategy
and the version pinned, development or final alike:

```sh
uv tool install --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match \
  'cs-image-system[<extras>]==<version>'
```

`uv pip install` takes the same three options. Why each is there, and
why the form is safe:

- **PyPI is asked first, name by name.** In uv `--extra-index-url`
  takes priority over `--index-url`, so every name is looked up on
  PyPI before TestPyPI.
- **A name falls through to TestPyPI only when PyPI cannot satisfy
  it.** uv's default strategy stops at the first index that carries a
  name at all, and PyPI carries `cs-image-system` (since 0.1.1) and the
  system's other names, so without `--index-strategy
  unsafe-first-match` a version only TestPyPI holds would never be
  looked for there.
- **Every one of the system's names is pinned exactly.** A released
  umbrella pins the core and the contract with `==`, and the families
  released elsewhere and the Packer image builder with `==` too (above),
  so each resolves to the
  one version the umbrella names: from TestPyPI, since PyPI does not
  hold it (every release after 0.1.12), or, for a version both indexes
  hold from before the decision (the families' 0.2.1), that same
  version from either. Every third-party dependency is satisfied by
  PyPI and comes from there.
- **The other order would not be safe.** TestPyPI is a test service:
  anyone may upload under any free name there, so common names on it
  are squatted or stale copies. Asked first, it would hand those out in
  place of the real packages; asked last, it is reached only for the
  system's own pinned names.

**TestPyPI's limits are accepted risks.** It is a test service and is
run as one:

- **it has been wiped before**, every project and file deleted, and
  may be again; a wipe would take every release since 0.1.12 with it.
  The tags and the tree still hold the sources; what replaces a lost
  release is the next one (below);
- **its rate limits**: an account may create only a few new projects
  a day, about four, and the next is refused with `429 Too many new
  projects created`. A release creates no new project unless it
  carries a new package (or follows a wipe); when it does, the publish
  run fails at the limit, and a rerun a day later (`GH_PAGER=cat gh
  run rerun <run> --failed`) uploads what is missing, since a file
  TestPyPI already holds is skipped;
- **its outages**: its upload endpoint and most project pages have
  answered 503 for hours
  ([INCIDENTS.md](INCIDENTS.md#testpypi-was-down-and-a-release-found-it-only-at-the-upload)).
  The release asks first and again after its gate, and stops with exit
  75 and nothing changed; `just index-ready test wait` waits for it,
  two hours at most. An outage after the tag fails the publish run,
  which is rerun once TestPyPI answers;
- **a lost version is never re-cut.** An index never takes a second
  build under a version it has held, even a deleted one, and the
  release refuses a version already tagged here. A version lost to a
  wipe, a deletion or a broken upload is replaced by the next patch
  release, never cut again.

**Lifting the decision at 1.0.** When the operator declares 1.0, the
decision is lifted by one named change in each of the three
repositories, reviewed as one change each, never piecemeal. In this
repository it changes three things: the release's refusal of `pypi`
(`STANDING` in [scripts/release.py](../scripts/release.py)) gives way
to a PyPI release; `publish.yml` gains a PyPI job after its `testpypi`
job, with a `pypi` environment and a trusted publisher on each PyPI
project; and the install form goes back to the plain one, `uv tool
install 'cs-image-system[<extras>]==<version>'`, here and wherever a
document, the take recipe or a starter's workflow installs a release.
In the Okta identity plugin's, the Google Cloud family's and the AWS
family's repositories the change is three things too, each named in its own
`docs/RELEASING.md`: the release script's refusal, the publish
workflow's PyPI job, and the system's names taken from PyPI again in
its lock (the `testpypi` sources and the `index-pins` group removed
from its `pyproject.toml`, `uv lock`, and
`tests/tooling/test_index_pins.py` with them).

Those three things are carried in more places here than their names
suggest, and the one change takes every one of them; a place left
behind keeps installing from, or asking, an index the releases no
longer go to. One search, run at this repository's root, lists every
tracked file that names TestPyPI:

```sh
GIT_PAGER=cat git grep -il testpypi -- . ':!specs' ':!ATTIC'
```

What it finds, by what each carries until 1.0:

| Where | What it carries |
| --- | --- |
| `STANDING`, `INDEX` and `NAME` in [scripts/release.py](../scripts/release.py) | the refusal of `pypi`, and the one index the release's probes ask and its lines name; `INDEX` is the word it calls `scripts/with-released-families --check` and `--newest` with, so the pins of the families and the Packer image builder follow it. `release-take`'s wait asks `scripts/index-knows --installable`, whose index form is `INDEX_OPTIONS` (the extras.py row below) |
| `INDEX` and `INDEX_URL` in [scripts/release-watch](../scripts/release-watch) | the index the verdict on the tag's Publish run is read against: whether it lists the umbrella, asked when the release does not install (`scripts/index-knows --installable`, with the form of the extras.py row below) |
| [.github/workflows/publish.yml](../.github/workflows/publish.yml) | the `testpypi` job, its environment and `uv publish --index testpypi`; no PyPI job |
| the `[[tool.uv.index]]` named `testpypi` and the eight `index = "testpypi"` sources in the root [pyproject.toml](../pyproject.toml), with `uv.lock`, which follows them at the next `uv lock` | where the upload goes, and where this tree's lock takes the families released elsewhere and the Packer image builder from; [tests/test_index_pins.py](../tests/test_index_pins.py) holds the lock to it |
| `INDEX_OPTIONS` and `INSTALL_OPTIONS` in [src/cs_image_system/extras.py](../src/cs_image_system/extras.py) | the one owner of the index form every install of a release uses: the install line the system itself prints when a configuration names a type whose extra is not installed; the index options the families' overlay runs with (`scripts/with-released-families` reads them from here); the form `scripts/index-knows --installable` asks the installer with (what `release-take` and `wait-installable` wait on, what `release-watch` reads, and what the isolated runs ask before they count a listed version as published, specification 015); and the form [scripts/isolated-run](../scripts/isolated-run) installs a published version with |
| `INDEX_SIMPLE` in [scripts/isolated-run](../scripts/isolated-run) | the index the isolated runs read the SDK's published versions and files from (they install a published version with `INDEX_OPTIONS`, the extras.py row) |
| [scripts/dev-pin-resolves](../scripts/dev-pin-resolves) | the check that every one of the system's packages resolves from TestPyPI (or from PyPI as the same files) and nothing else does; it reads the install line from a starter's workflow |
| the probes that take the index as a word: [scripts/own-versions-current](../scripts/own-versions-current), [scripts/publish-target-ready](../scripts/publish-target-ready) (and `just index-ready`, whose default is `test`) and [scripts/with-released-families](../scripts/with-released-families) (`--check`, `--newest`) | nothing of their own: `test` is the word the release passes each (its `INDEX`, the first row), and each still takes `pypi`, for a look at PyPI; the overlay's index options are `INDEX_OPTIONS`, the extras.py row |
| every other file the search lists: documents, comments and recipe descriptions (today [README.md](../README.md), [DESCRIPTION.md](DESCRIPTION.md), [GLOSSARY.md](GLOSSARY.md), [PLUGINS.md](PLUGINS.md), [CI_RUNNER.md](CI_RUNNER.md), [REMINDERS.md](../REMINDERS.md), the `Justfile`'s comments, the comments of [ci.yml](../.github/workflows/ci.yml) and the docstring of [scripts/publish-dist](../scripts/publish-dist); the search, not this list, says which) | a sentence each on where a release goes, where one is installed from, or which release TestPyPI holds; each is read and reworded in the same change |
| the install lines: [QUICKSTART.md](QUICKSTART.md)'s first box, the starters' READMEs (`docs/examples/*/README.md`), [DAILY_DRIVER.md](DAILY_DRIVER.md), this guide, the skeleton's `Justfile` (the `take` recipe) and `CI_SETUP.md`, and every starter's workflows (`docs/examples/*/.github/workflows/`) | the one install form; a configuration repository receives the skeleton's `Justfile`, `CI_SETUP.md` and workflows at its next take, and its own README is its own to change |
| the tests the search lists under `tests/` | the rows above as they stand (the lock's sources, the starters' install line, the release's refusal and index, the isolated runs' index, the install hint), so they change with their rows, in the same change |

The search lists the history too ([CHANGES.md](CHANGES.md) and
[INCIDENTS.md](INCIDENTS.md)), which stays as written: it says where
the releases went, and when. The specifications
(`specs/`, left out of the search) record the decision and are not
changed by its lifting; the change is a specification of its own.

### Installing a release

A first install, to try the system before anything else, is
[the quickstart](QUICKSTART.md)'s first box. The published packages are on the index: `cs-image-system`, the umbrella
(no sources of its own; its dependencies are the core at a `==` pin,
and each provider is an extra), and `cs-image-system-<package>` for each
of the others. Every release after 0.1.12 is on TestPyPI alone, so
the lines below show only what each extra adds, and are not to be run
as they stand: run as written, uv reads PyPI alone and installs 0.1.12.
To install a release, put the one install form's index options before
the name and pin the version after it (`uv tool install --index-url ...
'cs-image-system[aws]==<version>'`);
[Releasing until 1.0](#releasing-until-10) gives the form in full and
says why it is safe. The bare install carries no runtime and no image
builder:

```sh
uv tool install cs-image-system                     # the CLI, the engine, the OS families, ansible, bash,
                                                    # posix identity, the local state: no runtime, no image builder
uv tool install 'cs-image-system[aws]'              # + the AWS family: the aws runtime, its roots (tofu, tf-aws-*), s3 state
uv tool install 'cs-image-system[gcloud]'           # + the Google Cloud family: the gcloud runtime, its roots (tofu-gce, tf-gcp-*), gcs
uv tool install 'cs-image-system[docker]'           # + the docker runtime, its image provider, its roots (tofu-docker, tf-docker-volume)
uv tool install 'cs-image-system[okta]'             # + Okta users and OPA groups (okta-tf, okta-tf-ro)
uv tool install 'cs-image-system[packer]'           # + the Packer image builder: packer, packer-docker, packer-ebs, packer-gce
uv tool install 'cs-image-system[docker,packer]'    # any combination, in one line: a docker tree that bakes images
uv tool install 'cs-image-system[aws,okta,packer]'  # an AWS tree that bakes images and declares Okta groups
uv tool install 'cs-image-system[all]'              # every provider and the Packer image builder: what the reference configuration installs
```

A tree that bakes images adds `packer` to its extras, whatever runtime
it bakes on: `[docker,packer]` for the quickstart's docker tree,
`[aws,okta,packer]` for an AWS tree that also declares Okta groups. No
other extra brings the Packer image builder, not even `docker`, whose
runtime bakes its images through it: each extra stays one concern.
Without it, `validate` of a tree whose `type:` words include a Packer
word refuses in one line naming `cs-image-system[packer]`. A
configuration repository whose `Justfile` copied the skeleton's
`extras` recipe from a release before specification 023 keeps a recipe
that never prints `packer`, and `just take` installs with that recipe's
answer before it refreshes anything. Such a tree copies the skeleton's
new `extras` recipe (or adds `packer` to its install) before it takes a
release that carries specification 023; otherwise the install carries
no image builder and `validate` refuses that way. Where the image
builder comes from is said below, beside the families and the Okta
plugin.

The kit's encryption library is a compiled package; what an install
needs where no prebuilt package of it is published is in
[the kit's README](../packages/base/README.md), beside its declared
dependencies.

**A release that renames a package.** A package a release renamed
(specification 016 renamed some of the providers' packages;
[PLUGINS.md](PLUGINS.md#the-plugins) lists them under its table of
plugins, from what to what, with the date) is a new distribution to the
installer, and nothing the release installs depends on the old name any
more. An environment the new release was installed over in place,
rather than made afresh, may therefore keep the old package beside the
new one. Both then register the same bare words: a tree that writes one
of them bare is refused as ambiguous, naming both qualified forms, and
`just preflight` warns of the pair before any run, naming both
distributions ([plugins that share bare words](#the-state-query)).
Reinstall that environment -- for a tool, `uv tool install --reinstall`
in the one install form ([Releasing until 1.0](#releasing-until-10));
for a virtual environment, make it afresh -- or uninstall the old names
from it (`uv pip uninstall --python <the environment's python> <old
name>`). Nothing removes a package by itself. A tree's own
`just take <version>` and its CI install the release the same way; when
`just preflight` warns after a take, reinstall the tool as above.

**The Google Cloud family and the AWS family come from their own
repositories.** The Google Cloud family's three
packages, `cs-image-system-gcloud-runtime-plugin`,
`cs-image-system-gcloud-tofu-plugin` and `cs-image-system-gcloud-state-plugin`,
are built, tested and released from
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud)
(spec 005), and the AWS family's three, `cs-image-system-aws-runtime-plugin`,
`cs-image-system-aws-tofu-ebs-instance-plugin` and
`cs-image-system-aws-state-plugin`, from
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws)
(spec 007). Each family has a version line of its own (0.2.0 was the
first of each) that is not this repository's. An operator installs a
family exactly as any other provider, with its extra, `[gcloud]` or
`[aws]` (or `[all]`), above. In this repository's tree the umbrella's
extras name each family's three packages by the range of that family's
line (`>=0.2,<0.3`); a release pins them, in its commit and its tag, at
the family's newest TestPyPI release inside the range, so a released
umbrella installs exactly the families it was cut with, and a newer
release of a family reaches an operator with the next release here.
Each family, too, is released to TestPyPI alone until 1.0; a release
here refuses unless TestPyPI holds a release of each inside its range
(`scripts/with-released-families --check test`). This repository's own
workspace holds neither family: `just init` syncs every extra but
`gcloud`, `aws` and `all` (and `okta`, below), and the recipes that load a tree declaring
either (`just cli`, `full-test`'s legs over the reference configuration, the
release's session probe, `just test-cloud-starters`, and the writing of
the templates in `just publish-starters`) layer it in from the index for
that one command (`scripts/with-released-families`), with this checkout's
contract and SDK layered under it: the overlay resolves the family on its
own, and would otherwise take their newest published versions and hide
what only the checkout holds yet. The overlay runs with the one install
form's index options ([Releasing until 1.0](#releasing-until-10)), read
from `INDEX_OPTIONS` in
[src/cs_image_system/extras.py](../src/cs_image_system/extras.py): `uv
run --with` does not read the project's `[tool.uv.sources]`, and at a
release's tag the family is pinned exactly at its newest TestPyPI
release, which PyPI may not hold. Between releases the range is asked of
PyPI first, as before, so the overlay takes the newest release PyPI
holds inside it; TestPyPI answers only for a pin PyPI cannot satisfy.
Each family's own READMEs, documents and tests are in its repository,
and so are its configuration fields: the Google Cloud family's in
[its `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/docs/CONFIGURATION.md),
the AWS family's in
[its `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md).
A tree that declares the AWS family still needs an AWS session wherever
a real run, `validate --online` or the state query reaches its account
([Credentials contract](#credentials-contract)); only this repository's own
CI stopped asking for one, since its frozen fixture declares no cloud
runtime.

**The Okta identity plugin comes from its own repository too.** This
paragraph is the one place this repository's documents say how the
Okta plugin is installed; every other document links here. Its one
package, `cs-image-system-okta-opa-plugin` (the `okta-tf` and
`okta-tf-ro` group and user builders, and the `workload` and `verify
login` commands it mounts), is built, tested and released from
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta)
(spec 008), on a version line of its own (0.2.x). An operator installs
it with the `[okta]` extra (or `[all]`) above, which names it by the
range of that line (`>=0.2,<0.3`) and is pinned exactly by a release,
exactly as the Google Cloud family's extra names its three; it too is
released to TestPyPI alone until 1.0. This repository's workspace does
not hold it: `just init` leaves the `okta` extra out as well, the frozen fixture's
identity is POSIX, and the recipes that load a tree declaring it layer
it in from the index through the same `scripts/with-released-families`.
Its README, its documents and its tests are in its repository:
the plugin in depth in
[packages/okta-opa-plugin/README.md](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/README.md),
and the fields of its group and user builders in
[its `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md).
A tree that declares Okta groups still needs the Okta credentials
(`OKTA_API_*`, `TF_VAR_<team>_key` and `_secret`) wherever it is
validated or run -- the reference configuration, a team's own
repository and its CI -- because the plugin reads, at every load,
that they are set; only this repository's own CI stopped asking for
them, since its frozen fixture declares no Okta group.

**The Packer image builder comes from its own repository too, but is
in this workspace.** Its one package, `cs-image-system-packer-plugin`
(the image builder words `packer`, `packer-docker`, `packer-ebs` and
`packer-gce`), was built in this workspace until specification 023
removed it from here; it is now built, tested and
released from
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin),
on a version line of its own (0.2.0 was its first release there). An
operator installs it with the `[packer]` extra (or `[all]`) above, which
names it by the range of that line (`>=0.2,<0.3`) and is pinned exactly
by a release, as the Okta plugin's extra names its package; it too is
released to TestPyPI alone until 1.0. Unlike the families and the Okta
plugin, it is in this repository's venv: `just init` syncs it from
TestPyPI (the root `pyproject.toml`'s `[tool.uv.sources]` names it
`{ index = "testpypi" }`), because this repository's own suite, the
modification tests and the docker bake legs keep baking through it.
Nothing layers it in, but the release's probes
(`scripts/with-released-families --pinned`, `--check` and `--newest`)
read it through a second list beside the families', so a release
refuses an exact pin left behind or a range TestPyPI holds no release
in, and pins its newest release as it pins theirs. Its README, its
documents and its tests are in its repository: the plugin in depth in
[packages/packer-plugin/README.md](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/packages/packer-plugin/README.md),
and the fields of its builders in
[its `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/docs/CONFIGURATION.md).

A configuration repository's `Justfile` reads the extras its tree needs
from the `type:` words under `cfg/` (`just extras` prints them, as
`aws,okta,packer` for a tree that bakes its images on AWS and declares
Okta groups), and `just take <version>` and every CI job install
`cs-image-system[<extras>]==<version>` with that answer, so a tree that
adds a provider edits no install line. The table from a `type:` word to
its extra is the umbrella's one module (`cs_image_system.extras`); a tree
that declares a word whose plugin is not installed does not get a
traceback: `validate` prints one configuration line and exits 1,

```text
 - runtime type 'gcloud' is registered by no installed plugin: install the extra: uv tool install --python 3.13 --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ --index-strategy unsafe-first-match 'cs-image-system[gcloud]==<the installed release>'
Validation failed with 1 error(s).
```

and for a word no extra carries, that it is unknown and which words the
installed plugins register under that classification. Two workspace
packages are never on the index: `cs-image-system-dummy-plugin` (the
extension template and test double) and
`cs-image-system-contract-example-plugin` (the contract's proof). They
carry the classifier `Private :: Do Not Upload`, which an index refuses,
the release tooling leaves them out, and the workspace installs them
through the root's `dev` dependency group, so the suite and the dry runs
see them and a consumer never does.

A release installs into a virtualenv of its own with the one install
form's options, which
[Releasing until 1.0](#releasing-until-10) explains (PyPI asked first
for every name, the system's own exact pins falling through to
TestPyPI, no third-party package taken from it):

```sh
uv venv .venv
uv pip install --python .venv/bin/python \
  --index-url https://test.pypi.org/simple/ \
  --extra-index-url https://pypi.org/simple/ \
  --index-strategy unsafe-first-match \
  cs-image-system==<version>
.venv/bin/cs-image-system --help
.venv/bin/cs-image-system decrypt --help
```

`uv tool install`, with the same options, puts the command on `PATH`
(the umbrella package declares the
console script itself, because uv exposes only the requested package's
executables, and `uv tool install` of a package with none ends with
"Failed to install entrypoints"). A configuration
repository's `Justfile` and workflow install it that way, with the
tree's extras. Python 3.13 or
later. The tools the
system drives (`tofu`, `packer`, `gcloud`, `ansible-playbook`, docker) are
not Python packages and are not installed by this; the configuration's
`cfg/executables.yml` pins where they are. The same install from the
built files, without an index, is `uv pip install --find-links dist
'cs-image-system[all]==<version>'` after `just build`; the wheels
installed that way into a fresh virtualenv run `cs-image-system --help`
and `decrypt`, which is the proof that every package declares what it
imports (`just build` builds the two private wheels too; nothing installs
or uploads them).

`just publish-tree <root> <dest>` builds what a public repository will
hold: the TRACKED files of `<root>` at HEAD (`git archive`; nothing
ignored can enter), minus `PUBLISH_EXCLUDE="path/one path/two"` (default
none), gated by `public-safe` with the root's own allow list (or the
fixture's when the root is this repository), the destination's
`.gitignore` checked line by line for `.envrc`, `.private_key.pem`,
`.private_key.json`, `.public_key.json`, `*.pem`, `tfplan`, `*.tfstate`,
`*.tfstate.backup`, then ONE commit on `main` carrying the SOURCE
repository's `user.name` and `user.email` (its local values, else the
global ones, because a fresh `git init` knows only the global identity
and a push under the wrong one is refused) (`PUBLISH_MESSAGE`,
default `Initial public release`). It refuses a dirty root, a finding, a
missing ignore line or an existing `<dest>`, and never pushes.

`just publish-starters [yes]` publishes the five template
repositories, `infrastructurebuilder/cs-image-system-starter-<starter>`,
from which a team makes its configuration repository with GitHub's "Use
this template". `docs/examples/` stays the one place a starter is
edited; a template repository is generated from it and never edited
there. For each starter (`scripts/starter-tree --list`):

- **the tree** is `scripts/starter-tree <starter> <version>`: what
  `init-config` writes into an empty directory (`starters.write_starter`:
  the skeleton `docs/examples/_skeleton/` under the starter's own
  directory, and the installed plugins' terraform modules materialised
  into `tfmodules/` with their `.csis-module` stamps), `.csis-version`,
  a generated README header (where it comes from, that it takes no pull
  requests, and that the TEST age identity must be replaced before any
  real value is stored), and every Markdown link that leaves the starter
  pointed at this repository at the release's tag; a test holds the tree
  to exactly that. The modules a template carries are those of the
  plugins installed where the script runs, so it runs from the
  workspace, which installs every plugin;
- **the gate** is `public-safe` with the starter's own allow list;
- **the commit** is one, `cs-image-system <version>`, on `main`, with the
  tag `v<version>`, so a repository's history is one line per release.

It refuses a development version (a template takes final releases
alone, the ones a team starts from), a dirty tree, a checkout that is
not the version's tag (its links point there) and a missing
`STARTER_PUSH_TOKEN`. Every repository is read, and its tree built,
gated and staged, before the first push, and run again it finishes a
publish that stopped part-way:

- a repository that already holds `v<version>` on this release's tree,
  with its `main` at or past the tag, is reported `done` and left alone;
- one that holds `v<version>` on this release's tree but whose `main` is
  behind the tag (a publish from before the pushes were atomic) has
  `main` moved forward to the tag;
- one that holds `v<version>` on ANOTHER tree is refused by name, before
  any repository is pushed (a version is published once), and nothing is
  published;
- the rest each take the one commit and the tag, `main` and
  `v<version>` pushed together in one atomic push.

The repositories are reached at `${STARTER_REMOTE_BASE}<repo>.git`;
`STARTER_REMOTE_BASE` defaults to `https://github.com/`, and a rehearsal
points it at scratch remotes (the token's header is sent to GitHub
alone). `just release-watch` reads the template repositories' tags at
the same base. `yes` is the dry form: it builds and gates every tree
and says what each repository would take, also before the repositories
exist, and pushes nothing. The publish workflow's `starters` job runs
it after the TestPyPI upload, for a final tag alone, and fails, naming
the secret, when `STARTER_PUSH_TOKEN` is missing or empty
([This repository: the Publish workflow](#this-repository-the-publish-workflow)).

### The modification tests

`just test-mods [--image <img>]... [--force] [--strict] [--stand-in <type>] [--allow-not-run]`
runs every modification against a throwaway local container, twice (apply,
then idempotence), and records the results in the live configuration's
`meta-state/mod-tests.yaml` keyed by the mod's content hash. The container
image follows the instance image's OS family and version (`almalinux:<v>`
for the EL images). `--force` re-tests mods that already passed. It needs
the live configuration and no cloud credentials.

Before a modification runs, its container is readied in this order: a
stand-in `sudo` (the images ship none, and the container is root); the
package-sources lines of the image's chain root OS builder, which for a
retired Debian version (one in the record,
[CONFIGURATION 5.6](CONFIGURATION.md#56-a-retired-debian-version)) point
apt at `archive.debian.org` and for every other version are none; then,
for a modification with playbooks, `python3` for ansible. Either of the
last two ends the test when it fails, before the modification runs: a
package-sources line that fails stops there, so neither the later lines
nor the preparation for ansible run, and the result reads `target
preparation failed: ...`; a preparation for ansible that fails reads
`target preparation for ansible failed: ...`. Each carries the end of
the failing command's own output, and the test counts as failed, so
nothing about the modification was tested.

The container is supplied by the local stand-in: the installed runtime
plugin that declares it can supply one (the docker plugin does). The
command prints which it used.

- With exactly one such plugin installed, it is used.
- With two or more, the command exits 1 until `--stand-in <type>` names
  one. It never picks by name or by order.
- With none installed, or when the stand-in's daemon does not answer, the
  tests did not run. That is a failure (exit 1), never a pass.
  `--allow-not-run` asks for the exclusion on purpose: the command says the
  tests did not run and exits 0.
- `--strict` exits 1 when a test is skipped for any reason, an OS family
  with no local test image included.

### Writing a plugin

[WRITING_A_PROVIDER.md](WRITING_A_PROVIDER.md) is the guide: what a
provider is made of, what it may import (the contract and the declared
surface of the SDK) and how to check it, how it names the SDK by a
range and what the version numbers promise, where its tests, fixture,
golden and stubs live, how to run its tests with nothing else of this
repository beside it, and how a plugin that cannot be used shows
itself. Its example is the docker provider.

What is specific to one package is in that package's README: the
protocols and the conformance check
(`cs_image_system.contract.testing.assert_conforms`) in
[the contract's](../packages/contract/README.md); the base classes and
the run context in [the kit's](../packages/base/README.md). The
[contract example plugin](../packages/contract-example-plugin/README.md)
is the smallest plugin there is (OpenTofu's `inmem` state backend,
written against the contract and nothing else, subclassing nothing of
the core), the
[local state plugin](../packages/local-state-plugin/README.md) the same
kind written the convenient way on the base classes, and the
[dummy plugin](../packages/dummy-plugin/README.md) the template for a
group or user builder and for a hook plugin.

### Recipe catalogue

`just` alone lists the recipes in file order, the contract first. This
Justfile is the developer's; the second table is a configuration
repository's, which the release ships.

| Recipe | What it does | Needs |
| --- | --- | --- |
| `init` | `uv sync --all-extras --no-extra gcloud --no-extra okta --no-extra aws --no-extra all`, then `hooks` | nothing |
| `build` | sdist + wheel of every workspace member under `dist/` (the system package carries the five starter trees) | nothing |
| `test` | lint → typecheck → pytest → `test-core` → `test-kit-alone` → `test-terraform-alone` → `test-docker-alone`, all blocking (the acceptance tests) | nothing |
| `full-test [without=<name>]...` | `test`, then the legs, in one run of the leg runner (`scripts/release.py legs --bar`): `just full-test-legs list` names them; the words are checked before `test` runs; a missing prerequisite fails every leg that needs it unless excluded by name; the last line is the verdict, `passed (N legs ran)`, `passed WITH EXCLUSIONS (...)` (exit 0) or `FAILED (...)` (exit 1) ([`just full-test`](#just-full-test)) | docker, the network, the reference configuration and its runtime sessions; no leg skips |
| `release <part\|version> [--full] [yes]` | from `develop`: probe (the words, `pypi` refused; the branch; a clean tree; TestPyPI ready and free of the version; tag; the remote, fetched, holding nothing `main` or `develop` lacks), the advisory, the move to `main` and `uv sync`, the venv's probes, the lighter check (`test`, `test-quickstart`) or, with `--full`, `full-test` with no exclusion possible, then origin fetched again (and under `--full` the sessions and their minutes) and TestPyPI again, `bump-my-version`, `uv lock`, the released families pinned exactly, the `CHANGES.md` row, commit, tag `v<version>` (its message names the gate), the families back on their ranges, then the pushes of `main` and `develop` and the resync (a failed step there names `release-finish`); uploads nothing: the tag's push publishes ([Releasing until 1.0](#releasing-until-10)); `yes` = dry (the logic is `scripts/release.py`) | docker, the network; for `--full`: clean trees, mod-test evidence, `full-test`'s needs |
| `release-take <part\|version> [--full] [main] [yes]` | the live configuration asked first, then `release`, a wait until `cs-image-system[all]==<version>` installs from TestPyPI twice in a row (`scripts/index-knows --installable`, an hour at most), then `UV_REFRESH=1 just take <version>` there (the version read back; the variable reaches the take alone), `main` passed through; `yes` = dry | `release`'s needs, and the live configuration's sessions for the take |
| `release-finish <version>` | the ending of a release tagged `v<version>` here whose push after the tag failed: the release branch and the tag pushed by name, `develop` moved to it and pushed, the venv synced; each step skipped when already done, so safe to run again; refused when there is no such tag ([Releasing until 1.0](#releasing-until-10)) | the network; the tag `v<version>` here |
| `release-watch <version>` | waits on the runs the walk started, found by commit, here (the tag's CI and Publish runs, `main`'s and `develop`'s) and in the live configuration; one verdict each, the newest run (pushed or dispatched) judged; a run not there is `NEVER STARTED` five minutes after another of the release's runs in its repository started, with the `gh workflow run` command that starts it; TestPyPI (can it install the whole release?) and (for a final version) the template repositories read for the tag's Publish run, the guard and the bake plan for the configuration's `main`; exit 0 only when all are good | `gh`, logged in; the network |
| `index-ready [test\|pypi] [wait]` | can the index take an upload now: the upload endpoint and every project page, one line each; exit 0 ready, 75 not now; `wait` probes every minute, two hours at most | the network |
| `wait-installable <version>` | `release-take`'s wait alone: until `cs-image-system[all]==<version>` installs from TestPyPI twice in a row (asked every thirty seconds, an hour at most), each new reason the installer gives said once; past the hour it fails (exit 1) naming the installer's last reason. The Publish workflow's `starters` job runs it before the template repositories take a final release | the network |
| `full-test-legs [list] [without=<name>]...` | `full-test` without `test`: the legs alone (one table, `LEGS` in `scripts/release.py`); `list` prints each leg, what it needs and its command; re-run these after a session renewal instead of the whole `full-test`; the same verdict and exit | what each leg needs (`list` says): docker, the reference configuration and its sessions |
| `format` | `ruff format packages tests` | nothing |
| `lint` / `lint-fix` / `lint-unsafe-fix` | ruff check and the REUSE lint; with safe / unsafe fixes (the safe ones sort the imports) | nothing |
| `headers` | the SPDX header on every source file that lacks one | nothing |
| `reuse-live` | the REUSE lint over the reference configuration | reference configuration |
| `typecheck` | pyright, standard mode | nothing |
| `typecheck-path <path>` | pyright over one file outside the workspace's include list, against the workspace's settings, venv and packages: a scratch proof (specification 012 checks a family's model rewritten in a new form this way) | nothing |
| `pytest` | the unit tests alone | nothing |
| `test-core` | the core's own tests (the contract, the kit, the engine, the command line and the always-installed plugins) in an empty environment that holds `cs-image-system[packer]`, the core with the Packer image builder: no docker, AWS, Google Cloud or Okta plugin. Every distribution this repository builds is installed from its built wheel; the Packer image builder, released from its own repository, comes from the index by the extra's range, named in the run's `from the index` line, because the core's fixture bakes through it. Fails when no test was collected or any was skipped | nothing; the package index for third-party packages and the Packer image builder |
| `test-kit-alone` | the kit as a plugin author installs it: an empty environment that holds only `cs-image-system-base` and what it declares, installed from built wheels, where every entry point the kit declares is loaded and held to the kit's own code (specification 011); fails when no test was collected or any was skipped | nothing; the package index, for third-party packages |
| `test-terraform-alone` | the two shared terraform libraries' own tests (`packages/hashicorp-utils/tests`, `packages/tofu-roots/tests`) in an empty environment that holds only the two libraries and what they declare (the kit and the contract), at both ends of the kit range the roots library declares. Says for each SDK library whether it came from the index or from this repository's build; a version the index lists counts as published only when it also installs (`scripts/index-knows --installable --no-deps`), and this repository's own version, listed but not yet installable in the minutes after a release's upload, is taken from the build, its line saying so. Fails when no test was collected or any was skipped | nothing; the package index, for third-party packages and to ask which kit versions it holds |
| `test-docker-alone` | the docker family's own tests ([packages/docker-plugin/tests](../packages/docker-plugin/tests)) in an empty environment that holds only the docker package and what it declares, every distribution this repository builds installed from its built wheel (the Packer image builder, which the package's `test` extra names by a range, comes from the index, named in the high-end runs' `from the index` line), at both ends of the SDK range it declares: at the high end the whole suite, in place and from a copy of the package's directory outside the workspace; at the low end the unit tests and the surface check with the package and the SDK alone. Says for each SDK library whether it came from the index or from this repository's build; a version the index lists counts as published only when it also installs (`scripts/index-knows --installable --no-deps`), and this repository's own version, listed but not yet installable in the minutes after a release's upload, is taken from the build, its line saying so. Fails when no test was collected or any was skipped | nothing (no daemon: its runs are stubbed); the package index, for third-party packages, the Packer image builder, and to ask which SDK versions it holds |
| `test-cloud-starters` | the tests of the starters that need every provider, the AWS and Google Cloud families' among them, and the umbrella's table of `type:` words held equal to what every family registers ([tests/cloud_starters](../tests/cloud_starters)): each family released from its own repository (the AWS family, the Google Cloud family, the Okta plugin) is not in this workspace's venv, so it is layered in from the index for this run alone, by its extra's ranges; the starters' clouds stubbed, under the strict session, so a missing family fails instead of skipping. A `full-test` leg and a step of CI's `live` job, never part of `test`, whose runs hold no package of a family released elsewhere | the package index (or uv's cache), for the families released elsewhere |
| `test-quickstart [--passes N] [--page PATH] [--wheels DIR] [--keep DIR]` | the [quickstart page](QUICKSTART.md)'s own commands, as a newcomer runs them: every `sh` box in order in one bash session, against this checkout's wheels (or the files in `--wheels`), in a temporary uv tool directory (your own installed command is never touched); names a failing command, fails a page with no box or more than ten commands, an install from an index of any package this checkout builds (the Packer image builder, built in its own repository, comes from the index), or a first pass over 900 seconds; `--passes 2` runs it twice in one directory (`scripts/quickstart run`) | what the page's prerequisites name, a daemon that answers, the network |
| `quickstart-prepare <dir>` | the quickstart's prerequisites at exactly the floors the page states, into `<dir>/bin`, each download checked against its vendor's checksum (`scripts/quickstart prepare`); CI's clean machine | Linux x86_64; the network |
| `quickstart-table [check]` | the quickstart page's prerequisites table, written from the docker starter's `cfg/executables.yml` and uv's floor; `check` compares instead (`scripts/quickstart prerequisites`) | nothing |
| `test-docker-live` | the docker family's tests that need a container daemon ([packages/docker-plugin/tests/live](../packages/docker-plugin/tests/live)): the modification tests of the family's fixture on the docker runtime's own stand-in, a throwaway container on the local daemon. In no default path and no isolated run; a leg of `full-test`. Fails, and never skips, without a daemon | a container daemon that answers; the registry (the container's image is pulled) |
| `test-one *ARGS` | one pytest expression, each word passed to pytest whole (`-k "a or b"` is one expression) | nothing |
| `test-mods *ARGS` | the modification tests in a container over the reference configuration | docker, reference configuration |
| `test-posix-accounts *ARGS` | the posix accounts script on AlmaLinux 10 and Debian 12 under docker, run twice: against an equal and a differing pre-existing group, a member with no account yet, sudo through visudo; a leg of `full-test` (its file is under `tests/containers/`, which `just test` does not collect), strict: a test that skips fails it | docker |
| `test-bake-steps *ARGS` | a bake's settle step and step runner on AlmaLinux 10 and Debian 12 under docker, with the package database REALLY held by another process (rpm's transaction lock, dpkg's frontend lock); and, in a `debian:11` container, a retired Debian version's package-sources lines: `python3` installs from Debian's real archive and the lines run again change nothing; a leg of `full-test` (its file is under `tests/containers/`, which `just test` does not collect), strict: a test that skips fails it | docker; the network to `archive.debian.org` |
| `runner-image [tag]` | build the CI runner image (`ci/runner-image/`: AlmaLinux 10, every tool pinned) for amd64 and run its probe, which asks every tool its version from where `cfg/executables.yml` pins it; a leg of `full-test`; the Runner image workflow builds and publishes the same | docker |
| `test-docker-bake *ARGS` | the docker runtime's cycle on the local daemon: a tree of nothing but a docker runtime is written from the fixture's pieces, its AlmaLinux 10 and Debian 12 base images and a posix-owned instance image are BAKED (packer's docker plugin, ansible through the daemon), the lineage and the tags are checked, the images disposed; several minutes; a leg of `full-test` | docker, packer with the docker and ansible plugins, `ansible-playbook` |
| `test-docker-cycle *ARGS` | the docker runtime's CHANGE CYCLE on the local daemon, from nothing to nothing: the bake above, then two containers launched on one volume through tofu, verified, their accounts reconciled; one stopped and left stopped by the next apply, then started; one upgraded to a new build (a new generation); both decommissioned, the volume destroyed, the images disposed; several minutes more; a leg of `full-test` | what `test-docker-bake` needs, plus tofu |
| `test-podman-cycle *ARGS` | the cycle above against PODMAN'S API SERVICE instead of the environment's docker daemon; `CSIS_PODMAN_HOST` is the `DOCKER_HOST` URL of a running service (`podman system service`, a `podman machine`, or an `ssh://` URL to a host that has one) -- unset, it FAILS, said so (`just test-podman without=podman-service` excludes it); it refuses to pass on a daemon that does not say it is Podman; what differs from docker is recorded under "Container hosts" | `CSIS_PODMAN_HOST` |
| `test-podman-desktop-cycle *ARGS` | `test-podman-cycle` against Podman Desktop's machine on macOS, its address read from `podman machine` rather than typed (`CSIS_PODMAN_MACHINE` names one of several); the leg never creates, starts or stops the machine -- with no podman, no machine, a stopped or an ambiguous one it FAILS with the reason (`just test-podman without=podman-desktop` excludes it); on an Intel host it proves Podman 5.8 (Podman 6 dropped them) until June 2027 | a running Podman Desktop machine |
| `test-podman [list] [without=<name>]...` | the two Podman legs, `test-podman-cycle` and `test-podman-desktop-cycle`, in no gate (`release.py legs --podman`): each leg's Podman is a prerequisite asked first, `podman-service` (`CSIS_PODMAN_HOST` set) and `podman-desktop` (a running machine `scripts/podman-machine-host` finds); one not there fails its leg unless excluded by name; `full-test`'s verdict and exit | a Podman API service, a running Podman Desktop machine, or a `without=` for each that is not there |
| `preflight` | the reference configuration's runtime sessions from the caches over the loaded tree -- the load reaches no cloud (0 / 2) -- and a warning, which changes no exit, when two installed plugins share bare words | reference configuration, its age identity |
| `surface-check` | compare each SDK library's surface (every declared name, member, field and hook, with its shape) with the baseline committed beside it; fails naming an entry removed or changed while the library's middle number is unchanged, and an entry added and not yet recorded (`surface-record` records it) | nothing |
| `surface-record` | rewrite each SDK library's baseline from its code: when its middle number rises, and whenever an entry is added to its surface; refused when an entry would be removed or changed under the same middle number | nothing; read the diff |
| `sdk-bump` | move one of the SDK's two version lines: `kit` (`cs-image-system-base`) or `terraform` (`cs-image-system-hashicorp-utils` and `cs-image-system-tofu-roots` together), by `last` or `middle`; the members' versions and every exact pin on them move, ranges do not | nothing; after `middle`, move the ranges by hand and run `just surface-record` |
| `golden-regen` | rewrite a golden from its fixture: `shared` (`tests/fixtures/golden`, the default), `core` (the core's own, `packages/system/tests/golden`) or `docker` (the docker family's own, `packages/docker-plugin/tests/golden`) | nothing; read the diff file by file |
| `public-safe *ARGS` | scan this checkout with the fixture's allow list | nothing |
| `publish-tree <root> <dest>` | a publishable copy: tracked files, gate, one commit on `main` | a clean root |
| `publish-starters [yes]` | the five template repositories from `docs/examples/` at a final version's tag: the trees, the gate, one commit and the tag each; run again, a repository already holding the tag on this release's tree is `done` (its `main` moved forward when behind), one holding it on another tree is refused by name before any push; each push atomic; the remotes at `STARTER_REMOTE_BASE` (default `https://github.com/`); `yes` = dry | the tag, `STARTER_PUSH_TOKEN` |
| `hooks` | `core.hooksPath .githooks` here | nothing |
| `verify` | alias of `test` | nothing |
| `clean` / `clean-venv` / `clean-all` | build residue / `.venv` / both plus `uv.lock` | nothing |
| `fixture-live [without=docker]` | the system's live proof over the frozen fixture: validate, a dry run `--all` with the state query off over a private copy, the modification tests under docker, which fail the run without docker unless `without=docker` excludes them (the last line then says `passed WITH EXCLUSIONS`) (0 / 1; another word, 2) | real sessions, docker for the last part |
| `cli *ARGS` | the CLI against the reference configuration, e.g. `just cli validate`, `just cli config-drift`, `just cli state query --strict` | reference configuration; whatever the command needs |

The configuration repository's Justfile (the starter's, byte for byte,
in `docs/examples/*/Justfile`; `CSIS` names the command, default
`cs-image-system` on `PATH`; `TF_PLUGIN_CACHE_DIR` is its own
`.tofu-plugin-cache/`):

| Recipe | What it does | Needs |
| --- | --- | --- |
| `init` | the command runs, the hook is installed, the plugin cache exists | a release |
| `build` | a dry run of every lifecycle (`run --all`) | sessions |
| `test` | `validate` and `public-safe` | sessions |
| `full-test` | `test` + `test-mods --strict` (docker) + a dry run `--all` and `state query --strict` over a private copy | docker, sessions |
| `release <rt>` | the performing run on one runtime, gated on `full-test`, records committed | write credentials |
| `validate` / `dry [LIFECYCLES]` / `run +LIFECYCLES` | every rule / a dry run / a REAL run (`--locked --no-dry-run ... --commit`) | sessions; write credentials for `run` |
| `record` | a dry run of EVERY lifecycle, its emission and meta-state committed (what CI's perform job makes first and last). Like every recipe that passes `--commit` to `run`, refused unless the command is the release `.csis-version` pins, installed from an index; `CSIS_ALLOW_UNPINNED=1 just record` goes on ([`--commit`](#--commit)) | sessions; the pinned release |
| `preflight` / `state-query *ARGS` / `cloud-preflight` | the sessions, read over the loaded tree without a cloud call, and a warning when two installed plugins share bare words / the state query / `state query --strict` | the age identity / sessions / sessions |
| `cloud-describe <rt>` | the configuration's facts about a runtime as JSON | sessions |
| `cloud-bake <rt> [yes]` | `run base-image instance-image --only-runtime <rt> --commit`; the roots plan and gate only | `cloud-preflight`; write credentials |
| `cloud-perform <rt>` | the performing run (what CI does on `main`): `--no-dry-run run base-image instance-image release retention --only-runtime <rt> --commit` | `cloud-preflight`; write credentials |
| `cloud-cycle <rt> [yes]` / `cloud-stand <rt> [yes]` | `run --all --only-runtime <rt> --apply-runtime <rt> --commit`, then `cloud-empty` (cycle) or not (stand, for standing instances) | `cloud-preflight`; write credentials |
| `cloud-launch <rt> [yes]` | `run instance-image --only none --apply-runtime <rt> --commit` | `cloud-preflight`; write credentials |
| `cloud-decommission <rt> <instance> [yes]` | `--undeclare instance:<name> run instance-image --only none --apply-runtime <rt> --commit`: a leftover standing machine destroyed through the gate | `cloud-preflight`; write credentials |
| `cloud-verify <rt> <instance> [serial\|sft]` | `verify instance <i> --timeout 600`; `sft` adds the login proof | sessions |
| `cloud-upgrade <rt> <instance> [to]` | pin, replace (`cloud-launch`), proof (`cloud-verify`), `run release`, `cloud-launch` again for the names, `record`; `require_released_builds` stays true | `cloud-preflight`; write credentials |
| `cloud-empty <rt>` / `cloud-dispose-images <rt> [yes]` / `cloud-relabel <rt> [no]` | `empty` / `dispose image --all` / `lineage relabel` (dry by default) | sessions; write credentials to dispose or relabel |
| `ci-login-proof *ARGS` | `workload token` into `OPA_TOKEN` inside an Actions job, then `verify login` | `sft`; a job with `id-token: write` for the workload form |
| `opa-workload-probe` | `workload probe`: the token presented and discarded, then `role: granted` or `not granted` by resolving a standing machine as the workload | a job with `id-token: write`; `sft` |
| `sft-install` | the OPA client from Okta's apt repository | apt |
| `test-mods *ARGS` / `public-safe *ARGS` | in a container / the gate over this tree | docker / nothing |
| `config-drift` / `runtime-unchanged <rt> [ref]` | the commands of those names | sessions, `CSIS_CONFIG_IDENTITY` |
| `mirror-clean` / `hooks` / `cli *ARGS` | remove `_private/` / install the hook / any command against this tree | nothing |

The second positional `yes` on a cloud recipe means dry run (enumerate,
plan and gate; nothing executes); `cloud-relabel` is dry by default and
takes `no` to apply. The system's Justfile has no cloud recipe of its
own: the reference configuration's operator runs `just cloud-cycle
gcloud-east1`, `just cloud-decommission gcloud-east1 gce-test` and `just
cloud-dispose-images gcloud-east1` from that repository.

## 3. CI

Four workflows in this repository, and one in a configuration
repository. This repository's [ci.yml](../.github/workflows/ci.yml)
proves the SYSTEM: `verify` is the bar; `core-alone`, `terraform-alone`
and `docker-alone` each run one part's own tests in an environment that
holds only that part (the core with no provider, and then the kit alone;
the two terraform libraries; the docker provider), and `quickstart` runs the
[quickstart page](QUICKSTART.md)'s own commands on a clean machine; `live` proves
the frozen fixture online (a validation, a dry run of every lifecycle and
its modification tests under docker; the fixture declares docker alone,
so the job reaches no cloud account); nothing in it uploads. Every job of it but `quickstart` (a stock image holding the
page's prerequisites alone, by design) runs inside the **runner
image** (`container:` -- `ghcr.io/infrastructurebuilder/csis-ci:<tag>`,
AlmaLinux 10 with every tool a job calls at a pinned version, built from
[ci/runner-image/](../ci/runner-image/) and described by
[CI_RUNNER.md](CI_RUNNER.md); the variable `CSIS_RUNNER_IMAGE` names a
team's own build) with the host's docker socket mounted, so no job
installs a tool: a checkout, `just init` and the targets are the steps.
[ci-from-scratch.yml](../.github/workflows/ci-from-scratch.yml) is the
same `verify` and `live` on GitHub's own Ubuntu runner with every tool
installed by a step (setup-just, setup-uv, setup-opentofu, setup-packer,
and the tools placed where the fixture's `executables.yml` pins them),
on `develop`, weekly and on dispatch, publishing nothing: the proof that
a runner with no image of its own can meet CI_RUNNER.md step by step.
[runner-image.yml](../.github/workflows/runner-image.yml) builds the
runner image (`just runner-image`, its probe included) and publishes it
to ghcr.io: a push that changes `ci/runner-image/` publishes the tag the
tree pins (`ci/runner-image/TAG`), and the monthly schedule publishes
today's date as a candidate.
[publish.yml](../.github/workflows/publish.yml), the workflow named
"Publish", publishes a pushed `v*` tag to TestPyPI by trusted
publishing and, for a final tag, pushes the template repositories
([This repository: the Publish workflow](#this-repository-the-publish-workflow)).
A configuration repository's `ci.yml`,
which the release ships in every starter tree and `init-config` writes,
proves and performs the CONFIGURATION: `verify`, `live`, `perform`, each
inside the same runner image and installing only the released system.
This repository's workflow never checks the reference configuration
out, records it or performs on it: that is the reference configuration's
own workflow, which is the starter's with the team's values. Every
command in any of them is a `just` target of its
repository, so CI and a person's shell run the same thing.
`tests/test_ci_workflow.py` pins this repository's workflow;
`tests/test_docs_examples.py` pins the starter's, jobs and perform
sequence included; `tests/test_ci_runner.py` holds the image, the
from-scratch workflow and CI_RUNNER.md to one list of tools.

### The bootstrap: what CI needs, as terraform from an interview

A configuration repository's CI needs things made before it can run --
the repository's settings, the federation trusts, the secrets -- and
CI_SETUP.md says how to make them by hand. `cs-image-system bootstrap`
(`just bootstrap` in a configuration repository) turns the
guide's sections into terraform the team applies once, from answers it
gives once. It loads no configuration: the sessions and federation it
makes may not exist yet, so it reads the checkout (`git remote`, `gh api`
for the repository and owner ids when `gh` is there) and the raw
`cfg/*.yml` (plain YAML, never templated) for the interview's defaults.
Each section opens with "Do you want the X section?"; a question shows
its default, which is the earlier answer when there is one (a second
interview re-asks only what a person wants to change); `--quiet` takes
every default and REFUSES by name a question whose default cannot be
derived (a repository with no GitHub remote, say) rather than guess;
`--section` interviews only the named sections and keeps the others'
answers untouched.

The answers go to `bootstrap.yaml` at the root of the tree, beside
`cfg/` -- hand-editable, committed, the source. `generated/bootstrap/` is
generated from it: `main.tf` calling `tfmodules/bootstrap_<section>` for
each wanted section (its source resolved as every generated root's is:
`config: module_source_base` re-rooted for this root's depth, or the
module's own `config: module_sources` entry when one is declared),
`providers.tf` (local state for the first apply, the provider blocks), `variables.tf`, `outputs.tf`, `bootstrap.auto.tfvars`
with every answer that feeds a variable, `set-secrets.sh` (the `gh
secret set` lines, each reading its value from a file named after the
secret under the directory the interview named, or from an output of the
applied root -- no secret value in the tfvars or the state, decision
D2), `README.md` (what was generated, what remains by hand, the apply
commands) and a `.gitignore` (tool residue, plans and state out; the
tfvars in -- the one tfvars this system commits, exempted by path from
the public-safe refusal and scanned like any file, decision D3). Every
run, dry or real, regenerates the directory from the answers before the
lifecycles -- generation only, never a plan or an apply (decision D7) --
and prunes it when the answers file is absent -- in both cases leaving
what a person's own `tofu` left there (`.terraform/`, the lock file, a
saved plan, and the STATE of a root still on the local backend: a
lifecycle's directory is wiped whole because its state is remote, but
this root's may be right there;
[INCIDENTS.md](INCIDENTS.md#a-run-would-have-wiped-the-bootstrap-roots-local-state))
-- so a `--commit` run
commits it with the rest of the emission (the tfvars added by name after
the pathspec-limited commit, since a pathspec cannot say "except this
one"), `config-drift` reports a stale or hand-edited root as drift, and a
clone regenerates it without an interview. Applying is the operator's act
in that directory, the same as every other IAM write in this system. The
generated README's "Apply" block opens with the credentials each wanted
section needs, as `export` lines -- `GITHUB_TOKEN=$(gh auth token)`,
`AWS_PROFILE=<the profile the interview probed as>`,
`GOOGLE_OAUTH_ACCESS_TOKEN=$(gcloud auth print-access-token)` -- so
terraform acts as the same identities the interview asked as. That
matters most on GCP: application-default credentials are often something
else (on the reference machine they impersonate a runtime's service
account, which can read no IAM, so a plan under them fails with 403 on
every Google data source).

Sections: GitHub lives in base (the default branch, a ruleset on the
production branch -- no deletion, no force push; an ordinary push, which
is all `perform` ever does, is unaffected, so no bypass actor is named (GitHub
refuses the built-in Actions app as one) -- Actions
enabled with read-only workflow permissions, the Actions variables that
are not secret, and the secrets script); the clouds' sections come from
their plugins through the `cs_image_system.bootstrap` entry-point group,
each owning the questions and the module for its cloud. The core names no
cloud's secret: it knows its own two (`CSIS_CONFIG_IDENTITY`, the age
identity CI decrypts with, and `CSIS_PROOF_SSH_KEY`, a posix group's
proof user's key), and each section declares the repository secrets its
part of the workflow reads (`Section.secrets`: the AWS role ARNs, the GCP
provider and service accounts, the Okta key and the OPA service user's
pair, a docker host's ssh key and `known_hosts` line). The script sets the
union -- the core's first, then each installed section's in section-name
order, whether or not the section was wanted at the interview, since the
workflow reads the same names either way -- each from a file named after
it, except where a wanted section's applied root yields the value as an
output (the AWS ARNs, the GCP addresses), which the script reads from the
output instead. A plugin that is not installed contributes nothing, so
the script lists exactly what this install's CI can read. The Actions
variables that are not secret follow the same pattern: the core declares
`PERFORM_RUNTIME` and `GUARD_RUNTIME` from its own answers, a cloud's
section declares what its workflow steps read (the AWS section's
`AWS_REGION`, valued by its `region` answer), and the GitHub module sets
the union of every wanted section's non-empty answers. The framework and the GitHub section are
the core's (decision D1); the AWS, GCP, Okta and container-host sections
are below, and the guide's table in 3.0 says what each does and what
stays by hand. A section's gate ("Do you want the X section?") defaults to
what the tree says: the AWS section is wanted where the tree declares an
AWS runtime or keeps its state in S3, so a GCE-only tree's quiet
interview is not refused on AWS questions.

The AWS section (the AWS family's aws runtime plugin, module
`tfmodules/bootstrap_aws`; present when the AWS family is installed)
writes CI_SETUP.md 3.3 as terraform: the
GitHub OIDC identity provider, the READ-ONLY role (any ref of the
repository) and the WRITE role (the production branch alone) with the
guide's trust and permission documents -- the module's statements are the
guide's, Sid for Sid, and a test holds them together -- and, only when
the account lacks them, the state buckets (versioned, encrypted, private)
and the Session Manager instance profile (a role with
`AmazonSSMManagedInstanceCore`). Every declared S3 backend is covered:
the default one through the bucket questions, and
every OTHER one through "the tree's other S3 backends' buckets this root
makes", whose default lists each that is bound to a root (some builder's
or runtime's `state_configuration` names it) and that the account says
is absent, as `bucket=prefix`; the module makes one bucket set per
entry, and the WRITE role's `StatePrefix` statement covers each prefix.
A backend bound to no root is left out and the README says so (BY HAND:
bind a root to it and re-run, or drop the backend). The answer is a
choice, not an observation, so the second interview keeps it and a
bucket the root made never leaves the plan. Every "existing" question is a fork
whose default is a PROBE of the account, asked as the profile the runtime
names: found means a data source (the provider, the instance profile),
nothing made (the bucket), or an `import` block in the root that ADOPTS
it (the two roles, so their trust is maintained from then on rather than
left to drift). Adoption never narrows a role silently: the interview
reads an existing role's trust and offers every subject that is not this
repository's as "other subjects the role keeps trusting" -- kept by
default, shown at the prompt so a person can drop them, refused under
`--quiet` when the trust cannot be read. (A role often serves more than
one repository's CI -- the reference account's READ-ONLY role also
serves the system's own -- and a module trusting one repository alone
would plan to remove the others.) The account saying "no such entity" means the resource;
an account that cannot be asked (no session, no `aws`) means no default,
which the interactive interview asks and `--quiet` refuses by name. A
starter's placeholders (`REPLACE-ME`, the example account id) are no
defaults either. The subject forms the roles trust follow what is known:
both the plain and the id-bearing form when `gh` gave the ids, the plain
form alone otherwise (and the id questions are then not asked). The two
role ARNs become outputs the secrets script reads, replacing the files.
The network is never touched. The root's state binds to the tree's
declared S3 backend at `<prefix>/bootstrap.tfstate` when the bucket
exists (decision D8); when the bootstrap makes the bucket, the first
apply is local and a second interview, the bucket now standing, binds
it (`tofu init -migrate-state`).

The GCP section (the Google Cloud family's gcloud runtime plugin, module
`tfmodules/bootstrap_gcp`; present when the Google Cloud family is
installed) writes CI_SETUP.md 3.4 as terraform: the
workload identity pool and its GitHub provider (the guide's attribute
mapping, and a condition admitting this repository alone -- by its id
when `gh` gave it, by its name otherwise), the READ-ONLY service account
with the project roles a load and the state query read, the WRITE
service account when CI performs on a GCE runtime (by default, when the
tree's default runtime is one), and the `workloadIdentityUser` bindings,
the write one narrowed to the production branch. It differs from AWS in
one deliberate way: what exists is READ, never managed. An existing
pool, provider or service account becomes a data source, not an import,
because a provider's attribute condition is a single expression that
other repositories may share -- the reference project's admits two -- and
a root that managed it would have to own everyone's access. So an
existing provider's condition is shown at the prompt as it stands and
never rewritten; the bindings name an attribute the provider actually
maps (`repository_id` only when it maps it); and when the condition does
not name this repository, the generated README says so as a step by
hand. Every role and binding is a single-member resource
(`google_project_iam_member`, `google_service_account_iam_member`; a test
refuses the authoritative forms), so no existing grant is replaced. The
probes run through `gcloud` as the active account (the project number,
the pool, the provider with its condition and mapping, the service
accounts, the bucket); unaskable means no default, refused by name under
`--quiet`. The three GCP secrets become outputs the script reads; with
no WRITE account `GCP_APPLY_SERVICE_ACCOUNT` is the READ-ONLY address,
the guide's first choice. A tree whose state is in GCS binds the root to
that bucket at `<prefix>/bootstrap` when it stands; when it does not, the
section MAKES it: `google_storage_bucket` with versioning, uniform access and
public access prevention, in the location the interview asked (the GCE
runtime's zone's region by default), labelled, with object access for
the READ-ONLY account (`objectViewer`) and the WRITE one (`objectAdmin`)
as single members added -- with the managed-or-read fork the AWS
section has (`state_bucket_managed`, a choice recorded once), so the
first apply is local and a second interview, the bucket now standing,
binds the root to it. `provider` is a reserved variable name inside a
module, which is why the module calls it `provider_id`.

The Okta and OPA section (the okta-opa plugin, no module) creates
nothing, by decision: the OPA workload connection and
role are console acts of a DevOps and a security admin, the Okta API
services app belongs to the org's Okta admins, and the OPA service user
and its key pair are made by hand. What it does instead is look. It
names the connection and role from the `okta-tf` group builder, or finds
them by what they require (the connection whose conditions name this
repository, the role bound to it), or suggests `github-<repo>` and
`<repo>-ci`; it reads them through the OPA API the system already uses
and checks that the connection exists, is ACTIVE and requires
`repository` and `repository_owner`, and that the role is bound to it
and pinned to the production branch's `ref`; and it asks the Okta token
endpoint for a token as the services app, signing a private-key JWT with
`OKTA_API_PRIVATE_KEY` for exactly `OKTA_API_SCOPES`, as the `okta`
provider does. A token proves the app, its key and its scopes; whether
it also holds a `*.manage` scope or another auth method is visible only
with `okta.apps.read`, so when its own record is not readable that
becomes a confirmation to ask of the org's Okta admins, never a guess.
Every check is an OBSERVED question -- asked of the world on every
interview, the recorded answer only the fallback when the world cannot
be asked, refused by name under `--quiet` when neither is there -- and
each one that fails becomes its step of CI_SETUP.md 3.5 under "By hand,
still". None refuses the interview: a draft connection is a normal state
on the way. The bootstrap never edits `cfg/`; names the group builder
lacks are printed as the two lines to add.

The container-host section (the docker runtime plugin, no module)
creates nothing either, because a docker daemon is a host
somebody runs and the system never installs or configures one. It reads
the tree's docker runtime from the raw `cfg/` (never loading it, and never
printing an address: a `host:` may be an `ENC[age:…]` marker) and asks the
one question the rest of the bootstrap needs, whether CI can reach the
daemon. The workflow reaches an `ssh://` host, or the environment's own
daemon whose address the workflow supplies (the `standard-docker`
starter's runtime names none), with a key kept as the secret
`DOCKER_HOST_SSH_KEY` and the host's `known_hosts` line as
`DOCKER_HOST_KNOWN_HOSTS`; both are the container-host section's own
secrets, set from files by the GitHub section's script like the rest. A socket, a context, a
`tcp://` host or an address kept as a marker is not something that
workflow logs in to, so the runtime is one CI must never bake on, and the
GitHub section's `GUARD_RUNTIME` default names the first runtime CI
cannot reach (it defaults empty when every runtime is reachable). The
GitHub section assumes no cloud: its `PERFORM_RUNTIME` default is the
runtime marked `is_default`, else the first one CI can reach, never an
AWS runtime by name. The section's audit lines
are all BY HAND (the daemon and its host, the network it names, CI's key)
or READ (the docker CLI the runner image carries).

**What the bootstrap covers, and what stays by hand.** The operator's
principle: the bootstrap produces a working set for
every underlying resource a tree declares; what stands is read, what is
absent is made, and what the system must never make is named as a step
by hand, by decision, never by omission. Every section renders its
audit, and the generated README tabulates it ("What this root covers":
section, resource, MADE / READ / ADOPTED / BY HAND, and the reason). The
standing audit, for a tree declaring both clouds and OPA groups:

| Resource the declarations imply | The bootstrap | Why |
| --- | --- | --- |
| the repository, its default branch, Actions permissions, the ruleset, the Actions variables | READ / MADE | the GitHub section; the repository itself is read, never created |
| the secrets' values | BY HAND | one file per secret, set by the script; a value never enters the tfvars or the state (D2) |
| the age identity for CI | BY HAND | made on your machine; the system never makes a key |
| the GitHub OIDC provider (AWS), the pool and provider (GCP) | READ / MADE | read when the account has them, made when it lacks them; a provider's condition is never rewritten |
| the READ-ONLY and WRITE roles (AWS) | ADOPTED / MADE | an existing role is adopted by import so its trust is maintained; its other subjects are kept |
| the READ-ONLY and WRITE service accounts (GCP) | READ / MADE | read as they stand, granted only the roles you named |
| the default S3 backend's bucket | READ / MADE | made when absent, managed from then on |
| every other declared S3 backend's bucket | MADE / READ / BY HAND | made when bound to a root and absent; read when it stands; BY HAND when bound to no root |
| the GCS state bucket | READ / MADE | made when absent, the CI identities' object access included |
| the Session Manager instance profile | READ / MADE | read when the account has it |
| the OPA workload connection and role, the per-group CI policies | BY HAND | console acts of a DevOps and a security admin (D4); the identity lifecycle makes the policies once the builder names them |
| the Okta API services app | BY HAND | the org's Okta admins' (D5, D9) |
| the OPA service user and its key pair | BY HAND | made by hand in the OPA console (D10); the script reads them from files |
| a docker daemon and its host | BY HAND | a host somebody runs; the system never installs or configures one, and whoever reaches it is root there |
| CI's ssh key to the docker host and its `known_hosts` line | BY HAND | made on your machine; the script sets the secrets from files |
| the network: VPC, subnets, security groups, the gateway, firewall rules | BY HAND | the team's, by decision (the network rule, section 5): never created or modified |
| the bake hosts' route to SSM and the package repositories | BY HAND | part of the network |

Preflight checks the session of every runtime a run reaches and of
every state manager one reaches as well, and a docker runtime by one
line (`docker version` against its daemon).

The
modules ship inside their plugin's package like every module
(`cs-image-system modules` lists them; `init-config` writes them into
the tree); the GCP section's tests are the Google Cloud family's, in
its own repository:
[`tests/pipeline/test_bootstrap_gcp.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/pipeline/test_bootstrap_gcp.py)
(the tree-derived gates across both clouds, the probes and refusals, a
fresh project and a shared provider, the by-hand note, the additive-only
module held to the guide's mapping, a real `tofu validate`) and
[`tests/pipeline/test_bootstrap_coverage_gce.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/pipeline/test_bootstrap_coverage_gce.py)
(the GCS state bucket). The AWS section's tests are the AWS family's,
in its own repository:
[`tests/pipeline/test_bootstrap_aws.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/pipeline/test_bootstrap_aws.py)
(the probes, the refusals, the forks, the imports, the backend, the
guide's statements, a real `tofu validate` of both sections together),
[`tests/pipeline/test_bootstrap_sections_aws.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/pipeline/test_bootstrap_sections_aws.py)
(the section's secrets and variables) and
[`tests/pipeline/test_bootstrap_coverage_aws.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/pipeline/test_bootstrap_coverage_aws.py)
(the S3 backends' buckets). Here,
`tests/test_bootstrap.py` holds the question model, the quiet
interview, the root (a real `tofu validate`), the regeneration inside a
run, the commit, `config-drift`, the secrets script, the starters' parts
and the command; `tests/test_bootstrap_coverage.py` holds which backends
a root is bound to, the audit table and a section's audit of what it
never makes, over the docker and GitHub sections.

### This repository: the `verify` job

Runs on every push and pull request, with no configuration and no
credentials, inside the runner image.

| Step | Proves |
| --- | --- |
| `actions/checkout` | the checkout; the toolchain (just, uv, Python) is the image's, and no step installs one |
| `just init` | the workspace syncs (the editable build copies the starter trees into the system package) |
| `just verify` | the bar: ruff, pyright (blocking), the suite with the golden, over the frozen fixture; the built wheel is held to `docs/examples/` |
| `just public-safe` | the checkout holds nothing that must never be public |

### This repository: the `live` job

Runs after `verify` on pushes and the nightly schedule, in this
repository alone, never on pull requests and never in a fork (forks
carry no secrets): there the job does not run, and shows skipped, not
green. Inside the runner image. It reads only
and never plans against remote state. Since the AWS family left for its
own repository (spec 007), the frozen fixture declares no cloud runtime:
its one provider is docker, so the job needs no cloud identity and asks
for no cloud session, and it has no gate on secrets; a green `live` job
means its steps ran. The tests that need an AWS session are the AWS
family's, in its own repository (`just test-live` there). The fixture names no OPA team
either (its groups are POSIX ones), so the job needs and asks for no
Okta credential.

| Step | What it does |
| --- | --- |
| Check out the system | one checkout; no second repository |
| `just init` | |
| The starters that need every provider | `just test-cloud-starters`, which needs no secret: the AWS family, the Google Cloud family and the Okta plugin are layered in from the index, and the starters' clouds are stubbed |
| No install step: the runner image carries just, uv, OpenTofu, Packer, gcloud, ansible and the docker client under `/usr/local/bin`, the paths the fixture's `executables.yml` pins for every tool it declares (it no longer declares `gcloud`, which the image keeps for the configurations that run the Google Cloud family) | `validate` checks every declared tool at its path and version; the from-scratch workflow installs the same tools by steps and places them there |
| `just fixture-live` | `validate` over the fixture with its committed TEST identity, a dry `run --all --no-state-query` over a private copy with the installed modules written beside it (`modules --write`), `test-mods --strict` over the copy under docker |

No identity secret: the fixture's age identity is committed beside it. No
mirror to remove: the copy is under the runner's temporary directory and
removed by the recipe.

<a id="this-repository-the-publish-job"></a>

### This repository: the Publish workflow

[publish.yml](../.github/workflows/publish.yml) runs on a pushed `v*`
tag, or when started by hand on one (`GH_PAGER=cat gh workflow run
publish.yml --ref v<version>`, the command `just release-watch` names
for a Publish run that never started), and only in this repository:
each of its jobs carries `if: github.repository ==
'infrastructurebuilder/cs-image-system-3' && startsWith(github.ref,
'refs/tags/v')`, so a fork's tag push, or a dispatch on a branch,
publishes nothing ([Releasing until 1.0](#releasing-until-10) says
what a fork changes). It uploads to TestPyPI alone, for every version,
until 1.0; nothing in it uploads to PyPI. Four jobs:

| Job | What it does |
| --- | --- |
| `build` | inside the runner image: `just init`; the tag must name the version in the tree (`publish: FAILED -- the tag is <tag> but the tree says <version>` otherwise); `just build`; then each public project's sdist and wheel gathered into a folder of its own, numbered in `scripts/publish-dist`'s dependency order (the contract and the SDK's libraries at versions of their own), handed on as the artifact `dist` |
| `quickstart` | after `build`, on a stock `ubuntu:24.04` container with the host's docker daemon, not the runner image, which holds every tool and so could not show that the page's list is enough ([CI_RUNNER.md](CI_RUNNER.md)): the page's prerequisites placed at the floors it states (`just quickstart-prepare`), then the [quickstart page](QUICKSTART.md)'s own commands, once, against the artifact `dist`, the files this tag built (`just test-quickstart --wheels dist`); a failure names the command that failed, and nothing is uploaded |
| `testpypi` | after `build` and `quickstart`, so no file reaches the index before the page reached a dry run with the tag's own packages; in the GitHub environment `testpypi`, with `id-token: write` (the short-lived token TestPyPI's trusted publisher checks) and no secret: `uv publish --trusted-publishing always --index testpypi` once per project folder, in that order, `cs-image-system` last; a file TestPyPI already holds is skipped, so a rerun after a partial failure uploads what is missing and nothing twice |
| `starters` | for a final tag alone (no `.dev` in its name), after `testpypi`: `STARTER_PUSH_TOKEN` missing or EMPTY fails the job first, naming it, and nothing is pushed (set it and re-run the job); then `just wait-installable <version>`, release-take's own wait (`cs-image-system[all]==<version>` installs from TestPyPI twice in a row, asked every thirty seconds, an hour at most), so the template repositories' CI, which installs the release the moment their push lands, does not race the upload; past the hour the job fails naming the installer's last reason, and nothing is pushed (re-run the job once TestPyPI serves the release); then `just publish-starters` with that token, so the template repositories take the release; run again, `publish-starters` finishes a part-way publish ([`just build`, `just release`, `just publish-tree`](#just-build-just-release-just-publish-tree)) |

It holds no cloud credential and no upload token. The release ran its
gate before it tagged, the quickstart page's run among it, against the
tree's wheels on the releasing machine; the `quickstart` job runs the
page again against the files the tag built, on a machine that holds
only what the page names, and the upload waits on it.
[ci.yml](../.github/workflows/ci.yml) runs on the same tag beside the
workflow, and the upload does not wait on that;
`tests/test_publish_commands_parse.py` holds
every `uv publish` line in it to one uv accepts. A run that failed
part-way (an outage, TestPyPI's limit on new projects, a publisher it
did not recognise) is run again once the cause is gone (`GH_PAGER=cat
gh run rerun <run> --failed`). CI on the tag, and on the `main` and
`develop` the release pushed, needs no rerun for racing this upload:
its isolated runs ask whether a version TestPyPI lists can be installed
yet (`scripts/index-knows --installable --no-deps`), and a release's
own version that cannot is tested from this checkout's build, its line
saying `listed but not yet installable`; when the answer was yes and
the install a moment later still cannot find that version (no version
of it, or its file a 404), the install is made again from this
checkout's build, its line saying `listed but not yet installable: the
install could not find it`. A listed version that is not this
checkout's build and does not install fails the run, named, since that
end of the range cannot be tested. The template repositories' CI after
a final release is guarded by the `starters` job's wait above
([INCIDENTS.md](INCIDENTS.md#a-release-was-listed-on-testpypi-before-it-could-be-installed)).

### A configuration repository: the `verify` job

Every push and pull request, no secret, inside the runner image: the
release named in `.csis-version` (else the latest on PyPI, older than
TestPyPI's until 1.0; every release from TestPyPI with PyPI as the extra
index and `--index-strategy unsafe-first-match`) is installed with `uv tool
install` -- the one thing any job installs -- the `Justfile` parses, and
`just public-safe` passes.

### A configuration repository: the `live` job

After `verify`, on pushes and the nightly schedule, never on pull
requests, inside the runner image. Gated on the repository's secrets
by the starter's own rule, which differs from this repository's (none
configured: SKIPPED, said in the job summary, and the job passes, so
there a green conclusion is not proof that anything ran; some
configured and some missing or EMPTY: FAILED by name). Then the release is installed (OpenTofu, Packer,
gcloud and the rest are the image's, at the paths `cfg/executables.yml`
pins), the read-only cloud identities are federated (the AWS profile the
runtimes name is written from them; GCP through the auth action), the
age identity is written to a file and `cs-image-system mask` hides every
encrypted value in the log, and then: `just validate`, `just
config-drift`, `just state-query --strict`, `just test-mods --strict`;
`just mirror-clean` runs last, even on failure. The Okta key and the
team's `TF_VAR_<team>_key` / `_secret` are job-level environment from
the secrets.

### A configuration repository: the `perform` job

`main` records, performs on the runtime `PERFORM_RUNTIME` names, and
records again. It runs after `live`, only when the ref is `main` or the
run was dispatched by hand, never twice at once (`concurrency: perform`,
never cancelling a run in flight), with `contents: write` so the records
push back with the job's own token. A dispatch enumerates unless it asks
to record, and recording is honoured only on `main`; the gate requires
the write identity (`AWS_APPLY_ROLE_ARN`, and on GCE
`GCP_APPLY_SERVICE_ACCOUNT`) only when recording.

**A record must exist whatever happens**: the committer is named, write access is proved with
`git push --dry-run` (remembering HEAD as `before`), then `just record`
(a full, unscoped dry run, committed) and the push. **A runtime CI must
never bake on** (`GUARD_RUNTIME`, empty for none, or several names
separated by spaces; the reference configuration names `gcloud-east1`,
the operator's own money): `just runtime-unchanged <name> <before>`, for
each name, compares that runtime's emission in the record just pushed
with the previous record and fails the job before anything performs.
Then the WRITE identity for one step and `just cloud-perform
"$PERFORM_RUNTIME"` (what a bake and the proof need -- the Session
Manager plugin on AWS, `ansible-core`, the OPA client `sft` -- the runner
image carries; no step installs them).
**A bake that happened must never go unrecorded**: the push of what the
performing run committed, the read-only identity again, `just
ci-login-proof --runtime "$PERFORM_RUNTIME"` (the login proof as a
workload; skipped after a failed performing step), `just record` again
and its push all run `always()` once the first record was made; a
failure before it has nothing to close. `just state-query --strict` is
the post-condition and `just mirror-clean` the last step.

**Cost.** The performing step can leave resources standing on
`PERFORM_RUNTIME`: the AMI and snapshot of a bake, and what a release
keeps. Retention disposes what the declarations no longer keep, on that
runtime alone. The guarded runtime never receives a write identity from
CI.

### A configuration repository: the workload probe

`opa-workload-probe.yml`, dispatch only, presents that repository's OIDC
token to the team's workload connection through `just
opa-workload-probe` (`cs-image-system workload probe`) and stops; against
a draft connection OPA accepts the token and issues one in reply, which
the probe reports and discards (a draft connection does issue a usable
token). The probe's second line says whether
the issued token carries the role, by resolving a standing machine of a
managed group as the workload, and so proves the role's branch pin from
two branches. It is how a connection is proved before it is activated
(CI_SETUP.md, section 3.5), and the repository that logs in as a
workload is the configuration repository, so the probe lives there and
the connection's claims name it.

### The AWS profile shim

A configuration repository's AWS runtimes name a profile
(`credentials.profile_name`; the reference configuration's is `noaa`).
botocore drops the
environment credential provider whenever a profile is named explicitly,
so the profile itself must carry the federated keys the AWS action
exported (temporary, one hour); the preflight reads a static-key profile
as present. The starter's workflow writes it, in its `live` and
`perform` jobs, reading the profile name from
`cfg/runtime-builders.yml`. This repository's own workflow writes none:
its frozen fixture declares no AWS runtime since the AWS family left for
its own repository (spec 007).

### Repository secrets

How a configuration repository's secrets and federated identities are
made from nothing is the guide every starter tree carries,
[CI_SETUP.md](examples/_skeleton/CI_SETUP.md); the tables below say
what each secret is for.

This repository:

| Secret | What reads it | Job |
| --- | --- | --- |
| `STARTER_PUSH_TOKEN` | `just publish-starters`: a fine-grained token with Contents and Workflows read/write on the five template repositories alone (pushing `.github/workflows/` needs Workflows) | Publish (`starters`) |
| `CSIS_RUNNER_IMAGE_PASSWORD` (optional) | the `credentials:` of the runner image a job runs in, for a team's own image in another registry; unset, it falls back to the job's own token ([CI_RUNNER.md](CI_RUNNER.md), "A team's own image"). The `quickstart` jobs (a stock `ubuntu:24.04`, no credentials) and Publish's `testpypi` (no container) do not read it | `ci.yml`: verify, core-alone, terraform-alone, docker-alone, live; Publish (`build`, `starters`) |

No index token: the Publish workflow uploads to TestPyPI by trusted
publishing ([Releasing until 1.0](#releasing-until-10)). The secrets
`TEST_PYPI_TOKEN` and `PYPI_TOKEN`, which the earlier `publish` job of
`ci.yml` read, are read by no workflow now, and were deleted from this
repository on 2026-11-24, after the first release published through
`publish.yml` (specification 013, T016); a fork that still holds them
can delete them (`gh secret delete TEST_PYPI_TOKEN
--repo <owner>/<repository>`, and the same for `PYPI_TOKEN`). Set the
starter token by pasting it at the prompt, so no
stray newline, space or quote is added to it:

```sh
gh secret set STARTER_PUSH_TOKEN --repo <owner>/<repository>   # prompts; paste the fine-grained token
```

`AWS_APPLY_ROLE_ARN`, `CSIS_CONFIG_IDENTITY` and `CSIS_CONFIG_PUSH_TOKEN`
on this repository are read by nothing: this repository performs on no
configuration. Nor are `OKTA_API_PRIVATE_KEY`, `TF_VAR_NOS_KEY` and
`TF_VAR_NOS_SECRET`, which the `live` job read while the frozen fixture
named the real OPA team: its groups are POSIX ones now, so no workflow
here names an Okta or OPA secret. The Okta identity plugin's own
repository reads the team's key pair in its dispatched lookup job
alone.

`AWS_ROLE_ARN` is not held here. The `live` job federated that read-only
role while the frozen fixture declared AWS runtimes; since the AWS family
left for its own repository (spec 007) the fixture declares no cloud
runtime and no workflow here names an AWS secret, so the secret was
removed and the role no longer trusts this repository. The family's
repository holds the secret, for its own `live` job, and the role trusts
that repository instead
([its README](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/README.md#the-live-job-and-its-aws-identity),
"The `live` job and its AWS identity").

A configuration repository (the starter's names; the reference
configuration uses them):

| Secret | What reads it | Job |
| --- | --- | --- |
| `AWS_ROLE_ARN` / `GCP_WORKLOAD_IDENTITY_PROVIDER` + `GCP_SERVICE_ACCOUNT` | the read-only cloud identities, for the load, the state query and the records | live, perform |
| `AWS_APPLY_ROLE_ARN` / `GCP_APPLY_SERVICE_ACCOUNT` | the WRITE identity, for the performing step and the login proof straight after it (a posix proof opens a session through the runtime, which the read-only identity may not); trusts `main` alone | perform (recording) |
| `OKTA_API_PRIVATE_KEY`, `TF_VAR_KEY`, `TF_VAR_SECRET` | the Okta key and the OPA API pair, exported under the team's `TF_VAR_<team>_*` names | live, perform |
| `CSIS_CONFIG_IDENTITY` | the age identity that opens the tree's `ENC[age:...]` values, written to a file on the runner | live, perform |

The gate cannot tell a missing secret from an empty one (both read as
`''`), so it decides on the set: with none configured the job skips and
says so in its summary; with some configured, every missing or empty one
is named and the job fails. A `live` run can be green having run
nothing when a secret holds the empty string (a value read from a file
the checkout did not have); a job's conclusion is never proof that its
steps ran
([INCIDENTS.md](INCIDENTS.md#three-green-ci-jobs-ran-nothing)). A
federated identity trusts the OIDC claims of the repository it was made
for; admitting a configuration repository (both AWS roles' trust
policies, the GCP provider's attribute condition, the OPA workload
connection's claims) is the operator's act, and the starters'
CI_SETUP.md alone is enough to do it: a workload connection and role
named for the configuration repository, its probe green, the identity
lifecycle reconciling the CI policies to the new role, the nine secrets
set, its `live` job green with every step run, and its first performing
run on `main` green end to end with the login proof recorded `as:
workload`.

## 4. The operator's cycles

### Credentials contract

No plaintext credential ever enters the configuration tree, the emission
or meta-state. Everything arrives through the environment of the process
that runs the scripts, or as an `ENC[age:…]` value that only an identity
in that environment can open.

| Lifecycle / step | Needs | Variables or session |
| --- | --- | --- |
| identity: okta/okta provider (user lookups) | Okta API services app, key-based auth | `OKTA_API_CLIENT_ID`, `OKTA_API_SCOPES`, `OKTA_API_PRIVATE_KEY`, `OKTA_API_PRIVATE_KEY_ID` (or `OKTA_API_TOKEN`) |
| identity: okta/oktapam provider (OPA groups) and the gid shim | OPA team key pair | `TF_VAR_<team>_key`, `TF_VAR_<team>_secret`, the team name with non-alphanumerics → `_` (the live team is `nos_coastal_modeling_cloud_sandbox`); the shim also accepts `OKTAPAM_KEY`/`OKTAPAM_SECRET` |
| storage and instance roots (terraform), bakes (packer) on AWS; every terraform root's S3 state backend, GCE roots included | AWS | the profile the runtime names: `aws sso login --profile noaa`; or `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY`/`AWS_SESSION_TOKEN` |
| bakes and roots on GCE, the GCP state query | GCP Application Default Credentials, impersonated | one-time `gcloud auth application-default login --impersonate-service-account=csis-runner@<project>.iam.gserviceaccount.com` (needs Token Creator on the runner); no key files |
| bakes, roots and the state query on a docker runtime | the daemon, reached by the `docker` CLI; nothing else (state is `local`) | whatever the runtime's `host:` or `context:` names, else the caller's `DOCKER_HOST`; the system exports `DOCKER_HOST`/`DOCKER_CONTEXT` (and the TLS pair) into every tofu and packer process it runs, an `ENC[age:…]` host opened where the line runs. Reaching a daemon IS root on its host (section 5, Container hosts) |
| every configuration load | the age identity that opens `ENC[age:…]` values | `CSIS_CONFIG_IDENTITY`: the `AGE-SECRET-KEY-1…` string, an identity file, an identity file's content, or a directory of `*.age-identity` files |
| instance launch: identity enrollment | none by default: the identity root mints one enrollment token per project and the instance root reads it by sensitive remote-state reference | `TF_VAR_enrollment_token` is an explicit override and the fallback for identity plugins that mint no token; with neither, instances launch un-enrolled |

`OKTA_API_SCOPES` stays at the read scopes; DPoP stays off; the `*.manage`
scopes stay ungranted. `OKTA_ORG`, `OKTA_TEAM` and `OKTA_RESOURCE_GROUP`
are exported by `.envrc` and read by nothing; `TF_VAR_oktapam_key` /
`TF_VAR_oktapam_secret` match nothing (the code reads the team-specific
pair, with `OKTAPAM_KEY`/`OKTAPAM_SECRET` as its generic fallback).

Each checkout has a gitignored `.envrc` (never committed; the public-safe
scanner refuses the name). The system checkout's exports the Okta and
`TF_VAR_<team>_*` names, `CSIS_CONFIG_IDENTITY`, and the CI names
(`GCP_WORKLOAD_IDENTITY_PROVIDER`, `GCP_SERVICE_ACCOUNT`); the live
checkout's exports the Okta and
`TF_VAR_<team>_*` names. Whatever runs a configuration load needs
`CSIS_CONFIG_IDENTITY` in its environment: the recipe shell has no direnv,
so `source .envrc` in a subshell or set it inline. Because terraform runs
the decrypt program itself, `cs-image-system` must be on `PATH` and
`CSIS_CONFIG_IDENTITY` in the environment of whoever plans; `just` and
`uv run` provide the former, and a hand `tofu plan` in a generated root
needs both.

A GCE lifecycle needs a live AWS session as well: the GCE roots' state is
in S3.

An operator's live cycle, outside the recipes:

```sh
aws sso login --profile noaa                 # or export static credentials
gcloud auth application-default login --impersonate-service-account=csis-runner@<project>.iam.gserviceaccount.com
source .envrc                                # Okta/OPA credentials, CSIS_CONFIG_IDENTITY
just cli validate                            # exit 1 on any rule
just cloud-preflight                         # reality matches the records
just cli run --all --no-dry-run --commit
```

`just cli` is this checkout, a development install, so over a tree that
pins a release the last line is refused unless `CSIS_ALLOW_UNPINNED=1`
is in its environment ([`--commit`](#--commit)).

### Encrypted values

A value anywhere in the tree may be committed as
`ENC[age:<base64 of a standard age-encryption.org/v1 file>]`, encrypted to
every recipient in `cfg/_config.yml` `encryption.recipients` (age X25519
public keys, one per holder: a person or CI). **Any value decrypts at load**
with the identity in `CSIS_CONFIG_IDENTITY`, and a marked value with no
identity refuses at load, naming both the variable and the value's path;
an unmarked value passes through. Encryption is element-level, so a
roster is encrypted entry by entry, a diff shows which entry changed, and
one entry rotates alone. A decrypted value is a `str` with a repr that
hides it.

The rules -- where a marker may not stand (a mapping key, part of a
longer string, the keys read before the configuration loads), what
`EncryptedStr` fields exist, and the forms `CSIS_CONFIG_IDENTITY`
takes -- are [CONFIGURATION.md, section 13](CONFIGURATION.md#13-encrypted-values).
Each is a named refusal, and the check itself needs no identity. This
section is the operating side: how to encrypt, rotate, mask and
materialise.

Tools (no configuration load; no identity needed except to decrypt, to mask
and to materialize):

- `just cli encrypt <value>` (or `-` for stdin) prints one marker;
- `just cli encrypt --file F --field NAME…` encrypts fields in place,
  textually, comments preserved;
- `just cli decrypt <marker>` prints the plaintext for the operator, never
  for a script that logs; `decrypt --json` is the terraform `external`
  program;
- `just cli reencrypt [--dry-run]` rotates every value under the root to
  the CURRENT recipients after one is added or removed; nothing is
  written unless every value opens; a removed identity can no longer open
  the tree;
- `just cli decrypt --file F --field NAME…` writes those fields back in clear,
  in place, comments preserved -- the inverse of `encrypt --file`, for a value
  whose encryption bought nothing;
- `just cli materialize <dir>` writes the private mirror of a generated root
  and prints where — what every deferred command runs through, and what to
  read when debugging emitted code that carries ciphertext;
- [bin/gen_age.sh](../bin/gen_age.sh) makes a key pair, an identity and
  its recipient, in the format the `age` and `age-keygen` tools use;
- where the system is not installed, the `age` tool opens a value:
  `age -d -i <identity file>` on the marker's decoded base64.

Identities are never committed. Operators keep theirs under
`~/.config/cs-image-system/age/`; the CI identity is the
`CSIS_CONFIG_IDENTITY` repository secret; the live recipients are the
operators' identities and CI's. The frozen fixture ships its own TEST
identity so the suite needs nothing from the environment.

**In the emission, and at execution.** A decrypted value never reaches
`generated/` in clear. The emitted artifact — packer and terraform alike —
carries the SAME `ENC[age:…]` ciphertext the configuration carries, because
age is randomised and re-encrypting would move every emitted byte on every
run. `cs-image-system materialize` copies a root to `_private/<the same
relative path>` under the configuration root with every marker replaced by
its plaintext and prints where, and it is the one thing that makes the
mirror: a command list that must read plaintext at generation time (the
identity roots' plan) begins with an explicit `materialize .` step and
binds the commands after it to the mirror it made, and every line of a
committed runner script enters the mirror through `cd "$(cs-image-system
materialize . --root-dir "$CSIS_ROOT")"` before its command. The executor
adds no materialisation of its own around a command: a deferred command
runs where it was recorded, and what it needs in clear reaches it by
reference (below):

- the mirror is **never committed** — refused by path as a whole subtree,
  named in the emitted `.gitignore`, skipped by the scanner, and excluded from
  the run's `git add` by pathspec;
- it is **incremental**: materialising a root again (a hand-run script
  does it on every line) never removes what the mirror already holds, so
  `.terraform/` and the `tfplan` that `plan` wrote survive for `apply`;
- the only thing that ever travels back out is the provider lock file, which
  `init` writes where it runs and which the emission must carry; a plan, a
  state file and packer's manifest hold plaintext and stay in the mirror;
- it is left in place after a local run, so the operator can read what
  actually ran. CI removes it in a step of its own that runs even when the
  build failed.

Terraform's older by-reference path still stands for the okta roots: one
`data "external" "sensitive"` block per root, program
`cs-image-system decrypt --json`, wrapped as `local.sensitive[...]` with
`sensitive()`. The rule that a marker may not be embedded in a longer
string is a rule about the CONFIGURATION: a declared value is a whole
marker or clear. The EMISSION is different: a derived address carries
its marker inside the string (`avery.alpha@ENC[age:...]`)
and both the by-reference program and `materialize` substitute markers
wherever they stand in a text.

**What a green bake proves.** An image's `tests:` become `inline` lines in a
packer shell provisioner behind `set -e`, so each assertion must be able to
ABORT that script -- exiting nonzero is not enough. POSIX suppresses errexit
for a command inside an AND-OR list, so an assertion ending in `|| { ... }`
cannot fail a build however false it is: a `packages:` entry written
`rpm -q P || { ... dpkg -s P ... }` bakes green on a package the image
does not have, and the instance launched from that build then fails the
same check
([INCIDENTS.md](INCIDENTS.md#a-false-in-bake-assertion-could-not-stop-the-bake)).
Package assertions therefore test and `exit 1` for themselves, naming
the package on stderr. Because a failing assertion stops
the build, a build that EXISTS is one whose in-bake assertions passed, which
is what makes `tests: {assertions: N, in_bake: true}` in its lineage record
worth reading -- the number is the count that ran, and the record's existence
is the verdict.

**What the committed emission covers.** `generated/` describes the bakes a run
would DO, not every image declared: an image whose bake decision is `skip:
current` has no packer block in the emission at all, and gets one back when it
is next due. So the absence of an image under `generated/` is not drift, and
`config-drift` compares like with like because it regenerates from the same
declarations before diffing.

**Availability zones.** A subnet, a storage and an instance may declare
`availability_zone`, and `validate` refuses a set that is not compatible: more
than one distinct zone across an instance, its ZONAL storages (EBS, GCP
persistent disk — EFS, S3 and GCS are regional and constrain nothing) and its
runtime's subnet. An unset value constrains nothing, which is why the rule is
compatible rather than identical. Refused early because a zone forces
replacement: a runtime pointed at another zone does not fail to attach a
volume, it plans to DESTROY and recreate it. The plan gate catches that as an
unwhitelisted destroy, but only at apply time and naming the volume rather than
the reason. The live subnets and `mnt_data` declare their zones.
An EBS storage's own zone is what its module call carries, and a GCP
persistent disk's is the same: its own `availability_zone` wins over the
runtime's `zone` in the module call, the state query's lookup and the
archive script, and the runtime's `zone` is the fallback when the storage
declares none -- so declaring a zone pins the disk rather than decorating
the file.

**In the records.** A meta-state write says what it READ: a value
that came from a marker is recorded as that marker, so a record and the
configuration hold the same ciphertext and one `reencrypt` moves both (it
already walks every `*.yaml` under the root except `generated/`). A read opens
them again, so every recorded-vs-declared comparison is between plaintexts --
two markers for one value differ after a rotation, and comparing those would
report drift that is not there. The exception is a value public BY DECISION: a
username is written in clear, because the identity read-model's rosters are the
join key between a roster and an access grant and ciphertext there would defeat
the file's purpose. A record with no marker needs no identity to read.

**The guard does not guess.** The system knows every plaintext it opened, so
`validate` and every commit search `generated/` and `meta-state/` for those
exact strings (whole tokens, three characters or more) and refuse naming the
file and line. The shape rules remain the backstop for material that was never
a marker. A rotation is `reencrypt` plus regeneration.

**A derived value inherits its inputs' encryption**: an address
built from `default_user_email_template` carries a ciphertext assembled from
the pieces it was built from, so it reaches the emission as
`blake.bravo@ENC[age:…]` rather than in clear. Encrypting a first and last name
bought little while the address derived from them named the person and the
organisation both, so what is hidden is the address's DOMAIN: `email_domain` is
its own value on the user builder, the template reads
`"{{ user.name }}@{{ builder.email_domain }}"`, and one marker serves every
user. A username remains public by decision — it is the join key between a
roster and an access grant — so a value read only under `name`, `members` or
`admins` is emitted in clear.

### `just cloud-preflight`

The recipes of this section are a configuration repository's (the
release ships its Justfile; the reference configuration's operator runs
them from `../cs-image-system-testconfig`, whose `.envrc` points `CSIS`
at this checkout's venv while the system is developed).

`state query --strict` over both clouds. It refuses (exit 1) on hard
drift, on any drift class but `stale`, and on a session that expires
within `config.preflight.expected_run_minutes`. Every cycle step
(`cloud-bake`, `cloud-cycle`, `cloud-launch`, `cloud-decommission`)
depends on it, so a cycle never starts on a false belief or a lapsing
session. `just preflight` is the lighter form: the sessions, read from
the caches over the loaded configuration, which asks no cloud anything
(exit 2 when one is absent or expired; `--strict` exits 1 on one
expiring within the window), and the shared-word warning, which changes
no exit code, printed when two installed plugins register the same bare
words ([plugins that share bare words](#the-state-query)).

### The cloud change cycle

The `cloud-*` recipes build → verify → converge to what the configuration
declares, on ONE runtime, with every fact read from the configuration
(`runtime describe <rt>`: project and zone, ephemerality, retention, the
images baked there, the declared storages with their cloud names, the
instances). Every recipe wraps sanctioned commands only.

- `just cloud-cycle <rt>` is the whole cycle as ONE run of every
  lifecycle, scoped and applied to the runtime: storages converge, the
  bakes that changed run, ephemeral instances launch, verify and tear
  down, declared releases are made, retention disposes; then `cloud-empty`
  asserts the runtime holds nothing beyond its declared storages (no
  instances, no custom images, no other disks or buckets) and that the
  strict state query agrees. Runtime inventory is implemented on GCE.
- `just cloud-bake <rt>` bakes only what changed on the runtime; the
  storage and instance roots plan and gate only.
- `just cloud-launch <rt>` launches the runtime's instances alone
  (`--only none`: nothing re-bakes); an ephemeral instance launches,
  verifies and tears down in one sequence.
- `just cloud-verify <rt> <instance> [iap]` verifies a standing instance
- `just cloud-upgrade <rt> <instance> [to]` moves a durable instance to
  its image's next build: pin, replace, proof, release, names, record
  through the system; `iap` adds `gcloud compute ssh --tunnel-through-iap
  --command 'findmnt -n /mnt && id'` with the project and zone read from
  `runtime describe`.
- `just cloud-decommission <rt> <instance>` destroys a leftover standing
  instance through the gate (`--undeclare instance:<name>`) instead of
  re-verifying it; a dry run keeps the record. `just cloud-dispose-images
  <rt>` after it is the runtime's full teardown.
- `just cloud-relabel <rt> no` re-tags images whose tags disagree with
  lineage, and gives `csis_config` to standing storages and machines
  that lack it; `just cloud-dispose-images <rt>` disposes of
  every recorded image on the runtime through the recorded path.

Three rules of these recipes, each the kind of thing that is obvious
afterwards:

- **A dry launch plans nothing.** `just cloud-launch <rt> yes` (and the
  dry form of every `cloud-*` recipe) regenerates and lists the deferred
  commands; it never runs `tofu plan` against remote state, by design
  (`-backend=false`, no generation-time plan). What to read in the dry
  form is the command list itself -- a `gate-plan` line carrying
  `--allow-destroy module.instance_<name>` is a decommission or a
  replacement, one without it is a launch or an in-place change -- and
  the emission and records the dry run commits (the instance `.tf`, the
  pin, "would take alias `x`"). The plan is read in the REAL run: the
  runner logs tofu's plan summary, the gate's verdict and the apply
  summary, and the plan file stays in the root
  afterwards (`cd generated/<lifecycle>/<root> && tofu show tfplan`). The
  protection against a plan that does more than expected was never the
  dry run; it is the gate, which refuses any destroy nothing whitelisted.
- **An applying run commits the script it executed.** With `apply-check`
  and `tofu apply` lines in it, which a resting generation does not emit.
  `config-drift` ignores those lines, so CI does not fail on such a
  commit; `just record` after an applying run,
  before the push, is still the tidy habit (the committed script then
  describes a resting generation, and the run journal gets its closing
  entry).
- **Between a decommission and the relaunch, push `develop` only.** A push
  to `main` runs the `perform` job, whose "the runtime performs" step
  applies the instance root under the write role: with the instance
  decommissioned but still declared, CI would launch the new machine
  itself, draw the alias and write the names -- correct, but not the walk
  you were in the middle of. `main` takes the whole of a replacement at
  its end.

**On a docker runtime** the `cloud-*` recipes take the runtime's name
unchanged (`just cloud-launch docker-main`, `just cloud-upgrade docker-main
<instance>`), and the cycle is the same sequence with a container for a
machine: the bake commits an image into the daemon, the launch creates the
container, uploads the launch script into it and runs it once by `exec`, the
accounts are reconciled the same way, and `cloud-verify` reads the launch
marker, the mounts and the booted image by `exec`. There is no `iap` or
`ssm` form and no login proof; a person reaches a container with `docker
exec -it -u <user> <name> bash`. The leg that proves it from nothing to
nothing, on the local daemon, is `just test-docker-cycle` (a leg of
`just full-test`; the same cycle for the `standard-docker` starter as it
stands is in it). Builds that a recipe disposes of are removed from the
daemon's store with `docker image rm`, refused while a container uses them.

`just cloud-cycle gcloud-east1 yes` is the dry form of the GCE cycle (the
`empty` assertion is skipped in a dry run). Every real cycle run passes
`--locked` to the command: one tofu process at a time on a machine.

### GCE cost discipline

GCP is the operator's own money. A change that touches it is proven with
one live cycle and leaves nothing behind beyond the declared storages
(`cloud-empty` is the cycle's last word). A run that ends with a billable
GCP resource STANDING says so explicitly: what it is, its id, and what it
costs. Two configurations may share a project: everything the
system makes carries `csis_config`, so `cloud-empty` counts this
configuration's things alone and says how many of another's it left
alone (`empty: left alone on <rt>: 2 disks of configuration '<id>'`),
and the state query reads a disk or bucket of our name that is theirs as
absent for us, with a note naming whose it is. A thing with no id at all
(made by an older tree) is still ours to answer for, listed as
`(no csis_config)` until `cloud-relabel` gives it the id. Ephemeral resources torn down within the run are not durable and
need no such note. By decision exactly one released image stands on GCE
(a released build is kept); everything else baked on the ephemeral GCE
runtime is disposed by retention. A change is not tested on GCP unless it
is likely to break the GCE code path; then one live cycle, torn down.

### Other CLI commands

`just cli <command>` runs any CLI command against the live tree.

| Command | Does |
| --- | --- |
| `validate` | loads the tree and applies every rule -- unique names, every declared executable present at its path and within its version requirement, every foreign key resolving, every root's state location sound; generates nothing |
| `run … --migrate-state <root>` (repeatable, `--no-dry-run`) | MOVES that root's state to the backend it now resolves to: backup, copy, a clean plan at the new location, the move recorded ("Where state lives") |
| `state-migration begin\|finish\|backup --workspace <root> --run <id>` | the two steps of a migration, emitted into the root's runner by `--migrate-state`, and the state backup a runner takes before a pre-plan `state rm`; never a by-hand command |
| `prune-attachments --builder <group builder> --run <id>` | the identity runner's step between init and plan: membership attachments the declaration dropped and OPA no longer holds leave state after a backup; never a by-hand command |
| `generate` / `build-all` | aliases: every lifecycle without / with the apply step (`--base-only`: base-image alone) |
| `upgrade instance <name> [--to <build>]` | moves that instance's pin (default: the series head); the next `instance-image` plans `-replace` and the gate whitelists it |
| `upgrade image <name> [--to <base build>] [--runtime <rt>]` | moves an instance image's base pin (per runtime); the next `instance-image` bakes a new build; no instance moves |
| `release …` | marks a build released (above) |
| `dispose image …` | removes a recorded image (above) |
| `verify instance <name> [--expect-build] [--timeout] [--record-only]`, `verify assert <name>` | the runtime's verification; the closing check of the `teardown` policy |
| `unmount storage --instance --storage --mount-point [--workdir] [--confirm] [--timeout]` | the unmount receipt before a detach |
| `workload describe\|token\|probe`, `verify login` | the okta-opa plugin's commands, present only while it is installed (a plugin mounts commands through the `cs_image_system.commands` entry-point group): what CI's workload login needs, the token for an Actions run, the probe of the role's reach, and the login proof ("CI logs in" above) |
| `state query [--strict] [--json]`, `state import` | reality versus records; adopt foreign artifacts |
| `lineage restamp`, `lineage relabel` | the record side and the tag side of the fingerprint |
| `runtime describe <rt>`, `empty --runtime <rt>` | the configuration's facts; the end-of-cycle assertion |
| `preflight [--strict]` | the sessions, over the loaded tree (no cloud call), and a warning when two installed plugins share bare words |
| `validate [--online]` | every rule; `--online` first checks the runtimes' networking against their accounts and records `meta-state/runtime-facts.yaml` |
| `encrypt`, `decrypt`, `reencrypt`, `public-safe` | the value tools and the scanner |
| `test-mods` | the modification tests |
| `mask` | a `::add-mask::` line for every value the configuration carries encrypted, so a CI log never shows one; a configuration repository's `live` and `perform` jobs run it before anything prints |
| `materialize <source> [<destination>]` | copy a generated root into the private mirror (`_private/`), every ENC marker substituted with its plaintext, and print where it landed ("Encrypted values" above) |
| `init-config <destination> [--from <starter>] [--force] [--changes-since <dir> [--porcelain]]` | write a starter configuration repository from this release: an empty destination takes the whole starter (the YAML, the Justfile, the workflow, the hook, `.gitignore`, `tfmodules/` written from the installed plugins and stamped, `.csis-version`), an existing one only the parts the release owns, its module copies refreshed by their stamps (an edited copy is kept and named); `--force` overwrites a release-owned file that differs, never an edited module; `--changes-since` lists what this release changed against the previous release's starters (either layout) and writes nothing, a terraform module as one entry judged by its stamp (a copy nobody edited is safe to refresh, an edited one is `edited`); `--porcelain` prints it for a recipe, `<class> <path>` per line (`refresh`, `edited`, `added`), exit 0 when nothing is `edited`, 1 when something is, 2 when it cannot compare: `just take` reads it and refreshes by itself when nothing is `edited` |
| `bootstrap [--quiet] [--answers <file>] [--section <name>]...` | the one-time initialisation as terraform, from an interview, run in a configuration repository ("The bootstrap" above); loads no configuration |
| `config-drift` | is the committed emission current with the declarations? ("`config-drift` and `fixture-live`" above) |
| `runtime-unchanged <rt> [--ref <ref>]` | has that runtime's emission changed since the ref (default `HEAD`)? 0 unchanged, or only the vendor's newest image moved under a base not yet baked; 1 with the diff; 2 for an unknown runtime; CI's performing job asks it of each `GUARD_RUNTIME` |
| `workload describe [--env]`, `workload token`, `workload probe` | what CI's workload login needs from the configuration (the team's connection and role, the team, the API address; `--env` as shell exports); this Actions run's OIDC token presented to the team; the probe ("the workload probe" above) |
| `forget instance <name>` | drop a destroyed instance's pin and launch parameters when a decommission outside the gate left the records behind; refused (exit 2) while the instance is still declared |
| `identity-attributes [--probe] [--dry-run-apply] [--json]` | the identity attribute plan; writing is switched off (`--apply` exits 4) |
| `identity export-gids`, `gate-plan`, `apply-check` | programs the emission and the runner scripts call; no configuration load |

### The gid shim

The identity root publishes `output "group_gids"` (group → unix gid) for
`terraform_remote_state` consumers. The oktapam provider exposes no group
gid, so the root carries a `data "external"` block whose program is
`cs-image-system identity export-gids`; terraform runs it read-only at
plan and apply time with the credentials above. The shim reads each
group's server group (`<group>_user`) through the OPA Attributes API
(`GET /v1/teams/{team}/groups/{group}/attributes`, attribute `unix_gid`).
A group without the attribute fails the shim loudly, naming it. Consumers
never invent gids.

### Instance access and sizing

Instances launch in the runtime's private subnet with **no public IPs**
(the VPC has no internet gateway) and wear a root-created
`csis-instances` security group. The rest is configuration on the
runtime's `networking:` block; ids are never code literals:

```yaml
networking:
  ssh_ingress_security_group_ids: [sg-...]  # who may SSH in (the Okta gateway's SG);
                                            # SG-source only, never a CIDR of the shared networks
  addl_security_groups: [sg-...]            # existing groups every instance also wears
                                            # (the gateway relay requires OKTA-GATEWAY on the target); never modified
```

Per-instance sizing is `machine_type:` on the instance entry, with the
runtime default as the fallback (a 1 GB `t2.micro` is too small to keep
the SSM agent alive beside the package manager;
[INCIDENTS.md](INCIDENTS.md#a-1-gb-bake-host-starved-the-package-manager-and-the-ssm-agent)).
Launch user-data pins sftd's `AccessAddress` to the private IP and
resolves EBS devices by Nitro by-id names, because the legacy
`/dev/xvdX` never appears on a Nitro instance
([INCIDENTS.md](INCIDENTS.md#the-ebs-device-never-appeared-as-xvdf-on-a-nitro-instance)).
AWS sessions use SSM (`session_mechanism: ssm`;
the runtime's instance profile is operator wiring).

### IAP sessions on GCE (`session_mechanism: iap`)

The system generates **no IAM changes**, so IAP access is operator wiring:

- a firewall rule allowing `tcp:22` from IAP's range `35.235.240.0/20` on
  the instances' network:
  `gcloud compute firewall-rules create allow-iap-ssh --project <project>
  --network <network> --direction INGRESS --action ALLOW --rules tcp:22
  --source-ranges 35.235.240.0/20`;
- `roles/iap.tunnelResourceAccessor` for each operator's **own Google
  user** (the tunnel authenticates as the gcloud user, not the
  impersonated runner):
  `gcloud projects add-iam-policy-binding <project> --member="user:<address>"
  --role="roles/iap.tunnelResourceAccessor"`;
- the same role for the runner service account, because bakes on an IAP
  runtime tunnel too (`use_iap = true` on the googlecompute source) and
  packer runs as the impersonated runner; without it every bake times out
  "waiting for SSH".

The session: `gcloud compute ssh <instance> --project <project> --zone
<zone> --tunnel-through-iap`; `gcloud compute start-iap-tunnel <instance>
22 --local-host-port=localhost:2222 …` isolates the tunnel leg when
debugging. GCE images bake a runtime finalization step so the guest
agent's first-boot cleanup of the bake's ssh user cannot abort metadata
key provisioning. IAP sessions need an agent-loaded or passphrase-less
operator key: nothing in a run can prompt.

### Procedures

- **Move a root's state to another backend**: change its
  `state_configuration` (or its runtime's), then
  `just cli --no-dry-run run <lifecycle> --migrate-state <root>`; the
  guard refuses a plain run while resources stand in the root, and the
  operation backs the old state up, copies it and accepts only a clean plan
  ("Where state lives"). Nothing deployed: the binding moves on its own.
- **Upgrade an instance**: `just cli upgrade instance <name> [--to <build>]`
  (default: the series head in lineage), then run `instance-image` with
  the instance root allowed to apply. The plan carries `-replace` for that
  instance and the gate whitelists it. Nothing else moves.
- **Upgrade an instance image's base**: `just cli upgrade image <name>
  [--to <base build>]`, then run `instance-image` (a new build in the
  series); no instance moves until each is upgraded itself.
- **Decommission an instance**: remove it from `instances.yaml` (or
  `--undeclare instance:<name>` for one invocation) and run
  `instance-image` with the root allowed to apply. A recorded instance
  that is no longer declared is whitelisted at its root's gate
  (`--allow-destroy module.instance_<name>`), the plan carries exactly its
  destroy, and the after-apply hook forgets its launch parameters and pin.
  The runtime's root is still emitted when the LAST instance on it is
  undeclared, and a DRY run never forgets the record, so a decommission
  can be dry-run as often as needed. Storages are never touched by it.
- **Retire a storage**: detach it (remove it from every instance's
  `storages`, run), then set `state: archived` or `state: destroyed` and
  run `storage` with the root allowed to apply; or delete the entry and
  let the next storage run plan the undeclared destroy. A destroyed
  storage's tombstone stays in `storage-state.yaml`.
- **Stop managing a group**: keep the entry, add `unmanaged: true`; the
  identity runner removes it from state (`state rm`) and never destroys
  it. Removing a managed group's entry is a hard validation failure.
  The removal is the runner's pre-plan step's (`prune-attachments`), and
  it is decided by what the state holds when the step runs: whatever is
  still there under the group's module leaves, after a backup. Nothing
  made before the run changes that -- a dry run, a `just record`, an
  earlier run that failed -- and a tree whose release was once missed is
  healed by its next identity run. The decision is never made at
  generation from `meta-state/identity.yaml`, which every dry run
  rewrites: decided there, a real run after a dry run or a record would
  plan the DESTROY of the group, its project, its enrolment token and
  its policies, with only the gate in the way
  ([INCIDENTS.md](INCIDENTS.md#a-dry-run-spent-a-groups-release)).
- **Drop a membership**: remove the user from the group's `members` or
  `admins`. When OPA still holds the membership the plan shows the
  destroy of its attachment and the gate sees it. When OPA no longer
  holds it (the roster was conformed to OPA by hand, or the person was
  removed there first), the provider would ERROR on refresh (`user "x"
  is not present within group "g"`) instead of planning the destroy. So
  every identity runner carries a `prune-attachments` step between its
  `init` and its plan: it lists the state it is bound to, keeps every
  attachment the declaration still has, asks OPA about each one it
  dropped, and removes -- after a state backup -- only those OPA no
  longer holds. A silent or unreachable OPA removes nothing and the plan
  decides; a failed backup stops the runner before anything leaves
  state. The run log names each attachment and why. The generation-time
  plan of the group root is a preview that does not refresh
  (`-refresh=false`), so it never trips on such an entry; the runner's
  plan is the one the gate reads.
- **Rotate the admin key**: add the new public key to
  `config.admin_public_keys` (or the base image's override), run
  `base-image` then `instance-image` (new builds), `upgrade instance` for
  every instance that should move, run `instance-image` with the apply
  allowed, then remove the old key and repeat.
- **Emergency revocation**: out of band through the runtime's session
  mechanism (SSM on AWS, IAP on GCE); revoke only, then reconcile with the
  rotation above.
- **Adopt out-of-band group membership**: mirror the live members and
  admins into the group declaration and `users.yaml`, regenerate, then
  `tofu import` each live attachment before any apply. The
  `oktapam_user_group_attachment` import id is `<group>|<username>` (a
  `/` separator is rejected). The plan must then read "No changes"; run
  `identity` with `apply_identity: true` for the gated no-op apply and
  the records. Never let a plan *create* an attachment that already
  exists.
- **Adopt a foreign image or storage**: `just cli state import`
  (meta-state only); importing into tofu state is a hand step.
- **After a fingerprint-recipe change**: `just cli --no-dry-run lineage
  restamp --runtime <rt> --commit`, made by the pinned release (it is
  held to `.csis-version` as a recording is; [`--commit`](#--commit)).
- **Release by hand**: `just cli release <image> [--build <id>] --model
  <m>`; on an ephemeral runtime declare `release: {model: <m>}` on the
  image instead, so the run releases the verified head before retention.

## 5. Rules

Each rule states its reason. They hold everywhere; a change that needs an
exception is a decision to record, not a bypass.

### Identity

- Never destroy OPA groups (server gids) or users (uids); membership
  removals only by explicit decision. Identity is human-owned; the system
  owns access.
- Users are looked up, not created by the system; a person makes them in
  the Okta admin console.
- Removing a managed group's entry is a validation failure; `unmanaged:
  true` removes it from state without destroying it.
- DPoP stays OFF on the Okta API services app: the okta/okta provider
  does not support it.
- The `*.manage` Okta scopes stay ungranted; `OKTA_API_SCOPES` holds the
  read scopes. The design is read-only against Okta.
- Discovery before any OPA reconciliation enumerates security policies
  and group memberships, not only groups, users and resource groups (the
  state query does memberships, and each managed group's resource group
  and policies against the module; other policies are enumerated by
  hand).
- Never let a plan create an attachment that already exists; import it
  first.
- Attribute writes on identities stay disabled until the stakeholder
  decides otherwise.
- The CI login policy (`<group>_v1_security_policy_ci`) is the
  system's and is rewritten from the user policy on every identity apply;
  edit the module's rule, never the copy. The workload connection and role
  it names are the operator's and are never written by the system.
- **POSIX groups and accounts.** Every user's and group's id is one
  recorded id, the same on every machine and never moved once recorded
  (storage is owned by number): a posix group's `gid:` or a posix user's
  `uid:` when declared, an external namesake's id when an external
  identity holds the name, else one drawn from the builder's `id_pool`
  ([Ids are recorded once](#ids-are-recorded-once)). `validate` refuses
  one name with two ids, two names with one id, an id below 1024, an id
  once held taken by another name, overlapping pools, and a posix
  group's member with no posix account.
- The accounts script never deletes an account or a group. It adopts
  what stands equal, stops (exit 3, both ids named) on what stands
  different, and rewrites only what it owns: a managed group's member
  list, the files under `/etc/csis/`, its
  `/etc/sudoers.d/60-csis-<group>`.
- Every `okta-tf` group builder writes `posix:` -- a posix group
  builder, or `none`. With a delegate, each applying instance run makes
  the groups exist on their running machines with OPA's gid and installs
  the login hook; a machine that is off waits for a run that finds it
  running. With `none`, `validate` and the state query note what stays
  off the machines.
- Membership beside Okta is applied at LOGIN (the PAM hook), never only
  at apply: OPA's agent makes each account at a login and `userdel`
  drops its groups. A member added to the YAML joins at their next login
  after the next applying run. One removed leaves the list: the next
  applying run takes them out of the group if their account stands then,
  and the hook never adds them again (the hook itself only ever adds).
- A posix group's login proof logs in as its proof user over ssh through
  the runtime's session tunnel (SSM's `AWS-StartSSHSession`, IAP on
  GCE): no public address is ever needed. The proof key
  (`CSIS_PROOF_SSH_KEY`) is made for the proof user alone and is a CI
  secret; rotating it is a new key pair, the public half in
  `public_keys:` and an applying run.

### Applies

- An apply is the gated apply of a fresh plan file: explicit go (the
  `apply_*` flag or `--apply-runtime`), `rm -f tfplan`, `plan -out`,
  `gate-plan`, `apply-check`, `apply tfplan`. A hand apply against the
  identity state additionally takes a same-day backup of the S3 state
  first, because those resources are never recreated -- and a runner
  takes the same backup itself before any `state rm` it decided on
  (an unmanaged group's module, a pruned attachment):
  `_private/state-backups/<workspace>.backup-<run>.tfstate` under the
  configuration root, never committed, outside every directory a run
  wipes. The step refuses, and the runner stops before anything leaves
  state, when the root it runs from is not initialised or its location
  holds no state.
- Nothing irreversible happens by default: dry run is the default, and a
  runner script generated under one flag never applies under another.
- Only operation-driven destroys are whitelisted; every other destroy
  fails the gate.
- The run scripts are the record: reality changes only through them, and
  nothing deletes a recorded resource by hand. A script of an unrequested
  lifecycle is never executed.
- A recorder never claims reality no apply produced; `state import` is the
  one exception.
- A released build is kept; only an explicit `dispose image <id>` removes
  it.
- Declared storages are never destroyed by retention or by a change
  cycle; a storage leaves only when its declaration does.
- One tofu process at a time on a machine, by construction: the shared
  `TF_PLUGIN_CACHE_DIR` is not safe under concurrent `init`, and two runs
  would race on the same roots and records. The recipes that may execute
  the roots hold `.tofu-plugin-cache/.lock` (`cs-image-system --locked`)
  and a second one refuses; the suite never shares the cache.

### Network

- Never modify existing network configuration: existing security groups,
  subnets and routes are untouchable. Creating NEW security groups is
  fine; instances may wear existing groups by configuration.
- Never open ingress to the shared networks' address space. SSH ingress
  is granted by security-group reference only
  (`ssh_ingress_security_group_ids`).
- Instances launch in the private subnet with no public IPs; sftd
  advertises the private address because the VPC has no internet gateway.
- Environment-specific identifiers (security-group ids, subnet ids,
  machine types, projects, zones) are configuration, never code literals;
  test stubs accept any configured value. Recipes read facts from
  `runtime describe`, never hardcode them.
- The system generates no IAM changes; IAP, SSM and impersonation are
  operator wiring.

### Secrets and publicness

- Both repositories are public by design. No plaintext credential, plan,
  state, tfvars, `.envrc` or key material is ever committed; the scanner
  refuses them by name and by shape, and a `--commit` run excludes them
  by pathspec.
- Never print key material; the NAMES of secrets and variables are fine
  and required in documentation.
- Allow a value by decision, with its reason, in `public_safe.allow`;
  never by bypassing the hook.
- Identities are never committed; each holder keeps their own, and CI's is
  a repository secret. A removed recipient is followed by `reencrypt`.
- A derived email is public by construction; an address that must not be
  public is declared encrypted.

### Configuration and tests

- The frozen fixture is test-owned: never applied, never committed into by
  a run, never carrying meta-state, never holding a real person. The live
  tree is never read by a test.
- The live configuration carries no overlays; a transient declaration is
  a test device or an invocation flag.
- `just test` is the acceptance bar and every check in it blocks; a
  looser target is not the bar. `just full-test` precedes "done". A
  release until 1.0 is gated by the lighter check (`just test` and the
  quickstart page's own commands) and runs the full proof when asked
  with `--full`; before it starts it says when what it carries probably
  needs that ([Releasing until 1.0](#releasing-until-10)).
- A moved golden is read and justified, never accepted.
- Work goes through the Justfile, not the underlying tools; a missing
  check gets a recipe.
- One feature branch per piece of work, squash-merged into `develop`, the
  branch kept and pushed. Never commit to `develop` or `main` directly;
  never force-push a shared branch. Three recipes push, and only what
  each names: `just release` (the release branch with its tag, then
  `develop`; `just release-take` runs it, and `just release-finish`
  pushes the same refs to finish an ending that failed), `just take` in a configuration repository (the before-tag,
  `develop`, and `main` when told), and `just publish-starters` from the
  Publish workflow (the template repositories). A configuration
  repository's CI pushes too: its `perform` job, the records it commits,
  to `main`. Nothing else in the tooling pushes: any other push is the
  operator's act.
- A change that touches the live configuration commits and pushes that
  repository's `develop` as part of the work.

### Container hosts

- **Whoever can reach a docker daemon is root on its host.** Docker's API
  has no narrower grant: a client that may start a container may mount the
  host's filesystem into it. The system does not hide this and cannot
  soften it. A host that holds nothing else is the sensible one; a key
  that reaches it (CI's included) is as sensitive as root there.
- A daemon's address is never in a `.tf` or in a committed script as a
  plain value when it is private: write the `host:` as an `ENC[age:…]`
  marker and the runner scripts carry a `decrypt` call instead. TLS
  material is a path (`tls_cert_path`), never a value in the YAML.
- The system never installs, patches or configures a daemon, and never
  creates or changes a docker network: a network is referenced by name.
- The power state is the operator's here too (see "The power state belongs
  to the operator"): nothing starts a stopped container but a verification
  that needs it, and it stops it again.
- No privileged container, no init system and no sshd are built. An image
  that adds an sshd or systemd is outside the supported shape.
- On a host with several engines (OrbStack, Docker Desktop, a Podman
  machine) the `docker` command follows its active context while the
  tofu docker provider and packer read `DOCKER_HOST` and otherwise take
  `/var/run/docker.sock`, which may point at an engine that is not
  running. The docker legs of `just full-test` (`test-docker-bake`,
  `test-docker-cycle`) therefore run with `DOCKER_HOST` set to the
  active context's endpoint (`just docker-host` prints it; a
  `DOCKER_HOST` already in the shell wins), so every tool reaches the
  daemon `docker` itself uses. A tree that must name a daemon names it
  in the runtime's `host:` or `context:`.
- CI reaches a host over ssh with a key kept as a repository secret
  (CI_SETUP.md 3.4a), or it does not, in which case the runtime is named
  in `GUARD_RUNTIME` and CI never bakes on it. Without the key a job uses
  its own runner's daemon, which is gone when the job ends, so the
  workflow's `perform` job refuses to record without it.

### Podman as the daemon

Podman's API service is a daemon the docker runtime supports, by
decision: any daemon that speaks the Docker Engine API, proved rather
than keyed. This is how it was proved, so the proof can be repeated.

**The host.** Podman 5.8.2 rootless on AlmaLinux 10, as a Linux machine in
OrbStack on an Intel macOS host (`podman machine` was not used: it adds
a VM layer and Homebrew has no prebuilt Podman for that machine). In the
machine:

```sh
orb create alma:10 podman-host           # on the host
orb -m podman-host bash -c '
  sudo dnf -y install podman podman-docker
  systemctl --user enable --now podman.socket     # /run/user/<uid>/podman/podman.sock
  sudo usermod --add-subuids 100000-165535 --add-subgids 100000-165535 "$(id -un)"
  podman system migrate'
```

**The address.** The `docker` CLI on the host reaches the socket over ssh, the
same transport the starter's workflow uses for a team's host (OrbStack's
machines answer `ssh <machine>@orb`):

```sh
export CSIS_PODMAN_HOST=ssh://podman-host@orb
DOCKER_HOST=$CSIS_PODMAN_HOST docker version     # Server: ... Podman Engine, 5.8.2
just test-podman-cycle                           # about 10 minutes
```

**What it ran.** The cycle of `test-docker-cycle` (two bakes, a volume, two
containers on it, the launch script by `exec`, the accounts, the
verification, the strict state query, one container stopped and left stopped,
started, an upgrade to a second generation, both decommissioned, the volume
destroyed, the builds disposed) and the `standard-docker` starter as it stands,
both against Podman, 572 seconds, both passed. The leg refuses to pass on a
daemon that does not say it is Podman.

**What differed.**

- **Subordinate ids.** A rootless Podman user needs `/etc/subuid` and
  `/etc/subgid` ranges (the `usermod` line above), or the first image pull
  fails with `insufficient UIDs or GIDs available in user namespace`. This
  is the host's setup, not the system's.
- **The registry Podman implies.** Podman's API reports an unqualified
  repository `csis/x:tag` as `docker.io/csis/x:tag` in `RepoTags`, where
  Docker keeps it as written, so the runtime compares repositories through
  `same_repository`, which accepts `docker.io/`, `index.docker.io/` and
  `localhost/` in front of its own; otherwise the movable tags that carry
  the lineage facts (the parent bound after a bake, a release) would be
  read as absent
  ([INCIDENTS.md](INCIDENTS.md#podman-spelled-the-tags-with-a-registry-the-system-did-not-expect)).
  A unit test holds it.
- **Nothing else.** The compatibility API answered at version 1.44 to a
  client of 1.56 (downgraded), and `must_run = false`, the restart policy,
  `--init`, the labels, the volume mount and `exec` behaved as on Docker.

**Podman Desktop on macOS.** The second proof is the daemon a developer
on macOS meets: Podman Desktop's own `podman machine`, a VM with a socket
of its own, running beside OrbStack on the same host.

- **What Desktop installs.** Podman Desktop 1.29 or later bundles Podman and
  puts it at `/opt/podman/bin/podman`, which is not on `PATH`. It makes the
  machine itself, with the Podman it bundles (5.8.9 there): one machine,
  `podman-machine-default`, 2 CPUs, 1.9 GB of memory, a 10 GB disk, and
  **rootful** (the Linux proof above was rootless). Desktop does not mark a
  machine it makes as the default one in `podman machine list`.
- **Coexistence with OrbStack.** Nothing was changed on the host's side and
  nothing needs to be. A bare `docker` keeps answering from OrbStack,
  because `/var/run/docker.sock` still points at it and `podman-mac-helper`
  is not installed (it would take that socket from OrbStack; do not install
  it, and leave Desktop's docker-compatibility option off). Desktop adds a
  docker context named `podman` and leaves the current context alone. Podman
  is reached only by its own socket, which `podman machine inspect` reports
  (a path under the temporary folder; a stable symlink to it sits at
  `~/.local/share/containers/podman/machine/podman.sock`).
- **The leg.** `just test-podman-desktop-cycle` runs `scripts/podman-machine-host`,
  which names the machine (the only one, the default of several, or the one in
  `CSIS_PODMAN_MACHINE`) and prints its socket as a `unix://` URL, then runs
  `just test-podman-cycle` with `CSIS_PODMAN_HOST` set to it. So
  `test-podman-cycle` stays the one knob for any other host. The leg never
  creates, starts or stops the machine, because the power state is the
  operator's: with no `podman`, no machine, a stopped machine, or several with
  no default it FAILS with the reason. It still refuses a daemon that does
  not say it is Podman, and a bare `docker` is never aimed at the machine.
- **Where the two legs run.** In no gate: neither `full-test` nor a
  release runs them (decision D1 of specification 003). `just
  test-podman` runs both through the leg runner, with `full-test`'s
  verdict and exclusions: each leg's Podman is a prerequisite asked
  before the first leg, `podman-service` (`CSIS_PODMAN_HOST` set) and
  `podman-desktop` (a running machine `scripts/podman-machine-host`
  finds), and one that is not there fails its leg unless excluded by
  name, `just test-podman without=podman-service` on your local machine
  with Podman Desktop alone, say. The last line is the verdict:
  `test-podman: passed (2 legs ran)`, `passed WITH EXCLUSIONS (...)`, or
  `FAILED (...)`.
- **What it ran.** The same two legs as above, with OrbStack running, against
  the rootful Desktop machine: the docker cycle and the `standard-docker`
  starter, 384 seconds, both passed.
- **What differed.** Nothing. No code changed. A rootful machine needs no
  subordinate ids, and the registry Podman implies in `RepoTags` was already
  handled. OrbStack's image and container counts were the same before and
  after; the machine kept two cached base images (`almalinux:10`,
  `debian:12`), which are the legs' pulls and cost 315 MB of the 10 GB disk.
- **Limits.** The machine is small: a bake that pulls a large base image or
  several of them would need `podman machine stop` and then `podman machine
  set --memory 4096 --disk-size 20` (a disk grows and never shrinks); the
  operator does that, not the leg. Podman 6 dropped Intel Macs, so an
  Intel macOS host runs the Podman 5.8 that the installer bundles,
  supported until the second week of June 2027 ([the Podman Desktop
  team's note](https://podman-desktop.io/blog/intel-mac-podman-6-transition)).
  After that date this leg is retired from Intel hosts and the standing
  proof is the Linux host above. Apple silicon (Podman 6) is untested: no
  such machine was available.

**Not proved.** A rootless Podman machine on macOS; a `tcp://` or TLS address;
a Podman host that is not systemd's. A durable Podman host needs `loginctl
enable-linger <user>` as root so the user's socket outlives its login session;
OrbStack's machine kept it up without (the command was refused there), and a
real host should not rely on that.

### Cost

- GCP is the operator's own money: a change is proven on it only when it
  is likely to break the GCE path, with one cycle that leaves nothing
  standing beyond the declared storages and the one released image; any
  billable resource left standing is reported with its id and cost.

## 6. Where things are

| Document | Holds |
| --- | --- |
| [README.md](../README.md) | the entry point: the Justfile contract and the layout |
| [DESCRIPTION.md](DESCRIPTION.md) | what the system does: the estate, the pipeline, the posture |
| [GOALS.md](../GOALS.md) | what the system is for: its founding requirements, the operator's own text, changed only by the operator; how far each stands is [DESIGN.md](DESIGN.md) §1 |
| [GOLDEN.md](../GOLDEN.md) | the golden fixture: what it is, how it is produced and enforced |
| [CONFIGURATION.md](CONFIGURATION.md) | the configuration reference: every key of the YAML tree |
| [PLUGINS.md](PLUGINS.md) | the index of the package READMEs under `packages/` |
| [packages/contract/README.md](../packages/contract/README.md) | the plugin contract: what a plugin is written against, and how to write one |
| [PARITY.md](PARITY.md) | how the documentation and the system can diverge, and the check for each |
| [DESIGN.md](DESIGN.md) | the design record |
| [CHANGES.md](CHANGES.md) | the stage index: one row per landed stage and per release, newest first, with the anchor the other pages point at |
| [INCIDENTS.md](INCIDENTS.md) | every incident, newest first: symptom, cause, what the system does now, date |
| [GLOSSARY.md](GLOSSARY.md) | the house words, each defined once in a paragraph that links to the page owning the concept; it defines, it never rules |
| [history/](../ATTIC/history/) | frozen: the findings ledger, the GCP readiness study and the live-proof overlays; evidence, not documentation |
| [tests/fixtures/config/README.md](../tests/fixtures/config/README.md) | the frozen fixture |
| [Justfile](../Justfile) | every recipe, with its comment |
| [.github/workflows/ci.yml](../.github/workflows/ci.yml) | the CI workflow |
| [.githooks/pre-commit](../.githooks/pre-commit) | the public-safe hook |
| `cs-image-system-testconfig` (beside this repository) | the live configuration, its `meta-state/` and committed `generated/` |
| `cs-image-system-3-archive`, `cs-image-system-testconfig-archive` (GitHub, private, archived) | every commit either repository made before it was published, including the kept feature branches and the records that are frozen here under `history/`. Read-only. Nothing from them ever reaches a public remote. |
