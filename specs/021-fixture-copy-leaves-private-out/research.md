# Research: A test's copy of a fixture leaves a run's private output behind

All findings were made on `develop` at `596ce301`, 2026-12-08, by
reading the code and running the commands named. No question was left
open.

## R1. Why the stray file failed a test and `git status` did not show it

- **Finding**: `copy_fixture`
  (`packages/system/src/cs_image_system/system/testing/run.py:71`)
  copies with `shutil.ignore_patterns("generated", "meta-state", ".git",
  ".DS_Store")`, so it copies `_private/`. A load under `--verbose`
  writes `<root>/_private/YAML_DUMP.yaml`
  (`config_loader.VERBOSE_DUMP`, written at `config_loader.py:511`).
  `tests/test_config_loading.py:113` asserts that a fresh copy holds no
  `_private/` before its own load, so a dump left in the frozen fixture
  fails it. The repository's `.gitignore` ignores `_private/` at any
  depth ("a configuration tree's run-local plaintexts and debug output,
  wherever a tree sits in this repository"), so `git status` is silent.
- **Finding**: the dump reached that one test only. The refused full
  proof of 2026-12-08 ended its suite with `1 failed, 2822 passed`, the
  one failure
  `tests/test_config_loading.py::test_a_verbose_load_dumps_the_rendered_document_under_the_roots_private_directory`;
  specification 020's T016 had found the same, 1 failed, in its
  worktree. No other test failed with the dump in place, so the copy's
  fix alone meets SC-001 for the dump; T007 proves it again.
- **Decision**: fix the copy, not the test: the test's assertion is
  right (a fresh copy holds no run output), and the copy's own
  description already promises it.
- **Alternatives considered**: removing the assertion from the test
  (hides the defect from every other test that reads `_private/`);
  un-ignoring `_private/` inside `tests/fixtures/` so `git status`
  shows a stray (makes it visible but still fails the tests, and a
  stray plaintext from `materialize` would then be one `git add -A`
  away from a commit, which the public-safety gate would have to
  catch).

## R2. What the system writes inside a configuration root that no repository commits

Clarification "B" asks for every such name. The survey read the
engine's own lists (`LEFT_OUT_OF_THE_COPY` and `RESIDUE_NAMES` in
`engine/commands/emission.py`, `REFUSED_PATHS` and `PRIVATE_DIRNAME`
in `engine/public_safe.py`, `materialize.py`, `state_backup.py`), the
local state plugin's README, and the reference configuration's
`.gitignore`, which lists what a configuration repository ignores.

| Name | Who writes it, and where | Committed anywhere? | Decision |
| --- | --- | --- | --- |
| `_private/` | the system: `materialize`'s mirror, a verbose load's dump, a `state rm`'s backup, at the root | never (the public-safety gate refuses the subtree) | **left out** (FR-001) |
| `.tofu-plugin-cache` | OpenTofu, when `TF_PLUGIN_CACHE_DIR` names it inside the tree (the starters' Justfile does) | never (ignored as a dotfile) | **left out**: the dry run's copy leaves it out by name for the same reason |
| `*.tfstate`, `*.tfstate.*` | OpenTofu through the local state backend: `<root>/<path>/<workspace>.tfstate` (default `path: state`), and its `.backup` and lock file beside it | never (`REFUSED_PATHS`) | **left out**: the one place the system writes outside `generated/` and `_private/` |
| `tfplan`, `.terraform`, the other residue | OpenTofu and packer, inside a root under `generated/` or under the mirror in `_private/`: a root's commands run in the generation's folder (`tofu_roots/roots.py:138`, `Path(ctx.generation_path) / working_directory`), and the mirror stands where `generated/` stands (`engine/materialize.py:85`) | `.terraform.lock.hcl` is committed; the rest never | **kept off the list**: always under a directory already left out, so naming them adds nothing |
| `YAML_DUMP.yaml` | the system, only under `_private/` since the dump moved there | never | **kept off the list**: covered by `_private/` |
| `.gitignore` | `materialize`'s `ensure_ignored`, only in a root that holds `.git` | yes, a root's own `.gitignore` is committed | **kept**: committed content, and a fixture holds no `.git` |
| `.envrc`, `*.pem`, `.private_key.*`, `.public_key.json`, `_uncommitted/` | a person (credentials, the bootstrap's secrets directory); the system names them but never writes them | never | **kept off the list**: not the system's output (Clarification B's words); no fixture holds one (R3) |

- **Decision**: the copy leaves out, at any depth, the names it leaves
  out today (`generated`, `meta-state`, `.git`, `.DS_Store`) and
  `_private`, `.tofu-plugin-cache`, `*.tfstate` and `*.tfstate.*`.
- **Alternatives considered**: the whole of `REFUSED_PATHS` (also safe,
  since no fixture holds one, but it names files a person makes, which
  the clarification did not ask for); `_private` only (Clarification
  "A", not taken).

## R3. Nothing a test reads today is lost

- **Finding**: no tracked file in this repository, the AWS family's,
  the Google Cloud family's or the Okta plugin's repository has a path
  part matching any name in R2's table (outside `generated/`,
  `meta-state/` and `.git`, which the copy already leaves out):
  checked with `git ls-files` and `fnmatch` over every path part, 0
  matches in each.
- **Finding**: every caller copies a committed fixture: this
  repository's frozen fixture (`tests/harness.py`), the system
  package's `packages/system/tests/fixture` (which the Ansible plugin's
  tests copy too), the docker plugin's own fixture, and the three
  families' `FIXTURE_CONFIG`. No test copies a tree it wrote run output
  into first; the tests that write state or `_private/` do it in their
  copy, after copying.
- **Decision**: leaving the names out changes no copy a test makes
  today on a clean checkout (FR-003, SC-004).

## R4. One source for the names

- **Finding**: the engine's dry-run copy names its list once,
  `LEFT_OUT_OF_THE_COPY = (".git", "generated", "_private", ".DS_Store",
  PROVIDER_CACHE)`. The test kit's copy needs that list and three more
  names: `meta-state` (a dry run needs the records; a test copy starts
  with none) and the two state-file patterns (a dry run plans against
  the state; a test copy starts with none). The system package already
  imports the engine (the test kit imports `cs_image_system.system.cli`,
  which imports it), so the import breaks no layer (Principle VI).
- **Decision**: D1's default: the test kit builds its list from the
  engine's constant and adds its own three names, each with its reason
  in a comment; the engine's constant gains a one-line comment that the
  test kit's copy builds on it.
- **Alternatives considered**: a list of its own in the test kit (two
  lists that must agree on five names, Principle VIII).

## R5. Where the test goes

- **Finding**: no test exercises `copy_fixture` directly today; it is
  reached through every pipeline test. `packages/system/tests` is in
  the root's `testpaths`, so `just test` runs it (and `test-core` runs
  it again in its isolated environment).
