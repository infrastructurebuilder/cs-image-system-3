# Data Model: The engine declares its own plugin and modules, not the kit

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

Nothing here is new. These are the things the move touches, as the code
holds them, with what changes.

## The declarations

Entry points in a distribution's package metadata. A plugin's
registrations and a module's stamp take their namespace from the
distribution that declares the entry point.

| Group | Name | Value | Declared by, today | Declared by, after |
| --- | --- | --- | --- | --- |
| `cs_image_system.sdk` | `cs_image_system.base` | `cs_image_system.base.surface` | the kit | the kit |
| `cs_image_system.plugins.base` | `base_plugin` | `cs_image_system.engine.init:initialize` | the kit | the engine |
| `cs_image_system.modules` | `modules` | `cs_image_system.base:tfmodules`, then `cs_image_system.engine:tfmodules` | the kit | the engine |

The rule the move restores (FR-001): every entry point a distribution
declares names code or data inside that distribution.

## A module as installed

`ModuleSource` in the engine's `modules.py`, one per module directory
an installed plugin ships.

| Field | Today, for `bootstrap_github` | After |
| --- | --- | --- |
| `name` | `bootstrap_github` | the same |
| `namespace` | `base` | `engine` |
| `distribution` | `cs-image-system-base` | `cs-image-system-engine` |
| `version` | the kit's | the engine's, which is the workspace's release |
| `path` | under the kit's package | under the engine's package |

Its content, and so its content hash, does not change.

## A stamp

The file `.csis-module` beside a module's copy in a tree: three lines.

| Field | Meaning | The reference's copy today | After its take |
| --- | --- | --- | --- |
| `plugin` | the namespace of the plugin that shipped the copy | `base` | `engine` |
| `release` | that distribution's version when the copy was written | `0.1.9` | the release taken |
| `hash` | the content hash of the copy as written | the shipped module's | the same |

## The judgement of a copy

`module_verdict`, used by the listing a take reads
(`init-config --changes-since`) and by the writing (`init-config`,
`modules --write`). One row is new.

| The copy in the tree | Verdict | What a take does |
| --- | --- | --- |
| absent | `absent` | adds it |
| named in `config: module_sources` | not judged | leaves it |
| stamped; its content is no longer its stamp's hash | `edited` | stops, naming it |
| stamped, unedited; its content is another release's | `refresh` | refreshes it |
| stamped, unedited; its content is the release's; its stamp names the plugin that ships the module | `current` | leaves it |
| **stamped, unedited; its content is the release's; its stamp names another plugin** | **`refresh`** (new) | refreshes it: the same files, a new stamp |
| unstamped; its content is the release's | `adopt` | leaves it |
| unstamped; its content differs | `unstamped` | refreshes it when it is the previous release's own, otherwise stops |

An edited copy is decided before the new row is reached, so an edit is
never overwritten because the module moved.

## A version checker's word

The base plugin registers the generic version checker under the word
`executable`, which is also an executable's default `type:`.

| Form | Today | After |
| --- | --- | --- |
| bare, `executable` | finds the generic checker | the same |
| qualified | `base/executable` | `engine/executable` |
| the old qualified form, `base/executable` | finds the generic checker | fails validation, naming `engine/executable` and `executable` |

A qualified word that no plugin registers is the error; a bare word
that no plugin registers keeps today's behaviour (the version is not
checked).
