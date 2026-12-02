# Contract: an OS type's package sources

**Feature**: [../spec.md](../spec.md) | **Data**: [../data-model.md](../data-model.md)

## The hook

```text
OsBuilderModelProtocol.package_sources_commands(self) -> list[str]
```

Declared on the contract's OS model protocol (contract 0.5.4), defaulted
to `[]` by the kit's `OsBuilderModel`. An OS type answers the shell lines
that make a target's package manager fetch from where its version's
packages are, or `[]` when the target's own sources are right.

| OS type, version | Answer |
| --- | --- |
| Debian, a version in the record (8 to 11) | the archive's sources, the expired-date acceptance (data-model) |
| Debian, any other version (12 and later) | `[]` |
| Ubuntu, RHEL, Fedora, Alpine, any other | `[]` (the kit's default) |

Rules: every line is safe to repeat; the lines run before any package
command on the target; they use `sudo` (a container's sudo shim covers
it).

## Who calls it

| Caller | When |
| --- | --- |
| A base image's bake (`generate_items_for_os_update`) | first, before the update policy's lines; emitted even when the policy is a no-op |
| An instance image's bake (the packer image builder) | after the settle step, before the first modification, from the image's chain root |
| The modification tests' stand-in (`mod_tests.test_mod`) | after the sudo shim, before the preparation for ansible |

## What does not change

Every emission for a target whose answer is `[]` is byte-identical to
today's (the golden, SC-005).
