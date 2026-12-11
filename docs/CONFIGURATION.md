# Configuration reference

This document describes a cs-image-system configuration tree: every file,
every resource type, every field. The models in
[`packages/base/src/cs_image_system/base/models/`](../packages/base/src/cs_image_system/base/models/)
and the plugins' `*_models.py` files are the source of truth; the frozen
fixture under [`tests/fixtures/config/`](../tests/fixtures/config/) supplies
every example of this repository's plugins. Its people are synthetic
personas on example domains.

The Google Cloud family (the `gcloud` runtime, its `tofu-gce` and
`tf-gcp-*` builders and the `gcs` state backend) is released from its own
repository,
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud),
and installed with the system's `[gcloud]` extra. This repository's
fixture declares none of it. The fields of its runtime and its state
backend have their one reference in
[that repository's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/docs/CONFIGURATION.md), which
sections 4.4 and 10 below link; its builders' fields are rows of this
document's shared tables (8.1, 8.2). An example below that declares a
GCE runtime, builder, instance or storage is a tree that installs the
Google Cloud family, as its own fixture
([`tests/fixture/`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture)) declares it, and says so where it appears.

Every model is a pydantic dataclass with one shared configuration
([`model_config.py`](../packages/contract/src/cs_image_system/contract/model_config.py)):

- an **unknown key is an error** (`extra="forbid"`), naming the field path;
- **numbers become strings** where a string is declared
  (`family_version: 11` reads as `"11"`, an unquoted account id likewise);
- a key with **no value** where a list, set or mapping is declared reads as
  the empty collection (`members:` alone is an empty set).

In the tables below, `type` is the YAML key; the Python field is `type_`.
"Required" means the load refuses an entry without it.

## 1. The tree

A configuration root is the directory named by `--root-dir` (default: the
current directory). The Justfile drives the live tree named by
`CSIS_CONFIG_ROOT`; the tests own the fixture.

| Path | Read by | Contents |
| --- | --- | --- |
| `cfg/` | every load | the global settings and every **builder** (`*.yml` / `*.yaml` directly in `cfg/`, not subdirectories) |
| `groups/` | every load, recursively | `users:` and `groups:` lists (both keys, any file) |
| `storages/` | every load, recursively | `storages:` lists |
| `images/` | every load, recursively | `images:` lists |
| `instances/` | every load, recursively | `instances:` lists |
| `base_images/` | nobody | the `base_images` kind is registered as base-only and is **not read**; base images are the OS builders in `cfg/os-builders.yml` |
| `overlays/` | nobody, unless named | transient declaration files (section 12) |
| playbooks, scripts | the bake | referenced by relative path from the root (`setup_dask.yml`, `mod_image.sh`, `playbooks/…`) |
| `generated/` | written by a run | see below |
| `meta-state/` | written by a run | see below |
| `.age-identity`, `.age-recipient` | the fixture only | its committed TEST identity and public key |

### 1.1 Load order

1. **`cfg/`**: every YAML file is loaded and merged into one document. A
   list-valued key (`executables`, `runtime_builders`, …) is concatenated
   across files; a scalar or mapping key keeps the last file's value. Names
   must be unique within a list; a `name` or `type` containing `{{` is
   refused.
2. **Templating**: the merged document is rendered with Jinja. Available
   scopes: `ENV` (the process environment, `{{ ENV.USER }}` or
   `{{ ENV['X'] }}`), `execution.timestamp` (the run start formatted with
   `dateformat`), `execution.date`, `execution.dateformat`, and `this`
   (the entry being rendered, e.g. `{{ this.region }}`,
   `{{ this.parent.family }}` inside a runtime entry of an OS builder).
3. **Global settings**: the keys that are not builder collections structure
   into `IAConfig` (section 2).
4. **Image sources** (`image_sources`, section 5a): the tree's layer of
   the vendor-image catalog, read before any builder so an OS builder's
   type can be defaulted from what its family is.
5. **Builders**, in this order: `runtime_builders`, `state_backends`,
   `group_builders`, `user_builders`, `os_builders`, `mod_builders`,
   `storage_builders`, `image_builders`, `instance_builders`. Every entry
   needs `name` and `type`. Foreign keys (`runtime`, `state_configuration`,
   `image_builder`, `executable`, …) are resolved after all builders exist,
   so order within `cfg/` does not matter.
6. **Collections**, in this order: users, groups (both from `groups/`),
   storages, images, instances. Users are read before groups so every
   member can be checked. Overlays and `--undeclare` are applied to each
   collection before its items structure (section 12).

### 1.2 `type`, aliases and `is_default`

- On a **builder**, `type` names the plugin model that structures the entry
  (`aws`, `packer`, `tf-aws-efs`, `okta-tf-ro`, `s3`, …). Every
  registration also has a **qualified form**,
  `<namespace>/<name>`, where the namespace is the plugin's: its
  distribution name with `cs-image-system-` and `-plugin` dropped
  (`aws-runtime/aws`, `aws-tofu-ebs-instance/tofu`, `packer/packer`), or the
  namespace the plugin declares. A bare word is enough while one class
  answers to it, whatever plugins carry it; when two installed plugins
  register *different* classes under one word, `validate` refuses the
  bare word with one line naming both qualified forms, and the entry
  writes the one it means:

  ```yaml
  instance_builders:
    - name: ebs-instances
      type: aws-tofu-ebs-instance/tofu   # the AWS root's `tofu`, not another plugin's
  ```

  Either form is one declaration: what a run emits and records holds
  the builder's registered word, the bare word while one class answers
  to it (the qualified word where two do), so a tree written either way
  emits the same files and records. A state backend's root says the
  word OpenTofu reads (`backend "s3"`), never the configuration's. A
  runtime keeps the word as written, and reads the same image sources
  either way (5a). The written word stays in the configuration file. The
  reasoning is in [the stage index](CHANGES.md#s131) and specifications
  006 and 009.
- On a **collection item**, `type` names the builder that owns it, by the
  builder's `name` or one of its `aliases` (`type: pckr-ebs-ans`,
  `type: some-other-builder`). Inside `modifications:` and `storages:` the
  item's `type` likewise names a mod builder or a storage builder.
- `type: default`, or an omitted `type` where the field has a default,
  resolves to the builder marked `is_default: true` in that class of
  builder. At most one entry per class may be the default; the load refuses
  a second. The same rule serves `runtime: default`, `image_builder:
  default`, `state_configuration: default`.
- `aliases:` is a list of extra names an entry answers to (a state
  backend's aliases are the exception: `state_configuration` resolves
  registration names only, and an alias there is refused by `validate` as
  not declared). Aliases must be
  unique within the class; `/` and `\` are refused.
- **Reserved words.** `default`, `self`, `none`, the empty string and a
  YAML null mean "not set" wherever a value is read, so nothing may be
  NAMED after one: no `name:`, at any depth of any file, and no entry of
  any `aliases:` list, in any case or with surrounding space (`Default`,
  ` none `). The load refuses the tree where the file is read, naming the
  file, the entry and the word, before anything is built. A reference
  written `none` is refused too, at `validate`: unlike `default` it is not
  a field's default, so it names nothing (leave the field out, or write
  `default`, for the default). A field that gives `none` a meaning of its
  own says so where it is described: `update: {policy: none}` (5.2) and
  `--only none` on the command line. A value with a fallback (a machine
  type, a network, an ssh user) written `none` takes the fallback.
- Names are normalized: trimmed, lower-cased, spaces and colons replaced by
  `_`. The original spelling survives as the display name and is what an
  output artifact is named from.

### 1.3 What a run writes

`generated/` (the `generation_directory`) holds, per lifecycle, a
directory with its runner script and one sub-directory per builder that
emitted something:

```text
generated/
  .gitignore                     # the merged gitignore (section 2)
  final_execution.sh
  identity/   run-identity.sh   <group builder>/  <user builder>/  attributes-plan.json (when attributes are declared)
  storage/    run-storage.sh    <storage builder>/ ...
  base-image/ run-base-image.sh <image builder>/ ...
  instance-image/ run-instance-image.sh <image builder>/ ... <instance builder>/ ...
  release/    run-release.sh    releases.yaml
  retention/
  run-summary.json  state-report.json
```

`meta-state/` is the committed record of what the system knows: the
identity and storage read-models, the storage transitions, lineage, pins,
launch parameters, run summaries, verification verdicts, image and mod
test results, releases, state locations, instance generations, login
proofs, the alias pool, every user's and group's recorded id
(`ids.yaml`) and the server registry the POSIX group builder keeps
(`servers.yaml`), one file each. The file-by-file table is in
[OPERATIONS.md](OPERATIONS.md#meta-state-config-rootmeta-state).

## 2. `cfg/_config.yml`

Model: `IAConfig`
([`ia_config.py`](../packages/base/src/cs_image_system/base/models/ia_config.py)).
The builder collections listed in 1.1 are also accepted at the top level of
any `cfg/` file; they are documented in their own sections.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `id` | str | required | the configuration's identifier |
| `generation_directory` | str | `generated` | where a run writes, relative to the root |
| `dateformat` | str | `%Y%m%d_%H%M%S` | `strftime` format of `execution.timestamp` (used in generated image names); read as raw text before the model loads. One field, one default: the model's default and the fallback the run uses are the same `DEFAULT_DATEFORMAT`, so a tree that declares nothing gets the same output names as one that declares this value |
| `gitignore` | list[str] | `[]` | entries appended to the built-in list (`target/`, `.terraform/`, `terraform.tfstate`, `terraform.tfstate.backup`, `!.terraform.lock.hcl`) and written to `generated/.gitignore`; duplicates keep their last position |
| `sleep_before_finalization` | int | `1` | read, then ignored: finalization waits for nothing. A real (`--no-dry-run`) run with a non-zero value logs `sleep_before_finalization=<n> is ignored: finalization never waits on a terminal (DESIGN §3G)`; a dry run says nothing. Kept, with this behaviour, by decision: a tree that declares it keeps loading |
| `encryption` | mapping | `{recipients: []}` | see 2.1 |
| `public_safe` | mapping | `{allow: []}` | see 2.2 |
| `config` | mapping | `{}` | the global settings the run reads; see 2.3 |
| `executables` | list | `[]` | section 3 (usually in its own file) |
| `working_directory` | str | `./workdir` | accepted; the CLI's `--root-dir` (or the current directory) is the working directory, so this value is not used |
| `last_updated` | -- | -- | **refused**: an unknown key at load; remove it from a tree that carries it ([when this changed](CHANGES.md#s63)) |

### 2.1 `encryption`

`EncryptionConfig`
([`encryption_config.py`](../packages/base/src/cs_image_system/base/models/encryption_config.py)).

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `recipients` | list[str] | `[]` | age X25519 public keys (`age1…`), one per holder. Every `ENC[age:…]` value in the tree is encrypted to all of them. `encrypt` and `reencrypt` read this list as text, without loading the tree. |

### 2.2 `public_safe`

`PublicSafeConfig`
([`public_safe_config.py`](../packages/base/src/cs_image_system/base/models/public_safe_config.py)).

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `allow` | list[str] | `[]` | what the public-safe scanner lets through, by decision. A plain entry is a **case-insensitive substring**: a finding whose text contains it is allowed (an address domain, a service-account address). `path:<glob>` accepts a **file whole**, matched against the relative path and the basename. |

### 2.3 `config` keys the code reads

Any key is accepted under `config:` except seventeen: `self`, `this`,
`same`, `runtime`, `os`, `default`, `defaults`, `any`, `anything`,
`none`, `null`, the empty string, `timestamp`, `date`, `datetime`,
`config` and `configuration`, in any case. The load refuses one where the
file is read, naming the file and the key (the guard
`INVALID_CONFIG_KEYS`). Avoid, too, a key named
after a mapping method (`items`, `keys`, `values`, `get`, `update`,
`copy`, `pop`): it is accepted, but `{{ config.items }}` in the string
stage renders the method, not your value, and says nothing. Of the rest,
these are the ones the system reads.
Everything else is carried on the context for plugins (it is not a
template scope: `{{ config.x }}` does not resolve in model fields).

| Key | Type | Default | Meaning |
| --- | --- | --- | --- |
| `apply_identity` | bool or list[str] | `false` | let the identity roots apply |
| `apply_storage` | bool or list[str] | `false` | let the storage roots apply |
| `apply_instances` | bool or list[str] | `false` | let the instance roots apply |
| `apply_release` | bool or list[str] | `false` | let the release lifecycle mark artifacts in the cloud |
| `use_state_backends` | bool | `false` | emit terraform `backend` and remote-state blocks (needs real state locations). Required in effect: the instance and storage roots read gids, tokens and volume ids through remote state, so `validate` (and every run) refuses the flag off when any root would read a producer, naming each root and what it reads. Only a tree where nothing reads anything (no storages, no instance on a grouped image, no storage carrying a group) may turn it off |
| `module_source_base` | str | `../tfmodules` | where generated `module` calls find the modules: a relative path is relative to the configuration root and rewritten for each root's depth; an absolute path or a git/registry URL passes through |
| `module_sources` | map[str, str] | `{}` | a source for ONE module at a time, by the module's directory name (`aws_instance`, `okta_opa_module`, ...); a named entry wins over `module_source_base` for that module alone and IS the module (nothing is appended): a relative path is relative to the configuration root and rewritten for each root's depth, an absolute path or a git/registry URL passes through. The names are not checked against the installed modules. A value that is not a mapping of strings is refused by key at `validate` |
| `admin_public_keys` | list[str] (a single string is accepted) | `[]` | OpenSSH public key lines for the mandatory local admin user of every base image; anything resembling private-key material is refused; per-base override on the OS builder |
| `okta_gateway_selector` | str | none | fallback `gateway_selector` for an OPA group builder that sets none |
| `require_mod_tests` | bool | `false` | a release refuses a build whose modification has no local mod-test record |
| `require_image_tests` | bool | `true` | a release of an image that declares `tests.post_bake` needs a passing record |
| `require_released_builds` | bool | `false` | an instance may be pinned only to a released build of its image, or to the series head while its own proof is under way (the release grace; OPERATIONS "A model image, end to end") |
| `preflight.expected_run_minutes` | int | `30` | a credential session expiring sooner is reported as blocking |

**The modules.** The terraform modules a generated `module` call targets
ship inside their plugin's package (`cs-image-system modules` lists them:
the name, the plugin's namespace and release, the directory). A tree
holds its own copies, the directory `module_source_base` names (the
starters' `tfmodules/`): `init-config` writes them from the release and
`cs-image-system modules --write <dir>` writes them anywhere. Every copy
written that way carries a stamp, `.csis-module` (the plugin, the
release, a hash of the copy's content). A later refresh replaces only a
copy whose content is still what its stamp says (an older release's,
unmodified, or one whose stamp names a plugin that no longer ships the
module) and refuses, by name, a copy edited in the tree, whatever
the flags; a copy without a stamp is adopted when it is the release's
content and refused otherwise (`--force` replaces it). To keep an edit
past a refresh, name the module in `module_sources`, and the refresh
skips it from then on; to take the release's version back, delete the
copy. An override may also point at a module nothing here ships, or at
a remote source:

```yaml
config:
  module_source_base: tfmodules
  module_sources:
    aws_instance: ../my-modules/aws_instance          # relative to the configuration root
    okta_opa_module: git::https://example.com/modules.git//okta_opa_module?ref=v3
```

**The `apply_*` flags.** `true` lets every root of that lifecycle apply;
`false` (or absent) lets none. A **list** names the roots that may apply,
by builder name or by the runtime a root belongs to
(`apply_instances: [gcloud-east1]` lets the GCE instance root apply and no
other). The generated runner scripts call `cs-image-system apply-check`
just before every `apply`; it re-reads these flags (and the overlays the
run was generated under) at execution, so a script generated when a flag
was on does not apply after it was turned off. There are no separate
`require_*` list forms; the `require_*` keys are booleans.

### 2.4 Example

[`cfg/_config.yml`](../tests/fixtures/config/cfg/_config.yml):

```yaml
---
id: cs-image-action-test
generation_directory: ./generated/
sleep_before_finalization: 30
encryption:
  recipients:
    - age1hl95vsankapyxyyejhdejmywuwc4ddvpjmflj0hf0y8xjtuk3vystd9ang
public_safe:
  allow:
    - ".iam.gserviceaccount.com"     # a service account's address is an identifier
    - "path:.age-identity"           # the fixture's TEST identity, committed on purpose
gitignore:
  - ".*"
  - "!.terraform.lock.hcl"
  - "!.gitignore"
  - "**/target/"
dateformat : "%Y%m%d_%H%M%S"
config:
  use_state_backends: true
  apply_instances: false
  apply_storage: false
  apply_identity: false
  module_source_base: ../tfmodules
  some_key: some_value
  systemuser: "{{ ENV.USER }}"
  admin_public_keys:
    - "ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAIPlaceholderKeyReplaceMeReplaceMeReplaceMe csis-admin-placeholder"
```

## 3. `cfg/executables.yml`

Key: `executables`. Model: `ExecutableModel`
([`executable.py`](../packages/base/src/cs_image_system/base/models/executable.py)).
Builders refer to an executable by its `name` (`executable: open-tofu-1`).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | the name builders reference; unique; not a reserved word (1.2) |
| `type` | str | `executable` | selects the version checker; `default` means "same as `name`" |
| `version` | str or null | null | a version requirement (`">=1.14"`, `">1,<2"`), a PEP 440 specifier set checked by `validate` and every run |
| `binary` | str or null | the name | path or command to run |
| `prepended_arguments` | list[str] | `[]` | arguments placed before the command's own |
| `appended_arguments` | list[str] | `[]` | arguments placed after |
| `args` | list[str] | `[]` | arguments set by the system at emission; not for the YAML |
| `config` | mapping | `{}` | free-form |
| `working_directory` | path or null | null | set by the run; not for the YAML |
| `description` | str or null | null | free text |
| `aliases` | list[str] | `[]` | extra names |

**What `validate` checks.** Every entry's binary must exist
(an absolute path, or a name on PATH), and when it declares a `version`
the version its checker reads must satisfy that PEP 440 specifier set; a
mismatch, a missing binary or an unreadable version fails validation and
every run, by name. The checker is looked up under the entry's `name`
first -- `packer` (`packer version -machine-readable`), `tofu`
(`--version -json`), `gcloud` (the `Google Cloud SDK` line; registered by
the Google Cloud family, so present when it is installed), `aws-cli`
(`aws --version`; registered by the AWS family, so present when it is
installed), `ansible-playbook` (`[core x.y.z]`) and `bash` have
their own -- then under its `type` (`type: packer` on an entry with
another name); the default type, `executable`, is the generic checker:
`<binary> --version`, the first dotted number on the first line (`jq`,
`yq`, `docker`). One INFO line records what was checked and the versions
found. The fixture's requirements are the floors CI's runners and the
operator's local machine meet.

[`cfg/executables.yml`](../tests/fixtures/config/cfg/executables.yml):

```yaml
---
executables:
  - name: packer
    version: ">=1.14, <1.15"
    binary: /usr/local/bin/packer
  - name: ansible-playbook
    binary: /usr/local/bin/ansible-playbook
    version: ">=2.16"
  - name: bash
    binary: /usr/local/bin/bash
  - name: docker
    binary: /usr/local/bin/docker
  - name: open-tofu-1
    type: tofu
    binary: /usr/local/bin/tofu
    version: ">1,<2"
  - name: yq
    version: ">=4.5"
  - name: jq
    version: ">=1.7"
```

## 4. `cfg/runtime-builders.yml`

Key: `runtime_builders`. Types: `aws`
([`aws_runtime_models.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/src/cs_image_system/aws_runtime/aws_runtime_models.py),
in the AWS family's repository),
`gcloud`
([`gcp_runtime_models.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/src/cs_image_system/gcloud_runtime/gcp_runtime_models.py),
in the Google Cloud family's repository) and `docker` (4.6, in this
repository's `docker-plugin`).
A runtime is where images are baked and instances stand; other builders
name it through `runtime:`.

### 4.1 Fields common to every builder

`NameTyped` and `BuilderModel`
([`builder_model.py`](../packages/base/src/cs_image_system/base/models/builder_model.py)).
Every builder in sections 4 to 10 has these.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | unique within its class |
| `type` | str | required | the plugin model |
| `description` | str or null | null | free text; templates allowed |
| `aliases` | list[str] | `[]` | extra names |
| `executable` | str or null | null (plugin models set their own) | an entry of `executables`, checked to exist and meet its floor for runtime, OS, image, mod, instance and storage builders; a state backend's is accepted and never checked |
| `is_default` | bool | `false` | the entry `default` resolves to |
| `config` | mapping | `{}` | free-form |
| `gitignore` | list[str] | `[]` | extra gitignore entries for this builder's output |
| `tags` | mapping[str, str] | `{}` | tags applied to what the builder creates, where the builder reads them; a `gcloud` runtime's are read by nothing (image labels come from lineage and the image's own tags, instance labels from the instance's) |
| `parameters` | — | — | **refused** with a message: module inputs are a storage builder's `variables:` |

Builders that bake or launch on a runtime (`RuntimeEnabledBuilderModel`:
image, instance and storage builders) add:

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `runtime` | str | `default` | the runtime builder (name or alias) |

### 4.2 Fields common to every runtime

`RuntimeBuilderModel` and `CloudBuilderModel`
([`runtime.py`](../packages/base/src/cs_image_system/base/models/runtime.py),
[`cloud_builder.py`](../packages/base/src/cs_image_system/base/models/cloud_builder.py)).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `default_machine_type` | str | required | the machine type for bakes and instances that name none |
| `default_image_builder` | str | `default` | accepted and checked as a foreign key to an image builder; not read: an image's runtime entry that names no `image_builder` (or names `default`) resolves to the registry's default image builder, not to this field |
| `default_owners` | list[str] or null | null | joins the owners of every vendor image query made for this runtime: an OS builder entry's owners are the builder's, then these, then the entry's own, without repeats |
| `credentials` | mapping | `{}` | provider-specific (4.3, 4.4); an unknown key is refused |
| `default_config_username` | str or null | null | the bake ssh user for images on this runtime when nothing more specific names one: step 5 of the bake-user order (5.1.1) |
| `ephemeral` | bool | `false` | nothing baked here survives a successful run: the closing `retention` lifecycle disposes every image on this runtime. Declared storages are never touched. |
| `retention_keep` | int or null | null | how many builds per image series survive on this runtime when the image declares no `retention`; null keeps all |
| `on_failure` | str or null | null | runtime default for ephemeral instances: `keep` or `teardown` |
| `teardown_after` | str or null | null | runtime default: `<number>` followed by `m`, `h` or `d` |
| `region` | str | required | the region |
| `networking` | mapping | required in the base model; optional (null) on `aws` and `gcloud` | 4.5 |

### 4.3 `aws`

`AwsCloudBuilderModel`, registered by the AWS family's
`aws-runtime-plugin`, which is released from its own repository and
installed with the `aws` extra: an AWS account and region that AMIs are
baked in and EC2 instances stand in, reached through a named profile
(or keys from the environment) and, for sessions, through SSM. Its
fields (the account, the packer source's ENA and SR-IOV switches, the
instance profiles, the session mechanism, the bake ssh user, the
credentials, and the AWS additions to the networking block: the security
groups instances wear and the ones SSH ingress comes from) and what the
load checks against the account (the VPC, the subnets and the security
groups, read online by `validate --online` and every real run, and
offline from `meta-state/runtime-facts.yaml` by every other load) are
in the one reference for them,
[the AWS family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md#the-aws-runtime).
The fields common to every builder (4.1) and to every runtime (4.2), and
the networking block (4.5), are this document's and apply as well.

### 4.4 `gcloud`

`GCPCloudBuilderModel`, registered by the Google Cloud family's
`gcloud-runtime-plugin`: a Google Cloud project and zone that GCE images
are baked in and GCE instances stand in, reached through Application
Default Credentials (so the runtime takes no `credentials`) and, for
sessions, through IAP. Its fields (the project, the zone, the build VMs'
service account and disk, preemptible bakes, the bake ssh user, the
session mechanism, the `gcloud` executable, the networking with its
`network_tags`) and what the load checks against the project are in the
one reference for them,
[the Google Cloud family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/docs/CONFIGURATION.md#the-gcloud-runtime).
The fields common to every builder (4.1) and to every runtime (4.2), and
the networking block (4.5), are this document's and apply as well.

### 4.5 `networking`

`RuntimeNetworkingModel`, `RuntimeSubnetModel`, `RuntimeAvailabilityZoneModel`.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | the network | a label; not a reserved word (1.2); must not be empty after templating |
| `network` | str | `default` | the VPC id (AWS) or network name (GCP); `default` resolves to the account's default VPC / the project's `default` network. The resolution is an online check: `validate --online` and every real run ask the account, record what the declaration resolved to in `meta-state/runtime-facts.yaml`, and every load (`validate`, a dry run, `config-drift`, `state query`, `preflight`) adopts that record offline without reaching a cloud. A `default` network that nothing has recorded yet is a validation error naming `validate --online` |
| `subnets` | list | required, at least one | exactly one entry must have `is_default: true` |
| `subnets[].name` | str | the subnet id | label |
| `subnets[].subnet_id` | str | required | the subnet id (AWS) or `projects/…/subnetworks/…` path (GCP); every declared subnet must be in the declared network, checked online by `validate --online` and every real run, recorded in `meta-state/runtime-facts.yaml` (the declared ids that were checked, never the account's inventory), adopted offline by every load. A declared subnet (or, on AWS, a security group) the record never checked is a validation error naming `validate --online`: the facts are stale |
| `subnets[].is_default` | bool | `false` | the subnet bakes and instances use |
| `subnets[].public` | bool | `false` | informational |
| `subnets[].cidr` | str or null | null | informational |
| `subnets[].availability_zone` | str or null | null | the subnet's zone, read by `validate`'s zone check (section 12a) |
| `subnets[].config` | mapping | `{}` | free-form; accepted, not read |
| `availability_zones` | list | `[]` | entries `{name, is_default}`; on AWS the default zone is passed to the instance root; on GCE the instance root takes the runtime's `zone` and the default here is read by `validate`'s zone check only |
| `network_tags` (gcloud) | list[str] | `[]` | network tags that select firewall rules |

The `aws` runtime adds the security groups its instances wear and the
ones SSH ingress comes from; those fields are in
[the AWS family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md#the-aws-runtime).

### 4.6 `docker`

A container runtime: a durable host running a daemon that
speaks the Docker Engine API (Docker Engine, Docker Desktop, OrbStack,
colima, Podman's API service), reached through the `docker` CLI and never
through a cloud API. It has no region, no subnets and no zones.

| Key | Required | Default | Meaning |
| --- | --- | --- | --- |
| `host` | no | none | The daemon's address as a `DOCKER_HOST` URL: `unix:///var/run/docker.sock`, `ssh://user@host`, `tcp://host:2376`. May be an `ENC[age:...]` marker. Declare `host` or `context`, not both; neither means the daemon the environment names. |
| `context` | no | none | A docker context name (`docker context ls`), set as `DOCKER_CONTEXT` for every tool a bake runs. |
| `executable` | no | `docker` | The `cfg/executables.yml` entry every docker call on this runtime runs through; `validate` version-checks it (`Docker version ...`). |
| `repository` | no | `csis/<runtime name>` | Where builds are tagged: `<repository>:<final name>` and the series' floating `<repository>:<prefix>`. Made a valid repository name (lowercase). |
| `tls_cert_path`, `tls_verify` | no | none, `false` | `DOCKER_CERT_PATH` and `DOCKER_TLS_VERIFY` for a `tcp://` host. TLS material is a PATH, never a value. |
| `machine_types` | no | `{}` | A map from a name to `{cpus, memory}`: the limits a container of that type runs under (`--cpus 2`, `--memory 4g`). When any are declared, `default_machine_type` must name one. |
| `networking.network` | no | `bridge` | The network a bake container joins, by NAME; referenced, never created or changed. No `subnets`, no `availability_zones`. |
| `state_configuration` | no | the default backend | The state manager this runtime's roots use. A tree with no cloud declares a `local` one. |
| `credentials` | no | `{}` | Nothing: whoever reaches the daemon is root on the host. |

What it means for images: a build is its image id (`sha256:...`) and its
names are tags; a label is fixed when an image is built, so a release and a
relabel MOVE TAGS (`<repository>:<series>--<model>`,
`<repository>:<short id>--<key>--<value>`). An OS builder's entry on a
docker runtime resolves through the catalog's `docker` block (5a) -- a
repository, a tag and a publisher -- and the query pulls the reference and
records its digest; an `image_id` there is a digest reference
(`almalinux@sha256:...`), never a tag. Bakes run as `root` through the
daemon, with no init system: `services_enabled` tests do not apply, and an
instance image owned by an OPA group is refused on this runtime (only a
`posix` group can own one there). The image builder is `type: packer`
on this runtime (6; the older `packer-docker` key still loads), the
instance builder `tofu-docker` and the storage builder `tf-docker-volume`
(8).

An instance on this runtime is a container, and the differences from a
machine are the ones to know before declaring one: it has no init system
(a keepalive runs under `--init`, and the launch work arrives by `exec`
once the container is up), it runs no sshd (a person reaches it with
`docker exec -it -u <user> <name> bash`, and there is no ssh login proof
for CI to make), its power state is the operator's (`docker stop` is left
alone by the next apply), and its labels are fixed when it is created.
**Whoever can reach the daemon is root on its host**; guard the host, and
give CI a way to it only on purpose (CI_SETUP.md 3.4a). The
[`standard-docker`](examples/standard-docker/README.md) starter is the
smallest working tree on this runtime; the bootstrap's `docker` section
(CI_SETUP.md 3.0) reads the runtime and asks whether CI can reach it.

### 4.7 Examples

[`cfg/runtime-builders.yml`](../tests/fixtures/config/cfg/runtime-builders.yml)
(the fixture's default runtime, a docker daemon; the fixture also
declares a second one, `docker-fixture-2`, and no cloud runtime since the
AWS family moved to its own repository):

```yaml
---
runtime_builders:
    - name: docker-fixture
      type: docker
      is_default: true
      context: csis-fixture-daemon
      executable: docker
      repository: csis/fixture
      state_configuration: local-dev
      credentials: {}
      tags:
        project: MyProject
        environment: development
      default_machine_type: small
      default_image_builder: pckr-docker
      machine_types:
        small: { cpus: 1, memory: 1g }
        medium: { cpus: 2, memory: 4g }
      networking:
        network: bridge
```

An AWS runtime, in a tree that installs the AWS family (its own fixture
declares this entry, as its default runtime, beside `aws-east1` and
`west1`, in
[`tests/fixture/cfg/runtime-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/cfg/runtime-builders.yml)):

```yaml
---
runtime_builders:
    - name: aws-east2-runtime
      is_default: true
      aliases:
        - aws
        - amazon
        - us-east-2
      type: aws
      account_id: "514190660293"
      description: |
          AWS runtime builder for the {{ this.region }} region account {{ this.account_id }}.
      credentials:
        profile_name: noaa
      tags:
        Project: MyProject
        Environment: Development
      region: us-east-2
      session_mechanism: ssm
      session_instance_profile: AmazonSSMRoleForInstancesQuickSetup
      default_machine_type: t2.micro
      default_image_builder: pckr-ebs-ans
      networking:
        network: vpc-0c78d0d63b7a100df
        ssh_ingress_security_group_ids:
        - sg-03015ec107ae5f81a
        addl_security_groups:
        - sg-03015ec107ae5f81a
        subnets:
        - name: east2-az1-private
          subnet_id: subnet-09f79018af845358a
          is_default: true
        - name: east2-az2-private
          subnet_id: subnet-00075cfbfcbc8f2cf
        - name: east2-az1-public
          subnet_id: subnet-01e56d2f9c1c95cc8
          public: true
        - name: east2-az2-public
          subnet_id: subnet-0c127b762e075a94d
          public: true
```

A GCE runtime, in a tree that installs the Google Cloud family (its own
fixture declares this entry, as its default runtime, in
[`tests/fixture/cfg/runtime-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/cfg/runtime-builders.yml)):

```yaml
---
runtime_builders:
    - name: gcloud-east1
      aliases:
        - gcp
        - google
        - us-east1
      type: gcloud
      project_id: csis-sandbox
      zone: us-east1-b
      session_mechanism: iap
      service_account_email: csis-runner@csis-sandbox.iam.gserviceaccount.com
      default_disk_size: 10
      bake_preemptible: true
      ephemeral: true
      tags:
        Project: csis-sandbox
        Environment: Development
      region: us-east1
      default_machine_type: e2-micro
      default_image_builder: pckr-gce-ans
      networking:
        network: default
        subnets:
        - name: subnet1
          subnet_id: projects/csis-sandbox/regions/us-east1/subnetworks/default
          is_default: true
          public: true
```

## 5. `cfg/os-builders.yml`

Key: `os_builders`. An OS builder **is** a base image: it names the vendor
image to start from on each runtime, the capabilities the base declares,
the update policy and the in-bake tests. Instance images point at it by
name through `source_image`.

Model: `OsBuilderModel`
([`os_builder_model.py`](../packages/base/src/cs_image_system/base/models/os_builder_model.py)).
Types: `rhel` (dnf; adds `subscription_id`; serves the families `rhel`,
`alma-linux`, `rocky-linux`, `centos`, `centos-stream`), `fedora` (dnf),
`debian` (apt), `ubuntu` (apt), `alpine` (apk)
([`default-os-plugin`](../packages/default-os-plugin/src/cs_image_system/default_os_plugin/)).
`type` may be left out when exactly one registered type serves what the
family IS (section 5a); a type that does not serve it
(`type: debian` under `family: alma-linux`) is refused at load, naming the
type that does.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `family` | str | required | what the vendor image IS: the image-source catalog's key (5a; `alma-linux`, `rhel`, `debian`, ... or a family of the tree's own). What the token IS, as the catalog says (`is:`), is what everything that branches on a family reads: the bake user, the session agent, the in-bake tests, the mod tests' stand-in. The plugins branch on `debian`/`ubuntu` for apt. |
| `family_version` | str | required | major version (a number is coerced); `rhel` accepts 8, 9 or 10; the catalog's `{version}`. A `debian` version that Debian has retired (one in the record of retired versions, 5.6) installs its packages from `archive.debian.org` |
| `architecture` | str | `default` | passed to images that leave `architecture` at its default; otherwise `x86_64` |
| `default_primary_disk_size` | str or int | `default` (= 200) | GB; the default for images built from this base |
| `tags` | mapping[str, str] | `{}` | tags on the baked image |
| `output_image_name` | str or null | null | the PREFIX of this base image's build names on every runtime whose entry (5.1) names none; a template rendered at load (`this` is this builder: `"{{ this.name }}-{{ this.family }}-{{ this.family_version }}"`); the run's timestamp is appended by the system. Null: `<name>-<runtime>`. Rules and effects: 5.5 |
| `owners` | list[str] | `[]` | publishers for the vendor-image query (`self`, `amazon`, an account id, `almalinux-cloud`); with the runtime's `default_owners` and the entry's `owners`, they REPLACE the catalog's `publisher` (5a) |
| `query` | mapping | `{}` | the vendor-image query in the system's vocabulary (5a: `name`, `family`, `architecture`, `publisher`, `state`, `virtualization`, `root_device`, `tags`, `newest`, `native`), landing key by key on the image-source catalog's block for each runtime; the newest match is the source. The old spellings (`filters:` nested, `root_device_type`, `virtualization_type`, `owners`) still read; any other key is refused by name |
| `runtimes` | list | required, at least one | one entry per image builder (5.1); `image_builder` unique within the list |
| `config_username` | str or null | null | the sudo-capable ssh user on this OS's vendor image, for every runtime whose entry names none: step 3 of the bake-user order (5.1.1) |
| `auto_update` | bool | `false` | alias for `update: {policy: full}` when `update` is absent |
| `update` | mapping | null | 5.2 |
| `identity_types` | list[str] | `[]` | identity types this base bakes prerequisites for (`okta`); an instance image whose group's builder is of another type is refused |
| `storage_types` | list[str] | `[]` | storage types instances of this base may attach (`ebs`, `efs`, `s3`, `pd`, `filestore`, `gcs`); each must have a configured storage builder. A bake on a runtime prepares for, stamps and fingerprints only the types whose storage builder lives on that runtime, so a type added for one cloud re-bakes nothing on another, and a build's recorded capabilities are what it carries. A field every runtime shares (`admin_user`, `admin_public_keys`, `update`, the vendor source) still re-bakes the base everywhere |
| `admin_user` | str | `csisadmin` | the mandatory local admin user; must not be empty |
| `admin_public_keys` | list[str] or null | null | per-base override of `config.admin_public_keys`; public keys only |
| `local_test_image` | str or null | null | the container standing in for this OS in local mod tests; null: the image-source catalog's `docker` block for the family (5a), else the family it IS |
| `tests` | mapping | `{}` | in-bake assertions (5.3) |
| `subscription_id` (rhel) | str or null | null | accepted and not read, reserved for a future step that registers an image (the update commands already use a subscription's repos when the image is registered, the vendor RHUI repos otherwise) |
| `is_default` | bool | `false` | the base `source_image: default` resolves to |

### 5.1 `runtimes[]` entries

`OSBuilderBaseImageBuilderSubconfig`
([`os_builder_runtime_config.py`](../packages/base/src/cs_image_system/base/models/os_builder_runtime_config.py)).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `image_builder` | str | `default` | the image builder (section 6) that bakes this base on its runtime |
| `name` | str | set by the loader | a label; unique within the builder; leave it out rather than write null, which is a reserved word (1.2) |
| `type` | str | the parent's name | set by the loader |
| `description` | str | templated | free text |
| `image_id` | str or null | null | a fixed vendor image on this runtime: when set the vendor query is skipped and the image is looked up by id (AWS: the AMI id; GCE: the image name, searched in the entry's owner projects); an id the provider does not know stops resolution |
| `image_name` | | | **refused** at load; select by name with `query.name` (5a), pin with `image_id` ([when this changed](CHANGES.md#s63)) |
| `auto_update` | bool or null | null | overrides the builder's `auto_update` for this runtime |
| `default_machine_type` | str or null | null | machine type for the base image's bakes on this runtime; when unset, the image builder's `default_machine_type` (section 6) when it declares one, else the runtime's `default_machine_type` |
| `default_primary_disk_size` | int or null | null | GB; the base image's bake disk on this runtime when declared, else the OS builder's `default_primary_disk_size`; a runtime's own `default_disk_size` wins over both (GCE). The packer sources and the fingerprint use this one rule, so the size that is hashed is the size that is baked |
| `tags` | mapping[str, str] | `{}` | merged over the builder's tags |
| `output_image_name` | str or null | null | the PREFIX of the base image's build names on this runtime, over the OS builder's (5.5); a template rendered at load (`this` is this entry, `this.parent` the OS builder: `"NOSCSB-AWS-RH10-{{ this.parent.name }}-{{ this.name }}"`) |
| `owners` | list[str] | `[]` | appended to the builder's owners (and the runtime's `default_owners`); the result replaces the catalog's `publisher` |
| `query` | mapping | `{}` | in the system's vocabulary (5a), landing key by key on the builder's query, which lands on the catalog's block for this runtime's type; `validate` prints the result in both vocabularies, refuses a key this runtime cannot translate, and refuses an entry with no source at all |
| `ssh_username` | str | `default` | the bake ssh user on this runtime, for this OS and every image built on it: step 2 of the bake-user order (5.1.1), ahead of anything the runtime says |
| `tests` | mapping or null | null | when set, **replaces** the builder's `tests` for bakes on this runtime |
| `tags` | mapping[str, str] | `{}` | merged over the builder's tags |
| `config` | mapping | `{}` | free-form; `{{ config.x }}` in the entry's own templated fields (e.g. `description`) resolves from it, shadowing the OS builder's `config` for this entry. `aliases` are refused |

#### 5.1.1 The bake ssh user

Packer reaches every build VM as one ssh user, and on GCE the ansible
provisioner must connect as the same one. One function decides it,
[`bake_user.py`](../packages/base/src/cs_image_system/base/bake_user.py),
and every reader asks it: both packer sources, the GCE ansible provisioner
and the OS builder that fills a base image's entry. The first of these that
names a user wins; `default` counts as naming none:

1. the image's own `runtimes[]` entry `ssh_username` (11.2.1), for that
   image alone;
2. the chain root OS builder's `runtimes[]` entry `ssh_username` (5.1), for
   that OS on that runtime, and so for every image built on it;
3. that OS builder's `config_username` (5), for that OS on every runtime;
4. the runtime's `ssh_username` (4.3, 4.4);
5. the runtime's `default_config_username` (4.2);
6. the runtime's default for the OS family: on AWS the vendor image's user
   (`admin` for Debian, `ubuntu` for Ubuntu, `ec2-user` otherwise), on GCE
   `packer` (googlecompute makes the account from metadata keys, so any
   name works).

When none answers, `validate` refuses, naming the places a user could be
set. The more specific setting always wins, on AWS and GCE alike, and
because the packer source and the ansible provisioner ask the same
function they can never disagree about the user.

**One user per GCE chain.** A GCE build VM keeps the user it was baked as,
and at the next image's first boot the guest agent removes a user that is
not in its metadata; when that removal fails it abandons key setup and
packer cannot log in. So on GCE every image of a chain must
resolve to the same user as its chain root, and `validate` refuses an image
whose own `runtimes[]` entry names a different one. Naming the user on the
OS builder's GCE entry, as the reference configuration does
(`ssh_username: packer`), covers the whole chain.

### 5.2 `update`

`UpdatePolicy`
([`update_policy.py`](../packages/base/src/cs_image_system/base/models/update_policy.py)).
A mapping (`update: none` as a bare name is refused when the structure
loads; write `update: {policy: none}`).

| Key | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `policy` | str | `none` (`full` when `auto_update: true`) | `none`, `security`, `packages`, `full` |
| `packages` | list[str] | `[]` | with `packages`: exactly these; with other policies: also these |
| `exclude` | list[str] | `[]` | patterns never touched by any policy (`kernel*`); may not overlap `packages` |
| `pin` | mapping[str, str] | `{}` | package → version, installed and version-locked; a version may not be empty or contain a space |
| `refresh_days` | int or null | null | re-bake the series when its head is at least this old (positive) |

`policy: packages` needs `packages` and/or `pin`. The bake records the
resulting package set at `/var/lib/csis/packages.txt`.

### 5.3 `tests`

Validated by [`image_tests.py`](../packages/base/src/cs_image_system/base/image_tests.py).
Assertions run as the last packer provisioner; a failing one fails the bake.

| Key | Shape | Assertion |
| --- | --- | --- |
| `files` | list of `{path (required), contains, mode}` | the file exists; contains the string; has the octal mode |
| `packages` | list[str] | `rpm -q` or `dpkg -s` succeeds |
| `commands` | list of `{run (required), expect_rc (0), contains}` | exit status, or output contains the string |
| `services_enabled` | list[str] | `systemctl is-enabled` |
| `users` | list[str] | `id -u` |
| `post_bake` | the same keys plus `mounts` (list of absolute mount points) | run on a launched ephemeral instance by `verify instance`, recorded per build in `meta-state/image-tests.yaml` |

### 5.4 Example

[`cfg/os-builders.yml`](../tests/fixtures/config/cfg/os-builders.yml), the
fixture's one base, AlmaLinux 10 as a container on its docker runtime:

```yaml
---
os_builders:
  - name: rh10-container
    is_default: true
    identity_types: [posix]
    storage_types: [volume]
    type: rhel
    family: alma-linux
    family_version: 10
    update:
      policy: security
      exclude: ["kernel*"]
    tests:
      commands:
        - run: "id -u csisadmin"
    runtimes:
    -   name: docker-rh10
        image_builder: pckr-docker
        ssh_username: root
```

A base on an AWS runtime, in a tree that installs the AWS family (its
own fixture declares a fuller one, `basic-rh-10`, beside `my-deb-12` and
`basic-rhel-9`, in
[`tests/fixture/cfg/os-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/cfg/os-builders.yml)),
lists the AWS family's storage types and an AWS entry:

```yaml
---
os_builders:
  - name: basic-rh-10
    identity_types: [posix]
    storage_types: [ebs, efs, s3]
    tests:
      packages: [nfs-utils]
    update:
      policy: security
      packages: [openssl]
      exclude: ["kernel*"]
    type: rhel
    family: rhel
    family_version: 10
    is_default: true
    runtimes:
    -   name: aws-my-rhel8
        default_machine_type: t3.medium
        owners:
            - "self"
            - "764336703387"
        query:
          filters:
            name: "AlmaLinux OS 10*x86_64"
            state: available
            root_device_type: ebs
            architecture: x86_64
            virtualization_type: hvm
```

In a tree that installs the Google Cloud family, the same OS builder
carries a GCE entry beside the AWS one, and lists `pd` and `gcs` (the
Google Cloud family's storage types) in its `storage_types` when its
instances mount them:

```yaml
    -   name: gcp-my-rh10
        image_builder: pckr-gce-ans
        ssh_username: packer
        tests:
          packages: [google-guest-agent]
          files:
            - path: /etc/yum.repos.d/oktapam-stable.repo
              contains: "dist.scaleft.com"
        default_machine_type: e2-small
        owners:
            - almalinux-cloud
        query:
          filters:
            name: "almalinux-10-v*"
```

### 5.5 `output_image_name`: how a build is named

Every build of an image on a runtime is named `<prefix>-<timestamp>`: the
timestamp is the run's, in `config.dateformat` (2.3), and the prefix is
the first of these that is set, each level overriding the one above it:

1. the image's own `runtimes[]` entry (11.2.1), for that image on that
   runtime;
2. for a base image, the OS builder's `runtimes[]` entry (5.1), for that
   base on that runtime;
3. the OS builder's own `output_image_name` (5), for that base on every
   runtime whose entry names none;
4. nothing declared: `<image>-<image builder>` for an instance image and
   `<OS builder>-<runtime>` for a base image
   (`imgfile-basic-dask-pckr-gce-ans-20260926-064527`,
   `basic-rh-10-aws-east2-runtime-20260826_120000`).

The value is a Jinja template rendered at load. At the string stage `this`
is the mapping it is written in and `this.parent` the enclosing one (an
entry's `this.parent.family` is the OS builder's family); what remains
renders against the model (`this.display_name`, the entry's name in its
original case). The timestamp is appended by the system and cannot be
excluded; a template that names `execution.timestamp` is refused by
`validate`, because the loader renders it at load and the final name
would carry the timestamp twice.

The prefix is read by the packer source (`ami_name`; on GCE `image_name`,
made lowercase, dashes for what GCE cannot keep, 63 characters) and by
the deferred image lookup, which finds a build that has not happened yet
by `<prefix>*`: an instance's `ami_name_pattern` when no pin stands, and
an instance image's parent lookup. Nothing else reads it: lineage, pins,
release, retention, disposal and the state query go by the series tag
and the recorded build ids. So `validate` refuses, naming the image and
the runtime each time:

- a prefix that carries the run's timestamp (an `execution.timestamp`
  template);
- on one runtime, a prefix that begins another image's, as the runtime
  makes them (`imgfile-basic-dask-pckr-ebs-ans` and
  `imgfile-basic-dask-pckr-ebs-ans-two`), since the `<prefix>*` lookups
  would cross; two prefixes that GCE lowercases to one name are the same
  case;
- a full name the runtime cannot take: AWS's AMI name rules (3 to 128
  characters from letters, digits, `()[]`, space, `. / - ' @ _`), GCE's 63
  characters once rewritten (the cut would fall where the timestamp is).
  The rewriting itself stays the runtime's; `validate` prints what it
  would make of a name when that differs (`-> noscsb-gcp-rh10-...`).

One INFO line per image and runtime says the prefix and whether it was
declared. Declaring the field renames every FUTURE build on that runtime;
existing builds, their tags, pins and lineage records are untouched, and
a pinned estate notices nothing until it bakes. An unpinned instance finds
no old build under the new prefix and binds after the first bake under
it. On a runtime CI guards (`runtime-unchanged`, OPERATIONS), the packer
source moves, so the record that lands the declaration needs the
operator's own `just record` first.

### 5.6 A retired Debian version

When Debian retires a release, its packages leave the regular
repositories (`deb.debian.org` and `security.debian.org`) for Debian's
archive, `archive.debian.org`. A target that still names the regular
repositories then fails at its first package command, sometimes only
part way: Debian 11's package indexes stayed on `deb.debian.org` after
its security pool was emptied, so `apt-get update` passed and the
install that followed answered `404 Not Found`. Nothing in the tree
changes for this. An OS builder still declares `type: debian`,
`family: debian` and its `family_version`, and the system installs from
wherever that version's packages are.

**The record of retired versions** is one data file shipped with the
default OS plugin,
[`debian-retired.yml`](../packages/default-os-plugin/src/cs_image_system/default_os_plugin/data/debian-retired.yml),
and the only place that says which versions are retired and what their
suites in the archive are called: read the file itself for the versions
it holds. It has one row per major version, keyed by that major
(`"11"`; a `family_version` of `11.9` reads the row `"11"`), and its own
header says what each row holds and which parts are required. Each row carries its own suite
names, because Debian has not named them the same way in every release
(the security suite, for one, and not every archived release has an
updates suite). A row without a part the header marks required is
refused, with a `ValueError` naming the version, when a run first reads
the record.

A version belongs in the record only when an image of that version,
given the archive lines below, installs from the archive with its own
keys. A version whose archive is signed by keys that have expired in its
own image's keyring is left out, since apt refuses that archive and only
turning signature checks off would let it; a builder of such a version
is left as it was. The file's header names the version this keeps out,
and why. A version not in the record keeps its regular repositories.
Retiring another version is one row added to the file, in a release of
the plugin; nothing else changes, and no document lists the versions.

**What a retired version's target receives.** The Debian type answers
the hook `package_sources_commands()` (declared on the contract's OS
model protocol; every other type, Ubuntu included, answers nothing) with
three lines, each safe to run again:

1. `/etc/apt/sources.list` is written whole: the archive's main suite
   (`deb http://archive.debian.org/debian <codename> main`), its updates
   suite when the row has one, and its security suite
   (`deb http://archive.debian.org/debian-security <security suite> main`).
2. Every file under `/etc/apt/sources.list.d/` that names
   `deb.debian.org` or `security.debian.org` is renamed aside to
   `<file>.csis-retired`, so a cloud image's own mirror list cannot
   answer first; a file already renamed is left.
3. `/etc/apt/apt.conf.d/99csis-archive` holds
   `Acquire::Check-Valid-Until "false";`. An archived suite's release
   file carries a `Valid-Until` date that has passed, which apt otherwise
   refuses; the setting is written on that target only. Signature checks
   stay on.

**Where the lines run.** Before any package command the bake or the
test runs on the target:

- **A bake**, base and instance image alike: in the bake's first step
  (the settle step), after the wait for the machine's own first boot
  (cloud-init, which runs against the vendor's sources) and before the
  runtime's own settle commands, which may install packages themselves
  (a container's `sudo` and `python3`), and before every later package
  command. The version is the chain root OS builder's. A build
  machine that runs as root with no `sudo` yet (a bare container) runs
  the lines without it. Because an instance image's bake runs them too,
  an image whose base was baked before this rule is mended at its next
  bake.
- **The modification tests' stand-in** (`just test-mods`, OPERATIONS
  "The modification tests"): right after the container's `sudo`
  stand-in, before the preparation for ansible (`python3`) and before
  the modification itself. A line that fails ends that test with
  `target preparation failed: <the line's output>`.

Every later package command (an update policy, a plugin's prerequisite,
a bash modification's own `apt-get`, an ansible playbook's `apt` module)
reads the same sources. For a version not in the record, nothing is
emitted, so its bake is byte for byte what it was before the record
existed.

**What the operator sees, and what it means.** The first time a run
meets a retired version, it logs one INFO line per version, never a
refusal:
`Debian <version> (<codename>) is retired: its packages come from
archive.debian.org and receive no further security fixes`. Keeping an
image on a retired version is the configuration's choice to make; what
it costs is in the last part of that line, since Debian publishes no
further fixes for an archived release. An image baked before this rule
keeps its old sources until it is baked again; a launched instance of it
reads the sources its image was baked with.

## 5a. `cfg/image-sources*.yml`

Key: `image_sources`. The tree's layer of the **image-source catalog**:
where a vendor image comes from, per family and runtime
type, written in the SYSTEM's own query vocabulary, which each runtime
translates to its own. The release's catalog is split by runtime: each
runtime plugin ships its own part as package data, the blocks keyed by
its type, beside its runtime or beside the image provider that answers
the runtime's image work, as the docker plugin's images part does (the
`aws` blocks in
[the aws plugin's `image-sources.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-runtime-plugin/src/cs_image_system/aws_runtime/data/image-sources.yml),
in the AWS family's repository,
the `gcloud` blocks in
[the gcloud plugin's](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-runtime-plugin/src/cs_image_system/gcloud_runtime/data/image-sources.yml),
in the Google Cloud family's repository,
the `docker` blocks in
[the docker plugin's](../packages/docker-plugin/src/cs_image_system/docker/images/data/image-sources.yml)).
A runtime the release does not know brings its own part with its
plugin; the core names none of them. Two things are read from those
parts, and not alike:

- **What a family IS** (whether the release knows the family, and its
  `is:`) is read from the merge, by family, of the parts of the
  runtimes the tree DECLARES: a provider that is installed and not
  declared has no say in it. A command run with no tree loaded merges
  every installed runtime's part.
- **A runtime's blocks** are read from that runtime's own part, and
  only while the tree declares that runtime (with no tree loaded, or
  one that declares no runtime, every installed runtime's, as above),
  or when it is the stand-in the local modification tests read (the
  `sources` row below): an
  installed runtime the tree does not declare gives the tree no block.
  They are read whichever form the tree wrote its `type:` in (`aws` or
  `aws-runtime/aws`), so two plugins that register one bare runtime word
  each answer for their own runtime, the tree naming each by its
  qualified word.

The tree's file lands on those, by family and version: an entry for a
family the release does not know adds it, an entry's `is:` replaces
what the release says the family is, and an entry's blocks land on that
runtime's own blocks key by key (the stack below gives the order). A
tree with no `image_sources:` gets the release's catalog, and a tree
whose OS builders still spell out their own `owners` and `query` is
unchanged: those land on top.

Model: `ImageSource`
([`image_sources.py`](../packages/base/src/cs_image_system/base/image_sources.py)).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `family` | str | required | the family token an OS builder's `family` names (lowercased) |
| `is` | str or null | null | what the family REALLY is, a family the plugins serve (`rhel`, `debian`, ...): the type is defaulted from it, and the bake user, the session agent, the in-bake tests and the mod tests' stand-in read it. Null: the token itself |
| `versions` | list[str] | `[]` | when set, the entry answers only for these `family_version` values and lands on the family's generic entry; empty: every version |
| `description` | str or null | null | free text |
| `sources` | mapping | `{}` | one block per runtime TYPE (`aws`, `gcloud`, `docker`, ...), each a query in the vocabulary below with `{version}` as the one placeholder. The key is the runtime's bare word, which answers a runtime of that word whether the tree writes its `type:` bare or qualified (`docker` or `docker-runtime/docker`). A qualified key, `<namespace>/<word>`, answers only that plugin's runtime and lands on the same entry's bare block key by key: the way to give two runtimes that share a bare word blocks of their own. A key that names no installed runtime is never read, and `validate` says so in one WARNING line naming the family, the key and the installed runtime types; it is not refused, since a tree may carry a block for a plugin that is not installed where it is read. The local modification tests read the STAND-IN block: the block of the installed runtime that offers a local test target (the docker runtime's `docker`), whether or not the tree declares a runtime of that type |

**The vocabulary.** The keys, in the order a query is written out; each
runtime's README says which it translates and into what (its "Image
query translation" table, held to the plugin by a docs test):

| Key | Meaning | AWS | GCE |
| --- | --- | --- | --- |
| `name` | a glob over the vendor's image name | yes | yes |
| `family` | the vendor's own family token | refused | yes (`almalinux-10`) |
| `version` | the major version; a container's tag | refused | refused |
| `architecture` | `x86_64` or `arm64` | yes | yes, value mapped |
| `publisher` | who owns the image: account ids, project ids, a registry namespace | the owners | the projects |
| `state` | `available` | yes, forced when unset | `READY`, forced when unset |
| `virtualization`, `root_device` | the EC2 particulars (`hvm`, `ebs`) | yes | refused |
| `tags` | a tag or label per key (`tag:<k>` reads into it) | `tag:<k>` | `labels.<k>` |
| `newest` | take the latest match; false refuses an ambiguous one | yes | yes |
| `native` | passed to the runtime verbatim, never translated | EC2 filter names | image fields |

The old spellings still read (`owners`, `root_device_type`,
`virtualization_type`, `most_recent`, and the nested `filters:` form);
any other key is refused by name, with where it was written.

**The stack.** An OS builder's runtime entry resolves its effective
query in one place, `image_query()` in
[`os_builder_runtime_config.py`](../packages/base/src/cs_image_system/base/models/os_builder_runtime_config.py):

1. the release catalog's block for the runtime's type, for the family
   (the generic entry, then the entry naming this version), read from
   that runtime's own plugin's part, whether the type is written bare or
   qualified;
2. the tree catalog's blocks for the family: its generic entry, then the
   entry naming this version; within one entry, the block under the
   runtime's bare word, then the blocks under its qualified words (one
   for each of its namespaces); each block landing on what is below it
   key by key;
3. the OS builder's own `query` (section 5), landing on that;
4. the runtime entry's `query` (5.1), landing on that;
5. the publishers declared anywhere (the OS builder's `owners`, the
   runtime's `default_owners`, the entry's `owners`, in that order,
   deduplicated) replace the catalog's `publisher`; `name` and `family`
   are two ways to say which image, so a layer that says one clears the
   other from the layers below (a tree that names the image under a
   catalog block that names the family asks by name alone; write both at
   one level to AND them);
6. the runtime translates the result. `image_id` on the entry
   short-circuits the stack: a pinned entry needs no query.

A runtime type with no block in either layer and no declared query is
refused by `validate`: `OS builder '<name>' on runtime <rt> (<type>): no
image source: the image-source catalog has no \`<type>\` block for family
'<family>' <version> ... declare one in cfg/image-sources.yml, or on the
entry, or pin \`image_id\``. A key the runtime cannot translate is refused
the same way, naming the key and the keys the runtime does translate; a
cloud particular the vocabulary does not name goes under `native:`. Every
entry that passes is printed, one INFO line in both vocabularies: `image
source: OS builder 'basic-rh-10' on runtime aws-east2-runtime (aws):
name=AlmaLinux OS 10*x86_64*, publisher=['764336703387'], ... ->
{'owners': [...], 'filters': {...}}`.

**The fingerprint** (OPERATIONS "When an image bakes") hashes the
EFFECTIVE query, so a source that moves in the catalog re-bakes the base
exactly as a moved declaration does. The query is hashed in the system's
vocabulary, so a tree whose lineage records predate the catalog finds
every base image's fingerprint moved once; `lineage restamp` re-stamps
standing builds without a bake
([the change that introduced it](CHANGES.md#s106)).

**An override, landing on the catalog's value.** The release's `ubuntu`
block names a loose pattern; a tree that wants one release's gp3 line
writes only the key it changes, and the publisher stays the catalog's:

```yaml
os_builders:
  - name: ubuntu-24
    type: ubuntu
    family: ubuntu
    family_version: 24
    runtimes:
      - name: aws-ubuntu-24
        image_builder: pckr-ebs-ans
        query:
          name: "ubuntu/images/hvm-ssd-gp3/ubuntu-noble-24.04-amd64-server-*"
```

### 5a.1 How to add an image source

**A vendor family the release's catalog does not cover on one runtime.**
GCE's Ubuntu families are named by release (`ubuntu-2404-lts-amd64`), not
by major version, so the release declares none. A tree that bakes Ubuntu
24 on GCE declares it:

```yaml
# cfg/image-sources.yml
image_sources:
  - family: ubuntu
    versions: ["24"]
    sources:
      gcloud:
        publisher: ["ubuntu-os-cloud"]
        family: "ubuntu-2404-lts-amd64"
```

Then `validate` (or any run) proves it resolved, in the line it prints
for the entry: `image source: OS builder 'ubuntu-24' on runtime
gcloud-east1 (gcloud): family=ubuntu-2404-lts-amd64,
publisher=['ubuntu-os-cloud'] -> {'projects': ['ubuntu-os-cloud'],
'terms': {'family': 'ubuntu-2404-lts-amd64', 'status': 'READY'}, ...}`.
Without the entry the same command refuses the OS builder with `no image
source: the image-source catalog has no \`gcloud\` block for family
'ubuntu' 24`.

**A family of the tree's own.** A team's golden image is a RHEL rebuild
with its own name; it is treated as `rhel` everywhere (the type is
defaulted, the bake user is `ec2-user`, the session agent takes the yum
path, the mod tests run on `almalinux:10` since the entry has no `docker`
block of its own) while its query is its own:

```yaml
# cfg/image-sources.yml
image_sources:
  - family: rhel-from-ops
    is: rhel
    versions: ["10"]
    sources:
      aws:
        publisher: ["self"]
        name: "ops-rhel10-golden-*"
        root_device: ebs

# cfg/os-builders.yml
os_builders:
  - name: ops-el10
    family: rhel-from-ops          # no `type`: rhel is the one type that serves what it is
    family_version: 10
    runtimes:
      - name: aws-ops-el10
        image_builder: pckr-ebs-ans
```

The validate line: `image source: OS builder 'ops-el10' on runtime
aws-east2-runtime (aws): name=ops-rhel10-golden-*, publisher=['self'],
root_device=ebs -> {'owners': ['self'], 'filters': {'name':
'ops-rhel10-golden-*', 'root-device-type': 'ebs', 'state': 'available'},
'most_recent': True}`. Declaring `type: debian` on that builder is refused
at load: `family 'rhel-from-ops' is 'rhel' (the image-source catalog),
which type 'debian' does not serve`.

## 6. `cfg/image-builders.yml`

Key: `image_builders`. An image builder produces an image on one runtime
from a base or an instance image. Model: `ImageBuilderModel`
([`image_builder_model.py`](../packages/base/src/cs_image_system/base/models/image_builder_model.py)),
which each image builder plugin extends with fields of its own. This
section describes what is the system's: the fields every image builder
has, and examples of the builders trees declare.

The image builder every example below declares is the Packer image
builder (`type: packer`, on any runtime). It is a plugin released from
its own repository,
[cs-image-system-packer-plugin](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin),
on its own version line, and installed by the umbrella's `packer` extra.
A tree that bakes images names `packer` among its extras
(`cs-image-system[docker,packer]`, `cs-image-system[aws,okta,packer]`),
because the `docker` extra does not bring it. Without it, `validate` on a
tree that declares a Packer word refuses in one line naming
`cs-image-system[packer]`. The builder's own configuration reference,
[`docs/CONFIGURATION.md` in its repository](https://github.com/infrastructurebuilder/cs-image-system-packer-plugin/blob/develop/docs/CONFIGURATION.md),
is the one source of what is the builder's own: the word and the older
keys that still load as it (`packer-ebs`, `packer-gce` and
`packer-docker`), what a bake looks like on each runtime (the bound
runtime's answer, not the builder's), and its own fields, such as
`required_plugins`, the Packer plugins each bake names. The first three
examples below are fixtures' (this repository's, the AWS family's and
the Google Cloud family's) and still carry the older keys; a tree
written today says `packer`.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | `executable` names the builder's entry in `cfg/executables.yml` (the `packer` entry for the Packer image builder) |
| `runtime` | str | `default` | the runtime this builder bakes on |
| `default_machine_type` | str | `default` | machine type for this builder's bakes when the image's (or base image's) runtime entry names none; `default` means "not declared" and passes to the runtime's `default_machine_type`. The order is: the runtime entry's `machine_type`, else this field, else the runtime's, for base images and instance images alike |

[`cfg/image-builders.yml`](../tests/fixtures/config/cfg/image-builders.yml),
the fixture's one image builder, on its docker runtime:

```yaml
---
image_builders:
  - name: pckr-docker
    type: packer-docker
    is_default: true
    runtime: docker-fixture
    executable: packer
    required_plugins:
      - name: docker
        source: github.com/hashicorp/docker
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
```

Builders on an AWS runtime, in a tree that installs the AWS family (its
own fixture declares them in
[`tests/fixture/cfg/image-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/cfg/image-builders.yml)),
name the `amazon` and `ansible` plugins:

```yaml
---
image_builders:
  - name: pckr-ebs-ans
    is_default: true
    type: packer-ebs
    runtime: default
    executable: packer
    required_plugins:
      - name: amazon
        source: github.com/hashicorp/amazon
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
  - name: some-other-builder
    type: packer-ebs
    runtime: default
    executable: packer
    required_plugins:
      - name: amazon
        source: github.com/hashicorp/amazon
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
```

A builder on a GCE runtime, in a tree that installs the Google Cloud
family (its own fixture declares it in
[`tests/fixture/cfg/image-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/cfg/image-builders.yml)),
names the `googlecompute` and `ansible` plugins:

```yaml
image_builders:
  - name: pckr-gce-ans
    type: packer-gce
    runtime: gcloud-east1
    executable: packer
    required_plugins:
      - name: googlecompute
        source: github.com/hashicorp/googlecompute
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
```

A builder on a docker runtime (from the
[`standard-docker`](examples/standard-docker/cfg/image-builders.yml)
starter; the starters all say `type: packer`, only the frozen fixture keeps
the older keys) names the `docker` and `ansible` plugins:

```yaml
image_builders:
  - name: packer-docker
    type: packer
    is_default: true
    runtime: default
    executable: packer
    required_plugins:
      - name: docker
        source: github.com/hashicorp/docker
        version: '>= 1.0.0'
      - name: ansible
        source: github.com/hashicorp/ansible
        version: '>= 1.0.0'
```

## 7. `cfg/mod-builders.yml`

Key: `mod_builders`. A modification builder turns an image's
`modifications:` items into packer provisioners. Models:
[`ansible_models.py`](../packages/ansible-plugin/src/cs_image_system/ansible_plugin/ansible_models.py),
[`bash_models.py`](../packages/bash-mod-plugin/src/cs_image_system/bash_mod_plugin/bash_models.py).

### 7.1 `ansible`

`AnsibleBuilderModel`. Each playbook becomes one `provisioner "ansible"`
(preceded by a shell step that pins a modern Python on the target).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | `executable` names the ansible-playbook entry |
| `extra_arguments` | list[str] | `[]` | passed as the provisioner's `extra_arguments` (the system appends `-e ansible_python_interpreter=…`) |
| `ansible_connection` | str or null | null | passed to ansible as `ansible_connection=<value>` in the provisioner's `--extra-vars` (packer's ansible provisioner has no option for it); normally unset |
| `expect_disconnect` | bool | `false` | the provisioner's `expect_disconnect` |
| `configuration_user` | str or null | null | when set, the provisioner's `user` for this builder's items, beating the bake-user order (5.1.1): the one place a modification connects as someone other than the bake user. Unset, the `user` comes from the runtime's bake ssh user |

Every string the ansible builder writes into a provisioner
(`playbook_file`, `user`, each `extra_arguments` entry, the
`--extra-vars` string that carries `ansible_connection`) is escaped as an HCL string: backslash and `"` are
escaped and packer's `${` / `%{` are doubled, so a value reaches ansible
literally and a `"` cannot break the build file. A relative playbook
path that does not exist is refused at generation, before packer runs:
`modification '<name>': playbook '<path>' does not exist (a relative path
is read from the configuration root)`.

### 7.2 `bash-remote`

`BashBuilderModel`. An item becomes one `provisioner "shell"` block, two
when it carries both `scripts` and inline lines (packer forbids both
arguments in one block). An `ensure` whose lists are all empty is refused
at load.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | |
| `execute_command` | str or null | null | the provisioner's `execute_command`, the way to change how an item's script is invoked; it cannot carry packer's own `{{ .Path }}` syntax, since every configuration string is rendered as a Jinja template at load. Refused together with `configuration_user` |
| `configuration_user` | str or null | null | when set, each item's lines run as this user: the provisioner's `execute_command` becomes `chmod +x {{ .Path }}; sudo su - <user> -c '{{ .Vars }} {{ .Path }}'` (the plugin writes it after the load, so packer's syntax survives), and the bake user only launches them. Declaring it with `execute_command` is refused at load (`` mod builder '<name>': `configuration_user` and `execute_command` both say how the script runs; declare one ``) |
| `environment_vars` | list[str] | `[]` | the provisioner's `environment_vars` |
| `expect_disconnect` | bool | `false` | emitted as `expect_disconnect = true` on every block of the builder's items when set |
| `extra_arguments` | | | **refused** as an unknown key; change the invocation with `execute_command` ([when this changed](CHANGES.md#s63)) |

### 7.3 The modification item (inside an image's `modifications:`)

`ModItemModel`
([`moditem_type.py`](../packages/base/src/cs_image_system/base/models/moditem_type.py))
plus the builder type's fields. The item's `type` names a mod builder
(its name, one of its `aliases:`, `default`, or omitted = the default
mod builder). With no mod builder marked `is_default: true`, an item
that omits `type` is refused at load: the builder-list check says `No
default builder found in mod_builder list.`, and an item that reaches the
orchestrator anyway is refused with `` modification '<name>' names no
builder (`type`) and no mod builder is `is_default: true`; name one with
`type:` or mark a default ``. Whatever the item writes, the loader
rewrites `type` to the builder's own name, so every later reader (the
image builder looks mod builders up by name) sees one spelling; an
unknown name is refused at load. The builder's type decides which item
model applies.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `name` | str | required | unique within the image |
| `type` | str | `default` | the mod builder |
| `description`, `aliases`, `tags` | | | as elsewhere |
| `config` | mapping | `{}` | free-form. It is **part of the build's content hash** (a change re-bakes the image) and available to templates as `{{ this.config.x }}`; it is **not** passed to ansible or to the shell. |
| `playbooks` (ansible) | list[str] | `[]` | the playbooks this item runs, in order, paths relative to the configuration root (the builder has no playbooks of its own). **Required in effect**: an item with no playbooks has nothing to modify with (`config:` alone provisions nothing) and is refused at load, by name |
| `script` (bash-remote) | list[str] | `[]` | inline shell lines, run in order (no templating; literal) |
| `scripts` (bash-remote) | list[str] | `[]` | script files, relative to the configuration root (resolved against the working directory, which the load sets to the root), copied beside the packer root |
| `ensure` (bash-remote) | mapping | `{}` | declarative, idempotent steps: `packages: [..]`, `files: [{path, content, mode (0644)}]`, `services: [..]` (enabled and started), `commands: [{run, unless}]` (run only when `unless` fails); any other key is refused, and every entry's shape is checked at load (a list where a list belongs, `path` and `run` present, a mode of three or four octal digits, not every kind empty). An unquoted `mode: 0644` is read by YAML as 420 and rendered back as `0644`; an unquoted `644` is refused. Packages install with the first of `dnf`, `yum`, `apt-get` the host has |

A bash-remote item must give at least one of `script`, `scripts`,
`ensure`. An item with only `ensure` is recorded as `idempotent: declared`;
one with `script`/`scripts` as `idempotent: unknown`.

The on-image mods bundle (`/opt/csis/mods/NN-<item>/`, replayed by
`csis-mods rerun`) carries a bash item's script files and an `inline.sh`
holding its guarded `ensure` lines followed by its `script` lines, the
order the bake runs them, so a rerun re-applies the declarative form too.

**An ansible item with only `config:`** is refused at load, by name (`ValueError`:
an item with no playbooks has nothing to modify with; nothing reads the
item's `config`). A bash item with only `config:` is refused the same way.

[`cfg/mod-builders.yml`](../tests/fixtures/config/cfg/mod-builders.yml):

```yaml
---
mod_builders:
  - name: ansible-default
    is_default: true
    type: ansible
    executable: ansible-playbook
    config:
      key1: value1
      key2: value2
  - name: bash-remote
    aliases:
      - bash
    is_default: false
    type: bash-remote
    executable: bash
    config:
      some_unknown_mod_builder_setting: "{{ ENV.USER }} and some_value"
```

Items, from the AWS family's fixture,
[`tests/fixture/images/image1.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/images/image1.yaml)
(the items are the core's: they read the same on any runtime; this
repository's fixture carries one of each type on its container image,
in [`images/image5.yaml`](../tests/fixtures/config/images/image5.yaml)):

```yaml
    modifications:
      - name: dask-setup-jeffy
        type: ansible-default
        playbooks:
          - setup_dask.yml
        config:
          dask_version: "2023.9.1AA"
          jupyterlab_extension: true
      - name: derivative-setup
        type: bash-remote
        script:
          - "echo 'derivative setup'"
          - "sudo mkdir -p /opt/derivative && echo 1.0.0 | sudo tee /opt/derivative/VERSION"
        scripts:
          - mod_image.sh
        ensure:
          packages: [git]
          files:
            - path: /etc/derivative.conf
              content: "version=1.0.0\n"
              mode: "0644"
          commands:
            - run: "sudo mkdir -p /opt/derivative/data"
              unless: "test -d /opt/derivative/data"
        config:
          derivative_version: "1.0.0"
```

## 8. `cfg/instance-builders.yml` and `cfg/storage-builders.yml`

### 8.1 Instance builders

Key: `instance_builders`. One terraform root per builder. Every type
subclasses tofu-roots' provider-neutral `TofuInstanceBuilderModelBase`
([`tofu_models.py`](../packages/tofu-roots/src/cs_image_system/tofu_roots/tofu_models.py))
and has the fields below: `tofu-docker` (a container on a `docker`
runtime, the docker plugin's instances part:
[`instances/model.py`](../packages/docker-plugin/src/cs_image_system/docker/instances/model.py)),
`tofu` (an EC2 instance on an `aws` runtime, `TofuInstanceBuilderModel`;
the AWS family's, in its repository:
[`tf_instance_models.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/src/cs_image_system/aws_tofu_ebs_instance_plugin/tf_instance_models.py),
described in
[its `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md#the-tofu-instance-builder))
and `tofu-gce` (GCE; the Google Cloud family's, in its repository:
[`tf_gcp_models.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/src/cs_image_system/gcloud_tofu_plugin/tf_gcp_models.py)).
A `tofu-docker` root names no address of its own: the runtime's daemon rides
in the environment of every tofu process the root runs, and the root calls
the release's `tfmodules/docker_container`, which declares the container
with `must_run = false` and the restart policy `unless-stopped`, so the power
state stays the operator's. With no `state_configuration` it inherits the
runtime's, which for a tree with no cloud is a `local` backend.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | |
| `executable` | str or null | `tofu` | the tofu/terraform entry |
| `runtime` | str | `default` | the runtime instances stand on |
| `required_plugins` | list | `[]` | terraform providers: `{name (required), version (required), source, config}`; `config` is accepted and not read by the storage and instance builders (only the Okta workspace reads a provider's config) |
| `state_configuration` | str | `default` | the state backend of this root; `default` inherits the runtime's, else the default backend |

[`cfg/instance-builders.yml`](../tests/fixtures/config/cfg/instance-builders.yml)
(no `state_configuration`: the root inherits its runtime's, `local-dev`):

```yaml
---
instance_builders:
  - name: tofu-docker
    type: tofu-docker
    is_default: true
    runtime: docker-fixture
    executable: open-tofu-1
    required_plugins:
      - name: docker
        source: kreuzwerker/docker
        version: '>= 3.0.0'
```

An AWS instance root, in a tree that installs the AWS family (its own
fixture declares it in
[`tests/fixture/cfg/instance-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/cfg/instance-builders.yml)):

```yaml
instance_builders:
  - name: open-tofu
    type: tofu
    is_default: true
    runtime: aws-east2-runtime
    executable: open-tofu-1
    required_plugins:
      - name: aws
        source: hashicorp/aws
        version: '>= 4.0.0'
    state_configuration: s3-east2
```

A GCE instance root, in a tree that installs the Google Cloud family
(its own fixture, in
[`tests/fixture/cfg/instance-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/cfg/instance-builders.yml),
binds it to its `gcs` backend; a tree may as well keep it on `s3`, as
the reference configuration does):

```yaml
instance_builders:
  - name: tofu-gce
    type: tofu-gce
    runtime: gcloud-east1
    executable: open-tofu-1
    state_configuration: gcs-east1
```

### 8.2 Storage builders

Key: `storage_builders`. One terraform root per builder; each realizes one
kind of storage on one runtime. Models:
[`storage/model.py`](../packages/docker-plugin/src/cs_image_system/docker/storage/model.py)
(the docker plugin's storage part);
[`tf_storage_models.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-tofu-ebs-instance-plugin/src/cs_image_system/aws_tofu_ebs_instance_plugin/tf_storage_models.py)
(the AWS family's, in its repository);
[`tf_gcp_models.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-tofu-plugin/src/cs_image_system/gcloud_tofu_plugin/tf_gcp_models.py)
(the Google Cloud family's, in its repository).

Fields common to every storage builder (`TofuStorageBuilderModel`):

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | |
| `executable` | str or null | `tofu` | |
| `runtime` | str | `default` | |
| `required_plugins` | list | `[]` | terraform providers, as above |
| `state_configuration` | str | `default` | |
| `variables` | mapping | `{}` | typed inputs to the module call (below); a misspelt key is refused |

Per type:

| Type | Capability token | Attachment | POSIX | Own fields | `variables` keys |
| --- | --- | --- | --- | --- | --- |
| `tf-gcp-pd` | `pd` | single instance | yes | `size: int = 100`, `disk_type: str = pd-balanced` | `tags` (emitted as labels) |
| `tf-gcp-filestore` | `filestore` | many | yes | `tier: str = BASIC_HDD`, `capacity_gb: int = 1024` | `tags` |
| `tf-gcp-gcs` | `gcs` | many | no | `bucket_name: str` (required), `location: str or null` | `tags` |
| `tf-docker-volume` | `volume` | many | yes | none | `driver: str`, `driver_opts: mapping`, `tags` (emitted as labels) |

The AWS family's three, `tf-aws-ebs` (capability `ebs`, one instance at
a time), `tf-aws-efs` (`efs`, many) and `tf-aws-s3` (`s3`, many, no
POSIX ownership), with their own fields, their `variables` keys and the
lifecycle declarations they accept, are in the one reference for them,
[the AWS family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md#the-aws-storage-builders).

`variables.tags` are builder-wide default tags; a storage item's own tags
win key by key. Every other variable is passed only when set, so the
module's default applies otherwise. What the builder derives from the
storage item (name, groups, lifecycle, restore snapshot, placement) always
wins over `variables`.

The capability token is what a base image lists under `storage_types`.
Attachment cardinality is enforced: two instances attaching one `ebs` or
`pd` storage is refused.

**Lifecycle declarations** (`lifecycle:` on a storage item, section 11.4)
are validated by the builder. Of the AWS family's, `tf-aws-efs` and
`tf-aws-s3` accept one, each with its own keys (its reference, above,
lists them); every other builder refuses a `lifecycle`.

The requested state of a storage (`active`, `archived`, `destroyed`) is
realized by the builder: on AWS, archived EBS is a tag-named snapshot with
the volume gone, and restore recreates it from the snapshot. A docker
volume is `active` or `destroyed` (destroyed removes the volume WITH its
data); it has no snapshot, so `archived` is refused. The platform mounts a
docker volume (the storage builder declares `platform_mounts`), so the
launch script formats and mounts nothing: it makes the group's subtree on
the volume and sets its owner and mode. A volume's labels cannot change in
place, and a change to them would replace the volume with its data, so the
module ignores them after creation.

[`cfg/storage-builders.yml`](../tests/fixtures/config/cfg/storage-builders.yml)
(the root inherits its runtime's backend, `local-dev`):

```yaml
---
storage_builders:
  - name: docker-volume
    type: tf-docker-volume
    is_default: true
    runtime: docker-fixture
    executable: open-tofu-1
    variables:
      tags:
        project: MyProject
```

AWS storage roots, in a tree that installs the AWS family (its own
fixture declares these in
[`tests/fixture/cfg/storage-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/cfg/storage-builders.yml),
on its `s3-east1` backend):

```yaml
storage_builders:
  - name: aws-efs
    type: tf-aws-efs
    executable: open-tofu-1
    runtime: aws-east2-runtime
    state_configuration: s3-east1
    variables:
      performance_mode: generalPurpose
      encrypted: true
  - name: aws-ebs
    type: tf-aws-ebs
    executable: open-tofu-1
    is_default: true
    runtime: aws-east2-runtime
    state_configuration: s3-east1
    size: 100
    variables:
      volume_type: gp3
      encrypted: true
  - name: aws-s3
    type: tf-aws-s3
    executable: open-tofu-1
    runtime: aws-east2-runtime
    state_configuration: s3-east1
    bucket_name: noscsb-csis-test-514190660293-default-bucket
```

GCE storage roots, in a tree that installs the Google Cloud family (its
own fixture declares these in
[`tests/fixture/cfg/storage-builders.yml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/cfg/storage-builders.yml),
on its `gcs` backend):

```yaml
storage_builders:
  - name: gcp-pd
    type: tf-gcp-pd
    executable: open-tofu-1
    runtime: gcloud-east1
    state_configuration: gcs-east1
    size: 30
    disk_type: pd-standard
  - name: gcp-gcs
    type: tf-gcp-gcs
    executable: open-tofu-1
    runtime: gcloud-east1
    state_configuration: gcs-east1
    bucket_name: csis-sandbox-86233086783-default-bucket
```

## 9. `cfg/group-builders.yml`

Keys: `group_builders` and `user_builders`. Two identity plugins answer
to them. The posix-identity plugin (type `posix`) is in this repository,
and its fields are below. The Okta identity plugin (types `okta-tf` and
`okta-tf-ro`) is released from its own repository,
[cs-image-system-okta](https://github.com/infrastructurebuilder/cs-image-system-okta),
and installed with the `okta` extra
([OPERATIONS.md, "Installing a release"](OPERATIONS.md#installing-a-release)).
Its fields moved with it: the one source for them is
[the Okta plugin's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md),
and this section keeps only a short description of each Okta builder,
linking the table that holds its fields. Models:
[`okta_tf_models.py`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/src/cs_image_system/okta_opa_plugin/okta_tf_models.py)
and
[`okta_tf_workspace.py`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/src/cs_image_system/okta_opa_plugin/okta_tf_workspace.py)
in the Okta plugin's repository;
[`posix_models.py`](../packages/posix-identity-plugin/src/cs_image_system/posix_identity_plugin/posix_models.py);
and the kit's
[`group_builder.py`](../packages/base/src/cs_image_system/base/models/group_builder.py)
and
[`user_builder.py`](../packages/base/src/cs_image_system/base/models/user_builder.py).

### 9.1 The Okta terraform workspace (shared by group and user builders)

Every `okta-tf` and `okta-tf-ro` builder, group or user, owns one
terraform root and carries the fields of `OktaTfWorkspaceModelMixin`: the
Okta org and the OPA team (`org` and `team`, both required), the OPA API
key pair (`key` and `secret`; left at `default` they are filled from
`TF_VAR_<team>_key` and `TF_VAR_<team>_secret`, where `<team>` is the
team with every non-alphanumeric character replaced by `_`), the OPA API
host, the Okta base URL, the managed users' default status, the
terraform providers, and the state backend of the identity roots
(`state_configuration`). The table, with each field's type, default and
allowed values, is
[section 1 of the Okta plugin's configuration reference](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md#1-the-okta-terraform-workspace-shared-by-group-and-user-builders).
A `posix` builder has none of these fields: it owns no terraform root and
needs no credential.

### 9.2 Group builders

`OktaGroupBuilderModel`; types `okta-tf` (managed OPA groups) and
`okta-tf-ro` (lookups of existing Okta groups only). Beside the fields
every builder shares (4.1) and the workspace's (9.1), it takes the login
project's gateway selector and account discovery, the team's workload
connection and role (which make it keep one CI login policy per managed
group), and, required on `okta-tf`, `posix:`: the `type: posix` group
builder that makes these groups exist on their machines, or `none`. For
every managed group it emits the OPA user and admin groups, a resource
group, a login project, the user and admin security policies and one
attachment per member and per admin; base images that declare
`identity_types: [okta]` get the OPA server agent baked, dormant, and an
instance image activates it for its owning group. The fields and the
emission in full are
[section 2 of the Okta plugin's configuration reference](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md#2-group-builders).

`PosixGroupBuilderModel`; type `posix` (the posix-identity plugin): the
groups exist on their machines, created at the bake with their gid,
their members' accounts reconciled at launch. A group's gid is its
`gid:` when it declares one; a group without one is given the lowest free
id of the builder's `id_pool`, one that no group or user holds, declares
or once held, and the id is recorded in `meta-state/ids.yaml` by the
first applying run or `--commit` dry run, after which it never changes
(a plain dry run shows the id it would give and records nothing). A
POSIX group whose name an external identity also holds (one whose ids
come from an outside service; no shipped plugin reports its ids yet)
takes that identity's id instead, and draws nothing. Why an id never moves, the
order in which a name's id is decided, what happens to a removed name's
id and what `validate` refuses are stated once, in
[OPERATIONS.md, "Ids are recorded once"](OPERATIONS.md#ids-are-recorded-once).
Common builder fields (4.1) plus:

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `shell` | str | `/bin/bash` | the login shell of the accounts this builder's users get |
| `admin_sudo` | bool | `true` | the group's `admins` may run anything as root without a password (their accounts have none: keys only); `false` leaves sudo to the operator |
| `id_pool` | [int, int] | `[3000, 59999]` | the first and last id a group without a `gid:` may be given; the first at least 1024 and below the last, refused at load otherwise. The POSIX builders may share one pool; a pool that overlaps an external identity's pool, or lies over an id another identity has recorded, is refused at `validate`. A recorded id that a narrowed pool leaves outside is kept, and `validate` notes it. The rule: [OPERATIONS.md, "Ids are recorded once"](OPERATIONS.md#ids-are-recorded-once) |

The `dummy` plugin registers a `dummy` group builder and a `dummy` user
builder as the extension template. Each takes `org` and `team`, both
required, validated at load and read by nothing (the example shape of what
a provider needs). `key`, `secret` and `api_host` are unknown keys on
the dummy group builder, refused at load, so the template never suggests
a credential in the tree. No tree declares either builder; a declared
one loads, validates and runs the identity lifecycle, the group builder
writing nothing and the user builder one comment-only file under its own
root,
`generated/identity/<builder>/user-generation/<builder>-user-generation-users.tf`.
See the
[dummy plugin's README](../packages/dummy-plugin/README.md).

### 9.3 User builders

Every user builder carries the kit's `UserBuilderModel` fields, beside
the fields every builder shares (4.1):

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `default_user_email_template` | str | `{{ user.name }}` | the email of a user that declares none; `user` is the user being rendered |
| `default_user_description_template` | str | `User {{ user.name }} / {{ user.email }}` | the description of a user that declares none |
| `email_as_username` | bool | `true` (`false` on `posix`) | when true a user's `name` must equal its `email` (case-insensitive); a blank name is set from the email; a mismatch aborts the load |
| `email_domain` | str | none | the fragment `default_user_email_template` renders with (`{{ builder.email_domain }}`); the value that is encrypted in the live tree, so a derived address carries the ciphertext (section 13) |

The Okta plugin's `OktaUserBuilderModel`; types `okta-tf` (managed:
an `okta_user` resource plus a lookup) and `okta-tf-ro` (lookup only;
`managed: true` on a user is refused), with the workspace's fields (9.1).
The Okta login of an emitted user is its email; lookups search
`profile.login` by that email. The Okta user builders' table is
[section 3 of the Okta plugin's configuration reference](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md#3-user-builders).

`PosixUserBuilderModel`; type `posix` (the posix-identity plugin): users
as POSIX accounts, each with a user-private group of the same name and
id. A user's uid is its `uid:` when it declares one; a user without one
is given an id from the builder's pool as a group is (9.2), and its
private group takes the same id. The fields every builder shares (4.1)
and every user builder's (above) plus:

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `id_pool` | [int, int] | `[3000, 59999]` | the first and last id a user without a `uid:` may be given; the same rules as the group builder's `id_pool` (9.2), and the same rule: [OPERATIONS.md, "Ids are recorded once"](OPERATIONS.md#ids-are-recorded-once) |

### 9.4 Example

[`cfg/group-builders.yml`](../tests/fixtures/config/cfg/group-builders.yml)
of the frozen fixture, whose identity is POSIX, in short:

```yaml
---
group_builders:
  - name: posix-local
    is_default: true
    type: posix
user_builders:
  - name: posix-users
    is_default: true
    type: posix
```

An Okta example is
[section 4 of the Okta plugin's configuration reference](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/docs/CONFIGURATION.md#4-example),
and the `standard-aws` starter's
[`cfg/group-builders.yml`](examples/standard-aws/cfg/group-builders.yml)
is one written to be copied, every decision marked.

## 10. `cfg/state-backends*.yml`

Key: `state_backends`. Three types exist: `local`, model `LocalStateBuilderModel`
([`local_state_models.py`](../packages/local-state-plugin/src/cs_image_system/local_state_plugin/local_state_models.py)),
in this repository; `s3`, model `TofuS3StateBuilderModel`
([`tf_s3_state_models.py`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/src/cs_image_system/aws_state_plugin/tf_s3_state_models.py)),
which comes with the AWS family from its own repository; and `gcs`, model `GcsStateBuilderModel`
([`gcs_state_models.py`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/packages/gcloud-state-plugin/src/cs_image_system/gcloud_state_plugin/gcs_state_models.py)),
which comes with the Google Cloud family from its own repository.
A type is a plugin: a model plus a *kind* that renders a root's location,
its backend file and a consumer's data source (the S3 plugin's README,
[in the AWS family's repository](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/packages/aws-state-plugin/README.md),
has the recipe). Every terraform root names one backend through
`state_configuration`, or inherits its runtime's, or takes the default;
roots on different types read each other's state through
`terraform_remote_state` all the same. A root's state file is
`<root name>.tfstate` under the backend's prefix or directory for the `s3`
and `local` types, and `<prefix>/<root name>/default.tfstate` for `gcs`;
the root name is lowercased with `-`, `.`, `:`, `+`, `/`, `\`, `@` and
spaces replaced by `_` (other characters pass through).

**Where a root's state lives.** A configured root keeps its state
in exactly one *location*, the tuple (backend type, container, key): a
bucket and an object key for `s3` and `gcs`, a directory and a file name
for `local`, compared as written after the key is normalised. No two roots
may write the same state object. The
backend a root uses resolves through a chain: the root's own
`state_configuration` when it names a backend, else its runtime's
`state_configuration` (declared on both runtime types: "everything on this
runtime keeps its state in that bucket"), else the single backend marked
`is_default`. "Names a backend" means a value outside the loader's absent
sentinels (`default`, `self`, empty, unset). `none` is refused at
`validate` rather than read as one of them: it would put the root's state
on the default backend, the opposite of what it says, and there is no "no
state backend" -- declare one of type `local` for state on disk (1.2). The key prefix is normalised
before anything is emitted or compared -- repeated slashes collapsed,
leading and trailing ones stripped, case kept, `.` and `..` refused -- so
the doubled slash can never reach a `.tfbackend.hcl`. The operator's
examples, which are the test:

| Root | Declared location | Collides? |
| --- | --- | --- |
| A | `BUCKET1/abc` | no |
| B | `BUCKET2/xyz` | no, different bucket |
| C | `BUCKET1//xyz` | no, and normalises to `BUCKET1/xyz` |
| D | `BUCKET1/xyz` | **yes, with C** |

`validate` resolves every root's location from the declarations alone and
refuses a collision before anything is emitted: two backends whose bucket
and normalised prefix match, two root names that collapse under the state
file naming (`aws-ebs` and `aws_ebs` both become `aws_ebs.tfstate`), or a
`//` against a `/`. It also refuses a root bound twice to different
backends. A backend name declared twice, and more than one `is_default`,
are refused earlier, when the configuration loads, with the loader's own
messages. Every run records each root's resolved location in
`meta-state/state-locations.yaml`; a later run whose resolution differs
from the record is refused while the records show live resources in that
root (a storage not destroyed, a group or user the identity read-model
attributes to it, an instance pinned to a build), because the new location
is empty and the next plan would create everything again. A root with
nothing deployed moves freely. The escape is the operation
`run --no-dry-run … --migrate-state <root>` (OPERATIONS, "Where state
lives"); there is no flag that merely proceeds past the refusal. The
fixture binds its docker roots, through their runtime, to the `local`
backend `local-dev`, the default, and declares a second `local` backend,
`local-2`, that its second docker runtime names (it has no identity
root: its groups are POSIX ones, and no cloud root since the AWS family
moved to its own repository, whose fixture binds its roots to two `s3`
backends); the live configuration keeps every root on its default
backend by decision.

### `s3`

An S3 bucket, registered by the AWS family's `aws-state-plugin`, so a
tree can declare it only when the AWS family is installed (the `aws`
extra). A root's state is an object under the backend's key prefix, and
the location a run records is `s3://<bucket>/<key>/<root name>.tfstate`;
locking is S3's own lockfile. Its fields (the bucket, the key prefix, the
region, the AWS profile, encryption and locking, and the S3 backend's
other arguments, which are passed through to OpenTofu when declared),
what it refuses at load (static keys among them: a tree names a profile
or a role to assume, never a key), what the backend file and a
consumer's data source carry, and an example are in the one reference
for them,
[the AWS family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/docs/CONFIGURATION.md#the-s3-state-backend).
This repository's fixture declares no `s3` backend; the reference
configuration keeps every root, its GCE roots included, on S3 by the
standing decision. As for every type, a root's `state_configuration`
may name a backend by its `name` or by one of its `aliases`.

### `local`

A state file on disk: no cloud, no credentials, so a developer or a test
can run a real `tofu init` against it. The live configuration keeps every
root on S3 by the standing decision. It is this repository's fixture's
only backend type: its docker roots keep their state in `local-dev`, and
its golden carries that backend's files.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| common builder fields (4.1) | | | `is_default` marks the backend `default` resolves to |
| `path` | str | `state` | a directory, relative to the configuration root or absolute; non-empty; a `.` or `..` segment inside a longer path and a bare `/` are refused at load, while `.` alone (the configuration root) is accepted, so that one directory has one spelling: `a/../b` and `b` cannot be two locations to the collision check, and `/` cannot render `//<root>.tfstate` |
| `executable` | str or null | null | the `cfg/executables.yml` entry these roots run; when declared `validate` refuses a name that is not in the list, and the entry is version-checked like any other; unset, nothing is checked |

A root's location is `local://<directory>/<root name>.tfstate`. The backend
file and a consumer's data source carry one setting, `path`: the absolute
directory as declared, or a relative one rewritten from the root
directory's fixed depth (`../../../../<directory>/<root name>.tfstate`,
since a root sits at `generated/<lifecycle>/<root>/<phase>/`), so the
emission names no absolute path of the machine that generated it.

[`cfg/state-backends-3.yml`](../tests/fixtures/config/cfg/state-backends-3.yml):

```yaml
---
state_backends:
  - name: local-dev
    type: local
    path: state
```

### `gcs`

A Google Cloud Storage bucket, registered by the Google Cloud family's
`gcloud-state-plugin`, so a tree can declare it only when the Google Cloud family is
installed. A root's state is an object under the bucket's prefix, one
prefix per root, and the location a run records is
`gcs://<bucket>/<prefix>/<root name>/default.tfstate`. Its fields (the
bucket, the prefix, the identity and the encryption keys), what the
backend file and a consumer's data source carry, and an example are in
the one reference for them,
[the Google Cloud family's `docs/CONFIGURATION.md`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/docs/CONFIGURATION.md#the-gcs-state-backend).
This repository's fixture declares no `gcs` backend; the reference
configuration keeps its GCE roots on the S3 backend by the standing
decision.

## 11. The collections

Every item has the `RootItem` fields
([`root_item.py`](../packages/base/src/cs_image_system/base/models/root_item.py)):
`name` (required), `type`, `description`, `aliases`, `tags`
(mapping[str, str]) and `config` (mapping). Item names are normalized like
builder names. Templates in an item's fields see the item as `this` and
under its own kind (`{{ group.name }}`, `{{ user.name }}`,
`{{ image.name }}`), and see a resolved foreign key as the object
(`{{ image.name }}` inside an instance is the instance's image).

### 11.1 `base_images/`

Model `BaseImage`
([`base_image.py`](../packages/base/src/cs_image_system/base/models/base_image.py)):
`name`, `type` (image builder), `os` (OS builder) **or** `source_image`
(exactly one), `auto_update`, `is_default`, `primary_disk_size`,
`variables`, `tags`, `runtimes` (entries with `runtime`, `image_builder`,
`ssh_username`, `tests`, `auto_update`, `image_identifier`, `machine_type`,
`tags`, `owners`), `description`, `identity_types`, `storage_types`,
`admin_user`, `admin_public_keys`, `tests`. The collection is registered
as base-only and **the loader does not read it**. Declare base images as
OS builders (section 5). This repository's fixture declares none; the
AWS family's fixture keeps an inert one,
[`tests/fixture/base_images/base-images1.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/base_images/base-images1.yaml).

### 11.2 `images/`

Model: `Image`
([`image.py`](../packages/base/src/cs_image_system/base/models/image.py)).
An instance image: a base (or another instance image) plus modifications,
owned by exactly one group.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | the series name |
| `type` | str | `default` | the primary image builder |
| `source_image` | str | required | an OS builder name (a base image) or another image's name; the chain must end at an OS builder |
| `group` | str or null | null | the owning group; required for any image an instance uses; its builder's identity type must be one the root base declares |
| `runtimes` | list | required, at least one | one entry per image builder that bakes this image (11.2.1); one bake per runtime |
| `modifications` | list | `[]` | modification items (7.3) |
| `tests` | mapping | `{}` | in-bake and `post_bake` assertions (5.3) |
| `parent_policy` | str | `pinned` | `pinned`: bake from the pinned parent build until an explicit `upgrade image`; `follow`: a newer parent head re-bakes this image and moves the pin |
| `retention` | mapping or null | null | `{keep: N}`: the newest N builds per runtime survive the closing `retention` lifecycle; null uses the runtime's `retention_keep` |
| `release` | mapping or null | null | `{model: <name>}`: a build whose post-bake tests pass in a run is released for that model by the same run's `release` lifecycle |
| `is_default` | bool | `false` | |
| `architecture` | str | the OS builder's, else `x86_64` | |
| `primary_disk_size` | str or int | the OS builder's `default_primary_disk_size`, else 200 | GB |
| `variables` | mapping | `{}` | packer variables: each entry becomes a `variable` of the image builder's roots, in every block's `-vars.pkr.hcl`, typed by its value (`string`, `number`, `bool`) with the value as its default. A list, a mapping, or a name packer cannot take (a letter or `_` first, then letters, digits, `_`, `-`) is refused at generation naming the image and key; two images of one builder declaring the same name are refused by the collector (`Packer variable '<name>' redefined with different attributes in workspace '<builder>'`). Nothing a configuration writes today references `var.<name>`, so a declared variable is carried but not yet consumed by any provisioner |
| `tags` | mapping[str, str] | `{}` | tags on the baked image |
| `description` | str or null | `Image <name> from source image <source_image>` | |
| `auto_update` | bool or null | null | accepted; updates apply to base images only |
| `auto_generate_storage` | bool | `false` | accepted; not read |
| `default_groups` | list[str] | `[]` | accepted; not read |
| `aliases`, `config` | | | as elsewhere |

#### 11.2.1 `runtimes[]` entries

`ImageImageBuilderSubconfig`.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `image_builder` | str | `default` | the image builder; its runtime is the runtime of this bake |
| `machine_type` | str or null | null | the bake machine type; when unset it is filled at load from the image builder's `default_machine_type` when that builder declares one, else the runtime's `default_machine_type` |
| `ssh_username` | str | `default` | the bake ssh user for this image on this runtime: step 1 of the bake-user order (5.1.1); on GCE it must match the chain root's |
| `image_identifier` | str or null | null | a fixed provider image id to bake from instead of the pinned parent |
| `owners` | list[str] | `[self]` | owners for the parent-image query |
| `tags` | mapping[str, str] | `{}` | merged over the builder's and the image's |
| `output_image_name` | str or null | null | the PREFIX of this image's build names on this runtime (5.5); a template rendered at load (`this` is this entry). Null: `<image>-<image builder>` |
| `name` | str | the image builder | label |
| `type` | str | the image builder | set by the loader |
| `description`, `aliases` | | | accepted |

[`images/image5.yaml`](../tests/fixtures/config/images/image5.yaml),
this repository's fixture's two instance images, posix-owned, on its
docker image builder. The first is built from an OS builder and declares
a release; the second is built from the first, so its bake is the
builder's second block (comments removed):

```yaml
images:
  - name: imgfile-container
    group: pxgroup
    tags:
      container: "true"
    source_image: rh10-container
    description: "A container image: the posix-owned node the docker roots stand."
    type: pckr-docker
    runtimes:
      - image_builder: pckr-docker
        machine_type: medium
    tests:
      packages: [git]
      commands:
        - run: "python3 --version"
          contains: "Python 3"
    release:
      model: default
    modifications:
      - name: container-shell
        type: bash-remote
        script:
          - echo hello
      - name: container-ansible
        type: ansible-default
        playbooks:
          - setup_dask.yml
  - name: imgfile-container-chained
    group: pxgroup
    tags:
      container: "true"
    source_image: imgfile-container
    description: "A container image built from imgfile-container: the second link of the chain."
    type: pckr-docker
    runtimes:
      - image_builder: pckr-docker
```

An image on an AWS runtime, in a tree that installs the AWS family (the
`imgfile-basic-dask` entry its own fixture declares in
[`tests/fixture/images/image1.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/images/image1.yaml);
its modifications are shown in 7.3), with post-bake tests and a release:

```yaml
images:
  - name: imgfile-basic-dask
    group: coops
    runtimes:
      - image_builder: pckr-ebs-ans
    tags:
      dask: "true"
    type: pckr-ebs-ans
    source_image: basic-rh-10
    parent_policy: follow
    description: "Basic Dask head node with essential tools and configurations."
    tests:
      commands:
        - run: "git --version"
          contains: "git version"
      packages: [git]
      users: [csisadmin]
      post_bake:
        commands:
          - run: "python3 -c 'import dask'"
        files:
          - path: /var/lib/csis/launch-applied
        mounts: [/mnt/data]
    release:
      model: default
    modifications:
      - ...
```

In a tree that installs the Google Cloud family, an image bakes on GCE
too by a second `runtimes[]` entry naming a GCE image builder, here with
a machine type of its own (the Google Cloud family's own fixture bakes
this image on GCE alone, in
[`tests/fixture/images/image1.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/images/image1.yaml)):

```yaml
    runtimes:
      - image_builder: pckr-ebs-ans
      - image_builder: pckr-gce-ans
        machine_type: e2-medium
```

### 11.3 `instances/`

Model: `Instance`
([`instance.py`](../packages/base/src/cs_image_system/base/models/instance.py)).

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | |
| `image` | str | required for generation | an instance image; its `group` is the instance's group |
| `type` | str | `default` | the instance builder (the terraform root) |
| `runtime` | str | `default` | the runtime |
| `availability_zone` | str or null | null | the zone the instance asks for, read by `validate`'s zone check (section 12a) against its runtime's zone and the zonal storages it mounts; the instance root does not take it (on AWS the root takes the runtime's default zone, on GCE the runtime's `zone`), so it is a constraint checked early, not a placement |
| `machine_type` | str | `""` | the instance size; empty uses the runtime's default. Recorded among the launch parameters as the effective type, and the one that may change on a launched instance: the next applying run resizes the machine in place (a stop, the change, a start -- the same machine; a `resized` event in the generation ledger) |
| `storages` | list | `[]` | attachments (11.3.1); a name attached twice keeps the later mapping |
| `ephemeral` | bool | `false` | launched, verified through the runtime and destroyed in the same run; a failed verification leaves it standing and fails the run |
| `on_failure` | str or null | null | `keep` (default: left standing, the run fails) or `teardown` (torn down, the run still fails); null inherits the runtime's |
| `teardown_after` | str or null | null | `<number>` followed by `m`, `h` or `d`: after a failed verification, the next run tears the standing instance down once this has elapsed; null inherits |
| `image_policy` | str | `pinned` | `pinned`: keep the launched build until an explicit `upgrade instance`; `follow`: plan the gated replacement whenever the image's head moves |
| `description` | str or null | `Instance from {{ image.name }}` | |
| `userdata` | str | `""` | appended to the instance's launch script (after the system's own lines, before the completion marker) and recorded among its launch parameters |
| `tags` | mapping[str, str] | `{}` | |
| `aliases`, `config` | | | as elsewhere |
| `groups` | — | — | **refused**: the owning group lives on the image |

An instance's pinned build must be a released build when
`config.require_released_builds` is true -- or the head of its image's
series, verified in bake, while the instance is a pending replacement
onto it or stands on it with no failed post-bake record (the release
grace, so a durable instance can prove a build on itself).

#### 11.3.1 `storages[]` entries

`StorageMapping`.

| Field | Type | Default | Meaning |
| --- | --- | --- | --- |
| `name` | str | required | a declared storage (11.4); the image's group must be on its `groups` list, or the storage `public_read` |
| `mount_point` | str | `/mnt/storage` | where the instance mounts it (recorded in launch params; the unmount step uses it) |
| `min_size` | int | `100` | must be positive; not consumed by the tofu roots |
| `type` | str | `default` | set to the storage's builder at generation |
| `description`, `tags`, `config` | | | accepted |
| `aliases` | | | ignored with a warning |

The mapping is a launch parameter: on a launched instance a mapping may
be REMOVED (a detach; OPERATIONS "Storages") but not changed, and the same
`mount_point` naming a different storage -- a mount move -- is refused
until the instance is replaced. Across generations it is ordinary: a
mount moves from one EFS filesystem to a second, empty one by
decommissioning the machine, editing the `name`, applying the storage
root and relaunching; the old filesystem keeps its data, mounted nowhere,
still declared.

[`instances/instances.yaml`](../tests/fixtures/config/instances/instances.yaml),
this repository's fixture's one instance, a container on its docker
runtime with a docker volume attached:

```yaml
---
instances:
  - name: container-test
    image: imgfile-container
    runtime: docker-fixture
    type: tofu-docker
    machine_type: small
    description: The fixture's container instance
    tags:
      purpose: proof
    storages:
      - name: container_data
        mount_point: /mnt/data
```

AWS instances, in a tree that installs the AWS family (its own fixture
declares them in
[`tests/fixture/instances/instances.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/instances/instances.yaml)):

```yaml
---
instances:
  - name: test
    machine_type: t3.medium
    image: imgfile-basic-cloudflow
    description: Test deploy of CSB Base Image RHEL 8.8 - Snapshot
    tags:
      stype: test
  - name: test2
    machine_type: t3.medium
    image: imgfile-basic-dask
    description: Test deploy of CSB Base Image AlmaLinux 9 - Snapshot
    tags:
      hype: test
    storages:
      - name: mnt_data
        mount_point: /mnt/data
```

A GCE instance, in a tree that installs the Google Cloud family (its own
fixture declares it in
[`tests/fixture/instances/instances.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/instances/instances.yaml)):

```yaml
instances:
  - name: gce-test
    image: imgfile-basic-dask
    runtime: gcloud-east1
    type: tofu-gce
    description: First GCE instance (GCP readiness); free-tier e2-micro
    storages:
      - name: gce_data
        mount_point: /mnt/gce-data
```

### 11.4 `storages/`

Model: `Storage`
([`storage.py`](../packages/base/src/cs_image_system/base/models/storage.py)).
A storage is realized by its builder's root; the YAML declares the
**requested** state, `meta-state/storage-state.yaml` holds the current one.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | system-wide unique |
| `type` | str | `default` | the storage builder (8.2); fixes the capability type and the runtime |
| `runtime` | str | `default` | accepted; the builder's runtime governs the module call and is the runtime `validate`'s zone check (section 12a) compares a zonal storage with; this field is the fallback for a builder that names no runtime |
| `availability_zone` | str or null | null | meaningful for a ZONAL storage (an EBS volume, a GCP persistent disk), where it pins the volume: `validate`'s zone check (section 12a) compares it with the builder's runtime and with every instance that mounts the storage, and the declaration wins over the runtime's zone in the module call (for a persistent disk also in the state query's lookup and the archive script), the runtime's zone being the fallback when none is declared; a regional storage (EFS, S3, GCS) or a docker volume lives in no zone, so the field constrains nothing there |
| `groups` | list[str] | `[]` | the groups allowed to attach (never users; each must be a declared group); each gets a private `/<group>/` subtree. The value `ALL` is refused. |
| `public_read` | bool | `false` | anyone may mount read-only; POSIX permissions still govern |
| `share_mode` | str | `2770` | mode of every allowed group's subtree: `2770` (private) or `2775` (read-shared between allowed groups) |
| `state` | str | `active` | requested lifecycle state: `active`, `archived`, `destroyed` (a permanent tombstone; the entry stays, the name is retired). Transitions are checked by the state machine; a `destroyed` transition needs no attachments. |
| `lifecycle` | mapping or null | null | the data lifecycle the builder realizes (8.2): EFS `{ia_days, archive_days}`; S3 `{transition_days, storage_class, expire_days, prefix}` |
| `bucket_name` | str or null | null | S3 / GCS: the bucket; null uses the storage name |
| `mount_point` | str or null | null | accepted; the attachment's `mount_point` on the instance is what a launch uses |
| `is_default` | bool | `false` | |
| `config` | mapping | `{}` | EFS: `file_system_id` adopts an existing filesystem |
| `tags` | mapping[str, str] | `{}` | merged over the builder's default tags |
| `singleton` | bool | `false` | accepted |
| `ephemeral` | bool | `false` | accepted; not read |
| `generative` | bool | `false` | accepted; not read |
| `source` | mapping[str, str] | `{}` | accepted; not read |
| `description`, `aliases` | | | as elsewhere |

[`storages/container.yaml`](../tests/fixtures/config/storages/container.yaml),
this repository's fixture's one storage, a named docker volume:

```yaml
storages:
  - name: container_data
    type: docker-volume
    runtime: docker-fixture
    mount_point: /mnt/data
    groups:
      - pxgroup
    state: active
    tags:
      purpose: data
```

AWS storages, in a tree that installs the AWS family (its own fixture
declares them in
[`tests/fixture/storages/storage0.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/storages/storage0.yaml)):

```yaml
storages:
  - name: mnt_data
    mount_point: /mnt/data
    is_default: true
    groups:
      - coops
    state: active
  - name: default-bucket
    is_default: false
    runtime: default
    type: aws-s3
    singleton: true
    bucket_name: noscsb-csis-test-514190660293-default-bucket
    public_read: true
    lifecycle:
      transition_days: 30
      storage_class: STANDARD_IA
    tags:
      env: production
      team: devops
  - name: efs-storage
    type: aws-efs
    groups:
      - coops
      - stofs
    share_mode: "2775"
    lifecycle:
      ia_days: 30
```

GCE storages, in a tree that installs the Google Cloud family (its own
fixture declares them in
[`tests/fixture/storages/gce.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/storages/gce.yaml)):

```yaml
storages:
- name: gce_data
  type: gcp-pd
  mount_point: /mnt/gce-data
  groups:
  - coops
  state: active
- name: gce_bucket
  type: gcp-gcs
  bucket_name: csis-sandbox-86233086783-default-bucket
```

### 11.5 `groups/` — groups

Model: `Group`
([`group.py`](../packages/base/src/cs_image_system/base/models/group.py)).
Key `groups:`. Exactly one group in the whole tree must be `is_root:
true`; every member must be a declared user name.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | system-wide unique; the OPA group names derive from it |
| `type` | str | `default` | the group builder |
| `is_root` | bool | `false` | the single root/admin group; its admins are merged, as usernames, into every other group's `admins` (no group is ever a delegated admin of another's resource group; each resource group delegates to its own admin group only) |
| `is_default` | bool | `false` | |
| `members` | set[EncryptedStr] | `{}` | user names; each entry may be `ENC[age:…]` |
| `admins` | set[EncryptedStr] | `{}` | user names; likewise |
| `in_both` | bool or null | null | `true`: every admin is also a member; `false`: no name may be in both (admins are removed from members and members from admins); null: as declared |
| `gid` | int, digit string, `default`, 0 or null | null | a pinned gid, at least 1024; null/0/`default` defer to the created group's gid |
| `include_root_group_in_admins` | bool | `true` | the root group's admins are merged, as usernames, into this group's `admins` |
| `unmanaged` | bool | `false` | the group stays in the YAML but leaves management: its state entries are removed by the next identity run (decided from the state itself, so looking first with a dry run is safe), nothing is destroyed. A group once managed may not simply disappear from the YAML. |
| `attributes` | mapping or null | null | provider attributes: OPA accepts `unix_gid` (int), `unix_group_name` (str), `windows_group_name` (str); planned and probed, never written |
| `description` | str or null | null | templates allowed (`{{ group.name }}`) |
| `tags`, `config`, `aliases` | | | as elsewhere |

[`groups/test-group.yaml`](../tests/fixtures/config/groups/test-group.yaml)
(entries encrypted to the fixture's test identity; markers shortened):

```yaml
groups:
  - name: basic
    is_root: true
    is_default: false
    description: "Root admin group with access to everything"
    gid: 3100
    admins:
      - ENC[age:YWdlLWVuY3J5cHRpb24ub3JnL3YxCi0+IFgyNTUxOSAvNFdjbVB6VExmbnZNQjFRR1dMel…]
    tags:
      environment: production
  - name: coops
    is_default: false
    description: "CO-Ops  group"
    gid: 3102
    members:
      - ENC[age:…]
      - ENC[age:…]
    admins:
      - ENC[age:…]
      - ENC[age:…]
    tags:
      environment: test
```

### 11.6 `groups/` — users

Model: `User`
([`user.py`](../packages/base/src/cs_image_system/base/models/user.py)).
Key `users:` (any file under `groups/`).

The core's `User` carries what every identity reads: the name, the
personal names, the email, the keys, the posix `uid`, the management
mode. An identity plugin may inject a subclass with more fields as the
default item model, and the loader then structures every `users:` item
into it: with the okta-opa plugin installed the model is its `OktaUser`
([`okta_user.py`](https://github.com/infrastructurebuilder/cs-image-system-okta/blob/develop/packages/okta-opa-plugin/src/cs_image_system/okta_opa_plugin/okta_user.py),
in the Okta plugin's own repository),
which adds the Okta profile fields in the last row below. A tree that
writes one of those fields loads only with that plugin installed; without
it the key is unknown and the load refuses the file, naming the key.

| Field | Type | Default | Meaning and allowed values |
| --- | --- | --- | --- |
| `name` | str | required | the username: the bare OPA username that group `members`/`admins` list and attachments use. **Committed in clear** by decision: the identity roots' HCL, `meta-state/identity.yaml` and `meta-state/login-proofs.yaml` carry it in clear whatever the roster does, so a marker on it (still accepted, still decrypted) hides nothing; what the markers protect is the e-mail domain and the personal names |
| `first_name` | EncryptedStr | required, non-blank | never derived from `name` |
| `last_name` | EncryptedStr | required, non-blank | never derived from `name` |
| `email` | EncryptedStr | the builder's `default_user_email_template` | the Okta login and lookup key; explicit, or derived from the template (`<name>@example.invalid` in the fixture) |
| `type` | str | `default` | the user builder |
| `description` | str or null | the builder's description template | |
| `middle_name` | str or null | null | emitted when set |
| `is_enabled` | bool | `true` | `false` emits status `SUSPENDED` |
| `managed` | bool or null | null | null: the builder's default (`okta-tf`: managed, `okta-tf-ro`: lookup only). A managed user is emitted as a resource; an unmanaged one only as a lookup. `okta-tf-ro` refuses `true`. |
| `attributes` | mapping or null | null | OPA accepts `unix_uid` (int), `unix_gid` (int), `unix_user_name` (str), `windows_user_name` (str) |
| `is_service_account` | bool | `false` | accepted; not emitted |
| `public_keys` | list[str] | `[]` | accepted; not emitted |
| `mobile_phone`, `honorific_prefix`, `honorific_suffix`, `title`, `display_name`, `nick_name`, `profile_url`, `second_email`, `primary_phone`, `street_address`, `city`, `state`, `zip_code`, `country_code`, `postal_address`, `preferred_language`, `locale`, `timezone`, `user_type`, `employee_number`, `cost_center`, `organization`, `division`, `department`, `manager_id`, `manager` | str or null | null | **okta-opa's fields** (`OktaUser`, not the core's `User`): the `okta_user` profile arguments, emitted when set; a tree that writes one loads only with the okta-opa plugin installed |
| `tags`, `config` | | | accepted |
| `aliases` | | | **refused** |

[`groups/users.yaml`](../tests/fixtures/config/groups/users.yaml) holds
nineteen personas (`avery.alpha` … `sawyer`), every identifying field
encrypted (the fixture proves that a marker anywhere decrypts; the
starters write the usernames in clear, since nothing keeps them private);
some carry an explicit `email` on an example domain, the rest derive
theirs. In clear, an entry has this shape (the second entry is
illustrative):

```yaml
users:
  - name: avery.alpha
    first_name: Avery
    last_name: Alpha
    # email derived: avery.alpha@example.invalid
  - name: some.persona
    first_name: Some
    last_name: Persona
    email: some.persona@example.org   # explicit: used for the org lookup
```

and in the file:

```yaml
users:
  - name: ENC[age:YWdlLWVuY3J5cHRpb24ub3JnL3YxCi0+IFgyNTUxOSBBeXNlTmFDeXN1NUxKNll2UTdNNlgxMVdWbFdHTjZJM3FiYStRN0tBeHhnCitDRHZHUWcvWjhhaUU1RWhDczZaUjRIcXdZUlJ4dkFTV0FkVXRKdDlCencKLS0tIEs2K2RrTmdtWTBEZ01kaGthVHVabWhVVDNieWtVK05YRHVKS3BuZTY3dXMKL6SV9wExndvLOcCh6sUtuTlSJXf8sKaELjPkg2bk9q8JPpVuBsbLJnAE9A==]
    first_name: ENC[age:…]
    last_name: ENC[age:…]
```

## 12. Overlays

An overlay is a YAML file merged over the tree for **one invocation**; the
tree on disk never changes. Named with the global `--overlay <file>`
option (repeatable, before the command). A missing overlay is a refusal.

Shape ([`load_overlay`](../packages/engine/src/cs_image_system/engine/config_loader.py)):
a mapping whose keys are `config` and/or a collection key — `users`,
`groups`, `storages`, `images`, `instances`, `base_images`. Any other key
is refused. `config` must be a mapping; a collection must be a list of
mappings with a `name`.

- `config:` keys **override** `cfg/_config.yml`'s `config:` for the
  invocation (typically an `apply_*` list).
- A collection entry whose name **exists** in the tree is updated key by
  key (`state: destroyed` on a declared storage).
- An entry whose name is **new** is added; it is transient — declared by
  the overlay, not by the tree.
- `undeclare: true` on an entry **removes** the tree's declaration for the
  invocation: the instance decommissions, the storage is destroyed,
  exactly as if its entry had left the YAML.

The generated runner scripts carry the overlays they were generated under
and `apply-check` re-reads their `config:` at execution, so a script
generated under an overlay applies only under that overlay.

`--undeclare <kind>:<name>` (repeatable) is the `undeclare` form as a
flag, needing no file: `--undeclare instance:gce-test`,
`--undeclare storage:gce_data`. The kind is a collection key or its
singular.

This repository's fixture carries one overlay,
[`overlays/docker-cycle-decommission.yaml`](../tests/fixtures/config/overlays/docker-cycle-decommission.yaml),
the `undeclare` form on its docker runtime:

```yaml
config:
  apply_instances: [docker-fixture]
instances:
  - name: container-test
    undeclare: true
```

The AWS family's fixture carries the same form on its AWS runtime, in
[`tests/fixture/overlays/aws-cycle-decommission.yaml`](https://github.com/infrastructurebuilder/cs-image-system-aws/blob/develop/tests/fixture/overlays/aws-cycle-decommission.yaml).

The three overlays of a GCE change cycle are a tree that installs the
Google Cloud family; its own fixture carries them, under
[`tests/fixture/overlays/`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/overlays).
[`overlays/gce-cycle-launch.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/overlays/gce-cycle-launch.yaml):

```yaml
config:
  apply_instances: [gcloud-east1]
instances:
  - name: gce-test
    image: imgfile-basic-dask
    runtime: gcloud-east1
    type: tofu-gce
    description: "GCE change-cycle instance (free-tier e2-micro); exists only for the cycle"
    storages:
      - name: gce_data
        mount_point: /mnt/gce-data
```

[`overlays/gce-cycle-decommission.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/overlays/gce-cycle-decommission.yaml):

```yaml
config:
  apply_instances: [gcloud-east1]
instances:
  - name: gce-test
    undeclare: true
```

[`overlays/gce-cycle-storage-teardown.yaml`](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/blob/develop/tests/fixture/overlays/gce-cycle-storage-teardown.yaml):

```yaml
config:
  apply_storage: [gcloud-east1]
storages:
  - name: gce_data
    state: destroyed
  - name: gce_bucket
    state: destroyed
```

### 12.1 Run scoping options

Options of `cs-image-system run` ([`cli.py`](../packages/system/src/cs_image_system/system/cli.py)):

| Option | Effect |
| --- | --- |
| `--only <image>[@<runtime>]` (repeatable) | restrict the **bake** surface to the named images (an OS builder or an image name; with `@<runtime>`, on that runtime only). Terraform roots are untouched (beside `--only-runtime`: that runtime's alone). An unknown name fails. `--only none` bakes nothing. |
| `--only-runtime <rt>` | the terraform roots of other runtimes emit nothing. Alone: `--only <img>@<rt>` for every image baked on that runtime. Beside `--only` it **narrows**: the named images on that runtime, never the runtime's others; a name not baked there, a name `@` another runtime, or `none` beside names is refused (exit 2), so a run naming two images never also plans every due image of the runtime |
| `--apply-runtime <rt>` | sets `apply_storage` and `apply_instances` to `[<rt>]` for the run (the generated `apply-check` carries it) **and** implies `--only-runtime <rt>` unless `--only`/`--only-runtime` is given |
| `--allow-unscoped-bakes` | let a `--no-dry-run` run bake on runtimes outside its apply scope (a list-valued `apply_*` flag or `--apply-runtime`); without it such a run refuses |
| `--allow-unpinned` (or `CSIS_ALLOW_UNPINNED=1`) | let a `--commit` run go on when the command running is not the release the tree pins in `.csis-version`, installed from an index (another version, or a development checkout whatever its version says); without it such a run refuses before it generates. A tree without `.csis-version` and a run without `--commit` are not checked. `lineage restamp --commit` under `--no-dry-run` takes the same option and is held the same way; `dispose image --commit` is not held ([OPERATIONS.md](OPERATIONS.md#--commit)) |
| `--force-bake <image>` (repeatable; `all`) | bake even when current; otherwise an image bakes only when its inputs changed, its parent moved under `parent_policy: follow`, or `update.refresh_days` is due |
| `--apply/--no-apply`, `--commit/--no-commit`, `--state-query/--no-state-query` | execute the runner scripts; commit meta-state; ask reality first |

Global options (before the command): `--root-dir`, `--verbose`,
`--dry-run/--no-dry-run` (dry run is the default: finalization commands
are enumerated, not executed), `--overlay`, `--undeclare`,
`--base-only`. There is no `--only-providers` (`--only-runtime` is the
runtime filter) and no global `--force` (passing it is `No such option`;
[when this changed](CHANGES.md#s63)). The overrides that act are named
for what they override:
`--force-bake` above, `gate-plan --allow-destroy`, and `test-mods --force`
(a different flag, which re-tests mods that already passed).

## 12a. Availability zones

A subnet, a storage and an instance may each declare `availability_zone`. It is
declared, never inferred: an absent value constrains nothing.

`validate` refuses a set that is not **compatible** — more than one distinct
zone across an instance, the zonal storages it mounts, and its runtime's
effective subnet — naming each claimant and the zone it asked for. Compatible
rather than identical, because two things impose no constraint at all: an unset
value, and a **regional** storage. EBS and GCP persistent disks are zonal; EFS,
S3 and GCS are regional and are reachable from any zone in their region.

A runtime asserts a zone through `networking.default_availability_zone`, else
through its default subnet's declared `availability_zone`, else through its
own `zone` (how a GCE runtime states it). A storage is checked against its
BUILDER's runtime, the one it is actually created on; the storage item's own
`runtime` is only the fallback for a builder that names none, because the
item's `runtime` defaults to the default runtime and a zoned GCE disk must
not be judged against an AWS subnet. An EBS storage's own declaration wins
over its runtime's when the module call is emitted, so declaring a zone
pins the volume rather than decorating the file. A GCP persistent disk
does the same: its own `availability_zone` wins over the runtime's `zone`
in the module call, the state query's lookup and the archive script, and
the runtime's `zone` is the fallback when it declares none.

**Why it is refused early.** A zone is a replace-forcing attribute. Pointing a
runtime at a subnet in another zone does not fail to attach a volume — it plans
to destroy and recreate it, losing the data. The plan gate does refuse that as
an unwhitelisted destroy, but it names the volume rather than the cause, and it
does so at apply time.

## 13. Encrypted values

([`encryption.py`](../packages/base/src/cs_image_system/base/encryption.py))

A value may be the marker `ENC[age:<base64 of an age-encryption.org/v1
file>]`, encrypted to every key in `encryption.recipients`. **Any value
anywhere decrypts at load**: no field has to be declared for it,
and each element of a list or set is encrypted on its own, so a roster is
encrypted entry by entry. A marked value with no identity in the environment
is a load-time refusal naming the value's path; a decrypted value prints as
`Decrypted('***')` in any dump or error.

**What a marker protects** is the value in the committed tree and in the
emission under `generated/`, which carries the ciphertext by reference
(section 12) and is decrypted only in the private mirror. It does not
protect a value the system must write in clear elsewhere: a user's `name`
is the OPA username, and the identity roots' HCL, `meta-state/identity.yaml`
(`members`, `admins`) and `meta-state/login-proofs.yaml` carry it in clear
whatever the roster does. Usernames are therefore public by decision;
the e-mail domain and the personal names are what the roster's markers
keep private, and a person declared in
a public configuration repository is published by username.

Three places a marker may NOT stand, each refused at load by name:

| Refused | Why |
| --- | --- |
| a mapping **key** | keys dedupe list entries, dispatch the concrete class and name generated directories, so they must be readable with no identity |
| a marker **embedded** in a longer string | only a whole value decrypts: a composite carries no single ciphertext, so the emission could only write it in clear |
| `encryption.recipients`, `public_safe.allow`, a runtime builder's `name`/`type`/`profile`/`credentials.profile_name`, `config.preflight.*`, `config.apply_*`, and any declaration's `name`/`type` | these are read by the raw readers that run *without* a load (the value tools, the public-safe gate, `apply-check`, the bootstrap interview), several of which must work with no identity at all (encrypting must not need one) |

`EncryptedStr` remains on the roster fields: it is the one annotation under
which pydantic keeps the decrypted value's identity without help.

**The identity** comes from `CSIS_CONFIG_IDENTITY`: the
`AGE-SECRET-KEY-1…` string itself, the path of an identity file in the
age-keygen layout, such a file's content (its comment lines, then its key
line, as `export CSIS_CONFIG_IDENTITY="$(cat <file>)"` gives it), or a
directory of `*.age-identity` files (each tried until one opens the
value). No refusal repeats a value that could hold a key. A file or a
directory that holds no usable key is refused naming it, as before; a
key line the library cannot read is refused with the library's reason.
Any other value it cannot use is refused naming the variable and listing
these forms. A key the kit cannot read as given (in quotes, as a whole
`export` line, not in capitals, with other text, or of a kind it does
not read, such as a post-quantum key from `age-keygen -pq`) is refused
naming each mistake, without the value. Any other value is named only
when it reads as a path (a `/`, or a leading `~` or `.`), and withheld
otherwise. The fixture's `.age-identity` is the test identity; the suite
exports it.

**Commands** (none loads the tree; `encrypt` needs no identity):

| Command | Does |
| --- | --- |
| `cs-image-system encrypt <value>` (or `-` for stdin) | prints one marker encrypted to the recipients |
| `cs-image-system encrypt --file <yaml> --field <name> …` | encrypts, in place and textually, every scalar value of a key named `<name>` and every element of a block list under it; comments and every other byte are preserved; values already marked, templated (`{{`), empty or nested are left alone |
| `cs-image-system decrypt <marker>` | prints the plaintext (for the operator) |
| `cs-image-system decrypt --json` | the terraform `external` data source protocol: a JSON object of markers on stdin, decrypted on stdout; generated roots run it at plan time |
| `cs-image-system decrypt --file <yaml> --field <name> …` | the inverse of `encrypt --file`: writes those fields' markers back in clear, in place, comments preserved |
| `cs-image-system reencrypt [--dry-run]` | rotates every marker under the root to the current recipients; nothing is written unless every value opens |
| `cs-image-system materialize <dir> [dest]` | copies a generated root into the private mirror with every marker replaced by its plaintext, and prints where; what every deferred command runs through |
| `cs-image-system public-safe [--staged] [--tree] [--config]` | refuses material that must not be public; `public_safe.allow` lists the exceptions |

[`bin/gen_age.sh`](../bin/gen_age.sh) makes a key pair, an identity and
its `age1…` recipient, in the format the `age` and `age-keygen` tools
use. Encrypting, decrypting and rotating are the commands above.

**Emission and execution.** A decrypted value is emitted as the ciphertext
it was read from — the committed artifact says `ENC[age:…]` wherever the
configuration does, in packer and terraform alike. Before a deferred command
runs, its root is copied to `_private/<the same relative path>` under the
configuration root with every marker replaced by its plaintext, and the
command runs there; the mirror is never committed (refused by path, named in
the emitted `.gitignore`, skipped by the scanner), and only the provider lock
file is ever copied back out of it. Age is randomised, so the SOURCE marker is
reused rather than re-encrypted: re-encrypting would move every emitted byte
on every run. Terraform's older by-reference path — `local.sensitive["<key>"]`
filled by a `data "external"` block running `cs-image-system decrypt --json`
at plan time — still stands for the okta roots.

The guard is not a guess: the system knows every plaintext it opened, and
`validate` and every commit refuse if one of them stands in clear under
`generated/` or `meta-state/`, naming the file and line.

**A derived value inherits its inputs' encryption.** A value
computed from a decrypted one — an address from `default_user_email_template` —
is declared nowhere and so has no ciphertext of its own; one is built from the
pieces, so the emission carries `blake.bravo@ENC[age:…]` and `materialize` puts
the address back together where the tools run. That is why the address domain
is its own declared value: put `email_domain` on the user builder and write the
template as `"{{ user.name }}@{{ builder.email_domain }}"`, encrypt the domain,
and one marker serves every user. A username stays public by decision, so a
value read only under `name`, `members` or `admins` is emitted in clear —
it is the join key between a roster and an access grant.

## 14. Environment variables

| Variable | Read by | Meaning |
| --- | --- | --- |
| `CSIS_CONFIG_ROOT` | the system's Justfile | the reference configuration `just cli`, `preflight`, `test-mods` and `full-test` read (default: the sibling `cs-image-system-testconfig` checkout); the CLI itself takes `--root-dir`, and a configuration repository's own Justfile passes its own directory |
| `CSIS_CONFIG_IDENTITY` | every load; `decrypt`; `reencrypt`; `mask`; `materialize` (the runner's every command) | the age identity (section 13) |
| `CSIS_ALLOW_UNPINNED` | `run --commit`; `lineage restamp --commit` | `1` (or `true`, `yes`, `on`) is the `--allow-unpinned` option: a committing run, or a committing restamp, goes on although the command running is not the release `.csis-version` pins, installed from an index, and says so in one line. Set it for one command (`CSIS_ALLOW_UNPINNED=1 just record`), never in `.envrc`: left on, it switches the check off |
| `OPA_TOKEN` | `verify login` as the workload | the OPA token minted from the GitHub OIDC token (`cs-image-system workload token`); absent, the proof runs as the enrolled client |
| `OPA_WORKLOAD_CONNECTION`, `OPA_WORKLOAD_ROLE`, `SFT_TEAM`, `OPA_ADDR` | `workload token` | the workload connection, role, team and API address to present the run's OIDC token to; any that is missing comes from the configuration's first group builder that names a workload connection |
| `TF_PLUGIN_CACHE_DIR` | `--locked`; every `tofu init` | OpenTofu's provider cache; the Justfile exports `.tofu-plugin-cache/`; the lock `--locked` holds is `.lock` under it |
| `USER` / `USERNAME` | `unmount --confirm` | who is recorded on an unmount receipt |
| `AWS_ACCESS_KEY_ID` (with its secret and token) | `preflight`, every AWS call (a real run, `validate --online`, the state query, the deferred steps) | the static-key path when no profile is named; `preflight` reports it as a session with no readable expiry. The load itself makes no AWS call |
| AWS profile | the AWS runtime, the S3 backend, preflight | `credentials.profile_name` on the runtime (else `AWS_PROFILE`; static `AWS_ACCESS_KEY_ID`/`AWS_SECRET_ACCESS_KEY` are honoured when no profile is named); `profile` on the state backend. An SSO profile needs a live session for a real run, `validate --online` and the state query: the load itself asks the account nothing (the networking facts come from `meta-state/runtime-facts.yaml`), so `validate`, a dry run and `preflight` work on an expired one. |
| `GOOGLE_APPLICATION_CREDENTIALS` | the GCE runtime, preflight | Application Default Credentials; default `~/.config/gcloud/application_default_credentials.json` |
| `TF_VAR_<team>_key`, `TF_VAR_<team>_secret` | an `okta-tf` builder with the `oktapam` provider; the gid shim; the state query | the OPA API key pair for the builder's `team` (non-alphanumerics of the team → `_`). Required when the configuration LOADS (the workspace's finalize runs during the load, so `validate` and dry runs need them too) whenever the builder's `key`/`secret` are left at default and `oktapam` is among its `required_providers`. The gid shim also accepts `OKTAPAM_KEY`/`OKTAPAM_SECRET`. |
| `OKTA_API_CLIENT_ID`, `OKTA_API_SCOPES`, `OKTA_API_PRIVATE_KEY`, `OKTA_API_PRIVATE_KEY_ID` (or `OKTA_API_TOKEN`) | the `okta/okta` provider at plan/apply | user (and read-only group) lookups. The load only checks that one of `OKTA_API_PRIVATE_KEY`, `OKTA_API_TOKEN`, `OKTA_ACCESS_TOKEN` is set and warns otherwise, skipping `plan` for that root. |
| `TF_VAR_enrollment_token` | the instance roots | explicit override of the enrollment token the identity root mints |
| `CSIS_AWS_DIR` | preflight | the `~/.aws` directory to read session caches from |
| `{{ ENV.<name> }}` | the templating pass | any variable, in any string of `cfg/` (`systemuser: "{{ ENV.USER }}"`, `'{{ ENV["USER"] }}''s node'`) |

`cs-image-system preflight [--strict]` loads the tree (a load reaches no
cloud: it needs the age identity, not a session) and reports the AWS SSO
and GCP ADC sessions the runtimes need, each read by its plugin from the
caches; `run` and `state query` print the same lines after their load.
The one thing that asks a cloud about the configuration itself is the
networking check -- `validate --online` and every real run -- whose
answer `meta-state/runtime-facts.yaml` keeps for every offline load.
