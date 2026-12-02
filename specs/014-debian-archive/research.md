# Research: A retired Debian version installs from Debian's archive

**Feature**: [spec.md](spec.md) | **Plan**: [plan.md](plan.md)

Read 2026-12-02 on `develop` at `7c251187`.

## R1. The failure, and where the system asks for Python

**Read**: the release of 2026-12-01 refused at its gate on
`imgfile-data-science/data-science-setup`: "target preparation for
ansible failed ... 404 Not Found". The chain:
`engine/mod_tests.py` `test_mod` (250-255) runs `ansible_prep_command`
(168-174), which asks the image's root OS type for
`ansible_python_install_command`; the Debian type's
(`default_os_plugin/apt_type.py` 49-53) is `command -v python3 || (apt-get
update && apt-get install -y python3)`. The container is the docker
family's stand-in for `debian:{version}` (`docker_runtime/data/
image-sources.yml` 67-73), so `debian:11` for the reference's
`my-deb-11` (`family_version: 11`). On Debian 11, `python3` is Python
3.9, whose security update `3.9.2-1+deb11u7` the index names at
`pool/updates/main/p/python3.9/`, a directory `deb.debian.org` no
longer has.

**Chosen**: the fix is where the target's sources come from, not the
package asked for: every later apt call (the preparation, a bash
modification's own `apt-get`, an ansible playbook's `apt` module) reads
the same sources.

## R2. Debian's archive, per version

**Read** (each `Release` file fetched):

| Version | Codename | `deb.debian.org` | `archive.debian.org` main / updates | `archive.debian.org` security |
| --- | --- | --- | --- | --- |
| 8 | jessie | gone | `debian jessie` (no updates suite: `jessie-updates` 404) | `debian-security jessie/updates` (200) |
| 9 | stretch | gone | `debian stretch` (no updates suite: `stretch-updates` 404) | `debian-security stretch/updates` (200) |
| 10 | buster | gone (404) | `debian buster`, `buster-updates` (200) | `debian-security buster/updates` (200) |
| 11 | bullseye | indexes present, security pool emptied | `debian bullseye`, `bullseye-updates` (200) | `debian-security bullseye-security` (200) |
| 12 | bookworm | present | — | — |

The security suite's name changed at 11 (`<codename>/updates` before,
`<codename>-security` from 11), so each row carries its own names
(spec, Edge Cases), and 8 and 9 have no updates suite in the archive, so
that field is optional. An archived suite's `Release` carries a
`Valid-Until` date in the past; apt refuses it unless
`Acquire::Check-Valid-Until "false"`.

**Chosen (D1)**: the record holds 8 to 11, each with its codename and
its three suites. A version not in the record is left as today.

**Amended at implementation (2026-12-02)**: 9, 10 and 11. In a
`debian:8` container, apt reports `KEYEXPIRED` on jessie's `Release` and
on `jessie/updates`' `InRelease`, and `apt-get install -y python3` exits
100; the same lines on `debian:9` exit 0. Admitting 8 would take
`[trusted=yes]`, signature checking off, a trade this feature does not
make. A test holds the shipped record to exactly 9, 10 and 11.

## R3. The lines that point a target at the archive

**Chosen**: for a retired version, in order, each safe to repeat:

1. `/etc/apt/sources.list` written whole: `deb
   http://archive.debian.org/debian <codename> main`, the same for its
   updates suite when the row has one, and `deb
   http://archive.debian.org/debian-security <security suite> main`.
2. Any file under `/etc/apt/sources.list.d/` that names
   `deb.debian.org` or `security.debian.org` renamed aside
   (`<file>.csis-retired`), so a cloud image's own mirror list cannot
   answer first; a file already renamed is left.
3. `/etc/apt/apt.conf.d/99csis-archive` written:
   `Acquire::Check-Valid-Until "false";`, for this target only (FR-005).

