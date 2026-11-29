# Research: The engine declares its own plugin and modules, not the kit

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Read on `develop` (`f54035a2`) on 2026-11-28. Every finding below was
read in the code or shown by a read-only command; none is taken from a
document.

## R1. What moves, and how

**Decision**: the two entry points move from
`packages/base/pyproject.toml` to `packages/engine/pyproject.toml` with
their names (`base_plugin` in the group `cs_image_system.plugins.base`;
`modules` in the group `cs_image_system.modules`). The first keeps its
value, `cs_image_system.engine.init:initialize`. The second becomes
`cs_image_system.engine:tfmodules`. The directory
`packages/base/src/cs_image_system/base/tfmodules/bootstrap_github`
(`main.tf`, `outputs.tf`, `variables.tf`) moves with `git mv` to
`packages/engine/src/cs_image_system/engine/tfmodules/bootstrap_github`.

**Rationale**: the base plugin's code was already the engine's
(`engine/init.py`); only its declaration was the kit's. Keeping the
entry points' names keeps what discovery reports. `git mv` keeps the
files byte for byte, so the module's content hash stays what trees'
stamps already carry.

**Checked**: the engine's package has no `__init__.py`, and
`importlib.resources.files("cs_image_system.engine") / "<directory>"`
still resolves to the directory, so package data under it is found as
the kit's was. Both packages build with the same hatch settings
(`packages = ["src/cs_image_system"]`), which take every file under the
package.

