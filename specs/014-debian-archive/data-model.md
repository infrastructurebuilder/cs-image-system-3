# Data model: A retired Debian version installs from Debian's archive

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

No field of the configuration changes: a configuration still declares
`family: debian` and `family_version`. What this feature adds is one
record the Debian type owns.

## The record of retired versions

`packages/default-os-plugin/src/cs_image_system/default_os_plugin/data/debian-retired.yml`,
the one source (Principle VIII; D1):

| Field | Meaning | Rule |
| --- | --- | --- |
| key | the Debian major version, as `family_version` reads (`"11"`) | unique |
| `codename` | the release's name (`bullseye`) | required |
| `updates` | the updates suite (`bullseye-updates`), or absent | optional |
| `security` | the security suite (`bullseye-security`; `buster/updates` before 11) | required |

Rows today: 9 (stretch), 10 (buster), 11 (bullseye). Debian 8 (jessie)
is left out: its archive's keys have expired in its own image (research
R2).
Retiring 12 is one row added.

## Package sources (for a retired version)

| Where | What |
| --- | --- |
| `/etc/apt/sources.list` | the archive's main, updates and security suites for the row |
| `/etc/apt/sources.list.d/*` naming a regular host | renamed aside, `.csis-retired` |
| `/etc/apt/apt.conf.d/99csis-archive` | `Acquire::Check-Valid-Until "false";` |

Safe to repeat; a version not in the record gets none of it.

## The hook

`OsBuilderModelProtocol.package_sources_commands(self) -> list[str]`:
the lines above for a retired version of the type's family, `[]`
otherwise. The kit's `OsBuilderModel` answers `[]`; the Debian type
answers from the record and notes the retirement once (research R7).
