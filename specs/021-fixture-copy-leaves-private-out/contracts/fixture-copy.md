# Contract: the test kit's fixture copy

`copy_fixture` is part of the system's test kit,
`cs_image_system.system.testing` (its `__all__`), installed with
`cs-image-system-system[testing]`. This repository's `copy_config`, the
system package's and the plugins' tests, `Run(...)`, and the three
families' harnesses call it. The provider guide's table
([docs/WRITING_A_PROVIDER.md](../../../docs/WRITING_A_PROVIDER.md))
documents it.

## Call

```python
copy_fixture(fixture: Path, tmp_path: Path, name: str = "config") -> Path
```

Unchanged: the same arguments, the copy made at `tmp_path / name`, and
that path returned.

## What the copy holds

| | Before this change | After |
| --- | --- | --- |
| The fixture's committed files | copied | copied, unchanged |
| `generated`, `meta-state`, `.git`, `.DS_Store`, at any depth | left out | left out |
| `_private`, at any depth | **copied** | left out |
| `.tofu-plugin-cache`, at any depth | **copied** | left out |
| `*.tfstate`, `*.tfstate.*`, at any depth | **copied** | left out |
| `cfg/_config.yml`'s `apply_*` flags | turned off | turned off |
| `cfg/runtime-builders.yml`'s `ephemeral: true` | turned off | turned off |

The full list and the reason for each name: [data-model.md](../data-model.md).

## Guarantees

- A copy of a fixture that holds none of the newly left-out names is
  the same, file for file, as before (FR-003). No committed fixture in
  this repository or the three families' holds one (research R3).
- A copy never holds a run's output, whatever was run against the
  fixture in place (FR-001, FR-002).
- A test that needs `_private/` or a state file in its copy writes it
  into the copy after copying, as tests that write meta-state do today.

## Who receives it, and when

- This repository's tests: at the merge (they use the workspace's
  packages).
- The docker and Ansible plugins' tests here: at the merge.
- The AWS family, the Google Cloud family and the Okta plugin: with the
  first system release after the merge, inside the range each already
  admits (each below `0.2`; research R7 gives each family's), with no
  change of their own (Clarification "A").
