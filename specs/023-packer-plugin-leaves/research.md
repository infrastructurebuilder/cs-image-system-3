# Research: The Packer image builder is installed from its own releases

Measured on `develop` at `cb776580`, 2026-12-10, unless a line says
otherwise. Each entry gives the decision, why, and what else was
weighed.

## R1. The plugin's own release fits this workspace

**Finding**: the plugin's 0.2.0
(`infrastructurebuilder/cs-image-system-packer-plugin`, tag `v0.2.0`)
declares `cs-image-system-contract>=0.5.8,<0.6`,
`cs-image-system-base>=0.2.11,<0.3` and
`cs-image-system-hashicorp-utils>=0.2.8,<0.3`. The workspace holds the
contract 0.5.9, the kit 0.2.12 and the library 0.2.8, all inside those
ranges, so the lock can take 0.2.0 from the index beside the workspace's
own packages. Its sources differ from this repository's copy by one
comment line (`packer_models.py`, a `#:` line above the plugins' list).
Since the cut, this repository touched the package once
(`2fd66f49`, its `pyproject.toml`'s pin on the kit); nothing there needs
carrying. Its name, import package, entry point and words are the same.

**Decision**: take 0.2.0 and later, below 0.3, by the range
`cs-image-system-packer-plugin>=0.2,<0.3` (FR-001).

**Why**: the plugin's repository proved its emission equal to this
repository's (its spec 001, T015, T030, T051), and the golden here names
no plugin version (a search of `packages/system/tests/golden` and
`tests/fixtures` for `0.1.22`, `packer-plugin` and `packer_plugin`
finds nothing). So the golden is not expected to move (FR-006).

**Alternatives considered**: `>=0.2.0,<0.2.1` (one patch line), which
the next plugin release would leave behind; rejected: the families'
ranges are series ranges, and the release pins the exact version anyway
(R4).

## R2. Only TestPyPI holds the plugin's line

**Finding**: PyPI holds `cs-image-system-packer-plugin` 0.1.1 to 0.1.12
and nothing newer; TestPyPI holds every 0.1.x this repository published
(to 0.1.22.dev1) and 0.2.0. A requirement `>=0.2,<0.3` is therefore met
only by TestPyPI, as each family's range is.

**Decision**: the plugin is one of the names the lock takes from
TestPyPI (`[tool.uv.sources]`, `{ index = "testpypi" }`, in place of
`{ workspace = true }`), and every install outside the lock reaches it
through the one install form's index options
(`cs_image_system.extras.INDEX_OPTIONS`): the operator's install, the
take, the quickstart page and this repository's isolated runs (R5).

**Why**: `tests/test_index_pins.py` already holds that every name of
the system in the lock comes from TestPyPI and nothing else does; the
plugin joins the families there with no change to that test.

**Alternatives considered**: none; an install without TestPyPI cannot
find the range.

## R3. The table of words and extras

**Finding**: the installed registry holds, under the namespace
`packer`, the image builder and its model under `packer`,
`packer-docker`, `packer-ebs` and `packer-gce`, and a version checker
under `packer`. The table's rule
(`extras.is_type_word_classification`) takes the builders and their
models and leaves version checkers out, so the table's new rows are the
eight `(image_builder[_model], word)` pairs, mapped to `packer`.

Without the plugin, a tree's `cfg/executables.yml` entry `packer` still
validates: `version_checker_for`
(`packages/engine/src/cs_image_system/engine/commands/validate.py:75`)
looks the checker up by name, then by type, and the default type
`executable` has the kit's generic checker. So the first refusal such a
tree meets is its image builder's word, and that refusal is the one
line naming the extra (`extras.unknown_type_message`), as for a runtime
today.

`tests/test_extras.py` regenerates the table from the installed
registry for every extra not in its `ELSEWHERE` dictionary. The plugin
is installed in this repository's environment (R4), so `packer` is
regenerated and held equal like `docker`; it does not join `ELSEWHERE`.
The same module asserts `EXTRA_ORDER` is
`["aws", "gcloud", "docker", "okta"]` and the full install line
`cs-image-system[aws,gcloud,docker,okta]`; both gain `packer`.

The starters' `Justfile` (`docs/examples/_skeleton/Justfile:304-330`)
maps the words in a `case` and prints the extras in a fixed order
(`for extra in $aws $gcloud $docker $okta`);
`test_the_starters_justfile_maps_the_same_words_to_the_same_extras`
holds it equal to `words_by_extra()` and `EXTRA_ORDER`. The reference
configuration's `Justfile` carries the same recipe (on its
`origin/develop`, `81401a0`, lines 304-330), and `take` installs
`cs-image-system${extras:+[$extras]}==$version` with it (R10).

**Decision**: `EXTRAS["packer"] = ("packer",)`, last in the order (plan
D1); the eight pairs in `WORDS`; the skeleton's recipe gains a `packer`
case and prints it last; `test_extras.py`'s order assertions gain it;
its parametrized `validate` case
(`test_validate_names_the_missing_extra_in_one_line`) gains a Packer
row. That case asserts today that the family's namespace is not
installed; the plugin is installed here, so the Packer row validates the
fixture's copy with the `packer` namespace's registrations left out of
the run's registry, which is what a bare install holds.

**Alternatives considered**: deriving the table at run time from the
registry; rejected for the reason the module states: it must answer
when the plugin is absent.

## R4. The environment, the release and the version bump

**Finding**:

- `just init` and the release's `SYNC` run `uv sync --all-extras
  --no-extra gcloud --no-extra okta --no-extra aws --no-extra all`. A
  new `packer` extra is not in that list, so it is synced: this
  repository's environment holds the plugin from TestPyPI, by the
  lock, and every test that bakes through it keeps doing so
  (Clarification Q2). No recipe or workflow changes for that.
- `scripts/with-released-families` reads its names from the root's
  extras listed in `RELEASED_ELSEWHERE = ("gcloud", "okta", "aws")`. The
  same list serves the overlay (`--with=<req>` for a command that needs
  a family absent from the environment) and the release's probes:
  `--pinned` (an exact pin left between releases is refused), `--check`
  (TestPyPI holds a release in every range) and `--newest` (the exact
  versions the release pins). The plugin needs the probes but not the
  overlay: it is in the environment already.
- `pin_released_families` (`scripts/release.py:1142`) replaces every
  requirement on each name `--newest` prints, anywhere in the root's
  `pyproject.toml` (the extra and `all`), and `restore_released_ranges`
  puts them back after the tag. So once `--newest` names the plugin,
  the release pins and restores it with no change to `release.py`.
- `published_members` (`scripts/release.py:397`) and the Publish
  workflow build every `packages/*`; once the directory is gone, the
  plugin is neither built nor published, with no change to either.
- `[tool.bumpversion]` moves every `=={current_version}"` in the root's
  `pyproject.toml` and every package's; the plugin's range is not of
  that form, so a bump never moves it. Two entries change with the
  move: the docker plugin's `test` extra
  (`packages/docker-plugin/pyproject.toml:41`, `==0.1.22.dev1`, FR-008)
  becomes the range, and the quickstart page's search string
  `cs-image-system[docker]=={current_version}` becomes
  `cs-image-system[docker,packer]=={current_version}` with the page's
  line (FR-001a).

**Decision**: a second tuple in `with-released-families`, the extras
released elsewhere that this environment syncs (`("packer",)`), which
the three probes read with `RELEASED_ELSEWHERE` and the overlay does not
(plan D2).

**Alternatives considered**: adding `packer` to `RELEASED_ELSEWHERE`;
simpler, but every overlaid command would install the plugin a second
time beside the environment's copy, and the list's meaning ("not in
this workspace's environment") would be false for it.

## R5. The isolated runs reach the plugin from the index

**Finding**: `scripts/isolated-run` installs every workspace
distribution a requirement reaches from its built wheel, and leaves any
other requirement "to the index". It passes the one install form's
index options only for an SDK pin taken from the index
(`install_chosen`, `--sdk-end`); otherwise it installs from PyPI alone.
Two of the acceptance tests' isolated runs will reach the plugin:

- `test-core` (`Justfile:324`) installs a plain `cs-image-system` and
  runs the core's suites, `packages/system/tests` among them, whose
  golden bakes the shared fixture through Packer. With the plugin an
  extra, a plain install no longer holds it; and `packer-plugin/tests`
  leaves its list.
- the docker legs (`Justfile:369-371`) install
  `cs-image-system-docker-plugin[test]`, whose `test` extra names the
  plugin.

From PyPI alone, `>=0.2,<0.3` resolves to nothing (R2), and the run
fails before a test is collected. And were it installed, the run would
still fail: after the install, `isolated-run` lists the environment and
refuses any `cs-image-system-*` distribution that is neither built here
and reached (`found`) nor an SDK end (`scripts/isolated-run:505-513`,
"distributions of this repository that were not declared";
`test_an_undeclared_distribution_of_this_repository_in_the_environment_fails_the_run`).
`closure` skips a requirement on a name the workspace does not build
without recording it, so the plugin, reached through a declared extra,
would be named a stray. (Found 2026-12-11, while the tasks were
written.)

**Decision**: `test-core` requires `cs-image-system[packer]` and its
comment says the core is tested with the image builder and no provider
(plan D4); `isolated-run` adds the one install form's index options
whenever the requirement's closure reaches a distribution of the system
(`cs-image-system-*`) that the workspace does not build; the closure
records each such name, the stray check counts it as declared, and the
run says it came from the index. Its own test module
(`tests/test_isolated_run.py`) gains the cases; the stray case stays
(a system distribution nothing declared still fails the run).

**Alternatives considered**: always passing the index options (every
third-party name could then fall through to TestPyPI when PyPI lacks a
version, which `test_index_pins` forbids for the lock); a plain
`test-core` with the golden's tests moved out of it (the core's tests
lose the one end-to-end emission they have).

## R6. The quickstart page's runner needs no change

**Finding**: `scripts/quickstart` overrides each distribution the
workspace builds with its wheel (`override_lines`), and its check
`installed_from_build` skips any name the build did not make. The
page's install line carries the index options already. So
`[docker,packer]` on the page installs the plugin from TestPyPI and
everything else from the build, and the check passes.

**Decision**: only the page's line changes (and its bumpversion search,
R4).

## R7. What this repository's suite keeps of the plugin's eleven proofs

**Finding**: the plugin's own research R7 maps eleven rows of this
repository's cases. Read here case by case:

| R7 row | Case here | What leaves | What stays |
| ---: | --- | --- | --- |
| 1 | `tests/test_bake_sources.py:195`, `test_an_image_variable_packer_cannot_take_is_refused` | the whole case | nothing |
| 2 | `tests/test_bake_sources.py:241`, `test_a_packer_string_default_is_quoted_and_the_version_variable_says_what_it_emits` | the part that reads the plugin's module source | the three assertions on `hashicorp_utils.packer_variable` (the library's) |
| 3 | `tests/test_docker_and_cloud_world_helpers.py:26`, `test_a_docker_builds_record_and_manifest_read_as_dockers` | the manifest read through the plugin | the meta-state's build record (the engine's and the docker family's) |
| 4 | `tests/test_encrypt_anywhere.py:168`, `test_the_admin_key_provisioner_carries_the_ciphertext` | the whole case | nothing |
| 5 | `tests/test_output_image_name.py:176`, `test_an_images_entry_names_its_builds_and_the_deferred_lookup` | the whole case | nothing |
| 6 | `tests/test_committed_files.py:145`, `test_packers_manifest_is_run_local` | the whole case | nothing |
| 7 | `tests/test_container_runtime.py:132`, `test_a_packer_manifest_of_a_docker_build_is_read_as_the_image_id` | the whole case | nothing |
| 8, 9 | `tests/test_container_runtime.py:260-262`, `test_the_packer_plugin_registers_packer_docker` | the whole case | nothing |
| 10 | `tests/test_package_sources.py:197`, the helper `_settle_with` and its four cases | nothing | the four whole-run cases (which Debian is retired and what lines it gets is the default-os plugin's); the helper reads the two bracket lines from the installed plugin |
| 11 | `tests/test_version_checks.py:34,68-73,92-122`, the `packer` entries | the `packer` entry of `CANNED` (the checker's own reading of `packer`'s output) | the lookup entries by name and by type (`("packer", "executable")`, `("packer-1.9.4", "packer")`: the engine's lookup, reaching the checker from the installed plugin), the lookup order, the other tools' checkers, the fixture's requirements |

Row 11's `packer` entries need a close reading at the task: the module
uses `packer` as an example of a name-then-type lookup
(`("packer-1.9.4", "packer")`), and the fixture's `packer` requirement
is read by a whole run. Only the entries that prove
`PackerVersionChecker` itself leave; an entry that uses the word to
prove the engine's lookup stays, reaching the checker from the
installed plugin.

**Decision**: as the table (plan D3). The package's own tests
(`packages/packer-plugin/tests`, two modules) leave with it.
`tests/test_docs_examples.py`'s `PLUGIN_TYPES` loses its
`"packer-plugin"` entry (it lists the workspace's plugin packages);
the complete starter still declares `packer`.

**Alternatives considered**: deleting row 10's four cases (they would
lose the default-os plugin's archive ordering through a real run);
keeping rows 5 to 7 because they run whole runs (each asserts the
plugin's own output, which its repository now proves).

## R8. What names the plugin here, and what becomes of each

**Finding**: 26 tracked files outside `packages/packer-plugin` name
the package or its import path at `cb776580`.

- Removed or rewritten with the package (FR-002): `pyproject.toml`
  (the meta dependency `:34`, the workspace source `:120`, `testpaths`
  `:232`, pytest's `pythonpath` `:255`, pyright's paths `:362`), `.vscode/settings.json:17`,
  `Justfile:325`.
- Tests (R7): `tests/test_bake_sources.py`,
  `tests/test_committed_files.py`, `tests/test_container_runtime.py`,
  `tests/test_docker_and_cloud_world_helpers.py`,
  `tests/test_docs_examples.py`, `tests/test_encrypt_anywhere.py`,
  `tests/test_output_image_name.py`, `tests/test_package_sources.py`;
  `tests/test_release_script.py:941` uses
  `packages/packer-plugin/x.py` as an example of a path outside the
  full proof and takes another package's path.
- The docker plugin's `test` extra (FR-008).
- Documents with a relative link into the package or a statement the
  move makes false (FR-007): `README.md:131`,
  `docs/CONFIGURATION.md:1226` (section 6), `docs/DAILY_DRIVER.md:1453-1459`,
  `docs/INCIDENTS.md` (eight links), `docs/OPERATIONS.md:3135`,
  `docs/PLUGINS.md:98`, `docs/WRITING_A_PROVIDER.md:358`, and the
  READMEs of `packages/ansible-plugin` (131, 184, 600-602),
  `packages/base` (1430), `packages/bash-mod-plugin` (333, 551, 604-606),
  `packages/docker-plugin` (881, 1100), `packages/hashicorp-utils`
  (32, 468).
- Stays: `packages/hashicorp-utils/tests/test_agreement_is_scoped.py:57`
  (it is about Packer's own HCL plugins, not this one).

`docs/INCIDENTS.md` is a dated record; its links are rewritten to the
plugin's repository (FR-007: a relative link into the package becomes
one to its repository), its words are not.

## R9. The release this plan names

**Finding**: the changed paths include `packages/docker-plugin/`,
`scripts/release.py`'s neighbours `scripts/with-released-families`,
`src/cs_image_system/extras.py` and
`docs/examples/_skeleton/Justfile`, each in `FULL_PROOF_PATHS`
(`scripts/release.py:173`), so the release will say a full proof is
probably needed. The version line is patch-only: `0.1.22.dev1` is
followed by `just release patch`, `0.1.23.dev1`.

**Decision**: `just release-take patch --full` (plan D5).

## R10. The reference configuration

**Finding**: the reference configuration
(`cs-image-system-testconfig`) has Spec Kit of its own. Its `Justfile`
holds a copy of the starters' `extras` recipe, which its `take` uses to
install the release. Its trees declare Packer image builders, so a take
of the first release after the move with the old recipe installs no
image builder, and its drift check fails at `validate`.

**Decision**: one commit on its `develop` (after catching up with its
`origin/main`), the recipe made equal to the skeleton's, pushed to its
`develop` before the take; recorded in this specification's tasks, with
no specification of its own there (plan D6).

**Alternatives considered**: a specification in the reference
repository for the one recipe (more records than the change).

## R11. The budget, measured

At `cb776580`, by `wc -l` over the tracked `.py` files:

- source (`packages/*/src`, `src`): 50,362 lines, of which the plugin's
  `src` is 1,482;
- tests (`tests`, `packages/*/tests`): 53,969 lines, of which the
  plugin's `tests` are 100 (two modules, six test functions);
- workspace packages: 15 (by their manifests; `packages/` also holds a `__pycache__` folder, which the first count of 16 took for a package);
- `just test`'s count: 2,895 passed in specification 018's last record
  (measured again by the first task).