- **Decision**: D2's default: a new file,
  `packages/system/tests/test_fixture_copy.py`, beside the package the
  copy belongs to. It makes a small fixture in `tmp_path` (a
  `cfg/_config.yml`, which the copy rewrites; a file the copy keeps;
  and one entry for every name this specification adds, at the top
  and in a subdirectory) and asserts that the copy holds exactly the
  fixture's files less the left-out ones. The names left out before
  (`generated`, `meta-state`, `.git`, `.DS_Store`) are today's
  behaviour, not this specification's, and need no entries of their
  own; `.git` in particular is never committed by git in any fixture,
  and is left out so that a tree which is itself a repository does not
  bring its history, or `materialize`'s repository-only behaviour, into
  a copy.
- **Alternatives considered**: a case in `tests/test_config_loading.py`
  (the copy is the system package's, not this repository's harness).

## R6. Statements the change makes false or incomplete

- `copy_fixture`'s docstring and the comment above its `copytree`
  (`run.py:72-83`): "without any generated output or meta-state", and
  "the ignore list is the guard that keeps a copy so". They become
  "without a run's output", naming the kinds.
- `copy_config`'s docstring (`tests/harness.py:141`): "(without any
  generated output)".
- `docs/WRITING_A_PROVIDER.md:238`, the test kit's table: "A private
  copy of the fixture". Not false, but it is where a provider author
  reads what the copy is; D3's default adds that it holds none of a
  run's output, without listing the names (Principle VIII: the list
  lives in the code).
- Not changed, because they stay true: the repository's `.gitignore`
  comment on `_private/`; the families' harness docstrings ("the kit's
  copy"); `docs/OPERATIONS.md:2170` and `packages/system/README.md:338`
  (the dry run's own copy); `docs/examples/complete/README.md:11`.

## R7. Versions and the release

- **Finding**: the test kit is in `cs-image-system-system`
  (`version = "0.1.21.dev1"`), released with the system's own version;
  the engine moves with it. `.bumpversion-kit.toml` governs only the kit
  (`cs-image-system-base`) and its pins. Each family admits
  `cs-image-system-system[testing]` in a range of its own, each below
  `0.2`: the AWS family `>=0.1.18.dev1,<0.2`, the Google Cloud family
  `>=0.1.17.dev1,<0.2`, the Okta plugin `>=0.1.13.dev1,<0.2` and its
  OPA plugin package `>=0.1.11,<0.2`.
- **Decision**: no version moves in this change; no release of its own
  (Clarification "A"). The next system release carries it to the
  families.

## R8. The budget's baseline

Measured at `596ce301` with `git ls-files` and `wc -l`:

- source lines (`packages/*/src`, `src`): 49,586;
- test lines (`tests`, `packages/*/tests`): 52,962;
- tests: 2,823 (the full suite's count in the release's `just test`,
  2026-12-08);
- workspace packages: 16.

## R9. Reproducing the failure for the quickstart

- **Finding**: the failure needs only a file under the frozen fixture's
  `_private/`; `tests/test_config_loading.py`'s verbose-load test is the
  one that fails. `just test-one` runs selected tests through the
  project's façade.
- **Decision**: the quickstart reproduces it in the branch's own
  checkout (a worktree), never in the main checkout, by writing one
  file into `tests/fixtures/config/_private/`, and removes that file and
  its directory by name at the end (no recursive removal).
