# Contract: the CI gates

**Feature**: [spec.md](../spec.md) | **Research**: [../research.md](../research.md) R13

Redone 2026-12-01.

| Gate | Where it runs | A secret missing or empty | A fork (or a pull request from one) |
| --- | --- | --- | --- |
| ci.yml `live` (`AWS_ROLE_ARN`) | this repository, pushes | the gate fails, naming the secret | the job does not run (skipped, not green) |
| ci-from-scratch.yml `live` | this repository, its triggers | the same | the same |
| publish.yml `starters` (`STARTER_PUSH_TOKEN`) | a final tag | the job fails, naming the secret | the job does not run |
| ci-from-scratch.yml's tool placement | every run | a tool it cannot find fails the step, naming it | (no secret) |

`just test-cloud-starters`, which needs no secret, runs in the `live`
jobs whatever the secrets say.

A green gate means its steps ran; the job summary no longer carries a
"SKIPPED: a green conclusion here is not proof" notice.
