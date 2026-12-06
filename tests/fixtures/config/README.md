# The frozen test fixture

This tree is **owned by the tests** and is not a live configuration. Its
layout is that of a real configuration root; nothing here changes because
a cloud changed, and no run ever commits into it.

- It carries **no `meta-state/`** (records of live cloud resources) and no
  generated output; `tests/harness.py:copy_config` copies it into a
  temporary directory for every test. Its instance subject,
  `container-test`, is declared in `instances/instances.yaml`; it is not
  ephemeral here, and a test that wants ephemerality declares it.
- It declares nothing of the AWS family. Its AWS declarations (the `aws`
  runtimes, the `packer-ebs` image builders, the `tofu` instance builder,
  the `tf-aws-*` storage builders, the `s3` state backends, the OS
  builders and base images the AWS chains baked from, `images/image1.yaml`
  to `image4.yaml`, the instances `test` and `test2`,
  `storages/storage0.yaml` and `overlays/aws-cycle-decommission.yaml`)
  left with the family for its own repository,
  `infrastructurebuilder/cs-image-system-aws`, whose fixture carries them
  (spec 007).
- Its container runtime (`docker-fixture`, `cfg/runtime-builders.yml`) names
  a daemon that exists nowhere (`context: csis-fixture-daemon`); the
  harness stubs every daemon call, so the golden pins the docker emission
  (the `pckr-docker` bake, the `tofu-docker` and `docker-volume` roots)
  without a daemon. Its files are `images/image5.yaml` and
  `storages/container.yaml`.
- Its image `imgfile-container` declares a release, and a second image,
  `imgfile-container-chained`, is built from it (`images/image5.yaml`), so
  the golden pins the release lifecycle's run script and a second bake
  block: emissions of the core and the Packer plugin, which left with the
  AWS images that showed them and are shown on docker since (spec 007,
  T097).
- Its second container runtime (`docker-fixture-2`,
  `cfg/runtime-builders.yml`) names a second daemon that exists nowhere
  (`context: csis-fixture-daemon-2`) and binds the second local backend
  (`local-2`, `cfg/state-backends-3.yml`). Nothing is declared on either,
  so neither adds anything to the golden. They are there for the tests
  that need two runtimes of one type (retention, pins per runtime, run
  scoping, bake selection) or two state backends, so the core's proofs
  ride on a family that stays in this repository (spec 007).
- `tests/fixtures/golden/` is exactly what `run --all` emits over it
  (see [GOLDEN.md](../../../GOLDEN.md)); a change here moves the golden.
- Its `module_source_base: ../tfmodules` resolves relative to the copied
  tree, so a copy needs `tfmodules/` beside it (`copy_config` callers that
  run terraform copy it).
- The overlays under `overlays/` are test devices: nothing reads them
  unless an invocation names one with `--overlay`.
- Of the four modification files at the root, the fixture's image
  declares one, `setup_dask.yml`: it is provisioned content whose hash is
  part of image lineage, so editing even a comment in it moves the golden
  and, in a live tree, re-bakes images. `setup_data_science.yml` and
  `mod_image.sh` are declared by tests in their own copies (the images
  that declared them here left with the AWS family, spec 007), and
  `modify_image.yml` by nothing; editing those moves no golden.

The live configuration lives in its own repository
(`cs-image-system-testconfig`, checked out beside this repo) and is what the
Justfile's `cloud-*` recipes drive. Nothing under `tests/` reads it;
`tests/test_fixture_independence.py` enforces that.

The rosters here (`groups/users.yaml`, `groups/group-*.yaml`) are encrypted
entry by entry as `ENC[age:...]` values to the fixture's own TEST identity,
`.age-identity` (committed on purpose; its public key is `.age-recipient`
and `cfg/_config.yml` `encryption.recipients`). The harness exports it as
`CSIS_CONFIG_IDENTITY`, so the suite needs nothing from the environment,
and decryption happens at load. Encrypting with a committed key protects
nothing — it exercises the mechanism — so the people are **synthetic**:
nineteen personas with phonetic-alphabet surnames (`avery.alpha` ...
`sawyer`), explicit addresses on example domains (a persona without one
derives none: the POSIX user builder needs no address), in the shape of a
real roster: one mixed-case username, the same memberships. They are POSIX
accounts on the default user builder, `posix-users`, drawing their uids
from its pool. `tests/test_fixture_personas.py`
pins that a real roster cannot return unnoticed, and the fixture's
`public_safe.allow` carries no real domain.
