# The golden fixture

*What `tests/fixtures/golden/` is, how it is produced, and why most 
changes in this repository are judged against it.*

## In one sentence

The golden is a pinned, committed copy of everything the system emits for one
known configuration, so that any change to the code can be asked a single
question: **did this change what the system produces?**

## What is in it

The files under [tests/fixtures/golden/](tests/fixtures/golden/), in two
subtrees.

`generated/` — the emitted infrastructure-as-code: one directory per
lifecycle (`identity`, `storage`, `base-image`, `instance-image`,
`release`, `retention`), plus two files at the top, `final_execution.sh`
(the script that runs each lifecycle's runner in meta-workflow order, if
and only if that runner exists) and the `.gitignore` that keeps state,
plans and manifests out of a configuration repository.

`meta-state/` — four of the system's records: `identity.yaml`,
`storage.yaml`, `launch-params.yaml` and `state-locations.yaml`. These are
the read-models, the launch parameters and each terraform root's resolved
state location, which the run writes. The other meta-state files are
deliberately absent, for the reason in "What it does not cover" below.

## How it is produced

```sh
just golden-regen        # -> uv run python tests/golden.py
```

[tests/golden.py](tests/golden.py) does a real run, not a simulation:

1. It builds a `FixtureRun`, which copies the test fixture into a throwaway
   directory. The copy excludes `generated/` and
   `meta-state/`, so every run starts from nothing and emits from scratch.
2. It runs **every** lifecycle (`run("all", apply=True)`) and asserts the run
   succeeded.
3. It reads the whole emitted tree plus the meta-state the run wrote.
4. It drops `run-summary.json` and `runs.yaml`, which carry run-local detail
   (timestamps, run ids) and would differ on every run by design. Nothing
   else is normalised: the emitted runner scripts reach the configuration
   root through a variable defined relative to the script, so the emission
   names no absolute path and is compared verbatim.

## The other goldens

This one is the **shared** golden: the emission of every provider this
repository holds, which is now docker alone beside the core's own
builders, for one configuration that declares them all. It holds no AWS
and no Google Cloud emission: each of those families is released from its
own repository, and its fixture and golden live there (below). Two smaller ones here pin a part
of the system by itself, each from a fixture of its own, and each is
compared the same way:

- the core's, [packages/system/tests/golden/](packages/system/tests/golden/):
  what the core emits with no provider installed
  (`just golden-regen core`);
- the docker provider's,
  [packages/docker-plugin/tests/golden/](packages/docker-plugin/tests/golden/):
  what the docker runtime and its roots emit for a tree that declares
  nothing else (`just golden-regen docker`). The same test compares it
  with only the docker package installed and with the providers this
  repository holds installed beside it.

The Google Cloud family's golden is in its own repository,
[cs-image-system-google-cloud](https://github.com/infrastructurebuilder/cs-image-system-google-cloud/tree/develop/tests/golden):
what the `gcloud` runtime, its GCE roots and the `gcs` backend emit for
the Google Cloud family's own fixture. When the Google Cloud family moved there
([specification 005](specs/005-relocate-gcp-provider/spec.md)), that
golden was compared file by file with the GCE part of this one, and this
one lost exactly its GCE files and lines.

The AWS family's golden is in its own repository too,
[cs-image-system-aws](https://github.com/infrastructurebuilder/cs-image-system-aws/tree/develop/tests/golden):
what the `aws` runtime, its OpenTofu instance and storage roots (EBS, EFS,
S3), the AWS bakes and the `s3` backend emit for the AWS family's own
fixture. When the AWS family moved there
([specification 007](specs/007-relocate-aws-provider/spec.md)), that
golden was compared file by file with the AWS part of this one, and this
one lost its AWS files, the AWS lines of the shared run scripts and
meta-state files, the release run script (`generated/release/run-release.sh`:
the fixture's only image that declared a release was the AWS one), and
what the docker instance root said of the AWS storages (their three
remote-state blocks and the two launch-script entries for EBS and EFS).
The release run script and a second bake block (`block-001`) are pinned
here again: both are the core's and the Packer plugin's emission, not a
provider's, so the fixture's docker image declares a release and a second
image is built from it (the same specification's T097), and a change that
moves either fails here, before a release, and not only in the AWS
family's repository after one.

## How it is enforced

[tests/test_golden.py](tests/test_golden.py) regenerates the emission in
memory and compares it against the committed fixture file by file. It reports
three kinds of problem separately:

- a file in the golden that the run no longer produces,
- a file the run produces that the golden does not have,
- a unified diff for any file whose content changed.

So a failure tells you exactly what moved, not merely that something did.

## Why it matters

This is the project's strongest safety net. A change that touches a hundred
files can be accepted on one fact: the golden came back byte-identical.
That is a far stronger statement than "the tests pass": it says the
system's output did not move by a single byte, on every runtime the
fixture declares (docker; AWS and GCE are their families' own goldens'
to prove), so the change cannot have altered what would be applied
to a cloud account or a container host. Ports of the model layer, replacements of the mapping
layer and repository-wide renames have all been accepted that way.

The inverse is just as useful. When the golden *does* move, the diff is the
specification of what you changed.

## Using it

**A byte-identical golden is the acceptance proof for a refactor.** If you
believe a change is behaviour-neutral, regenerate and expect no diff. If one
appears, the change was not neutral.

**A moved golden must be read, never accepted.** `just golden-regen` will
happily write whatever the code now produces. Regenerating to make a test pass
is how a defect becomes the expected output. Read the diff, decide it is what
you meant, and say so in the commit message.

**Two traps found the hard way:**

1. *Provisioned content is hashed.* Rewriting even a comment inside a file that
   is provisioned onto an image (a playbook, a script) changes that
   modification's content hash, which changes the image fingerprint, which
   would re-bake every affected image on both clouds. Documentation passes
   and licence headers therefore never touch provisioned content. If the
   golden shows a `content_hash` or `csis_fingerprint` moving, stop and work
   out why.
2. *A copy of the configuration needs the modules beside it.* The generated
   terraform roots reach their modules by a relative path that climbs out of
   the fixture tree (`module_source_base: ../tfmodules`). The modules ship
   inside their plugin's package, so a copy writes them beside itself with
   `cs-image-system modules --write <copy>/../tfmodules` (the tests'
   `modules_beside` helper does the same); a copy without them fails at
   `tofu init`, and the identity roots do that during generation even in a dry
   run.

## What it does not cover

The golden proves **what the system emits**, not what a cloud does with it. It
says nothing about whether an apply succeeds, whether an image boots, or
whether a storage volume actually mounts. Those are proven separately, by
gated live runs, whose evidence is the live configuration's `meta-state/`
(image tests, verifications, releases).

It also holds only four meta-state files. The records that pin live cloud
resources — `lineage.yaml`, `pins.yaml`, `storage-state.yaml` and the rest —
are excluded from the fixture copy on purpose, because they describe real AMIs,
GCE images and volumes. A test must never inherit them, and the golden must not
encode them.

Finally, the golden is only as meaningful as the configuration behind it is
stable. It pins the emission of one specific tree; when that tree changes, the
golden changes with it, which is why a configuration used for live work and a
configuration used as a test fixture pull in opposite directions.
