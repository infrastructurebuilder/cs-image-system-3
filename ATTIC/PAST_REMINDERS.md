# Past reminders

Items closed or gone stale in [REMINDERS.md](../REMINDERS.md), moved here
as they stood, newest first, each under the heading it had there. Nothing
here is current.

## From "After the next release cycle" (moved 2026-11-29)

### Base's two entry points move to the engine

**Closed 2026-11-29 by specification 011; nothing to raise.** The
engine declares the base plugin and the module directory, and a tree's
take re-stamps its copy of `bootstrap_github` by itself. As it stood:

**Raise after the release that follows stage 113's** (the operator,
2026-11-14, at the questions for stage 113). Stage 113 splits `base`
into a kit and an engine and keeps the two entry points that name
engine modules in the kit's `pyproject.toml`: the base plugin
(`cs_image_system.plugins.base`, `engine.init`) and the terraform module
directory (`cs_image_system.modules`, `base:tfmodules`, which holds the
bootstrap's `bootstrap_github`). That keeps every `.csis-module`
stamp's `plugin:` at `base`, so no tree's module copies change at that
release. The cleaner form moves both to the engine's distribution;
the module entry's namespace then becomes `engine`, every stamp
changes, and every tree refreshes its modules at its next take, which
the take now does by itself (stage 112). Plan it as a stage of its
own then.

- After the next release cycle: due since 0.1.11; specified 2026-11-22 as
  [specification 011](../specs/011-engine-owns-its-entry-points/spec.md)
  (open until it is complete)

## From "After the next release cycle" (moved 2026-11-28)

### Specifications 013 and 002: one convergence check each

**Dropped 2026-11-28, the day it was written; nothing to raise.** The operator: "correct the
records and drop the check". The item rested on the assistant's misreading
of the definition of done: its convergence condition is met when every
task a run appended is done, so neither specification owed a run. As it
stood (its links re-based):

**Raise once the next release of this repository is out** (its tag
pushed and the runs it started finished). One `/speckit-converge` run on
each of the two specifications below, and no more: whatever a run
finds, report it, write the outcome on its line below and stop; a
further run is the operator's to ask for.

**Specification 013.** The operator, 2026-11-28, on closing
[specification 013](../specs/013-testpypi-until-1-0/spec.md): "I want you
to remember to check 013 for convergence one time after we do the next
release." It is closed with two conditions of the definition of done not
holding: a `/speckit-converge` run after its last task (T093), and a
release whose runs all pass. Run `/speckit-converge 013` once, and read
that release's runs with it. If the run appends no task and the runs are
green, the specification is complete: set its row in
[specs/README.md](../specs/README.md) (✅ and the date) and its status line.

**Specification 002.** The operator, the same day: "add 002 to the check
after the next release." Phase 8 of
[specification 002](../specs/002-first-dry-run/spec.md) (T036 to T041) was
done after its convergence of 2026-11-28, so the definition of done owes
it one run. Run `/speckit-converge 002` once, at the same time. The next
release is also its own task T032; the reference's take (T033) and the
walk by someone new (T034) stay the operator's, and the specification is
complete only when those are done too. If the run appends no task, set
its row in [specs/README.md](../specs/README.md) to ✅ with the date.

- 013, after the next release: dropped 2026-11-28, before any release; no run made
- 002, after the next release: dropped 2026-11-28, before any release; no run made

## From "Monthly General Items" (moved 2026-11-22)

### The §30 shims: removed in §125

**Closed 2026-11-05; nothing to raise.** The core's re-export paths of the
contract's names (`base/constants.py`, `models/model_config.py`,
`helpers/field_helpers.py`, `helpers/field_kinds.py`, `lifecycle.py`, the
data part of `lifecycles.py`, `basic/asset.py`, `models/executable_adds.py`,
the PSI enums in `models/provider_specific_image.py` and the name and HCL
helpers in `utils.py`) were removed in stage 125, every internal import
rewritten to the contract path, as the commitment to the contract the
operator's condition of 2026-10-29 named; the contract took a version of
its own (0.1.0) in the same stage. The annotated tags `s30-1-before`,
`s30-1-after`, `s30-2-before` and `s30-2-after` bracket the move of the
bodies into the contract, each tag's message carrying its recipe, and
stage 30 changed code alone (the emission byte-identical; no YAML key,
record or cloud state moved). The weekly reminder that stood here is
retired.