**Alternatives considered**: a new distribution for the module alone
(a package for three files; Principle VII); leaving the module in the
kit and moving only the plugin (the kit would still declare a module
directory that serves only the engine's bootstrap).

## R2. What the namespace change reaches

**Decision**: nothing but the two pinned tests and the old qualified
word (R5). `CORE_NAMESPACE` in the kit's registry stays `base`.

**Rationale**: a plugin's registrations carry the namespace derived
from the distribution that declares its entry point
(`namespace_of_distribution`): `cs-image-system-base` gives `base`,
`cs-image-system-engine` gives `engine`. The base plugin
(`BaseInitTypes`) registers two things: the generic version checker
under the word `executable`, and the storage mapping item model. So the
checker's qualified form becomes `engine/executable`.

`CORE_NAMESPACE = "base"` is a different thing: the namespace an
instance is keyed by when no plugin registers its class, which is the
case for the kit's own models (an image, an instance, a group). Those
models are the kit's, so `base` stays true for them, and the constant
does not move. Its comment, which describes it as what the base
plugin registers, is corrected.

**Checked**: no file of the shared golden, the core's golden or the
docker family's golden holds a `base/` word, a stamp or the module's
name. Two tests pin the present namespace:
`tests/test_registration_namespaces.py`
(`derived["base_plugin"] == "base"`) and `tests/test_module_sources.py`
(`"base": {"bootstrap_github"}`).

**To confirm in the work**: the storage mapping model's class moves to
the namespace `engine` with the plugin that registers it. Nothing found
reads that namespace into a file; the goldens, run at the end of phase
B, are the proof.

## R3. A take does not re-stamp a copy whose content did not change

**Finding**: the specification assumes that "a tree's take of a new
release refreshes unedited module copies by itself". It does, for a
module the release changed. It does not for this one.

- A take lists what the release changed with
  `init-config . --changes-since <previous>`. For a module that listing
  uses `module_verdict(copy, release_hash)`, which compares content
  hashes: a stamped copy whose content is the release's is `current`,
  and `current` is counted as unchanged and not listed.
- When something is listed, the take runs `init-config . --force` and
  then puts back every path that was not listed. A stamp that
  `materialise_modules` rewrote for a `current` copy is put back with
  the rest.
- The evidence: the reference configuration's copy of `bootstrap_github`
  is stamped `plugin: base`, `release: 0.1.9`, with the hash the shipped
  module has today. It has taken four releases since (0.1.10 to 0.1.13.dev1), and the
  stamp has not moved. Its other modules' stamps name 0.1.9 and 0.1.10
  in the same way.

After the move, a tree's copy is still `current` (same content), so by
today's rule its stamp would stay `plugin: base`.

**Decision**: the judgement gains the module's owner.
`module_verdict(copy, release_hash, plugin)` answers `refresh` for a
stamped, unedited copy whose stamp names another plugin than the one
that ships the module now, even when the content is the same: the
module moved. The listing (`_judge_modules`) and the writing
(`materialise_modules`) both use that one function, so they cannot
disagree. The note for a re-stamped copy names the plugin when it is
the plugin that changed.

**Found while implementing (2026-11-29)**: the rule is general, so it
also re-stamps the docker family's two modules in a tree that took them
before its two packages became one (spec 001): their stamps name
`docker-runtime` and the modules ship under `docker`. Read-only, the
listing over the reference with this checkout's command gives exactly
`refresh` for `bootstrap_github`, `docker_container` and
`docker_volume`. Nothing but the module code and the listing reads a
stamp, the stamp is outside the content hash, and the reference's
emission and records hold none, so the three rewrites change no
emission.

**What follows, with no other change**: the take that carries the move
lists `refresh tfmodules/bootstrap_github/`, refreshes it, keeps that
path and commits it, saying so in its output and in the commit's
message. The take's recipe is the tree's own, from before the release;
it already handles a `refresh` entry, so it needs nothing new. An edited
copy is `edited` before the new rule is reached, and stops the take by
name. A module named in `config: module_sources` is skipped before it
is judged.

**Alternatives considered**: leave the stamp (fails FR-004, SC-002);
re-stamp every `current` copy at every take (a changed file in every
tree at every release, for a field nobody reads); change the module's
content to force a refresh (a false change).

## R4. Found exactly once

**Decision**: no new code; one test for each of the two.

**Rationale**: the engine names the kit by its exact version
(`cs-image-system-base==<version>`), so an install holds the kit the
engine was released with: before the move the kit declares both and the
engine neither, after it the reverse. If two distributions ever did
declare the same entry point name in one group, discovery names both
and uses neither (`one_name_twice`); a module two distributions ship is
refused naming both (`installed_modules`). An install of the kit alone
finds no base plugin, which is FR-001.

## R5. The old qualified word

**Finding**: the only word of the base plugin a tree can write is an
executable's `type:`, whose default `executable` finds the generic
checker (`version_checker_for` looks under the executable's name, then
its type). Written `type: base/executable` it resolves today. After the
move it resolves to nothing, and `check_single_version` then logs
"version unchecked" and passes. So without a change, FR-006's refusal
would be a silent pass.

**Decision**: when an executable's type is written qualified and no
checker answers, validation fails for that executable. The line names
the qualified form the bare word is registered under (found with the
registry's own `get_model` and `namespace_of_class`, both already on
the kit's surface) and the bare word. A bare word nobody registers
keeps today's behaviour.

**Rationale**: a general rule with no table of moved names and no
alias, as the clarification asks. It needs no change to the kit's
surface.

**Alternatives considered**: an alias `base/` to `engine/` (ruled out
by the clarification); a hint written for this one move (a table to
keep, and wrong for the next move).

**Beside it**: specifications 006 and 009, planned and not built, make
a runtime's and a builder's qualified word work as its bare word does.
They do not touch the version checker's lookup.

## R6. Versions

**Decision**: the kit moves by its third number
(`just sdk-bump kit last`), which also moves the engine's exact pin on
it. The contract moves by its third number for the corrected docstring,
with the umbrella's exact pin on it. The engine's own version is the
workspace's and moves with the release.

**What follows**: until the release is out, the isolated runs take the
new kit from this repository's build and say so, as they do for any
unpublished end of a range.

## R7. The kit alone

**Decision** (the plan's D1, default): an isolated run of its own,
`just test-kit-alone`: `scripts/isolated-run` installs the kit and only
what it declares into an empty environment and runs one test there,
which loads every entry point the kit's distribution declares.

**Rationale**: it is the first story's independent test as written.
Nothing installs the kit without the engine today except the Terraform
libraries' runs, which do not ask the kit for its entry points; that is
how the kit declared a plugin it could not load through two releases.

**Checked**: the kit's test directory needs nothing but the kit and
pytest (`packages/base/tests/conftest.py` imports only the kit). The
kit's `pyproject.toml` has no pytest settings yet; the run names its
test, or the settings are added.

**Alternative**: a test in the ordinary suite that reads the kit's
declared entry points and holds each to the kit's own packages. It
costs nothing at run time and never installs the kit alone.

## R8. The release's note for trees

**Finding**: there is no release-notes file. `docs/CHANGES.md` lists
releases by their squash subjects. What a release changes for a tree is
said in the daily driver, where taking a release is described, and by
the take itself.

**Decision** (the plan's D2, default): one paragraph in
`docs/DAILY_DRIVER.md`, and the take's own `refresh` line, which R3's
rule produces.

## R9. Goldens and starters

- The three goldens are expected not to move (R2). The acceptance tests
  at the end are the proof, and a moved file would be read one by one,
  never accepted whole (Constitution IV).
- A tree written by `init-config --from <starter>` after the move gets
  its copy stamped by the engine from the start; nothing to do.
- The template repositories are pushed at a final release and take the
  new stamp then.
- The families released from their own repositories declare no module
  or plugin under the kit's name.