Each line runs with the target's own privilege form (`sudo` on a build
machine; the stand-in's sudo shim covers the container).

**Rejected**: editing the hostnames in place with `sed` (a cloud image's
mirror names vary, such as `cdn-aws.deb.debian.org`); adding the archive
beside the regular sources (apt would still read Debian 11's emptied
security index first).

## R4. Where the system installs packages on a Debian target

**Read**:

- The modification tests' stand-in (`mod_tests.py` `test_mod`): the sudo
  shim, then the preparation for ansible, then the modification itself.
- A base image's bake (`packer_image_builder.py` 205-231): the settle
  step (no package install), then the OS builder's
  `generate_items_for_os_update` (`base/basic/builder_base_os.py` 264-306),
  which returns nothing when the update policy is a no-op, then the
  base-image provisioners (the admin user, the session agent).
- An instance image's bake (same file, 233-268): the settle step, then
  each modification; its base was baked earlier, perhaps before this
  feature.
- The AWS build machine's first-boot script (`aws_packer_source.py`
  37-47) installs `wget` only when neither `curl` nor `wget` is present;
  Debian's cloud images carry `curl`.
- Launch-time tooling (`tf_storage_builder.py` 332, 503) runs on an
  instance of a baked image, so it reads the sources the bake left.

**Chosen**: the hook's lines run (a) in the stand-in right after the
sudo shim; (b) at the head of the base image's OS step, emitted even
when the update policy is a no-op; (c) at the head of an instance
image's steps, after the settle step, so an image whose base was baked
before this feature is mended at its next bake (FR-006 makes the repeat
harmless).

**Amended at implementation (2026-12-02)**: (b) and (c) became one
place. The docker runtime's settle step itself installs `sudo`,
`python3` and `procps` with apt when they are missing, so "the settle
step does no package install" (above) is false on docker, and lines at
the head of the OS step ran too late. The lines now run inside the
settle step of every bake, base and instance alike, from the image's
chain root: after the first-boot wait and before the runtime's own
settle commands. A bake running as root with no `sudo` yet (a bare
container) runs them through a `sudo` function defined for that script
and removed right after. `generate_items_for_os_update` is unchanged. Images baked before this feature keep their old sources until
they are baked again; the documents say so.

## R5. The hook's place in the layers, and versions

**Read**: `OsBuilderModelProtocol` (`contract/operating_system.py`
42-117) declares the package hooks the engine and the packer plugin
call (`package_install_command` and its siblings); the kit's
`OsBuilderModel` defaults each; the default OS plugin's types answer.
The package hooks are class methods because they need no version; this
one does, so it is an instance method like `commands_for_policy`.

**Chosen (D3)**: `package_sources_commands(self) -> list[str]` on the
protocol, defaulting to `[]` in the kit, answered by
`DebianOsBuilderModel` alone (Ubuntu shares the apt base class and
answers nothing). The contract moves 0.5.3 → 0.5.4 (it is on
TestPyPI); the kit stays 0.2.5, not yet released, its surface recorded
again. The default OS plugin moves with the workspace.

## R6. The proof

**Chosen (D2)**: in `just test`, the hook per version and the record
extended through a patched record (SC-002, SC-003); the bake's emitted
lines for a Debian 11 and a Debian 12 builder, base and instance
(SC-005: the golden, Debian 12, unmoved); the stand-in runs the sources
before the preparation (a recording target). In the `test-bake-steps`
leg, under the strict session, a `debian:11` container runs the lines
and `apt-get install -y python3` succeeds (the real archive; FR-001,
FR-005). The reference's `just test-mods --strict --force` (SC-001's
first half), then the release (D4).

## R7. The once-only note (FR-007)

**Chosen**: the Debian type logs at INFO, once per version in a run:
"Debian <version> (<codename>) is retired: its packages come from
archive.debian.org and receive no further security fixes". Not a
warning: the configuration's choice is legitimate.
