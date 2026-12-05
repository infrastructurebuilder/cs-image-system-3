# Data model: The AWS provider family in a repository of its own

**Feature**: [spec.md](spec.md) | **Decisions**: [research.md](research.md)

No record of the system changes; distributions, suites and releases move.
Revised 2026-12-05: the names are spec 016's, the index is TestPyPI
(spec 013), and spec 008 has landed.

## The AWS family

| Field | Value | Rule |
| --- | --- | --- |
| Distributions | `cs-image-system-aws-runtime-plugin`, `cs-image-system-aws-tofu-ebs-instance-plugin`, `cs-image-system-aws-state-plugin` | Names, import packages, entry points unchanged by the move |
| Version | one number for all three, its own line from 0.2.0; only its third number moves after | Above every version either index holds (0.1.17.dev1 on TestPyPI, 0.1.12 on PyPI, on 2026-12-05); released to TestPyPI only until 1.0 |
| SDK dependencies | contract (`>=0.5,<0.6`), kit (`>=0.2.6,<0.3`) and Terraform libraries (`>=0.2.5,<0.3`), floors at the releases it is built against (T005) | Ranges only |
| Internal dependency | `aws-tofu-ebs-instance-plugin` on `aws-runtime-plugin` | Exact, at the family's number |
| Test dependencies | the test kit and the core plugins its fixture declares, from TestPyPI by the range of the system's line, in its workspace's dev group | Never another provider family; never the Okta plugin |
| Test stubs | `cs_image_system.aws_runtime.testing`, shipped in the runtime package | Used by its own suite, by this repository's `tests/cloud_starters`, and by the Okta plugin's instance suite (research R15) |
| Home | `infrastructurebuilder/cs-image-system-aws`, `develop` | History carried; GitHub's default branch to become `develop` (the operator's; `main` on 2026-12-05) |
| Publishing | `.github/workflows/publish.yml` on the tag's push, environment `testpypi` | Each of the three TestPyPI projects names it as a trusted publisher before the first tag (the operator's) |
| Tooling | Spec Kit (`.specify/`, constitution 1.0.0 derived from cs-image-system 1.4.0) and the installable rule (`scripts/installable`) | Copied from the Google Cloud family's repository, names changed (research R14) |

## The shared suite (this repository)

| State | Providers | Golden |
| --- | --- | --- |
| After spec 005 | AWS, docker | 117 files |
| After spec 008 (today, 2026-12-05) | AWS, docker; every group POSIX | 101 files: 58 the AWS family's, 26 docker's, 17 run scripts, meta-state and ignores |
| After phase 1 here | AWS, docker (two docker runtimes, two local backends); the core's tests on docker, the double's in the core suite | unchanged but for what the second docker runtime adds, read file by file |
| After phase 3 | docker alone (the double is never declared here: R6) | 43 plus the second docker runtime's files, every change read file by file |

## The test double (R6, decided (a))

| Part | Implements | Never |
| --- | --- | --- |
| A runtime type, cloud-shaped (`CloudBuilderBase`), beside today's container double (`test-double`), which is unchanged | network facts, an SSH proxy and a baked session agent, relabelling in place | an installed entry point: a test registers it, as the kit's double does today; a declaration in the shared fixture |
| A storage type | archive and restore, single attach, a non-POSIX store with a wipe, lifecycle rules, zones, relabelling, base-image prerequisites | the same |
| Its instances | the rows that need a launched subject | settled by phase 1's first task: the neutral root of `tofu-roots`, or a double instance builder |
| Where it is proven | the core's own suite and fixture (`packages/system/tests`), by `just test-core`, with no provider installed | the shared suite |

## Released elsewhere (this repository, after phase 3)

| Extra | Distributions | Range | Repository |
| --- | --- | --- | --- |
| `gcloud` | the Google Cloud family's three | `>=0.2,<0.3` | `infrastructurebuilder/cs-image-system-google-cloud` |
| `okta` | `cs-image-system-okta-opa-plugin` | `>=0.2,<0.3` | `infrastructurebuilder/cs-image-system-okta` |
| `aws` | the AWS family's three | `>=0.2,<0.3` | `infrastructurebuilder/cs-image-system-aws` |

Each is named once, in `RELEASED_ELSEWHERE` of `scripts/with-released-families`, left out of every sync of this repository's venv, and pinned at its newest TestPyPI release when this repository releases (research R11, R12).

## Releases

```text
phase 0   spec 008 landed (2026-11-23; complete 2026-12-04)   the Okta plugin released elsewhere; the shared fixture's groups POSIX
phase 1   this repository releases to TestPyPI     the AWS family still inside; ranges on the SDK; aws_runtime.testing; the test kit's double
          the Okta plugin's repository             its copy of the AWS stubs replaced by aws_runtime.testing (no Okta release)
phase 2   the AWS family releases 0.2.0 to TestPyPI from its own repository (its trusted publishers added first)
phase 3   this repository releases to TestPyPI     without it; `aws` and `all` name it by >=0.2,<0.3; the probe finds 0.2.0 on TestPyPI
phase 4   the reference takes phase 3              drift check exits 0
          the Google Cloud family releases 0.2.4   its READMEs link the AWS family's repository (SC-004)
```
