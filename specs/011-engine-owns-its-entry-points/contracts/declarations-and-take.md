# Contract: what each package declares, and what a take does with a moved module

**Feature**: [spec.md](../spec.md) | **Decisions**:
[research.md](../research.md) R1, R3, R5

The interfaces this feature changes are package metadata, one
judgement and two lines of output. Wording is given where a person or a
recipe reads it; no test holds a sentence (Constitution IX), only that
a command passes or fails and that a line carries the names it must.

## What each distribution declares

After the move:

```text
cs-image-system-base (the kit)
  cs_image_system.sdk             cs_image_system.base = cs_image_system.base.surface

cs-image-system-engine (the engine)
  cs_image_system.plugins.base    base_plugin = cs_image_system.engine.init:initialize
  cs_image_system.modules         modules     = cs_image_system.engine:tfmodules
```

- Every entry point the kit declares loads in an environment that holds
  the kit and only what it declares.
- An install that holds the engine finds `base_plugin` once and
  `bootstrap_github` once, both from the engine.
- The base plugin registers what it registers today: the generic
  version checker under `executable`, and the storage mapping item
  model.

## The judgement of a copy

`module_verdict` in the engine's `modules.py` takes the namespace of the
plugin that ships the module, beside the copy and the release's content
hash. The table is in [data-model.md](../data-model.md). The one new
answer: a stamped, unedited copy whose content is the release's and
whose stamp names another plugin is `refresh`.

Both callers pass the namespace: the listing (`_judge_modules` in the
system package's `starters.py`) and the writing (`materialise_modules`).
A caller that passes none gets today's answers.

## What a tree sees

For a tree whose copy of `bootstrap_github` is unedited and stamped
`plugin: base`, at the take of the release that carries the move:

```text
init-config . --changes-since <previous> --porcelain
    refresh tfmodules/bootstrap_github/
    (and one line for any other module whose stamp names another plugin: in the
    reference, docker_container and docker_volume, stamped docker-runtime)

just take <version>
    take: refresh tfmodules/bootstrap_github/
    (the commit "Take <version>", its body: refreshed: tfmodules/bootstrap_github/)

tfmodules/bootstrap_github/.csis-module, afterwards
    plugin: engine
    release: <version>
    hash: <as before>
```

- `init-config` and `modules --write`, which print one line per module,
  say for this one that it was refreshed and add a line naming the
  plugin that ships it now and the one its stamp named. (Today's line
  for a refreshed copy says it "was another release's", which is not
  why this one is refreshed.)
- An edited copy: the listing says `edited tfmodules/bootstrap_github/`
  and exits 1, and the take stops, naming it, as for any edited copy.
- A copy named in `config: module_sources`: not listed, not written.
- Exit codes do not change: the listing 0, or 1 when something is
  edited; the take as today.

## What validation says for the old qualified word

For an executable written `type: base/executable` (any qualified type
that no plugin registers a version checker under):

- `validate` fails, exit 1, with one line for that executable.
- The line carries the qualified form the bare word is registered under
  (`engine/executable`) and the bare word (`executable`).
- An executable written with the bare word, or with no `type:`, is
  checked as today.
